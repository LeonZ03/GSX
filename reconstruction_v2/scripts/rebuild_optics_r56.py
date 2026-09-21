"""Refine r55 optical outline and moulded rim after saved-source visual review.
Uses the same joint coordinate field and source shell; no camera/material trickery.
"""
import bpy,math,json
from pathlib import Path
from mathutils import Vector
from integrate_r47 import signature
import rebuild_front_r53 as old
from rebuild_head_r55 import upright,cheek
import rebuild_upper_head_r54 as upper
from rebuild_owner_shapes import rounded_path
from rebuild_front_junction_r50 import radial
V=Path(__file__).resolve().parents[1]
CHANGED=[]


def refine_brows(s):
    """Sharpen two existing formed rails without shifting shared borders."""
    cage=s.objects['Tool_R53NoseCage']
    original=[v.co.copy()*1000 for v in cage.data.vertices]
    base=upper.cowl
    def narrow(t,q):
        p=base(t,q);p.x*=.86;return p
    upper.cowl=narrow
    rails=set();moved=set()
    for sign in [-1,1]:
        ids=[]
        for u in old.U:
            row=[]
            for v in old.BV:
                p=upper.brow(u,v);p.x*=sign;p=upright(p)
                idx=min(range(len(original)),key=lambda i:(original[i]-p).length_squared)
                assert (original[idx]-p).length<.012,('r55 brow mismatch',u,v)
                h=upper.scalar([(0,0),(.1,0),(.26,3.5),(.48,-1.5),(.72,0),(.9,0),(1,0)],v)*math.sin(math.pi*u)
                cage.data.vertices[idx].co=(p+Vector((0,h*.5,h)))*.001
                if abs(h)>.001:moved.add(idx)
                row.append(idx)
            ids.append(row)
        for j in [3,5]:
            for i in range(len(ids)-1):rails.add(tuple(sorted((ids[i][j],ids[i+1][j]))))
    crease=cage.data.attributes['crease_edge']
    for edge in cage.data.edges:
        if tuple(sorted(edge.vertices)) in rails:crease.data[edge.index].value=.78
    cage.data.update();CHANGED.extend([cage.name,'Body_NoseAssembly'])
    bpy.context.view_layer.update();upper.CHANGED.clear()
    mounts=upper.mounts(s,s.objects['Body_NoseCheek'].data.materials[0],s.objects['Headlight_InnerMask'].data.materials[0])
    CHANGED.extend(upper.CHANGED)
    return {'moved_control_points':len(moved),'existing_rail_edges_sharpened':len(rails),'mounts':mounts}

