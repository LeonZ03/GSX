"""Instrument readout drafted in the local coordinates of the r71 LCD.
Based on the reverse-lit GSX250R in the Suzuki brochure, p.6. The clock,
fuel, and odometer readings are illustrative. No speed simulation."""
from surfaces_r72 import *
from livery_r72 import mask
from color_owner_r67 import mathn,combine,vecdot,position

def layout():
    out=[]
    def poly(xy,value=1):out.append((vec(xy),value))
    def block(x,y,w,h,lean=0,value=1):
        poly([(x-w*.5-lean,y-h*.5),(x+w*.5-lean,y-h*.5),(x+w*.5+lean,y+h*.5),(x-w*.5+lean,y+h*.5)],value)
    def digit(x,y,n,h,w,slant=.073):
        def hor(t):
            f=min(.134,.205*w/h)
            return [(f,t),(.18,t+f*.44),(.82,t+f*.44),(1-f,t),(.811,t-f*.44),(.19,t-f*.44)]
        def vert(u,v):
            return [(u,v+.034),(u+.092,v+.102),(u+.092,v+.401),(u,v+.47),(u-.092,v+.401),(u-.092,v+.102)]
        bars=[hor(.939),vert(.904,.497),vert(.904,.003),hor(.061),vert(.096,.003),vert(.096,.497),hor(.5)]
        for j in ['012345','12','01346','01236','1256','02356','023456','012','0123456','012356'][int(n)]:
            a=vec(bars[int(j)])-.5
            poly(np.column_stack([x+w*a[:,0]+slant*h*a[:,1],y+h*a[:,1]]))
    # Fine characters are built from solid pixel rows. The stroke spacing
    # is deliberately independent of the seven-segment block lettering.
    letters={
        'A':'699F999','B':'E99E99E','C':'7888887','D':'E99999E','E':'F88E88F','F':'F88E888','G':'788B997',
        'H':'999F999','I':'E44444E','K':'99ACA99','L':'888888F','M':'9FF9999','N':'9DDDBB9','O':'6999996',
        'P':'E99E888','R':'E99EA99','S':'788611E','T':'F444444','U':'9999996','V':'9999966','X':'9996999',
        '0':'6999996','1':'2622227','2':'E11168F','3':'E11611E','4':'999F111','5':'F88E11E','6':'688E996',
        '7':'F112244','8':'6996996','9':'6997116','/':'1122448',' ':'0000000','-':'000F000'}
    def label(s,x,y,h):
        step=h/7
        for i,c in enumerate(s):
            for j,b in enumerate(letters[c]):
                for k in range(4):
                    if int(b,16)&(8>>k):block(x+(i*5+k+.125*(6-j))*step,y+(3-j)*step,step*1.04,step*1.035)
    # Arc tach scale and its non-illuminated right-hand end.
    for i in range(61):
        x=-51.4+1.7*i
        y=18.6+1.2*(1-(x/53)**2)
        block(x,y+(2.67 if not i%5 else 1.8),.51 if i%5 else .85,3.1 if i%5 else 4.85,-.08)
        if i<7:block(x,y+2.02,.93,4.85,-.11)
        if not i%5:label(str(i//5),x-(.75 if i<50 else 1.73),y-2.46,2.42)
    for i in range(6):block(39.8+2.1*i,23.95,.96,.88,-.31)
    label('X1000R/MIN',-53,12.41,1.97)
    poly([(-54,10.55),(-12,10.55),(-8,12.4),(53,12.4),(53,11.92),(-8,11.92),(-12,10.03),(-54,10.03)])
    # Main speed, clock, ODO and gear use different heights and widths.
    digit(-17,-6.2,0,26,16.8)
    label('KM/H',-6.91,-16.69,3.05)
    for j,n in enumerate('1234'):
        digit(-3.3+5.75*j+1.69*(j>=2),5.95,n,7.47,4.53)
    for y in (4.39,7.04):block(6.1,y,.94,.98)
    poly([(-6,.37),(18,.37),(21.75,10.48),(22.36,10.48),(18.61,-.08),(-6,-.08)])
    digit(30.9,3.07,0,14.34,9.41)
    label('GEAR',25.4,-6.55,2.33)
    block(16.3,-8.62,45.6,.43)
    label('ODO',-4.84,-12.45,2.2)
    for j,n in enumerate('000000'):digit(5.29+5.7*j,-17.34,n,7.4,4.46)
    block(-31.5,-21.9,42.8,.51)
    block(22.9,-24.99,60.6,.41)
    label('AVG',-51,-24.3,1.9)
    # Bowed five-cell fuel stack and the filler icon.
    label('F',50.4,8.99,3.11);label('E',50.4,-20.27,3.09)
    for j in range(5):
        x=44.63-.19*(j-2)**2
        block(x,-17.98+5.96*j,5.56,5.04,(2-j)*.089)
    block(50.55,3.45,2.89,4.1);block(50.54,4.04,1.65,1.63,0,0)
    block(50.53,1.36,3.84,.64);block(52.79,2.22,.61,2.69);block(52.51,4.03,.64,1.6,-.47)
    return out

def power(m,dial):
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    ctrl=bs.inputs['Emission Strength']
    ctrl.default_value=2.7
    driver=ctrl.driver_add('default_value').driver;driver.type='AVERAGE'
    var=driver.variables.new();var.name='intensity';var.type='SINGLE_PROP'
    var.targets[0].id=dial;var.targets[0].data_path='["Backlight"]'
    return bs

def backlight():
    dial=O['Dashboard']
    dial['Backlight']=2.7;dial.id_properties_ui('Backlight').update(min=0.,max=8.,soft_max=5.,default=2.7,description='LCD and neutral telltale. 0 = power off')
    screen=O['Dashboard_LCD'];m=alloy('NegativeLCD',(.007,.009,.022),.055,.36,.025)
    screen.data.materials[0]=m
    bs=power(m,dial);nt=m.node_tree;bs.inputs['Specular IOR Level'].default_value=.062
    im,low,span=mask('Instruments',layout(),20)
    p,sp=position(nt);v=unit([0,.55,.835]);center=vec([0,.4968,.9622])
    t=vecdot(nt,p,v,-float(np.dot(center,v)))
    def axis(p,i):return mathn(nt,'DIVIDE',mathn(nt,'SUBTRACT',p,float(low[i])),float(span[i]))
    uv=combine(nt,axis(sp.outputs[0],0),axis(t,1))
    nd=nt.nodes.new('ShaderNodeTexImage');nd.image=im;nd.extension='CLIP';nd.interpolation='Linear'
    nt.links.new(uv,nd.inputs[0]);nd.label='GSX250R LCD segments'
    gl=nt.nodes.new('ShaderNodeMixRGB')
    gl.inputs[1].default_value=(.0044,.0061,.018,1);gl.inputs[2].default_value=(.799,.88,1.,1)
    nt.links.new(nd.outputs['Alpha'],gl.inputs[0]);nt.links.new(gl.outputs[0],bs.inputs['Emission Color'])
    for n,c in [('R71_DashIcon_L1_0N',(.007,.846,.048,1)),('Dashboard_IndicatorWindow_-1_1',(.001,.035,.002,1))]:
        m=alloy('Neutral'+('Mark' if n.startswith('R71') else 'Lens'),(.004,.016,.009),0,.36)
        O[n].data.materials[-1]=m;power(m,dial).inputs['Emission Color'].default_value=c

    dial.update_tag()
    bpy.context.scene.frame_set(bpy.context.scene.frame_current)
