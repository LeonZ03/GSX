"""Compare saved r67 to the actual pre-color Git blob, read-only in both files."""
import bpy,json
from color_owner_r67 import Q,SOURCE,PARENT,digest,geom_signature,modifier_data

temp=Q/'r67_parent_readonly.blend'
assert digest(temp)==PARENT
saved_sha=digest(SOURCE)
current={o.name:geom_signature(o) for o in bpy.context.scene.objects}
mods_current={o.name:[modifier_data(m) for m in o.modifiers] for o in bpy.context.scene.objects if any(m.type=='DECIMATE' for m in o.modifiers)}
bpy.ops.wm.open_mainfile(filepath=str(temp))
assert bpy.context.scene['revision']=='r65'
parent={o.name:geom_signature(o) for o in bpy.context.scene.objects}
mods_parent={o.name:[modifier_data(m) for m in o.modifiers] for o in bpy.context.scene.objects if any(m.type=='DECIMATE' for m in o.modifiers)}
runtime=[]
for n,ms in mods_current.items():
 for a,b in zip(ms,mods_parent[n]):
  for k in set(a)|set(b):
   if a.get(k)!=b.get(k):runtime.append({'object':n,'modifier':a['name'],'field':k,'saved':a.get(k),'parent':b.get(k)})
assert current==parent,[n for n in set(current)|set(parent) if current.get(n)!=parent.get(n)]
assert all(x['field']=='face_count' for x in runtime),runtime
assert digest(SOURCE)==saved_sha
out={'source_sha256':saved_sha,'parent_sha256':PARENT,'verified_original_objects':len(parent),'geometry_unchanged':True,'only_excluded_runtime_field':'DECIMATE.face_count','observed_runtime_differences':runtime,'canonical_parent_signatures':parent}
(Q/'r67_color_canonical_geometry.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
result={k:v for k,v in out.items() if k!='canonical_parent_signatures'}
