"""Fixed tank shape/installation review from a disposable evaluated scene."""
import bpy
from pathlib import Path
from mathutils import Vector
V=Path(__file__).resolve().parents[1]

def run(tag,folder_name='tank_r59',context_extra=()):
    s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();cache=[]
    for n in ['Body_Tank','Body_TankSideTrim','Body_SeatSide','Seat_Rider','Body_NoseAssembly','Body_SideFairing','Cockpit_InnerPanel','Body_BellyPan']:
        o=s.objects[n];ev=o.evaluated_get(dg)
        cache.append((o,bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg)))
    for o,me in cache:o.data=me;o.modifiers.clear()
    for o in s.objects:
        if o.type!='MESH' or o.hide_render:continue
        if o.name.startswith('Body_'):
            for i,m in enumerate(list(o.data.materials)):
                a=m.copy();a.diffuse_color=(.52,.52,.52,1);o.data.materials[i]=a
    s.view_settings.view_transform='Standard';s.view_settings.exposure=0;s.view_settings.gamma=1
    s.render.engine='BLENDER_WORKBENCH';sh=s.display.shading
    sh.light='STUDIO';sh.color_type='MATERIAL';sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=1;sh.curvature_valley_factor=1
    sh.background_type='VIEWPORT';sh.background_color=(1,1,1)
    s.render.resolution_x=s.render.resolution_y=1000;s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.render.use_border=False;s.render.film_transparent=False
    folder=V/'renders'/folder_name;folder.mkdir(exist_ok=True);out={}
    specs=[('context_side',(-3,.035,.92),(0,.035,.86),1.32),
           ('context_rear',(-.9,-1.5,1.75),(0,.025,.89),.95),
           ('context_front',(-1.1,1.3,1.55),(0,.05,.90),1.10),
           ('side',(-3,.07,.88),(0,.07,.88),.67),
           ('front',(-.9,1.1,1.38),(0,.07,.88),.69),
           ('rear',(-.9,-1.0,1.40),(0,.07,.88),.70),
           ('top',(0,.07,2),(0,.07,.88),.67),
           ('rider',(0,-1.3,1.25),(0,.07,.88),.67)]
    specs[3:3]=list(context_extra)
    for key,eye,target,scale in specs:
        if key=='side':
            for o in s.objects:
                if o.type in ['MESH','CURVE','FONT'] and not(o.name=='Body_Tank' or o.name.startswith('FuelCap')):o.hide_render=True
        d=bpy.data.cameras.new('R59Review_'+key);o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o)
        o.location=eye;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=scale;s.camera=o
        p=folder/(tag+'_'+key+'.png');s.render.filepath=str(p);bpy.ops.render.render(write_still=True);out[key]=str(p)
    return out
