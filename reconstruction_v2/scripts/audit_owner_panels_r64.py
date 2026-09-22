"""Read-only bounded geometry audit for owner-photo side panels, r64.
No save, no mutation, no legacy hole-coverage rays or frozen head-seam function.
BVH overlap reports surface intersection candidates, not solid containment.
"""
import bpy,bmesh
from mathutils.bvhtree import BVHTree
from audit_fuel_cap_r38 import one_sided_boundary_contact

PANELS=['Body_NoseAssembly','Body_Tank','Body_TankSideTrim','Body_SeatSide',
 'Body_MidSideCover','Body_SideFairing','Body_BellyPan','Body_SideUpperReturn','Body_TankUnderCowl',
 'Body_SideIntakeInner_L','Body_SideIntakeInner_R','Seat_Rider']
ENGINE=['Engine_Crankcase','Engine_Cylinders','Engine_CylinderHead','Engine_HeadCover',
 'Engine_AlternatorCover','Engine_SprocketCover','Engine_ClutchCover',
 'Engine_CoverInset_L','Engine_CoverInset_R']
FIXED=['Tire_Front','Fender_Front','Fork_Stanchion_L','Fork_Stanchion_R',
 'Fork_Lower_L','Fork_Lower_R','GuardBar_L','GuardBar_R','Radiator']

def run(s,changed):
 dg=bpy.context.evaluated_depsgraph_get();cache={};quality={}
 requested=set(PANELS+ENGINE+FIXED)
 requested.update(o.name for o in s.objects if o.name.startswith(('GuardMount','Radiator_Fin','Radiator_Core')))
 names=sorted(n for n in requested if n in s.objects and s.objects[n].type=='MESH' and not s.objects[n].hide_render)
 for n in names:
  ev=s.objects[n].evaluated_get(dg);me=ev.to_mesh()
  try:
   me.calc_loop_triangles();vs=[ev.matrix_world@v.co for v in me.vertices]
   fs=[tuple(t.vertices) for t in me.loop_triangles]
   tree=BVHTree.FromPolygons(vs,fs,all_triangles=True) if fs else None
   bm=bmesh.new();bm.from_mesh(me)
   try:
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
    q={'vertices':len(vs),'faces':len(me.polygons),'triangles':len(fs),'smooth_faces':sum(p.use_smooth for p in me.polygons),
       'empty_geometry':not bool(vs and fs),
       'boundary':sum(e.is_boundary for e in bm.edges),
       'nonmanifold':sum(not e.is_manifold for e in bm.edges),
       'zero_area':sum(f.calc_area()<1e-13 for f in bm.faces),
       'components':sorted(counts.values(),reverse=True),
       'self_raw':len(raw),'self_unresolved':len(bad),
       'self_boundary_contact_filtered':len(raw)-len(bad)}
    if bad:q['self_points_mm']=[[[c*1000 for c in vs[k]] for f in [fs[i],fs[j]] for k in f] for i,j in bad[:3]]
    quality[n]=q;cache[n]=(vs,fs,tree)
   finally:bm.free()
  finally:ev.to_mesh_clear()
  print('AUDIT64',n,{k:v for k,v in q.items() if k!='self_points_mm'},flush=True)
 pairs=[('Body_SideFairing',n) for n in ['Body_NoseAssembly','Body_TankSideTrim','Body_MidSideCover','Body_SeatSide','Body_BellyPan','Body_SideUpperReturn','Radiator','Tire_Front','Fender_Front','GuardBar_L','GuardBar_R']+ENGINE]
 pairs += [('Body_SideFairing',n) for n in names if n.startswith('GuardMount')]
 pairs += [('Body_TankSideTrim',n) for n in ['Body_NoseAssembly','Body_Tank','Body_SeatSide','Body_MidSideCover','Body_SideIntakeInner_L','Body_SideIntakeInner_R']]
 pairs += [('Body_SeatSide',n) for n in ['Body_MidSideCover','Body_Tank','Seat_Rider']]
 pairs += [('Body_SideIntakeInner_'+lab,n) for lab in ['L','R'] for n in ['Body_Tank','Body_SeatSide','Body_SideFairing','Body_MidSideCover']]
 pairs += [('Body_BellyPan',n) for n in ['Engine_Crankcase','Engine_AlternatorCover','Engine_ClutchCover','Tire_Front']]
 pairs += [('Body_SideUpperReturn',n) for n in ['Body_TankSideTrim','Body_SeatSide','Body_MidSideCover']]
 pairs += [('Body_TankUnderCowl',n) for n in ['Body_TankSideTrim','Body_SideFairing','Body_Tank','Body_NoseAssembly','Body_SeatSide']]
 pairs += [('Radiator',n) for n in ['Tire_Front','Fork_Stanchion_L','Fork_Stanchion_R','Body_Tank']]
 crossing={};seen=set();skipped=[]
 for a,b in pairs:
  key=tuple(sorted((a,b)))
  if key in seen:continue
  seen.add(key)
  if a not in cache or b not in cache or cache[a][2] is None or cache[b][2] is None:
   skipped.append(a+'/'+b);continue
  hits=cache[a][2].overlap(cache[b][2]);entry={'count':len(hits)}
  if hits:
   entry['points_mm']=[{'triangles':[i,j],'a_vertices_mm':[[c*1000 for c in cache[a][0][ix]] for ix in cache[a][1][i]],'b_vertices_mm':[[c*1000 for c in cache[b][0][ix]] for ix in cache[b][1][j]]} for i,j in hits[:3]]
  crossing[a+'/'+b]=entry
 contacts={}
 if 'Radiator' in cache and cache['Radiator'][2]:
  for n in cache:
   if n.startswith(('Radiator_Fin','Radiator_Core')) and cache[n][2]:contacts['Radiator/'+n]=len(cache['Radiator'][2].overlap(cache[n][2]))
 return {'revision':'r64','quality':quality,'nonmating_pairs':crossing,
 'radiator_frame_contacts':contacts,'checked_names':names,
 'missing_requested_objects':sorted(requested-set(s.objects.keys())),
 'changed_in_scope':sorted(set(changed)&set(names)),
 'changed_outside_audit_scope':sorted(set(changed)-set(names)),
 'skipped_pairs':skipped,
 'visible_nonrender_geometry':[o.name for o in s.objects if o.type in ['MESH','CURVE'] and o.hide_render and o.visible_get()],
 'retired_shell_visibility':{n:{'hide_viewport':s.objects[n].hide_viewport,'hide_render':s.objects[n].hide_render,'visible':s.objects[n].visible_get()} for n in ['Body_UpperCowling','Body_CowlingSide','Body_UpperSideCowl'] if n in s.objects},
 'limitations':['No all-bike claim','Static pose only','BVH overlap does not prove absence of containment','Boundary-contact filtering is inherited from audit_fuel_cap_r38','Actual channel intentionally has no forced coverage rays','Nose interface must be checked from actual r64 surfaces and images'],
 'acceptance':'NOT_PASSED; local geometry diagnosis only, no calibrated likeness or B/C acceptance'}
