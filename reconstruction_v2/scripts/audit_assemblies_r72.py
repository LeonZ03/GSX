"""Static inspection for the r72 assemblies, in a full or isolated scene."""
from detail_tools_r70 import *
from mathutils.bvhtree import BVHTree
import json
def audit(tag):
    s=bpy.context.scene
    dg=bpy.context.evaluated_depsgraph_get()
    def visible(n):
        return n in s.objects and not O[n].hide_render and O[n].type=='MESH'
    names=sorted(o.name for o in s.objects if visible(o.name) and o.name.startswith(
        ('R72_','LicensePlate_Carrier','LicensePlate_LampHousing','GuardBar','GuardMount_Rear_','GuardMount_Sleeve_',
         'GuardMount_BottomCap_','GuardMount_LockBolt_','Chain_','ChainGuard','RotorCarrier_','BrakeDisc_','Sprocket_',
         'FuelCap','Mirror_Stem','Mirror_Glass','Mirror_Internal','Mirror_L','Mirror_R','SwitchHousing')))
    pairs=[];touches=[]
    def check(left,right):
        pairs.extend((a,b) for a in left for b in right)
    returns=['R72_InletReturn_'+k for k in 'LR']
    check(returns,['Tire_Front','Fender_Front','Fork_Lower_L','Fork_Lower_R','Radiator','Body_BellyPan',
                   'R68_DuctFloor','Body_NoseAssembly','R68_NoseShoulder','Body_SideIntakeInner_R','Body_SideIntakeInner_L'])
    check(['R72_PassengerBelt'],['Seat_Rider','Taillight_Lens'])
    check(['FuelCap','FuelCap_Core','FuelCap_LockCover','FuelCap_Hinge'],['Body_Tank'])
    check(['R72_PlateRail_L','R72_PlateRail_R','R72_TagLightWindow','R72_TagLightSeal'],['LicensePlate','Taillight_Lens','Tire_Rear'])
    check(['SwitchHousing_L','SwitchHousing_R'],['Dashboard','Body_Tank','Windscreen','R71_DashGlass','R70_Reservoir'])
    for lab in 'LR':
        sfx='_'+lab
        touches.extend([('R72_InletReturn'+sfx,'Body_SideFairing'),('R72_PlateRail'+sfx,'LicensePlate_Carrier'),
            ('R72_TurnBoot'+sfx,'LicensePlate_Carrier'),('Mirror_InternalBallSeat'+sfx,'Mirror_Stem'+sfx),
            ('Mirror_InternalBallSeat'+sfx,'Mirror'+sfx),('GuardMount_Rear'+sfx,'GuardBar'+sfx)])
        touches.extend([('GuardMount_Sleeve_'+p+sfx,'GuardBar'+sfx) for p in ('Upper','Middle','Bottom')])
        check(['Mirror_Stem'+sfx,'Mirror'+sfx,'Mirror_Glass'+sfx],['Windscreen','Body_Tank','Dashboard'])
        check(['GuardBar'+sfx,'GuardMount_Sleeve_Bottom'+sfx],['Engine_ClutchCover','Engine_AlternatorCover','Tire_Front','Body_SideFairing'])
    touches.extend([('R72_TagLightWindow','R72_TagLightSeal'),('LicensePlate_Carrier','LicensePlate_IndicatorBridge')])
    for pos in ['Front','Rear']:
        core='RotorCarrier_'+pos
        disc='BrakeDisc_'+pos
        check([disc,'R72_'+pos+'Web',core],['Caliper_'+pos,'Caliper_'+pos+'_Outboard','Tire_'+pos,'ABS_Ring_'+pos])
        touches.append((disc,'R72_'+pos+'Web'))
        for j in range(5):
            arm=core+'_Arm_'+str(j)
            touches.extend([(arm,core),(arm,'R72_'+pos+'Web'),(arm,core+'_Bolt_'+str(j))])
    rollers=[n for n in names if n.startswith('Chain_Roller')]
    check(rollers,['Sprocket_Rear','Sprocket_Front','ChainGuard'])
    check(['ChainGuard'],['Tire_Rear','R68_RearSplashShield','Swingarm_L'])
    check(['Sprocket_Rear'],['Tire_Rear','Swingarm_L'])
    check(['Swingarm_L'],rollers+['R72_CrownNut'+str(j) for j in range(5)])
    for j in range(116):
        check(['Chain_Link_%03d_L'%j],['Chain_Link_%03d_L'%((j+1)%116),'ChainGuard'])
    others={n for pair in pairs+touches for n in pair}-set(names)
    trees={};report={};bad={}
    for n in names+sorted(others):
        if not visible(n):continue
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
    (Q/f'r72_{tag}_detail.json').write_text(json.dumps(res,indent=1),encoding='utf8')
    return dict(bad=bad,cross={n:q for n,q in hits.items() if q},miss=[n for n,q in fit.items() if not q],skipped=res['skipped'])
