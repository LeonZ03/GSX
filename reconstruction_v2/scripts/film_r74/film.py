"""Studio animation. Must be launched on the separate, badged render library only."""
import sys, time, json, argparse, math, re
from pathlib import Path
import bpy
from mathutils import Vector, Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from light import studio,cycles,s,W,V,camera,at
assert Path(bpy.data.filepath).resolve()==(W/'surfaces.blend').resolve() and s.get('Source revision')=='r74'
assert not any(o.name.startswith('R70_Print_') for o in s.objects)
ap=argparse.ArgumentParser()
ap.add_argument('--frames',default='1,28,48,49,96,144,145,192,193,218,240,241,266,288,289,380,481,530,576')
ap.add_argument('--out',default='proof')
ap.add_argument('--width',type=int,default=896)
ap.add_argument('--spp',type=int,default=7)
ap.add_argument('--rig',action='store_true')
ap.add_argument('--cpu',action='store_true')
ap.add_argument('--save',action='store_true')
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
folder=W/args.out
folder.mkdir(exist_ok=True)
start=time.monotonic()
def report(*x):
    print(f'{time.monotonic()-start:.2f}',*x,flush=True)
def key(o,prop,frame,value):
    setattr(o,prop,value)
    o.keyframe_insert(data_path=prop,frame=frame)
def smooth(x):
    t=max(0,min(x,1))
    return t*t*(3-2*t)
def blend(a,b,t):return a+(b-a)*t
def timing(t,soft=.48):return blend(t,smooth(t),soft)
def orbit(az,el,r,target):
    # azimuth from nose to starboard
    a,e=math.radians(az),math.radians(el)
    return Vector(target)+Vector((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)))*r

s.render.fps=24
s.render.fps_base=1
s.frame_start=1
s.frame_end=576
s.name='GSX250R | Motion'
s.render.filepath='//frames/GSX_'
s.render.use_file_extension=True
s.render.use_compositing=False
s.render.use_sequencer=False
s.render.use_motion_blur=False
studio()
cycles(args.spp)
if args.cpu:
    s.cycles.device='CPU'
    s.cycles.denoiser='OPENIMAGEDENOISE'
    s.cycles.denoising_use_gpu=False
s.render.resolution_x=args.width
s.render.resolution_y=round(args.width*9/16)
s.cycles.use_animated_seed=False
s.cycles.seed=33
s.cycles.pixel_filter_type='BLACKMAN_HARRIS'
s.cycles.filter_width=1.38
s.cycles.sample_clamp_direct=6.5
s.cycles.blur_glossy=.65
s.cycles.caustics_reflective=False
s.cycles.caustics_refractive=False
# Preserve exactly the rest-space 3D paint coordinates throughout each rigid translation.
def anchor_ink():
    for n in ('Indicator_L','Indicator_R'):
        ob=s.objects[n]
        ob.data.transform(ob.matrix_world)
        ob.matrix_world=Matrix.Identity(4)
    for mat in bpy.data.materials:
        if not mat.node_tree:continue
        tree=mat.node_tree
        links=[l for l in tree.links if l.from_node.type=='NEW_GEOMETRY' and l.from_socket.name=='Position']
        if not links:continue
        coord=tree.nodes.new('ShaderNodeTexCoord')
        coord.label='Rest frame for livery'
        coord.location=(-2200,400)
        for l in links:
            tree.links.new(coord.outputs['Object'],l.to_socket)
