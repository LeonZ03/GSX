"""Underseat mudguard and carrier cover, molded in sections.
Layout inferred from Suzuki GSX250RA Fig. 474A, owner's rear views
and the GSX250R stock fender removal photographs / descriptions.
mm in bike frame. x across, k aft, z up. No file writes.
"""
from forms_r71 import *

def crosshead(n,c,v,w,r=4.95):
    w=unit(w);v=unit(v)
    turned(n,[A['black'],A['bead']],c,w,[(-1,r*1.15),(.22,r*1.15),(.46,r*1.05),(.47,r),(.97,r*.96),
        (1.51,r*.72),(1.7,r*.52)],40,inks={3:1,4:1,5:1,-1:1})
    shape=vec([(a,b) for a,b in [(1,2.65),(-1,2.65),(-1,1.22),(-1.25,.94),(-2.65,.94),(-2.65,-.94),
        (-1.25,-.94),(-1,-1.22),(-1,-2.65),(1,-2.65),(1,-1.22),(1.25,-.94),(2.65,-.94),(2.65,.94),(1.25,.94),(1,1.22)]])
    slab(n+'_Drive',A['shadow'],c+w*1.685,X,v,.14,border(shape*(r/5.15),.125,2),0)

def tray():
    # Center of the pan is recessed relative to the ribs either side.
    # Stations follow the stock wheel arch, with a narrow painted return.
    S=vec([(405,678,87),(421,684,95),(463,700,108),(490,710,117),(515,720,122),
          (540,733,125),(565,746,126),(590,759,125),(615,773,122),(640,789,118),
          (665,805,114),(690,822,110),(715,839,106),(740,856,102),(765,873,97),
          (790,890,88),(815,906,78),(835,920,67),(848,929,52)])
    def info(k):return np.interp(k,S[:,0],S[:,1]),np.interp(k,S[:,0],S[:,2])
    across=[(0,-8),(.38,-8),(.45,-8.2),(.487,-9.2),(.51,-12.5),(.54,-13.9),
            (.61,-13.7),(.67,-10.5),(.81,-6.2),(.89,-5.3),(.924,-4.7),(.961,-2.4),
            (.987,.7),(1,3.7),(.998,6.2),(.945,9.5),(.86,8.2),(.69,6),(.48,3.4),(0,2.4)]
    sections=[]
    for k,z,b in S:
        sections.append([[x*b,-k,z+h] for x,h in across+[(-x,h) for x,h in across[-2:0:-1]]])
    loft('R71_Tray',A['tray'],sections,.61,False)
    for e,lab in [(-1,'L'),(1,'R')]:
        # Separate side skirts stop just ahead of the taillight.
        path=[]
        for k,width,bend in [(468,5,0),(486,13,0),(522,19.5,0),(581,21,-.5),(647,19,1.2),
                             (712,16,2.2),(747,14,2.8),(786,12,3.6),(809,5,4.3)]:
            z,b=info(k)
            path.append([(e*(.932*b+a*width),-k,z+dz+bend) for a,dz in [(-.42,-4),(-.2,-5.26),(.09,-5.54),
              (.78,-1.9),(1.03,1.7),(1.04,5.7),(.86,8.55),(.11,5.18),(-.47,.16)]])
        loft('R71_ArchSkirt_'+lab,A['carbon'],path,.61,False)
        # Recessed split line and raised rim of the center well.
        ridge=[]
        for k in [466,485,515,540,565,590,615,640,665,690,715,730]:
            z,b=info(k)
            ridge.append([(e*(b*.552+x),-k,z-12.4+h) for x,h in [(-4,.34),(-3,-1.76),(-1.82,-2.36),
                (1.63,-2.43),(3.8,-1.3),(4.8,1.42),(0,2.4)]])
        loft('R71_ArchFlute_'+lab,A['carbon'],ridge,.47)
        for i,k in enumerate([492,680]):
            z,b=info(k);w=unit([e*.19,-(.39 if i==0 else .61),-1])
            q=vec([e*b*.795,-k,z-6.18]);n='R71_TrayClip_'+lab+str(i)
            turned(n,[A['black'],A['rubber']],q,w,[(-3.2,9),(-.2,9),(1.25,8.44),(1.86,7.55),
                (1.81,5.72),(1.27,5.37),(2.09,4.73),(2.46,3.77)],36,inks={4:1,5:1,6:1})
    # Circular molding details in the central well.
    for i,(x,k,r) in enumerate([(-22,550,14.9),(22,550,14.9),(0,595,18)]):
        z,b=info(k);w=unit([0,-(.54 if i<2 else .578),-1]);c=vec([x,-k,z-8.1])
        turned('R71_TrayPlug'+str(i),[A['carbon'],A['rubber'],A['black']],c,w,
           [(-2,r*1.022),(-.42,r*1.01),(.42,r*.999),(.93,r*.978),(1.39,r*.89),
            (1.28,r*.826),(.71,r*.798),(.69,r*.715),(.91,r*.69),(.94,r*.26)],56,
            inks={3:1,4:1,5:2,6:2,7:1,8:1,-1:1})
    # Flanged joint at the rear fender root, with a raised central web
    # and paired bolt lands. These four heads face the tire.
    def yoke(n,sections):
        loft(n,A['carbon'],[[(f*b,-k,z+h) for f,h in [(-1,4),(-.976,-2),(-.87,-5),(-.76,-5.8),
             (-.32,-5.8),(-.21,-3.1),(.21,-3.1),(.32,-5.8),(.76,-5.8),(.87,-5),(.976,-2),(1,4),(.64,12),(-.64,12)]]
             for k,z,b in sections],.83,False)
    yoke('R71_TraySaddle',[(714,828,40),(726,834,61),(740,843,66),(759,855,65),
          (781,868,63),(797,876,57),(809,884,56),(821,878,55),(832,874,48)])
    w=unit([0,-.598,-1])
    for e,lab in [(-1,'L'),(1,'R')]:
        for j,(x,k,z) in enumerate([(41,741,837.7),(35.25,786,865.4)]):
            q=vec([e*x,-k,z]);n='R71_FenderBoss_'+lab+str(j)
            turned(n,[A['tray'],A['black']],q,w,[(-9,15.4),(-.6,15.5),(.73,14.83),(1.68,13.17),
                (2.1,11.7),(1.65,10.56)],40,inks={4:1,-1:1})
            turned(n+'_Washer',A['bead'],q,w,[(1.41,9.47),(2.39,9.57),(2.77,9.27),(2.8,7.25)],40)
            name='LicensePlate_RootBolt_'+lab if j else 'R71_FenderBolt_'+lab
            turned(name,A['metal'],q,w,[(2.51,5.92),(6.68,5.92),(7.22,5.29)],6,bevel=.21)
    # Cable channel lid under the stock long carrier. Shallow facet breaks
    # follow the changing width of the carrier between the turn indicators.
    path=[]
    for k,z,b in [(819,870,25),(833,862,33),(847,854,34),(875,839,35.5),(903,827,38),
                 (923,818,41),(947,809,38.7),(965,802,33),(978,797,28),(990,788,21),(995,783,13)]:
        path.append([(x*b,-k,z+h) for x,h in [(-1,3),(-1,-1.9),(-.92,-3.1),(-.62,-3.34),
             (-.445,-4.73),(-.25,-6.31),(.25,-6.31),(.445,-4.73),(.62,-3.34),(.92,-3.1),(1,-1.9),(1,3),(.67,6),(-.67,6)]])
    loft('R71_Lid',A['black'],path,.72,False)
    for e,lab in [(-1,'L'),(1,'R')]:
        for j,(x,k,z,t) in enumerate([(24,850,849,.528),(26,941,808,.392)]):
            c=vec([e*x,-k,z]);w=unit([0,t,-1]);v=np.cross(w,X)
            n='R71_LidBolt_'+lab+str(j)
            turned(n+'_Seat',A['carbon'],c,w,[(-4.6,8),(.1,7.58),(.79,7.1),(1.22,6.38),(1.19,5.9)],40)
            crosshead(n,c+w*1.1,v,w,4.69)
        sweep('R71_LidEdge_'+lab,A['tray'],run_curve([[e*x,-k,z] for x,k,z in
            [(32,839,856.1),(34,858,845.1),(36.4,895,828),(39,923,815.4),(36,947,806.6),(30,969,798.4),(21,987,787.7)]]),1.22)

