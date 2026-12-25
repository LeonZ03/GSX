from math import sin,cos,radians
from mathutils import Vector
from bisect import bisect_right

def ramp(x,start,end):
    u=max(0,min(1,(x-start)/(end-start)))
    return u*u*(3-2*u)

def key(o,k,t,v):
    setattr(o,k,v)
    o.keyframe_insert(data_path=k,frame=t)

# Each step is a separate mechanical cue. The brake rotor seats on the
# wheel first. The locked rotor and wheel then travel together to the fork.
def rig(roots):
    plan={}
    def sync(a,b,c,d,*names):
        for name in names:
            for k in ([name+' L',name+' R'] if (name+' L') in roots else [name]):
                plan[k]=(a,b,c,d)
    sync(288,320,450,476,'Crash protection')
    sync(288,318,455,478,'Cowling','Upper trim')
    sync(290,318,453,474,'Seat fairing')
    sync(291,319,443,465,'Intake','Undertray')
    sync(291,321,447,465,'Plate carrier')
    sync(296,327,442,459,'Saddle','Passenger seat','Tail')
    sync(296,327,438,457,'Tank')
    sync(294,328,442,464,'Filler')
    sync(293,323,440,460,'Silencer')
    sync(292,321,445,466,'Heat shield')
    sync(290,323,442,462,'Mirror','Screen')
    sync(291,324,435,456,'Nose','Turn signal')
    sync(292,327,440,463,'Headlight')
    sync(292,327,445,469,'Headlight lens')
    sync(300,333,403,432,'Mudguard')
    sync(303,334,401,432,'Front wheel','Front axle','Front disc')
    sync(303,334,419,445,'Rear wheel','Rear axle','Rear disc')
    assert set(roots)==set(plan),set(roots)^set(plan)
    def delta(k,t):
        a,b,c,d=plan[k]
        p=roots[k]*(ramp(t,a,b)*(1-ramp(t,c,d)))
        if k in ('Front disc','Rear disc','Front axle','Rear axle'):
            if k=='Front disc':c,d=387,403
            if k=='Front axle':c,d=418,433
            if k=='Rear disc':c,d=406,420
            if k=='Rear axle':c,d=431,446
            p.x=roots[k].x*ramp(t,314,337)*(1-ramp(t,c,d))
        return p
    return delta

# Shape-preserving C1 splines. Nonzero endpoint velocity is intentional at cuts.
def tween(f,table):
    x=[j[0] for j in table]
    i=max(0,min(len(x)-2,bisect_right(x,f)-1))
    length=x[i+1]-x[i]
    u=(f-x[i])/length
    for y in list(zip(*table))[1:]:
        v=[(y[k+1]-y[k])/(x[k+1]-x[k]) for k in range(len(x)-1)]
        def slope(k):
            if k==0:return v[0]
            if k==len(v):return v[-1]
            return 0 if v[k]*v[k-1]<=0 else 2*v[k]*v[k-1]/(v[k]+v[k-1])
        yield y[i]+(y[i+1]-y[i])*u*u*(3-2*u)+length*u*(1-u)*((1-u)*slope(i)-u*slope(i+1))

# The back of the tank leads to the tail. From there a continuous dolly
# clears the plate and rises to the overhead presentation of the assemblies.
crane=[
    # frame, azimuth, elevation, distance, lens, aim y,z, focus compensation
    (217,133,12,1.08,81,-.754,.913,-.045),
    (235,153,10,1.37,80,-.861,.859,-.055),
    (248,171,12,1.71,76,-.934,.779,-.063),
    (255,181,13,1.875,74,-.92,.778,-.077),
    (265,199,14,2.44,68,-.71,.713,-.14),
    (279,222,14,4.07,60,-.195,.577,-.09),
    (289,233,14,4.83,57,-.017,.528,0),
    (297,239,16,5.13,55,-.01,.559,0),
    (311,251,21,5.88,52,-.012,.656,0),
    (332,262,26,6.42,50,-.012,.681,0),
    (355,273,28,6.49,50,-.012,.669,0),
    (384,291,24,6.37,50,-.012,.644,0)]
closure=[
    (433,-69,24,6.30,50,-.022,.623,0),
    (443,-66,22,6.05,51,-.065,.584,0),
    (452,-63,19,5.74,52,-.076,.536,0),
    (463,-58,14,5.08,53,-.033,.519,.018),
    (475,-53.9,10.1,4.45,54.53,.076,.553,.087),
    (481,-50.985,9.58,4.329,54.6848,.09688,.556,.1039)]

def path(j,t,f,delta):
    u=.6*t+.4*t*t*(3-2*t)
    shift=0;fs=0;focus=0
    if j==0:
        az,el,r,lens=170+11.5*u,30.5+5*u,.762-.179*u,89
        ta=(.008-.011*u,.49+.004*u,.951+.011*u)
        focus=.009*(1-u);fs=5.6
    elif j==2:
        az,el,r,lens=24+47*u,3.6+7*u,4.38+.055*u,55
        ta=(0,.094-.132*u,.49+.041*u)
    elif j==3:
        az,el,r,lens=67+27*u,11+8*u,1.22-.265*u,84
        ta=(.212,.373-.197*u,.69+.035*u);fs=4.0
    elif j==4:
        az,el,r,lens=91+31*u,66+7*u,1.28+.05*u,60
        ta=(.005,.205-.31*u,.947-.048*u);fs=6.3
    elif j==5:
        az,el,r,lens,ty,tz,focus=tween(f,crane)
        ta=(0,ty,tz);fs=8.
    elif j==6:
        dz=delta('Front disc',f)
        az,el,r,lens=-41-34*u,11-7*u,1.415+.158*u,74-4*u
        ta=(-.067+dz.x*.89,.705+dz.y,.291+dz.z+.069*u)
        focus=dz.x*.2+.01;fs=7.1
    elif j==7:
        az,el,r,lens,ty,tz,shift=tween(f,closure)
        ta=(0,ty,tz)
    else:raise ValueError(j)
    a,e=radians(az),radians(el)
    eye=Vector(ta)+r*Vector((sin(a)*cos(e),cos(a)*cos(e),sin(e)))
    return eye,Vector(ta),lens,shift,fs,r+focus
