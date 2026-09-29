"""r65 mechanical candidate. apply(scene) only; never opens/saves a .blend.

Photo shaped construction in millimetres, scene units metres. Preserve all
object identities used by existing constraints/booleans. Not measured CAD.
"""
import math
from math import sin, cos, pi, exp, atan2
import bpy
import bmesh
from mathutils import Vector, Matrix

MM = .001
_SCENE = None
_CHANGED = set()
_CREATED = set()
_CONTACT = []
_PAIRS = []
_NOTES = []


def _obj(name):
    return _SCENE.objects[name]


def _mesh(name, verts, faces, ref, smooth=False, bevel=0):
    old = bpy.data.objects.get(name)
    source = bpy.data.objects.get(ref) if isinstance(ref, str) else ref
    mats = list(source.data.materials) if source and hasattr(source.data, 'materials') else []
    me = bpy.data.meshes.new(name + '_R65')
    me.from_pydata([Vector(v)*MM for v in verts], [], faces)
    me.update()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me); bm.free()
    if old:
        if old.type != 'MESH':
            raise TypeError('Refusing to replace nonmesh ' + name)
        old.modifiers.clear()
        old.data = me
        old.matrix_world = Matrix.Identity(4)
        _CHANGED.add(name)
        ob = old
    else:
        ob = bpy.data.objects.new(name, me)
        col = source.users_collection[0] if source and source.users_collection else _SCENE.collection
        col.objects.link(ob)
        _CREATED.add(name)
    for m in mats: me.materials.append(m)
    for p in me.polygons: p.use_smooth = smooth
    ob.hide_render = False; ob.hide_viewport = False; ob.hide_set(False)
    ob['mechanical_r65'] = 'photo-shaped construction; not measured'
    if bevel:
        mod = ob.modifiers.new('R65_cast_edge_radius', 'BEVEL')
        mod.width = bevel*MM; mod.segments = 3
        mod.affect = 'EDGES'; mod.limit_method = 'ANGLE'
    return ob


def _retire(name):
    ob = bpy.data.objects.get(name)
    if ob:
        ob.hide_render = True; ob.hide_viewport = True; ob.hide_set(True)
        ob['r65_retired'] = 'replaced by explicit r65 assembly'
        _CHANGED.add(name)


def _bounds(ob):
    pts = [ob.matrix_world@Vector(v)*1000 for v in ob.bound_box]
    return Vector(tuple(min(p[i] for p in pts) for i in range(3))), Vector(tuple(max(p[i] for p in pts) for i in range(3)))


def _surface_hit(name, origin_mm, direction):
    bpy.context.view_layer.update()
    ob=_obj(name).evaluated_get(bpy.context.evaluated_depsgraph_get())
    inv=ob.matrix_world.inverted()
    hit,p,n,index=ob.ray_cast(inv@(Vector(origin_mm)*MM),(inv.to_3x3()@Vector(direction)).normalized())
    if not hit: raise RuntimeError('Required mating surface ray missed: '+name)
    return (ob.matrix_world@p)*1000


def _cylinder(name, a, b, radius, ref, n=32):
    a,b=Vector(a),Vector(b); axis=(b-a).normalized()
    seed=Vector((0,0,1)) if abs(axis.z)<.9 else Vector((0,1,0))
    u=axis.cross(seed).normalized(); v=axis.cross(u).normalized()
    vs=[p+radius*(cos(2*pi*j/n)*u+sin(2*pi*j/n)*v) for p in (a,b) for j in range(n)]
    fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    fs += [(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)]
    ob=_mesh(name,vs,fs,ref,False)
    for f in ob.data.polygons[2:]: f.use_smooth=True
    return ob


def _plate(name, yz, x0, x1, ref, bevel=.5):
    n=len(yz)
    vs=[(x,y,z) for x in (x0,x1) for y,z in yz]
    fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    fs += [(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)]
    return _mesh(name,vs,fs,ref,False,bevel)


def _tube(name, points, radius, ref, n=12):
    pts=[Vector(p) for p in points]; vs=[]
    for j,p in enumerate(pts):
        tangent=(pts[min(j+1,len(pts)-1)]-pts[max(0,j-1)]).normalized()
        seed=Vector((1,0,0)) if abs(tangent.x)<.9 else Vector((0,0,1))
        u=tangent.cross(seed).normalized(); v=tangent.cross(u).normalized()
        r=radius[j] if isinstance(radius,(list,tuple)) else radius
        vs.extend(p+r*(cos(2*pi*k/n)*u+sin(2*pi*k/n)*v) for k in range(n))
    fs=[tuple(reversed(range(n))),tuple((len(pts)-1)*n+k for k in range(n))]
    fs += [(j*n+k,j*n+(k+1)%n,(j+1)*n+(k+1)%n,(j+1)*n+k) for j in range(len(pts)-1) for k in range(n)]
    return _mesh(name,vs,fs,ref,True)


