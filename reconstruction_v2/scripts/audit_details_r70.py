"""Selected evaluated mesh diagnostics. No save calls or mesh repair."""
from detail_tools_r70 import *
from mathutils.bvhtree import BVHTree
import json
def audit(tag):
    s=bpy.context.scene
    dg=bpy.context.evaluated_depsgraph_get()
    names=sorted(o.name for o in s.objects if not o.hide_render and o.type=='MESH' and
        (o.name.startswith(('R70_','SteeringDamper','PhoneMount','LicensePlate','Indicator_Rear','Reflector_Rear','Exhaust_Outlet','SideStand_SpringHook')) or
         o.name in ('Exhaust_EndCap','Exhaust_Muffler')))
    touches=[('SideStand_Hinge_-160','R70_StandAnchor'),('R70_StandAnchor','SideStand_SpringHook_Upper'),
             ('SideStand','SideStand_SpringHook_Lower'),('Exhaust_EndCap','Exhaust_Muffler'),
             ('Exhaust_EndCap','Exhaust_Outlet_Lip'),('Exhaust_Outlet','Exhaust_Outlet_Lip'),
             ('R70_RecessScrew','Exhaust_EndCap'),('LicensePlate_Carrier','LicensePlate_Crossmember'),
             ('R70_PlateBacking','LicensePlate_Crossmember'),('R70_PlateBacking','LicensePlate'),
             ('LicensePlate_LampHousing','LicensePlate_Carrier'),('LicensePlate_LampHousing','LicensePlate_ReflectorBridge'),
             ('Reflector_Rear_Housing','Reflector_Rear'),('Reflector_Rear_Housing','LicensePlate_ReflectorBridge'),
             ('PhoneMount_HandleClamp','Handlebar_Riser_L'),('PhoneMount_Stem','PhoneMount_BallJoint'),
             ('PhoneMount_Stem','PhoneMount_HandleClamp'),('PhoneMount_Socket','R70_TrayBack'),
             ('R70_TrayBack','PhoneMount'),('PhoneMount','R70_TrayLip'),
             ('R70_ChargeRecess','PhoneMount_RubberPad'),('R70_PowerLead','R70_PowerGland'),
             ('SteeringDamper_FixedBracket','Frame_SteeringHead'),('SteeringDamper_Clamp','SteeringDamper'),
             ('SteeringDamper_Clamp','R70_SaddleLug'),('SteeringDamper','R70_Bypass'),
             ('R70_Bypass','R70_Reservoir'),('SteeringDamper_Rod','R70_Seal'),('SteeringDamper_Rod','R70_TieNeck'),
             ('SteeringDamper_Eye_End','R70_TieNeck'),('SteeringDamper_MovingBracket','R70_BarrelStud'),
             ('R70_BarrelStud','Handlebar_Riser_R')]
    for label in ['Upper','Lower']:
        touches.extend([('R70_StandPin_'+label,'SideStand_SpringHook_'+label),('R70_StandReturnSpring','R70_StandPin_'+label)])
    for side in 'LR':
        touches.extend([('LicensePlate_Carrier','LicensePlate_RootEar_'+side),('LicensePlate','LicensePlate_Bolt_'+side+'_0'),
            ('Indicator_Rear_Bridge_'+side,'LicensePlate_IndicatorBridge'),
            ('Indicator_Rear_Stem_'+side,'Indicator_Rear_Bridge_'+side),('Indicator_Rear_Stem_'+side,'Indicator_Rear_Housing_'+side),
            ('Indicator_Rear_Lens_'+side,'Indicator_Rear_Housing_'+side)])
        for end in ['Upper','Lower']:
            a=side+end
            touches.extend([('PhoneMount','PhoneMount_Arm_'+a),('PhoneMount_Arm_'+a,'PhoneMount_Jaw_'+a),
                            ('PhoneMount_Jaw_'+a,'PhoneMount_Contact_'+a),('R70_LongArm_'+a,'PhoneMount'),
                            ('R70_LongArm_'+a,'R70_EndClaw_'+a),('R70_EndClaw_'+a,'R70_EndGrip_'+a)])
    for kind in ['Body','End']:
        touches.extend([('SteeringDamper_'+kind+'Pivot','SteeringDamper_Eye_'+kind),
            ('R70_Race_'+kind,'SteeringDamper_Bolt_'+kind),('R70_Race_'+kind,'SteeringDamper_Eye_'+kind)])
    pairs=[]
    def check(left,right):
        pairs.extend((a,b) for a in left for b in right)
    check(['Exhaust_EndCap','Exhaust_Outlet','Exhaust_Outlet_Lip','R70_RecessScrew'],['Exhaust_HeatShield','Tire_Rear','LicensePlate','LicensePlate_Carrier','R70_PlateBacking'])
    check(['R70_StandReturnSpring'],['SideStand','SideStand_DeployTab','SideStand_Foot','SideStand_Hinge_-160','Body_BellyPan'])
    check(['LicensePlate','LicensePlate_Carrier','R70_PlateBacking','LicensePlate_LampHousing','Reflector_Rear'],['Tire_Rear','Exhaust_Muffler','Exhaust_HeatShield','R68_RearSplashShield'])
    check([n for n in names if n.startswith(('PhoneMount','R70_EndClaw_','R70_LongArm_','R70_EndCap_','R70_EndGrip_','R70_Tray','R70_Power'))],
        ['SteeringDamper','SteeringDamper_Rod','SteeringDamper_Adjuster','R70_DialBand','R70_Reservoir','Dashboard','Dashboard_CowlRim','Cockpit_GaugeCheek_L','Body_Tank','Windscreen','SwitchHousing_L','Grip_L'])
    check(['SteeringDamper','SteeringDamper_Rod','SteeringDamper_Clamp','R70_Reservoir','SteeringDamper_Adjuster'],
        ['Handlebar_Riser_R','Handlebar_Riser_L','Body_Tank','Dashboard','TripleClamp_Upper','SwitchHousing_L','BrakeReservoir'])
    others={n for pair in pairs+touches for n in pair}-set(names)
    trees={};report={};bad={}
    for n in names+sorted(others):
        if n not in s.objects:continue
        o=s.objects[n].evaluated_get(dg);me=o.to_mesh();me.calc_loop_triangles()
        v=np.empty(3*len(me.vertices),dtype='f');me.vertices.foreach_get('co',v)
        f=np.empty(3*len(me.loop_triangles),dtype=np.int32);me.loop_triangles.foreach_get('vertices',f)
        mat=np.asarray(o.matrix_world,dtype='f');v=(v.reshape(-1,3)@mat[:3,:3].T+mat[:3,3])*1000
        f=f.reshape(-1,3);o.to_mesh_clear()
        assert len(f),n
        t=BVHTree.FromPolygons(v,f,all_triangles=True);trees[n]=t
        if n not in names:continue
        edges=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
        edges.sort(axis=1);_,inc=np.unique(edges[:,0].astype('int64')*len(v)+edges[:,1],return_counts=True)
        x,y,z=v[f].transpose(1,0,2)
        counts=[int(np.sum(inc!=2)),int(np.sum(np.linalg.norm(np.cross(y-x,z-x),axis=1)<2e-7)),
                sum(i<j and not set(f[i]).intersection(f[j]) for i,j in t.overlap(t))]
        if any(counts):bad[n]=counts
        report[n]=dict(faces=len(f),defects=counts)
    def counts(ps):
        return {a+'/'+b:len(trees[a].overlap(trees[b])) for a,b in ps if a in trees and b in trees}
    hits=counts(pairs);fit=counts(touches)
    res=dict(parts=report,check=hits,fitted=fit,skipped=sorted(others-set(trees)),
        limits='Selected static pairs only. Edges incidence other than two, negligible area, candidates for non-adjacent face intersection. No kinematics.')
    (Q/f'r70_{tag}_detail.json').write_text(json.dumps(res,indent=1),encoding='utf8')
    return dict(bad=bad,cross={n:q for n,q in hits.items() if q},miss=[n for n,q in fit.items() if not q],skipped=res['skipped'])
