"""GSX250R owner's bike. Sectional assemblies in world millimetres.
One-way replacement of the r70 inserts. No file operations here.
"""
from detail_tools_r70 import *
A={}
def finishes():
    def color(name,c,metal=0,rough=.38,spec=.35,coat=0,grain=None):
        m,b=material('71'+name,(*c,1),metal,rough,coat,grain=grain)
        m.name='COL_R71_'+name;m['color_revision']='r71';A[name]=m
        b.inputs['Specular IOR Level'].default_value=spec
        return m,b
    color('carbon',(.009,.011,.015),.03,.61,.19,grain=(177,.24,.000082))
    color('shadow',(.002,.0026,.0036),0,.62,.075)
    color('black',(.006,.008,.010),.09,.37,.21)
    color('keySteel',(.145,.139,.124),.59,.424,.28)
    color('pearl',(.025,.029,.036),.24,.36,.33)
    color('cast',(.023,.025,.028),.36,.48,.28,grain=(130,.4,.000127))
    color('metal',(.381,.37,.323),.76,.308,.35,.095)
    color('bead',(.079,.090,.107),.69,.33)
    color('nickel',(.211,.233,.258),.88,.176)
    color('foil',(.385,.397,.416),.96,.113)
    color('prism',(.097,.109,.124),.93,.18)
    color('lensback',(.082,.105,.135),.28,.38)
    color('alloyReed',(.115,.135,.16),.77,.305)
    color('flute',(.217,.244,.285),.51,.33)
    color('jet',(.009,.011,.015),.01,.423,.072,0)
    color('rubber',(.011,.012,.014),.01,.69,.21)
    color('lcd',(.088,.122,.167),.01,.423,.127,0)
    color('ink',(.62,.651,.685),.08,.33)
    color('etch',(.095,.109,.122),.11,.38)
    color('telltale',(.021,.032,.038),.07,.36,.095,.025)
    color('tray',(.014,.016,.019),.025,.52,.23,grain=(240,.21,.000085))
    # A thin transparent polymer shell, plus a weak surface lobe. Most
    # transmission is straight through, so the unlit reflector stays legible.
    for n,weight in [('cover',.049),('smoke',.105),('antiGlare',.005)]:
        m,b=color(n,(.36,.44,.54),.06,.136,.6,.28)
        nt=m.node_tree
        b.inputs['Transmission Weight'].default_value=.93;b.inputs['IOR'].default_value=1.46
        o=next(q for q in nt.nodes if q.type=='OUTPUT_MATERIAL')
        t=nt.nodes.new('ShaderNodeBsdfTransparent');t.inputs[0].default_value=(.95,.971,.99,1)
        mix=nt.nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=weight
        nt.links.new(t.outputs[0],mix.inputs[1]);nt.links.new(b.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],o.inputs[0])
        m.diffuse_color=(.38,.46,.58,.19)
        if hasattr(m,'surface_render_method'):m.surface_render_method='DITHERED'

def mirror2(half):
    return vec(half+[(-x,y) for x,y in reversed(half) if x>0])

def cat_closed(points,k=6):
    p=vec(points)
    return vec(run_curve([p[-1],*p,p[0],p[1]],k)[k:-(k+1)])

