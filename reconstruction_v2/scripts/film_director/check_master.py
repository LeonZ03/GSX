"""Scan all decoded pictures and verify the decoded sound is locked to the WAV."""
import sys,subprocess as sp,json
from pathlib import Path
V=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(V.parent/'.tools'/'calibration'))
import numpy as np
from scipy.signal import correlate
W=V/'renders'/'film_director'
wav=next((W/'sound').glob('music-*.wav'))
out=W/'delivery'/'GSX250R_DirectorsCut.mp4'
def audio(source):
    data=sp.check_output(['ffmpeg','-v','error','-xerror','-i',str(source),'-map','0:a:0','-ar','48000','-ac','2','-t','22.5','-f','f32le','-'])
    return np.frombuffer(data,dtype='<f4').reshape(-1,2)
def compare(source):
    a,b=audio(wav),audio(source)
    assert a.shape==b.shape==(1080000,2),(a.shape,b.shape)
    corr=[]
    for sec in [0,.5,2,2.5,4,6.75,8,9,10.5,12,14,16,16.75,18,18.5,19,20]:
        start=round(sec*48000)
        x,y=[c[start:start+12000].mean(axis=1) for c in (a,b)]
        z=correlate(y,x,method='fft')/(np.linalg.norm(x)*np.linalg.norm(y))
        n=int(z.argmax())
        corr.append((sec,n-len(x)+1,round(float(z[n]),6)))
    print('Sync by waveform: seconds / sample lag / similarity',corr)
    assert max(abs(x[1]) for x in corr)<=2
    assert min(x[2] for x in corr)>.97
    peak=20*np.log10(float(np.max(abs(b))))
    print('Decoded peak, dBFS',round(peak,3))
    assert -12<peak<-.2
    return corr
def frames():
    w,h=480,270
    proc=sp.Popen(['ffmpeg','-hide_banner','-v','error','-xerror','-threads','4','-i',str(out),'-map','0:v:0',
                 '-vf',f'scale={w}:{h}:flags=area,format=gray','-f','rawvideo','-'],stdout=sp.PIPE)
    last=None
    stats={}
    for f in range(1,541):
        buf=proc.stdout.read(w*h)
        assert len(buf)==w*h
        a=np.frombuffer(buf,dtype=np.uint8).reshape((h,w)).astype(np.int16)
        change=0 if last is None else float(np.mean(abs(a-last)))
        ink=float((a[111:151,302:451]>215).mean())
        stats[f]={'delta':round(change,4),'Y':round(float(a.mean()),3),'contrast':round(float(a.std()),3),'ink':round(ink,5)}
        last=a
    assert not proc.stdout.read(1) and proc.wait()==0
    (W/'decode.json').write_text(json.dumps(stats,indent=1))
    cuts=[49,97,163,193,217,385,433]
    print('Largest interframe changes',[(i,stats[i]['delta'])for i in sorted(stats,key=lambda k:-stats[k]['delta'])[:15]])
    print('Camera cuts',[(i,stats[i]['delta'])for i in cuts])
    print('Frame 480 to 481',stats[481])
    print('Name',stats[516],'Fade',stats[540])
    assert min(stats[i]['delta'] for i in cuts)>12
    assert min(stats[i]['delta'] for i in range(2,526))>.002
    assert stats[481]['delta']<12
    assert stats[516]['ink']>.10 and stats[481]['ink']<.05
    assert min(stats[i]['contrast'] for i in range(1,528))>6
    assert stats[540]['Y']<1.5
    review=[6,22,45,69,114,155,177,203,227,253,289,314,353,385,398,429,447,463,481,516]
    selector='+'.join(f'eq(n\\,{f-1})' for f in review)
    sp.run(['ffmpeg','-v','error','-y','-threads','4','-i',str(out),'-vf',
                f'select={selector},scale=400:225:flags=lanczos,tile=4x5:padding=4:color=black',
                '-frames:v','1','-q:v','2',str(W/'review.jpg')],check=True)
    print('Checked all 540 frames')
if __name__=='__main__':
    if '--studio' in sys.argv:compare(W/'sound'/'playback_check.wav')
    else:
        data=compare(out)
        (W/'audio_check.json').write_text(json.dumps(data))
        frames()
