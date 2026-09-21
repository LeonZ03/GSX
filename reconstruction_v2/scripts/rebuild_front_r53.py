"""Rebuild the front as a continuous quad patch network with real crease rails.
Fresh r52 parent only. Preview-derived shapes are not measured dimensions.
"""
import bpy,bmesh,math,json,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
from rebuild_owner_shapes import rounded_path
from rebuild_front_junction_r50 import radial
from integrate_r47 import signature
V=Path(__file__).resolve().parents[1]
CHANGED=[]

def interp(stations,t):
    if t<=stations[0][0]:return Vector(stations[0][1])
    if t>=stations[-1][0]:return Vector(stations[-1][1])
    for (a,p),(b,q) in zip(stations,stations[1:]):
        if a<=t<=b:return Vector(p).lerp(Vector(q),(t-a)/(b-a))

U=[0,.02,.06,.14,.22,.28,.30,.38,.52,.66,.80,.94,.98,1]
T=[0,.025,.10,.26,.42,.45,.48,.65,.82,.965,1]
BV=[0,.025,.10,.26,.48,.72,.90,.975,1]
INNER=[(0,(75,770,904)),(.22,(101,708,906)),(.42,(116,676,934)),(.68,(130,644,969)),(1,(144,613,1005))]
OUTER=[(0,(103,806,873)),(.28,(183,760,913)),(.66,(212,652,958)),(1,(188,550,975))]
FRONT=[(0,(183,760,913)),(.26,(168,786,866)),(.45,(148,826,810)),(.65,(133,857,758)),(1,(142,881,713))]
REAR=[(0,(188,550,975)),(.26,(209,574,947)),(.45,(220,607,915)),(.65,(214,652,815)),(1,(166,727,705))]

def brow(u,v):
    p=interp(INNER,u).lerp(interp(OUTER,u),v)
    p.y+=3*math.sin(math.pi*v)*math.sin(math.pi*u)
    return p

def cheek(u,v):
    f=(u-.28)/.72
    p=interp(FRONT,v).lerp(interp(REAR,v),f)
    top=interp(OUTER,u);base=Vector(FRONT[0][1]).lerp(Vector(REAR[0][1]),f)
    p+=(top-base)*(1-v)
    p.x+=7*math.sin(math.pi*f)*math.sin(math.pi*v)
    # The support loops around v=.45 preserve the long shoulder break.
    p.y+=3*math.sin(math.pi*f)*math.sin(math.pi*v)
    return p

def side(u,v):
    aft=Vector((133,279.8,821.7)).lerp(Vector((208,259.8,754.3)),v)
    p=aft.lerp(interp(REAR,v),u)
    p.x+=17*math.sin(math.pi*u)*math.sin(math.pi*v)
    p.z-=8*math.sin(math.pi*u)*(1-v)
    return p

def make_mesh(s,name,vs,fs,mat,hide=False,clear=True):
    me=bpy.data.meshes.new(name+'_R53')
    o=s.objects.get(name)
    if o is None:
        o=bpy.data.objects.new(name,me);s.collection.children['Collection_FrontEnd'].objects.link(o)
    me.from_pydata([Vector(p)*.001 for p in vs],[],fs);me.update()
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    for f in me.polygons:f.use_smooth=True
    me.materials.append(mat);o.data=me;o.matrix_world=Matrix.Identity(4)
    if clear:o.modifiers.clear()
    o.hide_render=hide;o.hide_set(hide)
    if hide:o['export_exclude']=True
    o['revision']='r53';CHANGED.append(name)
    return o

def solid(s,name,front,faces,mat,depth=1.5,hide=False):
    # Identical triangulation on both skins prevents opposite-diagonal crossing.
    tri=[(f[0],f[i],f[i+1]) for f in faces for i in range(1,len(f)-1)]
    counts={}
    for f in tri:
        for a,b in zip(f,f[1:]+f[:1]):
            key=tuple(sorted((a,b)));counts[key]=counts.get(key,0)+1
    n=len(front);vs=list(front)+[Vector(p)-Vector((0,depth,0)) for p in front]
    fs=tri+[tuple(n+i for i in reversed(f)) for f in tri]
    fs += [(a,a+n,b+n,b) for (a,b),count in counts.items() if count==1]
    return make_mesh(s,name,vs,fs,mat,hide)