def main_lamp(s,glass,silver,black):
    half=[(0,785,895),(45,785,898),(60,786,901),(68,794,894),(73,811,871)]
    a,b,c,d=map(Vector,[(72,836,841),(72,869,808),(30,891,778),(0,893,778)])
    for j in range(19):
        t=j/18;half.append(tuple(a*(1-t)**3+b*3*t*(1-t)**2+c*3*t*t*(1-t)+d*t**3))
    shape=[Vector(p) for p in half]+[Vector((-p[0],p[1],p[2])) for p in reversed(half[1:-1])]
    path=rounded_path(shape,r=3);N=len(path);center=Vector((0,834,850))
    vs=[]
    for t in [1,.94,.72,.44,.18]:
        for p in path:
            q=center.lerp(p,t);q.y+=9*(1-t*t);vs.append(q)
    vs.append(center+Vector((0,9,0)))
    fs=[(k*N+i,k*N+(i+1)%N,(k+1)*N+(i+1)%N,(k+1)*N+i) for k in range(4) for i in range(N)]
    fs += [(4*N+i,4*N+(i+1)%N,5*N) for i in range(N)]
    old.solid(s,'Headlight_Lens',vs,fs,glass,1.8)
    bpy.context.view_layer.update();lens=old.ray_snapshot(s.objects['Headlight_Lens'])
    rows=[(891,59),(885,66),(877,68),(866,69),(860,69),(847,68),(834,63),(818,56),(800,42),(787,24)]
    cols=[-1,-.95,-.78,-.64,-.60,-.43,-.29,-.25,0,.25,.29,.43,.60,.64,.78,.95,1]
    vv=[]
    for j,(z,w) in enumerate(rows):
        spans=[]
        for a,b in zip(path,path[1:]+path[:1]):
            if min(a.z,b.z)<=z<max(a.z,b.z):spans.append(a.x+(b.x-a.x)*(z-a.z)/(b.z-a.z))
        assert spans
        w=max(spans)*.94
        for i,u in enumerate(cols):
            x=w*u;hit,loc,n,idx=lens.ray_cast(Vector((x*.001,2,z*.001)),Vector((0,-1,0)))
            assert hit,('Reflector outside lens',x,z)
            depth=6+39*(1-u*u)*math.sin(math.pi*(j+.5)/(len(rows)))**.7
            relief=(2.6 if i%2 else -1.2)*math.sin(math.pi*j/(len(rows)-1))*(1-u*u)
            vv.append(Vector((x,loc.y*1000-depth+relief,z)))
    C=len(cols);ff=[(j*C+i,j*C+i+1,(j+1)*C+i+1,(j+1)*C+i) for j in range(len(rows)-1) for i in range(C-1)]
    ref=old.solid(s,'Headlight_Reflector',vv,ff,silver,1.1)
    for f in ref.data.polygons:f.use_smooth=False
    front=[p-Vector((0,12,0)) for p in path]
    rear=[Vector((p.x*.62,711,850+(p.z-850)*.68)) for p in path]
    vv=front+rear+[Vector((0,711,850))]
    ff=[(i,(i+1)%N,N+(i+1)%N,N+i) for i in range(N)]+[(N+i,N+(i+1)%N,2*N) for i in range(N)]
    old.solid(s,'Headlight_Housing',vv,ff,black,2)
    center=Vector((0,820,855));n=Vector((0,.82,.57)).normalized();u=Vector((1,0,0));v=n.cross(u)
    vv=[]
    for radius,depth in [(14.5,-2),(14.5,1.2),(10,1.2),(10,-2)]:
        vv += [center+n*depth+radius*(u*math.cos(i*math.tau/64)+v*math.sin(i*math.tau/64)) for i in range(64)]
    ff=[(r*64+i,r*64+(i+1)%64,((r+1)%4)*64+(i+1)%64,((r+1)%4)*64+i) for r in range(4) for i in range(64)]
    old.make_mesh(s,'Headlight_FilamentShield',vv,ff,silver)
    return path

