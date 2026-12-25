"""Conform dry effects to the approved film. All edit points are in seconds at 48 kHz."""
from measure import *
from scipy.io import wavfile
from fractions import Fraction
import json
out=W/'mix'
out.mkdir(exist_ok=True)
N=int(22.5*S)
def at(s):return int(round(s*S))
def lin(d):return np.power(10.,np.asarray(d)/20.)
def envelope(t,pts):return np.interp(t,*zip(*pts))
def gain(a,pts,t0=0):
    return a*lin(envelope(np.arange(len(a))/S+t0,pts))[:,None]
def filt(a,lo,hi):
    if lo:a=signal.sosfilt(signal.butter(2,lo,btype='highpass',fs=S,output='sos'),a,axis=0)
    if hi:a=signal.sosfilt(signal.butter(2,hi,btype='lowpass',fs=S,output='sos'),a,axis=0)
    return a
def retime(a,ratio):
    if ratio==1:return a.copy()
    z=Fraction(float(ratio)).limit_denominator(250)
    return signal.resample_poly(a,z.denominator,z.numerator,axis=0)
def window(a,p=.005,q=.016):
    a=a.copy()
    x=min(at(p),len(a)//2);y=min(at(q),len(a)//2)
    if x:a[:x]*=np.sin(np.linspace(0,np.pi*.5,x)[:,None])**2
    if y:a[-y:]*=np.cos(np.linspace(0,np.pi*.5,y)[:,None])**2
    return a
def power(a,width=.05):
    y=np.cumsum(np.r_[0,np.mean(a*a,axis=1)])
    n=min(at(width),len(a))
    return np.sqrt(np.max(y[n:]-y[:-n])/n)
def soft(a,threshold=.56,ceiling=.77):
    z=np.maximum(np.abs(a)-threshold,0.)
    return a+np.sign(a)*((ceiling-threshold)*np.tanh(z/(ceiling-threshold))-z)
def reflect(a,room):
    wet=np.zeros_like(a)
    for i,(delay,level) in enumerate([(13.3,.18),(22.8,.156),(34.2,.125),(47.1,.092),(57.2,.078),(73.5,.055),(88.2,.042),(111.4,.021)]):
        for ch in (0,1):
            d=at((delay+(-1)**(i+ch)*1.5)/1000)
            if d<len(a):wet[d:,ch]+=a[:-d,(1-ch if i%2 else ch)]*level
    return a+filt(wet,138,4900)*room
def write(name,a):
    wavfile.write(out/(name+'.wav'),S,np.rint(np.clip(a,-.99996,.99996)*32767).astype('<i2'))

dash=wav('6.4')
machine=wav('9.8')
steel=wav('4.3')
moto=wav('5.5')
tape=read(next((V/'renders'/'film_director'/'sound').glob('music-*.wav')))[:N]
masterclock=np.arange(N)/S
layers={k:np.zeros((N,2)) for k in ('console','opening','closing','engine')}
notes=[]
def cue(group,name,source,clip,zero,when,rate,level,pan=0.,hp=67,lp=13400,room=.6,reverse=False,mono=False,contour=None):
    start,end=clip
    a=source[at(start):at(end)].copy()
    if mono is not False:a=np.repeat(a[:,mono:mono+1],2,axis=1)
    elif np.corrcoef(a.T)[0,1]<-.22:a[:,1]*=-1.
    if contour:a=gain(a,contour,start)
    pre=((end-zero) if reverse else (zero-start))/rate
    if reverse:a=a[::-1]
    a=retime(a,rate)
    a=window(filt(a,hp,lp),.012,.035)
    a*=lin(level)/max(1.e-7,power(a))
    a=soft(a,.38,.62)
    if isinstance(pan,tuple):pan=np.linspace(pan[0],pan[1],len(a))
    a[:,0]*=np.sqrt(1-pan)
    a[:,1]*=np.sqrt(1+pan)
    a=reflect(np.pad(a,((0,at(.13)),(0,0))),room)
    startp=at(when-pre)
    assert startp>=0
    last=min(N,startp+len(a))
    layers[group][startp:last]+=a[:last-startp]
    notes.append([group,name,round(when,5),round(when*24+1,2),round(float(db(power(a))),1)])
# Self test: switch, LCD tachometer sweep and confirmation.
cue('console','Switch detent',dash,(.065,.54),.174,.49,1.05,-26.0,-.035,110,11500)
cue('console','LCD scan',dash,(1.85,2.887),2.795,1.322,1.13,-33.9,(-.095,.13),1300,6700,.4,contour=[(1.85,-68),(1.87,-52),(1.95,6),(2.41,6),(2.70,-1)])
cue('console','Neutral',dash,(3.11,3.58),3.254,34/24,1.03,-34.2,-.04,270,5900,.58)
# Two independent light events, the switched running lights and the main beam.
cue('console','Position relay',dash,(4.037,4.42),4.21,60/24,.86,-30.6,.02,260,8300,.56,mono=1)
cue('console','Lamp rush',dash,(4.433,6.05),4.87,68/24,1.2,-31.,(-.13,.11),550,10800,.82,mono=0)
cue('console','Beam flare',machine,(3.80,4.95),4.205,68/24,1.545,-27.6,(-.14,.08),185,8400,.55)
# Outward motion. Give the music uninterrupted space during the beauty shots.
cue('opening','Preload',machine,(3.74,4.205),4.19,11.973,.76,-26.7,-.04,210,7700,.7)
cue('opening','Release',machine,(.017,.86),.116,12.,1.05,-17.1,0.,46,12500,.78)
cue('opening','Fasteners',machine,(.84,1.45),.968,12.22,.87,-30.8,(-.12,-.39),330,8650,.9,mono=0)
cue('opening','Shroud L',machine,(3.84,4.94),4.215,12.548,.85,-23.8,(-.04,-.67),118,7600,.7)
cue('opening','Shroud R',machine,(3.81,4.936),4.2,12.727,1.07,-25.,(.04,.69),112,6600,.8)
cue('opening','Axle free',machine,(5.51,6.38),5.684,13.01,.82,-26.3,(.1,-.32),194,8900,.53)
cue('opening','Travel',machine,(7.58,8.6),7.924,13.53,.73,-26.7,.2,105,3200,.85,True)
cue('opening','Stop',steel,(2.455,2.705),2.56,13.988,.66,-31.,-.17,195,7150,.74)
# Disc on hub, fork, axle, tank, headlamp and closing shroud.
cue('closing','Dolly',machine,(3.776,5.18),4.205,16.04,.91,-24.6,(-.35,.12),89,6600,.6)
cue('closing','Rotor on shaft',steel,(.302,.95),.678,16.4,.82,-30.3,(.22,.02),320,7200,.56)
cue('closing','Rotor seat',steel,(.91,1.81),.99,16.75,.665,-24.2,.025,210,10200,1.04)
cue('closing','Hub',machine,(.035,.46),.127,16.747,1.5,-24.6,.02,73,3100,.52)
cue('closing','Wheel in',machine,(3.81,4.96),4.167,17.56,.799,-25.,(.27,-.065),102,5900,.44,True)
cue('closing','Fork clamp',machine,(7.605,8.61),7.888,17.991,1.32,-20.4,-.15,58,8000,.52)
cue('closing','Front axle',steel,(2.444,2.72),2.652,18.,.68,-25.7,-.23,181,5400,.48)
cue('closing','Rear wheel',machine,(5.46,5.836),5.692,18.504,.76,-25.1,.27,125,8400,.54)
cue('closing','Tank glide',machine,(3.737,5.034),4.229,18.79,1.4,-26.9,(.15,-.1),111,7200,.56)
cue('closing','Tank seat',machine,(.05,.666),.123,19.00,1.39,-22.7,.07,65,4100,.48)
cue('closing','Trim',machine,(5.855,6.33),5.986,19.323,1.08,-27,.275,175,7600,.63)
cue('closing','Lens',dash,(4.115,4.421),4.204,19.491,.78,-25.7,-.29,160,8200,.71,mono=0)
cue('closing','Last panels',machine,(3.88,4.87),4.211,19.713,1.17,-24.,(.25,-.06),125,6300,.52,True)
cue('closing','Lock',machine,(7.549,8.54),7.889,19.875,1.06,-18.6,.01,45,9300,.7)
cue('closing','Catch',steel,(2.572,2.994),2.743,19.88,.485,-26.8,-.1,175,4600,.49)
# A single throttle opening and release from one continuous engine take.
# Crossfade only two matching idle passages, keeping the starter, catch and overrun intact.
cue('engine','Starter motor',moto,(.05,.32),.151,20.048,.754,-24.6,.015,330,7800,.42)
v=filt(moto,44,11500)
v+=.68*filt(v,865,10350)
v=gain(v,[(.26,-17),(.322,3),(.35,9.0),(.56,11.),(.87,11.1),(1.46,10.7),(1.61,8.9),
          (1.83,4.5),(2.02,2.7),(2.26,2.85),(2.43,3.35),(2.65,3.7),(2.94,3.8),(3.13,4.8),(3.31,5.8),(4.5,4)])
# Find a local phase match in the two idling passages.
n=at(.088)
left=v[at(.265):at(.982)]
def match(i):return np.corrcoef(left[-n:].mean(1),v[i:i+n].mean(1))[0,1]
join=max(range(at(1.374),at(1.448),6),key=match)
ramp=np.linspace(0,1,n)[:,None]
fade=.5-.5*np.cos(np.pi*ramp)
part=np.vstack([left[:-n],left[-n:]*(1-fade)+v[join:join+n]*fade,v[join+n:at(4.2)]])
rate=1.254
part=retime(part,rate)
part=reflect(window(part,.03,.06),.46)
k=at(20.221)-round(at(.33-.265)/rate)
part=soft(part,.46,.76)
layers['engine'][k:]+=part[:N-k]
notes.append(['engine','Ignition',20.221,486.3,round(float(db(power(part))),1)])
notes.append(['engine','Rev crest',round((k+(len(left)-n+at(2.134)-join)/rate)/S,3)])
# Smooth sub-beat music rides, with enough space for the release and engine transients.
rides=[(0,-.55),(.411,-.55),(.482,-1.9),(.63,-1.7),(.91,-.5),(2.32,-.5),(2.5,-1.0),(2.94,-1.1),
(3.42,-.5),(11.73,-.5),(11.99,-3.4),(12.36,-3.25),(12.72,-2.35),(13.06,-2.25),(13.7,-1.55),
(14.18,-.5),(15.78,-.5),(16.02,-2.3),(16.42,-2.4),(16.725,-3.6),(16.89,-3.15),(17.26,-1.25),
(17.67,-1.6),(17.96,-3.15),(18.13,-2.9),(18.4,-2),(18.52,-2.85),(18.77,-2.2),(19,-3.05),
(19.24,-2.0),(19.53,-2.5),(19.72,-2.1),(19.86,-4.25),(20.01,-3.0),(20.17,-5.3),(20.57,-5.45),(20.86,-1.4),(22.5,0)]
layers['music']=gain(tape,rides)
for key in layers:layers[key]=window(layers[key],0,.43 if key=='engine' else .16)
# Stereo linked gain reduction. The same envelope is printed to the editable tracks.
from scipy.ndimage import maximum_filter1d,gaussian_filter1d
summed=sum(layers.values())
peak=maximum_filter1d(np.max(abs(summed),axis=1),size=at(.022))
red=gaussian_filter1d(np.minimum(1.,lin(-2.2)/np.maximum(peak[::48],1e-5)),2.)
ride=np.interp(np.arange(N)/48.,np.arange(len(red)),red)
for name,a in layers.items():
    a*=ride[:,None]
    write(name,a)
    print(name, 'peak',round(float(db(abs(a).max())),2),'50ms',round(float(db(power(a))),2))
master=sum(layers.values())
write('master',master)
(out/'mix.json').write_text(json.dumps(dict(cues=notes,music_db=rides,limiter_db=float(db(ride.min())),peak_db=float(db(abs(master).max()))),indent=2))
print('master peak',round(float(db(abs(master).max())),3),'limited by',round(float(db(ride.min())),3),'rev',notes[-1])
