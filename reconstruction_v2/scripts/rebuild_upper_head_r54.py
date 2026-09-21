"""r53 -> r54: raised faceted screen cowl and coordinated brow cross-sections.
Reference-derived proportions; not measured production dimensions.
"""
import bpy,bmesh,math,json
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from integrate_r47 import signature
import rebuild_front_r53 as parent
V=Path(__file__).resolve().parents[1]
CHANGED=[]
Q=[0,.25,.48,.60,.62,.64,.68,.70,.72,.74,.80,.84,.88,.92,.97,1]
US=[0,.018,.06,.15,.25,.36,.48,.60,.72,.82,.90,.96,.985,1]

def scalar(points,t):
    if t<=points[0][0]:return points[0][1]
    for (a,x),(b,y) in zip(points,points[1:]):
        if a<=t<=b:return x+(y-x)*(t-a)/(b-a)
    return points[-1][1]

def cowl(t,q):
    a=abs(q)
    y=scalar([(0,790),(.25,755),(.5,712),(.75,669),(1,625)],t)
    z=scalar([(0,921),(.25,955),(.5,989),(.75,1018),(1,1042)],t)
    w=scalar([(0,75),(.25,96),(.5,112),(.75,128),(1,140)],t)
    y-=scalar([(0,0),(.48,1),(.62,4),(.68,6),(.72,11),(.84,25),(1,37)],a)*(.5+.5*t)
    z-=scalar([(0,0),(.48,.8),(.62,2),(.68,3),(.72,6),(.84,13),(1,22)],a)*(.45+.55*t)
    return Vector((w*q,y,z))

def cowl_normal(t,q):
    dt=cowl(min(1,t+.002),q)-cowl(max(0,t-.002),q)
    dq=cowl(t,min(1,q+.002))-cowl(t,max(-1,q-.002))
    n=dt.cross(dq).normalized()
    return n if n.y>=0 else -n

def brow(u,v):
    inner=cowl(u,1)+Vector((3,-1,-2))
    outer=parent.interp(parent.OUTER,u)
    p=inner.lerp(outer,v)
    step=scalar([(0,0),(.1,2),(.26,7),(.48,6),(.72,0),(.9,-1),(1,0)],v)*math.sin(math.pi*u)
    p.z+=step;p.y+=step*.5
    return p

def update_brows(s):
    o=s.objects['Tool_R53NoseCage'];assert len(o.data.vertices)==707
    original=[v.co.copy()*1000 for v in o.data.vertices];replacements={};ridges=set()
    def find(p):
        idx=min(range(len(original)),key=lambda i:(original[i]-p).length_squared)
        assert (original[idx]-p).length<.006,('Parent cage mismatch',list(p))
        return idx
    for sign in [-1,1]:
        flip=lambda p:Vector((p.x*sign,p.y,p.z))
        ids=[]
        for u in parent.U:
            row=[]
            for v in parent.BV:
                i=find(flip(parent.brow(u,v)));replacements[i]=flip(brow(u,v));row.append(i)
            ids.append(row)
        for j in [3,5]:
            for i in range(len(ids)-1):ridges.add(tuple(sorted((ids[i][j],ids[i+1][j]))))
    for a in [-1,-.98,-.9,-.72,-.5,-.25,0,.25,.5,.72,.9,.98,1]:
        for v in parent.BV:
            edge=parent.brow(0,v)
            z0=910-6*max(0,(abs(a)-.72)/.28);z1=904-31*max(0,(abs(a)-.72)/.28)
            cy=758*(1-v)+777*v
            p=Vector((a*edge.x,cy+(edge.y-cy)*abs(a)**2,(1-v)*z0+v*z1))
            idx=find(p);newedge=brow(0,v);inn=brow(0,0)
            upper_y=788+(inn.y-788)*a*a;upper_z=918+(inn.z-918)*a*a
            lower_y=777+29*a*a
            replacements[idx]=Vector((a*newedge.x,upper_y*(1-v)+lower_y*v,upper_z*(1-v)+z1*v))
    for i,p in replacements.items():o.data.vertices[i].co=p*.001
    attr=o.data.attributes['crease_edge']
    for e in o.data.edges:
        if tuple(sorted(e.vertices)) in ridges:attr.data[e.index].value=.55
    o.data.update();o['revision']='r54';CHANGED.extend([o.name,'Body_NoseAssembly'])
    return {'moved_control_vertices':len(replacements),'new_longitudinal_crease_edges':len(ridges)}

