"""IMG 65 cockpit trim, folding mirrors and passenger strap. Distances in mm."""
from surfaces_r72 import *
from mathutils.bvhtree import BVHTree
from livery_r72 import cubic

def strap():
    # Trace the evaluated cushion at a fan of directions across its curved
    # crown. The return tucks into the lower side on each end.
    ob=O['Seat_Pillion'];tree=BVHTree.FromObject(ob,bpy.context.evaluated_depsgraph_get())
    inv=ob.matrix_world.inverted()
    band=alloy('Belt',(.019,.021,.026),.0,.548,.12,(410,.32,.000125))
    stitch=alloy('BeltSeam',(.066,.065,.064),.0,.645,.02)
    sec=vec([[-14.2,.93],[-14.7,1.7],[-14.67,3.2],[-14.21,3.87],[-13.11,4.21],
             [-11.7,4.13],[-11.2,3.81],[-10.6,4.07],[-6,4.22],[0,4.27],[6,4.22],[10.6,4.07],
             [11.2,3.81],[11.7,4.13],[13.11,4.21],[14.21,3.87],[14.67,3.2],[14.7,1.7],[14.2,.93],
             [11,.65],[6,.64],[0,.63],[-6,.64],[-11,.65]])
    rows=[]
    for t in np.linspace(-1.825,1.825,127):
        row=[]
        ray=unit([math.sin(t),0,.365*math.cos(t)])
        for a,h in sec:
            y=-588+a;center=vec([0,y,927-.284*a])
            o=inv@Vector((center+ray*211)*.001)
            p,n,j,d=tree.ray_cast(o,inv.to_3x3()@Vector(-ray),.205)
            assert p is not None,(t,a)
            normal=unit(vec(ob.matrix_world.to_3x3()@n))
            if normal@ray<0:normal=-normal
            row.append(vec(ob.matrix_world@p)*1000+normal*h)
        rows.append(row)
    data=vec(rows)
    for _ in range(3):
        data[1:-1]=.25*data[:-2]+.5*data[1:-1]+.25*data[2:]
    loft('R72_PassengerBelt',band,data)
    for i,lab in [(6,'L'),(12,'R')]:
        sweep('R72_BeltStitch_'+lab,stitch,data[:,i],.395,10)

def mirrors():
    outer=coat('Moulding');lip=coat('Polymer');base=coat('Powder');steel=coat('Cast')
    # Asymmetric glass with the broad crown at the outboard tip, nearly
    # horizontal lower edge and a swept-back, narrow inboard heel.
    profile=cubic([(-76,-23),(-75,-12,-56,5,-37,19),(-22,30,-6,36,20,40),
            (42,43,74,46,82,37),(88,29,82,19,74,7),(64,-7,46,-32,33,-36),
            (24,-41,9,-41,-18,-40),(-40,-39,-63,-38,-70,-34),(-75,-32,-76,-28,-76,-23)])[:-1]
    for e,lab in [(-1,'L'),(1,'R')]:
        suf='_'+lab
        c=vec([e*345,607,1078]);w=unit([-.31*e,-1,.153])
        u=unit([e,-.31,.033]);u=unit(u-w*(u@w));v=unit(np.cross(u,w))
        if v[2]<0:v=-v
        def ring(sx,sy,d,drift=0,h=0):
            return c+np.outer(profile[:,0]*sx+drift,u)+np.outer(profile[:,1]*sy+h,v)+d*w
        loft('Mirror'+suf,[outer,lip,base],
            [ring(.089,.082,-44.7,1,-3.6),ring(.27,.25,-43.8,1,-3),
             ring(.50,.46,-40.1,1,-1.9),ring(.715,.67,-34.2,0,-1.6),
             ring(.87,.83,-26.3,0,-1.1),ring(.955,.94,-17),ring(.997,.998,-8.9),
             ring(1,1,-6.2),ring(.998,.997,-5.5),ring(.991,.992,-5.14),
             ring(.997,.994,-4.65),ring(.995,.994,-2.3),ring(.981,.967,.71),
             ring(.968,.939,1.66),ring(.946,.907,1.75),ring(.925,.875,.39),
             ring(.923,.872,-2.44),ring(.90,.865,-3.46),ring(.838,.79,-5.)],
            inks={7:2,8:1,9:1,10:2,11:2,12:2,13:1,14:1,15:1,16:1,17:1,-1:1})
        mirror=O['Mirror_Glass'+suf].data.materials[0]
        def optic(s):
            row=ring(.922*s,.874*s,.10)
            return row-np.outer(np.sum((row-c)**2,axis=1)*.000096,w)
        glass=loft('Mirror_Glass'+suf,mirror,[ring(.929,.88,-3.21),ring(.93,.882,-1.6)]+
               [optic(s) for s in (1.,.993,.976,.84,.69,.54,.39,.24,.09,.026)])
        # Isolate the face normals from the narrow edge of the glass.
        for f in glass.data.polygons:
            if f.index<2*len(profile):f.use_smooth=False
        # Flattened bent stalk and separate rubber bellows at the joint.
        toe=c-u*66-v*17.4-w*13.65
        anchor=vec([e*129,579.4 if e>0 else 575.8,964.])
        knots=[anchor,anchor+vec([e*14,-.6,6]),vec([e*163,581,983]),vec([e*211,588,1019]),
               toe+vec([-22*e,-6,-13]),toe+vec([2*e,0,0])]
        path=vec(run_curve(knots,6));sec=[]
        for j,(p,d) in enumerate(zip(path,np.gradient(path,axis=0))):
            f=j/(len(path)-1);a=unit(np.cross(d,Y));b=unit(np.cross(d,a))
            H=np.interp(f,[0,.14,.36,.69,.85,1],[9.2,9.68,6.64,5.46,6.48,9.68])
            B=np.interp(f,[0,.14,.35,.76,1],[10.6,10.,6.3,5.61,8.38])
            q=rect(2*H,2*B,min(H,B)*.79)
            sec.append(p+np.outer(q[:,0],a)+np.outer(q[:,1],b))
        loft('Mirror_Stem'+suf,base,sec)
        axis=unit(toe-path[-6])
        turned('Mirror_InternalBallSeat'+suf,[lip,outer],toe,axis,[(-24,8.8),(-20,9.46),(-11,12.5),
             (-7,13.58),(-5.8,13.58),(-4.9,12.47),(-4,12.81),(0,13.1),(6,12.01),(11,9.13)],48,inks={0:1,1:1,2:1,3:1})
        turned('R72_MirrorGaiter'+suf,[lip,steel],anchor,unit(knots[1]-anchor),
            [(-6,9),(-3,12.4),(4,13.3),(7,13.23),(7.85,12.23),(9,12.63),(14,12),(19,10.33)],36,inks={3:1})

