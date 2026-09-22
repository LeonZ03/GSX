"""Fixed all-around head review; only disposable evaluated scenes are rendered."""
import bpy,json
from pathlib import Path
from mathutils import Vector
V=Path(__file__).resolve().parents[1]
def run(tag):
    s=bpy.context.scene
    from render_front_junction_r50 import run as freeze
    freeze(tag,[])
    for o in s.objects:
        if o.type!='MESH' or o.hide_render:continue
        if o.name in ['Body_NoseAssembly','Body_WindscreenSeat','Headlight_InnerMask','Body_SideFairing','Body_BellyPan','Body_Tank','Body_TankSideTrim'] or o.name.startswith('Windscreen_R54_Mount_'):
            for i,m in enumerate(list(o.data.materials)):
                m=m.copy();g=.40 if o.name=='Headlight_InnerMask' else .57;m.diffuse_color=(g,g,g,1);o.data.materials[i]=m
    s.render.engine='BLENDER_WORKBENCH';sh=s.display.shading
    sh.light='STUDIO';sh.color_type='MATERIAL';sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=1.1;sh.curvature_valley_factor=1;sh.background_type='VIEWPORT';sh.background_color=(1,1,1)
    s.render.resolution_x=s.render.resolution_y=1100;s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.render.use_border=False;s.render.film_transparent=False
    folder=V/'renders/head_r57';folder.mkdir(exist_ok=True);out={}
    specs=[('front',(0,5,1.1),(0,.67,.91),.61),
           ('left',(-1.6,2.8,1.5),(0,.65,.92),.71),
           ('right',(1.6,2.8,1.5),(0,.65,.92),.71),
           ('left_side',(-3,.65,1.04),(0,.65,.94),.72),
           ('right_side',(3,.65,1.04),(0,.65,.94),.72),
           ('top',(-1.2,1.65,2.2),(0,.63,.97),.76),
           ('side_oblique',(-2.8,1.7,1.95),(0,.60,.94),.79),
           ('cockpit',(.85,-1.4,2.1),(0,.53,.98),.77)]
    for key,eye,target,scale in specs:
        d=bpy.data.cameras.new('R57Review_'+key);o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o)
        o.location=eye;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=scale;s.camera=o
        p=folder/(tag+'_'+key+'.png');s.render.filepath=str(p);bpy.ops.render.render(write_still=True);out[key]=str(p)
    for n in ['Headlight_Lens','Headlight_PositionLens_L','Headlight_PositionLens_R']:s.objects[n].hide_render=True
    s.camera=s.objects['R57Review_front'];p=folder/(tag+'_optics.png');s.render.filepath=str(p);bpy.ops.render.render(write_still=True);out['optics']=str(p)
    for n in ['Headlight_Lens','Headlight_PositionLens_L','Headlight_PositionLens_R']:s.objects[n].hide_render=False
    cfgs=json.loads((V/'qa/r52_review_cameras.local.json').read_text())
    s.render.resolution_x=s.render.resolution_y=1000
    for key in ['front','rear']:
        cfg=cfgs[key];d=bpy.data.cameras.new('R57Reference_'+key);o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o)
        o.location=cfg['eye'];o.rotation_euler=(Vector(cfg['target'])-o.location).to_track_quat('-Z','Y').to_euler()
        d.type='PERSP';d.lens=cfg['lens'];d.shift_x=cfg['shift_x'];d.shift_y=cfg['shift_y'];s.camera=o
        p=folder/(tag+'_reference_'+key+'.png');s.render.filepath=str(p);bpy.ops.render.render(write_still=True);out['reference_'+key]=str(p)
    return out
