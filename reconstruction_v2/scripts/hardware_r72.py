"""R72 bolt-on guard and rear licence carrier. Preserve original guide
identities, sleeve bores, plate, reflector and the r71 underside cover."""
from surfaces_r72 import *

def guards():
    tube_coat=coat('Powder');rubber=coat('Polymer');die=coat('Cast');zinc=coat('Zinc')
    for e,side in [(-1,'L'),(1,'R')]:
        suffix='_'+side
        def mirror(p):return vec(p)*[e,1,1]
        rear=vec([177,-34.68,484.86]);upper=vec([289,275.66,544.30])
        middle=vec([282,225.15,437.79]);foot=vec([238,170,327])
        a=vec([251,116,518]);b=vec([229,65,413])
        def rail(tag,points,r):
            o=O['Tool_Guard_'+tag+suffix];cu=o.data
            assert o.type=='CURVE'
            cu.splines.clear()
            sp=cu.splines.new('POLY');sp.points.add(len(points)-1)
            inv=o.matrix_world.inverted()
            for v,p in zip(sp.points,points):
                q=inv@Vector(mirror(p)*.001);v.co=(*q,1)
            cu.bevel_depth=r*.001;cu.bevel_resolution=5;cu.use_fill_caps=True
            cu.materials.clear();cu.materials.append(tube_coat)
        rail('UpperRail',run_curve([rear,[186,-8,492],[206,25,500],[233,78,511],a,[276,210,534],upper],4),12.4)
        rail('LowerRail',run_curve([rear,[190,2,468],[215,37,438],b,[236,119,370],foot],4),11.3)
        rail('FrontUpright',run_curve([upper,[288,250,492],middle,[261,196,382],foot],5),12.5)
        rail('InnerDiagonal',[a,middle],9.2)
        rail('InnerVertical',[a,b],9.4)
        rail('InnerCrossbar',[b,middle],9.2)
        bar=O['GuardBar'+suffix];bar.data.materials[0]=tube_coat
        for m in bar.modifiers:
            if m.type=='REMESH':m.voxel_size=.00115
        # Forged rear tie: flat sides, round ends and rolled edges.
        A=vec([-201.3,441.4]);B=rear[1:];u=unit(B-A);v=vec([-u[1],u[0]])
        outline=[]
        for c,r,t in [(B,13.6,-math.pi/2),(A,16.,math.pi/2)]:
            for ang in np.linspace(t,t+math.pi,19):
                outline.append(c+r*(u*math.cos(ang)+v*math.sin(ang)))
        slab('GuardMount_Rear'+suffix,die,[e*175.1,0,0],Y,Z,11.2,vec(outline),1.23)
        def cap(n,x,y,z,rad):
            c=mirror([x,y,z]);axis=e*X
            turned(n,[zinc,die],c,axis,[(-2,.63*rad),(-.42,rad),(.72,rad),(1.23,.82*rad),(2.5,.76*rad),(2.81,.6*rad)],32,inks={1:1})
            tube(n+'_Hex',rubber,c+axis*2.66,c+axis*2.97,rad*.375,.04,6)
        cap('R72_GuardRearFix'+suffix,182.7,*A,7.5)
        cap('R72_GuardPin'+suffix,188.6,*B,6.9)
        # Sliders are staggered laterally, as seen in IMG 72. Use a real
        # counterbore and a radial spring-pin slot at each end, not a sphere.
        for pos,c,last in [('Upper',upper,354.6),('Middle',middle,342.)]:
            out=e*X
            x,y,z=c;anchor=mirror([0,y,z])
            sleeve='GuardMount_Sleeve_'+pos+suffix
            turned(sleeve,[tube_coat,die],anchor,out,[(x-16,13.7),(x-14,16.4),(x-12,16.85),
                (x+9,16.85),(x+11,16.3),(last-31,16.3),(last-29.8,16.85),(last-27,16.85),
                (last-25.7,15.2),(last-25.7,10.1),(x-16,10.1)],48,loop=True,inks={6:1,7:1})
            turned('GuardBar_Slider_'+pos+suffix,[die,tube_coat,rubber],anchor,out,
                [(last-37,9.8),(last-25.65,9.9),(last-25.65,14.7),(last-24.6,15.2),(last-19,15.2),
                 (last-18,14.1),(last-12,14.1),(last-11,15.3),(last-7,15.4),(last-7,7.8),(last-37,7.8)],44,loop=True,inks={3:1,5:2,7:1})
            turned('GuardBar_SliderCap_'+pos+suffix,[rubber,tube_coat],anchor,out,
                  [(last-10,14.5),(last-9.3,16.3),(last-8.5,17.3),(last-6,17.8),
                   (last-2.4,17.4),(last-.7,16.4),(last,14.65),(last,9.5),(last-1,8.42),(last-10,8.42)],56,loop=True,inks={6:1})
            tube('R72_HexWell_'+pos+suffix,rubber,anchor+out*(last-15),anchor+out*(last-5.15),8.8,.32)
            cap('R72_GuardAxial_'+pos+suffix,last-7.2,y,z,6.6)
            for k,d in [('Top',1),('Bottom',-1)]:
                ref=mirror([last-36.25,y,z])+Z*d*16.0
                turned('GuardMount_LockBolt_'+pos+'_'+k+suffix,zinc,ref,Z*d,
                     [(-1.5,3.1),(.4,4.9),(1.6,4.9),(1.85,4.33),(5.55,4.33),(5.99,3.92)],24)
                tube('R72_GuardLock_'+pos+'_'+k+suffix,rubber,ref+Z*d*5.78,ref+Z*d*6.18,2.32,.035,6)
            # Cross-drilled indexing recess on the fore face, with a black bed.
            c0=mirror([last-20.9,y+14.82,z])
            tube('R72_IndexPort_'+pos+suffix,rubber,c0-1.3*Y,c0+.58*Y,2.72,.18)
        c=mirror(foot)
        turned('GuardMount_Sleeve_Bottom'+suffix,tube_coat,c,e*X,[(-13,12.2),(-11,13.6),(14,13.6),(17,12.9),(23,12.9)])
        turned('GuardMount_BottomCap'+suffix,rubber,c,e*X,[(21,12.4),(23,14),(28,14),(30,12.4),(30,7),(28,6.3)])
        cap('R72_LowerFix'+suffix,265.6,170,327,5.9)