def tail_light():
    # Owner 57 shows the unlit dark red pane. 59 shows the U light guide
    # behind it. No powered emission in this file.
    def red(n,c,rough,metal=.12):
        m,b=material('71'+n,(*c,1),metal,rough,.115,grain=(133,.084,.000042))
        m.name='COL_R71_'+n;m['color_revision']='r71'
        b.inputs['Specular IOR Level'].default_value=.24
        return m
    ruby=red('Ruby',(.118,.0014,.0025),.248)
    garnet=red('Garnet',(.064,.0008,.0016),.207)
    prism=red('RubyFlute',(.195,.0024,.0036),.29)
    O['LicensePlate_Carrier'].data.materials[0]=A['tray']
    O['Reflector_Rear'].data.materials[0]=red('Reflector',(.348,.004,.003),.386,.07)
    # Soft diamond texture in the rear reflex reflector.
    m=O['Reflector_Rear'].data.materials[0];nt=m.node_tree
    source=nt.nodes.new('ShaderNodeTexCoord');mapping=nt.nodes.new('ShaderNodeMapping')
    mapping.inputs['Rotation'].default_value=(0,math.radians(45),0)
    nt.links.new(source.outputs['Object'],mapping.inputs[0])
    ck=nt.nodes.new('ShaderNodeTexChecker');ck.inputs['Scale'].default_value=648
    ck.inputs['Color1'].default_value=(.26,.003,.006,1)
    ck.inputs['Color2'].default_value=(.404,.009,.008,1)
    nt.links.new(mapping.outputs[0],ck.inputs[0])
    bs=next(b for b in nt.nodes if b.type=='BSDF_PRINCIPLED')
    nt.links.new(ck.outputs[0],bs.inputs['Base Color'])
    p=border(mirror2([(0,35.9),(20,34.2),(39,28.1),(41,22.5),(34,-19),(29.5,-24.5),
                    (11,-34.9),(0,-37.2)]),4.65,5)
    def ring(s,d,h=1):
        x,z=(p*s).T;z=z*h
        return np.column_stack([x,-885-.438*z+.003*x*x-d,z+941])
    def cup(s,d,h=1):
        a=ring(s,d,h)
        # Turn the backing forward only within the available cavity.
        a[:,1]=-855-np.logaddexp(0,(-855-a[:,1])*.31)/.31
        a[:,2]+=np.maximum(0,907-a[:,2])*.316
        return a
    loft('Taillight_Housing',[A['carbon'],A['black'],A['shadow']],
        [cup(.025,-31),cup(1.23,-28),cup(1.415,-20, .918),cup(1.453,-9,.91),cup(1.371,-3,.921),
         cup(1.272,-.52,.954),cup(1.145,.84),cup(1.039,1.35),cup(1.01,-1.3),cup(.957,-4.2),cup(.06,-4.2)],
        inks={4:1,5:1,6:1,7:2,8:2,9:2,-1:2})
    loft('Taillight_Lens',[garnet,ruby,prism],[ring(.05,-5.3),ring(.974,-4.88),ring(.992,-1.38),
          ring(1.001,1.39),ring(.974,3.49),ring(.925,4.41),ring(.885,4.76),ring(.49,5.13),ring(.07,5.32)],
          inks={3:1,4:0,5:2,6:1,7:1,-1:1})
    # Shaped translucent U-channel with chamfered steps, gently rounded bottom.
    shape=border([(-34.5,23.8),(-22.5,28.15),(-16,-9),(-12,-14.3),(0,-20),(12,-14.3),
                  (16,-9),(22.5,28.15),(34.5,23.8),(28.1,-16),(23.1,-20.7),(6.5,-30),
                  (0,-31.3),(-6.5,-30),(-23.1,-20.7),(-28.1,-16)],3.2,4)
    def guide(d):
        x,z=shape.T
        return np.column_stack([x,-885-.438*z+.003*x*x-d,z+941])
    loft('R71_RearGuide',[garnet,prism],[guide(4.1),guide(5.73)],.37,False,inks={-1:1})
    # Four thin prisms can be seen through the red acrylic at the centre.
    axis=unit([0,-.438,1])
    for j in range(5):
        x=4.7*(j-2)
        box('R71_RearLensReed'+str(j),garnet,[x,-895.72+.003*x*x,953],X,axis,
             2.87,33.2-abs(x)*.52,1.03,1.09,.19)