def nose(s,paint):
    vs=[];fs=[];index={};creases={};regions={}
    def vid(p):
        # Float Vector arithmetic varies by microns across matching patch edges.
        for i,q in enumerate(vs):
            if max(abs(float(p[k])-q[k]) for k in range(3))<.002:return i
        key=tuple(round(float(c),5) for c in p)
        if key not in index:index[key]=len(vs);vs.append(list(p))
        return index[key]
    def grid(name,rows,crease_cols=(),crease_rows=()):
        ids=[[vid(p) for p in row] for row in rows];regions[name]=[min(min(r) for r in ids),max(max(r) for r in ids)]
        for i in range(len(ids)-1):
            for j in range(len(ids[0])-1):fs.append((ids[i][j],ids[i+1][j],ids[i+1][j+1],ids[i][j+1]))
        for j in crease_cols:
            for i in range(len(ids)-1):creases[tuple(sorted((ids[i][j],ids[i+1][j])))]=.72
        for i in crease_rows:
            for j in range(len(ids[0])-1):creases[tuple(sorted((ids[i][j],ids[i][j+1])))]=.62
    for sign,label in [(1,'R'),(-1,'L')]:
        flip=lambda p:Vector((p.x*sign,p.y,p.z))
        grid('brow_'+label,[[flip(brow(u,v)) for v in BV] for u in U],crease_cols=[len(BV)-1])
        grid('cheek_'+label,[[flip(cheek(u,v)) for v in T] for u in U[5:]],crease_cols=[5])
        grid('return_'+label,[[flip(side(u,v)) for v in T] for u in [0,.025,.1,.27,.47,.66,.83,.96,1]],crease_cols=[5])
    # Connect at the shaped forehead, leaving two separate painted lower tips.
    rows=[]
    for a in [-1,-.98,-.9,-.72,-.5,-.25,0,.25,.5,.72,.9,.98,1]:
        row=[]
        for v in BV:
            endpoint=brow(0,v);x=a*endpoint.x
            z0=910-6*max(0,(abs(a)-.72)/.28);z1=904-31*max(0,(abs(a)-.72)/.28)
            z=(1-v)*z0+v*z1
            cy=758*(1-v)+777*v
            y=cy+(endpoint.y-cy)*abs(a)**2
            row.append((x,y,z))
        rows.append(row)
    grid('forehead_bridge',rows,crease_cols=[len(BV)-1])
    o=make_mesh(s,'Tool_R53NoseCage',vs,fs,paint,True)
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    front=[f for f in bm.faces if abs(f.calc_center_median().x)<.06 and f.calc_center_median().y>.75]
    if sum(f.normal.y*f.calc_area() for f in front)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    bm.to_mesh(o.data);bm.free()
    attr=o.data.attributes.new('crease_edge','FLOAT','EDGE')
    edgecounts={}
    for f in o.data.polygons:
        for k in f.edge_keys:edgecounts[tuple(sorted(k))]=edgecounts.get(tuple(sorted(k)),0)+1
    for e in o.data.edges:
        key=tuple(sorted(e.vertices));attr.data[e.index].value=creases.get(key,.75 if edgecounts.get(key)==1 else 0)
    m=o.modifiers.new('R53_SurfaceSubdivision','SUBSURF');m.levels=m.render_levels=2
    m=o.modifiers.new('R53_MouldedWall','SOLIDIFY');m.thickness=.003;m.offset=-1;m.use_even_offset=True;m.thickness_clamp=2
    # The assembly keeps its identity so all existing live seam tools still work.
    out=s.objects['Body_NoseAssembly'];out.modifiers.clear()
    ng=bpy.data.node_groups.new('R53_FlowAlignedFrontShell','GeometryNodeTree');ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    n=ng.nodes.new('GeometryNodeObjectInfo');n.inputs['Object'].default_value=o;n.transform_space='ORIGINAL'
    end=ng.nodes.new('NodeGroupOutput');ng.links.new(n.outputs['Geometry'],end.inputs[0])
    m=out.modifiers.new('R53_ContinuousQuadShell','NODES');m.node_group=ng
    out['control_dependencies']='Tool_R53NoseCage';CHANGED.append(out.name)
    # Existing inner liner rises with the new upper shoulder; its inner edge stays.
    panel=s.objects['Cockpit_InnerPanel'];assert len(panel.data.vertices)==42
    for i in range(6):
        old=panel.data.vertices[i*7+6].co*1000;u=max(0,min(1,(old.y-279.8)/(550-279.8)))
        target=side(u,0);target.y-=1.5;delta=target-old
        for j in range(7):panel.data.vertices[i*7+j].co+=delta*.001*(j/6)**1.5
    panel.data.update()
    from finish_front_r51 import remove_small
    remove_small(panel,10000)
    CHANGED.append(panel.name)
    return {'cage_vertices':len(vs),'cage_quads':len(fs),'regions':regions,'creases':len(creases),'construction':'forehead bridge, two swept brows, two folded cheeks and two rear returns; lower painted tips separate'}

