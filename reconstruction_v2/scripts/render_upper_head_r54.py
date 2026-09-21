"""Fixed neutral-clay upper-head views, including the user's top-oblique angle."""
import bpy
from pathlib import Path
from mathutils import Vector
V=Path(__file__).resolve().parents[1]

def run(tag):
    s=bpy.context.scene
    from render_front_junction_r50 import run as freeze
    freeze(tag,[])
    for name in ['Body_NoseAssembly','Body_WindscreenSeat','Windscreen']+[o.name for o in s.objects if o.name.startswith('Windscreen_R54_Mount_')]:
        o=s.objects[name]
        for i,m in enumerate(list(o.data.materials)):
            if m is None:continue
            m=m.copy();m.diffuse_color=(.57,.57,.57,m.diffuse_color[3]);o.data.materials[i]=m
    s.render.engine='BLENDER_WORKBENCH';sh=s.display.shading
    sh.light='STUDIO';sh.color_type='MATERIAL';sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=1.1;sh.curvature_valley_factor=1;sh.background_type='VIEWPORT';sh.background_color=(1,1,1)
    s.render.resolution_x=s.render.resolution_y=1100;s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.render.use_border=False;s.render.film_transparent=False
    out=V/'renders/upper_head_r54';out.mkdir(exist_ok=True);views={}
    for key,eye,target,scale in [('user_oblique',(-1.2,1.65,2.2),(0,.62,.98),.80),('oblique',(-1.6,2.8,1.5),(0,.64,.99),.75),('side',(-3,.65,1.1),(0,.68,1.0),.62),('front',(0,3,1.08),(0,.68,1.0),.64)]:
        d=bpy.data.cameras.new('UpperReview_'+key);o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o)
        o.location=eye;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=scale;s.camera=o
        s.render.filepath=str(out/(tag+'_'+key+'.png'));bpy.ops.render.render(write_still=True);views[key]=s.render.filepath
    return views