anchor_ink()
# Reduce the glare of the sweep light over small, highly reflective surfaces.
face=bpy.data.materials['Studio | Suzuki enamel']
nt=face.node_tree
plate_shader=nt.nodes['Principled BSDF']
plate_shader.inputs['Specular IOR Level'].default_value=.115
plate_shader.inputs['Metallic'].default_value=.0
plate_shader.inputs['Roughness'].default_value=.4
imgnode=next(x for x in nt.nodes if x.type=='TEX_IMAGE')
gamma=nt.nodes.new('ShaderNodeGamma')
gamma.location=(-312,220)
imgnode.location=(-624,220)
gamma.inputs[1].default_value=1.39
nt.links.new(imgnode.outputs[0],gamma.inputs[0])
nt.links.new(gamma.outputs[0],plate_shader.inputs['Base Color'])
wind=bpy.data.materials['COL_R67_OwnerWindscreen'].node_tree.nodes['Principled BSDF']
wind.inputs['Coat Weight'].default_value=.025
wind.inputs['IOR'].default_value=1.31
wind.inputs['Roughness'].default_value=.105
if args.rig:
    import separation
    separation.install(s,W)
report('Rig ready')
def emit(short,col,pairs):
    m=bpy.data.materials['COL_'+short]
    m.cycles.emission_sampling='NONE'
    for p in m.node_tree.nodes:
        if p.type!='BSDF_PRINCIPLED':continue
        p.inputs['Emission Color'].default_value=(*col,1)
        for f,power in pairs:key(p.inputs['Emission Strength'],'default_value',f,power)
emit('R71_lensback',(.58,.84,1),[(1,0),(9,0),(13,4.5),(21,1.9),(286,1.9),(289,0),(478,0),(481,2.5)])
emit('R71_foil',(.76,.89,1),[(1,0),(17,0),(21,2.5),(32,.54),(48,.7),(49,.12),(287,.12),(289,0),(480,0),(481,.48)])
emit('R71_prism',(.8,.94,1),[(1,0),(17,0),(21,6),(33,1.65),(48,1.9),(49,.42),(287,.42),(289,0),(480,0),(481,1.3)])
for short,power in [('R71_Garnet',.41),('R71_Ruby',1.8),('R71_RubyFlute',1.2)]:
    emit(short,(1,.012,.004),[(1,0),(18,0),(21,power),(288,power),(289,0),(480,0),(481,power)])
# Two rim strips stay on during the opening silhouette. The key sweeps across the tank.
for ob in s.objects:
    if ob.type!='LIGHT':continue
    k=ob.data.energy
    rim='Kicker' in ob.name or 'rear' in ob.name
    for f,w in [(1,.46 if rim else .02),(12,.88 if rim else .14),(32,1),(286,1),(328,1.18),(442,1.18),(480,1.)]:
        key(ob.data,'energy',f,w*k)
    if 'starboard' in ob.name:
        for f,y in [(1,2.3),(49,1.82),(144,.25),(193,1.45),(287,1.4),(480,1.4),(576,.66)]:
            l=(2.6,y,2)
            key(ob,'location',f,l)
            key(ob,'rotation_euler',f,(Vector((0,.07,.64))-Vector(l)).to_track_quat('-Z','Y').to_euler())

# Independent lens tracks at each cut avoid interpolation between shots.
cuts=[(1,48,'Ignition'),(49,144,'Fairings'),(145,192,'Front brake'),(193,240,'Instruments'),
      (241,288,'Emblem'),(289,480,'Exploded view'),(481,576,'GSX250R')]
def pose(j,t):
    u=timing(t)
    shift=0
    focus=None
    fs=5.6
    if j==0:
        ta=(.015*(1-u),.68,.817-.026*u)
        az,el,dist,lens=(-23+39*u,8.5-7*u,1.29+.38*u,96-2*u)
        fs=6.3
    elif j==1:
        ta=(0,.09-.12*u,.514+.079*u)
        az,el,dist,lens=(27+64*u,5+14*u,4.12+.27*u,55.0-.5*u)
    elif j==2:
        ta=(-.062,.712-.058*u,.246+.169*u)
        az,el,dist,lens=(-116+41*u,-1+12*u,.912+.126*u,91-4*u)
        fs=4.5
    elif j==3:
        ta=(.018-.03*u,.488-.013*u,.96-.015*u)
        az,el,dist,lens=(168+20*u,31+7*u,.63+.163*u,91-11*u)
        fs=5.6
    elif j==4:
        ta=(.004,-1.04+.09*u,.689+.085*u)
        az,el,dist,lens=(184-36*u,19-7*u,1.048+.998*u,100-6*u)
        fs=6.3
    elif j==5:
        part=smooth(t/.356)*smooth((1-t)/.28)
        ta=(0,-.012,.55+.13*part-.047*smooth((t-.43)/.38))
        az,el,dist,lens=(-123+73*timing(t,.34),13+14*part,4.64+1.79*part,58-8*part)
    else:
        u=1-(1-t)**2.25
        ta=(0,.016+.123*u,.556)
        az,el,dist,lens=(-74+35*u,13-5.2*u,4.02+.47*u,56-2*u)
        shift=.158*u
    eye=orbit(az,el,dist,ta)
    return eye,ta,lens,shift,focus or dist,fs
