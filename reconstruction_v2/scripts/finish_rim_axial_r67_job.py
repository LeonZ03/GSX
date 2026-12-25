"""Material nodes only: exact authored lip/barrel boundary, no mesh operations."""
import bpy,json
from color_owner_r67 import Q,SOURCE,digest,render,mathn
assert bpy.context.scene['revision']=='r67'
r=json.loads((Q/'r67_color_saved.json').read_text(encoding='utf-8'));c=json.loads((Q/'r67_color_canonical_geometry.json').read_text(encoding='utf-8'))
assert digest(SOURCE)==r['source_sha256']==c['source_sha256']
for end,threshold in [('Front',.0349),('Rear',.0479)]:
 m=bpy.data.materials['COL_R67_Rim_'+end];assert m.get('rim_axial_boundary_m') is None,'One-time intermediate repair; final r67 must not repeat it';nt=m.node_tree
 lower=next(n for n in nt.nodes if n.type=='MATH' and n.operation=='GREATER_THAN' and abs(n.inputs[1].default_value-.2135)<1e-5)
 upper=next(n for n in nt.nodes if n.type=='MATH' and n.operation=='LESS_THAN' and abs(n.inputs[1].default_value-.2255)<1e-5)
 raw=next(n for n in nt.nodes if n.type=='MATH' and n.operation=='MULTIPLY' and all(n.inputs[i].is_linked for i in [0,1]) and {n.inputs[i].links[0].from_node for i in [0,1]}=={lower,upper})
 band=next(l.to_node for l in nt.links if l.from_node==raw)
 sp=next(n for n in nt.nodes if n.type=='SEPXYZ' and n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type=='TEX_COORD')
 dest=[l.to_socket for l in list(nt.links) if l.from_socket==band.outputs[0]]
 ax=mathn(nt,'GREATER_THAN',mathn(nt,'ABSOLUTE',sp.outputs[0]),threshold);final=mathn(nt,'MULTIPLY',band.outputs[0],ax)
 for socket in dest:nt.links.new(final,socket)
 m['rim_axial_boundary_m']=threshold;m['rim_surface_mask']='Authored local radial lip plus axial boundary; inner barrel black'
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE),compress=True)
h=digest(SOURCE);r['source_sha256']=h;r['rim_axial_boundary_applied']=True;c['rim_nodes_only_update_from_sha256']=c['source_sha256'];c['source_sha256']=h
(Q/'r67_color_saved.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8');(Q/'r67_color_canonical_geometry.json').write_text(json.dumps(c,indent=2),encoding='utf-8')
images=render(tag='color_r67',keys=['front_right','front_left','rear_right'],source=True);assert digest(SOURCE)==h
result={'source_sha256':h,'material_nodes_only':True,'images':images,'source_unchanged_by_render':True}
(Q/'r67_final_render.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
