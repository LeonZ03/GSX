"""Tail, two-line enamel plate, silencer end and side-stand return. IMG 57/59/69."""
from detail_tools_r70 import *

def plate():
    # Top edge vertical distance and rake estimated from 57, 59 and 70.
    angle=math.radians(20)
    u=X;v=Y*math.sin(angle)+Z*math.cos(angle);w=unit(np.cross(u,v))
    c=vec([0,-1042,706])
    box('LicensePlate',['Back','Enamel'],c,u,v,220,140,2.55,6.4,.43,{-1:1,0:1})
    outer=rect(216,136,5,8);inner=rect(211.3,131.3,3.2,8)
    def rim(section,d):
        return c+np.outer(section[:,0],u)+np.outer(section[:,1],v)+d*w
    loft('R70_PlatePinstripe','Ink',[rim(outer,1.1),rim(outer,1.83),rim(inner,1.83),rim(inner,1.1)],.105,False,True)
    # The public part carries no raised registration marks.
    # A tapered black reinforcement with its own lower nibs on the underside.
    slab('R70_PlateBacking','Textured',c-w*3.35,u,v,4.8,border([(-93,69),(93,69),(89,37),(61,23),(36,-20),(31,-43),(-31,-43),(-36,-20),(-61,23),(-89,37)],7),.8)
    box('LicensePlate_Crossmember','Back',c+v*54-w*10,u,v,187,25,10,5,1.1)
    for s,lab in [(-1,'L'),(1,'R')]:
        pc=c+u*(s*84)+v*56.8
        turned('LicensePlate_Bolt_'+lab+'_0','Zinc',pc,w,[(-16.4,3.35),(1.1,3.35),(1.34,9.8),(3.4,9.8),(4,8.8),(5.5,8.5),(6.35,7.9),(6.8,6.6),(7.1,3.9)],48)
        turned('R70_PlateWasher_'+lab,'Satin',pc,w,[(2,9.7),(2.5,10.3),(3.6,10.3),(4.18,9.4),(4.13,8.65),(2,8.65)],48,True)
        turned('LicensePlate_Bolt_'+lab+'_1','Zinc',pc,w,[(-19.5,5.85),(-14.8,5.85)],6,bevel=.23)
    # Moulded carrier. Wide, shaded root narrows at the arch below the
    # tail light, flares around the indicator mounts then drops to the plate.
    rows=[]
    for y,z,a,b in [(-806,892,55,10),(-821,886,62,16),(-846,875,66,20),
                     (-875,864,68,24),(-903,855,73,27),(-923,849,81,30),
                     (-947,841,75,31),(-965,833,65,30),(-982,823,55,28),
                     (-994,812,46,26),(-1002,795,36,25),(-1007,779,33,20),(-1009,763,31,16)]:
        section=[(-.98,.23),(-.82,.68),(-.56,.93),(-.44,1),(.44,1),(.56,.93),(.82,.68),(.98,.23),(.96,-.2),(.76,-.67),(.54,-1),(-.54,-1),(-.76,-.67),(-.96,-.2)]
        rows.append([(x*a,y,z+zz*b) for x,zz in section])
    loft('LicensePlate_Carrier','Textured',rows,1.35,False)
    box('LicensePlate_LampHousing','Anodized',(0,-1009,812),X,Z,105,47,40,10,2.3)
    box('LicensePlate_LampLens','ClearLens',(0,-1012,788),X,Y,74,21,5.8,5.25,.75)
    box('LicensePlate_ReflectorBridge','Socket',(0,-1029.4,813),X,Z,96,38,8,5.5,1)
    box('Reflector_Rear_Housing','Textured',(0,-1034.6,813),X,Z,91,33,8,4.7,.8)
    box('Reflector_Rear','RearRed',(0,-1039.3,813),X,Z,83,26,4.4,2.8,.83)
    box('LicensePlate_IndicatorBridge','Textured',(0,-929,857),X,Z,166,27,28,5.8,1.3)
    for s,lab in [(-1,'L'),(1,'R')]:
        axis=X*s
        c0=vec([0,-929,857])
        turned('Indicator_Rear_Bridge_'+lab,'Grip',c0,axis,[(72,11.6),(81,12.8),(85,11.4),(94,10),(97,8)],32)
        turned('Indicator_Rear_Stem_'+lab,'Onyx',c0,axis,[(95,8),(100,8.6),(112,8.9),(117,12),(126,12.5)],32)
        for glass in (False,True):
            rings=[]
            for d,f in ([(1.2,.97),(0,1),(-4,.97),(-8,.84),(-10.7,.56),(-12,.19)] if glass else
                        [(20,.18),(18,.46),(12,.8),(7,.94),(1,1),(0,.99)]):
                ring=[]
                for t in np.arange(48)*math.tau/48:
                    X0=36.8*f*math.cos(t);height=17.2*(1-.17*math.cos(t))*f*math.sin(t)
                    ring.append(((149+X0)*s,-935+d+.045*X0+.004*X0**2,857+height+X0*.053))
                rings.append(ring)
            if glass:loft('Indicator_Rear_Lens_'+lab,MA['COL_R69_Indicator_'+lab] if MA.get('COL_R69_Indicator_'+lab) else 'ClearLens',rings)
            else:loft('Indicator_Rear_Housing_'+lab,['Textured','Satin'],rings,inks={-1:1})
        turned('Indicator_Rear_Bulb_'+lab,'Tangerine',(146*s,-935,857),-Y,[(-1.2,5),(1.3,8.7),(4.5,8.7),(7.5,6.2),(8.6,3)])

