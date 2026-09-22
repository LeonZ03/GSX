"""Check visible panel geometry, static clearances and viewport/render parity."""
import bpy,bmesh,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
from audit_fuel_cap_r38 import one_sided_boundary_contact
V=Path(__file__).resolve().parents[1]

def run(s,changed):
 dg=bpy.context.evaluated_depsgraph_get();cache={};quality={}
 neighbors=['Body_NoseAssembly','Body_Tank','Body_TankSideTrim','Body_SeatSide','Body_MidSideCover','Body_SideFairing','Body_BellyPan','Body_SideIntakeInner_L','Body_SideIntakeInner_R','Seat_Rider','Tire_Front','Fork_Stanchion_L','Fork_Stanchion_R','Fork_Lower_L','Fork_Lower_R','GuardBar_L','GuardBar_R']
 names=sorted(set(n for n in changed+neighbors if n in s.objects and not s.objects[n].hide_render and s.objects[n].type=='MESH'))
 for n in names:
  ev=s.objects[n].evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles()
  vs=[ev.matrix_world@v.co for v in me.vertices];fs=[tuple(t.vertices) for t in me.loop_triangles];tree=BVHTree.FromPolygons(vs,fs,all_triangles=True)
  bm=bmesh.new();bm.from_mesh(me);parent=list(range(len(vs)))
  def root(i):
   while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
   return i
  for e in me.edges:a,b=map(root,e.vertices);parent[a]=b
  counts={}
  for i in range(len(vs)):r=root(i);counts[r]=counts.get(r,0)+1
  raw=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(fs[i]).intersection(fs[j])]
  bad=[(i,j) for i,j in raw if not one_sided_boundary_contact(i,j,vs,fs)]
  q={'vertices':len(vs),'faces':len(me.polygons),'boundary':sum(e.is_boundary for e in bm.edges),'nonmanifold':sum(not e.is_manifold for e in bm.edges),'zero_area':sum(f.calc_area()<1e-13 for f in bm.faces),'components':sorted(counts.values(),reverse=True),'self_raw':len(raw),'self_unresolved':len(bad)}
  if bad:q['self_points_mm']=[[[c*1000 for c in vs[k]] for f in [fs[i],fs[j]] for k in f] for i,j in bad[:3]]
  quality[n]=q;cache[n]=(vs,fs,tree);bm.free();ev.to_mesh_clear();print('AUDIT',n,{k:v for k,v in q.items() if k!='self_points_mm'},flush=True)
 pairs=[('Body_SideFairing',n) for n in ['Body_NoseAssembly','Body_BellyPan','Body_TankSideTrim','Body_MidSideCover','Radiator','Tire_Front','GuardBar_L','GuardBar_R']]
 pairs += [('Body_TankSideTrim','Body_NoseAssembly')]
 pairs += [('Body_SeatSide',n) for n in ['Body_MidSideCover','Body_TankSideTrim','Body_Tank','Seat_Rider']]
 pairs += [('Radiator',n) for n in ['Tire_Front','Fork_Stanchion_L','Fork_Stanchion_R','Body_Tank']]
 pairs += [('Body_SideIntakeInner_'+lab,n) for lab in ['L','R'] for n in ['Body_Tank','Body_SeatSide','Body_TankSideTrim']]
 crossing={}
 for a,b in pairs:
  if a not in cache or b not in cache:continue
  hits=cache[a][2].overlap(cache[b][2]);q={'count':len(hits)}
  if hits:q['points_mm']=[[[c*1000 for c in cache[k][0][ix]] for ix in cache[k][1][tri]] for i,j in hits[:2] for k,tri in [(a,i),(b,j)]]
  crossing[a+'/'+b]=q
 contacts={n:len(cache['Radiator'][2].overlap(cache[n][2])) for n in cache if n.startswith(('Radiator_Fin','Radiator_Core'))}
 from repair_head_seam_r58 import seam_probe
 seam=seam_probe(s)
 result={'revision':'r62','quality':quality,'nonmating_pairs':crossing,'radiator_frame_contacts':contacts,'visible_nonrender_geometry':[o.name for o in s.objects if o.type in ['MESH','CURVE'] and o.hide_render and o.visible_get()],'retired_shell_visibility':{n:{'hide_viewport':s.objects[n].hide_viewport,'hide_render':s.objects[n].hide_render,'visible':s.objects[n].visible_get()} for n in ['Body_UpperCowling','Body_CowlingSide','Body_UpperSideCowl']},'head_seam':{k:v for k,v in seam.items() if k!='samples'},'acceptance':'NOT_PASSED; bounded static geometry and display check, not calibrated likeness'}
 (V/'qa/r62_geometry.json').write_text(json.dumps(result,indent=2));return result
