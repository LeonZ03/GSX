"""GPU renders from the separately saved shot edit. Frames are one-based."""
from pathlib import Path
import sys,time,bpy
V=Path(__file__).resolve().parents[2]
W=V/'renders'/'film_director'
assert Path(bpy.data.filepath).resolve()==W/'delivery'/'GSX250R_DirectorsCut.blend'
s=bpy.context.scene
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX'
p.refresh_devices()
for dev in p.devices:dev.use=dev.type=='OPTIX'
assert any(i.use for i in p.devices)
s.cycles.device='GPU'
s.cycles.denoiser='OPTIX'
s.cycles.use_animated_seed=False
s.cycles.use_adaptive_sampling=False
s.render.use_persistent_data=True
s.render.use_sequencer=False
folder,width,spp,seq=sys.argv[sys.argv.index('--')+1:]
folder=W/folder
folder.mkdir(exist_ok=True)
s.render.resolution_x=int(width)
s.render.resolution_y=int(width)*9//16
s.render.resolution_percentage=100
s.cycles.samples=int(spp)
s.render.image_settings.compression=16
s.render.image_settings.color_mode='RGB'
s.render.image_settings.file_format='PNG'
for part in seq.split(','):
    ff=part.split('-')
    start=int(ff[0]);stop=int(ff[-1])
    for f in range(start,stop+1):
        img=folder/f'{f:04d}.png'
        if img.exists() and img.stat().st_size>50000:continue
        s.frame_set(f)
        s.render.filepath=str(img)
        t=time.perf_counter()
        bpy.ops.render.render(write_still=True)
        print('TAKE',f,s.camera.name,round(time.perf_counter()-t,2),flush=True)
print('SHOOT COMPLETE',flush=True)
