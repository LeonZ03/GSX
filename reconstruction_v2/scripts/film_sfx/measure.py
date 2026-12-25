"""Time the generated effects in isolation before conforming them to the 24fps edit."""
import sys,wave
from pathlib import Path
V=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(V.parent/'.tools'/'calibration'))
import numpy as np
from scipy import signal
W=V/'renders'/'film_sfx'
S=48000
def read(p):
    with wave.open(str(p)) as w:
        assert w.getsampwidth()==2 and w.getframerate()==S
        a=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(np.float64).reshape(-1,w.getnchannels())/32768.
    if a.shape[1]==1:a=np.repeat(a,2,axis=1)
    return a
def db(x):return 20*np.log10(np.maximum(1.e-7,x))
def rms(x):return np.sqrt(np.mean(x**2))
def wav(which):
    hits=list((W/'raw').glob(f'*-{which}s-*.wav'))
    assert len(hits)==1
    return read(hits[0])
def analyse(a,step=.1):
    n=round(step*S)
    print('sec',len(a)/S,'peak',round(float(db(abs(a).max())),2),'rms',round(float(db(rms(a))),2),'stereo',round(float(np.corrcoef(a.T)[0,1]),2))
    for j in range(0,len(a),10*n):
        print(f'{j/S:>4.1f}', ' '.join('%3d'%round(db(rms(a[k:k+n]))) for k in range(j,min(j+10*n,len(a)),n)))
    win=96
    m=np.sqrt((a[:len(a)//win*win].reshape(-1,win*2)**2).mean(1))
    p=signal.find_peaks(db(m),distance=36,prominence=8,height=np.max(db(m))-43)[0]
    print('transients',' '.join('%.3f/%d'%(i*win/S,round(db(m[i]))) for i in p[:68]))
if __name__=='__main__':
    for name in sys.argv[1:]:analyse(wav(name) if not name=='music' else read(next((V/'renders'/'film_director'/'sound').glob('music-*.wav'))))