def _boolean_holes(ob, holes, axis='X'):
    # One disconnected cutter mesh, one boolean; its planar faces are never
    # smooth shaded. The cutter is removed once the result is baked to source.
    verts=[]; faces=[]; n=16
    for cx,cy,cz,r,depth in holes:
        off=len(verts)
        for xx in (cx-depth/2,cx+depth/2):
            verts.extend((xx,cy+r*cos(2*pi*k/n),cz+r*sin(2*pi*k/n)) for k in range(n))
        faces += [tuple(off+k for k in reversed(range(n))),tuple(off+n+k for k in range(n))]
        faces += [(off+k,off+(k+1)%n,off+n+(k+1)%n,off+n+k) for k in range(n)]
    cutter=_mesh('R65_TMP_HoleTool',verts,faces,ob)
    mod=ob.modifiers.new('R65_real_drilled_holes','BOOLEAN'); mod.operation='DIFFERENCE'; mod.solver='EXACT'; mod.object=cutter
    bpy.context.view_layer.update()
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=bpy.data.meshes.new_from_object(ev)
    ob.modifiers.clear(); ob.data=me
    for p in me.polygons: p.use_smooth=False
    bpy.data.objects.remove(cutter,do_unlink=True)
    _CREATED.discard('R65_TMP_HoleTool'); _CHANGED.discard('R65_TMP_HoleTool')


def _wheel(label,y,z,dx,disc_r):
    # Five Y-shaped cast spokes, with broad hub roots, two rim feet and a
    # longitudinal recessed channel on either visible face. Each is one shell.
    for k in range(10): _retire('Spoke_'+label+'_%02d'%k)
    outline=[(31,-.29),(75,-.16),(132,-.17),(181,-.24),(218,-.28),
             (221,-.22),(189,-.16),(161,-.055),(149,.005),
             (177,.12),(219,.21),(222,.27),(180,.22),(132,.13),(77,.15),(31,.29)]
    for k in range(5):
        phase=2*pi*k/5+.04
        yz=[(y+r*sin(phase+a),z+r*cos(phase+a)) for r,a in outline]
        vs=[]
        for side in (-1,1):
            for r,a in outline:
                depth=(18 if label=='Front' else 24)*(1-.58*(r-31)/191)
                vs.append((side*depth,y+r*sin(phase+a),z+r*cos(phase+a)))
        n=len(outline)
        fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)]
        name='Spoke_'+label+'_R65_%02d'%k
        ob=_mesh(name,vs,fs,'Wheel_'+label,False,.9)
        for target in ('Hub_'+label,'Wheel_'+label): _CONTACT.append((name,target))
        # Concave top strip creates a visible casting channel, integrated via
        # a real shallow boolean groove; no separate floating decorative rods.
        for side in (-1,1):
            groove=[]
            for offset in (-1.6,3.5):
                for r,wide in [(60,-2.4),(125,-2.0),(133,0),(125,2.0),(60,2.4),(54,0)]:
                    depth=(18 if label=='Front' else 24)*(1-.58*(r-31)/191)
                    groove.append((side*(depth+offset),y+r*sin(phase)+wide*cos(phase),z+r*cos(phase)-wide*sin(phase)))
            cutter=_mesh('R65_TMP_SpokeGroove',groove,[(5,4,3,2,1,0),(6,7,8,9,10,11)]+[(j,(j+1)%6,6+(j+1)%6,6+j) for j in range(6)],ob)
            mod=ob.modifiers.new('R65_cast_face_recess','BOOLEAN'); mod.operation='DIFFERENCE'; mod.solver='EXACT'; mod.object=cutter
            bpy.context.view_layer.update()
            me=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            ob.modifiers.clear(); ob.data=me
            bpy.data.objects.remove(cutter,do_unlink=True); _CREATED.discard('R65_TMP_SpokeGroove'); _CHANGED.discard('R65_TMP_SpokeGroove')
        _PAIRS.append((name,'BrakeDisc_'+label))
    # Scalloped outer friction annulus. Both working faces remain perfectly
    # planar and flat shaded, fixing r64 radial shading artifacts.
    N=240; vs=[]
    ri=disc_r*.64
    for x,rkind in ((dx-2,0),(dx-2,1),(dx+2,1),(dx+2,0)):
        for j in range(N):
            a=2*pi*j/N
            rr=ri if not rkind else disc_r-1.7+1.7*cos(10*a)
            vs.append((x,y+rr*sin(a),z+rr*cos(a)))
    fs=[(ring*N+j,ring*N+(j+1)%N,((ring+1)%4)*N+(j+1)%N,((ring+1)%4)*N+j) for ring in range(4) for j in range(N)]
    disc=_mesh('BrakeDisc_'+label,vs,fs,'BrakeDisc_'+label)
    holes=[]
    for j in range(20 if label=='Front' else 18):
        a=2*pi*j/(20 if label=='Front' else 18)
        for da,rr in ((0,.9),(.026,.81),(.053,.735)):
            holes.append((dx,y+disc_r*rr*sin(a+da),z+disc_r*rr*cos(a+da),2.7,12))
    _boolean_holes(disc,holes)
    disc['r65_planar_friction_faces']='flat normals; max x spread each face 0 by construction'
    # Cast carrier arms curve and flare into the annulus while retaining the
    # existing hub/ABS ring/bolt pitch and mounting side.
    arms=sorted(o.name for o in _SCENE.objects if o.name.startswith('RotorCarrier_'+label+'_Arm_'))
    for j,name in enumerate(arms):
        a=2*pi*j/len(arms)
        shape=[(34,-.25),(50,-.21),(ri+5,-.11),(ri+7,.075),(69,.12),(40,.22)]
        _plate(name,[(y+r*sin(a+da),z+r*cos(a+da)) for r,da in shape],dx-2,dx+2,'RotorCarrier_'+label,.5)
        _CONTACT.append((name,'BrakeDisc_'+label)); _CONTACT.append((name,'RotorCarrier_'+label))
    carrier=_obj('RotorCarrier_'+label)
    for f in carrier.data.polygons: f.use_smooth=abs(f.normal.x)<.9
    _CHANGED.add(carrier.name)
    _caliper(label,y,z,dx)
    _tire(label,y,z,110 if label=='Front' else 140)


