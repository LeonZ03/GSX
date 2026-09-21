"""Inspect the evaluated front revision; geometry checks do not certify likeness."""
import bpy,bmesh,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
from audit_fuel_cap_r38 import one_sided_boundary_contact
V=Path(__file__).resolve().parents[1]

def run(s):
    dg=bpy.context.evaluated_depsgraph_get();data={};quality={}
    names=['Body_NoseAssembly','Headlight_Lens','Headlight_InnerMask','Headlight_Reflector','Headlight_Housing','Body_SideFairing','Cockpit_InnerPanel','Windscreen','Body_WindscreenSeat']
    names += [o.name for o in s.objects if o.name.startswith(('Headlight_PositionLens_','Headlight_PositionReflector_','Headlight_PositionSeat_','Headlight_OpticShelf_','Windscreen_R53_','Windscreen_R54_')) and not o.hide_render]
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
        print('AUDIT',n,quality[n],flush=True);bm.free();ev.to_mesh_clear();data[n]=(vs,fs,tree)
    pairs=[('Body_NoseAssembly',n) for n in ['Headlight_Lens','Headlight_InnerMask','Headlight_PositionLens_L','Headlight_PositionLens_R','Body_SideFairing','Cockpit_InnerPanel','Windscreen','Body_WindscreenSeat']]
    pairs += [('Headlight_Lens',n) for n in ['Headlight_Reflector','Headlight_Housing']+[n for n in names if n.startswith('Headlight_OpticShelf_')]]
    pairs += [('Headlight_PositionLens_'+side,'Headlight_PositionReflector_'+side) for side in ['L','R']]
    pairs += [('Body_WindscreenSeat','Windscreen'),('Body_WindscreenSeat','Cockpit_InnerPanel'),('Body_WindscreenSeat','Headlight_Lens')]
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
    report={'revision':'r54','quality':quality,'surface_crossing_candidates':crossing,'intentional_mount_candidates':mounts,'acceptance':'NOT_PASSED; reference-derived model without calibrated photo accuracy certification'}
    (V/'qa/r54_geometry.json').write_text(json.dumps(report,indent=2));return report
