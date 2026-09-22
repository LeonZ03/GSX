"""Disposable, fixed views focused on the owner's five marked regions."""
import bpy
from pathlib import Path
from mathutils import Vector
V=Path(__file__).resolve().parents[1]

def run(tag,viewport_legacy=False,keys=None):
 s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();frozen={}
 names=['Body_TankUnderCowl','Body_SideUpperReturn','Body_NoseAssembly','Body_SideFairing','Body_SeatSide','Cockpit_InnerPanel','Headlight_InnerMask','Body_BellyPan','Body_PillionSidePanel','Body_PillionBase','Body_Tail','Body_Tank','Body_TankSideTrim','Body_MidSideCover','Body_SideIntakeInner_L','Body_SideIntakeInner_R','Fender_Front','Seat_Pillion','Seat_Pillion_Pan']
 if viewport_legacy:
  for n in ['Body_UpperCowling','Body_CowlingSide','Body_UpperSideCowl']:s.objects[n].hide_render=False
 for n in names:
  if n in s.objects:
   print('FREEZE64',n,flush=True)
   o=s.objects[n];frozen[n]=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)
 for n,me in frozen.items():s.objects[n].modifiers.clear();s.objects[n].data=me
 bpy.context.view_layer.update();s.world.color=(.23,.23,.23)
 for o in s.objects:
  if o.type=='MESH' and not o.hide_render and o.name.startswith(('Body_','Mirror','Fender','LicensePlate')) and not o.name.startswith('Body_SideIntakeInner'):
   for i,m in enumerate(list(o.data.materials)):
    m=m.copy();m.diffuse_color=(.52,.52,.52,1);o.data.materials[i]=m
 s.view_settings.view_transform='Standard';s.view_settings.exposure=0;s.view_settings.gamma=1
 s.render.engine='BLENDER_WORKBENCH';sh=s.display.shading;sh.light='STUDIO';sh.color_type='MATERIAL';sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='BOTH';sh.background_type='VIEWPORT';sh.background_color=(1,1,1)
 s.render.resolution_x=1300;s.render.resolution_y=1000;s.render.resolution_percentage=100
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.render.film_transparent=False;s.render.use_border=False
 folder=V/'renders/panels_r64';folder.mkdir(exist_ok=True);out={}
 specs=[('feedback',(-4,1.05,1.05),(0,.04,.62),2.45),('side',(-4,0,.68),(0,.08,.68),2.45),('front_oblique',(-2.4,3.4,1.65),(0,.0,.74),2.50),('head_join',(-3,1.15,.87),(0,.57,.79),1.02),('seat_join',(-3,-.20,1.04),(0,-.14,.73),1.12),('vent',(-2,1.7,.88),(0,.42,.52),.75),('belly',(-3,.32,.40),(0,.13,.25),1.1),('carrier_side',(-3,-1.08,.86),(0,-.93,.84),.72),('carrier_rear',(1.6,-3,1.25),(0,-.90,.86),1.0),('right_side',(4,0,.78),(0,0,.67),2.45)]
 for key,eye,target,scale in specs:
  if keys is not None and key not in keys:continue
  d=bpy.data.cameras.new('R64Review_'+key);o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o)
  o.location=eye;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=scale;s.camera=o
  p=folder/(tag+'_'+key+'.png');s.render.filepath=str(p);bpy.ops.render.render(write_still=True);out[key]=str(p)

 # Same stored photo cameras, no recalibration or acceptance claim.
 import json
 for k in [62,63,69]:
  c=json.loads((V/f'calibration/camera_{k}.json').read_text())
  cam=next(o for o in s.objects if o.type=='CAMERA' and o.get('image_id')==k)
  s.camera=cam;s.render.resolution_x=c['image_size'][0];s.render.resolution_y=c['image_size'][1];s.render.resolution_percentage=70
  p=folder/(tag+'_photo'+str(k)+'.png');s.render.filepath=str(p);bpy.ops.render.render(write_still=True);out['photo'+str(k)]=str(p)
 return out