def _caliper(label,y,z,dx):
    if label=='Rear':
        return _rear_caliper(y,z,dx)
    cy=y-105; cz=z+72
    # Two unequal cast lobes and narrow neck, with integral shoulder/ear
    # geometry; existing pad gap and hose connection positions retained.
    profile=[(-42,-34),(-46,-22),(-43,-8),(-38,0),(-44,10),(-45,27),
             (-19,41),(-5,45),(11,40),(21,29),(24,14),(20,3),(25,-10),
             (24,-27),(17,-40),(1,-44),(-15,-42)]
    for suffix,x0,x1,scale in [('',dx-27.5,dx-3.1,1),('_Outboard',dx+3.1,dx+23.5,.98)]:
        outer=x0 if not suffix else x1; inner=x1 if not suffix else x0
        side=-1 if not suffix else 1; n=len(profile); vs=[]
        for x,shrink in [(inner,1),(outer-side*5,1),(outer+side*1,.83),(outer+side*2,.46)]:
            vs.extend((x,cy+(a+7)*scale*shrink-7,cz+b*scale*shrink) for a,b in profile)
        fs=[tuple(reversed(range(n))),tuple(range(3*n,4*n))]+[(k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j) for k in range(3) for j in range(n)]
        _mesh('Caliper_'+label+suffix,vs,fs,'Caliper_'+label,True,.6)
    # End bridges stay outside the swept friction annulus.
    for suffix,dz in [('_Bridge',-22),('_Bridge.001',22)]:
        name='Caliper_'+label+suffix
        _plate(name,[(cy-47,cz+dz-6),(cy-42,cz+dz-6),(cy-42,cz+dz+6),(cy-47,cz+dz+6)],dx-22,dx+20,'Caliper_'+label,1)
        _CONTACT.append((name,'Caliper_'+label)); _CONTACT.append((name,'Caliper_'+label+'_Outboard'))
    # Bosses are shallow pressure chambers sculpted into the external face.
    for idx,dz in enumerate((-18,18)):
        name='Caliper_'+label+'_PistonBoss'+('' if idx==0 else '.001')
        _cylinder(name,(dx-27,cy,cz+dz),(dx-31,cy,cz+dz),14 if idx==0 else 15.5,'Caliper_'+label)
        _CONTACT.append((name,'Caliper_'+label))
    for idx,dz in enumerate((-29,30)):
        _plate('Caliper_'+label+'_R65MountEar_'+str(idx),[(cy+12,cz+dz-9),(cy+37,cz+dz-6),(cy+42,cz+dz+3),(cy+34,cz+dz+12),(cy+13,cz+dz+10)],dx-24,dx-8,'Caliper_'+label,2)
        _CONTACT.append(('Caliper_'+label+'_R65MountEar_'+str(idx),'Caliper_'+label))
    _PAIRS.extend([('Caliper_'+label,'BrakeDisc_'+label),('Caliper_'+label+'_Outboard','BrakeDisc_'+label)])


