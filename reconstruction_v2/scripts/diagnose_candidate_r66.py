import bpy,json
from rebuild_shell_r66 import apply,V
report=apply(bpy.context.scene)
dg=bpy.context.evaluated_depsgraph_get();res={}
for o in bpy.context.scene.objects:
 if o.type!='MESH' or o.hide_render:continue
 ev=o.evaluated_get(dg);me=ev.to_mesh()
 if not me.vertices:ev.to_mesh_clear();continue
 lo=[min(v.co[k] for v in me.vertices) for k in range(3)];hi=[max(v.co[k] for v in me.vertices) for k in range(3)]
 if max(hi[k]-lo[k] for k in range(3))>3 or o.name in report['changed']:
  res[o.name]={'lo':lo,'hi':hi,'v':len(me.vertices),'mods':[m.name for m in o.modifiers]}
 ev.to_mesh_clear()
(V/'qa/r66_spike_diagnosis.json').write_text(json.dumps(res,indent=2))
result=res
