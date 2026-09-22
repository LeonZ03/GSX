"""Reference-led crowned/faceted tank and coherent installation, fresh r58 only.

Construction coordinates are millimetres. No claim of measured tank dimensions.
"""
import bpy,bmesh,json,math
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from integrate_r47 import signature
V=Path(__file__).resolve().parents[1]
CHANGED=[]
YS=[-184,-180,-166,-148,-116,-82,-45,-8,36,78,117,145,152,158,166,202,240,279,312,334,340]
SHAPE=[(-184,823,52),(-166,833,64),(-148,848,79),(-116,880,112),(-82,914,132),(-45,938,151),(-8,956,176),(36,974,192),(78,982,199),(117,980,199),(145,977,192),(158,974,188),(166,970,185),(202,950,170),(240,923,146),(279,895,112),(312,863,82),(334,846,70),(340,842,65)]
XF=[0,.20,.46,.67,.74,.84,.98,1,.99,.90,.80,.76,.755,.76,.70,.55,.08,0]
ZF=[1,1,.997,.98,.962,.924,.847,.832,.813,.62,.36,.235,.169,.145,.120,.03,0,0]
YF=[0,0,0,.1,.2,.45,.65,.7,.8,.95,1,1,1,1,1,1,1,1]
CAP_Y=140.;CAP_Z=977.;CAP_SLOPE=-.14

def clamp(x):return max(0.,min(1.,x))
def ease(x):x=clamp(x);return x*x*(3-2*x)
def interp(path,t):
    if t<=path[0][0]:return Vector(path[0][1:])
    if t>=path[-1][0]:return Vector(path[-1][1:])
    for a,b in zip(path,path[1:]):
        if a[0]<=t<=b[0]:return Vector(a[1:]).lerp(Vector(b[1:]),(t-a[0])/(b[0]-a[0]))

def replace_mesh(o,vertices,faces):
    old=o.data;me=bpy.data.meshes.new(o.name+'_R59Control')
    me.from_pydata([p*.001 for p in vertices],[],faces);me.update()
    for m in old.materials:me.materials.append(m)
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    for f in me.polygons:f.use_smooth=True
    o.data=me;return me

