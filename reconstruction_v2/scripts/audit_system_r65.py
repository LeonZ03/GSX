"""Evaluated candidate audit. Explicit pair contracts, no all-pose claim."""
import bpy,bmesh,hashlib,struct
from mathutils.bvhtree import BVHTree
from audit_fuel_cap_r38 import one_sided_boundary_contact

def run(s,report):
 pairs=[]
 for g in report['groups'].values():
  for p in g.get('pairs',[]):pairs.append((p['a'],p['b'],p['kind']))
  for key,kind in [('adjacent_pairs','clearance'),('nonmating_pairs','clearance'),('installation_pairs','mount')]:
   for p in g.get(key,[]):
    if isinstance(p,dict):pairs.append((p['a'],p['b'],kind))
    else:pairs.append((p[0],p[1],kind))
 from audit_owner_panels_r64 import PANELS,ENGINE,FIXED
 pairs += [('Body_SideFairing',n,'clearance') for n in ['Body_NoseAssembly','Body_TankSideTrim','Body_MidSideCover','Body_SeatSide','Body_BellyPan','Body_SideUpperReturn','Radiator','Tire_Front','Fender_Front','GuardBar_L','GuardBar_R']+ENGINE]
 pairs += [('Body_TankSideTrim',n,'clearance') for n in ['Body_NoseAssembly','Body_Tank','Body_SeatSide','Body_MidSideCover']]
 pairs += [('Body_TankUnderCowl',n,'clearance') for n in ['Body_TankSideTrim','Body_SideFairing','Body_Tank','Body_NoseAssembly','Body_SeatSide']]
 pairs += [('Exhaust_HeatShield','Exhaust_LinkPipe','clearance'),
           ('Caliper_Front_Bridge','BrakeDisc_Front','clearance'),
           ('Caliper_Front_Bridge.001','BrakeDisc_Front','clearance'),
           ('Caliper_Rear','Tire_Rear','clearance')]
 pairs += [(o.name,'BrakeDisc_Rear','clearance') for o in s.objects if o.name.startswith('Caliper_Rear_R65') and 'Bracket' in o.name]
 names=set(report['changed'])|set(PANELS+ENGINE+FIXED)|{n for p in pairs for n in p[:2]}
 dg=bpy.context.evaluated_depsgraph_get();cache={};quality={};missing=[]
 for n in sorted(names):
  o=s.objects.get(n)
  if o is None:missing.append(n);continue
  if o.type not in {'MESH','CURVE'} or o.hide_render:continue
  ev=o.evaluated_get(dg);me=ev.to_mesh()
  try:
   me.calc_loop_triangles();vs=[ev.matrix_world@v.co for v in me.vertices];fs=[tuple(t.vertices) for t in me.loop_triangles]
   tree=BVHTree.FromPolygons(vs,fs,all_triangles=True) if fs else None
   bm=bmesh.new();bm.from_mesh(me)
   parent=list(range(len(vs)))
   def root(i):
    while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
    return i
   for e in me.edges:
    a,b=map(root,e.vertices);parent[a]=b
   counts={}
   for i in range(len(vs)):
    r=root(i);counts[r]=counts.get(r,0)+1
   raw=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(fs[i]).intersection(fs[j])] if tree else []
   bad=[(i,j) for i,j in raw if not one_sided_boundary_contact(i,j,vs,fs)]
   h=hashlib.sha256()
   for p in vs:h.update(struct.pack('<3f',*p))
   for f in fs:h.update(struct.pack('<3I',*f))
   q={'vertices':len(vs),'faces':len(me.polygons),'triangles':len(fs),'evaluated_sha256':h.hexdigest(),
      'boundary':sum(e.is_boundary for e in bm.edges),'nonmanifold':sum(not e.is_manifold for e in bm.edges),
      'zero_area':sum(f.calc_area()<1e-13 for f in bm.faces),'components':sorted(counts.values(),reverse=True),
      'self_raw':len(raw),'self_unresolved':len(bad),'boundary_filtered':len(raw)-len(bad),'empty':not bool(vs and fs)}
   if bad:q['self_points_mm']=[[[round(c*1000,4) for c in vs[k]] for f in [fs[i],fs[j]] for k in f] for i,j in bad[:5]]
   bm.free();quality[n]=q;cache[n]=(vs,fs,tree)
   print('AUDIT65',n,{k:v for k,v in q.items() if k not in {'evaluated_sha256','self_points_mm','components'}},flush=True)
  finally:ev.to_mesh_clear()
 cross={};contacts={};seen=set();skipped=[]
 for a,b,kind in pairs:
  key=tuple(sorted((a,b)))+(kind,)
  if key in seen:continue
  seen.add(key)
  if a not in cache or b not in cache:skipped.append((a,b,kind));continue
  hits=cache[a][2].overlap(cache[b][2]);d={'count':len(hits),'kind':kind}
  if hits:d['points_mm']=[{'a':[[round(c*1000,4) for c in cache[a][0][ix]] for ix in cache[a][1][i]],'b':[[round(c*1000,4) for c in cache[b][0][ix]] for ix in cache[b][1][j]]} for i,j in hits[:3]]
  if kind in {'mount','installation','contact'}:contacts[a+'/'+b]=d
  else:cross[a+'/'+b]=d
 return {'revision':'r65','quality':quality,'nonmating_pairs':cross,'installation_pairs':contacts,'missing':missing,'skipped':skipped,
 'visible_nonrender_geometry':[o.name for o in s.objects if o.type in {'MESH','CURVE'} and o.hide_render and o.visible_get()],
 'limitations':['Static evaluated geometry only','Explicit pair scope; no full steering or suspension sweep','Installation surface overlap is separate from clearance','No reference-camera calibration or physical tolerance claim'],'acceptance':'NOT_PASSED pending candidate review'}