def mesh_object(s,name,points,faces,material):
    me=bpy.data.meshes.new(name+'_r54');me.from_pydata([Vector(p)*.001 for p in points],[],faces);me.update()
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if any(e.is_boundary for e in bm.edges) and sum(f.normal.y*f.calc_area() for f in bm.faces)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    bm.to_mesh(me);bm.free();me.materials.append(material)
    for f in me.polygons:f.use_smooth=True
    o=s.objects.get(name)
    if o is None:o=bpy.data.objects.new(name,me);s.collection.children['Collection_FrontEnd'].objects.link(o)
    o.data=me;o.modifiers.clear();o.matrix_world=Matrix.Identity(4);o.hide_render=False;o.hide_set(False)
    o['export_exclude']=False;o['revision']='r54';CHANGED.append(name)
    return o

def surface(s,name,rows,mat,rails=(),thickness=2.5):
    nc=len(rows[0]);nr=len(rows)
    points=[p for row in rows for p in row]
    faces=[(i*nc+j,(i+1)*nc+j,(i+1)*nc+j+1,i*nc+j+1) for i in range(nr-1) for j in range(nc-1)]
    o=mesh_object(s,name,points,faces,mat)
    counts={}
    for f in o.data.polygons:
        for e in f.edge_keys:counts[tuple(sorted(e))]=counts.get(tuple(sorted(e)),0)+1
    creases=o.data.attributes.new('crease_edge','FLOAT','EDGE')
    for e in o.data.edges:
        a,b=e.vertices;col=a%nc
        value=.8 if counts[tuple(sorted(e.vertices))]==1 else .6 if col==b%nc and col in rails else 0
        creases.data[e.index].value=value
    m=o.modifiers.new('R54_FacetSurface','SUBSURF');m.levels=m.render_levels=2
    m=o.modifiers.new('R54_MouldedWall','SOLIDIFY');m.thickness=thickness*.001;m.offset=-1;m.use_even_offset=True;m.thickness_clamp=1
    return o

def screen_parts(s,paint,glass,black):
    qs=[-q for q in reversed(Q[1:])]+Q
    rails=[i for i,q in enumerate(qs) if abs(q) in [.62,.72,.84]]
    seat=surface(s,'Body_WindscreenSeat',[[cowl(t,q) for q in qs] for t in US],paint,rails,3)
    bpy.context.view_layer.update()
    seat_tree=BVHTree.FromObject(seat,bpy.context.evaluated_depsgraph_get())
    def glasspoint(t,q):
        start=cowl(1,q)+cowl_normal(1,q)*2.8
        end=Vector((151*q,535-47*q*q,1118-28*q*q))
        p=start.lerp(end,t);p.y+=3*math.sin(math.pi*t)*(1-q*q)
        return p
    screen=surface(s,'Windscreen',[[glasspoint(t,q) for q in qs] for t in [0,.02,.08,.2,.4,.6,.8,.94,.98,1]],glass,(),2.5)
    # This narrow physical seam joins the opaque lower cowl to the clear screen.
    rows=[]
    for t in [0,.08,.92,1]:
        row=[]
        for q in qs:
            loc,normal,idx,dist=seat_tree.find_nearest(cowl(.955,max(-.99,min(.99,q)))*.001)
            assert loc is not None
            a=loc*1000-cowl_normal(.955,q)*.2
            b=glasspoint(.014,q)+cowl_normal(1,q)*.25
            row.append(a.lerp(b,t))
        rows.append(row)
    surface(s,'Windscreen_R54_UpperSeal',rows,black,(),1.2)
    return {'cowl_control_vertices':len(seat.data.vertices),'screen_control_vertices':len(screen.data.vertices),'cowl_centerline_mm':[list(cowl(t,0)) for t in [0,.25,.5,.75,1]],'cowl_edge_mm':[list(cowl(t,1)) for t in [0,.25,.5,.75,1]]}

