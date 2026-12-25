from pathlib import Path
import sys,os,json,wave
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root.parent/'.tools'/'calibration'))
import numpy as np
from scipy.signal import find_peaks
w=root/'renders'/'film_director'
path=next((w/'sound').glob('music-*.wav'))
with wave.open(str(path)) as f:
 sr=f.getframerate(); x=np.frombuffer(f.readframes(f.getnframes()),'<i2').reshape(-1,2)/32768
print(sr,len(x)/sr,np.max(abs(x)), np.sqrt((x*x).mean()))
y=x.mean(1)
hop=round(sr*.005)
length=round(sr*.06)
slices=np.lib.stride_tricks.sliding_window_view(np.pad(y,length//2),length)[::hop]
v=np.abs(np.fft.rfft(slices*np.hanning(length)))/length
fq=np.fft.rfftfreq(length,1/sr)
values=[]
for a,b in [(15,137),(137,700),(700,3000),(3000,16500)]:
 m=v[:,(fq>=a)&(fq<b)]
 e=np.linalg.norm(m,axis=1)
 specdiff=np.maximum(0,np.diff(m,n=1,axis=0,prepend=0)).sum(1)
 flux=np.convolve(specdiff,np.ones(6)/6,'same')
 peaks=find_peaks(flux,distance=27,prominence=flux.max()*.09)[0]
 print(a,[(round(float(k*.005),3),round(100*float(flux[k]/flux.max()))) for k in peaks if flux[k]>.13*flux.max()][:80])
 values.append(e/(e.max()+1.e-7))
z=np.array(values).T[:4800].reshape(96,50,4).mean(axis=1)
for i in range(0,96,4):
 print('%02ds'%(i/4),'  '.join('/'.join('%02d'%(v*100) for v in vs) for vs in z[i:i+4]))
(w/'energy.json').write_text(json.dumps(z.tolist()))
