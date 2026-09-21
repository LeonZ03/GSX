"""Joint r54 head revision: optical proportions, cheek sweep and upper width.
All coordinates are reference-derived construction values, not measurements.
"""
import bpy, math, json
from pathlib import Path
from mathutils import Vector
from integrate_r47 import signature
import rebuild_front_r53 as old
import rebuild_upper_head_r54 as upper
from rebuild_owner_shapes import rounded_path
from rebuild_front_junction_r50 import radial
V=Path(__file__).resolve().parents[1]
CHANGED=[]
REAR=[(0,(188,550,975)),(.26,(209,574,947)),(.45,(220,607,915)),(.65,(214,652,835)),(1,(191,702,758))]
FRONT=[(0,(183,760,913)),(.26,(173,785,873)),(.45,(151,824,829)),(.65,(129,859,787)),(1,(120,890,740))]

def upright(p):
    p=p.copy();a=max(0,min(1,(905-p.z)/115));b=max(0,min(1,(p.y-600)/170));w=(a*a*(3-2*a))*(b*b*(3-2*b))
    p.y-=40*w;p.z-=12*w
    return p

def cheek(u,v):
    f=(u-.28)/.72
    p=old.interp(FRONT,v).lerp(old.interp(REAR,v),f)
    top=old.interp(old.OUTER,u);base=Vector(FRONT[0][1]).lerp(Vector(REAR[0][1]),f)
    p+=(top-base)*(1-v)
    p.x+=9*math.sin(math.pi*f)*math.sin(math.pi*v)
    p.y+=3*math.sin(math.pi*f)*math.sin(math.pi*v)
    return p

def side(u,v):
    aft=Vector((133,279.8,821.7)).lerp(Vector((208,259.8,754.3)),v)
    p=aft.lerp(old.interp(REAR,v),u)
    p.x+=17*math.sin(math.pi*u)*math.sin(math.pi*v)
    p.z-=8*math.sin(math.pi*u)*(1-v)
    return p

def reshape_shell(s):
    cage=s.objects['Tool_R53NoseCage'];assert len(cage.data.vertices)==707
    before=[v.co.copy()*1000 for v in cage.data.vertices]
    pairs=[]
    for sign in [-1,1]:
        flip=lambda p:Vector((sign*p.x,p.y,p.z))
        for u in old.U:
            for v in old.BV:pairs.append((flip(upper.brow(u,v)),('brow',sign,u,v)))
        for u in old.U[5:]:
            for v in old.T:pairs.append((flip(old.cheek(u,v)),('cheek',sign,u,v)))
        for u in [0,.025,.1,.27,.47,.66,.83,.96,1]:
            for v in old.T:pairs.append((flip(old.side(u,v)),('side',sign,u,v)))
    base_cowl=upper.cowl
    def narrow_cowl(t,q):
        p=base_cowl(t,q);p.x*=.86;return p
    upper.cowl=narrow_cowl
    moves={}
    for p,(kind,sign,u,v) in pairs:
        idx=min(range(len(before)),key=lambda i:(before[i]-p).length_squared)
        assert (before[idx]-p).length<.012,('Unexpected r54 shell',kind,u,v)
        dest=upper.brow(u,v) if kind=='brow' else cheek(u,v) if kind=='cheek' else side(u,v)
        dest.x*=sign;moves[idx]=dest
    # Forehead bridge retains the bottom lip while narrowing its upper junction.
    for a in [-1,-.98,-.9,-.72,-.5,-.25,0,.25,.5,.72,.9,.98,1]:
        for v in old.BV:
            old_edge=base_cowl(0,1)+Vector((3,-1,-2))
            edge=old_edge.lerp(old.interp(old.OUTER,0),v)
            z1=904-31*max(0,(abs(a)-.72)/.28)
            p=Vector((a*edge.x,(788+(old_edge.y-788)*a*a)*(1-v)+(777+29*a*a)*v,(918+(old_edge.z-918)*a*a)*(1-v)+z1*v))
            idx=min(range(len(before)),key=lambda i:(before[i]-p).length_squared)
            assert (before[idx]-p).length<.012
            dest=p.copy();dest.x=a*upper.brow(0,v).x;moves[idx]=dest
    for i,p in moves.items():cage.data.vertices[i].co=p*.001
    # Preserve the moulded break where the upper cheek turns into the side return.
    rail=set()
    for sign in [-1,1]:
        ids=[]
        for v in old.T:
            p=old.interp(REAR,v);p.x*=sign
            idx=min(range(len(cage.data.vertices)),key=lambda i:(cage.data.vertices[i].co*1000-p).length_squared)
            assert (cage.data.vertices[idx].co*1000-p).length<.012
            ids.append(idx)
        rail.update(tuple(sorted((a,b))) for a,b in zip(ids,ids[1:]))
    attr=cage.data.attributes['crease_edge']
    for edge in cage.data.edges:
        if tuple(sorted(edge.vertices)) in rail:attr.data[edge.index].value=.55
    cage.data.update();CHANGED.extend(['Tool_R53NoseCage','Body_NoseAssembly'])
    for name in ['Body_WindscreenSeat','Windscreen','Windscreen_R54_UpperSeal']:
        o=s.objects[name]
        for v in o.data.vertices:v.co.x*=.86
        o.data.update();CHANGED.append(name)
    return {'changed_control_points':len(moves),'upper_width_factor':.86,'front_cheek_boundary_mm':FRONT,'rear_cheek_boundary_mm':REAR}

