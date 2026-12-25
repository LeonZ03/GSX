"""Static inspection for the r71 assemblies, in a full or isolated scene."""
from detail_tools_r70 import *
from mathutils.bvhtree import BVHTree
import json
def audit(tag):
    s=bpy.context.scene
    dg=bpy.context.evaluated_depsgraph_get()
    def visible(n):
        return n in s.objects and not O[n].hide_render and O[n].type=='MESH'
    names=sorted(o.name for o in s.objects if visible(o.name) and o.name.startswith(
        ('R71_','Taillight_','Headlight_','Ignition_','Dashboard','ForkCap_','Cockpit_R65_HoodBack','LicensePlate_RootBolt')))
    pairs=[];touches=[]
    lights=['Headlight_'+n for n in ['Lens','InnerMask','Housing','Reflector','BulbSocket','FilamentShield','Bulb']]
    small=[n for n in names if n.startswith('Headlight_Position')]
    def check(left,right):
        pairs.extend((a,b) for a in left for b in right)
    check(['Body_NoseAssembly'],lights+small)
    check(lights,small)
    check(['Headlight_Lens'],lights[1:]+['Headlight_FilamentSupport'])
    check(['Headlight_Reflector'],['Headlight_InnerMask','Headlight_Housing'])
    check([n for n in names if n.startswith(('R71_Intake','R71_Return','R71_Duct','R71_Vane','R71_Sill'))],['Headlight_Lens','Headlight_Reflector'])
    check(['R68_DuctFloor'],[n for n in names if n.startswith(('R71_Intake','R71_Return','R71_Duct','R71_Vane','R71_Sill'))])
    check(['R71_UpperFlutes','R71_ReflectorShelf'],['Headlight_Lens','Headlight_InnerMask','Headlight_FilamentShield'])
    gauge=[n for n in names if n.startswith(('R71_Dash','Dashboard_Indicator','Dashboard_Button'))]+['Dashboard','Dashboard_CowlRim','Dashboard_Bezel','Dashboard_LCD','Cockpit_R65_HoodBack']
    lock=[n for n in names if n.startswith(('R71_Key','Ignition_','R71_Ign'))]
    check(gauge,lock+['Windscreen','Body_WindscreenSeat','PhoneMount','BrakeReservoir'])
    check(lock,['SteeringDamper','PhoneMount','R70_Reservoir','BrakeReservoir','Windscreen'])
    rear=[n for n in names if n.startswith(('R71_Tray','R71_Arch','R71_Rear','R71_Lid','R71_Fender'))]
    check([n for n in rear if not n.startswith('R71_Rear')],['Taillight_Lens'])
    # Raised optical reliefs are molded into the rear lens face.
    touches.extend((f'R71_RearLensReed{j}','Taillight_Lens') for j in range(5))
    check(rear,['Tire_Rear','LicensePlate','Indicator_Rear_Lens_L','Indicator_Rear_Lens_R','Exhaust_Muffler'])
    check(['Taillight_Lens','Taillight_Housing'],['Tire_Rear','LicensePlate_Carrier','LicensePlate_IndicatorBridge','R71_Tray'])
    touches.extend([('Taillight_Lens','Taillight_Housing'),('R71_RearGuide','Taillight_Lens')])
    for lab in ['L','R']:
        touches.append(('Headlight_PositionReflector_'+lab,'Headlight_PositionSeat_'+lab))
    touches.extend([('R68_NoseShoulder','Body_NoseAssembly'),('Dashboard_CowlRim','Cockpit_R65_HoodBack'),('Dashboard_LCD','Dashboard_Bezel'),
       ('Ignition_Rim','Ignition_Barrel'),('R71_Tray','Body_Tail'),('R71_Lid','LicensePlate_Carrier')])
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
    (Q/f'r71_{tag}_detail.json').write_text(json.dumps(res,indent=1),encoding='utf8')
    return dict(bad=bad,cross={n:q for n,q in hits.items() if q},miss=[n for n,q in fit.items() if not q],skipped=res['skipped'])
