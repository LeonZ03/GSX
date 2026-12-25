"""IMG 65. Rider-facing charging cradle and transverse steering damper.
All profiles use the steering assembly's existing coordinate frame in mm."""
from detail_tools_r70 import *

def phone():
    # Local face plane pitched towards the rider and canted towards the left.
    p=vec([-126,381,1003]);a=.235
    w=unit([0,.755,.656])
    u=X*math.cos(a)+w*math.sin(a);v=w*math.cos(a)-X*math.sin(a);n=unit(np.cross(u,v))
    def at(x=0,y=0,z=0):return p+x*u+y*v+z*n
    def pad(name,m,q,w,h,d,r,b=.4):return box(name,m,q,u,v,w,h,d,r,b)
    def outline(w,b,t,bh,th):
        return border([(-w,-b+bh),(-w+bh,-b),(w-bh,-b),(w,-b+bh),(w,t-th),(w-th,t),(-w+th,t),(-w,t-th)],3.8)
    slab('PhoneMount','Textured',at(),u,v,14.4,outline(43,60,61,14,12),1.35)
    slab('R70_TrayBack','Anodized',at(z=-7.9),u,v,5.4,outline(39,54,57,11,12),1.15)
    slab('R70_TrayLip','Grip',at(z=7.5),u,v,2.6,outline(41,57,59,13,12),.94)
    pad('R70_ChargeRecess','Onyx',at(y=-6,z=8.8),72,89,1.72,9,.62)
    pad('PhoneMount_RubberPad','Grip',at(y=-6,z=9.42),68.8,85.6,1.83,8,.7)
    pad('R70_TrayChin','Grip',at(y=48.2,z=8.97),53,11.6,1.07,4,.24)
    # Subtle rubber charging mark, independent of the lighting and UVs.
    for i,r in enumerate((5.2,7.6)):
        turned('R70_ChargeRing_'+str(i),'Textured',at(y=-6,z=10.32),n,[(0,r),(.22,r),(.22,r-.49),(0,r-.49)],44,True)
    slab('R70_ChargeFlash','Textured',at(y=-6,z=10.37),u,v,.27,
         vec([(1,4.1),(-2.35,-.5),(-.3,-.5),(-1,-4.1),(2.35,.5),(.3,.5)]),.025)
    # Sliding arms, four side bumpers and the paired hooked end stops.
    for s,lab in [(-1,'L'),(1,'R')]:
        for h,end in [(-1,'Lower'),(1,'Upper')]:
            a=lab+end;y=h*25+3
            pad('PhoneMount_Arm_'+a,'Anodized',at(s*44,y,1.7),24,10.4,9,3.4,.6)
            pad('R70_Slider_'+a,'Textured',at(s*44,y,6.44),21.5,6.3,2.6,2.7,.42)
            q=at(s*53.5,y,4)
            turned('PhoneMount_Jaw_'+a,'Textured',q,n,[(-8,4.8),(-6,6.8),(2,6.7),(4,5.4),(16.8,4.3),(19.6,4.7)],28)
            turned('PhoneMount_Contact_'+a,'Grip',q,n,[(3,5.72),(4,6.42),(6.3,6.45),(7,5.85),(14.4,5.62),(16,6.42),(20.3,6.42),(21.5,5.28),(21.8,3.27)],32)
            q=at(s*16.7,h*69,.0)
            pad('R70_LongArm_'+a,'Onyx',at(s*16.7,h*59,-1),12,27,9.5,3,.65)
            # Cross-section of a hooked jaw, swept across its width.
            cross=border([(-10,-5),(3,-5),(6,-1),(6,22),(3.5,26),(-4.9,26),(-5,20),(-2,16),(-2,7),(-5,5),(-10,5)],2.7)
            slab('R70_EndClaw_'+a,'Textured',q,h*v,n,12.5,cross,1.05)
            pad('R70_EndGrip_'+a,'Grip',q-h*3.65*v+12.2*n,10,5.55,16,2.3,.83)
            pad('R70_EndCap_'+a,'Grip',q+h*.2*v+24.4*n,12.8,10.9,4.9,4.65,.92)
    pad('R70_ReleaseBase','Grip',at(-43,-9,-1),8,24,12,2.6)
    pad('R70_Release','CollarRed',at(-47,-10,1),6,14,8,1.6)
    # Pivot, back socket and serrated side screw.
    b=at(0,-9,-30);root=vec([-150,402,937])
    turned('PhoneMount_HandleClamp','Textured',root,Z,[(-15,15.3),(-9,16),(-6,16),(0,15),(5,14),(10,11)])
    box('PhoneMount_ClampBridge','Anodized',root+vec([1,3,-2]),X,Y,41,19,10,4,.75)
    bolt('R70_ClampScrew',root+vec([-14,3,3]),Z,4.1)
    tube('PhoneMount_Stem','Onyx',root+Z*5,b,8.4,.84)
    turned('PhoneMount_BallJoint','Grip',b,n,[(14*math.sin(t),14*math.cos(t)) for t in np.linspace(-1.48,1.48,19)],36)
    turned('PhoneMount_Socket','Textured',b,n,[(-4,14),(-2,16),(6,16),(11,13.3),(15,14),(19,20),(22,20)],40)
    turned('PhoneMount_LockWheel','Anodized',b,-u,[(9,5),(16,5),(17,10),(18,12),(24,12),(25,9.7)],28)
    bolt('R70_SocketScrew',b-24.8*u,-u,5.4)
    # The actual charge lead terminates under the steering clamp.
    q=at(2,-50,-9)
    pad('R70_PowerGland','Grip',q,9,16,9,3,.51)
    cable=[q,q-v*12-n*4,at(1,-71,-12),[-116,311,924],[-109,308,896],[-97,325,877],[-87,368,871],[-91,408,885],[-92,428,893]]
    sweep('R70_PowerLead','Grip',run_curve(cable,8),2.52,12)

