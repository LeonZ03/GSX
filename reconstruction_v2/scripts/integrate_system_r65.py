"""Single-source r65 orchestration. Fresh r64 only; no implicit save."""
import bpy,json,hashlib,sys
from pathlib import Path
from repair_panels_r62 import signature as legacy_signature
V=Path(__file__).resolve().parents[1]
MODULES=['refine_front_r65','refine_body_r65','refine_mechanical_r65']

def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def simple(x,seen=None):
 if isinstance(x,bpy.types.ID):return {'id':x.name,'type':type(x).__name__}
 if x is None or isinstance(x,(str,bool,int,float)):return x
 if isinstance(x,(set,frozenset)):return sorted(simple(v,seen) for v in x)
 if type(x).__name__.startswith('bpy_prop_collection'):return [simple(v,seen) for v in x]
 if hasattr(x,'bl_rna'):
  seen=set() if seen is None else seen
  key=x.as_pointer()
  if key in seen:return {'rna_reference':x.bl_rna.identifier}
  seen=seen|{key};d={'rna_type':x.bl_rna.identifier}
  for p in x.bl_rna.properties:
   # Selection and sampled profile segments are UI/evaluation state;
   # control points, handle modes and all actual settings remain recorded.
   if p.identifier in {'rna_type','select','segments'}:continue
   d[p.identifier]=simple(getattr(x,p.identifier),seen)
  return d
 if hasattr(x,'items'):return {k:simple(v,seen) for k,v in x.items()}
 try:return [simple(v,seen) for v in x]
 except TypeError:raise TypeError('Unsupported signature value: '+type(x).__name__)

def modifier_data(m):
 d={'name':m.name,'type':m.type}
 for p in m.bl_rna.properties:
  # Runtime timing, UI activation and generated IDs are not source geometry.
  # Excluding them keeps fresh-process replay comparable while every modelling
  # parameter and referenced object remains in the signature.
  if p.identifier in {'rna_type','name','type','execution_time','persistent_uid','is_active','show_expanded','is_override_data'}:continue
  d[p.identifier]=simple(getattr(m,p.identifier))
 try:custom=list(m.items())
 except TypeError as error:
  if "doesn't support IDProperties" not in str(error):raise
  custom=[]
 d['custom_inputs']={k:simple(v) for k,v in custom}
 return d

def signature(o):
 d={'base':legacy_signature(o),'parent':o.parent.name if o.parent else None,'hide_get':o.hide_get(),
    'modifiers':[modifier_data(m) for m in o.modifiers]}
 if o.type=='MESH':
  d['poly']=[(p.material_index,p.use_smooth) for p in o.data.polygons]
  d['attributes']={}
  for a in o.data.attributes:
   if a.name in {'position','.edge_verts','.corner_vert','.corner_edge'}:continue
   try:d['attributes'][a.name]=(a.domain,a.data_type,[simple(getattr(v,'value',getattr(v,'vector',getattr(v,'color',None)))) for v in a.data])
   except:pass
 if o.type in {'MESH','CURVE'}:d['materials']=[(m.name,list(m.diffuse_color)) if m else None for m in o.data.materials]
 return hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()

def apply(s):
 assert s.get('revision')=='r64','Only fresh authoritative r64 is accepted'
 before={o.name:signature(o) for o in s.objects};groups={}
 for module in MODULES:
  print('APPLY65',module,flush=True)
  groups[module]=__import__(module).apply(s)
  bpy.context.view_layer.update()
 after={o.name:signature(o) for o in s.objects}
 changed=sorted(n for n,h in after.items() if before.get(n)!=h)
 removed=sorted(set(before)-set(after))
 protected={n:h for n,h in before.items() if n not in changed and n not in removed}
 for n in changed:s.objects[n]['revision']='r65'
 assert s.objects['Body_Tank'].data==s.objects['Tool_TankR47SurfaceNormals'].data,'Tank normal donor must stay linked'
 for n in ['Body_UpperCowling','Body_CowlingSide','Body_UpperSideCowl']:
  o=s.objects[n];assert o.hide_render and (o.hide_viewport or o.hide_get()),n
 return {'revision':'r65','groups':groups,'changed':changed,'created':sorted(set(after)-set(before)),
         'removed':removed,'changed_signatures':{n:after[n] for n in changed},'protected_signatures':protected,
         'protected_count':len(protected),'parent_sha256':digest(V/'model_history/GSX250R.blend'),
         'acceptance':'NOT_PASSED; reference-guided full-system revision, no calibrated 1:1 claim'}

def export(s,names,folder):
 folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
 for n in names:
  o=s.objects[n];d={'name':n,'revision':'r65','type':o.type,'matrix_world':[list(r) for r in o.matrix_world],
   'hide_render':o.hide_render,'hide_viewport':o.hide_viewport,'hide_get':o.hide_get(),
   'modifiers':[modifier_data(m) for m in o.modifiers],'source_signature':signature(o)}
  if o.type=='MESH':
   d.update(vertices_mm=[[c*1000 for c in v.co] for v in o.data.vertices],faces=[list(p.vertices) for p in o.data.polygons],
    smooth=[p.use_smooth for p in o.data.polygons],material_indices=[p.material_index for p in o.data.polygons],attributes={})
   for a in o.data.attributes:
    if a.name.startswith(('crease','r59_','r58_')):d['attributes'][a.name]=[v.value for v in a.data]
  elif o.type=='CURVE':
   d['bevel_depth']=o.data.bevel_depth;d['splines']=[]
   for sp in o.data.splines:
    if sp.type=='BEZIER':pts=[{'co':list(p.co),'left':list(p.handle_left),'right':list(p.handle_right),'radius':p.radius} for p in sp.bezier_points]
    else:pts=[{'co':list(p.co),'radius':p.radius} for p in sp.points]
    d['splines'].append({'type':sp.type,'cyclic':sp.use_cyclic_u,'points':pts})
  if o.type in {'MESH','CURVE'}:d['materials']=[m.name if m else None for m in o.data.materials]
  (folder/(n+'_r65.json')).write_text(json.dumps(d,indent=2),encoding='utf-8')
