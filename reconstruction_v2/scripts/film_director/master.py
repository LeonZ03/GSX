"""Conform approved camera negatives, finish in RGB, mux the 48 kHz original and check the master."""
from pathlib import Path
import subprocess as sp
import hashlib,sys,json,shutil
V=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(V/'scripts'/'film_r74'))
import finish
W=V/'renders'/'film_director'
D=W/'delivery'
frames=W/'frames'
title=V/'renders'/'film_r74'/'titles_final'
wav=next((W/'sound').glob('music-*.wav'))
out=D/'GSX250R_DirectorsCut.mp4'
def conform():
    frames.mkdir(exist_ok=True)
    for i in [*range(49,97),*range(481,541)]:
        old=i-48 if i<97 else i+36
        src=finish.img/f'{old:04d}.png'
        dst=frames/f'{i:04d}.png'
        if not dst.exists():shutil.copyfile(src,dst)
        assert src.read_bytes()==dst.read_bytes()
    assert all((title/f'{i:04d}.png').stat().st_size>5000 for i in range(519,545))
    print('Conformed 48 ignition and 60 end frames from the original studio negatives.')
def still(f,target):
    source=['-i',frames/f'{f:04d}.png']
    if f>=483: source+=['-i',title/f'{min(544,f+36):04d}.png']
    finish.ff(*source,'-filter_complex',finish.graph('cover' if f>=483 else 'photo'),'-map','[out]','-map_metadata','-1',
              '-frames:v','1','-threads','2','-compression_level','6',target)
def encode():
    assert all((frames/f'{f:04d}.png').stat().st_size>150000 for f in range(1,541))
    assert not (frames/'0541.png').exists()
    graph=finish.graph('film').replace('PTS+518','PTS+482').replace('n,518','n,482').replace('s=563','s=527')
    # The cue's final hit is at 20 s. Retain its decay and trim only the silent tail.
    graph+=';[2:a]atrim=start_sample=0:end_sample=1080000,asetpts=PTS-STARTPTS,afade=t=out:st=22:d=0.5[aud]'
    finish.ff('-framerate','24','-start_number','1','-i',frames/'%04d.png',
       '-framerate','24','-start_number','519','-i',title/'%04d.png','-i',wav,
       '-filter_complex',graph,'-map','[out]','-map','[aud]','-map_metadata','-1',
       '-metadata','title=SUZUKI  /  GSX250R  |  Director’s Cut',
       '-c:v','libx264','-threads:v','8','-crf','15','-preset','medium','-pix_fmt','yuv420p','-profile:v','high','-level:v','4.1',
       '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
       '-g','48','-force_key_frames','0.5,2,4,6.75,8,9,12,16,18,20','-movflags','+faststart',
       '-c:a','aac','-b:a','320k','-ar','48000','-ac','2','-t','22.5',out)
    print(out,out.stat().st_size,flush=True)
    inspect()
def inspect():
    result=json.loads(sp.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(out)],encoding='utf8'))
    v,a=result['streams']
    assert (v['width'],v['height'],v['avg_frame_rate'],v['nb_read_frames'],v['duration'],v['codec_name'])==(1920,1080,'24/1','540','22.500000','h264')
    assert (v['pix_fmt'],v['color_space'])==('yuv420p','bt709')
    assert (a['codec_name'],a['sample_rate'],a['channels'])==('aac','48000',2) and abs(float(a['duration'])-22.5)<.002
    assert abs(float(a['start_time'])-float(v['start_time']))<.001
    result['sha256']=hashlib.sha256(out.read_bytes()).hexdigest()
    (W/'master.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print('Verified streams',v['duration'],v['nb_read_frames'],a['bit_rate'],a['duration'],flush=True)
if __name__=='__main__':
    conform()
    if '--conform' in sys.argv:
        still(528,D/'GSX250R_Cover.png')
    elif '--inspect' in sys.argv:inspect()
    else:
        encode()
        still(528,D/'GSX250R_Cover.png')
