"""REJECTED r66 pilot. Fresh r65 only; never saves the blend.

Candidates A-E failed visual/geometry acceptance. Do not promote generated
controls or save the candidate scene. See reviews/r66_pilot_rebuild.md.
"""
import bpy,bmesh,json
from pathlib import Path
from mathutils import Vector
from integrate_system_r65 import signature,digest,export
V=Path(__file__).resolve().parents[1]
SOURCE=V/'model_history/GSX250R.blend'

def apply(s):
 assert s.get('revision')=='r65','Only fresh r65 accepted'
 design=json.loads((V/'qa/r66_design.json').read_text())
 before={o.name:signature(o) for o in s.objects};patch_reports={}
 for name,data in design['meshes'].items():
  (V/'qa/r66_progress.json').write_text(json.dumps({'phase':'build','object':name}))
  o=s.objects[name];old=o.data
  if name=='Tool_R53NoseCage' and 'patch_boundary' in data:
   from nose_patch_r66 import build
   me,pr=build(o,data['patch_boundary'],data['remove_face_indices']);patch_reports[name]=pr
  elif 'patch_boundary' in data:
   from pilot_surface_r66 import triangulate_patch
   old.calc_loop_triangles()
   source={'vertices':[tuple(v.co) for v in old.vertices],'faces':[tuple(t.vertices) for t in old.loop_triangles]}
   pv,pf,pr=triangulate_patch(data['patch_boundary'],data.get('step',.008),source);patch_reports[name]=pr
   if name=='Tool_R53NoseCage':
    remove=set(data['remove_face_indices']);bm=bmesh.new();bm.from_mesh(old);bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.faces[i] for i in sorted(remove)],context='FACES')
    for sign in [1,-1]:
     added=[bm.verts.new((x*sign,y,z)) for x,y,z in pv]
     for face in pf:bm.faces.new([added[i] for i in (face if sign==1 else face[::-1])])
    me=old.copy();me.name=name+'_R66FreeEdgeShell'
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
    bm.to_mesh(me);bm.free()
   else:
    me=bpy.data.meshes.new(name+'_R66FreeEdgeShell');me.from_pydata(pv,[],pf);me.update()
   if name!='Tool_R53NoseCage':
    for mat in old.materials:me.materials.append(mat)
   o.data=me
  elif data['new_topology']:
   me=bpy.data.meshes.new(name+'_R66PhotoRails')
   me.from_pydata(data['vertices'],[],data['faces']);me.update()
   for mat in old.materials:me.materials.append(mat)
   o.data=me
  else:
   assert len(old.vertices)==len(data['vertices'])
   for vert,p in zip(old.vertices,data['vertices']):vert.co=p
   me=old;me.update()
  if name=='Tool_R53NoseCage' and 'regions' in data:
   # Retain existing lamp/brow interface creases; replace lateral crease layout.
   attr=me.attributes['crease_edge'];regions=data['regions'];side_ids=set()
   for n in ['return_R','return_L','cheek_R','cheek_L']:
    side_ids.update(v for row in regions[n] for v in row[1:])
   for e in me.edges:
    if all(v in side_ids for v in e.vertices):attr.data[e.index].value=.10
   for lab in ['R','L']:
    ids=regions['return_'+lab]
    rails={tuple(sorted((ids[r][c],ids[r+1][c]))) for c in [7,9] for r in range(1,6)}
    for e in me.edges:
     if tuple(sorted(e.vertices)) in rails:attr.data[e.index].value=.52
  # Retain original modifier ordering, live interfaces and guard passages.
  # New open curtains need a wall only if their original source was already closed.
  if name.startswith('Body_SideIntakeInner_') and not any(m.type=='SOLIDIFY' for m in o.modifiers):
   m=o.modifiers.new('R66_ChannelWall','SOLIDIFY');m.thickness=.002;m.offset=-1;m.use_even_offset=False
  if name=='Body_SideFairing':
   for m in list(o.modifiers):
    if m.type=='SUBSURF':o.modifiers.remove(m)
  if name=='Body_TankUnderCowl':
   o.modifiers.clear()
   m=o.modifiers.new('R66_BackWallMirror','MIRROR')
   m=o.modifiers.new('R66_BackWallSurface','SUBSURF');m.levels=m.render_levels=2
   m=o.modifiers.new('R66_BackWallThickness','SOLIDIFY');m.thickness=.002;m.offset=-1;m.use_even_offset=False
  bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
  # Positive side exterior faces must point outwards before inward shell thickness.
  face=sum(f.normal.x*f.calc_area() for f in bm.faces if f.calc_center_median().x>0)
  if not name=='Tool_R53NoseCage' and ((name.endswith('_L') and sum(f.normal.x*f.calc_area() for f in bm.faces)>0) or (not name.endswith('_L') and face<0)):
   bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
  bm.to_mesh(me);bm.free()
  for f in me.polygons:f.use_smooth=True
  o['revision']='r66';o['r66_evidence']='qa/r66_design.json; cameras provisional; no metric certification'
 bpy.context.view_layer.update()
 (V/'qa/r66_progress.json').write_text(json.dumps({'phase':'signatures'}))
 changed=[o.name for o in s.objects if signature(o)!=before[o.name]]
 s.objects['Body_NoseAssembly']['revision']='r66'
 if 'Body_NoseAssembly' not in changed:changed.append('Body_NoseAssembly')
 report={'revision':'r66','parent_sha256':digest(SOURCE),'changed':sorted(changed),'created':[],'patch_reports':patch_reports,
 'changed_signatures':{n:signature(s.objects[n]) for n in changed},
 'protected_signatures':{n:h for n,h in before.items() if n not in changed},
 'design_sha256':digest(V/'qa/r66_design.json'),
 'acceptance':'PILOT CANDIDATE; unvalidated until images and geometry reviewed'}
 return report

def candidate():
 report=apply(bpy.context.scene)
 (V/'qa/r66_progress.json').write_text(json.dumps({'phase':'render'}))
 (V/'qa/r66_candidate.json').write_text(json.dumps(report,indent=2))
 export(bpy.context.scene,report['changed'],V/'qa/r66_candidate_controls')
 from render_system_r65 import run
 images=run('candidate_r66e',keys=['nose_oblique','right_side','head_join'],photos=True)
 result={'images':images,'changed':report['changed'],'source_unchanged':digest(SOURCE)==report['parent_sha256']}
 (V/'qa/r66_candidate_status.json').write_text(json.dumps(result,indent=2));return result
