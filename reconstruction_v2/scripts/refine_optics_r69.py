"""Second pass on the colour model. Use once on r68, before any render caches.
Dimensions in mm. Shared optical coordinates keep both brows and opening tools
registered. Design is inferred from IMG 66, 62, 69 and 70, not measured optics.
"""
import bpy, numpy as np, math
from owner_shell_r68 import vec,lerp,mm,smooth,O,MA,lathe
from owner_finish_r68 import surface,tex
from color_owner_r67 import position,mix,mathn,combine,BLUE,BLACK,WHITE
from mathutils.bvhtree import BVHTree

def lamp_field(p):
    x,y,z=p
    a=abs(x)
    # Broad lens cheeks, a rounder chin and a small taper into the brow.
    # Leave the outboard lip of the cowl and the glass seat untouched.
    # The side lens and both caps of its aperture tool require the same
    # affine map throughout their footprint. A curved map folds the caps.
    wing=.153*(175-a)*(1-smooth((a-182)/18))
    offset=min(.274*a,wing)
    offset*=1-smooth((z-881)/22)
    offset*=1-smooth((a-85)/36)*(1-smooth((z-738)/27))
    return vec([x+(offset if x>=0 else -offset),y,z])

def prism(o,pitch,depth,rough,color=None,metal=None):
    mat=o.data.materials[0].copy();mat.name='COL_R69_'+o.name
    o.data.materials[0]=mat
    nt=mat.node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    _,sp=position(nt)
    v=mathn(nt,'ADD',sp.outputs[0],mathn(nt,'MULTIPLY',sp.outputs[2],-.075))
    phase=mathn(nt,'MULTIPLY',v,math.tau/pitch)
    height=mathn(nt,'SINE',phase)
    b=nt.nodes.new('ShaderNodeBump')
    b.inputs['Distance'].default_value=depth;b.inputs['Strength'].default_value=.47
    nt.links.new(height,b.inputs['Height']);nt.links.new(b.outputs[0],bs.inputs['Normal'])
    bs.inputs['Roughness'].default_value=rough
    if color:bs.inputs['Base Color'].default_value=color
    if metal is not None:bs.inputs['Metallic'].default_value=metal
    return bs

def reflector():
    # A ribbed cast reflector. Preserve the six original reflector stations
    # and rim boundary, with narrow folded highlights inside each sector.
    o=O['Headlight_Reflector']
    assert len(o.data.vertices)==121
    p=vec([v.co[:] for v in o.data.vertices])*1000
    mat=o.data.materials[0]
    verts=[];faces=[]
    for j,ring in enumerate(p[:-1].reshape(6,20,3)):
        for i in range(20):
            a,b=ring[i],ring[(i+1)%20]
            for t in (0,.19,.34,.57,.80,.91):
                h=lerp(a,b,t)
                h[1]-=(0,.47,.48,.29,.12,0)[j]*(1-math.cos(4*math.pi*t))*.5*min(1.,np.linalg.norm(a-b)/13)
                verts.append(h*.001)
    for j in range(5):
        for i in range(120):
            a=j*120+i;b=j*120+(i+1)%120
            faces.append((a,a+120,b+120,b))
    verts.append(p[-1]*.001)
    faces.extend((600+i,720,600+(i+1)%120) for i in range(120))
    me=bpy.data.meshes.new('R69_FlutedReflector')
    me.from_pydata(verts,[],faces);me.update();me.materials.append(mat)
    o.data=me
    prism(o,.0067,.00065,.145,(.54,.57,.61,1),.93)
    # Keep the lamp dark inside and delineate the central socket.
    O['Headlight_FilamentShield'].data.materials[0]=MA['COL_R67_Graphite']
    bs=prism(O['Headlight_Lens'],.0086,.000175,.036,(.88,.91,.95,1))
    bs.inputs['Coat Weight'].default_value=.14
    bs.inputs['IOR'].default_value=1.38
    for lab in ('L','R'):
        prism(O['Headlight_PositionLens_'+lab],.0042,.0002,.08)
        # Silvered interior of the front turn signal. Separate amber bulb.
        o=O['Indicator_Base_'+lab]
        o.data.materials.append(MA['COL_R67_Chrome'])
        o.data.polygons[-1].material_index=1
        bs=prism(O['Indicator_'+lab],.0033,.00018,.115)
        bs.inputs['Transmission Weight'].default_value=.82
        bs.inputs['IOR'].default_value=1.4
        bs.inputs['Coat Weight'].default_value=.24