tracks=[]
for j,(first,last,label) in enumerate(cuts):
    cam=camera()
    cam.name=f'{j+1:02d} / {label}'
    cam.data.name=cam.name
    mark=s.timeline_markers.new(label,frame=first)
    mark.camera=cam
    tracks.append(cam)
    cam.data.dof.use_dof=j in (0,2,3,4)
    cam.data.dof.aperture_blades=8
    for f in range(first,last+1):
        eye,ta,lens,shift,focus,fs=pose(j,(f-first)/(last-first))
        at(cam,eye,ta,lens)
        cam.rotation_mode='QUATERNION'
        cam.rotation_quaternion=(Vector(ta)-Vector(eye)).to_track_quat('-Z','Y')
        cam.keyframe_insert(data_path='location',frame=f)
        cam.keyframe_insert(data_path='rotation_quaternion',frame=f)
        cam.data.keyframe_insert(data_path='lens',frame=f)
        key(cam.data,'shift_x',f,shift)
        cam.data.dof.aperture_fstop=fs
        if cam.data.dof.use_dof:key(cam.data.dof,'focus_distance',f,focus)
s.camera=tracks[0]
s.frame_set(1)
report('Tracks ready')
if args.rig:
    separation.screen_test(s,folder)
if args.save:
    assert args.rig
    from typography import title
    title(s,tracks[-1])
    deliver=W/'delivery'/'GSX250R_Studio.blend'
    deliver.parent.mkdir(exist_ok=True)
    # Opens at the hero keyframe. Timeline markers bind the seven cameras.
    s.frame_set(551)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.overlay.show_overlays=False
                space.region_3d.view_perspective='CAMERA'
                space.camera=s.camera
                space.shading.color_type='MATERIAL'
                space.shading.light='STUDIO'
    s.render.filepath='//frames/GSX_'
    s['Shot list']='01 Ignition / 02 Orbit / 03 Front brake / 04 Instruments / 05 Emblem / 06 Explosion / 07 End title'
    s['Animation']='1-576 at 24 fps. This is an illustration of the assemblies, not a repair sequence.'
    s['License plate']='Enamel exhibition badge / UV / packed image'
    s['Modules']=len(bpy.data.collections['Motion | Modules'].objects)
    s['Model source']='Independent render derivative from r74. Saved cameras, light cues and title are for this film only.'
    assert not [im.name for im in bpy.data.images if im.source=='FILE' and im.users and not im.packed_file]
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(deliver),compress=True,copy=True,relative_remap=False)
    report('Saved',deliver)
for group in args.frames.split(','):
    if not group: continue
    bounds=[int(x) for x in group.split('-')]
    for f in range(bounds[0],bounds[-1]+1):
        name=folder/f'{f:04d}.png'
        if name.is_file() and name.stat().st_size>20000:continue
        s.frame_set(f)
        j=next(j for j,c in enumerate(cuts) if c[0]<=f<=c[1])
        assert s.camera==tracks[j],(f,s.camera.name,tracks[j].name)
        s.render.filepath=str(name)
        bpy.ops.render.render(write_still=True)
        report('Rendered',f)
report('Finished')