def _rear_caliper(y,z,dx):
    # IMG70/62, confirmed with supplementary 0004: compact rear single-pot
    # caliper is above and slightly forward of axle, not behind it as in r64.
    cy=y+20; cz=z+102
    profile=[(-34,-20),(-33,18),(-17,31),(6,32),(28,18),(31,-12),(18,-27),(-12,-29)]
    for suffix,x0,x1 in [('',dx-23,dx-3.1),('_Outboard',dx+3.1,dx+25)]:
        _plate('Caliper_Rear'+suffix,[(cy+a,cz+b) for a,b in profile],x0,x1,'Caliper_Rear',3)
    _plate('Caliper_Rear_Bridge',[(cy-20,cz+21),(cy+16,cz+21),(cy+18,cz+28),(cy-19,cz+29)],dx-18,dx+20,'Caliper_Rear',1.5)
    _retire('Caliper_Rear_Bridge.001'); _retire('Caliper_Rear_PistonBoss.001')
    _cylinder('Caliper_Rear_PistonBoss',(dx+24,cy,cz),(dx+29,cy,cz),18,'Caliper_Rear')
    _cylinder('Caliper_Rear_BleedNipple',(dx+17,cy+12,cz+28),(dx+17,cy+12,cz+37),3,'Caliper_Rear_BleedNipple',6)
    # A shaped axle bracket rises from the retained rear axle/swingarm.
    yz=[(y-13,z-6),(y+9,z-14),(y+43,z+29),(y+49,z+78),(y+26,z+98),(y+5,z+80),(y+12,z+39)]
    _plate('Caliper_Rear_R65AxleBracket',yz,106,119,'Caliper_Rear',2)
    _cylinder('Caliper_Rear_R65Banjo',(104,cy+21,cz+8),(110,cy+21,cz+8),6,'BrakeDisc_Rear',12)
    pts=[(135,-247,426),(137,-285,429),(141,-390,407),(140,-515,387),(139,-610,389),(123,-660,424),(110,cy+21,cz+8)]
    _tube('Caliper_Rear_R65HydraulicHose',pts,2.7,'Caliper_Rear')
    _CONTACT.extend([('Caliper_Rear_Bridge','Caliper_Rear'),('Caliper_Rear_Bridge','Caliper_Rear_Outboard'),('Caliper_Rear_PistonBoss','Caliper_Rear_Outboard'),('Caliper_Rear_BleedNipple','Caliper_Rear_Outboard'),('Caliper_Rear_R65AxleBracket','Caliper_Rear_Outboard'),('Caliper_Rear_R65AxleBracket','Swingarm_R'),('Caliper_Rear_R65HydraulicHose','BrakeMaster_RearBody'),('Caliper_Rear_R65HydraulicHose','Caliper_Rear_R65Banjo'),('Caliper_Rear_R65Banjo','Caliper_Rear_Outboard')])
    _PAIRS.extend([('Caliper_Rear','BrakeDisc_Rear'),('Caliper_Rear_Outboard','BrakeDisc_Rear'),('Caliper_Rear_Bridge','BrakeDisc_Rear'),('Caliper_Rear_R65HydraulicHose','Tire_Rear'),('Caliper_Rear_R65HydraulicHose','Exhaust_Muffler')])


def _tire(label,y,r,width):
    # Closed carcass with rounded shoulders. Piecewise curved, staggered
    # channels end before the centreline in alternating blocks, matching the
    # owner's current road tread family without claiming a branded mould.
    profile=[(-width*.47,217),(-width*.5,240),(-width*.5,r-25)]
    profile += [(u*width*.47,r-20*abs(u)**2.2) for u in [-1+2*j/60 for j in range(61)]]
    profile += [(width*.5,r-25),(width*.5,240),(width*.47,217)]
    N=960; n=len(profile); vs=[]; pitch=38 if label=='Front' else 36
    for k in range(N):
        a=2*pi*k/N
        for j,(x,rr0) in enumerate(profile):
            rr=rr0
            if 3<=j<=63:
                u=x/(width*.47); s=1 if u>=0 else -1
                phase=a/(2*pi)*pitch+.52*abs(u)**1.45+.13*u
                cell=math.floor(phase); d=abs(phase-round(phase))
                tip=.04 if cell%2==0 else .19
                fade=max(0,min(1,(abs(u)-tip)*12))*max(0,min(1,(1.0-abs(u))*10))
                rr-=3.1*exp(-(d/.046)**4)*fade
                # Intermittent shoulder branch has a different termination.
                db=abs((phase+.32+.10*u)%1-.5)
                rr-=1.2*exp(-(db/.029)**4)*max(0,min(1,(abs(u)-.62)*9))*max(0,min(1,(1-abs(u))*12))
            vs.append((x,y+rr*sin(a),r+rr*cos(a)))
    fs=[(k*n+j,((k+1)%N)*n+j,((k+1)%N)*n+(j+1)%n,k*n+(j+1)%n) for k in range(N) for j in range(n)]
    ob=_mesh('Tire_'+label,vs,fs,'Tire_'+label,True)
    ob['r65_tread']='staggered curved recesses; original wheel centre and nominal envelope'


