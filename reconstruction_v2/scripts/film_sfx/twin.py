"""Change the sound of the running engine in CH6, retaining starter and matched master."""
from measure import *
from scipy.io import wavfile
from scipy import ndimage
import subprocess,json
D=W/'twin'
M=D/'mix'
src=V.parent/'exports'/'GSX250R_SoundDesign'/'GSX250R_SoundDesign.mp4'
dst=D/'delivery'/'GSX250R_DeepTwin.mp4'
def at(x):return round(x*S)
def dbgain(v):return np.power(10.,np.array(v)/20.)
def filt(a,cut,kind='lowpass',n=2):
    return signal.sosfilt(signal.butter(n,cut,fs=S,btype=kind,output='sos'),a,axis=0)
def integer(a):
    b=np.rint(a*32768)
    assert np.abs(b).max() < 32767
    return b.astype('<i2')
def readint(p):return np.rint(read(p)*32768).astype(np.int32)
def stats(a):
    v=a[at(20.245):at(22.05)]
    f,p=signal.welch(v.mean(1),S,nperseg=8192)
    levels=[round(float(10*np.log10(p[(f>=l)&(f<h)].sum()/p.sum())),2) for l,h in [(35,120),(120,240),(240,800),(800,4200)]]
    print('peak, rms, spectral shares [35-120 120-240 240-800 800-4200] dB',round(float(db(abs(a).max())),2),round(float(db(rms(v))),2),levels,flush=True)
    return levels
old=readint(W/'mix'/'engine.wav')
master=readint(W/'mix'/'master.wav')
moto=wav('4.8')
start=at(20.205)
ts=np.arange(len(master)-start)/S
def take(variant):
    # Leave the solenoid and starter at their existing level and time.
    x=moto[at(.158):]
    if variant=='B':x=signal.resample_poly(x,100,94,axis=0)
    x=x[:len(ts)].copy()
    x=filt(x,37,'highpass')
    x=filt(x,9400)
    # Emphasize the exhaust body and intake growl without adding subsonic energy.
    if variant=='A':
        x=x+.31*filt(x,112)+.56*filt(x,480,'highpass')
    if variant=='B':
        x=x+.39*filt(x,123)+.7*filt(x,450,'highpass')
    x=x+filt(np.tanh(3.7*x),320,'highpass')*.095
    x=x*dbgain(np.interp(ts,[0,.04,.13,.35,.58,.80,1.02,1.24,1.4,1.59,1.88,2.30],
                           [3.3,3.3,1.55,.45,.55,.35,.55,.95,1.3,2.1,2.55,2.55]))[:,None]
    # Short studio reflections taken only from the replacement engine.
    air=filt(filt(x,152,'highpass'),3400)
    for ms,l,r in [(16,.081,.024),(25,.025,.078),(34,.036,.018),(47,.018,.046),(68,.017,.009)]:
        n=at(ms/1000)
        x[n:]+=air[:-n,::-1]*np.array([l,r])
    x=.95*np.tanh(x/.95)
    fade=.5-.5*np.cos(np.pi*np.clip(ts/.032,0,1))
    tail=.5+.5*np.cos(np.pi*np.clip((ts-1.85)/.431,0,1))
    new=old.copy()
    # Retain the earlier submix exactly, including its original PCM rounding.
    pre=master-old
    y=old[start:]/32768*(1-fade[:,None])+x*(fade*tail)[:,None]
    other=np.abs(pre[start:]/32768).max(axis=1)
    headroom=np.maximum(.18,dbgain(-2.25)-other)
    g=np.minimum(1,headroom/np.maximum(1.e-7,np.max(abs(y),axis=1)))
    g=ndimage.minimum_filter1d(g,size=at(.014))
    g=ndimage.gaussian_filter1d(g[::48],2.45)
    y*=np.interp(np.arange(len(y))/48,np.arange(len(g)),g)[:,None]
    new[start:]=integer(y).astype(np.int32)
    mix=pre+new
    assert np.array_equal(mix[:start],master[:start])
    assert np.array_equal(mix-new,master-old)
    assert np.max(abs(mix))<32767
    print(variant,'change starts',np.flatnonzero(np.any(new!=old,axis=1))[0]/S)
    stats(new/32768)
    return new.astype('<i2'),mix.astype('<i2')
if __name__=='__main__':
    stats(old/32768)
    if len(sys.argv)<2:
        for ver in ['A','B']:
            engine,mix=take(ver)
            wavfile.write(M/('voice_'+ver+'.wav'),S,engine)
            wavfile.write(M/('mix_'+ver+'.wav'),S,mix)
    else:
        version=sys.argv[1]
        engine,mix=take(version)
        wavfile.write(M/'engine.wav',S,engine)
        wavfile.write(M/'edit_engine.wav',S,engine[(474-1)*2000:])
        wavfile.write(M/'master.wav',S,mix)
        subprocess.run(['ffmpeg','-hide_banner','-v','error','-y','-i',str(src),'-i',str(M/'master.wav'),
                       '-map','0:v:0','-map','1:a:0','-map_metadata','0','-c:v','copy','-c:a','aac','-ac','2',
                       '-ar','48000','-b:a','320k','-movflags','+faststart',str(dst)],check=True)