def lamp():
    # Paired cheek tips are proud of the V sill. The lamp edge and its
    # labyrinth seal are constructed from one closed shoulder curve.
    outline=cat_closed(mirror2([(0,865),(27,866),(51,871),(60,872.5),(67,870),(78,854),(89,832),
        (89.5,811),(85,791),(76,774),(60,756),(34,733),(15,720),(0,716.5)]),5)
    centre=vec([0,810])
    def surf(x,z,d=0):
        return np.column_stack([x,767-.582*(z-716)-.00082*x*x+d,z])
    def rim(s,d,extra=0):
        x,z=(centre+(outline-centre)*s).T
        amount=np.clip((823-z)/99,0,1)
        z=z-amount*extra
        return surf(x,z,d)
    # Front crown and inner skin have their own edge whirl. No planar
    # polygon spans any of the curved optical faces.
    stations=np.linspace(.017,.999,21)
    pane=[rim(s,13.9*(1-s*s)+.88) for s in stations]
    loft('Headlight_Lens',A['cover'],pane+[rim(1,.14),rim(.998,-.6)]+[row-1.83*Y for row in reversed(pane)])
    loft('Headlight_InnerMask',[A['black'],A['carbon'],A['shadow']],
        [rim(1.011,-7),rim(1.011,-.34),rim(1.022,1.4),rim(1.044,1.88,1),
         rim(1.074,.29,4.7),rim(1.092,-2.6,7.2),rim(1.096,-6,7.9),rim(1.08,-28,6.8),rim(1.018,-29)],
        loop=True,inks={0:2,3:1,4:1,5:1,6:1})
    loft('R71_OpticSeal',A['rubber'],[rim(.989,-2),rim(.996,-.9),rim(1.015,-1.3),rim(1.014,-4.25),rim(.988,-4.25)],loop=True)
    loft('Headlight_Housing',A['shadow'],[rim(.028,-88),rim(.515,-83),rim(.884,-54),rim(1.028,-29),rim(1.026,-7),
        rim(.992,-7),rim(.987,-28),rim(.846,-52),rim(.49,-78),rim(.028,-82)])
    # Sectioned upper reflectors, annular step and lower dip beam.
    # Angular flutes change the normals of the actual metallized surface.
    p=outline-centre
    t=np.arctan2(p[:,1],p[:,0])
    fl=np.cos(23*t+.12)*.9+np.cos(11*t+.1)*.43
    def bowl(s,d,a):
        return rim(s,d+a*fl)
    profiles=[(.025,-69,0),(.265,-65,.1),(.51,-53,.22),(.785,-32,.25),(.945,-11,.04),(.962,-6.3,0),(.952,-4.05,0),
            (.917,-4.5,.07),(.911,-6.5,.14),(.872,-9.1,.28),(.811,-11.5,.41),(.786,-13.4,.46),(.782,-16.1,.4),
            (.677,-26.1,1.02),(.528,-38.7,1.01),(.369,-49.6,.88),(.245,-54.4,.34),(.209,-54.9,0),(.2,-59.3,0),(.025,-61.3,0)]
    ref=loft('Headlight_Reflector',[A['foil'],A['prism'],A['nickel'],A['shadow']],
        [bowl(*params) for params in profiles],shade=False)
    N=len(p)
    for f in ref.data.polygons:
        j,i=divmod(f.index,N)
        a,b=p[i]
        if j<5 or j>=17:index=3
        elif j in (5,8,11):index=2 if j==11 else 1
        elif j in (6,7,10):index=1 if j==6 else 3
        elif j<=10:index=1 if b>0 else 3
        elif b<-18 and abs(a)<.83*abs(b):index=2 if i%4 else 1
        else:index=int((i//2)%3==0)
        f.material_index=index
    # Vertically fluted upper optics, backed by a curved ledge. The
    # central relief clears the metal bulb cap. Each flute has a steep
    # return at one end and a broad face catching the sky.
    rows=[]
    for j in range(107):
        x=(j-53)*1.32
        rise=max(0,abs(x)-57)
        hi=860.65+4.9*(x/61)**2-.102*rise*rise
        lo=823+6.2*math.exp(-((x/21)**2))+.00097*x*x
        ridge=[0,.98,1.24,.16][j%4]*(1+.12*math.cos(j*.33))
        pts=[(lo-1.6,-6.2),(lo-1.4,-3.6),(lo,-2.15),(lo+1.37,-2.12),
             (lo+2.3,-3.31+ridge*.79),(hi-2.34,-3.49+ridge*.79),
             (hi-1,-2.44),(hi,-3.05),(hi,-5.7)]
        rows.append([surf(np.array([x*(1+.00191*(z-lo))]),np.array([z]),d)[0] for z,d in pts])
    loft('R71_UpperFlutes',[A['alloyReed'],A['prism'],A['bead']],rows,shade=False)
    for face in O['R71_UpperFlutes'].data.polygons:
        j,k=divmod(face.index,9)
        face.material_index=(1 if j%4 in (0,3) else 0) if k==4 else (1 if k in (2,6) else 2)
    # The lip turns into a near-horizontal crescent below the high beam.
    rows=[]
    for x in np.linspace(-64,64,55):
        z=768.3+28.8*(abs(x)/64)**2.5
        rows.append([[x,767-.582*(z+t-716)-.00082*x*x+d,z+t] for d,t in
          [(-13,-.6),(-6.3,-1.22),(-3,-.33),(-3.1,.55),(-5.3,1.34),(-12.7,1.38)]])
    loft('R71_ReflectorShelf',[A['prism'],A['foil'],A['bead']],rows,inks={1:2,2:1,3:1})
    C=vec([0,709,817])
    axis=unit([0,1,.328])
    turned('Headlight_BulbSocket',[A['black'],A['nickel']],C,axis,
        [(-95,13),(-69,13),(-58,16),(-50,16),(-47,15),(-46,10),(-33,9)],48,inks={3:1,4:1})
    turned('Headlight_Bulb',A['smoke'],C,axis,[(-39,7),(-34,8.1),(-25,8.3),(-22,7),(-20,3.4)],36)
    turned('Headlight_FilamentShield',[A['prism'],A['foil'],A['bead']],C,axis,
        [(-26.5,12),(-25.8,18.4),(-23,19.8),(-18,19.7),(-16,18.9),(-14,16.5),(-12,11),(-11.1,4)],60,
        inks={0:1,1:1,2:2,3:1,4:2,5:2,6:2,-1:2})
    sweep('Headlight_FilamentSupport',A['nickel'],run_curve([[-3,661,786],[-2,683,789],[-1,691,796],[0,690,804]]),1.8)
    # Black depth behind the lower openings. The mouths and lips stand
    # clear of this wall, leaving a real recessed channel on each side.
    for sign,side in [(-1,'L'),(1,'R')]:
        def place(points,d=0):
            x,z=vec(points).T
            return surf(sign*x,z,d+.00062*x*x)
        def insert(n,m,pts,d1,d2,edge=1.5,bev=.16):
            q=border(pts,edge,4)
            return loft(n,m,[place(q,d1),place(q,d2)],bev,False)
        # Position lights: teardrop at the inner shoulder, sharp eyebrow outboard.
        q=border([(103,831.6),(115,837),(134,849.1),(170.8,866.1),(164,853.5),(146,834.7),
              (117,804.8),(97.1,786.9),(101.8,805)],2.35,4)
        c=vec([126,832])
        def brow(s,d):return place(c+s*(q-c),d)
        loft('Headlight_PositionLens_'+side,A['smoke'],[brow(.035,2),brow(.62,1.49),brow(1,.14),
             brow(1,-1.15),brow(.62,.18),brow(.035,.85)])
        loft('Headlight_PositionSeat_'+side,A['black'],[brow(.97,-3.8),brow(1.013,-.34),brow(1.045,.05),
             brow(1.063,-.25),brow(1.078,-1.5),brow(1.077,-12),brow(.971,-12)],loop=True)
        loft('Headlight_PositionReflector_'+side,[A['lensback'],A['flute'],A['nickel']],
            [brow(1.02,-7.9),brow(.995,-2.6),brow(.833,-2),brow(.69,-2.27),brow(.065,-3.7)],
            inks={1:2,2:1})
        # Wing sits below the lamp, with a second plane turning toward the intake.
        insert('R71_Return_'+side,A['carbon'],[(82,778),(106,792),(148,834),(169,859),
            (161,835),(140,804),(105,765),(65,733),(39,719)],-22,-5,3,.58)
        insert('R71_Duct_'+side,A['shadow'],[(16,702),(71,763),(125,824),(158,842),(161,820),
             (145,744),(118,712),(98,706)],-79,-74,4,.55)
        # Continuous rear wall of the duct. Tucks behind the bowl and
        # runs into the inside face of the blue lip at the outer end.
        loft('R71_IntakeLining_'+side,A['shadow'],[[(sign*x,y+dy,z+min(1,max(0,(x-96)/37))*max(0,(791-z)*.396)) for dy,z in
             [(0,703),(-1,721),(-19,767),(-31,791),(-38,790),(-26,766),(-9,717),(-7,703)]]
             for x,y in [(1,658),(30,663),(58,676),(81,688),(97,699),(118,711),(142,718)]],.35,False)
        for j in range(3):
            k=101+j*9;z=723+15*j
            insert('R71_Vane_'+side+str(j),A['black'],[(k-44,z),(k+2,z+3),(k+3,z+7),(k-38,z+5)],-74.9,-57.5,0,.43)
        # Full inner return, with its upper edge following the fairing rise.
        # Folded bottom ledge goes all the way to the deep duct floor.
        cheeks=[(104,784,708),(109,765,727),(118,745,748),(136,723,777),
                (149,707,808),(161,687,842),(173,667,865)]
        loft('R71_DuctWall_'+side,A['carbon'],[[(sign*(x+dx),y+dy,z) for dx,dy in
                  [(0,-2),(-3,-4),(-6,-17),(-9,-43),(-9,-94),(2,-98),(5,-37),(4,-8)]]
                  for x,y,z in cheeks],.4)
        rails=[(16,706,747,9),(48,711,747,9),(76,712,751,10),(94,711,763,11),(103,709,780,9),(106,709,786,7)]
        loft('R71_Sill_'+side,A['carbon'],[vec([[sign*x,y+f,z+t*h] for f,t in
              [(0,0),(-3,-.29),(-13,-.48),(-55,-.43),(-102,-.13),(-104,.54),(-25,.79),(-5,.54)]]) for x,z,y,h in rails],.55)
    # Curved return under the windscreen.
    rings=[]
    for x in np.linspace(-86,86,35):
        u=abs(x)/86
        y=675-20*u*u-13*u**4
        z=865+9*u*u-10*u**6
        rings.append([[x,y+dy,z+dz] for dy,dz in [(-33,0),(-15,-8),(-2,-5),(1,-3),(1.5,1),(0,4),(-10,13),(-21,18),(-34,17)]])
    loft('R70_OpticalBrow',A['black'],rings,.48)
    # Weather strip follows the lower shield edge, leaving two painted
    # shoulders between the screen and each position light.
    gasket=[]
    for x in np.linspace(-69,69,43):
        a=(x/69)**2
        y=679.1-9.4*a
        z=869+8.9*a
        gasket.append([[x,y+dy,z+dz] for dy,dz in [(-16,1),(-6,-1),(0,-1),(1,1),(-.6,5.6),
            (-3,9.1-3*a),(-9,14.6-6*a),(-17,12.9-6*a)]])
    loft('R71_ScreenLip',A['black'],gasket,.52)
    # Move the tips in toward the openings, controlled by height and
    # distance along the four forward strips of the fairing.
    me=O['Tool_R53NoseCage'].data
    for start,e in [(126,1),(430,-1)]:
        for i,f in enumerate([1,.90,.46,.12]):
            for j in range(2,10):
                vert=me.vertices[start+i*10+j]
                a=float(np.clip((823-vert.co.z*1000)/110,0,1))*f
                vert.co.x-=.0195*a*e
                vert.co.y-=.0075*a
    me.update()
    # Carry the shoulder to the same station as the cheek, with the
    # underside's junction to the lower bodywork held in place.
    wing=O['R68_NoseShoulder'].data
    for i,f in enumerate([0]*7+[.11,.42,.71,.865,.96,1,1]):
        for j,k in enumerate([1,.99,.92,.77,.49,.29,.14,.045,0,0]):
            p=wing.vertices[i*10+j].co
            p.x-=.0195*f*k
            p.y-=.0075*f*k
    wing.update()
    # Carry the inner three columns down under the folded nose. The two
    # outboard columns next to the main livery panel remain at r70.
    floor=O['R68_DuctFloor'].data
    for i,f in enumerate([.02,.31,.68,.93,1,1],10):
        for j,k in enumerate([1,.93,.65,.15,0,0]):
            p=floor.vertices[6*i+j].co
            p.x-=.012*f*k
            p.y-=.003*f*k
            p.z-=.014*f*[1,.65,.195,0,0,0][j]
    floor.update()
