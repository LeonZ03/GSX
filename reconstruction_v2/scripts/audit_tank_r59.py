"""Tank topology, adjoining panels, filler seating and installed profile."""
import bpy,bmesh,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from audit_fuel_cap_r38 import one_sided_boundary_contact
V=Path(__file__).resolve().parents[1]

def run(s,revision='r59'):
    dg=bpy.context.evaluated_depsgraph_get();cache={};quality={}
    names=['Body_Tank','Body_TankSideTrim','Seat_Rider','Body_SeatSide','Body_SideFairing','Cockpit_InnerPanel','Body_NoseAssembly','Body_BellyPan']
    names += [o.name for o in s.objects if o.name.startswith('FuelCap') and not o.hide_render]
    for n in names:
        ev=s.objects[n].evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles()
        vs=[ev.matrix_world@v.co for v in me.vertices];fs=[tuple(t.vertices) for t in me.loop_triangles]
        tree=BVHTree.FromPolygons(vs,fs,all_triangles=True);bm=bmesh.new();bm.from_mesh(me)
        parent=list(range(len(vs)))
        def root(a):
            while parent[a]!=a:parent[a]=parent[parent[a]];a=parent[a]
            return a
        for e in me.edges:a,b=map(root,e.vertices);parent[a]=b
        counts={}
        for i in range(len(vs)):r=root(i);counts[r]=counts.get(r,0)+1
        raw=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(fs[i]).intersection(fs[j])]
        contacts=sum(one_sided_boundary_contact(i,j,vs,fs) for i,j in raw)
        q={'vertices':len(vs),'faces':len(me.polygons),'boundary':sum(e.is_boundary for e in bm.edges),'nonmanifold':sum(not e.is_manifold for e in bm.edges),'zero_area':sum(f.calc_area()<1e-13 for f in bm.faces),'components':sorted(counts.values(),reverse=True),'self_raw':len(raw),'boundary_contacts':contacts,'self_unresolved':len(raw)-contacts}
        if raw and n=='Body_Tank':
            q['self_locations']=[{'a':i,'b':j,'points_mm':[[c*1000 for c in vs[k]] for f in [fs[i],fs[j]] for k in f]} for i,j in raw if not one_sided_boundary_contact(i,j,vs,fs)]
        quality[n]=q;cache[n]=(vs,fs,tree);bm.free();ev.to_mesh_clear();print('AUDIT',n,q,flush=True)
    pairs=[('Body_Tank',n) for n in ['Body_TankSideTrim','Seat_Rider','Body_SeatSide','Body_NoseAssembly','Cockpit_InnerPanel','Body_SideFairing']]
    pairs += [('Body_TankSideTrim',n) for n in ['Body_SideFairing','Body_SeatSide','Seat_Rider']]
    pairs += [('Body_SeatSide','Seat_Rider'),('Body_SideFairing','Body_BellyPan'),('Body_NoseAssembly','Body_SideFairing')]
    crossing={a+'/'+b:len(cache[a][2].overlap(cache[b][2])) for a,b in pairs}
    mounts={n+'/Body_Tank':len(cache[n][2].overlap(cache['Body_Tank'][2])) for n in names if n.startswith('FuelCap')}
    donor=BVHTree.FromObject(s.objects['Tool_TankR47SurfaceNormals'],dg)
    crown=[]
    for y in range(-175,341,5):
        p,n,j,d=donor.ray_cast(Vector((0,y*.001,1.5)),Vector((0,0,-1)))
        if p:crown.append([y,p.z*1000])
    cap=s.objects['FuelCap_Gasket'];poly=max(cap.data.polygons,key=lambda p:p.area)
    normal=(cap.matrix_world.to_3x3()@poly.normal).normalized()
    if normal.z<0:normal=-normal
    center=sum((cap.matrix_world@v.co for v in cap.data.vertices),Vector())/len(cap.data.vertices)
    # Sample the underside of the outer gasket rim against the uncut tank land.
    vs=cache['FuelCap_Gasket'][0];axial=[(p-center).dot(normal) for p in vs];amin=min(axial)
    radii=[((p-center)-normal*(p-center).dot(normal)).length for p in vs];radius=max(radii)
    ring=[p for p,a,r in zip(vs,axial,radii) if a<amin+1e-5 and r>radius-1e-5]
    seat=[]
    for p in ring:
        q,n,j,d=donor.find_nearest(p);seat.append(d*1000)
    # Upper trim boundary is measured near the actual new tank surface, not just
    # checked for overlaps. Keep diagnostics explicit at the two trim end tips.
    joint=[];o=s.objects['Body_TankSideTrim']
    witnesses=json.loads(o.get('r59_trim_targets','[]'))
    for i,xyz in enumerate(witnesses):
        p=Vector(xyz)*.001
        a,_,_,_=cache['Body_Tank'][2].find_nearest(p)
        b,_,_,d=cache['Body_TankSideTrim'][2].find_nearest(a)
        joint.append({'sample':i,'tank_mm':list(a*1000),'trim_mm':list(b*1000),'gap_mm':d*1000})
    seal_tree=cache['FuelCap_Gasket'][2]
    ring_to_wall=[]
    for p in ring:
        q,n,j,d=cache['Body_Tank'][2].find_nearest(p);ring_to_wall.append(d*1000)
    mounts['FuelCap_Gasket/FuelCap']=len(seal_tree.overlap(cache['FuelCap'][2]))
    report={'revision':revision,'quality':quality,'surface_crossing_candidates':crossing,'intentional_cap_mount_candidates':mounts,'crown_samples_mm':crown,'crown_peak_mm':max(crown,key=lambda p:p[1]),'cap_normal':list(normal),'cap_forward_tilt_deg':math.degrees(math.atan2(normal.y,normal.z)),'gasket_rim_to_uncut_land_mm':{'count':len(seat),'min':min(seat) if seat else None,'max':max(seat) if seat else None,'mean':sum(seat)/len(seat) if seat else None},'gasket_rim_to_recess_wall_mm':{'min':min(ring_to_wall),'max':max(ring_to_wall)},'tank_trim_joint':joint,'acceptance':'NOT_PASSED; static construction checks, no dimensional or calibrated photo likeness certification'}
    from repair_head_seam_r58 import seam_probe
    head=seam_probe(s)
    report['preserved_head_seam']={k:v for k,v in head.items() if k!='samples'}
    (V/'qa'/f'{revision}_geometry.json').write_text(json.dumps(report,indent=2));return report
