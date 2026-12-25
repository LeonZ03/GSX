"""Local evaluated checks. Counts are triangle pairs, not physical tolerances."""
import bpy,numpy as np,hashlib,json
from mathutils.bvhtree import BVHTree
from owner_shell_r68 import Q
from audit_fuel_cap_r38 import one_sided_boundary_contact
def check(tag):
    s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
    primary=['Body_'+i for i in ('SideFairing','SeatSide','MidSideCover','TankSideTrim','TankUnderCowl','SideIntakeInner_R','SideIntakeInner_L','SideUpperReturn','NoseAssembly')]
    primary+=['R68_FairingBlade','R68_NoseShoulder','R68_DuctFloor','R68_IntakeBaffle']
    other=['Body_Tank','Seat_Rider','Body_BellyPan','Fender_Front','GuardBar_L','GuardBar_R','Radiator','Tire_Front','Headlight_Lens','Headlight_InnerMask','Cockpit_InnerPanel','Windscreen','Body_WindscreenSeat','Dashboard_CowlRim','Cockpit_R65_HoodBack','Engine_ClutchCover','Engine_CoverInset_R','Engine_CoverInset_L','Engine_AlternatorCover','Engine_Crankcase','Tire_Rear','Exhaust_Muffler','Exhaust_HeatShield','HeatShieldBolt_01','HeatShieldStandoff_01','Footpeg_R','Wheel_Front','Wheel_Rear','Fender_Front_MountSeat_R','Fender_Front_MountSeat_L','R68_SideCrest_L','R68_SideCrest_R']
    for lab in ['R','L']:
        other.extend(n+lab for n in ('GuardMount_Upper_','GuardMount_Lower_','Fork_Lower_','Fork_Stanchion_','R68_ForkPuck_','R68_ForkAmber_','Indicator_MountNut_','Indicator_Stem_','Indicator_Base_','Indicator_','Mirror_MountBase_','Headlight_PositionLens_','Headlight_PositionSeat_','Mirror_Stem_','Mirror_','Mirror_Glass_','Cockpit_GaugeCheek_'))
    other+=sorted(o.name for o in s.objects if o.name.startswith('R68_PanelBolt'))
    other.extend(['R68_RearSplashShield','Swingarm_Brace','ChainGuard','Fork_DustSeal_L','Fork_DustSeal_R'])
    info={};trees={}
    for n in primary+other:
        o=s.objects[n].evaluated_get(dg)
        me=o.to_mesh()
        me.calc_loop_triangles()
        v=np.empty(len(me.vertices)*3,dtype='f');me.vertices.foreach_get('co',v)
        f=np.empty(len(me.loop_triangles)*3,dtype=np.int32);me.loop_triangles.foreach_get('vertices',f)
        mat=np.array(o.matrix_world,dtype='f')
        v=v.reshape(-1,3)@mat[:3,:3].T+mat[:3,3];f=f.reshape(-1,3)
        assert len(f)>0,n
        tree=BVHTree.FromPolygons(v,f,all_triangles=True);trees[n]=(v,f,tree)
        bbox=np.array([v.min(axis=0),v.max(axis=0)])
        rec={'triangles':len(f),'vertices':len(v),'bbox':bbox.tolist(),'sha256':hashlib.sha256(v.tobytes()+f.tobytes()).hexdigest()}
        info[n]=rec;o.to_mesh_clear()
        if n in primary or n.startswith(('R68_','Indicator_','Headlight_Lens','Mirror_','Windscreen','Fender_Front','Body_Tank','Tire_','Exhaust_HeatShield','Body_WindscreenSeat','Cockpit_InnerPanel','Dashboard_CowlRim','Headlight_InnerMask')):
            edges=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
            edges.sort(axis=1);key=edges[:,0].astype('int64')*len(v)+edges[:,1]
            _,counts=np.unique(key,return_counts=True)
            a,b,c=v[f].transpose(1,0,2)
            q=np.linalg.norm(np.cross(b-a,c-a),axis=1)/2
            raw=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(f[i]).intersection(f[j])]
            from mathutils import Vector
            seen={k:Vector(v[k]) for i,j in raw for k in (*f[i],*f[j])}
            bad=[(i,j) for i,j in raw if not one_sided_boundary_contact(i,j,seen,f)]
            rec.update(open=int((counts==1).sum()),nonmanifold=int((counts!=2).sum()),degenerate=int((q<1e-13).sum()),self_raw=len(raw),unresolved=len(bad))
            if bad:rec['sample']=(v[f[[a for a,b in bad[:2]]]]*1000).tolist()
    pairs=[];mount=[];extra=[]
    def add(a,b,install=False):
        (mount if install else pairs).append((a,b))
    for i,a in enumerate(primary):
        for b in primary[i+1:]:
            add(a,b,(a,b) in [('Body_SideFairing','R68_FairingBlade'),('Body_NoseAssembly','R68_NoseShoulder')])
        for n in other:
            if n.startswith(('R68_PanelBolt','Indicator','Mirror_','R68_Fork')):continue
            add(a,n,n.startswith("R68_SideCrest_") and a=="Body_TankSideTrim")
    for lab in ['L','R']:
        for a,b in [('Indicator_MountNut_','Indicator_Stem_'),('Indicator_Base_','Indicator_Stem_'),('Indicator_Base_','Indicator_'),('R68_ForkPuck_','Fork_Lower_'),('R68_ForkAmber_','R68_ForkPuck_'),('Mirror_MountBase_','Mirror_Stem_'),('Mirror_','Mirror_Glass_')]:
            add(a+lab,b+lab,True)
        for n in ['Indicator_MountNut_','Mirror_MountBase_']:add('Body_NoseAssembly',n+lab,True)
        for n in ['R68_NoseShoulder','R68_FairingBlade','Body_SideFairing']:
            for suffix in ['Indicator_Base_','Indicator_Stem_','Indicator_']:add(n,suffix+lab)
        for i,n in enumerate(['SideFairing','SideFairing','SideFairing','SeatSide','MidSideCover']):
            key=f'R68_PanelBolt_{lab}_{i}'
            add('Body_'+n,key,True);add(key,key+'_Cap',True);add(key+'_Cap',key+'_Socket',True)
    for n in ['Dashboard_CowlRim','Cockpit_R65_HoodBack','Cockpit_GaugeCheek_L','Cockpit_GaugeCheek_R']:
        add('Windscreen',n);add('Body_WindscreenSeat',n)
    for lab in ['L','R']:
        add('Fender_Front','Fender_Front_MountSeat_'+lab,True)
        add('Fender_Front','Fork_Lower_'+lab)
        add('Fender_Front','R68_ForkPuck_'+lab)
        add('Fender_Front','R68_ForkAmber_'+lab)
        add('Tire_Front','Fork_Lower_'+lab)
    for label in ['Front','Rear']:add('Tire_'+label,'Wheel_'+label,True)
    for n in ['Exhaust_Muffler','Tire_Rear','Body_BellyPan','Footpeg_R']:add('Exhaust_HeatShield',n)
    for n in ['HeatShieldBolt_01','HeatShieldStandoff_01']:add('Exhaust_HeatShield',n,True)
    add('HeatShieldStandoff_01','Exhaust_Muffler',True)
    add('Fender_Front','Tire_Front')
    add('R68_RearSplashShield','Swingarm_Brace',True)
    for n in ['Tire_Rear','ChainGuard','Exhaust_Muffler','Seat_Rider']:add('R68_RearSplashShield',n)
    for lab in ['L','R']:
        add('Fender_Front','Fork_DustSeal_'+lab)
        add('Fender_Front','Fork_Stanchion_'+lab)
        add('Indicator_'+lab,'Body_NoseAssembly')
        add('Indicator_Base_'+lab,'Body_NoseAssembly')
        add('Headlight_InnerMask','Headlight_PositionLens_'+lab)
    add('Body_Tank','Seat_Rider')
    add('Body_Tank','Cockpit_InnerPanel')
    add('Dashboard_CowlRim','Cockpit_R65_HoodBack',True)
    def test(ps):
        res={}
        for a,b in ps:
            v,f,t=trees[a];hits=t.overlap(trees[b][2]);q={'count':len(hits)}
            if hits:
                p=v[f[[i for i,j in hits]]].mean(axis=1)*1000
                p[:,0]=abs(p[:,0])
                q['abs_xyz_mm']=np.array([p.min(0),p.max(0)]).round(2).tolist()
            res[a+'/'+b]=q
        return res
    body=test(pairs);fitted=test(mount)
    report={'parts':info,'check':body,'fitted':fitted,'version':bpy.app.version_string,'revision':s.get('revision'),'limits':'Selected static evaluated surfaces, no kinematics or certification.'}
    (Q/('r68_'+tag+'_audit.json')).write_text(json.dumps(report,indent=1))
    return {'bad':{n:[z.get(k) for k in ('nonmanifold','degenerate','unresolved')] for n,z in info.items() if any(z.get(k,0) for k in ('nonmanifold','degenerate','unresolved'))},'cross':{n:q['count'] for n,q in body.items() if q['count']},'miss':[n for n,q in fitted.items() if not q['count']]}