def exhaust():
    # The can has a swept rounded-triangle cap with an inward-facing lip.
    # Its bore is recessed within a separate dark annulus, not a raised tube.
    axis=unit([9,-479,218])
    v=unit(np.cross(axis,X));u=unit(np.cross(v,axis))
    c=vec([251,-819,496]);m=O['Exhaust_Muffler']
    base=vec([p.co[:] for p in m.data.vertices]).reshape(-1,64,3)*1000
    # Retain the pipe end and the shield mounting stations. Draw in the
    # final two sections underneath the pressed cap.
    assert len(base)==25
    def polar(r,h,tri,dy=0):
        t=np.arange(64)*math.tau/64;f=1+tri*(np.sin(3*t)-.148*np.cos(6*t))
        return np.outer(r*f*np.cos(t),u)+np.outer(h*f*np.sin(t)+dy,v)
    rows=list(base[:-2])
    rows.extend([c-axis*26+polar(55,65,.08),c-axis*22+polar(53,64,.10)])
    loft('Exhaust_Muffler','Graphite',rows,.52)
    # Centre plane extrusion through rear, rolled lip, dished seat and
    # mounting flange. A flat annular shoulder defines the depth of the dish.
    centre=c+v*4
    rings=[]
    for d,a,b,tri,off in [(-31,57,68,.083,-4),(-27,59.2,69.5,.099,-3.4),
                           (-19,58.5,68.5,.11,-2.8),(-10,57,66,.125,-1.5),
                           (8,52.4,61.2,.139,-.6),(14.2,50.5,59.4,.149,0),
                           (16.1,48.4,57.4,.149,0),(16.6,44,53,.148,.5),
                           (15.7,41,50,.152,1),(13.5,39,48,.153,1.5),
                           (5,35.2,43.4,.147,1.8),(-3,31.9,39.4,.143,2.4),
                           (-6,30,37.4,.14,2.7),(-7.1,28.5,36,.13,3.2),
                           (-7.1,21,21,0,9),(-10,20.25,20.25,0,9),
                           (-25,20.25,20.25,0,9),(-30,25,25,0,9)]:
        rings.append(centre+d*axis+polar(a,b,tri,off))
    loft('Exhaust_EndCap',['WarmAlloy','Satin','Bowl','Anodized'],rings,loop=True,inks={0:3,1:3,2:1,6:1,7:1,8:1,10:2,11:2,12:2,13:2,14:2,15:3,16:3,17:3})
    q=centre+v*9
    turned('Exhaust_Outlet','Socket',q,axis,[(-24,20.6),(-6.5,20.6),(-6.1,17.5),(-21,16),(-21,1),(-24,1)],64,True)
    turned('Exhaust_Outlet_Lip','Onyx',q,axis,[(-8,20.5),(-6.5,21.4),(-3.8,21.2),(-3.1,20.2),(-3.1,18.3),(-4.1,16.9),(-7.9,17.2)],64,True)
    bolt('R70_RecessScrew',centre-7.28*axis-21.0*v,axis,6.65,'Bowl')

def stand():
    # Compact tension spring on the forward side of the stand, with two
    # extended wire tails ending at the retaining pins.
    a=vec([-178,23,220]);b=vec([-217,28,108])
    slab('R70_StandAnchor','Graphite',vec([-160,0,0]),Y,Z,6.1,border([(1,248),(12,252),(29,226),(28,218),(23,215),(17,217),(7,237)],3),.6)
    for lab,q,root in [('Upper',a,[-160,23,220]),('Lower',b,[-196,8,108])]:
        k='SideStand_SpringHook_'+lab
        tube(k,'Graphite',root,q+X*5.1,3.45,.42)
        turned('R70_StandPin_'+lab,'Zinc',q,X,[(-4.1,4.65),(-2.6,4.65),(-2.1,3.99),(3.2,3.99),(3.8,4.4),(6,4.4)],32)
    w=unit(b-a);u=unit(np.cross(w,X));v=unit(np.cross(w,u))
    # Helix has a close pitch and longer straight hooks on either side.
    length=np.linalg.norm(b-a);r=6.95;turns=10;pitch=3.28
    start=25;end=start+pitch*turns
    path=[a+5.15*(u*math.cos(t)+w*math.sin(t)) for t in np.linspace(-math.pi*1.13,0,35)]
    path+=run_curve([a+u*5.15,a+u*5.15+w*7,a+u*5.9+w*14-v*5,a+u*6.55+w*(start-2.0)-v*4,a+u*6.95+w*(start-.34)-v*1.8],6)[1:]
    path.extend(a+w*(start+i*pitch)+r*(u*math.cos(math.tau*i)+v*math.sin(math.tau*i)) for i in np.linspace(0,turns,turns*36+1))
    path+=run_curve([a+w*(end+.34)+r*u+1.8*v,a+w*(end+2)+6.55*u+4*v,a+w*(end+8)+5.9*u+5*v,a+w*(end+17)+5.15*u,b-w*7+u*5.15,b+u*5.15],7)
    path.extend(b+5.15*(u*math.cos(t)+w*math.sin(t)) for t in np.linspace(0,math.pi*1.13,35)[1:])
    # The original polyline is retained as an editable history reference.
    retire('SideStand_Spring')
    sweep('R70_StandReturnSpring','Zinc',path,1.24,12)
