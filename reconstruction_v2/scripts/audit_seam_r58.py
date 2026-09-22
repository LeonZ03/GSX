"""Inspect the evaluated front revision; geometry checks do not certify likeness."""
import bpy,bmesh,json,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
from audit_fuel_cap_r38 import one_sided_boundary_contact
V=Path(__file__).resolve().parents[1]

def run(s):
    dg=bpy.context.evaluated_depsgraph_get();data={};quality={}
    names=['Body_NoseAssembly','Headlight_Lens','Headlight_InnerMask','Headlight_Reflector','Headlight_Housing','Body_SideFairing','Cockpit_InnerPanel','Windscreen','Body_WindscreenSeat','Headlight_Bulb','Headlight_BulbSocket','Headlight_FilamentShield','Headlight_FilamentSupport','Body_TankSideTrim','Body_BellyPan']
    names += [o.name for o in s.objects if o.name.startswith(('Headlight_PositionLens_','Headlight_PositionReflector_','Headlight_PositionSeat_','Headlight_OpticShelf_','Windscreen_R53_','Windscreen_R54_')) and not o.hide_render]
    names += ['Indicator_'+side for side in ['L','R']]
    names += ['Indicator_'+stem+'_'+side for stem in ['Stem','Bulb','MountNut','Base'] for side in ['L','R']]
    for n in names:
        ev=s.objects[n].evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles()
        vs=[ev.matrix_world@v.co for v in me.vertices];fs=[tuple(t.vertices) for t in me.loop_triangles]
        tree=BVHTree.FromPolygons(vs,fs,all_triangles=True);bm=bmesh.new();bm.from_mesh(me)
        parent=list(range(len(vs)))
        def root(a):
            while parent[a]!=a:parent[a]=parent[parent[a]];a=parent[a]
            return a
        for e in me.edges:a,c=map(root,e.vertices);parent[a]=c
        counts={}
        for i in range(len(vs)):r=root(i);counts[r]=counts.get(r,0)+1
        raw=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(fs[i]).intersection(fs[j])]
        contact=sum(one_sided_boundary_contact(i,j,vs,fs) for i,j in raw)
        quality[n]={'vertices':len(vs),'faces':len(me.polygons),'boundary':sum(e.is_boundary for e in bm.edges),'nonmanifold':sum(not e.is_manifold for e in bm.edges),'zero_area':sum(f.calc_area()<1e-13 for f in bm.faces),'components':sorted(counts.values(),reverse=True),'self_raw':len(raw),'boundary_contacts':contact,'self_unresolved':len(raw)-contact}
        if n=='Body_TankSideTrim':quality[n]['evaluated_sha256']=hashlib.sha256(repr(([[float(c) for c in p] for p in vs],fs)).encode()).hexdigest()
        print('AUDIT',n,quality[n],flush=True);bm.free();ev.to_mesh_clear();data[n]=(vs,fs,tree)
    pairs=[('Body_NoseAssembly',n) for n in ['Headlight_Lens','Headlight_InnerMask','Headlight_PositionLens_L','Headlight_PositionLens_R','Body_SideFairing','Cockpit_InnerPanel','Windscreen','Body_WindscreenSeat']]
    pairs += [('Headlight_Lens',n) for n in ['Headlight_Reflector','Headlight_Housing']+[n for n in names if n.startswith('Headlight_OpticShelf_')]]
    pairs += [('Headlight_PositionLens_'+side,'Headlight_PositionReflector_'+side) for side in ['L','R']]
    pairs += [('Body_WindscreenSeat','Windscreen'),('Body_WindscreenSeat','Cockpit_InnerPanel'),('Body_WindscreenSeat','Headlight_Lens')]
    pairs += [('Body_SideFairing','Body_TankSideTrim'),('Body_SideFairing','Body_BellyPan')]
    pairs += [('Headlight_InnerMask','Headlight_Lens')]
    # The rounded forward terminal also needs actual wheel-opening clearance.
    front_neighbours=['Fender_Front','Tire_Front','Fork_Lower_L','Fork_Lower_R','Fork_Stanchion_L','Fork_Stanchion_R']
    for n in front_neighbours:
        ev=s.objects[n].evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles()
        vs=[ev.matrix_world@v.co for v in me.vertices];fs=[tuple(a.vertices) for a in me.loop_triangles]
        data[n]=(vs,fs,BVHTree.FromPolygons(vs,fs,all_triangles=True));ev.to_mesh_clear()
        pairs.append(('Body_SideFairing',n))
    crossing={a+'/'+b:len(data[a][2].overlap(data[b][2])) for a,b in pairs}
    mounts={}
    for side in ['L','R']:
        for i in range(2):
            base='Windscreen_R53_'+side+'_'+str(i)
            pad='Windscreen_R54_Mount_'+side+'_'+str(i)
            tie='Windscreen_R54_Tie_'+side+'_'+str(i)
            for a,b in [('Body_WindscreenSeat',tie),(tie,pad),('Body_NoseAssembly',pad),(pad,base+'_Grommet'),(base+'_Grommet',base+'_Washer'),(base+'_Washer',base+'_Bolt')]:
                mounts[a+'/'+b]=len(data[a][2].overlap(data[b][2]))
    for a,b in [('Body_WindscreenSeat','Windscreen_R54_UpperSeal'),('Windscreen_R54_UpperSeal','Windscreen')]:
        mounts[a+'/'+b]=len(data[a][2].overlap(data[b][2]))
    for side in ['L','R']:
        for a,b in [('Body_NoseAssembly','Indicator_MountNut_'+side),('Body_NoseAssembly','Indicator_Stem_'+side),('Indicator_MountNut_'+side,'Indicator_Stem_'+side),('Indicator_Stem_'+side,'Indicator_Base_'+side),('Indicator_Base_'+side,'Indicator_'+side)]:
            mounts[a+'/'+b]=len(data[a][2].overlap(data[b][2]))
    report={'revision':'r58','quality':quality,'surface_crossing_candidates':crossing,'intentional_mount_candidates':mounts,'acceptance':'NOT_PASSED; reference-derived model without calibrated photo accuracy certification'}
    baseline=json.loads((V/'qa/r55_trim_parent_check.json').read_text())
    if quality['Body_TankSideTrim']['evaluated_sha256']==baseline['evaluated_sha256'] and quality['Body_TankSideTrim']['self_raw']==baseline['self_raw']:
        report['known_unchanged_issues']={'Body_TankSideTrim':{'self_candidates':baseline['self_raw'],'parent_revision':baseline['revision'],'evaluated_sha256':baseline['evaluated_sha256'],'status':'EXISTING_UNMODIFIED_NOT_FIXED'}}
    from repair_head_seam_r58 import seam_probe
    report['seam']=seam_probe(s)
    # Additional rays test that the fairing covers the region immediately below
    # the seam, instead of finding a nearby but disconnected sheet.
    coverage=[]
    from mathutils import Vector
    for side in [-1,1]:
        for a in report['seam']['samples']:
            if a['side']!=side or not 300<=a['edge_mm'][1]<=850:continue
            x,y,z=a['edge_mm']
            loc,n,j,d=data['Body_SideFairing'][2].ray_cast(Vector((side*1.,y*.001,(z-5)*.001)),Vector((-side,0,0)))
            coverage.append({'side':side,'y_mm':y,'covered_5mm_below':loc is not None,'outer_mm':[c*1000 for c in loc] if loc else None})
    report['seam']['under_edge_coverage']=coverage
    report['seam']['coverage_misses']=sum(not a['covered_5mm_below'] for a in coverage)
    (V/'qa/r58_geometry.json').write_text(json.dumps(report,indent=2));return report
