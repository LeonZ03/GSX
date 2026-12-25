"""GSX250R rear mudguard assembly for the r73 parent, in mm.

Owner 57 sets the widths, 59 the two flared returns and lamp visor.
64, 69 and 70 show the side break, underside and depth of the plate stay.
The hidden channel and mount depths are inferred.
"""
from surfaces_r72 import coat
from detail_tools_r70 import *

def facets(n,m,rows,r=.55,inks=None):
    # Section changes are intentional on a press-moulded part. Keep long
    # facets legible with softly rolled transitions along the cut edges.
    ob=loft(n,m,rows,r,False)
    if inks:
        count=len(rows[0])
        for p in list(ob.data.polygons)[:-2]:p.material_index=inks.get(p.index%count,0)
    return ob

def centre():
    m,bs=material('StayABS',(.012,.014,.018,1),.04,.515,.035,grain=(196,.155,.000097))
    m.name='COL_R74_StayABS';m['color_revision']='r74'
    bs.inputs['Specular IOR Level'].default_value=.267
    blk=coat('WheelWell');edge=coat('Polymer')
    # Upper spine narrows behind the stalks. Lower widths follow the
    # concealed wiring cover, then converge into the steel plate bar.
    # k aft, top, shoulder width, shoulder z, bedding width, keel z
    main=vec([
        (803,900,45,891,33,878),(823,901,56,887,41,868),
        (841,895,58,880,43,857),(861,886,60,870,44,847),
        (882,877,63,860,46,836),(900,870,63,854,46,829),
        (923,860,60,844,47,817),(942,851,56,839,46,809),
        (952,846,54,835,45,804),(970,840,52,826,42,792),
        (983,834,50,817,38,775),(995,824,48,797,37,750),
        (1002,809,46,779,36,736),(1007,791,42,766,32,727),
        (1011,776,37,758,30,726),(1013,760,33.8,749,28,727)])
    rings=[]
    for k,top,w,h,b,lo in main:
        hh=h-lo
        half=[(0,top-1.65),(.5*w,top-1.22),(.67*w,top-.35),(.73*w,top),
            (.80*w,top-1.35),(.986*w,h+2.3),(w,h),(w-.4,h-.22*hh),
            (b+3.,lo+.18*hh),(b,lo+1.25),(.65*b,lo),(0,lo)]
        pts=half+[(-x,z) for x,z in half[-2:0:-1]]
        rings.append([(x,-k,z) for x,z in pts])
    body=facets('LicensePlate_Carrier',[m,blk,edge],rings,.295,
        {5:2,6:2,7:1,8:1,9:1,10:1,11:1,12:1,13:1,14:1,15:2,16:2})
    body['section_reference']='IMG 57, 59, 64, 69, 70. Upper spine and deep central bracket.'
    # The old cover and its four screw heads still bear on this underside.
    # Re-seat the rear end as the new neck bends away below the lamp.
    def rebed(a):
        x,y,z=a; k=-y
        t=smooth((k-935)/58)
        return vec([x*(1-.13*t),y+5.1*t,z-1.05-25.2*t**2])
    for ob in list(bpy.context.scene.objects):
        if ob.name.startswith('R71_Lid'):mm(ob,rebed)
    for e,side in [(-1,'L'),(1,'R')]:
        rows=[]
        for k,top,w,h,b,lo in main[1:10]:
            rows.append([(e*(w*x),-k,top+r) for x,r in
                [(.48,-2.9),(.51,-.66),(.65,.98),(.705,1.45),(.751,1.3),(.822,-1.3),(.858,-5.5)]])
        facets('R72_PlateRail_'+side,[m,edge],rows,.36,{5:1})
        # The apron spreads beneath the centre housing, turns sharply back
        # at the shoulder and dives into the bracket. This is the characteristic
        # pair of side ledges visible in the upright owner's rear photograph.
        rows=[]
        for k,x,z,w,h,b,lo in [
                (906,44,846,63,843,48,832),(926,43,841,80,837,52,821),
                (949,42,835,99,830,63,807),(959,42,831,103,827,64,797),
                (970,41,824,100,818,62,789),(978,39,817,95,811,57,776),
                (987,35,811,84,801,51,763),(997,32,801,69,785,43,749),
                (1004,30,789,54,768,38,742),(1008,29,767,43,752,34,740)]:
            pts=[(x,z-2),(x+4,z+.65),(w-9,h+.36),(w-1.4,h),(w,h-1.6),
                (w-1,h-6.2),(w-5,h-9.2),(.42*w+.58*b,.37*(h-8)+.63*lo),
                (b,lo),(x-2,lo+2),(x-5,z-9.5)]
            rows.append([(e*u,-k,v) for u,v in pts])
        cheek=facets('R74_FenderCheek_'+side,[m,blk,edge],rows,.52,{2:2,4:2,6:1,7:1,8:1,9:1})
        # Smooth along each swept face but retain the crease across its width.
        for f in list(cheek.data.polygons)[:-2]:f.use_smooth=True
        for ed in cheek.data.edges:
            a,b=ed.vertices
            if a%11==b%11 and a%11 in (1,3,5,6,8,9):ed.use_edge_sharp=True
        # A tapered inner flange on each side backs up the number plate.
        ribs=[]
        for k,x,z,x2,lo in [(945,39,819,30,806),(965,48,811,32,788),
             (982,47,797,32,753),(994,43,782,32,732),(1003,39,767,32,721),(1009,36,751,32,722)]:
            ribs.append([(e*a,-k,b) for a,b in [(x-8,z),(x,z),(x2+4,lo+3),(x2+1,lo),(x2-3,lo+3)]])
        facets('R74_StayWeb_'+side,blk,ribs,.56)
    # Concealed top bar, paired nuts, and ribbed drop bracket. Translate
    # the complete two-line plate as one rigid part; no re-engraving.
    offset=-17.0*Z
    for ob in list(bpy.context.scene.objects):
        if ob.name=='LicensePlate' or ob.name.startswith(('LicensePlate_Bolt_','R70_Print_','R70_PlateWasher','R70_PlatePinstripe')):
            mm(ob,lambda p:p+offset)
    c=vec([0,-1042,706])+offset
    a=math.radians(20);up=Y*math.sin(a)+Z*math.cos(a);w=np.cross(X,up)
    outline=[(-98,68),(98,68),(97,44),(86,34),(47,27),(38,-8),(32,-45),(22,-62),
             (11,-65),(-11,-65),(-22,-62),(-32,-45),(-38,-8),(-47,27),(-86,34),(-97,44)]
    slab('R70_PlateBacking',edge,c-3.6*w,X,up,5.35,border(outline,4.3),.76)
    contour=border([(-95,67),(95,67),(95,48),(90,40),(44,37),(31,32),(-31,32),(-44,37),(-90,40),(-95,48)],4)
    slab('LicensePlate_Crossmember',coat('Cast'),c-10.26*w,X,up,10.8,contour,1.05)
    # Back of the plate is visible from the wheel, including the two
    # pressing ribs and the elongated clearance between the side webs.
    for e,side in [(-1,'L'),(1,'R')]:
        rows=[]
        for d,x,b,h in [(-60,12,2,2),(-49,21,4.2,7.5),(-31,24,5,10),(-3,26,6,12),
                    (23,28,7.1,14.4),(34,31,7.2,13.5),(47,33,7,10)]:
            rows.append([c+X*(e*(x+dx*b))+up*d-w*(5.75+dy*h) for dx,dy in
                [(-1,0),(-.83,.76),(-.59,1),(.45,1),(.69,.92),(.97,.25),(1,0)]])
        facets('R74_BackingRib_'+side,blk,rows,.13)
    tab=border([(-17.8,-60),(-12.6,-79),(-8,-85),(8,-85),(12.6,-79),(17.8,-60)],4.8)
    slab('R74_LowerTongue',blk,c-6*w,X,up,5.6,tab,.85)
    tube('R74_TongueBoss',edge,c-62*up-5*w,c-62*up-10*w,6.2,.5)

