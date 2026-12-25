"""Run in Blender 5.3 on the approved, separately badged studio derivative."""
import sys,time,math,json
from pathlib import Path
import bpy
from mathutils import Vector
import numpy as np
V=Path(__file__).resolve().parents[2]
W=V/'renders'/'film_director'
D=W/'delivery'
D.mkdir(exist_ok=True)
assert Path(bpy.data.filepath).resolve()==V/'renders'/'film_r74'/'delivery'/'GSX250R_Studio.blend'
sys.path[:0]=[str(Path(__file__).parent),str(V/'scripts')]
from camera_move import path,rig,key
import ignition
s=bpy.context.scene
assert s.get('Source revision')=='r74' and not any(o.name.startswith('R70_Print_') for o in s.objects)
s.name='GSX250R | Directors cut'
s.render.fps=24
s.frame_start=1
s.frame_end=540
s.frame_set(380)
controls={o.name[7:]:o for o in s.objects if o.name.startswith('Lift / ')}
assert len(controls)==34
delta=rig({n:o.location.copy() for n,o in controls.items()})
for n,o in controls.items():
    o.animation_data_clear()
    for f in (1,*range(287,481),540):key(o,'location',f,delta(n,f))
shifted=set()
def slide(o,dt):
    ad=o.animation_data
    if not ad or not ad.action or ad.action.name in shifted:return
    shifted.add(ad.action.name)
    for layer in ad.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for p in fc.keyframe_points:
                        p.co.x+=dt;p.handle_left.x+=dt;p.handle_right.x+=dt
                    fc.update()
old={i.frame:i.camera for i in s.timeline_markers}
for ob in bpy.data.collections['Titles | Vector lettering'].objects:slide(ob,-36)
for cam,dt in [(old[1],48),(old[481],-36)]:
    slide(cam,dt);slide(cam.data,dt)
s.timeline_markers.clear()
s.frame_set(144)
# The original lamp bloom starts on the snare after the instrument check.
levels={o.name:o.data.energy for o in s.objects if o.type=='LIGHT'}
for ob in s.objects:
    if ob.type!='LIGHT':continue
    ob.data.animation_data_clear()
    rim='Kicker' in ob.name or 'rear' in ob.name
    for f,v in [(1,.48 if rim else .085),(13,.66 if rim else .16),(30,.85 if rim else .31),
                (48,.8 if rim else .29),(49,.46 if rim else .02),(60,.88 if rim else .14),
                (80,1),(285,1),(323,1.18),(430,1.18),(478,1),(540,1)]:
        key(ob.data,'energy',f,levels[ob.name]*v)
    if 'starboard' in ob.name:
        ob.animation_data_clear()
        for f,y in [(1,2.3),(49,2.3),(97,1.82),(162,.43),(200,.26),(242,1.45),(443,1.4),(481,1.17),(540,.66)]:
            p=Vector((2.6,y,2))
            key(ob,'location',f,p)
            key(ob,'rotation_euler',f,(Vector((0,.07,.64))-p).to_track_quat('-Z','Y').to_euler())
def emit(short,pairs):
    m=bpy.data.materials['COL_'+short]
    m.node_tree.animation_data_clear()
    for p in m.node_tree.nodes:
        if p.type=='BSDF_PRINCIPLED':ignition.animate(p.inputs['Emission Strength'],pairs)
emit('R71_lensback',[(1,0),(57,0),(61,4.5),(69,1.9),(286,1.9),(290,0),(477,0),(481,2.5)])
emit('R71_foil',[(1,0),(65,0),(69,2.5),(80,.54),(96,.7),(97,.12),(287,.12),(290,0),(479,0),(481,.48)])
emit('R71_prism',[(1,0),(65,0),(69,6),(81,1.65),(96,1.9),(97,.42),(287,.42),(290,0),(479,0),(481,1.3)])
for short,power in [('R71_Garnet',.41),('R71_Ruby',1.8),('R71_RubyFlute',1.2)]:
    emit(short,[(1,0),(66,0),(69,power),(288,power),(291,0),(476,0),(481,power)])
ignition.install()
spec=[(1,48,'Power on',193),(49,96,'Headlight',1),(97,162,'Reveal',49),
      (163,192,'Cowl',145),(193,216,'Tank',241),(217,384,'Tail to exploded view',289),
      (385,432,'Disc to axle',None),(433,480,'Assembly',None),(481,540,'GSX250R',481)]