def mask_and_positions(s,path,black,glass,silver):
    positive=[Vector((103*a,777+29*a*a,904-31*max(0,(a-.72)/.28))) for a in [0,.25,.5,.72,.9,.98,1]]
    positive += [old.interp(old.OUTER,u) for u in old.U[1:6]]
    positive += [cheek(.28,v) for v in old.T[1:]]
    positive += [Vector((105,897,771)),Vector((63,908,762)),Vector((0,914,758))]
    outline=positive+[Vector((-p.x,p.y,p.z)) for p in reversed(positive[1:-1])]
    K=256;inside=[];outside=[]
    for i in range(K):
        a=i*math.tau/K;ri,yi=radial(path,a,833);ro,yo=radial(outline,a,833)
        assert ro>ri+2,('Mask too narrow',i,ro,ri)
        inside.append(Vector(((ri+1.4)*math.cos(a),yi-3.5,833+(ri+1.4)*math.sin(a))))
        outside.append(Vector(((ro+.5)*math.cos(a),yo-5,833+(ro+.5)*math.sin(a))))
    # A narrow return, raised rim and descending shoulder precede the outer face.
    # Scale the rim width at the tightly constrained top brow.
    vv=[]
    for stage in range(9):
        for a,b in zip(inside,outside):
            width=math.hypot(b.x-a.x,b.z-a.z)
            ridge=min(4.5,width*.29);shoulder=min(11.,width*.54)
            distances=[0,min(.6,width*.035),min(2.4,width*.13),ridge,ridge+min(.6,width*.035),shoulder,width*.74,width*.94,width]
            offsets=[0,-.2,.3,1.8,1.8,.7,-.5,0,0]
            t=min(1,distances[stage]/width)
            vv.append(a.lerp(b,t)+Vector((0,offsets[stage],0)))
    ff=[(r*K+i,r*K+(i+1)%K,(r+1)*K+(i+1)%K,(r+1)*K+i) for r in range(8) for i in range(K)]
    mask=old.solid(s,'Headlight_InnerMask',vv,ff,black,2.6)
    bpy.context.view_layer.update();snapshot=old.ray_snapshot(mask);contours={}
    for sign,side in [(-1,'L'),(1,'R')]:
        boundary=rounded_path([(sign*174,0,896),(sign*104,0,872),(sign*80,0,819)],r=2)
        center=sum(boundary,Vector())/len(boundary);N=len(boundary);fv=[]
        for t in [1,.92,.6,.25,0]:
            if t==0:points=[center]
            else:points=[center.lerp(p,t) for p in boundary]
            for p in points:
                hit,loc,n,idx=snapshot.ray_cast(Vector((p.x*.001,2,p.z*.001)),Vector((0,-1,0)))
                assert hit,('Position lamp outside mask',side,list(p))
                q=p.copy();q.y=loc.y*1000+1.2;fv.append(q)
        ff=[(r*N+i,r*N+(i+1)%N,(r+1)*N+(i+1)%N,(r+1)*N+i) for r in range(3) for i in range(N)]
        ff += [(3*N+i,3*N+(i+1)%N,4*N) for i in range(N)]
        old.solid(s,'Headlight_PositionLens_'+side,fv,ff,glass,1.2)
        bowl=[p-Vector((0,[2.8,4,8,10][min(i//N,3)],0)) for i,p in enumerate(fv)]
        ob=old.solid(s,'Headlight_PositionReflector_'+side,bowl,ff,silver,.8)
        for f in ob.data.polygons:f.use_smooth=False
        depths=[620,650,680,710,740,760,770,820,980]
        clip=[Vector((p.x,y,p.z)) for y in depths for p in boundary]
        cf=[tuple(reversed(range(N))),tuple(range((len(depths)-1)*N,len(depths)*N))]+[(r*N+i,r*N+(i+1)%N,(r+1)*N+(i+1)%N,(r+1)*N+i) for r in range(len(depths)-1) for i in range(N)]
        cutter=old.make_mesh(s,'Tool_R53PositionOpening_'+side,clip,cf,black,True)
        m=mask.modifiers.new('R56_PositionOpening_'+side,'BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=cutter
        outer=[];inner=[]
        for p in fv[:N]:
            a=p.copy();a.x=center.x+(p.x-center.x)*1.033;a.z=center.z+(p.z-center.z)*1.033;a.y-=.6
            b=p.copy();b.x=center.x+(p.x-center.x)*1.006;b.z=center.z+(p.z-center.z)*1.006;b.y-=.6
            outer.append(a);inner.append(b)
        old.solid(s,'Headlight_PositionSeat_'+side,outer+inner,[(i,(i+1)%N,N+(i+1)%N,N+i) for i in range(N)],black,3)
        contours[side]=[list(p) for p in fv[:N]]
    m=mask.modifiers.new('R56_PaintClearance','BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=s.objects['Tool_R49NoseJoint']
    m=mask.modifiers.new('R56_RecessWallFinish','REMESH');m.mode='VOXEL';m.voxel_size=.0004;m.use_smooth_shade=True
    m=mask.modifiers.new('R56_RecessEdgeRelax','SMOOTH');m.factor=.4;m.iterations=5
    from rebuild_front_junction_r50 import largest_component
    largest_component(mask)
    bpy.context.view_layer.update();ref=old.ray_snapshot(s.objects['Headlight_Reflector'])
    for j,(z,w) in enumerate([(862,62),(820,48),(794,19)]):
        rows=[]
        for zz in [z-.6,z+.6]:
            row=[]
            for i in range(33):
                x=-w+2*w*i/32;hit,loc,n,idx=ref.ray_cast(Vector((x*.001,2,zz*.001)),Vector((0,-1,0)))
                assert hit,('Shelf outside reflector',x,zz)
                row.append(Vector((x,loc.y*1000+.45,zz)))
            rows.append(row)
        old.solid(s,'Headlight_OpticShelf_'+str(j),rows[0]+rows[1],[(i,i+1,34+i,33+i) for i in range(32)],silver,.45)
    return contours

def apply(s):
    assert s.get('revision')=='r55','Fresh committed r55 required'
    allowed={'Headlight_Lens','Headlight_Reflector','Headlight_Housing','Headlight_FilamentShield','Headlight_InnerMask'}
    allowed.update(o.name for o in s.objects if o.name.startswith(('Headlight_Position','Headlight_OpticShelf_','Tool_R53PositionOpening_')))
    allowed.update(['Tool_R53NoseCage','Body_NoseAssembly'])
    allowed.update(o.name for o in s.objects if o.name.startswith(('Windscreen_R53_','Windscreen_R54_Mount_','Windscreen_R54_Tie_')))
    protected={o.name:signature(o) for o in s.objects if o.name not in allowed}
    glass=s.objects['Headlight_Lens'].data.materials[0]
    black=s.objects['Headlight_InnerMask'].data.materials[0]
    silver=s.objects['Headlight_Reflector'].data.materials[0]
    old.CHANGED.clear();CHANGED.clear()
    path=main_lamp(s,glass,silver,black)
    contours=mask_and_positions(s,path,black,glass,silver)
    for name in sorted(set(old.CHANGED)):
        o=s.objects[name];inv=o.matrix_world.inverted()
        for v in o.data.vertices:v.co=inv@(upright(o.matrix_world@v.co*1000)*.001)
        o.data.update();o['revision']='r56'
    CHANGED.extend(old.CHANGED)
    brows=refine_brows(s)
    for name in CHANGED:s.objects[name]['revision']='r56'
    bpy.context.view_layer.update()
    for n,h in protected.items():assert signature(s.objects[n])==h,n
    return {'brows':brows,'main_lamp_boundary_mm':[list(upright(p)) for p in path],
        'position_lamp_boundaries_mm':{k:[list(upright(Vector(p))) for p in ps] for k,ps in contours.items()},
        'changes':'Concave upper edge, more rounded U bottom, narrower moulded rim and nonuniform reflector zones',
        'changed':sorted(set(CHANGED)),'protected_count':len(protected),'protected_signatures':protected,
        'acceptance':'NOT_PASSED; improved optical geometry is not exact all-angle reconstruction'}

def export(s,folder):
    folder.mkdir(parents=True,exist_ok=True)
    for n in sorted(set(CHANGED)):
        o=s.objects[n];me=o.data;a=me.attributes.get('crease_edge')
        d={'name':n,'revision':'r56','units':'mm','vertices_mm':[[c*1000 for c in v.co] for v in me.vertices],'faces':[list(p.vertices) for p in me.polygons],'matrix_world':[list(r) for r in o.matrix_world],'creases':[v.value for v in a.data] if a else None,'materials':[m.name for m in me.materials],'material_indices':[p.material_index for p in me.polygons],'status':'REFERENCE_DERIVED_NOT_MEASURED'}
        (folder/(n+'_r56.json')).write_text(json.dumps(d,indent=2))
