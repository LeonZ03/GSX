"""Render the breakdown from the saved animation, without touching the source model."""
import bpy,json,hashlib
from pathlib import Path
work=Path(__file__).resolve().parents[2]/'renders'/'film_r74'
summary=json.loads((work/'readback.json').read_text())
s=bpy.context.scene
assert s.name=='GSX250R | Motion'
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==summary['file_sha256']
assert len(bpy.data.collections['Motion | Modules'].objects)==34
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.refresh_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
assert any(d.use for d in prefs.devices)
s.cycles.device='GPU'
s.frame_start=289
s.frame_end=480
s.frame_step=1
s.frame_set(s.frame_start)
assert s.camera.name.startswith('06')
s.render.filepath=str(work/'negatives'/'####')
s.render.use_overwrite=False
s.render.use_placeholder=False
s.render.use_persistent_data=True
print('Rendering assembly shot from studio project',s.frame_start,s.frame_end,s.cycles.samples,flush=True)
bpy.ops.render.render(animation=True)
print('Complete',flush=True)
