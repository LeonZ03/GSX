"""Review cameras only. Freezes evaluated geometry in a disposable process."""
import bpy,json
from pathlib import Path
from mathutils import Vector
V=Path(__file__).resolve().parents[1]
SPECS=[('front',(0,4,1.0),(0,.45,.75),1.72),('nose',(0,4,1.05),(0,.60,.97),.92),
 ('nose_oblique',(-2.3,3,1.8),(0,.60,.94),1.08),('cockpit',(-.8,-1.6,2.4),(0,.10,.88),1.28),
 ('top',(0,-.1,4),(0,0,.5),2.4),('rear_oblique',(2.4,-3.4,1.65),(0,-.22,.68),2.4),
 ('rear',(0,-4,1.1),(0,-.68,.75),1.44),('carrier',(1.6,-3,1.25),(0,-.94,.87),.95),
 ('front_wheel',(-3,.72,.43),(0,.715,.36),.90),('engine',(-3,-.04,.65),(0,.03,.46),1.15),
 ('seat',(-2,-1,2),(0,-.38,.82),1.25),('exhaust',(3,-1,.85),(0,-.58,.46),1.35),
 ('side',(-4,0,.68),(0,.08,.68),2.45),('right_side',(4,0,.78),(0,0,.67),2.45),
 ('head_join',(-3,1.15,.87),(0,.57,.79),1.02),('seat_join',(-3,-.20,1.04),(0,-.14,.73),1.12)]

def run(tag,keys=None,photos=True):
 s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();frozen={}
 for o in list(s.objects):
  if o.type in {'MESH','CURVE'} and not o.hide_render and o.modifiers:
   frozen[o.name]=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)
 for n,me in frozen.items():
  o=s.objects[n]
  if o.type=='MESH':o.modifiers.clear();o.data=me
 bpy.context.view_layer.update();s.world.color=(.23,.23,.23)
 for o in s.objects:
  if o.type=='MESH' and not o.hide_render and o.name.startswith(('Body_','Mirror','Fender','LicensePlate')) and not o.name.startswith('Body_SideIntakeInner'):
   for i,m in enumerate(list(o.data.materials)):
    if m:m=m.copy();m.diffuse_color=(.52,.52,.52,1);o.data.materials[i]=m
 s.view_settings.view_transform='Standard';s.view_settings.exposure=0;s.view_settings.gamma=1
 s.render.engine='BLENDER_WORKBENCH';sh=s.display.shading;sh.light='STUDIO';sh.color_type='MATERIAL'
 sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='BOTH';sh.background_type='VIEWPORT';sh.background_color=(1,1,1)
 s.render.resolution_x=1400;s.render.resolution_y=1100;s.render.resolution_percentage=100
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.render.film_transparent=False;s.render.use_border=False
 folder=V/'renders'/tag;folder.mkdir(parents=True,exist_ok=True);images={}
 for key,eye,target,scale in SPECS:
  if keys is not None and key not in keys:continue
  print('RENDER65',key,flush=True)
  c=bpy.data.cameras.new('Review65_'+key);o=bpy.data.objects.new(c.name,c);s.collection.objects.link(o)
  o.location=eye;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();c.type='ORTHO';c.ortho_scale=scale;s.camera=o
  p=folder/(key+'.png');s.render.filepath=str(p);bpy.ops.render.render(write_still=True);images[key]=str(p)
 if photos:
  for k in [62,63,69]:
   cal=json.loads((V/f'calibration/camera_{k}.json').read_text());s.camera=next(o for o in s.objects if o.type=='CAMERA' and o.get('image_id')==k)
   s.render.resolution_x=cal['image_size'][0];s.render.resolution_y=cal['image_size'][1];s.render.resolution_percentage=70
   p=folder/('photo'+str(k)+'.png');s.render.filepath=str(p);bpy.ops.render.render(write_still=True);images['photo'+str(k)]=str(p)
 return images