def fit_side_junction(s):
    o=s.objects['Body_SideFairing'];assert len(o.data.vertices)==77
    boundary=[upright(side(i/160,1)) for i in range(161)]
    boundary += [upright(cheek(.28+.72*(1-i/160),1)) for i in range(1,161)]
    boundary.sort(key=lambda p:p.y)
    edits=[]
    for row in range(3,11):
        p=o.data.vertices[row*7].co.copy()*1000
        matches=[(a,b) for a,b in zip(boundary,boundary[1:]) if a.y<=p.y<=b.y]
        assert matches,('No nose seam at side row',row,list(p))
        a,b=matches[0];target=a.lerp(b,(p.y-a.y)/(b.y-a.y))
        # The existing live offset cutter trims this shallow overlap to a seam.
        target.z+=8;delta=target-p
        for col,w in enumerate([1,.99,.83,.45,.15,.02,0]):
            o.data.vertices[row*7+col].co+=delta*.001*w
        edits.append({'row':row,'before_mm':list(p),'upper_control_mm':list(target)})
    o.data.update();CHANGED.append(o.name)
    return edits

def main_lamp(s,glass,silver,black):
    half=[(0,785,899),(60,786,901),(68,794,894),(73,811,871)]
    a,b,c,d=map(Vector,[(72,836,841),(72,869,794),(32,886,790),(0,887,790)])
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
    rows=[(895,59),(888,66),(879,68),(868,69),(857,69),(844,68),(830,63),(817,56),(806,42),(798,24)]
    cols=[-1,-.94,-.79,-.65,-.51,-.40,-.27,-.12,0,.12,.27,.40,.51,.65,.79,.94,1]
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
            relief=(1.2 if i%2 else -.6)*math.sin(math.pi*j/(len(rows)-1))*(1-u*u)
            vv.append(Vector((x,loc.y*1000-depth+relief,z)))
    C=len(cols);ff=[(j*C+i,j*C+i+1,(j+1)*C+i+1,(j+1)*C+i) for j in range(len(rows)-1) for i in range(C-1)]
    ref=old.solid(s,'Headlight_Reflector',vv,ff,silver,1.1)
    for f in ref.data.polygons:f.use_smooth=False
    front=[p-Vector((0,12,0)) for p in path]
    rear=[Vector((p.x*.62,711,850+(p.z-850)*.68)) for p in path]
    vv=front+rear+[Vector((0,711,850))]
    ff=[(i,(i+1)%N,N+(i+1)%N,N+i) for i in range(N)]+[(N+i,N+(i+1)%N,2*N) for i in range(N)]
    old.solid(s,'Headlight_Housing',vv,ff,black,2)
    # Move the retained socket/bulb/support together; the front shield is rebuilt.
    for name in ['Headlight_BulbSocket','Headlight_Bulb','Headlight_FilamentSupport']:
        o=s.objects[name];inv=o.matrix_world.inverted()
        for v in o.data.vertices:v.co=inv@(o.matrix_world@v.co+Vector((0,.009,.018)))
        o.data.update();CHANGED.append(name)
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
            ridge=min(8.,width*.29);shoulder=min(17.,width*.54)
            distances=[0,min(.6,width*.035),min(2.4,width*.13),ridge,ridge+min(.6,width*.035),shoulder,width*.74,width*.94,width]
            offsets=[0,-.2,.3,3.8,3.8,1.,-.5,0,0]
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
        m=mask.modifiers.new('R55_PositionOpening_'+side,'BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=cutter
        outer=[];inner=[]
        for p in fv[:N]:
            a=p.copy();a.x=center.x+(p.x-center.x)*1.033;a.z=center.z+(p.z-center.z)*1.033;a.y-=.6
            b=p.copy();b.x=center.x+(p.x-center.x)*1.006;b.z=center.z+(p.z-center.z)*1.006;b.y-=.6
            outer.append(a);inner.append(b)
        old.solid(s,'Headlight_PositionSeat_'+side,outer+inner,[(i,(i+1)%N,N+(i+1)%N,N+i) for i in range(N)],black,3)
        contours[side]=[list(p) for p in fv[:N]]
    m=mask.modifiers.new('R55_PaintClearance','BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=s.objects['Tool_R49NoseJoint']
    m=mask.modifiers.new('R55_RecessWallFinish','REMESH');m.mode='VOXEL';m.voxel_size=.0004;m.use_smooth_shade=True
    m=mask.modifiers.new('R55_RecessEdgeRelax','SMOOTH');m.factor=.4;m.iterations=5
    from rebuild_front_junction_r50 import largest_component
    largest_component(mask)
    bpy.context.view_layer.update();ref=old.ray_snapshot(s.objects['Headlight_Reflector'])
    for j,(z,w) in enumerate([(880,62),(855,63),(825,53)]):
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
    assert s.get('revision')=='r54','Fresh committed r54 required'
    allowed={'Tool_R53NoseCage','Body_NoseAssembly','Body_WindscreenSeat','Windscreen','Body_SideFairing'}
    allowed.update(o.name for o in s.objects if o.name.startswith(('Headlight_','Windscreen_R53_','Windscreen_R54_','Tool_R53PositionOpening_')))
    protected={o.name:signature(o) for o in s.objects if o.name not in allowed}
    paint=s.objects['Body_NoseCheek'].data.materials[0];glass=s.objects['Headlight_Lens'].data.materials[0]
    black=s.objects['Headlight_InnerMask'].data.materials[0];silver=s.objects['Headlight_Reflector'].data.materials[0]
    old.CHANGED.clear();upper.CHANGED.clear()
    report={'shell':reshape_shell(s)}
    report['side_junction']=fit_side_junction(s)
    path=main_lamp(s,glass,silver,black)
    report['main_lamp_boundary_mm']=[list(p) for p in path]
    report['position_lamp_boundaries_mm']=mask_and_positions(s,path,black,glass,silver)
    for name in sorted(set(CHANGED+old.CHANGED)):
        if name=='Body_SideFairing':continue
        o=s.objects[name];inv=o.matrix_world.inverted()
        for v in o.data.vertices:v.co=inv@(upright(o.matrix_world@v.co*1000)*.001)
        o.data.update()
    report['main_lamp_boundary_mm']=[list(upright(p)) for p in path]
    report['position_lamp_boundaries_mm']={k:[list(upright(Vector(p))) for p in ps] for k,ps in report['position_lamp_boundaries_mm'].items()}
    report['upright_adjustment']='Joint continuous field on lower head; up to 40 mm rearward and 12 mm down, visual construction values'
    bpy.context.view_layer.update();report['upper_mounts']=upper.mounts(s,paint,black)
    CHANGED.extend(old.CHANGED);CHANGED.extend(upper.CHANGED)
    bpy.context.view_layer.update()
    for n,h in protected.items():assert signature(s.objects[n])==h,n
    for n in set(CHANGED):s.objects[n]['revision']='r55'
    report.update(changed=sorted(set(CHANGED)),protected_count=len(protected),protected_signatures=protected,acceptance='NOT_PASSED; reference review required across all supplied angles')
    return report

def export(s,folder):
    folder.mkdir(parents=True,exist_ok=True)
    for n in sorted(set(CHANGED)):
        o=s.objects[n];me=o.data;a=me.attributes.get('crease_edge')
        d={'name':n,'revision':'r55','units':'mm','vertices_mm':[[c*1000 for c in v.co] for v in me.vertices],'faces':[list(p.vertices) for p in me.polygons],'matrix_world':[list(r) for r in o.matrix_world],'creases':[v.value for v in a.data] if a else None,'materials':[m.name for m in me.materials],'material_indices':[p.material_index for p in me.polygons],'status':'REFERENCE_DERIVED_NOT_MEASURED'}
        (folder/(n+'_r55.json')).write_text(json.dumps(d,indent=2))