for j,(start,end,label,oldindex) in enumerate(spec):
    name=f'{j+1:02d} / {label}'
    if oldindex:cam=old[oldindex]
    else:
        cam=bpy.data.objects.new(name,bpy.data.cameras.new(name))
        s.collection.objects.link(cam)
    cam.name=cam.data.name=name
    s.timeline_markers.new(label,frame=start).camera=cam
    if j in [1,8]:continue
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    cam.data.sensor_fit='HORIZONTAL'
    cam.data.sensor_width=36
    cam.data.clip_start=.02
    cam.data.clip_end=80
    cam.rotation_mode='QUATERNION'
    cam.data.dof.aperture_blades=8
    prev=None
    for f in range(start,end+1):
        eye,ta,lens,shift,fs,focus=path(j,(f-start)/(end-start),f,delta)
        q=(ta-eye).to_track_quat('-Z','Y')
        if prev and q.dot(prev)<0:q.negate()
        prev=q
        key(cam,'location',f,eye)
        key(cam,'rotation_quaternion',f,q)
        key(cam.data,'lens',f,lens)
        key(cam.data,'shift_x',f,shift)
        cam.data.dof.use_dof=fs>0
        if fs:
            cam.data.dof.aperture_fstop=fs
            key(cam.data.dof,'focus_distance',f,focus)
for frame,label in [(13,'LCD'),(35,'Neutral'),(61,'Position lights'),(69,'Beam'),(253,'Suzuki'),(289,'Release'),
                    (313,'Hubs'),(337,'Suspended'),(403,'Rotor seated'),(445,'Rear axle'),(457,'Tank'),
                    (469,'Optics'),(478,'Fairings'),(483,'Name')]:
    s.timeline_markers.new(label,frame=frame)
# Compensate for lens shift so the type is fixed in film space.
anchor=s.objects['End title | Film gate']
for frame in range(481,541):
    s.frame_set(frame)
    cam=s.camera.data
    key(anchor,'location',frame,(.09*cam.sensor_width*cam.shift_x/cam.lens,0,-.09))
sound=next((W/'sound').glob('music-*.wav'))
strip=s.sequence_editor_create().strips.new_sound('GSX250R | Original score',str(sound),channel=1,frame_start=1)
strip.frame_final_duration=540
strip.sound.pack()
assert strip.sound.packed_file.size==sound.stat().st_size
strip.sound.name='GSX250R | Score'
strip.sound.filepath='//GSX250R_score.wav'
s.render.use_sequencer=False
s.sync_mode='AUDIO_SYNC'
s.render.filepath='//frames/GSX_'
s.render.use_persistent_data=True
s.render.use_motion_blur=True
s.render.motion_blur_shutter=.36
s['Animation']='1-540 at 24 fps. Illustrative assembly choreography.'
s['Shot list']=' / '.join(str(a)+' '+c for a,b,c,d in spec)
s['Editing']='24 fps | 120 BPM | 1 ignition, 97 reveal, 289 separation, 385 rotor, 433 closure, 481 title'
s['Instrument animation']='Stylized segment and warning check. Timing compressed to film tempo.'
s.frame_set(1)
obs=[o for o in s.objects if o.type=='MESH' and not o.name.startswith('Cyclorama') and o.name not in bpy.data.collections['Titles | Vector lettering'].objects]
ix={ob:i+1 for i,ob in enumerate(controls.values())}
base=np.array([[tuple(ob.matrix_world@Vector(c)) for c in ob.bound_box] for ob in obs])
parent=np.array([ix.get(ob.parent,0) for ob in obs])
report={}
for a,b,c,d in spec:
    for f in (a,b):
        s.frame_set(f)
        assert s.camera.name.endswith('/ '+c),(f,s.camera.name)
for a,b in ((97,162),(287,384),(433,480),(481,540)):
    data={}
    for f in range(a,b+1):
        s.frame_set(f)
        offsets=np.array([(0,0,0)]+[tuple(o.location) for o in controls.values()])
        mat=np.array(s.camera.matrix_world.inverted())
        xyz=(base+offsets[parent,None,:]).reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
        co=.5-(xyz[:,:2]/xyz[:,2:3])*s.camera.data.lens/36*np.array([1,16/9])
        co[:,0]-=s.camera.data.shift_x
        edges=np.column_stack((co,1-co))
        data[f]=[[round(float(edges[k,j]),4),obs[k//8].name] for j,k in enumerate(edges.argmin(axis=0))]
    worst=[min((x[j][0],f,x[j][1])for f,x in data.items()) for j in range(4)]
    print('Frame margins',a,worst,flush=True)
    report.update(data)
(W/'framing.json').write_text(json.dumps(report,indent=1),encoding='utf8')
s.frame_set(515)
for scr in bpy.data.screens:
    for area in scr.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.region_3d.view_perspective='CAMERA'
            space.camera=s.camera
            space.overlay.show_overlays=False
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(D/'GSX250R_DirectorsCut.blend'),compress=True,relative_remap=False)
print('STUDIO SAVED',flush=True)
