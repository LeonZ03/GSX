"""Disposable fixed views emphasizing the owner's low-angle seam observation."""
import bpy
from pathlib import Path
from mathutils import Vector
V=Path(__file__).resolve().parents[1]

def run(tag):
    s=bpy.context.scene
    from render_front_junction_r50 import run as freeze
    freeze(tag,[])
    for o in s.objects:
        if o.type=='MESH' and not o.hide_render and o.name in ['Body_NoseAssembly','Body_SideFairing','Headlight_InnerMask','Body_WindscreenSeat','Body_TankSideTrim']:
            for i,m in enumerate(list(o.data.materials)):
                m=m.copy();m.diffuse_color=(.52,.52,.52,1);o.data.materials[i]=m
    s.render.engine='BLENDER_WORKBENCH';sh=s.display.shading
    sh.light='STUDIO';sh.color_type='MATERIAL';sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='BOTH'
    sh.background_type='VIEWPORT';sh.background_color=(1,1,1)
    s.render.resolution_x=s.render.resolution_y=1100;s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.film_transparent=False;s.render.use_border=False
    folder=V/'renders/seam_r58';folder.mkdir(exist_ok=True);out={}
    specs=[('low_front',(-2.7,2.3,.15),(0,.61,.81),.77),
           ('low_side',(-3,1.1,.22),(0,.60,.82),.79),
           ('under',(-1.6,.95,.10),(0,.58,.81),.66),
           ('right_low',(2.7,2.3,.15),(0,.61,.81),.77),
           ('side',(-3,.65,1.04),(0,.65,.88),.74),
           ('oblique',(-1.6,2.8,1.5),(0,.65,.88),.78),
           ('front',(0,5,1.1),(0,.67,.85),.71),
           ('top',(-1.2,1.65,2.2),(0,.63,.94),.8)]
    for key,eye,target,scale in specs:
        d=bpy.data.cameras.new('R58Review_'+key);o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o)
        o.location=eye;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=scale;s.camera=o
        p=folder/(tag+'_'+key+'.png');s.render.filepath=str(p);bpy.ops.render.render(write_still=True);out[key]=str(p)
    return out
