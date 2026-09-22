"""Bounded geometry and installation checks for the five-part r61 candidate."""
import bpy,bmesh,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
from audit_fuel_cap_r38 import one_sided_boundary_contact
V=Path(__file__).resolve().parents[1]

def run(s,changed):
 dg=bpy.context.evaluated_depsgraph_get();cache={};quality={}
 names=sorted(set([n for n in changed if n in s.objects and not s.objects[n].hide_render]+['Body_Tank','Seat_Rider','Body_SeatSide','Body_NoseAssembly','Body_BellyPan','Cockpit_InnerPanel','GuardBar_L','GuardBar_R','Tire_Front','Tire_Rear','Fender_Front_Mount_L','Fender_Front_Mount_R']))
 names=[n for n in names if n in s.objects and s.objects[n].type in ['MESH','CURVE']]
 for n in names:
  ev=s.objects[n].evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles()
  vs=[ev.matrix_world@v.co for v in me.vertices];fs=[tuple(t.vertices) for t in me.loop_triangles];tree=BVHTree.FromPolygons(vs,fs,all_triangles=True);bm=bmesh.new();bm.from_mesh(me)
  parent=list(range(len(vs)))
  def root(a):
   while parent[a]!=a:parent[a]=parent[parent[a]];a=parent[a]
   return a
  for e in me.edges:a,b=map(root,e.vertices);parent[a]=b
  counts={}
  for i in range(len(vs)):r=root(i);counts[r]=counts.get(r,0)+1
  raw=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(fs[i]).intersection(fs[j])]
  bad=[(i,j) for i,j in raw if not one_sided_boundary_contact(i,j,vs,fs)]
  q={'vertices':len(vs),'faces':len(me.polygons),'boundary':sum(e.is_boundary for e in bm.edges),'nonmanifold':sum(not e.is_manifold for e in bm.edges),'zero_area':sum(f.calc_area()<1e-13 for f in bm.faces),'components':sorted(counts.values(),reverse=True),'self_raw':len(raw),'self_unresolved':len(bad)}
  if bad:q['self_points_mm']=[[[c*1000 for c in vs[k]] for f in [fs[i],fs[j]] for k in f] for i,j in bad[:12]]
  quality[n]=q;cache[n]=(vs,fs,tree);bm.free();ev.to_mesh_clear();print('AUDIT',n,{k:v for k,v in q.items() if k!='self_points_mm'},flush=True)
 pairs=[('Body_SideFairing',n) for n in ['Body_NoseAssembly','Body_BellyPan','Body_TankSideTrim','Body_MidSideCover','GuardBar_L','GuardBar_R','Tire_Front']]
 pairs += [('Body_TankSideTrim','Body_Tank'),('Body_TankSideTrim','Body_SeatSide'),('Body_MidSideCover','Body_SeatSide'),('Body_MidSideCover','Seat_Rider'),('Fender_Front','Tire_Front'),('Body_Tail','Seat_Pillion'),('Body_Tail','Seat_Rider'),('Body_PillionBase','Seat_Rider'),('Body_PillionBase','Seat_Pillion'),('Body_PillionSidePanel','Body_Tail'),('Body_PillionBase','Body_Tail'),('Body_SeatSide','Body_Tail'),('LicensePlate','Tire_Rear')]
 pairs += [(n,t) for n in ['Body_SideIntakeInner_L','Body_SideIntakeInner_R'] for t in ['Body_Tank','Body_SeatSide','Body_TankSideTrim','Body_SideFairing']]
 crossing={}
 for a,b in pairs:
  if a not in cache or b not in cache:continue
  hits=cache[a][2].overlap(cache[b][2]);crossing[a+'/'+b]={'count':len(hits)}
  if hits:crossing[a+'/'+b]['points_mm']=[[[c*1000 for c in cache[k][0][ix]] for ix in cache[k][1][tri]] for i,j in hits[:3] for k,tri in [(a,i),(b,j)]]
 mounts=[('Body_PillionBase','Seat_Pillion_Pan'),('LicensePlate_Carrier','Body_Tail'),('LicensePlate_Carrier','LicensePlate_Crossmember'),('LicensePlate_Crossmember','LicensePlate'),('LicensePlate_Carrier','LicensePlate_LampHousing'),('LicensePlate_LampHousing','LicensePlate_LampLens'),('LicensePlate_ReflectorBridge','LicensePlate'),('LicensePlate_ReflectorBridge','Reflector_Rear_Housing'),('Reflector_Rear_Housing','Reflector_Rear'),('LicensePlate_IndicatorBridge','LicensePlate_Carrier')]
 for lab in ['L','R']:
  mounts += [('Mirror_'+lab,'Mirror_Glass_'+lab),('Mirror_'+lab,'Mirror_InternalBallSeat_'+lab),('Mirror_Stem_'+lab,'Mirror_InternalBallSeat_'+lab),('Mirror_Stem_'+lab,'Mirror_MountBase_'+lab),('Mirror_MountBase_'+lab,'Body_NoseAssembly'),('Fender_Front','Fender_Front_MountSeat_'+lab),('Fender_Front_MountSeat_'+lab,'Fender_Front_Mount_'+lab),('LicensePlate_IndicatorBridge','Indicator_Rear_Bridge_'+lab),('Indicator_Rear_Housing_'+lab,'Indicator_Rear_Lens_'+lab)]
 contacts={a+'/'+b:len(cache[a][2].overlap(cache[b][2])) for a,b in mounts if a in cache and b in cache}
 contained={}
 for lab in ['L','R']:
  a='Mirror_'+lab;b='Mirror_InternalBallSeat_'+lab
  pts=cache[b][0];p=sum(pts,pts[0]*0)/len(pts);q,n,idx,d=cache[a][2].find_nearest(p)
  contained[a+'/'+b]={'center_inside_shell':(p-q).dot(n)<0,'center_to_surface_mm':d*1000}
 from repair_head_seam_r58 import seam_probe
 seam=seam_probe(s)
 result={'revision':'r61','quality':quality,'nonmating_pairs':crossing,'intentional_mount_contacts':contacts,'contained_mount_probes':contained,'head_seam':{k:v for k,v in seam.items() if k!='samples'},'acceptance':'NOT_PASSED; bounded static geometry checks, not measured likeness'}
 (V/'qa/r61_geometry.json').write_text(json.dumps(result,indent=2));return result