def fender():
    o=O['Fender_Front'];me=o.data
    assert len(me.vertices)==143
    # Continuous, rounded lip in plan and elevation, with lateral shoulders
    # falling away from the crown. No pressure on the skirt mounting rows.
    for i,y,z,dy,dz in [(9,794,628,3,27),(10,837,612,11,19),
                         (11,862,599,18,12),(12,874,592,23,10)]:
        for j in range(11):
            v=me.vertices[11*i+j]
            u=v.co.x/me.vertices[11*i+10].co.x
            v.co.y=(y-dy*u**2)*.001
            v.co.z=(z-dz*(.73*u**2+.27*u**4))*.001
    me.update();bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    tree=BVHTree.FromObject(o,dg)
    for s,lab in [(1,'R'),(-1,'L')]:
        p,n,_,_=tree.ray_cast((s*.18,.648,.561),(-s,0,0),.134)
        assert p is not None
        if n.x*s<0:n=-n
        key='R69_FenderFastener_'+lab
        lathe(key,'GlossBlack',p*1000,n,[(-1.7,5),(-.5,7.2),(.7,7.2),(1.35,6.4)],32)
        lathe(key+'_Steel','Steel',p*1000,n,[(.95,4.4),(1.4,5.4),(2.5,5.4),(3.3,4.6),(3.3,2)],32)
        lathe(key+'_Hex','BlackPlastic',p*1000,n,[(3.1,1.97),(3.42,1.95)],6)

def livery():
    # Full logo across the lower port field. Use the actual body coordinates
    # so the lowest strokes no longer land partly on the lip or outside it.
    white=next(im for im in bpy.data.images if im.name.startswith('suzuki_white'))
    nt,bs=surface('Livery_main')
    _,sp=position(nt)
    x,y,z=sp.outputs[0],sp.outputs[1],sp.outputs[2]
    u=mathn(nt,'DIVIDE',mathn(nt,'SUBTRACT',.336,y),.204)
    v=mathn(nt,'DIVIDE',mathn(nt,'SUBTRACT',z,.229),.038)
    tx=tex(nt,white,combine(nt,u,v))
    field=mix(nt,BLACK,WHITE,tx['Alpha'])
    old=bs.inputs['Base Color'].links[0].from_socket
    left=mathn(nt,'LESS_THAN',x,0)
    cutoff=mathn(nt,'ADD',.243,mathn(nt,'MULTIPLY',y,.235))
    low=mathn(nt,'MULTIPLY',left,mathn(nt,'LESS_THAN',z,cutoff))
    nt.links.new(mix(nt,old,field,low),bs.inputs['Base Color'])
    # Correct the tail lettering on both sides, away from the pillion seam.
    nt,bs=surface('TailWordmark');_,sp=position(nt)
    x,y,z=sp.outputs[0],sp.outputs[1],sp.outputs[2]
    u=mathn(nt,'DIVIDE',mathn(nt,'ADD',y,.704),.190)
    z0=mathn(nt,'SUBTRACT',.753,mathn(nt,'MULTIPLY',mathn(nt,'ADD',y,.514),.63))
    v=mathn(nt,'DIVIDE',mathn(nt,'SUBTRACT',z,z0),.035)
    side=mathn(nt,'GREATER_THAN',x,0)
    s=mathn(nt,'ADD',mathn(nt,'MULTIPLY',side,u),mathn(nt,'MULTIPLY',mathn(nt,'SUBTRACT',1,side),mathn(nt,'SUBTRACT',1,u)))
    tx=tex(nt,white,combine(nt,s,v))
    nt.links.new(mix(nt,BLUE,tx['Color'],tx['Alpha']),bs.inputs['Base Color'])

def apply():
    for o in list(bpy.context.scene.objects):
        if o.type=='MESH' and (o.name=='Tool_R53NoseCage' or o.name.startswith('Tool_R53PositionOpening_')
            or (o.name.startswith('Headlight_') and not o.hide_render)):
            mm(o,lamp_field)
    reflector();fender();livery()
    bpy.context.view_layer.update()
