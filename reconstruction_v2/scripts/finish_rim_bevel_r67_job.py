"""Include the rounded rim lip, retaining the black cylindrical barrel."""
import bpy,json
from color_owner_r67 import Q,SOURCE,digest,geom_signature,render
s=bpy.context.scene;assert s['revision']=='r67'
r=json.loads((Q/'r67_color_saved.json').read_text(encoding='utf-8'))
c=json.loads((Q/'r67_color_canonical_geometry.json').read_text(encoding='utf-8'))
assert digest(SOURCE)==r['source_sha256']==c['source_sha256']
before={o.name:geom_signature(o) for o in s.objects};assert before==c['canonical_parent_signatures']
for name in ['COL_R67_Rim_Front','COL_R67_Rim_Rear']:
 m=bpy.data.materials[name];nodes=[n for n in m.node_tree.nodes if n.type=='MATH' and n.operation=='GREATER_THAN' and abs(n.inputs[1].default_value-.98)<1e-5];assert len(nodes)==1
 nodes[0].inputs[1].default_value=.3
 m['rim_surface_mask']='Object-local radius 0.2135..0.2255; true lip/bevel normal abs(X) > 0.3; cylindrical barrel black'
assert before=={o.name:geom_signature(o) for o in s.objects}
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE),compress=True)
h=digest(SOURCE);r['source_sha256']=h;r['rim_rounded_lip_included']=True;c['rim_nodes_only_update_from_sha256']=c['source_sha256'];c['source_sha256']=h
(Q/'r67_color_saved.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8');(Q/'r67_color_canonical_geometry.json').write_text(json.dumps(c,indent=2),encoding='utf-8')
images=render(tag='color_r67',keys=['front_right','front_left','rear_right'],source=True);assert digest(SOURCE)==h
result={'source_sha256':h,'geometry_controls_preserved':True,'images':images,'source_unchanged_by_render':True}
(Q/'r67_final_render.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
