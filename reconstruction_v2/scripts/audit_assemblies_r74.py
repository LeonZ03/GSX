"""Static inspection for the r74 assemblies, in a full or isolated scene."""
from detail_tools_r70 import *
from mathutils.bvhtree import BVHTree
import json
def audit(tag):
    s=bpy.context.scene
    dg=bpy.context.evaluated_depsgraph_get()
    def visible(n):
        return n in s.objects and not O[n].hide_render and O[n].type=='MESH'
    names=sorted(o.name for o in s.objects if visible(o.name) and o.name.startswith('R74_'))
    assert len(names)>40
    pairs=[];touches=[]
    def avoid(a,rs):pairs.extend((a,b) for b in rs)
    def fit(a,rs):touches.extend((a,b) for b in rs)
    for lab in ('L','R'):
        lap='R74_InnerLap_'+lab
        avoid(lap,['R68_FairingBlade','Body_SideFairing','Body_NoseAssembly','R68_DuctFloor',
            'Indicator_'+lab,'Indicator_Stem_'+lab,'R72_InletReturn_'+lab])
        fit(lap,['R68_NoseShoulder'])
        avoid('R68_NoseShoulder',['R71_Sill_'+lab,'R71_DuctWall_'+lab,'R71_Return_'+lab,'R71_IntakeLining_'+lab])
        # Inspect the fold and the skirt separately from the number plate.
        cheek='R74_FenderCheek_'+lab
        web='R74_StayWeb_'+lab
        fit(cheek,['LicensePlate_Carrier',web,'LicensePlate_LampHousing'])
        fit(web,['LicensePlate_Carrier','LicensePlate_Crossmember'])
        fit('R74_BackingRib_'+lab,['R70_PlateBacking','LicensePlate_Crossmember'])
        fit('R74_HoodLip_'+lab,['LicensePlate_LampHousing'])
        fit('R74_HoodFix_'+lab,['LicensePlate_LampHousing','R74_HoodFix_'+lab+'_Recess'])
        fit('R72_Fairlead_'+lab,['LicensePlate_Carrier','R72_LicenseStay_'+lab])
        casing='Indicator_Rear_Housing_'+lab
        lens='Indicator_Rear_Lens_'+lab
        bulb='Indicator_Rear_Bulb_'+lab
        fit(casing,[bulb,'R74_RearBezel_'+lab])
        fit(lens,['R74_RearBezel_'+lab])
        avoid(lens,[bulb,'Indicator_Rear_Stem_'+lab,'Indicator_Rear_Bridge_'+lab,'R72_TurnBoot_'+lab])
        for j in range(5):fit('R74_StalkRidge_'+lab+str(j),['Indicator_Rear_Bridge_'+lab])
        for j in range(13):
            n='R74_OpticalRib_'+lab+str(j)
            fit(n,[casing]);avoid(n,[bulb,lens])
        avoid(cheek,[lens,casing,'R70_PlateBacking','LicensePlate','Reflector_Rear'])
        avoid(web,['LicensePlate','Reflector_Rear','R72_TagLightWindow'])
    fit('R74_LowerTongue',['R70_PlateBacking','R74_TongueBoss'])
    fit('R74_VisorBand',['R74_VisorStamp','LicensePlate_ReflectorBridge'])
    fit('R72_TagLightSeal',['LicensePlate_LampLens','LicensePlate_LampHousing'])
    fit('LicensePlate_LampLens',['R72_TagLightWindow'])
    for n in names+sorted(o.name for o in s.objects if visible(o.name) and o.name.startswith(('R72_PlateRail_','R72_TurnBoot','Indicator_Rear_','LicensePlate_IndicatorBridge'))):
        if n.startswith('R74_InnerLap'):continue
        avoid(n,['Taillight_Lens','Taillight_Housing','Tire_Rear','R68_RearSplashShield','Exhaust_Muffler','Exhaust_HeatShield'])
    avoid('LicensePlate',['LicensePlate_LampLens','LicensePlate_LampHousing','Reflector_Rear','LicensePlate_Carrier','R72_TagLightWindow','R74_LowerTongue'])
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
    (Q/f'r74_{tag}_detail.json').write_text(json.dumps(res,indent=1),encoding='utf8')
    return dict(bad=bad,cross={n:q for n,q in hits.items() if q},miss=[n for n,q in fit.items() if not q],skipped=res['skipped'])