def hood():
    m=MA['COL_R74_StayABS'];rim=coat('Polymer');dark=coat('WheelWell')
    # The lamp visor is a continuation of the sloping spine, with a
    # transverse break in pitch and a down-facing window before the reflector.
    rings=[]
    for k,z,h,w,lo in [
        (937,847,839,42,824),(954,847,838,47,813),(974,850.6,841,51,808),
        (1002,852.5,847.4,55.7,804),(1010,853.5,848,56,803),(1014,853,847,56,803),
        (1047,846,842,54,803),(1059,843,839,52,803.5),(1063,842,838,50.8,804)]:
        section=[(0,z),(.69*w,z-.19),(.84*w,z-1.27),(.975*w,h),(w,h-2),(w-.1,lo+4),
                 (w-1.15,lo+1.5),(w-5.3,lo),(.78*w,lo),(.65*w,lo+1.05),(0,lo+1.05)]
        rings.append([(x,-k,v) for x,v in section+ [(-x,t) for x,t in section[-2:0:-1]]])
    facets('LicensePlate_LampHousing',[m,dark,rim],rings,.76,
        {3:2,4:2,5:2,6:1,7:1,8:1,9:1,10:1,11:1,12:1,13:1,14:2,15:2,16:2})
    box('LicensePlate_ReflectorBridge',rim,(0,-1062.75,822),X,Z,98,38,6.8,4.05,.85)
    box('Reflector_Rear_Housing',m,(0,-1066.9,819.5),X,Z,92.5,31.8,6.56,3.25,.67)
    red=MA['COL_R71_Reflector']
    box('Reflector_Rear',red,(0,-1070.55,819.6),X,Z,86,27.15,3.1,2.6,.74)
    box('R74_VisorBand',rim,(0,-1066.1,837.8),X,Z,90,5.1,1.6,1.15,.27)
    box('R74_VisorStamp',m,(0,-1067.05,837.7),X,Z,36,2.26,.61,.65,.15)
    # Light source is kept unpowered, as in the daylight image.
    box('R72_TagLightSeal',rim,[0,-1033,803],X,Y,77,28,4.3,5.2,.7)
    box('R72_TagLightWindow','Banner',[0,-1033,801.1],X,Y,69,21,2.6,3.8,.47)
    box('LicensePlate_LampLens','ClearLens',[0,-1033,799.85],X,Y,72,23,3.3,4.1,.81)
    for lab,e in [('L',-1),('R',1)]:
        c=vec([e*43,-1033,803.4])
        bolt('R74_HoodFix_'+lab,c,-Z,3.68,coat('Parker'))
        rail=[]
        for y,x,z in [(961,40,846.5),(983,43,850.3),(1006,45,851.9),(1020,45,850.1),(1054,43,843.6)]:
            rail.append([(e*(x+dx),-y,z+dz) for dx,dz in [(-3,-2.2),(-2,.2),(0,.47),(1.7,.08),(3,-2.9)]])
        facets('R74_HoodLip_'+lab,m,rail,.23)

