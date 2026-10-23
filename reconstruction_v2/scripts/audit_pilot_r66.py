"""Focused evaluated-geometry inspection; no implicit acceptance or save."""
import bpy,bmesh,json,math,hashlib,struct
from mathutils.bvhtree import BVHTree
from audit_fuel_cap_r38 import one_sided_boundary_contact
from rebuild_shell_r66 import V

def run(report):
 s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
 names=set(report['changed'])|{'Body_Tank','Body_SeatSide','Body_MidSideCover','Body_BellyPan','Radiator','GuardBar_L','GuardBar_R','Fender_Front','Tire_Front'}
 names={n for n in names if n in s.objects and s.objects[n].type=='MESH' and not s.objects[n].hide_render}
 cache={};quality={}
 for n in sorted(names):
  o=s.objects[n];ev=o.evaluated_get(dg);me=ev.to_mesh();me.calc_loop_triangles()
  vs=[ev.matrix_world@v.co for v in me.vertices];fs=[tuple(t.vertices) for t in me.loop_triangles]
  bm=bmesh.new();bm.from_mesh(me);tree=BVHTree.FromPolygons(vs,fs,all_triangles=True)
  raw=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(fs[i]).intersection(fs[j])]
  bad=[(i,j) for i,j in raw if not one_sided_boundary_contact(i,j,vs,fs)]
  q={'vertices':len(vs),'faces':len(me.polygons),'open_edges':sum(e.is_boundary for e in bm.edges),'nonmanifold':sum(not e.is_manifold for e in bm.edges),'zero_area':sum(f.calc_area()<1e-13 for f in bm.faces),'self_raw':len(raw),'self_unresolved':len(bad),'bbox':[[min(v[k] for v in vs),max(v[k] for v in vs)] for k in range(3)]}
  h=hashlib.sha256()
  for v in vs:h.update(struct.pack('<3f',*v))
  for f in fs:h.update(struct.pack('<3I',*f))
  q['evaluated_sha256']=h.hexdigest();quality[n]=q;cache[n]=(vs,fs,tree)
  bm.free();ev.to_mesh_clear();print('PILOT_QA',n,q,flush=True)
  (V/'qa/r66_geometry_partial.json').write_text(json.dumps(quality,indent=2))
 pairs=[]
 for other in ['Body_NoseAssembly','Body_TankSideTrim','Body_SideUpperReturn','Body_MidSideCover','Body_SeatSide','Body_BellyPan','Radiator','GuardBar_L','GuardBar_R','Tire_Front','Fender_Front']:
  pairs.append(('Body_SideFairing',other))
 for other in ['Body_NoseAssembly','Body_Tank','Body_SeatSide','Body_SideUpperReturn','Body_TankUnderCowl']:
  pairs.append(('Body_TankSideTrim',other))
 intersections={}
 for a,b in pairs:
  if a not in cache or b not in cache:continue
  hits=cache[a][2].overlap(cache[b][2]);intersections[a+'/'+b]={'raw_surface_pairs':len(hits),'examples':[[[list(cache[a][0][k]) for k in cache[a][1][i]],[list(cache[b][0][k]) for k in cache[b][1][j]]] for i,j in hits[:3]]}
 result={'quality':quality,'pair_intersections':intersections,'scope':'Specified visible pilot and immediate neighbours; no all-vehicle or motion claim','acceptance':'NOT_PASSED until unresolved items reviewed'}
 (V/'qa/r66_geometry.json').write_text(json.dumps(result,indent=2));return result
