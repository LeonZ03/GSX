"""Small finishing pass after full r72 inspection. No scene setup or save."""
from surfaces_r72 import *
from color_owner_r67 import mathn,combine,position,mix
from owner_finish_r68 import tex
from tail_and_hardware_r70 import _relief

def right_badge():
    o=O['Body_SideFairing'];orig=o.data.materials[0]
    assert orig.name=='COL_R72_FactorySide'
    orig.use_fake_user=True
    m=orig.copy();o.data.materials[0]=m
    m.name='COL_R73_Side';m['color_revision']='r73'
    nt=m.node_tree
    # Remove the r72 rectangular window to the older photo-projected layer.
    # Keep the low belly graphics. Only sample the transparent logo itself.
    root=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    old=root.inputs['Base Color'].links[0].from_node
    field=old.inputs[1].links[0].from_node
    gate=field.inputs[0].links[0].from_node
    assert gate.type=='MATH' and gate.operation=='MAXIMUM'
    assert gate.inputs[0].links[0].from_node.operation=='LESS_THAN'
    nt.links.remove(gate.inputs[1].links[0]);gate.inputs[1].default_value=0.0
    _,sp=position(nt);x,y,z=[sp.outputs[i] for i in range(3)]
    def op(k,a,b):return mathn(nt,k,a,b)
    u=op('DIVIDE',op('SUBTRACT',y,.416),.080)
    v=op('DIVIDE',op('SUBTRACT',z,.593),.0288)
    badge=tex(nt,bpy.data.images['motul.png'],combine(nt,u,v))
    factor=op('MULTIPLY',op('GREATER_THAN',x,0.),badge['Alpha'])
    nt.links.new(mix(nt,old.outputs[0],badge['Color'],factor),root.inputs['Base Color'])
    metallic=root.inputs['Metallic'].links[0].from_socket
    nt.links.new(mix(nt,metallic,(.08,.08,.08,1),factor),root.inputs['Metallic'])
    # Inset the two ends of the small 250R transfer within the sloping rim.
    label=next(n for n in nt.nodes if n.type=='TEX_IMAGE' and n.image.name=='INK_r72_Left250R')
    xy=label.inputs['Vector'].links[0].from_node
    assert xy.type=='COMBXYZ'
    height=xy.inputs[1].links[0].from_node
    sub=height.inputs[0].links[0].from_node
    assert sub.operation=='SUBTRACT'
    nt.links.new(op('SUBTRACT',z,op('MULTIPLY',op('SUBTRACT',y,.514),.121)),sub.inputs[0])

def chain_support():
    # Outside the chain run: deep tapered return with a long moulded slot,
    # bridging two small tabs on top of the swingarm.
    p=border([(-737,459),(-708,417),(-679,387),(-661,359),(-632,357),(-624,371),
              (-600,384),(-502,401),(-433,402),(-394,375),(-381,364),(-354,364),
              (-339,412),(-316,452),(-369,459),(-564,453),(-686,459)],6.5,5)
    slot=border([(-678,438),(-648,411),(-623,404),(-503,421),
        (-442,435),(-423,443),(-601,445)],6.5,5)
    _relief('R73_ChainSupport',coat('WheelWell'),vec([-121.8,0,0]),Y,Z,[p,slot],6.8,0)
    for name,y,z in [('Front',-369,366),('Rear',-647,360)]:
        prefix='R73_ChainSeat'+name
        box(prefix,coat('Moulding'),[-123.1,y,z+6.2],Y,Z,26,24.5,14,5.6,.78)
        turned(prefix+'Grommet',coat('Polymer'),[-129.6,y,z+9],-X,[(-1,7.15),(1.,8.26),(2.1,7.61),(2.3,6.2)],32)
        bolt(prefix+'Bolt',[-131.6,y,z+9],-X,5.71,coat('Zinc'))

def markers():
    # Lay the ink in the tangent planes of the two switch bezels. A radial
    # offset alone can hide the outboard corners inside the housing.
    for e in [-1,1]:
        axis=unit([e*.922,-.385,-.04])
        c=vec([e*199,392.6,924])
        z=unit(Z-axis*(Z@axis));rear=unit(np.cross(axis,z))*e
        def radial(t):return z*math.cos(t)+rear*math.sin(t)
        def up(t):return z*math.sin(t)-rear*math.cos(t)
        def flatten(n,old,ang,r0,r1,shift):
            def f(p):
                d=p-c
                return c+axis*(d@axis)+up(ang)*(d@up(old)+shift)+radial(ang)*(d@radial(old)-r0+r1)
            mm(O[n],f)
        if e<0:
            for j in (-1,1):flatten('R72_LegendLArrow'+str(j),.754,.965,30.49,30.42,6.5)
        else:
            for j in range(3):flatten('R72_IconRBeam'+str(j),.681+.046*j,1.02,30.38,30.55,4.48+1.18*(1-j))
            flatten('R72_LegendRLight',.734,1.02,30.4,30.55,4.53)
            for name in ('0O','1F','2F'):flatten('R72_Off_'+name,.747,1.02,30.36,30.48,4.55)