def tank(s):
    o=s.objects['Body_Tank'];assert len(o.data.vertices)==120
    old=[v.co.copy()*1000 for v in o.data.vertices]
    floor=[(old[i*12].y,*old[i*12+11]) for i in range(10)]
    grid=[]
    for y in YS:
        h,w=interp(SHAPE,y);bottom=interp(floor,y);depth=h-bottom.z
        knee=interp([(-184,0,0),(-148,.25,0),(-116,.65,0),(-82,1,0),(-45,1,0),(-8,.8,0),(36,.5,0),(78,.2,0),(117,0,0),(340,0,0)],y)[0]
        row=[]
        for j,(xf,zf,yf) in enumerate(zip(XF,ZF,YF)):
            cut=[0,0,0,0,0,0,0,0,0,.025,.06,.07,.065,.04,.025,0,0,0][j]*knee
            p=Vector((w*(xf-cut),y+(bottom.y-y)*yf,bottom.z+depth*zf))
            # Sweep the front-face ridge forward as it descends into the knee
            # return. Each transverse track remains monotone between fixed ends.
            marker=[158,158,148,126,108,94,85,82,95,135,184,214,225,229,222,205,200,202][j]
            mb=interp(floor,158);rb=interp(floor,YS[0]);fb=interp(floor,YS[-1])
            oldmark=158+(mb.y-158)*yf
            back=YS[0]+(rb.y-YS[0])*yf;front=YS[-1]+(fb.y-YS[-1])*yf
            if y<=158:p.y=back+(marker-back)*(p.y-back)/(oldmark-back)
            else:p.y=marker+(front-marker)*(p.y-oldmark)/(front-oldmark)
            ridge=max(0,1-abs(y-158)/16)
            p.x+=ridge*[0,0,0,0,0,0,0,0,1,2.5,3.5,3,1,0,0,0,0,0][j]

            if j<=4:
                r=math.hypot(p.x,p.y-CAP_Y)
                land=1-ease((r-53)/40)
                p.z=p.z*(1-land)+(CAP_Z+CAP_SLOPE*(p.y-CAP_Y))*land
            row.append(p)
        grid.append(row)
    nr=len(grid);nc=len(grid[0]);verts=[p for row in grid for p in row]
    faces=[(r*nc+j,r*nc+j+1,(r+1)*nc+j+1,(r+1)*nc+j) for r in range(nr-1) for j in range(nc-1)]
    for r in [0,nr-1]:
        for j in range(nc//2-1):
            f=(r*nc+j,r*nc+j+1,r*nc+nc-2-j,r*nc+nc-1-j)
            faces.append(tuple(reversed(f)) if r==0 else f)
    me=replace_mesh(o,verts,faces);a=me.attributes.new('crease_edge','FLOAT','EDGE')
    for e in me.edges:
        r0,c0=divmod(e.vertices[0],nc);r1,c1=divmod(e.vertices[1],nc)
        value=0.
        if c0==c1:
            value={3:.10,7:.28,11:.12,13:.22}.get(c0,0)
            if r0<2 or r1>nr-3:value*=.4
        # An oblique shoulder-to-front face break, separate from the crown.
        if r0==r1 and r0==13 and min(c0,c1)>=4 and max(c0,c1)<=14:value=max(value,.44)
        a.data[e.index].value=value
    donor=s.objects['Tool_TankR47SurfaceNormals'];donor.data=me
    for target in [o,donor]:
        target.modifiers['Editable_Subdivision'].levels=target.modifiers['Editable_Subdivision'].render_levels=3
        obsolete=target.modifiers.get('Editable_RiderSeatInterface')
        if obsolete:target.modifiers.remove(obsolete)
        target['revision']='r59'
    for target in [o,donor]:
        tri=target.modifiers['Stable_Interface_Triangles'];tri.quad_method='FIXED';tri.ngon_method='CLIP'
    seat_tool=s.objects['Tool_RiderTankClearance']
    tri=seat_tool.modifiers.new('R59_StableSeatOperand','TRIANGULATE');tri.quad_method='FIXED';tri.ngon_method='CLIP'
    seat_tool['revision']='r59';CHANGED.append(seat_tool.name)
    o['control_cage_source']='reconstruction_v2/data/current_controls/Body_Tank_r59.json'
    o['tank_orientation_revision']='r59';o['acceptance']='NOT_PASSED'
    bpy.context.view_layer.update();CHANGED.extend([o.name,donor.name])
    return {'grid':[nr,nc],'crown_profile_mm':SHAPE,'cap_land':[CAP_Y,CAP_Z,CAP_SLOPE],'removed_legacy_seat_cut':'Editable_RiderSeatInterface used obsolete 48-point r10 seat; current 80-point rider clearance retained','design':'broad crown, side shoulder rail, distinct forward chamfer, rear knee hollow and narrow lower return'}

def fit_cap(s):
    donor=s.objects['Tool_TankR47SurfaceNormals'];tree=BVHTree.FromObject(donor,bpy.context.evaluated_depsgraph_get())
    hits=[]
    for y in [CAP_Y-10,CAP_Y,CAP_Y+10]:
        p,n,idx,d=tree.ray_cast(Vector((0,y*.001,1.5)),Vector((0,0,-1)))
        assert p is not None,'Missing cap land';hits.append(p)
    normal=Vector((1,0,0)).cross((hits[2]-hits[0]).normalized()).normalized()
    gasket=s.objects['FuelCap_Gasket'];poly=max(gasket.data.polygons,key=lambda p:p.area)
    oldn=(gasket.matrix_world.to_3x3()@poly.normal).normalized()
    if oldn.z<0:oldn=-oldn
    cap=s.objects['FuelCap'];oldc=sum((cap.matrix_world@v.co for v in cap.data.vertices),Vector())/len(cap.data.vertices)
    newc=hits[1]+normal*.0005
    rotation=oldn.rotation_difference(normal).to_matrix().to_4x4();tr=Matrix.Translation(newc)@rotation@Matrix.Translation(-oldc)
    for o in s.objects:
        if o.name.startswith(('FuelCap','Tool_FuelCap')):o.matrix_world=tr@o.matrix_world;CHANGED.append(o.name);o['revision']='r59'
    # The retained counterbore has radius 57.8 mm. Seat the rubber rim against
    # its wall and against the cap ring, instead of retaining a floating plug.
    gasket=s.objects['FuelCap_Gasket'];inv=gasket.matrix_world.inverted()
    points=[gasket.matrix_world@v.co for v in gasket.data.vertices]
    gc=sum(points,Vector())/len(points)
    top=max((p-gc).dot(normal) for p in points)
    for v,p in zip(gasket.data.vertices,points):
        a=(p-gc).dot(normal);radial=p-gc-normal*a
        p=gc+radial*(58.4/57.)+normal*(a+(.0004 if a>top-.00001 else 0))
        v.co=inv@p
    gasket.data.update()
    bpy.context.view_layer.update()
    return {'old_center_mm':list(oldc*1000),'new_center_mm':list(newc*1000),'old_normal':list(oldn),'new_normal':list(normal),'old_tilt_forward_deg':math.degrees(math.atan2(oldn.y,oldn.z)),'new_tilt_forward_deg':math.degrees(math.atan2(normal.y,normal.z)),'construction_seating_offset_mm':.5}


def densify_trim(s,o,tree):
    # Fit the evaluated boundary, not just six sparse control vertices.
    expected=[o.data.vertices[r*7].co.copy() for r in range(8)]
    for name,values in [('r59_u',[i//7 for i in range(56)]),('r59_v',[(i%7)/6 for i in range(56)])]:
        a=o.data.attributes.new(name,'FLOAT','POINT')
        for d,v in zip(a.data,values):d.value=v
    o.modifiers['Editable_Subdivision'].levels=o.modifiers['Editable_Subdivision'].render_levels=3
    states=[(m,m.show_viewport,m.show_render) for m in o.modifiers]
    for m,_,_ in states:
        if m.type!='SUBSURF':m.show_viewport=m.show_render=False
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)
    for m,a,b in states:m.show_viewport=a;m.show_render=b
    o.data=me;o.modifiers.remove(o.modifiers['Editable_Subdivision'])
    us=[a.value for a in me.attributes['r59_u'].data];vs=[a.value for a in me.attributes['r59_v'].data]
    original=[v.co.copy() for v in me.vertices]
    top=sorted([(us[i],p) for i,p in enumerate(original) if vs[i]<1e-6],key=lambda a:a[0])
    def old_top(u):
        for (a,p),(b,q) in zip(top,top[1:]):
            if a<=u<=b:return p.lerp(q,(u-a)/(b-a))
        return top[0][1] if u<top[0][0] else top[-1][1]
    witnesses=[]
    for i,p in enumerate(original):
        u=us[i];v=vs[i]
        if u>5.5 or v>=.67:continue
        r=min(6,int(u));target=expected[r].lerp(expected[r+1],u-r)
        hit,n,j,d=tree.ray_cast(Vector((.5,target.y,target.z)),Vector((-1,0,0)))
        if hit is None:continue
        target.x=hit.x+.004
        fade=1-ease((u-5.05)/.45)
        me.vertices[i].co=p+(target-old_top(u))*(1-ease(v/.67))*fade
        if v<1e-6 and u<=5.05:witnesses.append(list(target*1000))
    for f in me.polygons:f.use_smooth=True
    me.update();o['r59_trim_targets']=json.dumps(witnesses)
    m=o.modifiers.new('R59_ContinuousTrimTransition','SUBSURF');m.levels=m.render_levels=1
    bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_move_to_index(modifier=m.name,index=1)

def fit_trim(s):
    tree=BVHTree.FromObject(s.objects['Body_Tank'],bpy.context.evaluated_depsgraph_get())
    o=s.objects['Body_TankSideTrim'];assert len(o.data.vertices)==56
    rows=[]
    for r in range(6):
        old=o.data.vertices[r*7].co.copy();y=old.y;z=old.z
        p,n,j,d=tree.ray_cast(Vector((.5,y,z)),Vector((-1,0,0)))
        assert p is not None,('Missing tank/trim join',r)
        target=Vector((p.x+.0005,y,z+.008));delta=target-old
        for c,w in enumerate([1,.99,.91,.6,.25,.04,0]):o.data.vertices[r*7+c].co+=delta*w
        rows.append({'row':r,'before_mm':list(old*1000),'target_mm':list(target*1000)})
    o.data.update();o['revision']='r59';CHANGED.append(o.name)
    densify_trim(s,o,tree)
    # Preserve the existing tool object identity for all downstream joints.
    tool=s.objects['Tool_R47TankTrimClearance'];tool.data=bpy.data.meshes.new('R59TankLiveOffset');tool.modifiers.clear()
    ng=bpy.data.node_groups.new('R59_TankTrimLiveSurface','GeometryNodeTree');ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    inf=ng.nodes.new('GeometryNodeObjectInfo');inf.inputs['Object'].default_value=s.objects['Body_Tank'];inf.transform_space='ORIGINAL'
    normal=ng.nodes.new('GeometryNodeInputNormal');scale=ng.nodes.new('ShaderNodeVectorMath');scale.operation='SCALE';scale.inputs['Scale'].default_value=.0013
    pos=ng.nodes.new('GeometryNodeSetPosition');out=ng.nodes.new('NodeGroupOutput')
    ng.links.new(inf.outputs['Geometry'],pos.inputs['Geometry']);ng.links.new(normal.outputs['Normal'],scale.inputs[0]);ng.links.new(scale.outputs['Vector'],pos.inputs['Offset']);ng.links.new(pos.outputs['Geometry'],out.inputs[0])
    m=tool.modifiers.new('R59_LiveTankClearance','NODES');m.node_group=ng;tool['revision']='r59';tool['control_dependencies']='Body_Tank';CHANGED.append(tool.name)
    # Round off Boolean-created slivers, with an explicit finite-volume cleanup.
    m=o.modifiers.new('R59_TrimVolumeFinish','REMESH');m.mode='VOXEL';m.voxel_size=.0006;m.use_smooth_shade=True
    m=o.modifiers.new('R59_TrimSurfaceRelax','SMOOTH');m.factor=.22;m.iterations=3
    from finish_front_r51 import remove_small
    remove_small(o,200)
    bpy.context.view_layer.update();return rows

def apply(s):
    assert s.get('revision')=='r58','Fresh committed r58 required'
    allowed={'Body_Tank','Tool_TankR47SurfaceNormals','Body_TankSideTrim','Tool_R47TankTrimClearance','Tool_RiderTankClearance'}
    allowed.update(o.name for o in s.objects if o.name.startswith(('FuelCap','Tool_FuelCap')))
    protected={o.name:signature(o) for o in s.objects if o.name not in allowed};CHANGED.clear()
    report={'tank':tank(s),'cap':fit_cap(s),'trim':fit_trim(s)}
    for n,h in protected.items():assert signature(s.objects[n])==h,n
    report.update(changed=sorted(set(CHANGED)),protected_count=len(protected),protected_signatures=protected,acceptance='NOT_PASSED; reference-derived tank refinement, no dimensional/photo accuracy certification')
    return report

def export(s,folder):
    folder.mkdir(parents=True,exist_ok=True)
    for name in sorted(set(CHANGED)):
        o=s.objects[name];me=o.data;a=me.attributes.get('crease_edge')
        d={'name':name,'revision':'r59','units':'mm','vertices_mm':[[c*1000 for c in v.co] for v in me.vertices],'faces':[list(p.vertices) for p in me.polygons],'matrix_world':[list(r) for r in o.matrix_world],'creases':[v.value for v in a.data] if a else None,'materials':[m.name for m in me.materials],'material_indices':[p.material_index for p in me.polygons],'status':'REFERENCE_DERIVED_NOT_MEASURED'}
        (folder/(name+'_r59.json')).write_text(json.dumps(d,indent=2))
