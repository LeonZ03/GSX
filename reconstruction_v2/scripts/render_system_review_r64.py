"""Read-only r64 diagnosis: transient render scene, never save a blend."""
import bpy,sys,json,hashlib,traceback
from pathlib import Path
from mathutils import Vector
V=Path(__file__).resolve().parents[1];S=V/'model_history/GSX250R.blend'
OUT=V/'renders/system_r64';OUT.mkdir(parents=True,exist_ok=True)
STATUS=V/'qa/system_r64_status.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def status(state,**data):STATUS.write_text(json.dumps(dict(state=state,**data),indent=2))
try:
 before=sha(S);s=bpy.context.scene
 assert s.get('revision')=='r64'
 assert before==json.loads((V/'qa/r64_history_verified.json').read_text())['source_sha256']
 status('freezing_transient_render_meshes',source_sha256=before)
 names=['Body_TankUnderCowl','Body_SideUpperReturn','Body_NoseAssembly','Body_SideFairing','Body_SeatSide','Cockpit_InnerPanel','Headlight_InnerMask','Body_BellyPan','Body_PillionSidePanel','Body_PillionBase','Body_Tail','Body_Tank','Body_TankSideTrim','Body_MidSideCover','Body_SideIntakeInner_L','Body_SideIntakeInner_R','Fender_Front','Seat_Pillion','Seat_Pillion_Pan']
 dg=bpy.context.evaluated_depsgraph_get();frozen={}
 for n in names:
  o=s.objects[n];frozen[n]=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)
  print('FREEZE',n,flush=True)
 for n,me in frozen.items():s.objects[n].modifiers.clear();s.objects[n].data=me
 bpy.context.view_layer.update();s.world.color=(.23,.23,.23)
 for o in s.objects:
  if o.type=='MESH' and not o.hide_render and o.name.startswith(('Body_','Mirror','Fender','LicensePlate')) and not o.name.startswith('Body_SideIntakeInner'):
   for i,m in enumerate(list(o.data.materials)):
    m=m.copy();m.diffuse_color=(.52,.52,.52,1);o.data.materials[i]=m
 s.view_settings.view_transform='Standard';s.view_settings.exposure=0;s.view_settings.gamma=1
 s.render.engine='BLENDER_WORKBENCH';sh=s.display.shading;sh.light='STUDIO';sh.color_type='MATERIAL'
 sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='BOTH';sh.background_type='VIEWPORT';sh.background_color=(1,1,1)
 s.render.resolution_x=1400;s.render.resolution_y=1100;s.render.resolution_percentage=100
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.render.film_transparent=False;s.render.use_border=False
 specs=[
 ('front',(0,4,1.0),(0,.45,.75),1.72),
 ('nose',(0,4,1.05),(0,.60,.97),.92),
 ('nose_oblique',(-2.3,3,1.8),(0,.60,.94),1.08),
 ('cockpit',(-.8,-1.6,2.4),(0,.10,.88),1.28),
 ('top',(0,-.1,4),(0,0,.5),2.40),
 ('rear_oblique',(2.4,-3.4,1.65),(0,-.22,.68),2.40),
 ('rear',(0,-4,1.1),(0,-.68,.75),1.44),
 ('carrier',(1.6,-3,1.25),(0,-.94,.87),.95),
 ('front_wheel',(-3,.72,.43),(0,.715,.36),.90),
 ('engine',(-3,-.04,.65),(0,.03,.46),1.15),
 ('seat',(-2,-1,2),(0,-.38,.82),1.25),
 ('exhaust',(3,-1,.85),(0,-.58,.46),1.35)]
 images={}
 for key,eye,target,scale in specs:
  status('rendering',current=key,source_sha256=before)
  c=bpy.data.cameras.new('SystemR64_'+key);o=bpy.data.objects.new(c.name,c);s.collection.objects.link(o)
  o.location=eye;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();c.type='ORTHO';c.ortho_scale=scale;s.camera=o
  p=OUT/(key+'.png');s.render.filepath=str(p);bpy.ops.render.render(write_still=True);images[key]=str(p)
 after=sha(S);assert after==before
 status('complete',source_sha256=before,source_unchanged=True,images=images,acceptance='Diagnosis only; orthographic inspection cameras are not calibrated photo cameras.')
except Exception:
 status('failed',error=traceback.format_exc());raise
