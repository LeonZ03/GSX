"""Read-only appearance diagnosis of r53; never saves the inspection scene."""
import bpy,sys,json,hashlib,traceback,math
from pathlib import Path
from mathutils import Vector
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'scripts'))
SOURCE=V/'model_history/GSX250R.blend';OUT=V/'renders/head_r53_diagnosis'
OUT.mkdir(exist_ok=True);STATUS=V/'qa/r53_diagnosis_status.json'

def run():
    original=hashlib.sha256(SOURCE.read_bytes()).hexdigest();s=bpy.context.scene
    assert s['revision']=='r53'
    STATUS.write_text(json.dumps({'state':'preparing','source_sha256':original}))
    from render_front_junction_r50 import run as freeze
    freeze('r53_diagnosis',[])
    # Opaque surface inspection separates shape from the old alpha preview.
    for o in s.objects:
        if o.hide_render or o.type!='MESH':continue
        if o.name=='Body_NoseAssembly' or o.name.startswith(('Headlight_',)):
            for i,m in enumerate(list(o.data.materials)):
                if m is None:continue
                m=m.copy()
                value=.55 if o.name=='Body_NoseAssembly' else .38 if o.name=='Headlight_InnerMask' else .66
                m.diffuse_color=(value,value,value,1);o.data.materials[i]=m
    s.render.engine='BLENDER_WORKBENCH';sh=s.display.shading
    sh.light='STUDIO';sh.color_type='MATERIAL';sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=1.1;sh.curvature_valley_factor=1;sh.background_type='VIEWPORT';sh.background_color=(1,1,1)
    s.render.resolution_x=s.render.resolution_y=1200;s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
    s.render.use_border=False;s.render.film_transparent=False
    views={}
    specs=[('front_level',(0,5,.995),(0,.7,.87),.67),
           ('oblique',(-1.6,2.8,1.5),(0,.62,.90),.86),
           ('side',(-3,.65,1.07),(0,.61,.90),.84)]
    for key,eye,target,scale in specs:
        d=bpy.data.cameras.new('Diagnosis_'+key);o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o)
        o.location=eye;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=scale;s.camera=o
        s.render.filepath=str(OUT/(key+'.png'));bpy.ops.render.render(write_still=True);views[key]=s.render.filepath
    for n in ['Headlight_Lens','Headlight_PositionLens_L','Headlight_PositionLens_R']:s.objects[n].hide_render=True
    s.camera=s.objects['Diagnosis_front_level'];s.render.filepath=str(OUT/'front_optics_lenses_hidden.png');bpy.ops.render.render(write_still=True)
    views['optics_lenses_hidden']=s.render.filepath
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==original
    STATUS.write_text(json.dumps({'state':'complete','source_sha256':original,'source_unchanged':True,'views':views,'limitations':'Review cameras are not photo calibrated. Opaque lens review and hidden-lens optical inspection are separate temporary display modes.'},indent=2))

try:run()
except Exception:
    STATUS.write_text(json.dumps({'state':'failed','error':traceback.format_exc()}));raise
