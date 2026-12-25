"""Version the approved Blender film with only the engine sound data block replaced."""
from pathlib import Path
import sys,json,bpy,hashlib
V=Path(__file__).resolve().parents[2]
src=V.parent/'exports'/'GSX250R_SoundDesign'/'GSX250R_SoundDesign.blend'
base=V/'renders'/'film_sfx'
folder=base/'twin'
target=folder/'delivery'/'GSX250R_DeepTwin.blend'
wave=folder/'mix'/'edit_engine.wav'
s=bpy.context.scene
assert src!=target and hashlib.sha256(src.read_bytes()).hexdigest()=='4dce9e03c37dc6026eea25898b6ed419845deeb30628d975231c1b377aae9122'
def digest(buf):return hashlib.sha256(buf).hexdigest()
def state():
    tracks=sorted(s.sequence_editor.strips,key=lambda n:n.channel)
    assert len(tracks)==6 and tracks[-1].name=='Engine | Start and throttle'
    meta={'scene':s.name,'position':s.frame_current,'length':[s.frame_start,s.frame_end,s.render.fps],
          'markers':[[x.name,x.frame,x.camera.name if x.camera else ''] for x in s.timeline_markers],
          'tracks':[[t.name,t.channel,t.volume,t.mute,t.frame_final_start,t.frame_final_end,t.sound.name,t.sound.filepath] for t in tracks],
          'unchanged_audio':[digest(t.sound.packed_file.data) for t in tracks[:-1]]}
    return meta,tracks[-1]
prior,engine=state()
if '--check' not in sys.argv:
    assert Path(bpy.data.filepath).resolve()==src
    assert engine.sound.packed_file.data==(base/'mix'/'edit_engine.wav').read_bytes()
    (folder/'studio.json').write_text(json.dumps(prior))
    old=engine.sound
    oldname=old.name
    oldpath=old.filepath
    snd=bpy.data.sounds.load(str(wave),check_existing=False)
    snd.pack()
    snd.filepath=oldpath
    old.name='Previous engine unused'
    snd.name=oldname
    engine.sound=snd
    assert state()[0]==prior and engine.sound.packed_file.data==wave.read_bytes()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
else:
    assert Path(bpy.data.filepath).resolve()==target
    assert prior==json.loads((folder/'studio.json').read_text())
    assert engine.sound.packed_file.data==wave.read_bytes()
    assert not any(i.users and i.source=='FILE' and not i.packed_file for i in bpy.data.images)
    assert s.objects['LicensePlate'].data.materials[1].name=='Studio | Suzuki enamel'
    bpy.ops.sound.mixdown(filepath=str(folder/'mix'/'readback.wav'),container='WAV',codec='PCM',format='S16')
    print('Only channel 6 replaced. The other 5 sources, tracks and markers are unchanged.',flush=True)
