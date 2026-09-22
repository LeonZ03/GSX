"""Replace the hanging r57 upper fairing boundary by an evaluated fitted edge.

Fresh r57 only. Preserve the lower evaluated surface and live neighbouring
clearance dependencies. Millimetres below are construction values, not scans.
"""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from integrate_r47 import signature
import rebuild_head_side_r57 as head
import rebuild_head_r55 as prior
V=Path(__file__).resolve().parents[1]
CHANGED=['Body_SideFairing']
COLS=[0,.018,.13,.36,.59,.81,1]

def clamp(x):return max(0.,min(1.,x))
def ease(x):x=clamp(x);return x*x*(3-2*x)
def lerp_path(path,t):
    if t<=path[0][0]:return path[0][1].copy()
    if t>=path[-1][0]:return path[-1][1].copy()
    a,p=path[0]
    for b,q in path[1:]:
        if a<=t<=b:return p.lerp(q,(t-a)/(b-a))
        a,p=b,q

def nose_path(s):
    tree=BVHTree.FromObject(s.objects['Body_NoseAssembly'],bpy.context.evaluated_depsgraph_get())
    raw=[prior.upright(head.side(i/160,1)) for i in range(161)]
    raw += [prior.upright(head.cheek(.28+.72*(1-i/160),1)) for i in range(1,161)]
    out=[]
    for p in raw:
        q,n,j,dist=tree.find_nearest(p*.001);q*=1000
        out.append((q.y,q))
    return sorted(out,key=lambda item:item[0])

def seam_probe(s):
    nose=nose_path(s);tree=BVHTree.FromObject(s.objects['Body_SideFairing'],bpy.context.evaluated_depsgraph_get())
    out=[]
    for sign in [-1,1]:
        for y in range(280,871,5):
            p=lerp_path(nose,y);p.x*=sign
            q,n,j,d=tree.find_nearest(p*.001)
            out.append({'side':sign,'edge_mm':list(p),'fairing_mm':[c*1000 for c in q],'gap_mm':d*1000})
    return {'samples':out,'max_gap_mm':max(a['gap_mm'] for a in out),'mean_gap_mm':sum(a['gap_mm'] for a in out)/len(out),'scope':'two lateral head/fairing interfaces y=280..870 mm; central fork opening intentionally excluded'}

