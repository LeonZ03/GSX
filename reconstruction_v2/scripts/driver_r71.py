"""Instrument nacelle, ignition switch and upper bridge, from owner IMG 65."""
from forms_r71 import *
from tail_and_hardware_r70 import _relief

# Solid, low relief legends. Local 7 x 10 drafting cells. Keep counters open.
glyphs={
 'U':[(0,10),(2,10),(2,3),(3,2),(4,2),(5,3),(5,10),(7,10),(7,2),(5,0),(2,0),(0,2)],
 'I':[(2.5,0),(4.5,0),(4.5,10),(2.5,10)],
 'Z':[(0,10),(7,10),(7,8.17),(2.5,1.82),(7,2),(7,0),(0,0),(0,2),(4.5,8.21),(0,8)],
 'S':[(7,10),(1.6,10),(0,8.5),(0,6.3),(1.3,5),(5,3.8),(5,2),(0,2),(0,0),(5.7,0),(7,1.4),(7,4.4),(5.6,5.7),(2,6.8),(2,8),(7,8)],
 'K':[(0,10),(2,10),(2,6.2),(4.9,10),(7.3,10),(3.7,5.3),(7.4,0),(5,0),(2,4.2),(2,0),(0,0)],
 'G':[(7,8),(5,10),(1.8,10),(0,8.2),(0,1.6),(1.8,0),(5.5,0),(7,1.6),(7,5.6),(3.6,5.6),(3.6,4),(5.2,4),(5.2,2.6),(4.4,1.8),(2.8,1.8),(1.8,2.8),(1.8,7),(2.8,8),(4.2,8),(5.3,7)],
 'N':[(0,0),(1.7,0),(1.7,6.35),(5.3,0),(7,0),(7,10),(5.3,10),(5.3,3.65),(1.7,10),(0,10)],
 'T':[(0,10),(7,10),(7,8.04),(4.4,7.94),(4.4,0),(2.6,0),(2.6,7.95),(0,8.03)],
 'O':rect(7,10,2,3)+[3.5,5],
 'L':[(0,10),(2,10),(2,2),(7,2),(7,0),(0,0)],
 'E':[(0,10),(7,10),(7,8),(2,8),(2,6),(6,6),(6,4),(2,4),(2,2),(7,2),(7,0),(0,0)],
 'A':[(0,0),(2.3,10),(4.7,10),(7,0),(5.1,0),(4.65,2),(2.35,2),(1.9,0)],
 'D':[(0,0),(0,10),(4.7,10),(7,7.8),(7,2.2),(4.7,0)],
 'J':[(0,3.6),(1.8,3.6),(1.8,2.6),(2.7,1.8),(4.1,1.8),(5,2.6),(5,10),(7,10),(7,1.9),(5.1,0),(1.8,0),(0,1.9)]}
holes={'O':rect(3.5,6.5,1,3)+[3.5,5],'A':[(2.6,3.6),(3.5,7.25),(4.4,3.6)],'D':[(2,1.9),(2,8.1),(4,8.1),(5,7.1),(5,2.9),(4,1.9)]}

def mark(pre,word,c,u,v,w,h,m,slant=.0):
    for i,g in enumerate(word):
        scale=w/(len(word)*9-2)
        def path(a):
            x,y=vec(a).T
            return np.column_stack([scale*(x+9*i)-w/2+(y-5)*slant*h/10,(y-5)*h/10])
        loops=[path(glyphs[g])]
        if g in holes:loops.append(path(holes[g]))
        _relief(pre+'_'+str(i)+g,m,c,u,v,loops,.076,0)

def target(n,c,w,outer=6):
    turned(n,[A['black'],A['bead'],A['metal']],c,w,[(-2,outer),(.1,outer),(.73,.91*outer),(.8,.73*outer),(.65,.66*outer),(.95,.55*outer),(1.2,.46*outer),(1.18,.38*outer)],48,inks={2:1,3:1,4:2,5:2,6:2,-1:2})
    tube(n+'_Socket',A['shadow'],c+w*1.16,c+w*1.24,.269*outer,.016,6)

