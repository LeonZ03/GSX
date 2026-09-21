"""Fixed local head review cameras, with neutral inspection materials only."""
import bpy,json
from pathlib import Path
from mathutils import Vector
V=Path(__file__).resolve().parents[1]

def run(tag):
    s=bpy.context.scene
    from render_front_junction_r50 import run as freeze
    freeze(tag,[])
    # Make surface segmentation readable without final textures or PBR lighting.
    for o in s.objects:
        if o.type!='MESH' or o.hide_render:continue
        if o.name.startswith(('Headlight_PositionLens','Headlight_Lens')):
            for i,m in enumerate(list(o.data.materials)):
                if m is None:continue
                m=m.copy();m.diffuse_color=(.57,.59,.61,.24);o.data.materials[i]=m
        elif o.name=='Body_NoseAssembly':
            for i,m in enumerate(list(o.data.materials)):
                if m is None:continue
                m=m.copy();m.diffuse_color=(.60,.60,.60,1);o.data.materials[i]=m
        elif o.name.startswith(('Headlight_Reflector','Headlight_PositionReflector','Headlight_OpticShelf')):
            for i,m in enumerate(list(o.data.materials)):
                if m is None:continue
                m=m.copy();m.diffuse_color=(.70,.70,.70,1);o.data.materials[i]=m
    s.render.engine='BLENDER_WORKBENCH';s.display.shading.light='STUDIO'
    s.display.shading.color_type='MATERIAL';s.display.shading.show_shadows=True
    s.display.shading.show_cavity=True;s.display.shading.cavity_type='BOTH'
    s.display.shading.curvature_ridge_factor=1.15;s.display.shading.curvature_valley_factor=1.0
    s.display.shading.background_type='VIEWPORT';s.display.shading.background_color=(.9,.9,.9)
    s.render.resolution_x=s.render.resolution_y=1000;s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
    s.render.use_border=False;s.render.film_transparent=False
    out=V/'renders/head_r53';out.mkdir(exist_ok=True)
    views={}
    for key,eye,target,scale in [
        ('oblique',(-1.35,2.25,1.45),(0,.62,.90),.86),
        ('front',(0,3,1.22),(0,.7,.88),.65),
        ('side',(-3,.65,1.07),(0,.61,.90),.84),
        ('top',(-.7,-.35,2.0),(0,.58,.89),.82),
    ]:
        d=bpy.data.cameras.new('R53_Review_'+key);o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o)
        o.location=eye;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
        d.type='ORTHO';d.ortho_scale=scale;s.camera=o
        s.render.filepath=str(out/(tag+'_'+key+'.png'));bpy.ops.render.render(write_still=True)
        views[key]=s.render.filepath
    if 'Tool_R53NoseCage' in s.objects:
        src=s.objects['Tool_R53NoseCage'];wire=src.copy();wire.data=src.data.copy();s.collection.objects.link(wire)
        wire.name='R53_REVIEW_ONLY_WIRES';wire.hide_render=False;wire.hide_set(False)
        for m in list(wire.modifiers):
            if m.type=='SOLIDIFY':wire.modifiers.remove(m)
            elif m.type=='SUBSURF':m.levels=m.render_levels=1
        ink=bpy.data.materials.new('R53_REVIEW_ONLY_INK');ink.diffuse_color=(.035,.035,.035,1)
        clay=bpy.data.materials.new('R53_REVIEW_ONLY_CLAY');clay.diffuse_color=(.68,.68,.68,1)
        wire.data.materials.clear();wire.data.materials.append(clay);wire.data.materials.append(ink)
        s.objects['Body_NoseAssembly'].hide_render=True
        mod=wire.modifiers.new('Review_real_subdivided_quads','WIREFRAME');mod.thickness=.00032;mod.use_replace=False;mod.use_boundary=True;mod.offset=1;mod.material_offset=1
        s.camera=s.objects['R53_Review_oblique'];s.render.filepath=str(out/(tag+'_wire.png'));bpy.ops.render.render(write_still=True)
        views['wire']=s.render.filepath
    return views
