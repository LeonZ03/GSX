"""Reshape the r56 head side volume and refit its adjacent parts.
Fresh r56 only. Reference-derived construction dimensions, not measurements.
"""
import bpy,math,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from integrate_r47 import signature
import rebuild_front_r53 as base
import rebuild_head_r55 as parent
from rebuild_owner_shapes import rounded_path
from rebuild_front_junction_r50 import radial,largest_component
V=Path(__file__).resolve().parents[1]
CHANGED=[]
FRONT=[(0,(183,760,913)),(.26,(177,798,884)),(.45,(157,838,844)),(.65,(136,868,806)),(1,(123,912,763))]
REAR=[(0,(188,550,975)),(.26,(205,551,934)),(.45,(222,556,896)),(.65,(222,568,854)),(1,(216,590,810))]
SIDE_U=[0,.025,.1,.27,.47,.66,.83,.96,1]

def fold_parameter(v,ridge):
    return v*ridge/.45 if v<=.45 else ridge+(v-.45)*(1-ridge)/.55

def cheek(u,v):
    f=(u-.28)/.72
    t=fold_parameter(v,.86-.21*f)
    p=base.interp(FRONT,t).lerp(base.interp(REAR,t),f)
    top=base.interp(base.OUTER,u)
    p+=(top-Vector(FRONT[0][1]).lerp(Vector(REAR[0][1]),f))*(1-t)
    crown=base.interp([(0,(0,0,0)),(.26,(12,3,0)),(.45,(17,4,0)),(.65,(7,2,0)),(1,(0,0,0))],v)
    p+=crown*math.sin(math.pi*f)
    return p

def side(u,v):
    aft=Vector((133,279.8,821.7)).lerp(Vector((208,259.8,754.3)),v)
    p=aft.lerp(base.interp(REAR,fold_parameter(v,.65)),u)
    p.x+=14*math.sin(math.pi*u)*math.sin(math.pi*v)
    p.z+=(-8*(1-v)+12*v)*math.sin(math.pi*u)
    return p

def reshape(s):
    cage=s.objects['Tool_R53NoseCage'];assert len(cage.data.vertices)==707
    original=[v.co.copy()*1000 for v in cage.data.vertices];edits={};rails=set()
    for sign in [-1,1]:
        def flip(p):return Vector((sign*p.x,p.y,p.z))
        for old,new,us in [(parent.cheek,cheek,base.U[5:]),(parent.side,side,SIDE_U)]:
            ids=[]
            for u in us:
                row=[]
                for v in base.T:
                    p=parent.upright(flip(old(u,v)))
                    idx=min(range(len(original)),key=lambda i:(original[i]-p).length_squared)
                    assert (original[idx]-p).length<.013,('r56 side mismatch',u,v,list(p))
                    q=parent.upright(flip(new(u,v)));edits[idx]=q;row.append(idx)
                ids.append(row)
            for i in range(len(ids)-1):rails.add(tuple(sorted((ids[i][5],ids[i+1][5]))))
        # Shared return boundary now descends below the mirror, rather than
        # sweeping far forward and leaving a broad hanging lower plate.
        ids=[]
        for v in base.T:
            p=parent.upright(flip(parent.side(1,v)))
            idx=min(range(len(original)),key=lambda i:(original[i]-p).length_squared);ids.append(idx)
        rails.update(tuple(sorted((a,b))) for a,b in zip(ids,ids[1:]))
    for idx,p in edits.items():cage.data.vertices[idx].co=p*.001
    attr=cage.data.attributes['crease_edge']
    for e in cage.data.edges:
        if tuple(sorted(e.vertices)) in rails:attr.data[e.index].value=.69
    cage.data.update();CHANGED.extend([cage.name,'Body_NoseAssembly'])
    # Refit the existing seven-column side-fairing cage to the raised head edge.
    boundary=[parent.upright(side(i/180,1)) for i in range(181)]
    boundary += [parent.upright(cheek(.28+.72*(1-i/180),1)) for i in range(1,181)]
    boundary.sort(key=lambda p:p.y);o=s.objects['Body_SideFairing'];seams=[]
    assert len(o.data.vertices)==77
    for row in range(3,11):
        p=o.data.vertices[row*7].co.copy()*1000
        a,b=next((a,b) for a,b in zip(boundary,boundary[1:]) if a.y<=p.y<=b.y)
        q=a.lerp(b,(p.y-a.y)/(b.y-a.y));q.z+=8;d=q-p
        for col,w in enumerate([1,.99,.83,.45,.15,.02,0]):o.data.vertices[row*7+col].co+=d*.001*w
        seams.append({'row':row,'before_mm':list(p),'after_mm':list(q)})
    o.data.update();CHANGED.append(o.name);bpy.context.view_layer.update()
    return {'changed_cage_points':len(edits),'front_boundary_mm':FRONT,'rear_return_mm':REAR,'side_seam':seams}

