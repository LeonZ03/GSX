"""Read the saved color file afresh and verify all original source geometry."""
import bpy,json
from color_owner_r67 import V,Q,SOURCE,digest,geom_signature,render

report=json.loads((Q/'r67_color_saved.json').read_text(encoding='utf-8'))
assert digest(SOURCE)==report['source_sha256']
s=bpy.context.scene;assert s['revision']=='r67' and s['geometry_revision']=='r65'
canonical=json.loads((Q/'r67_color_canonical_geometry.json').read_text(encoding='utf-8'))
assert canonical['source_sha256']==report['source_sha256']
expected=canonical['canonical_parent_signatures']
assert set(expected)=={o.name for o in s.objects}
mismatch=[n for n,h in expected.items() if geom_signature(s.objects[n])!=h]
assert not mismatch,mismatch
assert s.objects['Body_Tank'].data==s.objects['Tool_TankR47SurfaceNormals'].data
slot_mismatch=[]
for n,names in report['assignments'].items():
 if [m.name if m else None for m in s.objects[n].data.materials]!=names:slot_mismatch.append(n)
assert not slot_mismatch,slot_mismatch
missing=[im.name for im in bpy.data.images if im.source=='FILE' and im.packed_file is None]
assert not missing,missing
out={'revision':'r67','source_sha256':digest(SOURCE),'geometry_source_objects_verified':len(report['geometry_signatures']),'material_slot_owners_verified':len(report['assignments']),'visible_colored':report['visible_colored'],'geometry_unchanged':True,'tank_shared_source':True,'missing_packed_images':missing,'packed_images':len([im for im in bpy.data.images if im.packed_file]),'saved_materials_verified':True,'scope':'Source geometry/transforms/modifier parameters and materials; no new full-vehicle geometry or pixel-accuracy certification.'}
(Q/'r67_color_readback.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
if not globals().get('R67_VERIFY_ONLY',False):
 out['images']=render(tag='color_r67',keys=['front_right','front_left','rear_right','cockpit','front'],source=True)
else:
 if not globals().get('R67_FILE_ONLY',False):
  final=json.loads((Q/'r67_final_render.json').read_text(encoding='utf-8'))
  assert final['source_sha256']==report['source_sha256'] and final['source_unchanged_by_render']
  out['images']=final['images']
 for name in ['COL_R67_Rim_Front','COL_R67_Rim_Rear']:
  m=bpy.data.materials[name]
  assert any(n.type=='MATH' and n.operation=='GREATER_THAN' and abs(n.inputs[1].default_value-.2135)<1e-5 for n in m.node_tree.nodes)
  assert any(n.type=='MATH' and n.operation=='LESS_THAN' and abs(n.inputs[1].default_value-.2255)<1e-5 for n in m.node_tree.nodes)
  assert any(n.type=='MATH' and n.operation=='GREATER_THAN' and abs(n.inputs[1].default_value-.3)<1e-5 for n in m.node_tree.nodes)
  threshold=.0349 if name.endswith('Front') else .0479
  assert any(n.type=='MATH' and n.operation=='GREATER_THAN' and abs(n.inputs[1].default_value-threshold)<1e-5 for n in m.node_tree.nodes)
assert digest(SOURCE)==report['source_sha256']
if globals().get('R67_FILE_ONLY',False):out['source_unchanged_by_readback']=True
else:out['source_unchanged_by_render']=True
(Q/'r67_color_readback.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
result=out
