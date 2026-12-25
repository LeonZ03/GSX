"""Assembly animation in metres. These paths are for communication, not a service procedure."""
import json
import bpy,bmesh
from mathutils import Vector
# Each piece of hardware follows its matching module. Left and right skins that were
# modelled as one mesh can be separated only when there are no bridging faces.
PAIRS={'Body_SideFairing','Body_TankSideTrim','Body_SeatSide','Body_MidSideCover',
       'Body_SideUpperReturn','Body_TankUnderCowl','R68_IntakeBaffle'}
def halves(s):
    for n in sorted(PAIRS):
        obj=s.objects[n]
        assert obj.matrix_world.is_identity
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        total=len(bm.faces)
        if any((e.verts[0].co.x<0)!=(e.verts[1].co.x<0) for e in bm.edges):
            print('Joined region retained intact',n,flush=True)
            bm.free()
            continue
        rem=total
        for sg,side in ((-1,'.port'),(1,'.starboard')):
            tmp=bm.copy()
            bmesh.ops.delete(tmp,geom=[v for v in tmp.verts if (v.co.x<0)!=(sg<0)],context='VERTS')
            assert 0<len(tmp.faces)<total,n
            rem-=len(tmp.faces)
            if sg==-1:
                half=obj.copy()
                half.data=obj.data.copy()
                obj.users_collection[0].objects.link(half)
            else:half=obj
            half.name=n+side
            tmp.to_mesh(half.data)
            half.data.update()
            tmp.free()
        bm.free()
        assert rem==0

def module(ob,records):
    n=ob.name.split('.port')[0].split('.starboard')[0]
    if n not in records:return None
    x=records[n][2][0]+records[n][3][0]
    if n in PAIRS and n==ob.name:
        return ('Tank lower', (0,0,.28),12)
    sign=(-1 if x<0 else 1) if n==ob.name else (-1 if '.port' in ob.name else 1)
    def side(label,delta,delay):
        return (label+(' L' if sign==-1 else ' R'),(sign*delta[0],*delta[1:]),delay)
    prefix=n.startswith
    if prefix(('Mirror','R72_Mirror')):
        return side('Mirror',(.405,.685,.364),1)
    if prefix(('Windscreen','Body_WindscreenSeat','R71_ScreenLip')):
        return 'Screen',(0,.395,.566),1
    if prefix(('FuelCap','R72_Filler','R72_TankHex','R72_Cap')):
        return 'Filler',(0,-.023,.60),1
    if n=='Body_Tank':return 'Tank',(0,-.023,.44),12
    if n=='Seat_Rider':return 'Saddle',(0,-.165,.43),6
    if prefix(('Seat_Pillion','R72_PassengerBelt','R72_BeltStitch')):
        return 'Passenger seat',(0,-.51,.47),2
    if prefix(('Body_Pillion','Body_Tail','Taillight','R71_RearGuide','R71_RearLens')):
        return 'Tail',(0,-.48,.215),13
    if prefix(('LicensePlate','Reflector_Rear','R70_Plate','Indicator_Rear','R72_TagLight',
               'R72_Plate','R72_TurnBoot','R72_LicenseStay','R72_Fairlead','R71_Lid','R71_FenderBolt')) or (prefix('R74_') and not prefix('R74_InnerLap')):
        return 'Plate carrier',(0,-.765,.028),7
    if prefix(('Indicator_',)):
        return side('Turn signal',(.43,.48,.235),3)
    if prefix(('R68_SideCrest','Body_TankSideTrim','Body_SideUpperReturn')):
        return side('Upper trim',(.75,.12,.098),4)
    if prefix(('Body_SeatSide','Body_MidSideCover')) or (prefix('R68_PanelBolt') and '_4' in n):
        return side('Seat fairing',(.81,-.21,-.039),9)
    if prefix(('Body_SideFairing','R68_PanelBolt','R72_InletReturn')):
        return side('Cowling',(.81,.15,-.047),10)
    if prefix(('Body_TankUnderCowl','R68_IntakeBaffle','Body_SideIntakeInner')):
        return side('Intake',(.34,.015,.073),19)
    if prefix(('GuardBar','GuardMount','R72_Guard','R72_IndexPort','R72_LowerFix','R72_HexWell')):
        return side('Crash protection',(1.11,-.29,.027),0)
    if n=='Body_BellyPan':return 'Undertray',(0,.025,-.122),13
    if n=='Headlight_Lens' or n=='R71_OpticSeal':return 'Headlight lens',(0,.94,.196),1
    if prefix(('Headlight_Position','R71_Return','R71_Vane','R71_Sill','R71_Duct','R71_IntakeLining')):
        return 'Nose',(0,.39,.247),13
    if prefix(('Headlight','R70_OpticalBrow','R71_UpperFlutes','R71_ReflectorShelf')):
        return 'Headlight',(0,.66,.202),9
    if prefix(('Body_Nose','R68_DuctFloor','R68_FairingBlade','R68_NoseShoulder','R74_InnerLap')):
        return 'Nose',(0,.39,.247),13
    if prefix(('Fender_Front','R69_Fender')):
        return 'Mudguard',(0,.715,.114),12
    if prefix(('BrakeDisc_Front','RotorCarrier_Front','ABS_Ring_Front','ABS_Bolt_Front','ABS_Mount_Front','R72_FrontDrive','R72_FrontWeb','R72_FrontAllen','R72_FrontBobbin')):
        return 'Front disc',(-.535,.69,.02),15
    if prefix(('BrakeDisc_Rear','RotorCarrier_Rear','ABS_Ring_Rear','ABS_Bolt_Rear','ABS_Mount_Rear','R72_RearDrive','R72_RearWeb','R72_RearAllen','R72_RearBobbin')):
        return 'Rear disc',(.48,-.69,.02),15
    if prefix(('Tire_Front','Wheel_Front','Valve_Front','Hub_Front','Spoke_Front')):
        return 'Front wheel',(0,.69,.02),15
    if prefix(('Tire_Rear','Wheel_Rear','Valve_Rear','Hub_Rear','Spoke_Rear')):
        return 'Rear wheel',(0,-.69,.02),15
    if n=='Axle_Front':return 'Front axle',(.37,.69,.02),15
    if n=='Axle_Rear':return 'Rear axle',(-.39,-.69,.02),15
    if prefix(('Exhaust_HeatShield','HeatShield')):return 'Heat shield',(.83,-.3,.1),2
    if prefix(('Exhaust_Muffler','Exhaust_EndCap','Exhaust_Outlet','Exhaust_HangerBolt','Exhaust_JointClamp')):
        return 'Silencer',(.56,-.22,.06),11
    return None