def _fender():
    ob=_obj('Fender_Front')
    assert len(ob.data.vertices)==143, 'r65 needs r64 13x11 fender cage'
    ob.data=ob.data.copy()
    for j in range(13):
        row=[ob.data.vertices[j*11+k] for k in range(11)]
        for k,v in enumerate(row):
            x,y,z=v.co*1000; u=k/10
            main=exp(-((y-755)/145)**2)
            crown=6.0*main*exp(-(u/.43)**2)
            shoulder=4.2*main*exp(-((u-.65)/.18)**2)
            # The old mount-side boundary is fixed; only the crown and broad
            # depressed shoulder plane change.
            z+=crown-shoulder
            if j>=11:
                center=row[0].co.z*1000
                z=center-(8 if j==11 else 10)*u**1.8
                if j==12: v.co.y+=.006*u*u
            v.co.z=z*MM
    # Remove voxel remesh/relax after clean quad subdivision; these caused
    # fine regular mottling and are not physical fender features.
    for m in list(ob.modifiers):
        if m.type in {'REMESH','SMOOTH'}: ob.modifiers.remove(m)
    for p in ob.data.polygons: p.use_smooth=True
    _CHANGED.add(ob.name)
    _PAIRS.extend([('Fender_Front','Tire_Front'),('Fender_Front','Body_SideFairing')])
    _CONTACT.extend([('Fender_Front','Fender_Front_MountSeat_L'),('Fender_Front','Fender_Front_MountSeat_R')])


def _catmull_loop(points,steps=5):
    out=[]; n=len(points)
    for j in range(n):
        p0,p1,p2,p3=[Vector(points[q%n]) for q in (j-1,j,j+1,j+2)]
        for k in range(steps):
            t=k/steps
            out.append((2*p1+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t)*.5)
    return out


def _engine():
    for name,side,center in [('Engine_ClutchCover',1,(5.329,394.512)),('Engine_AlternatorCover',-1,(95.347,383.529))]:
        old=_obj(name); n=len(old.data.vertices)//4
        base=[old.matrix_world@v.co*1000 for v in list(old.data.vertices)[:n]]
        poly=_catmull_loop(base,5); cy,cz=center; N=len(poly)
        xbase=base[0].x if side==1 else -142.0; outer=166 if side==1 else -177
        vs=[]
        # Broad peripheral flange, bowed casting shoulder and raised circular
        # central face rather than a flat extruded polygon.
        for mix,x in [(0,xbase),(0,xbase+side*5),(.09,outer-side*7),(.30,outer),(.57,outer+side*2)]:
            for p in poly:
                yy=p.y*(1-mix)+cy*mix; zz=p.z*(1-mix)+cz*mix
                vs.append((x,yy,zz))
        fs=[tuple(reversed(range(N))),tuple(range(4*N,5*N))]
        fs += [(j*N+k,j*N+(k+1)%N,(j+1)*N+(k+1)%N,(j+1)*N+k) for j in range(4) for k in range(N)]
        _mesh(name,vs,fs,name,True,.5)
        _CONTACT.append((name,'Engine_Crankcase'))
        _CONTACT.append((name,'Engine_CoverInset_'+('R' if side==1 else 'L')))
        for guard in ('GuardBar_L','GuardBar_R'): _PAIRS.append((name,guard))
        _PAIRS.extend([(name,'Body_SideFairing'),(name,'Body_BellyPan')])
    # The r64 rearward floating cooling plates are replaced with a connected
    # tapered casting shoulder. Cylinder/head/header interfaces are preserved.
    for ob in list(_SCENE.objects):
        if ob.name.startswith('Cylinder_CastingRib'): _retire(ob.name)
    yz=[(-4,501),(42,493),(166,496),(186,528),(174,610),(138,616),(121,570),(54,545)]
    _plate('Engine_R65RearCasting',yz,-119,119,'Engine_Crankcase',7)
    _CONTACT.extend([('Engine_R65RearCasting','Engine_Crankcase'),('Engine_R65RearCasting','Engine_Cylinders')])
    for side in (-1,1):
        lab='R' if side>0 else 'L'
        for j,z in enumerate((522,548,574)):
            lo=32+28*j; hi=170
            pts=[(side*117,lo,z),(side*123,lo+14,z+2),(side*124,hi-12,z+2),(side*119,hi,z)]
            name='Engine_R65CastingRib_'+lab+'_'+str(j)
            _tube(name,pts,[2.5,3.0,3.0,2.5],'Engine_Crankcase')
            _CONTACT.append((name,'Engine_R65RearCasting'))
    # Keep every existing bolt's centre and mating depth; flared ear walls
    # blend to the shell and eliminate unsupported plain cylindrical bosses.
    for ob in list(_SCENE.objects):
        if ob.name.startswith('Engine_BoltBoss_'):
            lo,hi=_bounds(ob); c=(lo+hi)/2; side=1 if c.x>0 else -1
            cover='Engine_ClutchCover' if side>0 else 'Engine_AlternatorCover'
            cc=Vector((c.x,5.329,394.512)) if side>0 else Vector((c.x,95.347,383.529))
            inward=(cc-c); inward.x=0; inward.normalize()
            p=c+inward*10
            if ob.name=='Engine_BoltBoss_L_0':
                target=c+inward*26
                surface=_surface_hit(cover,(side*500,target.y,target.z),(-side,0,0))
                p=surface-Vector((side*7,0,0))
            name=ob.name+'_R65Root'
            _tube(name,[c-Vector((side*3,0,0)),p],[6.5,4.5],cover)
            _CONTACT.extend([(name,ob.name),(name,cover)])