def main_path():
    half=[(0,785,895),(45,785,898),(60,786,901),(68,794,894),(73,811,871)]
    a,b,c,d=map(Vector,[(72,836,841),(72,869,808),(30,891,778),(0,893,778)])
    for j in range(19):
        t=j/18;half.append(tuple(a*(1-t)**3+b*3*t*(1-t)**2+c*3*t*t*(1-t)+d*t**3))
    shape=[Vector(p) for p in half]+[Vector((-p[0],p[1],p[2])) for p in reversed(half[1:-1])]
    return rounded_path(shape,r=3)

def fit_signals(s):
    tree=BVHTree.FromObject(s.objects['Body_NoseAssembly'],bpy.context.evaluated_depsgraph_get())
    report=[]
    for sign,label in [(-1,'L'),(1,'R')]:
        loc,n,idx,dist=tree.ray_cast(Vector((sign*2,.590,.854)),Vector((-sign,0,0)))
        assert loc is not None,'No side surface beneath indicator seat'
        delta=Vector((loc.x-sign*.209,-.090,.045))
        names=['Indicator_'+label]+['Indicator_'+stem+'_'+label for stem in ['Stem','Bulb','MountNut','Base']]
        for name in names:
            o=s.objects[name];m=o.matrix_world.copy();m.translation+=delta;o.matrix_world=m;CHANGED.append(name)
        lens=s.objects['Indicator_'+label];inv=lens.matrix_world.inverted()
        rear=min((lens.matrix_world@v.co).y for v in lens.data.vertices)
        joined=0
        for v in lens.data.vertices:
            p=lens.matrix_world@v.co
            if abs(p.y-rear)<.00001:
                p.y-=.0012;v.co=inv@p;joined+=1
        lens.data.update()
        report.append({'side':label,'surface_mm':[c*1000 for c in loc],'translation_mm':[c*1000 for c in delta],'lens_seating_depth_mm':1.2,'extended_rear_vertices':joined})
    bpy.context.view_layer.update();return report

def apply(s):
    assert s.get('revision')=='r56','Fresh committed r56 required'
    allowed={'Tool_R53NoseCage','Body_NoseAssembly','Body_SideFairing','Headlight_InnerMask'}
    allowed.update(o.name for o in s.objects if o.name.startswith(('Headlight_Position','Tool_R53PositionOpening_')))
    allowed.update('Indicator_'+side for side in ['L','R'])
    allowed.update('Indicator_'+stem+'_'+side for stem in ['Stem','Bulb','MountNut','Base'] for side in ['L','R'])
    protected={o.name:signature(o) for o in s.objects if o.name not in allowed}
    CHANGED.clear();base.CHANGED.clear()
    report={'side_shape':reshape(s)}
    # The main lens and optics retain their r56 geometry. Only the annular mask
    # and position lights are regenerated against the new outer side boundary.
    path=main_path();black=s.objects['Headlight_InnerMask'].data.materials[0]
    contours=mask_and_positions(s,path,black,s.objects['Headlight_Lens'].data.materials[0],s.objects['Headlight_Reflector'].data.materials[0])
    for name in set(base.CHANGED):
        o=s.objects[name];inv=o.matrix_world.inverted()
        for v in o.data.vertices:v.co=inv@(parent.upright(o.matrix_world@v.co*1000)*.001)
        o.data.update()
    CHANGED.extend(base.CHANGED);bpy.context.view_layer.update()
    report['signals']=fit_signals(s)
    for n in CHANGED:s.objects[n]['revision']='r57'
    for n,h in protected.items():assert signature(s.objects[n])==h,n
    report.update(changed=sorted(set(CHANGED)),protected_count=len(protected),protected_signatures=protected,
        position_boundaries_mm={k:[list(parent.upright(Vector(p))) for p in ps] for k,ps in contours.items()},acceptance='NOT_PASSED; reference-derived side refinement, no 1:1 certification')
    return report

