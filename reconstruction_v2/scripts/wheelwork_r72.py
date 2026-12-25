"""Perforated petal brakes and 116-link final drive. In mm.
Pins, wheel axes, disc planes and rear axle setting inherited from r71."""
from surfaces_r72 import *
from tail_and_hardware_r70 import _relief
T=math.tau

def polar(a,r):return np.column_stack([np.cos(a)*r,np.sin(a)*r])
def circle(c,r,n=40):return vec(c)+polar(np.arange(n)*T/n,r)
def wheelpoint(a,r):return vec([0,r*math.cos(a),r*math.sin(a)])
def ring(n,m,c,r1,r2,x1,x2,seg=100):
    turned(n,m,c,X,[(x1,r1),(x2,r1),(x2,r2),(x1,r2)],seg,loop=True)
def discs():
    oxid=coat('Parker');cast=coat('Cast');bright=coat('Zinc');steel=coat('Steel')
    for name,x,y,z,sign,R,inner in [('Front',-65,715,303.9,-1,145,109),('Rear',83,-715,313.9,1,120,87)]:
        c=vec([x,y,z]);u=X*sign
        # Shallow scallops on the periphery. The perforations are real
        # through-holes, in three staggered tracks across the braking band.
        angles=np.arange(360)*T/360
        outer=polar(angles,R-4.75*(.5+.5*np.cos(10*angles))**1.78)
        innerpath=polar(angles,inner+1.8*np.cos(10*angles+.48))
        loops=[outer,innerpath]
        for i in range(20):
            phase=T*(i+.25)/20
            for j in range(3):
                a=phase+.049*(j-1)
                rad=inner+7.6+(R-inner-17)*j*.5
                loops.append(circle([rad*math.cos(a),rad*math.sin(a)],3.36 if name=='Front' else 3.08,16))
        disc=_relief('BrakeDisc_'+name,steel,c-2*X,Y,Z,loops,4.,0)
        disc['piercings']=len(loops)-2
        # Continuous inner spider and two inclined webs at each lug.
        core='RotorCarrier_'+name
        t=R/145
        turned(core,[cast,oxid],c,X,[(-2.,18.5),(-2.,38),(-1.84,41),(1.84,41),(2.,38),(2.,18.5)],
               96,loop=True,inks={1:1,2:1,3:1})
        # Deep wheel-side boss closes the gap to the wheel hub.
        turned('R72_'+name+'DriveBell',cast,c,-u,
               [(1,18),(1,34),(4,37),(7,37),(8.4,33),(13,31),(abs(x)-(31.8 if sign<0 else 41.6),31),
                (abs(x)-(31.8 if sign<0 else 41.6),18)],80,loop=True)
        a=np.arange(320)*T/320
        rr=inner+1.8*np.cos(10*a+.48)
        _relief('R72_'+name+'Web',cast,c-1.73*X,Y,Z,[polar(a,rr+.48),polar(a,rr-9-1.2*np.cos(a*10))],3.46,.16)
        for j in range(5):
            angle=math.pi*.5+T*j/5
            rad=wheelpoint(angle,1);tv=wheelpoint(angle+math.pi/2,1)
            # Swept twin-web yokes leave a separate, rounded triangular window.
            h=inner-4.;k=0.84 if sign>0 else 1
            edge=[(-13,31),(-17,42),(-18,53*k+3),(-41*k,h-11*k),(-34*k,h-4*k),
                  (-14*k,h-6*k),(0,h+2.6),(14*k,h-6*k),(34*k,h-4*k),(41*k,h-11*k),
                  (19*k,h-39*k),(14,42),(13,31)]
            cut=[(-7*k,h-20*k),(0,h-37*k),(9*k,h-28*k),(18*k,h-15*k),(-9*k,h-15*k)]
            yz=[np.outer(f[:,0],tv[1:])+np.outer(f[:,1],rad[1:]) for f in (border(edge,4,5),border(cut,3.8,4))]
            _relief(core+'_Arm_'+str(j),cast,c-X*1.75,Y,Z,yz,3.5,0)
            # Hub pins are retained in the dark carrier. Each has a stepped
            # collar and an internally recessed socket on the wheel exterior.
            seat=c+rad*46.
            turned(core+'_Bolt_'+str(j),[oxid,bright],seat,u,
                 [(-2,4.6),(1.51,5.5),(1.88,7.3),(3.2,7.3),(3.63,6.1),(5.5,5.65),(5.9,5.06)],32,inks={3:1,4:1,5:1,-1:1})
            tube('R72_'+name+'Allen'+str(j),coat('Polymer'),seat+5.83*u,seat+6.03*u,2.76,.038,6)
            for idx,ofs in enumerate([-.40,.14]):
                hub=c+wheelpoint(angle+ofs,inner-4.1)
                turned('R72_'+name+'Bobbin'+str(2*j+idx),[oxid,steel],hub,u,
                    [(-2.17,2.65),(-2.17,5.7),(-1.85,6.1),(1.87,6.1),(2.36,6.04),(2.68,5.18),
                     (2.67,3.57),(2.45,3.2),(2.31,2.65)],32,loop=True,inks={4:1,5:1,6:1})
    return

