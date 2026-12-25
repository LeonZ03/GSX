from measure import *
import hashlib,subprocess as sp,json
src=V.parent/'exports'/'GSX250R_DirectorsCut'/'GSX250R_DirectorsCut.mp4'
out=W/'delivery'/'GSX250R_SoundDesign.mp4'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def packets(f):
    return sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_packets','-show_data_hash','sha256','-show_entries','packet=pts_time,dts_time,duration_time,data_hash','-of','csv=p=0',str(f)]).splitlines()
def decode(f):
    y=sp.check_output(['ffmpeg','-v','error','-xerror','-i',str(f),'-map','0:a:0','-ar','48000','-ac','2','-t','22.5','-f','f32le','-'])
    return np.frombuffer(y,dtype='<f4').reshape(-1,2).astype(float)
assert sha(src)=='fa33b2abca37c8f5a7b4c6b6a686c708486fdd695c7be791d2d1fc39ce0f1e60'
assert sha(V/'model_history'/'GSX250R.blend')=='a3893ce4f44d18248e672629671ba22d36bb562704643583d7b88ab615f199c8'
v=packets(src)
v2=packets(out)
print('Picture',len(v),len(v2),v==v2)
assert len(v)==540 and v==v2
a=read(W/'mix'/'master.wav')
res={'video':sha(out),'studio':sha(out.with_suffix('.blend')),'pictures_unchanged':True}
for name,p in [('mp4',out),('studio',W/'mix'/'blend_check.wav')]:
    b=decode(p)
    assert a.shape==b.shape==(1080000,2)
    offsets=[]
    for t in [0,.5,1.417,2.5,2.833,4,6.75,9,12,12.54,13,14,16,16.75,17.98,18.50,19.0,19.5,19.875,20.02,20.22,21.225,22.08]:
        k=round(t*S)
        x,y=[z[k:k+12000].mean(axis=1) for z in [a,b]]
        corr=signal.correlate(y,x,method='fft')/(np.linalg.norm(x)*np.linalg.norm(y))
        offsets.append((t,int(corr.argmax())-len(x)+1,round(float(np.max(corr)),6)))
    print(name,'lag',max(abs(v[1]) for v in offsets),'min corr',min(v[2] for v in offsets),
          'null RMS',round(float(db(rms(a-b))),3),'tail',round(float(db(rms(b[-1440:]))),2))
    res[name+'_sync']=offsets
    assert min(v[2] for v in offsets)>.96 and max(abs(v[1]) for v in offsets)<=2
    assert db(rms(b[-1440:]))<-60
    if name=='studio':assert db(rms(a-b))<-72
sp.run(['ffmpeg','-v','error','-xerror','-i',str(out),'-f','null','-'],check=True)
(W/'review.json').write_text(json.dumps(res,indent=2),encoding='utf8')
print('Verified',res['video'],res['studio'])