def export(s,folder):
    folder.mkdir(parents=True,exist_ok=True)
    for name in sorted(set(CHANGED)):
        o=s.objects[name];me=o.data;attr=me.attributes.get('crease_edge')
        d={'name':name,'revision':'r57','units':'mm','vertices_mm':[[c*1000 for c in v.co] for v in me.vertices],'faces':[list(p.vertices) for p in me.polygons],'matrix_world':[list(r) for r in o.matrix_world],'creases':[v.value for v in attr.data] if attr else None,'materials':[m.name for m in me.materials],'material_indices':[p.material_index for p in me.polygons],'status':'REFERENCE_DERIVED_NOT_MEASURED'}
        (folder/(name+'_r57.json')).write_text(json.dumps(d,indent=2))


def mask_and_positions(s,path,black,glass,silver):
    positive=[Vector((103*a,777+29*a*a,904-31*max(0,(a-.72)/.28))) for a in [0,.25,.5,.72,.9,.98,1]]
    positive += [base.interp(base.OUTER,u) for u in base.U[1:6]]
    positive += [cheek(.28,v) for v in base.T[1:]]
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
    mask=base.solid(s,'Headlight_InnerMask',vv,ff,black,2.6)
    bpy.context.view_layer.update();snapshot=base.ray_snapshot(mask);contours={}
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
        base.solid(s,'Headlight_PositionLens_'+side,fv,ff,glass,1.2)
        bowl=[p-Vector((0,[2.8,4,8,10][min(i//N,3)],0)) for i,p in enumerate(fv)]
        ob=base.solid(s,'Headlight_PositionReflector_'+side,bowl,ff,silver,.8)
        for f in ob.data.polygons:f.use_smooth=False
        depths=[620,650,680,710,740,760,770,820,980]
        clip=[Vector((p.x,y,p.z)) for y in depths for p in boundary]
        cf=[tuple(reversed(range(N))),tuple(range((len(depths)-1)*N,len(depths)*N))]+[(r*N+i,r*N+(i+1)%N,(r+1)*N+(i+1)%N,(r+1)*N+i) for r in range(len(depths)-1) for i in range(N)]
        cutter=base.make_mesh(s,'Tool_R53PositionOpening_'+side,clip,cf,black,True)
        m=mask.modifiers.new('R57_PositionOpening_'+side,'BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=cutter
        outer=[];inner=[]
        for p in fv[:N]:
            a=p.copy();a.x=center.x+(p.x-center.x)*1.033;a.z=center.z+(p.z-center.z)*1.033;a.y-=.6
            b=p.copy();b.x=center.x+(p.x-center.x)*1.006;b.z=center.z+(p.z-center.z)*1.006;b.y-=.6
            outer.append(a);inner.append(b)
        base.solid(s,'Headlight_PositionSeat_'+side,outer+inner,[(i,(i+1)%N,N+(i+1)%N,N+i) for i in range(N)],black,3)
        contours[side]=[list(p) for p in fv[:N]]
    m=mask.modifiers.new('R57_PaintClearance','BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=s.objects['Tool_R49NoseJoint']
    m=mask.modifiers.new('R57_RecessWallFinish','REMESH');m.mode='VOXEL';m.voxel_size=.0004;m.use_smooth_shade=True
    m=mask.modifiers.new('R57_RecessEdgeRelax','SMOOTH');m.factor=.4;m.iterations=5
    from rebuild_front_junction_r50 import largest_component
    largest_component(mask)
    return contours