def carrier():
    # Split mould with a shoulder at the signal crossbar, straight shallow
    # upper deck and a narrowing lower saddle for the number plate bracket.
    mould=coat('Moulding');bottom=coat('WheelWell');rim=coat('Polymer')
    ctrl=vec([(806,899,881,49),(820,902,871,55),(841,894,861,57),(865,883,847,57),
          (884,877,838,59),(905,873,828,65),(927,870,819,72),
          (943,863,813,70),(954,856,811,64),(978,839,801,54),
          (990,831,793,48),(997,821,781,38),(1001,805,762,31),(1006,794,749,29),(1010,778,747,28)])
    stations=vec(run_curve(ctrl,5))
    half=[(0,.99),(.42,.99),(.67,.977),(.78,.962),(.815,.945),(.865,.886),
          (.955,.695),(.987,.619),(1,.570),(1,.526),(.988,.492),(.959,.476),
          (.956,.432),(.946,.393),(.825,.175),(.77,.098),(.715,.058),(.54,.018),(0,0)]
    shape=half+[(-x,h) for x,h in half[-2:0:-1]]
    rings=[vec([[w*x,-p,lo+h*(hi-lo)] for x,h in shape]) for p,hi,lo,w in stations]
    car=loft('LicensePlate_Carrier',[mould,bottom,rim],rings)
    for face in car.data.polygons:
        i=face.index%len(shape);k=min(i,len(shape)-1-i)
        face.material_index=0 if k<10 else 2 if k<12 else 1
    for e,side in [(-1,'L'),(1,'R')]:
        # Raised ridge sweeping into the wing and a recessed fastener.
        sections=[]
        for i,(p,hi,lo,w) in enumerate(stations[5:54]):
            k=.18+.82*smooth(i/8)*smooth((48-i)/11)
            sections.append([(e*(w*x+a*k),-p,lo+(hi-lo)*h+b*k) for x,h,a,b in [
                (.59,.94,0,0),(.59,.98,.3,0),(.62,.988,0,1.2),(.69,.981,0,1.94),
                (.74,.96,.1,1.38),(.78,.944,.1,.6),(.775,.919,.1,0)]])
        loft('R72_PlateRail_'+side,mould,sections)
        c=vec([e*65,-929,854])
        turned('R72_TurnBoot_'+side,[rim,mould],c,e*X,[(-7,15),(2,17.8),(5,17.6),(10,14),
             (14,12.8),(16,12.7),(17,11.6),(18,12.8),(21,12.6),(23,11.8)],40,inks={1:1,2:1,3:1})
        turned('R72_Fairlead_'+side,rim,[e*59,-902,846],e*X,[(-4,6),(1.5,6.2),(2,5),(2.2,4)])
        bolt('R72_LicenseStay_'+side,[e*61,-902,846],e*X,3.15,coat('Cast'))
    # A tapered light housing returns over the lens below the reflector.
    centre=vec([0,-991,811])
    cap=border([(-50,-16),(-55,7),(-49,16),(-40,19),(40,19),(49,16),(55,7),(50,-16),
        (43,-20),(-43,-20)],3)
    loft('LicensePlate_LampHousing',[mould,rim,bottom],
        [centre+np.outer(cap[:,0]*f,X)+np.outer(cap[:,1]*h,Z)-d*Y+rise*Z for d,f,h,rise in
         [(-11,.80,.82,-.5),(-3,.923,1,1),(4,1,1.07,2),(8,1.01,1.08,1.5),(31,1.,1.,1.3),(37,.974,.91,1.1),
          (39,.935,.89,1),(40,.91,.89,1)]],.64,False,inks={0:2,5:1,6:1,-1:1})
    box('R72_TagLightSeal',rim,[0,-1011.8,791.8],X,Y,70,19,4.8,4.,.65)
    box('R72_TagLightWindow','Banner',[0,-1011.8,789.76],X,Y,62,13,2.3,2.3,.46)
