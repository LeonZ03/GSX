"""Final material-only visibility correction on the existing tyre/rim fit."""
import bpy,json
from color_owner_r67 import Q,SOURCE,digest,geom_signature,render,mathn
s=bpy.context.scene;assert s['revision']=='r67'
report=json.loads((Q/'r67_color_saved.json').read_text(encoding='utf-8'))
canonical=json.loads((Q/'r67_color_canonical_geometry.json').read_text(encoding='utf-8'))
assert digest(SOURCE)==report['source_sha256']==canonical['source_sha256']
before={o.name:geom_signature(o) for o in s.objects};assert before==canonical['canonical_parent_signatures']
changes=[]
for name in ['COL_R67_Rim_Front','COL_R67_Rim_Rear']:
 m=bpy.data.materials[name];count=0
 for n in m.node_tree.nodes:
  if n.type!='MATH':continue
  if n.operation=='GREATER_THAN' and any(abs(n.inputs[1].default_value-v)<1e-5 for v in [.215,.195,.2135]):n.inputs[1].default_value=.2135;count+=1
  elif n.operation=='LESS_THAN' and any(abs(n.inputs[1].default_value-v)<1e-5 for v in [.226,.2075,.2255]):n.inputs[1].default_value=.2255;count+=1
 assert count==2,(name,count)
 nt=m.node_tree
 sp=next(n for n in nt.nodes if n.type=='SEPXYZ' and n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type=='NEW_GEOMETRY')
 nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'],sp.inputs[0])
 lower=next(n for n in nt.nodes if n.type=='MATH' and n.operation=='GREATER_THAN' and abs(n.inputs[1].default_value-.2135)<1e-5)
 upper=next(n for n in nt.nodes if n.type=='MATH' and n.operation=='LESS_THAN' and abs(n.inputs[1].default_value-.2255)<1e-5)
 band=next(n for n in nt.nodes if n.type=='MATH' and n.operation=='MULTIPLY' and all(n.inputs[i].is_linked for i in [0,1]) and {n.inputs[i].links[0].from_node for i in [0,1]}=={lower,upper})
 dest=[l.to_socket for l in list(nt.links) if l.from_socket==band.outputs[0]]
 gn=nt.nodes.new('ShaderNodeNewGeometry');xf=nt.nodes.new('ShaderNodeVectorTransform');xf.vector_type='NORMAL';xf.convert_from='WORLD';xf.convert_to='OBJECT';nt.links.new(gn.outputs['True Normal'],xf.inputs[0]);ns=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(xf.outputs[0],ns.inputs[0])
 newband=mathn(nt,'MULTIPLY',band.outputs[0],mathn(nt,'GREATER_THAN',mathn(nt,'ABSOLUTE',ns.outputs[0]),.98))
 for socket in dest:nt.links.new(newband,socket)
 m['rim_surface_mask']='Object-local radius 0.2135..0.2255; true axial normal abs(X) > 0.98; barrel remains black'
 changes.append(name)
assert before=={o.name:geom_signature(o) for o in s.objects}
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE),compress=True)
h=digest(SOURCE);report['source_sha256']=h;report['rim_surface_visibility_correction']=changes
(Q/'r67_color_saved.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
canonical.setdefault('runtime_statistics_observed_at_source_sha256',canonical['source_sha256'])
canonical['rim_nodes_only_update_from_sha256']=canonical['source_sha256']
canonical['source_sha256']=h;canonical['rim_nodes_only_update']=True
(Q/'r67_color_canonical_geometry.json').write_text(json.dumps(canonical,indent=2),encoding='utf-8')
images=render(tag='color_r67',keys=['front_right','front_left','rear_right'],source=True)
assert digest(SOURCE)==h
result={'source_sha256':h,'geometry_controls_preserved':True,'images':images,'source_unchanged_by_render':True}
(Q/'r67_final_render.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