def dashboard():
    u=X;v=unit([0,.55,.835]);w=np.cross(u,v)
    c=vec([0,496.8,962.2])
    def pt(x,y,d):return c+x*u+y*v+d*w
    def shape(contour,parameters):
        return [c+np.outer(contour[:,0]*sx,u)+np.outer(contour[:,1]*sy,v)+d*w for sx,sy,d in parameters]
    # Instrument panel with two raised peaks and two lower rubber keys.
    case=border(mirror2([(0,39.6),(42,40.3),(56,46.5),(69,43),(82,36),(88,27),(89,-27),
        (85,-37),(74,-43),(60,-48),(50,-46),(40,-40.5),(0,-40)]),5,5)
    loft('Dashboard',[A['carbon'],A['black']],shape(case,[(.91,.91,-35),(.98,.985,-31),(1.025,1.04,-24),
         (1.036,1.059,-12),(1.029,1.05,-8),(1.012,1.024,-7),(.993,1,-3)]),.53,False,inks={4:1,5:1,-1:1})
    loft('Dashboard_Bezel',[A['black'],A['pearl'],A['jet']],shape(case,[(1,1,-6.4),(1.009,1.01,-2.03),
        (1,1,-.22),(.99,.99,.67),(.966,.95,1.92),(.952,.922,2.31),(.942,.90,1.1),(.936,.89,.72)]),
        .14,False,inks={1:1,2:1,3:1,4:2,5:1,-1:2})
    lcd=border([(-56.4,-29.3),(56.4,-29.3),(57.1,26.7),(29,27.9),(-29,27.9),(-57.1,26.7)],2.55,5)
    loft('Dashboard_LCD',[A['lcd'],A['shadow'],A['bead']],shape(lcd,[(1.025,1.05,.39),(1.025,1.05,1.03),
        (1.004,1.01,1.4),(.994,.99,1.24)]),.078,False,inks={0:1,1:1,2:2})
    mark('R71_DashBrand','SUZUKI',pt(0,32.43,.698),u,v,21.9,3.49,A['ink'],.135)
    # A clear continuous pane ties the off LCD and the telltales together.
    loft('R71_DashGlass',A['antiGlare'],shape(case,[(.949,.915,1.61),(.947,.914,1.9)]),.06,False)
    for e,lab in [(-1,'L'),(1,'R')]:
        button=border([(e*x,y) for x,y in [(48,-35),(81,-30.6),(79,-35),(70,-39.6),(58,-43),(53,-41)]],1.8)
        slab('Dashboard_Button_'+lab,A['rubber'],pt(0,0,3),u,v,3.27,button,.47)
        for j in range(6):
            box('R71_DashKeyRidge_'+lab+str(j),A['black'],pt(e*(56.6+3.45*j),-37.9+.775*j,4.68),
                u,v,.93,3.83,.6,.39,.12)
        mark('R71_DashMode'+lab,'SEL' if e==-1 else 'ADJ',pt(67*e,-27.5,.7),u,v,9.2,2.41,A['ink'])
        for j,(x,y,r) in enumerate([(61,32,4.9),(73.5,18,4.8),(74,3.4,5.6),(73.5,-11.7,4.7)]):
            n='Dashboard_IndicatorWindow_'+str(e)+'_'+str(j);q=pt(x*e,y,.692)
            turned(n,[A['black'],A['telltale']],q,w,[(-.235,r),(.19,r),(.31,r*.8)],36,inks={-1:1})
            a=q+w*.295
            pre='R71_DashIcon_'+lab+str(j)
            if j==0:
                slab(pre,A['etch'],a,u,v,.101,border([(e*i,k) for i,k in [(-3.3,.86),(0,.86),(0,2.5),(3.55,0),(0,-2.5),(0,-.86),(-3.3,-.86)]],.13),0)
            elif j==1:mark(pre,'N' if e<0 else 'O',a,u,v,3.64,4.63,A['etch'])
            elif j==2:
                turned(pre,A['etch'],a,w,[(-.05,2.76),(.052,2.76),(.052,2.16),(-.05,2.16)],28,True)
                box(pre+'Line',A['etch'],a,u,v,1,2.8,.12,.22,0)
            else:
                slab(pre,A['etch'],a,u,v,.098,border([(-3.3,-1.4),(-3.3,1.5),(-1.5,1.5),(-1.5,2.4),(1,2.4),(1,1.5),(3.1,1.5),(3.1,-1.2),(1,-2.2),(-1,-2.2),(-2,-1.4)],.18,2),0)
    # Crown follows the dashboard at a distance, with a full projecting
    # upper rain lip and progressively shorter returns at the chin.
    hood=border(mirror2([(0,58),(46,58),(56,63.8),(88,55),(112,44),(119,36),(134,-5),(131,-14),
                       (99,-46),(79,-55),(56,-57),(40,-51),(0,-50)]),5.5,4)
    def hoodring(sx,sy,depth):
        return vec([pt(x*sx,y*sy,depth+9*np.clip((y+34)/72,0,1)-4*abs(x/134)**2)+Y*13*np.clip((-y-23)/21,0,1)*np.clip((88-abs(x))/44,0,1) for x,y in hood])
    loft('Dashboard_CowlRim',[A['carbon'],A['pearl'],A['black']],
        [hoodring(*k) for k in [(1,.999,-35),(1.018,1.015,-17),(1.019,1.018,5.7),(1.01,1.008,8),
         (.991,.985,8.85),(.978,.956,8.6),(.963,.922,7.08),(.96,.919,2.5),(.927,.912,-18),(.89,.898,-34)]],
        loop=True,inks={3:1,4:1,5:2,6:2,7:2})
    # Behind the hood there is a recessed back panel, not a visible void.
    loft('R71_DashPocket',A['shadow'],shape(hood,[(.967,.969,-33),(.96,.96,-26)]),.76,False)
    # Apron below the meter conceals the gap between the two support arms.
    box('R71_BridgeApron',A['carbon'],[0,487,896],X,unit([0,.38,.925]),151,48,19,10,2.36)
    for e,lab in [(-1,'L'),(1,'R')]:
        ear=border([(e*x,z) for x,z in [(117,23),(130,20),(151,14),(159,4),(155,-12),
             (121,-34),(110,-33),(111,-7)]],4,3)
        slab('R71_DashEar_'+lab,A['carbon'],pt(0,0,-12),u,v,15.2,ear,.42)
        target('R71_DashStay_'+lab,pt(144*e,3.5,-4),w,8.2)