def cap():
    C=vec([0,140,977]);u=X;v=unit([0,.9905,-.1376]);w=np.cross(u,v)
    black=coat('Polymer');satin=coat('Steel');zinc=coat('Zinc');dark=coat('Powder')
    # The outside seating land and the live gasket recess stay matched.
    turned('FuelCap',[satin,zinc,dark],C,w,[(-2,40),(-2,57),(1.35,57),(1.97,56.51),
        (2.51,55.51),(2.54,42.9),(2.3,41.27),(1.42,40.05),(.9,40)],144,loop=True,inks={1:2,2:1,5:1,6:2})
    turned('FuelCap_Core',[dark,black],C,w,[(-5,39.5),(.62,39.5),(1.62,38.59),
          (1.95,37.13),(1.39,36.5),(1.2,35.5),(1.2,33.6),(1.45,33.31),(1.55,32.6)],128,inks={0:1,4:1,5:1,6:1})
    plate=border([(-13,-15),(-13,-4),(-25,.47),(-26,9),(-22,14),(-12,16),
          (12,16),(22,14),(26,9),(25,.47),(13,-4),(13,-15)],3,6)
    slab('R72_FillerReveal',black,C+1.7*w,u,v,.5,plate*1.09,.16)
    slab('FuelCap_LockCover',dark,C+2.62*w,u,v,1.83,plate,.64)
    box('R72_CapPull',black,C+25*v+2.16*w,u,v,25,17.8,1.78,2.2,.56)
    box('R72_CapHingeFoot',black,C-22.9*v+2.1*w,u,v,27,17.2,2.74,2.4,.56)
    turned('FuelCap_Hinge',[dark,black],C-v*15.12+3.06*w,u,[(-14.13,1.74),(-13,2.62),
        (-10,2.62),(-9.63,2.42),(-9,2.62),(9,2.62),(9.63,2.42),(10,2.62),(13,2.62),(14.13,1.74)],32,inks={2:1,5:1})
    for j in range(5):
        t=j*math.tau/5
        a=C+(u*math.sin(t)+v*math.cos(t))*47.7
        turned('FuelCap_Bolt_'+str(j),[satin,dark,zinc],a,w,[(1.6,5.34),(2.58,5.34),(2.7,4.65),
           (2.61,4.4),(3.41,4.2),(3.78,3.73),(3.82,2.39),(3.6,2.16)],40,inks={0:1,1:1,3:2,4:2,6:1})
        tube('R72_TankHex'+str(j),black,a+w*3.54,a+w*3.83,2.17,.025,6)

