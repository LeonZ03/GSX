"""Transient studio only. No saving of the scene or of evaluated meshes."""
from pathlib import Path
import json,time,bpy
from mathutils import Vector,Matrix
from color_owner_r67 import freeze,material
V=Path(__file__).resolve().parents[1]
# Pixel windows in the original, unscaled reference photographs.
CROPS={62:(270,510,1280,1290),63:(205,600,1215,1390),69:(300,335,1440,1055)}

def studio(s):
    freeze(s)
    for o in s.objects:
        if o.type=='LIGHT':o.hide_render=True
    s.world.use_nodes=True
    nt=s.world.node_tree
    bg=next((n for n in nt.nodes if n.type=='BACKGROUND'),None)
    if not bg:
        bg=nt.nodes.new('ShaderNodeBackground')
        wo=next((n for n in nt.nodes if n.type=='OUTPUT_WORLD'),None) or nt.nodes.new('ShaderNodeOutputWorld')
        nt.links.new(bg.outputs[0],wo.inputs['Surface'])
    bg.inputs['Color'].default_value=(.72,.79,.92,1)
    bg.inputs['Strength'].default_value=.31
    def light(name,loc,target,power,w,h):
        l=bpy.data.lights.new(name,'AREA');l.energy=power;l.shape='RECTANGLE';l.size=w;l.size_y=h
        o=bpy.data.objects.new(name,l);s.collection.objects.link(o)
        o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    light('Softbox',(2.5,1.8,4),(0,0,.62),440,3.5,1.35)
    light('Bounce',(-3,1.3,2.8),(0,0,.6),360,2.9,1.7)
    light('Strip',(-.7,-3,2.6),(0,0,.6),610,3,.75)
    light('Top',(.2,0,4),(0,0,.45),170,1.2,4)
    floor,_=material('ReviewFloor',(.23,.26,.3,1),0,.83)
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.007));bpy.context.object.data.materials.append(floor)
    s.render.engine='CYCLES';s.cycles.use_denoising=True;s.cycles.max_bounces=5;s.cycles.transparent_max_bounces=5
    s.view_settings.view_transform='AgX';s.view_settings.exposure=-.41
    s.view_settings.look='AgX - Medium High Contrast'
    s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
    s.render.film_transparent=False;s.render.use_border=False;s.render.use_persistent_data=True
    s.render.pixel_aspect_x=s.render.pixel_aspect_y=1
    prefs=bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type='OPTIX';prefs.refresh_devices()
        for dev in prefs.devices:dev.use=dev.type=='OPTIX'
        if any(d.use for d in prefs.devices):s.cycles.device='GPU'
    except Exception:s.cycles.device='CPU'
    c=bpy.data.cameras.new('r68_Inspection');o=bpy.data.objects.new(c.name,c);s.collection.objects.link(o);s.camera=o
    c.sensor_fit='HORIZONTAL';c.sensor_width=36;c.clip_start=.01
    return o

def render(tag,keys=(62,63,69,'hero'),samples=10,scale=1):
    s=bpy.context.scene
    folder=V/'renders'/tag;folder.mkdir(parents=True,exist_ok=True)
    start=time.time()
    def log(x):
        with (folder/'progress.txt').open('a') as f:f.write(f'{time.time()-start:.2f} {x}\n')
    log('freeze '+s.get('revision',''))
    o=studio(s);c=o.data;s.cycles.samples=samples
    for key in keys:
        c.shift_x=c.shift_y=0
        if key in CROPS:
            d=json.loads((V/f'calibration/camera_{key}.json').read_text())
            x,y,x1,y1=CROPS[key];w=x1-x;h=y1-y;K=d['K_px']
            M=Matrix(d['R_cv']).to_4x4();M.translation=Vector(d['t_cv_m'])
            o.matrix_world=M.inverted()@Matrix.Diagonal((1,-1,-1,1))
            c.type='PERSP';c.lens=36*K[0][0]/w
            c.shift_x=(x+w/2-K[0][2])/w;c.shift_y=(K[1][2]-y-h/2)/w
        else:
            eye,target,w,h,lens={
                'hero':((3.5,2.38,1.55),(0,0,.62),1750,1150,62),
                'left':((-3.5,1.95,1.3),(0,0,.63),1680,1100,59),
                'rear':((3.55,-2.2,1.67),(0,-.05,.63),1620,1080,62),
                'detail':((2.06,1.45,1.04),(0,.342,.707),1536,930,65),
                'front':((0,3.85,1.12),(0,.52,.805),1180,1050,82),
                'side':((4,0,1.03),(0,0,.62),1680,1030,58)
            }[key]
            c.type='PERSP';c.lens=lens
            o.location=eye;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
        s.render.resolution_x=round(w*scale);s.render.resolution_y=round(h*scale)
        s.render.filepath=str(folder/f'{key}.png');log(str(key)+' '+s.cycles.device)
        try:bpy.ops.render.render(write_still=True)
        except RuntimeError as e:
            log(str(e));s.cycles.device='CPU';bpy.ops.render.render(write_still=True)
        log('done '+str(key))
    return {'folder':str(folder),'device':s.cycles.device,'seconds':time.time()-start}