def apply(s):
    assert s.get('revision')=='r57','Fresh committed r57 required'
    o=s.objects['Body_SideFairing'];assert len(o.data.vertices)==77
    protected={p.name:signature(p) for p in s.objects if p.name not in CHANGED}
    before=seam_probe(s);path=nose_path(s)
    # Subdivision interpolates these coordinates with the source surface. This
    # freezes only the old cage subdivision, not thickness, cuts or final mesh.
    for name,values in [('r58_u',[i//7 for i in range(77)]),('r58_v',[COLS[i%7] for i in range(77)])]:
        a=o.data.attributes.new(name,'FLOAT','POINT')
        for p,v in zip(a.data,values):p.value=v
    o.modifiers['Editable_Subdivision'].levels=o.modifiers['Editable_Subdivision'].render_levels=3
    states=[(m,m.show_viewport,m.show_render) for m in o.modifiers]
    for m,_,_ in states:
        if m.type!='SUBSURF':m.show_viewport=m.show_render=False
    bpy.context.view_layer.update();ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get())
    for m,a,b in states:m.show_viewport=a;m.show_render=b
    o.data=mesh
    for m in list(o.modifiers):
        if m.type=='SUBSURF':o.modifiers.remove(m)
    u=[a.value for a in mesh.attributes['r58_u'].data];v=[a.value for a in mesh.attributes['r58_v'].data]
    original=[p.co.copy()*1000 for p in mesh.vertices]
    # Dense open right boundary after subdivision; live mirror retains symmetry.
    top=sorted([(u[i],p.copy()) for i,p in enumerate(original) if abs(v[i])<1e-6 and p.x>0],key=lambda a:a[0])
    front_path=sorted([(v[i],p.copy()) for i,p in enumerate(original) if abs(u[i]-10)<1e-6 and p.x>0],key=lambda a:a[0])
    assert len(front_path)>10,'Missing evaluated front boundary'
    records=[]
    for i,p in enumerate(original):
        if u[i]<1.35:continue
        side=1 if p.x>0 else -1
        old_top=lerp_path(top,u[i]);target_y=old_top.y+126*ease((u[i]-8)/2)
        end=lerp_path(path,target_y)
        if target_y<path[0][0]:
            end=path[0][1]+(path[1][1]-path[0][1])*(target_y-path[0][0])/(path[1][0]-path[0][0])
        # The fairing lip is below the head edge, not embedded and subsequently
        # shaved into a pointed sliver by the old Boolean.
        end.y-=.35;end.z-=1.5
        active=ease((target_y-195)/65)
        d=(end-old_top)*active
        d.x*=side
        weight=1-ease(v[i]/.59)
        q=p+d*weight
        # Seat the first band just inside the edge, producing a short rolled
        # return before it blends into the untouched lower exterior.
        roll=math.sin(math.pi*clamp(v[i]/.36)) if v[i]<.36 else 0
        q.x-=side*2.2*roll*active
        # Replace the front end's short vertical ledge by a tangent-continuous
        # curved return into the existing lower wheel-opening endpoint.
        front_u=top[-1][0]
        front_weight=ease((u[i]-8)/max(.1,front_u-8))
        if front_weight>0 and v[i]>1e-6:
            oldfront=lerp_path(front_path,v[i])
            oldfronttop=top[-1][1]
            front_end=lerp_path(path,oldfronttop.y+126*ease((front_u-8)/2))
            front_end.y-=.35;front_end.z-=1.5
            oldfd=(front_end-oldfronttop)*(1-ease(v[i]/.59))
            oldq=oldfront+oldfd
            oldq.x-=2.2*roll
            a=front_end
            dpoint=front_path[-1][1]
            b=Vector((a.x+20,a.y-34,a.z-5))
            c=Vector((dpoint.x-5,dpoint.y+15,dpoint.z+21))
            t=v[i]
            curve=a*(1-t)**3+b*3*t*(1-t)**2+c*3*t*t*(1-t)+dpoint*t**3
            delta=curve-oldq;delta.x*=side
            q+=delta*front_weight
        mesh.vertices[i].co=q*.001
        if abs(v[i])<1e-6 and side==1:records.append({'u':u[i],'before_mm':list(p),'after_mm':list(q)})
    for f in mesh.polygons:f.use_smooth=True
    mesh.update();o['revision']='r58';o['control_note']='r57 evaluated cage with reconstructed continuous top boundary and swept forward terminal; lower band retained except the swept front terminal; live bilateral mirror'
    # One additional editable level smooths the deformed band before thickness;
    # it avoids frozen non-planar quad triangulation creating visible fan facets.
    soft=o.modifiers.new('R58_ContinuousUpperTransition','SUBSURF');soft.levels=soft.render_levels=1
    bpy.context.view_layer.objects.active=o
    bpy.ops.object.modifier_move_to_index(modifier=soft.name,index=1)
    # Keep existing exact clearance to the head and trim. More retained curvature
    # prevents long faceted decimation fans from obscuring the repaired seam.
    o.modifiers['R50_CurvatureReduction'].ratio=.30
    bpy.context.view_layer.update()
    for n,h in protected.items():assert signature(s.objects[n])==h,n
    return {'changed':CHANGED,'protected_count':len(protected),'protected_signatures':protected,'source_vertices':len(mesh.vertices),'source_faces':len(mesh.polygons),'upper_boundary':records,'parent_seam':before,'candidate_seam':seam_probe(s),'acceptance':'NOT_PASSED; local junction repair, no calibrated likeness certification'}

def export(s,folder):
    folder.mkdir(parents=True,exist_ok=True)
    o=s.objects['Body_SideFairing'];me=o.data
    d={'name':o.name,'revision':'r58','units':'mm','vertices_mm':[[c*1000 for c in v.co] for v in me.vertices],'faces':[list(p.vertices) for p in me.polygons],'matrix_world':[list(r) for r in o.matrix_world],'materials':[m.name for m in me.materials],'material_indices':[p.material_index for p in me.polygons],'parameters':{n:[p.value for p in me.attributes[n].data] for n in ['r58_u','r58_v']},'status':'REFERENCE_DERIVED_NOT_MEASURED'}
    (folder/'Body_SideFairing_r58.json').write_text(json.dumps(d,indent=2))