def switches():
    rubber=coat('Polymer');case=coat('Moulding');rocker=coat('Powder');low=coat('WheelWell')
    red=alloy('Stop',(.67,.004,.010),.058,.275,.23)
    ink=alloy('KeyLegend',(.68,.71,.686),.02,.36)
    for e,lab in [(-1,'L'),(1,'R')]:
        suf='_'+lab
        axis=unit([e*.922,-.385,-.04])
        c=vec([e*199,392.6,924])
        z=unit(Z-axis*(Z@axis));rear=unit(np.cross(axis,z))*e
        # Two die halves with the joint at the handlebar centreline.
        def radial(t):
            return z*math.cos(t)+rear*math.sin(t)
        def point(a,t,h):return c+a*axis+radial(t)*h
        def axes(t):return axis*e,z*math.sin(t)-rear*math.cos(t)
        base='SwitchHousing'+suf
        turned(base,[case,rubber,rocker],c,axis,
            [(-22,13),(-22,24),(-21,26),(-18.5,28),(-15,29.25),
             (12,29.25),(15.9,28.3),(17.1,26.9),(17.6,22.35),(18.86,21.5),(19,13)],64,loop=True,
            inks={0:1,1:1,6:2,7:1,8:1})
        for j,a in enumerate([-17.2,14.7]):
            turned('R72_KeySeam'+lab+str(j),rubber,c,axis,[(a-.64,28.32),(a-.44,29.23),
                    (a+.44,29.23),(a+.64,28.32)],56,loop=True)
        def pad(n,m,a,t,h,width,length,depth,corner=.95,roll=.34):
            return box(n,m,point(a,t,h),*axes(t),width,length,depth,corner,roll)
        def pivot(n,m,a,t,shift,L,B):
            sec=[]
            for d,r,width in [(-.5,0,.82),(-.46,4.4,.93),(-.4,6.1,.99),(-.33,6.6,1.),
                    (-.18,4.58,1.),(.02,3.,1.),(.22,2.6,1.),(.38,3,.97),(.48,2.4,.93),(.50,0,.86)]:
                tt=t+d*L/30
                q=rect(B*width,5.41,1.69)
                sec.append(point(a,tt,30.85+r+shift)+np.outer(q[:,0],axis)+np.outer(q[:,1],radial(tt)))
            loft(n,m,sec)
        def tick(n,a,t,dx,dy):
            pad('R72_Icon'+lab+n,ink,a,t,30.38,dx,dy,.21,.09,.026)
        def glyph(n,a,t,xy,h=30.4):
            slab('R72_Legend'+lab+n,ink,point(a,t,h),*axes(t),.18,vec(xy),0)
        if e==1:
            pad('R72_StopSocket',rubber,-1,.235,27.5,24,27,8,5,1.)
            pivot('SwitchHousing_Rocker_R',red,-1,.235,1.24,25,16.5)
            pad('R72_StartWell',rubber,-2,1.65,28.3,28,17,4.3,4,1)
            pad('R72_Starter',rocker,-2,1.72,31.33,22,14.5,5.5,3.1,1.)
            pad('R72_LightBezel',rubber,-1,1.02,28.4,27,15.4,4.2,3,.75)
            pad('R72_LightSlider',rocker,-7.3,1.13,31.3,12.7,10.4,5.78,1.3,.6)
            for j in range(4):pad('R72_SliderFlute'+str(j),low,-11.4+j*2.74,1.13,34.14,.91,7.7,.95,.36,.15)
            for j in range(3):
                tick('Beam'+str(j),-6,.681+.046*j,3.8,.52)
            glyph('Light',-1,.734,[(-1.93,2),(1,1.96),(2.46,.61),(2.46,-.54),(1,-2),(-1.93,-2),
                   (-1.93,1.1),(-1.21,1.1),(-1.21,-1.31),(.7,-1.31),(1.6,-.44),(1.6,.41),(.7,1.22),(-1.93,1.22)])
            # OFF legend in outline strokes on the switch bezel.
            from driver_r71 import mark
            from driver_r71 import glyphs
            glyphs['F']=[(0,0),(2,0),(2,4),(6,4),(6,6),(2,6),(2,8),(7,8),(7,10),(0,10)]
            mark('R72_Off','OFF',point(8.0,.747,30.36),*axes(.747),8.35,2.91,ink)
        else:
            pad('R72_PassWell',rubber,2,.055,27.46,23.6,24.5,7.1,3.7,.95)
            pivot('SwitchHousing_Rocker_L',low,2,.077,.57,22,17.45)
            pad('R72_Hazard',red,-15,.232,28.15,8,13.78,6.35,1.94,.61)
            pad('R72_TurnBezel',case,-1,.965,27.3,33,24,6.13,4.5,1.2)
            pad('R72_TurnSlot',rubber,-1,1.103,30.3,26.7,8.45,2.15,3,.38)
            pad('R72_TurnKnob',rocker,-1,1.114,34.4,14.6,11.4,9.47,2.1,.89)
            for j in range(3):pad('R72_TurnKnurl'+str(j),low,-1,1.114+(j-1)*.059,38.97,11.84,.97,1.,.34,.25)
            pad('R72_HornBase',rubber,-1,1.786,28.7,27.4,15,4.8,3.15,.7)
            pad('R72_Horn',rocker,-1,1.822,32.9,23.45,14.26,6.95,2.64,1.12)
            glyph('Horn',-1,1.82,[(-4,-1),(-2,-1),(1,-3),(1,3),(-2,1),(-4,1)],36.51)
            for j in [-1,1]:
                glyph('Arrow'+str(j),-1-6.1*j,.754,[(j*x,y) for x,y in [(-3.84,.58),(.1,.58),(.1,2.14),
                    (3.94,0),(.1,-2.14),(.1,-.58),(-3.84,-.58)]],30.49)
            for j in range(3):tick('Passing'+str(j),-.6,.47+.043*j,4.15,.54)