def key():
    w=unit([0,-.41,.912]);v=np.cross(w,X);u=X;c=vec([0,437.7,921])
    def at(x,y,d=0):return c+u*x+v*y+w*d
    def outline(pts,s,d):return c+np.outer(pts[:,0]*s,u)+np.outer(pts[:,1]*s,v)+w*d
    # Integrated casting between both fork clamps, scalloped over the damper.
    bridge=border(mirror2([(0,25),(43,22),(65,14),(84,17),(93,14),(96,-6),
               (77,-18),(54,-26),(31,-26),(22,-22),(14,-17),(0,-15)]),6,4)
    loft('R71_KeyBridge',A['cast'],[outline(bridge,s,d) for s,d in [(.96,-32),(1,-22),(.988,-16),(.936,-12.5)]],1.2,False)
    outer=border(mirror2([(0,26.4),(28,25.5),(39,17),(42,5),(33,-22),(26,-27),(0,-29)]),5.4,5)
    loft('Ignition_Barrel',[A['cast'],A['black'],A['carbon']],[outline(outer,s,d) for s,d in
      [(.837,-30),(.94,-23),(1,-14),(.978,-9),(.944,-8),(.95,-5),(.934,-1),(.903,1.3)]],
      .56,False,inks={3:1,4:1,5:2,6:2,-1:2})
    a=at(0,2.6,1)
    turned('Ignition_Rim',[A['black'],A['pearl'],A['shadow']],a,w,[(-2,17.45),(.61,17.45),(1.12,16.81),
        (1.76,15.82),(2.3,14.49),(2.33,13.09),(1.05,11.93),(.58,11.33),(-1,11.2)],64,True,inks={2:1,3:1,5:2,6:2,7:2})
    turned('R71_KeyRotor',[A['bead'],A['black'],A['keySteel']],a,w,[(-1,11.72),(.81,11.72),(.86,10.89),
        (.73,10.5),(1.27,9.89),(1.57,8.2),(1.12,7.8),(.89,6.94)],64,inks={1:1,2:1,4:1,5:1,6:2,-1:2})
    # True recessed stepped keyway in the steel escutcheon.
    b=unit(.67*u-.742*v);g=np.cross(w,b)
    contour=border([(-6.45,-1.68),(-2,-1.68),(-2,-1.1),(3,-1.1),(3,-1.57),(6.45,-1.57),
          (6.45,1.52),(.55,1.52),(.55,.91),(-2.6,.91),(-2.6,1.39),(-6.45,1.39)],.21,2)
    perimeter=rect(14.12,5.02,1.42,8)
    from tail_and_hardware_r70 import _relief
    _relief('R71_KeyEscutcheon',A['keySteel'],a+.85*w,b,g,[perimeter,contour],1.26,0)
    box('Ignition_KeySlot',A['shadow'],a+.99*w,b,g,13.34,3.85,.27,.575,.04)
    mark('R71_IgnLegend','IGNITION',at(0,-19.2,1.25),u,v,28.9,4.11,A['ink'])
    for i,(x,y) in enumerate([(-20,-5),(-11.4,18.9),(0,21.9),(20.6,1.5)]):
        q=at(x,y,1.26)
        if i==0:
            box('R71_IgnLock',A['ink'],q,u,v,4.26,3.26,.19,.32,.028)
            sweep('R71_IgnShackle',A['ink'],[q+u*math.cos(t)*1.44+v*(1.46+math.sin(t)*1.87) for t in np.linspace(0,math.pi,18)],.34,10)
            box('R71_IgnWard',A['black'],q+w*.16,u,v,.66,1.4,.17,.28,.035)
        elif i==1:mark('R71_IgnOnMark','ON',q,u,v,6.22,3.05,A['ink'])
        elif i==2:turned('R71_IgnOff',A['ink'],q,w,[(-.12,1.99),(.15,1.99),(.15,1.22),(-.12,1.22)],32,True)
        else:box('R71_IgnOn',A['ink'],q,u,v,3.45,1.17,.21,.35,0)
    sweep('R71_IgnTravel',A['ink'],[a+.31*w+18.9*(u*math.cos(t)+v*math.sin(t)) for t in np.linspace(2.39,3.18,24)],.325,10)
    slab('R71_IgnArrow',A['ink'],at(-18.9,1,1.33),u,v,.168,vec([[-1.6,1.55],[1.6,1.55],[0,-1.55]]),0)
    for e,lab in [(-1,'L'),(1,'R')]:
        q=vec([93*e,440.5,920.5])
        turned('ForkCap_'+lab,[A['metal'],A['bead'],A['black']],q,w,[(-18,17),(-1.8,19),(-.15,19.6),(.19,19.2),
             (.42,18.4),(.93,17.9),(1.83,16.2),(2,13.2)],56,inks={1:2,2:2,3:1})
        turned('ForkCap_Hex_'+str(e),A['metal'],q,w,[(1,11.39),(5.19,11.39),(6.3,9.85)],6,bevel=.39)