def _exhaust():
    A=Vector((242,-340,278)); B=Vector((251,-819,496))
    axis=(B-A).normalized(); u=Vector((1,0,0)); v=axis.cross(u).normalized()
    # Orthogonalise x to the can's slightly outboard sloping centreline.
    u=v.cross(axis).normalized()
    stations=[(0,32,36),(.12,61,69),(.38,66,79),(.78,68,82),(1,56,67)]
    def section(t):
        if t<0: return max(15,32+80*t),max(18,36+90*t)
        for a,b in zip(stations,stations[1:]):
            if a[0]<=t<=b[0]:
                f=(t-a[0])/(b[0]-a[0]); return a[1]*(1-f)+b[1]*f,a[2]*(1-f)+b[2]*f
        return 56,67
    def point(t,q,offset=0):
        rx,rz=section(t); c=A.lerp(B,t)
        cq,sq=cos(q),sin(q)
        # A rounded asymmetric pentagonal can, subtly flatter on the inboard
        # and lower faces. Envelope is kept within the old wheel clearance.
        xx=math.copysign(abs(cq)**.82,cq)*rx
        zz=math.copysign(abs(sq)**.84,sq)*rz
        if zz<0: zz*=.94
        return c+u*(xx+offset*cq)+v*(zz+offset*sq)
    N=64; ts=[i/24 for i in range(25)]; vs=[point(t,2*pi*j/N) for t in ts for j in range(N)]
    fs=[tuple(reversed(range(N))),tuple(range((len(ts)-1)*N,len(ts)*N))]
    fs += [(k*N+j,k*N+(j+1)%N,(k+1)*N+(j+1)%N,(k+1)*N+j) for k in range(len(ts)-1) for j in range(N)]
    _mesh('Exhaust_Muffler',vs,fs,'Exhaust_Muffler',True,.6)
    # Diagonal silver shield: long forward return, distinctly pinched waist,
    # widening rear shoulder and raised long edge. It remains a separate shell.
    controls=[(-.15,-61,-47),(-.065,-72,-14),(.12,-72,-15),(.29,-38,-1),(.43,-12,22),(.63,22,64),(.83,40,96),(.88,46,92)]
    samples=[]
    for a,b in zip(controls,controls[1:]):
        for k in range(6):
            f=k/6; f=f*f*(3-2*f)
            samples.append(tuple(x+(y-x)*f for x,y in zip(a,b)))
    samples.append(controls[-1]); M=24
    vs=[]
    for off in (4.0,6.4):
        for t,amin,amax in samples:
            for j in range(M):
                q=math.radians(amin+(amax-amin)*j/(M-1))
                roll=1.7*(exp(-(j/1.5)**2)+exp(-((j-M+1)/1.5)**2))
                # A longitudinal stamped crown intersects two broad flanks;
                # the pinched middle and low forward return are explicit.
                fold=3.8*max(0,1-abs(j/(M-1)-.56)/.56)*exp(-((t-.35)/.55)**2)
                vs.append(point(t,q,off+roll+fold))
    K=len(samples)*M; fs=[]
    for k in range(len(samples)-1):
        for j in range(M-1):
            a=k*M+j; b=a+1; c=(k+1)*M+j+1; d=c-1
            fs += [(a,d,c,b),(K+a,K+b,K+c,K+d)]
    boundary=list(range(M))+[k*M+M-1 for k in range(1,len(samples))]+list(range(K-2,K-M-1,-1))+[k*M for k in range(len(samples)-2,0,-1)]
    fs += [(a,b,K+b,K+a) for a,b in zip(boundary,boundary[1:]+boundary[:1])]
    _mesh('Exhaust_HeatShield',vs,fs,'Exhaust_HeatShield',True,.25)
    # Rear cap outer section is faceted/offset from the circular outlet.
    # Proper annular topology keeps the visible outlet open.
    vs=[]
    for t,rx,rz,inner in [(.955,59,71,False),(1.033,51,62,False),(1.033,22,24,True),(.955,22,24,True)]:
        for j in range(N):
            q=2*pi*j/N; cq,sq=cos(q),sin(q); c=A.lerp(B,t)
            if inner: p=c+u*(4+rx*cq)+v*(10+rz*sq)
            else: p=c+u*(rx*math.copysign(abs(cq)**.76,cq))+v*(rz*math.copysign(abs(sq)**.8,sq))
            vs.append(p)
    fs=[(k*N+j,k*N+(j+1)%N,((k+1)%4)*N+(j+1)%N,((k+1)%4)*N+j) for k in range(4) for j in range(N)]
    _mesh('Exhaust_EndCap',vs,fs,'Exhaust_EndCap',True,.7)
    for name,ro,ri,t0,t1 in [('Exhaust_Outlet',22,18,1.013,1.06),('Exhaust_Outlet_Lip',25,21,1.053,1.066)]:
        vs=[]
        for t,rr in [(t0,ro),(t1,ro),(t1,ri),(t0,ri)]:
            c=A.lerp(B,t)+u*4+v*10
            vs.extend(c+u*(rr*cos(2*pi*j/N))+v*(rr*sin(2*pi*j/N)) for j in range(N))
        fs=[(k*N+j,k*N+(j+1)%N,((k+1)%4)*N+(j+1)%N,((k+1)%4)*N+j) for k in range(4) for j in range(N)]
        _mesh(name,vs,fs,name,True)
    # Existing visible screw moves with the redesigned shield and a true
    # standoff bridges the shell/can clearance.
    t=.22; q=math.radians(-36); norm=(u*cos(q)+v*sin(q)).normalized(); p=point(t,q,8.7)
    _cylinder('HeatShieldBolt_01',p-norm*3,p+norm*2,4.5,'HeatShieldBolt_01',12)
    surface=_surface_hit('Exhaust_Muffler',p+norm*20,-norm)
    _cylinder('HeatShieldStandoff_01',surface-norm*2,p-norm*2,6,'HeatShieldStandoff_01',24)
    _CONTACT.extend([('HeatShieldBolt_01','Exhaust_HeatShield'),('HeatShieldStandoff_01','Exhaust_HeatShield'),('HeatShieldStandoff_01','Exhaust_Muffler'),('Exhaust_EndCap','Exhaust_Muffler'),('Exhaust_Outlet','Exhaust_EndCap'),('Exhaust_Outlet','Exhaust_Outlet_Lip'),('Exhaust_Muffler','Exhaust_MufflerHangerTab')])
    _PAIRS.extend([('Exhaust_Muffler','Tire_Rear'),('Exhaust_HeatShield','Exhaust_Muffler'),('Exhaust_HeatShield','Tire_Rear'),('Exhaust_HeatShield','Footpeg_R'),('Exhaust_HeatShield','Body_BellyPan')])