def mounts(s,paint,black):
    dg=bpy.context.evaluated_depsgraph_get();tree=BVHTree.FromObject(s.objects['Body_NoseAssembly'],dg)
    seat_tree=BVHTree.FromObject(s.objects['Body_WindscreenSeat'],dg)
    result=[]
    for sign,label in [(-1,'L'),(1,'R')]:
        for j,u in enumerate([.40,.80]):
            target=brow(u,.25);target.x*=sign
            loc,n,face,dist=tree.find_nearest(target*.001)
            assert loc is not None and dist<.012
            if n.y<0:n=-n
            du=brow(min(1,u+.001),.25)-brow(max(0,u-.001),.25);du.x*=sign
            du=(du-n*du.dot(n)).normalized();dv=du.cross(n).normalized();center=loc*1000
            outline=[(-11,-5),(-9,-7),(9,-7),(11,-5),(11,5),(9,7),(-9,7),(-11,5)]
            points=[]
            for scale,height in [(1,-1.5),(1,.3),(.82,.9)]:
                points += [center+du*(a*scale)+dv*(b*scale)+n*height for a,b in outline]
            faces=[tuple(reversed(range(8))),tuple(range(16,24))]
            faces += [(r*8+i,r*8+(i+1)%8,(r+1)*8+(i+1)%8,(r+1)*8+i) for r in range(2) for i in range(8)]
            pad=mesh_object(s,'Windscreen_R54_Mount_'+label+'_'+str(j),points,faces,paint)
            for f in pad.data.polygons:f.use_smooth=False
            # Hidden folded tie joins the cowl underside to the fastener land.
            q=.86*sign;cn=cowl_normal(u,q)
            contact,normal,idx,dist=seat_tree.find_nearest(cowl(u,q)*.001)
            assert contact is not None
            contact=contact*1000
            start=contact-cn*.4;end=center-n*.6
            axis=(cowl(min(1,u+.002),q)-cowl(max(0,u-.002),q)).normalized()
            # Recess the bridge below both skins; only the short end tabs meet them.
            path=[start,contact-cn*11,center-n*11,end]
            segment_normals=[axis.cross(b-a).normalized() for a,b in zip(path,path[1:])]
            pts=[]
            for k,p in enumerate(path):
                if k==0:thick=segment_normals[0]
                elif k==len(path)-1:thick=segment_normals[-1]
                else:
                    thick=(segment_normals[k-1]+segment_normals[k]).normalized()
                    thick/=max(.2,thick.dot(segment_normals[k]))
                pts += [p+axis*a+thick*b for a,b in [(-3.5,-.7),(3.5,-.7),(3.5,.7),(-3.5,.7)]]
            faces=[(3,2,1,0),(12,13,14,15)]
            faces += [(r*4+i,r*4+(i+1)%4,(r+1)*4+(i+1)%4,(r+1)*4+i) for r in range(3) for i in range(4)]
            tie=mesh_object(s,'Windscreen_R54_Tie_'+label+'_'+str(j),pts,faces,black)
            for f in tie.data.polygons:f.use_smooth=False
            for suffix,offset in [('Grommet',-.3),('Washer',1.1),('Bolt',2.2)]:
                o=s.objects['Windscreen_R53_'+label+'_'+str(j)+'_'+suffix]
                o.location=(center+n*(.9+offset))*.001;o.rotation_mode='QUATERNION';o.rotation_quaternion=n.to_track_quat('Z','Y')
                CHANGED.append(o.name)
            result.append({'side':label,'index':j,'seat_center_mm':list(center),'normal':list(n)})
    return result

def apply(s):
    assert s.get('revision')=='r53' and 'Windscreen_R54_UpperSeal' not in s.objects,'Requires fresh r53'
    allowed={'Tool_R53NoseCage','Body_NoseAssembly','Windscreen','Body_WindscreenSeat'}
    allowed.update(o.name for o in s.objects if o.name.startswith('Windscreen_R53_'))
    protected={o.name:signature(o) for o in s.objects if o.name not in allowed}
    paint=s.objects['Body_NoseCheek'].data.materials[0];glass=s.objects['Windscreen'].data.materials[0];black=s.objects['Headlight_InnerMask'].data.materials[0]
    report={'brows':update_brows(s),'screen':screen_parts(s,paint,glass,black)}
    bpy.context.view_layer.update();report['mounts']=mounts(s,paint,black);bpy.context.view_layer.update()
    for n,h in protected.items():assert signature(s.objects[n])==h,'Protected source changed '+n
    report.update(changed=sorted(set(CHANGED)),protected_count=len(protected),protected_signatures=protected,acceptance='NOT_PASSED; reference-led upper-head shape correction only')
    return report

def export(s,folder):
    folder.mkdir(parents=True,exist_ok=True)
    for n in sorted(set(CHANGED)):
        o=s.objects[n];me=o.data;attr=me.attributes.get('crease_edge')
        d={'name':n,'revision':'r54','units':'mm','vertices_mm':[[c*1000 for c in v.co] for v in me.vertices],'faces':[list(f.vertices) for f in me.polygons],'matrix_world':[list(r) for r in o.matrix_world],'creases':[v.value for v in attr.data] if attr else None,'materials':[m.name for m in me.materials],'status':'REFERENCE_DERIVED_NOT_MEASURED'}
        (folder/(n+'_r54.json')).write_text(json.dumps(d,indent=2))