def install(s,w):
    records=json.loads((w/'objects.json').read_text(encoding='utf8'))
    halves(s)
    controls=bpy.data.collections.new('Motion | Modules')
    s.collection.children.link(controls)
    roots={}
    members={}
    for ob in list(s.objects):
        m=module(ob,records)
        if not m:continue
        group,xyz,delay=m
        if group not in roots:
            base=bpy.data.objects.new('Lift / '+group,None)
            base.empty_display_type='PLAIN_AXES'
            base.empty_display_size=.075
            controls.objects.link(base)
            roots[group]=base
            members[group]=[]
            # Staggered soft launches. The second half closes in reverse order.
            for f,k in ((1,0),(296+delay,0),(348+delay,1),(433-delay,1),(477-delay,0),(576,0)):
                base.location=Vector(xyz)*k
                base.keyframe_insert(data_path='location',frame=f)
        members[group].append(ob.name)
        ob.parent=roots[group]
    s.frame_set(1)
    assert all(b.location.length<1.e-6 for b in roots.values())
    assert len(roots)>=30
    print('Moving assemblies',len(roots),'pieces',sum(map(len,members.values())),flush=True)
    (w/'members.json').write_text(json.dumps(members,indent=2),encoding='utf8')

def screen_test(s,folder):
    """Project conservative mesh boxes through every frame of the assembly move."""
    import numpy as np
    from mathutils import Vector
    obs=[o for o in s.objects if o.type=='MESH' and not o.name.startswith('Cyclorama')]
    groups=[o for o in s.objects if o.name.startswith('Lift / ')]
    ix={ob:i+1 for i,ob in enumerate(groups)}
    s.frame_set(289)
    base=np.array([[tuple(ob.matrix_world@Vector(c)) for c in ob.bound_box] for ob in obs])
    parent=np.array([ix.get(ob.parent,0) for ob in obs])
    data={}
    ids=[(j,ob.name) for j,ob in enumerate(obs) if ob.parent]
    for f in range(289,481):
        s.frame_set(f)
        offsets=np.array([(0,0,0)]+[tuple(o.location) for o in groups])
        view=np.array(s.camera.matrix_world.inverted())
        xyz=(base+offsets[parent,None,:]).reshape(-1,3)@view[:3,:3].T+view[:3,3]
        assert xyz[:,2].max()<0
        co=.5-(xyz[:,:2]/xyz[:,2:3])*s.camera.data.lens/36*np.array([1,16/9])
        edges=np.column_stack((co,1-co))
        closest=edges.argmin(axis=0)
        data[f]=[ [round(float(edges[k,j]),4),obs[k//8].name] for j,k in enumerate(closest)]
        if f in (289,480):assert np.abs(offsets).max()<1e-6
        if f==380:
            centers=co.reshape(-1,8,2).mean(axis=1)
            (folder/'centers.json').write_text(json.dumps({n:centers[j].tolist() for j,n in ids}),encoding='utf8')
    worst=[min((x[j][0],f,x[j][1])for f,x in data.items()) for j in range(4)]
    print('Frame margins [left, bottom, right, top]',worst,flush=True)
    (folder/'framing.json').write_text(json.dumps(data,indent=1),encoding='utf8')
    s.frame_set(1)