def ray_snapshot(o):
    from mathutils.bvhtree import BVHTree
    dg=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dg);me=ev.to_mesh()
    tree=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[list(f.vertices) for f in me.polygons])
    ev.to_mesh_clear()
    class Snapshot:
        def ray_cast(self,start,direction):
            loc,normal,idx,dist=tree.ray_cast(start,direction)
            return loc is not None,loc,normal,idx
    return Snapshot()
def mask_and_lamps(s,black,glass,silver):
    lens=s.objects['Headlight_Lens'];N=(len(lens.data.vertices)//2-1)//5
    path=[lens.matrix_world@v.co*1000 for v in lens.data.vertices[:N]]
    positive=[Vector((103*a,777+29*a*a,904-31*max(0,(a-.72)/.28))) for a in [0,.25,.5,.72,.9,.98,1]]
    positive += [interp(OUTER,u) for u in U[1:6]]
    positive += [cheek(.28,v) for v in T[1:]]
    positive += [Vector((98,889,774)),Vector((60,896,758)),Vector((0,900,751))]
    outline=positive+[Vector((-p.x,p.y,p.z)) for p in reversed(positive[1:-1])]
    k=192;vv=[];inside=[];outside=[]
    for i in range(k):
        ang=i*math.tau/k;ri,yi=radial(path,ang,833);ro,yo=radial(outline,ang,833)
        if ro<ri+3:raise RuntimeError('Insufficient lamp frame at '+str(i))
        inside.append(Vector(((ri+1.4)*math.cos(ang),yi-4,833+(ri+1.4)*math.sin(ang))))
        outside.append(Vector(((ro+.5)*math.cos(ang),yo-6,833+(ro+.5)*math.sin(ang))))
    for t in [0,.04,.15,.45,.80,1]:
        vv += [a.lerp(b,t)+Vector((0,-2*math.sin(math.pi*t),0)) for a,b in zip(inside,outside)]
    ff=[(r*k+i,r*k+(i+1)%k,(r+1)*k+(i+1)%k,(r+1)*k+i) for r in range(5) for i in range(k)]
    mask=solid(s,'Headlight_InnerMask',vv,ff,black,2.6)
    bpy.context.view_layer.update();ev=ray_snapshot(mask)
    optical=[]
    for sign,label in [(-1,'L'),(1,'R')]:
        boundary=rounded_path([(sign*176,0,898),(sign*105,0,864),(sign*96,0,804)],r=3)
        cen=sum(boundary,Vector())/len(boundary);K=len(boundary);fv=[]
        for t in [1,.92,.6,.25]:
            for p in boundary:
                q=cen.lerp(p,t);hit,loc,normal,idx=ev.ray_cast(Vector((q.x*.001,2,q.z*.001)),Vector((0,-1,0)))
                if not hit:raise RuntimeError('Position lens outside black frame '+str(q))
                q.y=loc.y*1000+1.2;fv.append(q)
        q=cen.copy();hit,loc,normal,idx=ev.ray_cast(Vector((q.x*.001,2,q.z*.001)),Vector((0,-1,0)))
        if not hit:raise RuntimeError('Position lens center outside frame')
        q.y=loc.y*1000+1.2;fv.append(q)
        ff=[(r*K+i,r*K+(i+1)%K,(r+1)*K+(i+1)%K,(r+1)*K+i) for r in range(3) for i in range(K)]+[(3*K+i,3*K+(i+1)%K,4*K) for i in range(K)]
        solid(s,'Headlight_PositionLens_'+label,fv,ff,glass,1.2)
        bowl=[]
        for j,p in enumerate(fv):
            depth=[2.8,4,8,10][min(j//K,3)]
            bowl.append(p-Vector((0,depth,0)))
        ob=solid(s,'Headlight_PositionReflector_'+label,bowl,ff,silver,.8)
        for f in ob.data.polygons:f.use_smooth=False
        # Actual holes behind the glazing, with a separate narrow housing lip.
        clip=[Vector((p.x,y,p.z)) for y in [620,970] for p in boundary]
        cf=[tuple(reversed(range(K))),tuple(range(K,2*K))]+[(i,(i+1)%K,(i+1)%K+K,i+K) for i in range(K)]
        cutter=make_mesh(s,'Tool_R53PositionOpening_'+label,clip,cf,black,True)
        m=mask.modifiers.new('R53_PositionOpening_'+label,'BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=cutter
        outer=[];inner=[]
        for p in fv[:K]:
            a=p.copy();a.x=cen.x+(p.x-cen.x)*1.035;a.z=cen.z+(p.z-cen.z)*1.035;a.y-=.6
            b=p.copy();b.x=cen.x+(p.x-cen.x)*1.008;b.z=cen.z+(p.z-cen.z)*1.008;b.y-=.6
            outer.append(a);inner.append(b)
        solid(s,'Headlight_PositionSeat_'+label,outer+inner,[(i,(i+1)%K,K+(i+1)%K,K+i) for i in range(K)],black,3.0)
        optical.append({'side':label,'outline_mm':[list(p) for p in boundary]})
    m=mask.modifiers.new('R53_PaintClearance','BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=s.objects['Tool_R49NoseJoint']
    # Consolidate only the inner recess after its two optical openings and paint cut.
    m=mask.modifiers.new('R53_RecessWallFinish','REMESH');m.mode='VOXEL';m.voxel_size=.0005;m.use_smooth_shade=True
    m=mask.modifiers.new('R53_RecessEdgeRelax','SMOOTH');m.factor=.10;m.iterations=2
    from rebuild_front_junction_r50 import largest_component
    largest_component(mask)
    m=mask.modifiers.new('R53_RecessMicroWeld','WELD');m.merge_threshold=.000002
    m=mask.modifiers.new('R53_RecessSurfaceReduction','DECIMATE');m.ratio=.35
    # Three real small shelves split the existing bowl, sitting behind the glass.
    bpy.context.view_layer.update();reflector=ray_snapshot(s.objects['Headlight_Reflector'])
    for j,(z,w) in enumerate([(864,65),(837,73),(803,54)]):
        rows=[]
        for zz in [z-.65,z+.65]:
            row=[]
            for i in range(25):
                x=-w+2*w*i/24;hit,loc,n,idx=reflector.ray_cast(Vector((x*.001,2,zz*.001)),Vector((0,-1,0)))
                if not hit:raise RuntimeError('Optical shelf is outside reflector')
                row.append(Vector((x,loc.y*1000+.55,zz)))
            rows.append(row)
        solid(s,'Headlight_OpticShelf_'+str(j),rows[0]+rows[1],[(i,i+1,26+i,25+i) for i in range(24)],silver,.5)
    return optical

def fasteners(s,paint,black,silver):
    from mathutils.bvhtree import BVHTree
    deps=bpy.context.evaluated_depsgraph_get();obj=s.objects['Body_NoseAssembly'].evaluated_get(deps)
    surf=BVHTree.FromObject(obj,deps)
    from rebuild_owner_structure import init
    b=init(s);b.M['r53black']=black;b.M['r53silver']=silver
    for sign,label in [(-1,'L'),(1,'R')]:
        for j,u in enumerate([.43,.84]):
            p=brow(u,.16);p.x*=sign
            du=brow(min(1,u+.002),.16)-brow(max(0,u-.002),.16)
            dv=brow(u,.17)-brow(u,.15);normal=du.cross(dv).normalized();normal.x*=sign
            if normal.y<0:normal=-normal
            loc,norm,idx,dist=surf.find_nearest(p*.001)
            if loc is None or dist>.012:raise RuntimeError('Fastener failed surface attachment')
            p=loc*1000;normal=norm
            if normal.y<0:normal=-normal
            for suffix,radius,length,offset,mat in [('Grommet',7.2,3,-.3,'r53black'),('Washer',5.5,1.1,1.1,'r53silver'),('Bolt',3.6,2.0,2.2,'r53silver')]:
                n='Windscreen_R53_'+label+'_'+str(j)+'_'+suffix
                b.cyl(n,p+normal*offset,radius,length,mat,normal,6 if suffix=='Bolt' else 32,.25)
                CHANGED.append(n)

def apply(s):
    assert s.get('revision')=='r52','Read the committed r52 source before applying'
    assert 'Tool_R53NoseCage' not in s.objects,'Do not repeat a candidate in the same scene'
    allowed={'Body_NoseAssembly','Cockpit_InnerPanel','Headlight_InnerMask','Headlight_PositionLens_L','Headlight_PositionLens_R','Headlight_PositionReflector_L','Headlight_PositionReflector_R'}
    protected={o.name:signature(o) for o in s.objects if o.name not in allowed}
    paint=s.objects['Body_NoseCheek'].data.materials[0];black=s.objects['Headlight_InnerMask'].data.materials[0]
    glass=s.objects['Headlight_Lens'].data.materials[0];silver=s.objects['Headlight_Reflector'].data.materials[0]
    report={'shell':nose(s,paint)}
    bpy.context.view_layer.update()
    report['position_optics']=mask_and_lamps(s,black,glass,silver)
    fasteners(s,paint,black,silver)
    bpy.context.view_layer.update()
    for n,h in protected.items():
        if n not in s.objects or signature(s.objects[n])!=h:raise RuntimeError('Protected source changed '+n)
    report.update(changed=sorted(set(CHANGED)),protected_signatures=protected,protected_count=len(protected),acceptance='NOT_PASSED until visual review; dimensions are preview-derived estimates')
    return report

def export(s,folder):
    folder.mkdir(parents=True,exist_ok=True)
    for n in sorted(set(CHANGED)):
        o=s.objects[n]
        if o.type!='MESH':continue
        me=o.data;attr=me.attributes.get('crease_edge')
        data={'name':n,'revision':'r53','units':'mm','vertices_mm':[[float(c)*1000 for c in v.co] for v in me.vertices],'faces':[list(f.vertices) for f in me.polygons],'matrix_world':[list(r) for r in o.matrix_world],'crease_edge':[v.value for v in attr.data] if attr else None,'materials':[m.name for m in me.materials],'material_indices':[f.material_index for f in me.polygons],'status':'VISUAL_ESTIMATE_NOT_PASSED'}
        (folder/(n+'_r53.json')).write_text(json.dumps(data,indent=2))
