import bpy,json,hashlib,traceback
from pathlib import Path
from mathutils import Vector
V=Path(__file__).resolve().parents[1]
out={'revision':bpy.context.scene.get('revision'),'objects':{}}
for o in bpy.context.scene.objects:
 d={'type':o.type,'hide_render':o.hide_render,'hide_viewport':o.hide_viewport,'hide_set':o.hide_get(),'matrix_world':[list(r) for r in o.matrix_world],'parent':o.parent.name if o.parent else None,'materials':[m.name if m else None for m in getattr(o.data,'materials',[])],'data':o.data.name if o.data else None,'modifiers':[]}
 if o.type in {'MESH','CURVE'}:
  ps=[o.matrix_world@Vector(p) for p in o.bound_box]
  d['bounds_mm']=[[round(min(p[a] for p in ps)*1000,3) for a in range(3)],[round(max(p[a] for p in ps)*1000,3) for a in range(3)]]
 for m in o.modifiers:
  md={'name':m.name,'type':m.type,'show_viewport':m.show_viewport,'show_render':m.show_render}
  for key in ['object','target','levels','render_levels','thickness','offset','width','segments','operation','solver','voxel_size','factor','iterations','ratio','use_axis','merge_threshold','boundary_smooth']:
   if not hasattr(m,key):continue
   val=getattr(m,key)
   if isinstance(val,bpy.types.ID):val=val.name
   elif not isinstance(val,(str,int,float,bool,type(None))):
    try:val=list(val)
    except:val=str(val)
   md[key]=val
  d['modifiers'].append(md)
 if o.type=='MESH':
  d['vertex_count']=len(o.data.vertices);d['face_count']=len(o.data.polygons)
  if len(o.data.vertices)<22000 and (not o.hide_render or o.name.startswith(('Tool_R53','Tool_Tank','Tool_Rider'))):
   d['vertices_mm']=[[round(v*1000,6) for v in p.co] for p in o.data.vertices]
   d['faces']=[list(p.vertices) for p in o.data.polygons]
   d['attributes']={}
   for a in o.data.attributes:
    if a.name.startswith(('r59_','r58_','crease')):
     try:d['attributes'][a.name]=[v.value for v in a.data]
     except:pass
 elif o.type=='CURVE':
  d['bevel_depth']=o.data.bevel_depth;d['splines']=[]
  for sp in o.data.splines:
   d['splines'].append({'type':sp.type,'points_mm':[[v*1000 for v in p.co[:3]] for p in (sp.bezier_points if sp.type=='BEZIER' else sp.points)]})
 out['objects'][o.name]=d
out['source_sha256']=hashlib.sha256((V/'model_history/GSX250R.blend').read_bytes()).hexdigest()
(V/'qa/r65_inventory.json').write_text(json.dumps(out,separators=(',',':')),encoding='utf-8')
print('INVENTORY_COMPLETE',len(out['objects']),flush=True)