def _hardware():
    # Retain the current owner guard tube paths and their live dependencies.
    # Refine caps within the existing envelope into a stepped, rounded-ended
    # slider shape and make the recessed fastener well actual geometry.
    for ob in list(_SCENE.objects):
        if ob.name.startswith('GuardBar_SliderCap_'):
            name=ob.name; lo,hi=_bounds(ob); c=(lo+hi)/2; side=1 if c.x>0 else -1
            inner=lo.x if side>0 else hi.x; outer=hi.x if side>0 else lo.x
            depth=abs(outer-inner); radius=(hi.y-lo.y)/2; N=48; vs=[]
            rings=[(inner,radius*.89),(inner+side*depth*.25,radius),(outer-side*2,radius*.86),(outer,radius*.67),(outer-side*1.5,4.2),(outer-side*5,4.2)]
            for x,r in rings: vs.extend((x,c.y+r*cos(2*pi*j/N),c.z+r*sin(2*pi*j/N)) for j in range(N))
            fs=[tuple(reversed(range(N))),tuple(range((len(rings)-1)*N,len(rings)*N))]
            fs += [(k*N+j,k*N+(j+1)%N,(k+1)*N+(j+1)%N,(k+1)*N+j) for k in range(len(rings)-1) for j in range(N)]
            _mesh(name,vs,fs,name,True)
            _CONTACT.append((name,name.replace('SliderCap','Slider')))
    # Rearsets retain live slot/hole tools and all fastener centres. Recess
    # thickness changes are localized away from holes and mating boundaries.
    for name in ('Rearset_R','Rearset_L','PassengerPegHanger_R','PassengerPegHanger_L'):
        ob=_obj(name); ob.data=ob.data.copy(); side=1 if name.endswith('R') else -1
        lo,hi=_bounds(ob); cy=(lo.y+hi.y)/2; cz=(lo.z+hi.z)/2
        for vert in ob.data.vertices:
            p=ob.matrix_world@vert.co*1000
            w=exp(-((p.y-cy)/70)**2-((p.z-cz)/70)**2)
            p.x+=side*2.3*w
            vert.co=ob.matrix_world.inverted()@(p*MM)
        for m in ob.modifiers:
            if m.type=='BEVEL': m.width=max(m.width,.0018); m.segments=3
        if name=='Rearset_R':
            rem=ob.modifiers.new('R65_resolve_cast_boolean_seam','REMESH')
            rem.mode='VOXEL'; rem.voxel_size=.00045; rem.use_smooth_shade=True
            smooth=ob.modifiers.new('R65_cast_finish','SMOOTH'); smooth.factor=.10; smooth.iterations=2
        _CHANGED.add(name)
        for target in ('Tire_Rear','Exhaust_Muffler','Body_SeatSide'): _PAIRS.append((name,target))
    # Swingarm tapered forged transition instead of uniform rectangular bars.
    # Axle and pivot ends stay where they are; only intermediate section changes.
    for lab,side in [('L',-1),('R',1)]:
        name='Swingarm_'+lab; vs=[]
        for yy,zmid,halfz,halfx in [(-758,329,27,23),(-716,329,30,24),(-560,332,31,24),(-380,339,29,22),(-222,343,20,21)]:
            for xx,zz in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                vs.append((side*114+xx*halfx,yy,zmid+zz*halfz))
        fs=[(3,2,1,0),(16,17,18,19)]+[(k*4+j,k*4+(j+1)%4,(k+1)*4+(j+1)%4,(k+1)*4+j) for k in range(4) for j in range(4)]
        _mesh(name,vs,fs,name,False,3)
        _CONTACT.append((name,'Swingarm_Pivot_'+lab)); _PAIRS.append((name,'Tire_Rear'))
    # Chain plates keep their exact transforms, centres and pin pitch but gain
    # a visibly necked pressed-steel silhouette instead of rectangular tiles.
    for ob in list(_SCENE.objects):
        if not ob.name.startswith('Chain_Link_') or ob.type!='MESH': continue
        mw=ob.matrix_world.copy(); N=40; vs=[]
        for xx in (-.8,.8):
            for k in range(N):
                a=2*pi*k/N; yy=12.5*cos(a)
                zz=6*sin(a)*(.61+.64*exp(-((abs(yy)-8)/4.2)**2))
                vs.append((mw@(Vector((xx,yy,zz))*MM))*1000)
        fs=[tuple(reversed(range(N))),tuple(range(N,2*N))]+[(k,(k+1)%N,N+(k+1)%N,N+k) for k in range(N)]
        _mesh(ob.name,vs,fs,ob,False,.18)


