"""Read r74 once. Make a film-only render cache, with no original lettering or hidden source objects."""
import bpy, time, json, hashlib, math
from pathlib import Path
from mathutils import Vector
import numpy as np
V=Path(__file__).resolve().parents[2]
W=V/'renders'/'film_r74'
W.mkdir(parents=True,exist_ok=True)
S=V/'model_history'/'GSX250R.blend'
sha='a3893ce4f44d18248e672629671ba22d36bb562704643583d7b88ab615f199c8'
assert hashlib.sha256(S.read_bytes()).hexdigest()==sha
start=time.monotonic()
def status(*x):
    print('%6.1f'%(time.monotonic()-start),*x,flush=True)
status('Reading r74')
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False,use_scripts=False)
src=bpy.context.scene
assert src.get('revision')=='r74'
status('Evaluating surface modifiers')
dg=bpy.context.evaluated_depsgraph_get()
skip=[o.name for o in src.objects if o.name.startswith('R70_Print_')]
assert len(skip)==12
selection=[o for o in src.objects if o.type in ('MESH','CURVE') and not o.hide_render and o.name not in skip]
snap=[]
for i,o in enumerate(selection):
    if i%300==0: status('geometry',i,o.name)
    ev=o.evaluated_get(dg)
    me=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg)
    if not len(me.polygons): continue
    for j,mat in enumerate(o.material_slots):
        if mat.link=='OBJECT' and j<len(me.materials): me.materials[j]=mat.material
    snap.append((o.name,o.users_collection[0].name,me,ev.matrix_world.copy()))
status('Creating presentation scene',len(snap))
film=bpy.data.scenes.new('GSX250R | Studio')
film['Source revision']='r74'
film['Source hash']=sha
film['Purpose']='Animation render derivative / display badge'
film['Replaced raised characters']=len(skip)
film.unit_settings.system='METRIC'
groups={}
info={}
for name,coll,me,m in snap:
    if coll not in groups:
        groups[coll]=bpy.data.collections.new('Film / '+coll.replace('Collection_',''))
        film.collection.children.link(groups[coll])
    src.objects[name].name='src.'+name
    obj=bpy.data.objects.new(name,me)
    obj.matrix_world=m
    groups[coll].objects.link(obj)
    me.name='Film.'+name
    pts=np.empty(len(me.vertices)*3,dtype=np.float32)
    me.vertices.foreach_get('co',pts)
    a=np.array(m,dtype=np.float32)
    pts=pts.reshape(-1,3)@a[:3,:3].T+a[:3,3]
    info[name]=[coll[11:],len(me.loops)-2*len(me.polygons), [round(float(x),4) for x in pts.min(0)],[round(float(x),4) for x in pts.max(0)],[mat.name if mat else '-' for mat in me.materials]]
status('Fitting display plate')
def make(name,color,metal,rough):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    mat.diffuse_color=(*color,1)
    p=mat.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    return mat,p
# Use the matching flat 220 mm artwork to avoid reprinting the cap heads or their shadows.
plate=film.objects['LicensePlate']
me=plate.data
face,p=make('Studio | Suzuki enamel',(.90,.91,.92),.06,.28)
im=bpy.data.images.load(str(V.parent/'exports'/'GSX250R_Suzuki_Plate'/'Suzuki_Plate.png'))
im.pack()
n=face.node_tree.nodes.new('ShaderNodeTexImage')
n.image=im
n.extension='EXTEND'
n.location=(-420,260)
face.node_tree.links.new(n.outputs['Color'],p.inputs['Base Color'])
uv=me.uv_layers.new(name='Enamel')
me.uv_layers.active=uv
uv.active_render=True
u=Vector((1,0,0))
v=Vector((0,math.sin(math.radians(20)),math.cos(math.radians(20))))
coords=[]
for l in me.loops:
    d=plate.matrix_world@me.vertices[l.vertex_index].co-Vector((0,-1.042,.689))
    xy=(.5+d.dot(u)/.22,.5+d.dot(v)/.14)
    uv.data[l.index].uv=xy
    coords.append(xy)
assert np.abs(np.array(coords).min(0)).max()<.015 and np.abs(np.array(coords).max(0)-1).max()<.015
me.materials[1]=face
rim=film.objects['R70_PlatePinstripe']
rim.data.materials[0]=make('Studio | Polished border',(.44,.516,.59),.74,.25)[0]
# Retain the live LCD driver target on the filmed dashboard.
for mat in bpy.data.materials:
    tr=mat.node_tree
    if not tr: continue
    for node in tr.nodes:
        if hasattr(node,'object') and node.object and node.object.name.startswith('src.'):
            new=film.objects.get(node.object.name[4:])
            if new:node.object=new
    if tr.animation_data:
        for curve in tr.animation_data.drivers:
            for var in curve.driver.variables:
                for target in var.targets:
                    if target.id and target.id.name=='src.Dashboard':
                        ob=film.objects['Dashboard']
                        ob['Backlight']=2.7
                        target.id=ob
(W/'objects.json').write_text(json.dumps(info,indent=None,ensure_ascii=False),encoding='utf8')
status('Triangles',sum(x[1] for x in info.values()))
# A library write is independent of the original file path. No save operator runs on the work source.
bpy.data.libraries.write(str(W/'surfaces.blend'),{film},fake_user=False,compress=True)
status('Cache ready')
assert hashlib.sha256(S.read_bytes()).hexdigest()==sha
