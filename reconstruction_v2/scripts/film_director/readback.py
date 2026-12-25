"""Confirm the saved Blender file can be used by itself, after re-opening."""
from pathlib import Path
import bpy,json,hashlib
V=Path(__file__).resolve().parents[2]
W=V/'renders'/'film_director'
s=bpy.context.scene
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=Path(bpy.data.filepath)
assert p.name=='GSX250R_DirectorsCut.blend'
assert (s.frame_start,s.frame_end,s.render.fps,s.render.resolution_x,s.render.resolution_y)==(1,540,24,1920,1080)
music=next((W/'sound').glob('music-*.wav'))
st=list(s.sequence_editor.strips)
assert len(st)==1 and st[0].type=='SOUND'
au=st[0]
assert au.frame_final_start==1 and au.frame_final_end==541 and au.volume==1 and not au.mute
assert au.frame_offset_start==0 and au.frame_duration==576
if '--mix' in __import__('sys').argv:
    bpy.ops.sound.mixdown(filepath=str(W/'sound'/'playback_check.wav'),container='WAV',codec='PCM',format='S16')
assert au.sound.packed_file and digest(music)==hashlib.sha256(au.sound.packed_file.data).hexdigest()
assert not [i.name for i in bpy.data.images if i.users and i.source=='FILE' and not i.packed_file]
assert not any(o.name.startswith('R70_Print_')for o in bpy.data.objects)
assert 'COL_R70_Enamel' not in bpy.data.materials
plate=s.objects['LicensePlate']
mat=plate.data.materials[1]
assert mat.name=='Studio | Suzuki enamel'
tex=next(n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
assert tex.name=='Suzuki_Plate.png' and tex.packed_file
art=V.parent/'exports'/'GSX250R_Suzuki_Plate'/'Suzuki_Plate.png'
assert hashlib.sha256(tex.packed_file.data).hexdigest()==digest(art)
title=bpy.data.collections['Titles | Vector lettering']
groups=list(bpy.data.collections['Motion | Modules'].objects)
movers=[o for o in s.objects if o.parent in groups]
assert len(groups)==34 and len(movers)==479
src=digest(V/'model_history'/'GSX250R.blend')
assert src==s['Source hash']=='a3893ce4f44d18248e672629671ba22d36bb562704643583d7b88ab615f199c8'
assert digest(V/'renders'/'film_r74'/'delivery'/'GSX250R_Studio.blend')=='c8c6582f846ba9e71a6b448ab5c4ea3937e61e49b9576d0c7835cb2a47411280'
info={'frames':s.frame_end,'fps':s.render.fps,'audio_packed':au.sound.packed_file.size,'plate':tex.name,
    'source_sha256':src,'studio_sha256':digest(p),'cameras':{},'groups':len(groups),'animated_meshes':len(movers)}
cuts=[1,49,97,163,193,217,385,433,481]
s.frame_set(1)
rest={o.name:o.matrix_world.copy() for o in movers}
lcd=bpy.data.materials['COL_R72_NegativeLCD'].node_tree
assert sum(1 for n in lcd.nodes if n.type=='TEX_IMAGE' and n.image.packed_file)==2
for f in range(1,541):
    s.frame_set(f)
    j=max(i for i,b in enumerate(cuts) if f>=b)
    cam=s.camera
    assert cam.name.startswith(f'{j+1:02d} / '),(f,cam.name)
    if f in cuts:info['cameras'][f]=cam.name
    assert abs(cam.rotation_quaternion.magnitude-1.)<.0001
    if f<=12:assert lcd.nodes['Principled BSDF'].inputs['Emission Strength'].default_value==0
    if f in (16,23,44):assert lcd.nodes['Principled BSDF'].inputs['Emission Strength'].default_value>2.5
    if f in (1,288,478,480,481,540):
        assert all(o.matrix_world==rest[o.name] for o in movers)
    if f==337:
        assert all(o.location.length>.1 for o in groups)
        assert all((o.matrix_world.translation-rest[o.name].translation).length>.1 for o in movers)
    if f==251:assert plate.visible_get() and not plate.hide_render
    if f<483:assert all(o.hide_render for o in title.objects if o.type=='CURVE')
    if f>=508:assert not any(o.hide_render for o in title.objects if o.type=='CURVE')
    if f>=481:
        a=s.objects['End title | Film gate']
        assert abs(a.location.x-a.scale.x*1920*cam.data.shift_x)<1.e-6
    if f in (403,431):
        assert abs(s.objects['Lift / Front disc'].location.x)<.00001
        assert abs(s.objects['Lift / Front disc'].location.y-s.objects['Lift / Front wheel'].location.y)<.00001
(W/'readback.json').write_text(json.dumps(info,indent=2))
print('STUDIO READBACK',info,flush=True)