def damper():
    c=vec([0,372,932])
    def pt(x,y=0,z=0):return c+x*X+y*Y+z*Z
    def turn(name,m,profile,sides=48):return turned(name,m,c,X,profile,sides)
    turn('SteeringDamper','Carbon',[(-70,12.4),(-68,13.2),(-56,13.2),(-53.4,12.6),(-51.7,12.3),(53,12.3),(57,12.1),(59.2,11.5),(60.3,10)])
    turn('SteeringDamper_Adjuster','Anodized',[(-85,7.8),(-83,10),(-78,10.1),(-76,12),(-73,13.7),(-69,13.7),(-67,11.9)])
    turn('R70_DialBand','CollarRed',[(-74.8,13.4),(-74.3,14.2),(-70,14.2),(-69.3,13.4)])
    turn('R70_DialEnd','Onyx',[(-88,7.8),(-86,8.3),(-82.6,8.3)],12)
    turn('R70_Seal','Onyx',[(59,11.4),(61.9,11.4),(63.6,9.9),(63.6,8.7),(64.35,8.4),(64.35,6.4)])
    turn('SteeringDamper_Rod','Piston',[(59.4,4.75),(112.2,4.75)])
    turn('R70_TieNeck','Anodized',[(109.7,5.65),(111,6.3),(117,6.3),(123.6,8.7),(126,8.7)])
    # Miniature low pressure chamber, offset towards the tank.
    q=pt(0,-19,-11)
    turned('R70_Reservoir','Anodized',q,X,[(-74,7.5),(-72,9.1),(-68.4,9.6),(-33,9.6),(-31.2,9.1),(-30,7.3)])
    box('R70_Bypass','Onyx',pt(-62,-9,-6),X,Y,17,23,15,5,1.6)
    # A stylized checkered flag on the cylinder. No guessed lettering.
    t=unit([0,-.68,.74]);s=unit(np.cross(t,X))
    for i in range(4):
        for j in range(4-i//2):
            if (i+j)%2:continue
            corners=[]
            for a,b in [(0,0),(1,0),(1,1),(0,1)]:
                angle=(i+a-2)*.243
                corners.append(((-68+3.37*(j+b)+1.35*(i+a)),angle))
            def flag(r):return [pt(x)+r*(math.cos(z)*t+math.sin(z)*s) for x,z in corners]
            loft(f'R70_Checker_{i}_{j}','Banner',[flag(12.1),flag(13.52)],shade=False)
    # Machined saddle and its two ends. The original head and handlebar
    # fasteners remain at their measured positions on the model.
    turn('SteeringDamper_Clamp','Anodized',[(-16.5,13.4),(-15.3,14.4),(-13,14.8),(6.4,14.8),(8.4,14.3),(9,13.1)])
    box('R70_SaddleLug','Onyx',pt(-4,-11,-4),X,Y,24,29.5,15,6.2,1.45)
    body=pt(-4,-23,-6);end=pt(133,0,0)
    for lab,q,lo in [('Body',body,884),('End',end,901)]:
        turned('SteeringDamper_Eye_'+lab,'Anodized',q,Z,[(-9,10.2),(-8.4,12.1),(-6,12.5),(4,12.5),(6,11.9),(6.7,10.2)])
        turned('R70_Race_'+lab,'Bowl',q,Z,[(6.32,9.1),(6.9,9.3),(8.3,8.5),(8.45,6.4)])
        bolt('SteeringDamper_Bolt_'+lab,q+8.32*Z,Z,6.87)
        tube('SteeringDamper_'+lab+'Pivot','Onyx',(q[0],q[1],lo),q-Z*5.3,7.78,.61)
    slab('SteeringDamper_FixedBracket','Anodized',vec([-4,0,0]),Y,Z,25,border([(338,898),(360,899),(382,897),(418,871),(451,867),(453,841),(425,841),(407,850),(369,876),(340,881)],6),1.1)
    box('R70_HeadAnchor','Onyx',[-3,446,854.7],X,Y,34,22,28,4,.9)
    slab('SteeringDamper_MovingBracket','Anodized',vec([0,0,899]),X,Y,11.5,border([(120,409),(120,372),(126,362),(137,361),(145,373),(143,392),(141,410),(133,419),(124,417)],7),.91)
    for h in [-1,1]:bolt('SteeringDamper_HeadBolt_'+str(h),vec([17*h-3,446,855]),h*X,5.4)
    tube('R70_BarrelStud','Onyx',[131,407,894],[131,407,918],5.9)
    bolt('SteeringDamper_ClampBolt',vec([131,407,934]),Z,5.2)
