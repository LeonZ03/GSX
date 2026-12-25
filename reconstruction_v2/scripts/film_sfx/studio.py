"""Keep the locked cameras and animation intact. Only the soundtrack changes."""
import bpy,sys,wave,json,hashlib
from pathlib import Path
V=Path(__file__).resolve().parents[2]
W=V/'renders'/'film_sfx'
D=W/'delivery'
dst=D/'GSX250R_SoundDesign.blend'
src=V.parent/'exports'/'GSX250R_DirectorsCut'/'GSX250R_DirectorsCut.blend'
s=bpy.context.scene
assert (s.frame_start,s.frame_end,s.render.fps)==(1,540,24)
assert len([m for m in s.timeline_markers if m.camera])==9
assert s['Source hash']=='a3893ce4f44d18248e672629671ba22d36bb562704643583d7b88ab615f199c8'
assert hashlib.sha256(src.read_bytes()).hexdigest()=='0c27fd3c5ebeff9d4334666578e972945e3e3596a2b9c054ab9b78138e836ca8'
# Split on frame boundaries. Each stem includes its original leading/trailing handles.
program=[('music','Score | Mix',1,540),('console','Cockpit | Check and lights',1,101),
         ('opening','Parts | Release',264,366),('closing','Parts | Reassembly',349,509),
         ('engine','Engine | Start and throttle',474,540)]
if '--check' not in sys.argv:
    assert Path(bpy.data.filepath).resolve()==src
    strips=s.sequence_editor.strips
    assert len(strips)==1 and strips[0].sound.packed_file
    original=strips[0]
    original.name='Score | Original, muted'
    original.mute=True
    for i,(key,name,start,end) in enumerate(program,2):
        clip=W/'mix'/('edit_'+key+'.wav')
        with wave.open(str(W/'mix'/(key+'.wav')),'rb') as r:
            assert (r.getframerate(),r.getsampwidth(),r.getnchannels(),r.getnframes())==(48000,2,2,1080000)
            assert not any(r.readframes((start-1)*2000)),key
            buf=r.readframes((end-start+1)*2000)
            assert not any(r.readframes(1080000)),key
            with wave.open(str(clip),'wb') as w:
                w.setparams(r.getparams())
                w.writeframes(buf)
        fx=strips.new_sound(name,str(clip),channel=i,frame_start=start)
        fx.volume=1.
        fx.sound.pack()
        fx.sound.filepath='//audio/'+clip.name
        fx.sound.name='GSX | '+key
        assert fx.sound.packed_file.size==clip.stat().st_size
        if hasattr(fx,'color_tag'):fx.color_tag=['COLOR_04','COLOR_05','COLOR_03','COLOR_02','COLOR_01'][i-2]
    for n,f in [('Key',13),('Light relay',61),('Beam rise',69),('Shaft',394),('Fork',433),('Last latch',478),('Start',481),('Engine catches',486),('Throttle',499),('Rev peak',510)]:
        s.timeline_markers.new('FX / '+n,frame=f)
    s['Sound design']='CH1 original score muted, CH2 mixed score, CH3 dashboard and lights, CH4 release, CH5 reassembly, CH6 engine. 48 kHz stereo.'
    s['Sound sources']='Original Sound score and generated effects, edited for the film. Illustrative engine.'
    s.name='GSX250R | Sound design'
    s.sync_mode='AUDIO_SYNC'
    s.render.use_sequencer=False
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True,relative_remap=False)
    print('AUDIO STUDIO SAVED',dst.stat().st_size,flush=True)
else:
    assert Path(bpy.data.filepath).resolve()==dst
    tracks=sorted(s.sequence_editor.strips,key=lambda x:x.channel)
    assert len(tracks)==6 and tracks[0].mute and tracks[0].sound.packed_file
    check=[]
    for i,(key,name,start,end) in enumerate(program,2):
        t=tracks[i-1]
        assert (t.mute,t.name,t.channel,t.frame_final_start,t.frame_final_end,t.volume)==(False,name,i,start,end+1,1.)
        assert t.sound.packed_file and t.sound.packed_file.data==(W/'mix'/('edit_'+key+'.wav')).read_bytes()
        check.append([name,start,end,t.sound.packed_file.size])
    assert not any(i.users and i.source=='FILE' and not i.packed_file for i in bpy.data.images)
    assert s.objects['LicensePlate'].data.materials[1].name=='Studio | Suzuki enamel'
    for i,f in enumerate([1,49,97,163,193,217,385,433,481],1):
        s.frame_set(f)
        assert s.camera.name.startswith('%02d / '%i)
    print('VERIFIED SOUNDTRACK',check,flush=True)
    bpy.ops.sound.mixdown(filepath=str(W/'mix'/'blend_check.wav'),container='WAV',codec='PCM',format='S16')
    print('STUDIO MIX DECODED',flush=True)