def drive():
    steel=coat('Burnish');inner=coat('Parker');alloy=coat('Zinc');black=coat('Cast')
    pins=vec([O[f'Chain_Pin_{i:03d}'].matrix_world.translation for i in range(116)])*1000
    for pos,count,k,y,z in [('Rear',46,0,-715,313.9),('Front',14,58,-39.55,370)]:
        centre=vec([-101,y,z]);u=pins[k]-centre
        radius=np.linalg.norm(u[1:]);phase=math.atan2(u[2],u[1]);pitch=T/count
        a=[];r=[]
        # Index the roller pockets to the actual chain. A root arc follows
        # each roller. The crest is eased into tangents on either side.
        for j in range(count):
            for f,h in [(-.5,2.72),(-.425,2.52),(-.37,1.25),(-.341,-.61),(-.316,-2.11),
                  (-.274,-3.55),(-.206,-4.58),(-.12,-5.29),(0,-5.64),(.12,-5.29),(.206,-4.58),
                  (.274,-3.55),(.316,-2.11),(.341,-.61),(.37,1.25),(.425,2.52)]:
                a.append(phase+pitch*(j+f));r.append(radius+h)
        loops=[polar(np.array(a),np.array(r)),circle([0,0],36.6 if pos=='Rear' else 11.25,96)]
        if pos=='Rear':
            for j in range(5):
                t=math.pi/2+j*T/5
                # The old windows were centred on the fasteners.
                # Offset by half a station and retain a solid boss at 57mm.
                c=centre+wheelpoint(t,57.0)
                loops+=[circle(c[1:]-centre[1:],4.75,24)]
                rot=t+T/10
                rad=wheelpoint(rot,1);side=wheelpoint(rot+math.pi/2,1)
                path=border([(-19,67),(-13,56),(9,54),(17,58),(25,82),(18,93),
                    (-19,93),(-26,83)],9.,6)
                loops.append(np.outer(path[:,0],side[1:])+np.outer(path[:,1],rad[1:]))
                turned('Sprocket_Bolt_'+str(j),[alloy,inner],c,-X,
                       [(-2.8,4.25),(2.41,4.25),(2.45,9.75),(4.5,9.75),(4.72,8.45)],40,inks={1:1,2:1,3:1})
                tube('R72_CrownNut'+str(j),alloy,c-X*4.4,c-X*9.1,7.21,.47,6)
                turned('R72_CrownPin'+str(j),inner,c,-X,[(8.89,3.84),(9.71,3.84),(10,3.28)],28)
            ring('R72_SprocketBead',inner,centre,40.9,44.4,-3.06,-2.51)
            ring('R72_SprocketMachinedLand',alloy,centre,102.25,103.1,-2.69,-2.48,144)
            # A backing flange reaches each of the five studs.
            turned('R72_DriveCushion',black,centre,X,[(2.5,36),(2.5,63),(6.25,63),
                    (9,60),(11,48),(18,42),(18,36)],84,loop=True)
        chainwheel=_relief('Sprocket_'+pos,steel,centre-X*2.6,Y,Z,loops,5.2,0)
        chainwheel['teeth']=count
    for j,c in enumerate(pins):
        k=f'{j:03d}';d=pins[(j+1)%len(pins)]-c;pitch=np.linalg.norm(d);axis=unit(d)
        normal=np.cross(X,axis);t=pitch*.5
        # Individual dogbone side plates with circular punched bearing eyes.
        upper=vec([(t+6.53*math.cos(a),6.53*math.sin(a)) for a in np.linspace(0,2.04,15)])
        upper=np.vstack([upper,[(2.37,4.79),(1.28,4.55),(0,4.46)]])
        upper=np.concatenate([upper,upper[-2::-1]*[-1,1]])
        contour=np.concatenate([upper,upper[-2:0:-1]*[1,-1]])
        paths=[contour,circle([-t,0],2.49,16),circle([t,0],2.49,16)]
        for e,lab in [(-1,'L'),(1,'R')]:
            x=6.26 if j%2 else 4.25
            _relief('Chain_Link_'+k+'_'+lab,steel if j%2 else inner,
                c+d*.5+X*(e*x-.92),axis,normal,paths,1.84,.125)
        turned('Chain_Roller_'+k,inner,c,X,[(-3.26,2.48),(-3.26,4.88),(-3.08,5.04),
               (3.08,5.04),(3.26,4.88),(3.26,2.48)],20,loop=True)
        turned('Chain_Pin_'+k,[alloy,inner,steel],c,X,
               [(-8.76,1.13),(-8.93,1.52),(-8.85,2.25),(-8.27,2.96),(-7.29,3.02),
                (-7.19,2.4),(7.19,2.4),(7.29,3.02),(8.27,2.96),(8.85,2.25),(8.93,1.52),(8.76,1.13)],
               16,inks={-2:1,0:2,4:2,6:2,10:2,-1:1})
    # Keep the axle, adjuster and outside face, rebating the inside of
    # the left beam for the driven sprocket and return run.
    mm(O['Swingarm_L'],lambda p:vec([min(p[0],-114.75),p[1],p[2]]))
    # A formed chain guard with a real vertical skirt on the outboard face.
    rows=[]
    for y,top,h,w in [(-844,461,9,15),(-835,469,15,18),(-787,479,29,20),(-742,482,32,20),(-673,482,34,20),
            (-570,479,33,20),(-433,474,34,20),(-381,477,36,19),(-334,479,33,19),(-298,475,24,19),(-289,471,20,18)]:
        p=border([(-w,-h),(-w,0),(-w+7,3),(w-4,3),(w,0),(w,-9),(w-3,-9),(w-3,-.7),(-w+4,-.7),(-w+4,-h)],1.15,3)
        rows.append([[-98.7+k,y,top+dz] for k,dz in p])
    loft('ChainGuard',coat('WheelWell'),rows,.46,False)