def lens_finish():
    # A thin clear outer skin with physical internal prism ribs. No camera
    # projection or texture from the motorcycle pictures is used.
    mat,shader=material('R74Clear',(.67,.731,.77,1),.1,.145,.28,.33,1.47)
    mat.name='COL_R74_SignalGlass';mat['color_revision']='r74'
    nt=mat.node_tree
    out=next(node for node in nt.nodes if node.type=='OUTPUT_MATERIAL')
    tr=nt.nodes.new('ShaderNodeBsdfTransparent')
    fres=nt.nodes.new('ShaderNodeFresnel');fres.inputs[0].default_value=1.48
    ramp=nt.nodes.new('ShaderNodeMapRange')
    ramp.inputs['To Min'].default_value=.145
    ramp.inputs['To Max'].default_value=.825
    mix=nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(fres.outputs[0],ramp.inputs[0])
    nt.links.new(ramp.outputs[0],mix.inputs[0])
    nt.links.new(tr.outputs[0],mix.inputs[1])
    nt.links.new(shader.outputs[0],mix.inputs[2])
    nt.links.new(mix.outputs[0],out.inputs[0])
    if hasattr(mat,'surface_render_method'):mat.surface_render_method='DITHERED'
    return mat

def signals():
    mould=MA['COL_R74_StayABS'];rubber=coat('Polymer');blk=coat('WheelWell')
    glass=lens_finish();metal=coat('Steel')
    base=vec([0,-889.5,855.5])
    bridge=border([(-13,-11),(-16,2),(-10,15),(9,13),(16,5),(15,-9),(8,-14),(-7,-15)],4)
    slab('LicensePlate_IndicatorBridge',blk,base,Y,Z,137,bridge,.82)
    for lab,e in [('L',-1),('R',1)]:
        axis=X*e
        turned('R72_TurnBoot_'+lab,[mould,blk],base,axis,[(54,13.3),(57,15.7),(62,16.43),
            (67,16.43),(70,15.1),(72,14.1),(74,13.6),(75,11.7)],48,inks={4:1,5:1,6:1})
        turned('Indicator_Rear_Bridge_'+lab,rubber,base,axis,
            [(65,8.6),(69,12.7),(75,13.4),(76.8,12),(77,10.33),(96.3,10.3),(99.2,9.1)],40)
        angles=np.arange(48)*math.tau/48
        collar=[]
        for x,cy,ry,rz in [(95.2,0,9.7,9.7),(101,0,10.44,10.44),(110,.5,10.2,10.3),
                (114.4,2.7,10.1,10.7),(118.6,5.76,9.9,12.1),(121.2,7.7,9.9,13.2),
                (125,7.8,9.45,12.6),(130,7.6,8.3,10.3)]:
            collar.append(base+axis*x+np.outer(ry*np.cos(angles)+cy,Y)+np.outer(rz*np.sin(angles),Z))
        loft('Indicator_Rear_Stem_'+lab,rubber,collar)
        for j in range(5):
            d=77.8+4.65*j
            turned('R74_StalkRidge_'+lab+str(j),[rubber,mould],base,axis,
                [(d,9.94),(d+.43,11.7),(d+1.34,12.25),(d+2.5,12.22),(d+3.08,11.2),(d+3.4,9.93)],32,inks={2:1})
        # Squared heel, a shallow domed centre and an almond tip. The
        # seam sweeps forward at its outboard end to present a thin profile.
        def ring(f,d):
            pts=[]
            for t in np.arange(64)*math.tau/64:
                t0=math.cos(t);s=math.sin(t)
                u=36.8*t0*f
                if t0<-.74:u+=3.2*f*((-t0-.74)/.26)**2
                z=16.7*(1-.264*t0)*s*f+.056*u
                p=4.5-.147*u-.0048*u*u
                pts.append((e*(155.5+u),base[1]-p+d,base[2]+z))
            return vec(pts)
        loft('Indicator_Rear_Housing_'+lab,[mould,rubber,metal],
             [ring(f,d) for f,d in [(.17,23),(.4,21.6),(.61,18),(.86,10.5),(.975,5.2),
                (1.025,2.25),(1.027,.27),(1.01,-.2),(.977,-.3),(.94,.4),(.84,1.2),(.71,1.7),(.56,1.76),(.36,1.87),(.14,1.92)]],
            inks={4:1,5:1,6:1,7:2,8:2,9:2,10:2,11:2,12:2,13:2,-1:2})
        loft('Indicator_Rear_Lens_'+lab,glass,
             [ring(f,d) for f,d in [
                (.038,-14.22),(.09,-14.14),(.28,-13.7),(.52,-12.43),(.72,-10.27),(.865,-7.72),
                (.98,-3.5),(1.009,-.94),(1.002,.62),(.96,.47),(.963,-1.03),(.937,-3.25),
                (.821,-7.01),(.682,-9.44),(.50,-11.42),(.26,-12.61),(.09,-12.98),(.038,-12.99)]])
        loft('R74_RearBezel_'+lab,metal,[ring(f,d) for f,d in
             [(.966,.5),(.966,-1.62),(.925,-2.62),(.875,-2.9),(.868,.52)]],loop=True)
        # Slightly inset bulb and a ribbed silver cup seen through the glass.
        p=base+axis*148-5.1*Y-1.16*Z
        turned('Indicator_Rear_Bulb_'+lab,['Tangerine','WarmAlloy'],p,-Y,
            [(-3.8,6.4),(-1.47,7.6),(.9,7.68),(1.48,8.88),(3.69,9.14),(5.81,8.49),(7.31,6.35),(8.1,3.87),(8.42,2.45)],48,inks={0:1,1:1,2:1})
        for j,u in enumerate([-27,-24,-21,-18,6,9,12,15,18,21,24,27,30]):
            h=13.1*math.sqrt(1-(u/33.7)**2)*(1-.26*u/36.8)
            pole=base+axis*(155.5+u)-Y*(4.5-.147*u-.0048*u*u-1.4)+Z*.056*u
            tube('R74_OpticalRib_'+lab+str(j),metal,pole-h*Z,pole+h*Z,.73,0,10)
        # Side fastener and rubber washer just forward of the signal boss.
        c=vec([e*57.15,-857,862.5])
        turned('R72_Fairlead_'+lab,rubber,c,axis,[(-5,6.4),(1.8,6.13),(2.9,5.43),(3.2,4.1)])
        bolt('R72_LicenseStay_'+lab,c+2.76*axis,axis,3.8,coat('Parker'))

def rear():
    assert not any(o.name.startswith('R74_FenderCheek') for o in bpy.context.scene.objects)
    centre()
    hood()
    signals()
    bpy.context.view_layer.update()