def apply(scene):
    """Apply once to current r64 candidate; return explicit change/QA scope."""
    global _SCENE, _CHANGED, _CREATED, _CONTACT, _PAIRS, _NOTES
    if scene is None: raise ValueError('scene required')
    if scene.get('mechanical_r65_status'): raise ValueError('Refusing repeated r65 mechanical apply')
    _SCENE=scene; _CHANGED=set(); _CREATED=set(); _CONTACT=[]; _PAIRS=[]; _NOTES=[]
    for name in ('Spoke_Front_00','BrakeDisc_Front','Exhaust_HeatShield','Fender_Front','Engine_ClutchCover'):
        if name not in scene.objects: raise ValueError('Missing r64 source '+name)
    _wheel('Front',715,303.9,-65,145)
    _wheel('Rear',-715,313.9,83,120)
    _fender(); _engine(); _exhaust(); _hardware()
    bpy.context.view_layer.update()
    scene['mechanical_r65_status']='CANDIDATE_REQUIRES_GEOMETRY_AND_RENDER_REVIEW'
    _NOTES.extend(['IMG72/62/70/74/75 visually inspected; 0008 supplementary.',
                   'Geometry dimensions are construction choices, not measurements.',
                   'Wheel centres, axle objects, chain pitch and owner guard paths retained.',
                   'No model save, render, camera modification or material finish performed.',
                   'Exact tire mould, hidden engine casting, brake hydraulics, movement clearance and calibrated likeness remain unverified.'])
    return {'changed':sorted(_CHANGED),'created':sorted(_CREATED),'notes':_NOTES,
            'nonmating_pairs':sorted(set(_PAIRS)),'installation_pairs':sorted(set(_CONTACT))}
