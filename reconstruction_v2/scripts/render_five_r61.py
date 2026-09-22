"""Disposable review of five reference-led body/hardware changes."""
import bpy
from pathlib import Path
from mathutils import Vector
V=Path(__file__).resolve().parents[1]

def run(tag):
 s=bpy.context.scene
 # Snapshot every expensive dependent surface before replacing any input.
 # This scene is disposable and must never be saved to the authoritative file.
 dg=bpy.context.evaluated_depsgraph_get();frozen={}
 names=['Body_NoseAssembly','Body_SideFairing','Body_SeatSide','Cockpit_InnerPanel','Headlight_InnerMask','Body_BellyPan','Body_PillionSidePanel','Body_PillionBase','Body_Tail','Body_Tank','Body_TankSideTrim','Body_MidSideCover','Body_SideIntakeInner_L','Body_SideIntakeInner_R','Fender_Front','Seat_Pillion','Seat_Pillion_Pan']
 for n in names:
  if n in s.objects:
   o=s.objects[n];frozen[n]=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)
 for n,me in frozen.items():s.objects[n].modifiers.clear();s.objects[n].data=me
 bpy.context.view_layer.update();s.world.color=(.23,.23,.23)
 for o in s.objects:
  if o.type=='MESH' and not o.hide_render and o.name.startswith(('Body_','Mirror','Fender','LicensePlate')) and not o.name.startswith('Body_SideIntakeInner'):
   for i,m in enumerate(list(o.data.materials)):
    m=m.copy();m.diffuse_color=(.52,.52,.52,1);o.data.materials[i]=m
 s.view_settings.view_transform='Standard';s.view_settings.exposure=0;s.view_settings.gamma=1
 s.render.engine='BLENDER_WORKBENCH';sh=s.display.shading
 sh.light='STUDIO';sh.color_type='MATERIAL';sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='BOTH'
 sh.background_type='VIEWPORT';sh.background_color=(1,1,1)
 s.render.resolution_x=s.render.resolution_y=1000;s.render.resolution_percentage=100
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.render.film_transparent=False;s.render.use_border=False
 folder=V/'renders/five_r61';folder.mkdir(exist_ok=True);out={}
 specs=[('side',(-4,0,.78),(0,0,.78),2.5),('front_oblique',(-2.4,3.4,1.65),(0,.0,.74),2.50),('rear_oblique',(2.4,-3.4,1.75),(0,-.14,.73),2.5),('tail_side',(-3,-.68,1.05),(0,-.68,.94),1.20),('tail_rear',(0,-4,1.25),(0,-.85,.90),.85),('mirrors',(-.4,3.0,1.7),(0,.56,1.19),1.08),('fender',(-1.5,2.5,1.2),(0,.77,.6),.92),('fairing',(-3,.16,.79),(0,.16,.69),1.58),('top',(0,-.08,4),(0,-.08,.75),2.5)]
 for key,eye,target,scale in specs:
  d=bpy.data.cameras.new('R61Review_'+key);o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o)
  o.location=eye;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=scale;s.camera=o
  p=folder/(tag+'_'+key+'.png');s.render.filepath=str(p);bpy.ops.render.render(write_still=True);out[key]=str(p)
 return out
