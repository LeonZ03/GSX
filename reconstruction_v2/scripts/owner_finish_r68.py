"""Ink adjustments on the actual paint materials. Keep the r67 packed images.
All silhouette masks here are original single-channel graphic artwork; no photo
is loaded or copied into these extra masks. Pixel coordinates use IMG 62/69.
"""
import bpy, numpy as np
from owner_shell_r68 import MA,O
from color_owner_r67 import mathn,mix,projection,position,combine,rectuv,BLUE,BLACK,WHITE,YELLOW
def surface(name):
    nt=MA['COL_R67_'+name].node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    return nt,bs
def ink(nt,name,uv,k,polys):
    width,height=(1280,1706) if k==62 else (1706,1280)
    # Store only the bounding rectangle of this print. The local stencil is
    # packed with the native document and remains independent of the photo.
    corners=np.array([p for poly in polys for p in poly])
    x0,y0=np.floor(corners.min(axis=0)).astype(int)-2
    x1,y1=np.ceil(corners.max(axis=0)).astype(int)+2
    size=3
    w=int((x1-x0)*size);h=int((y1-y0)*size)
    yy,xx=np.mgrid[:h,:w].astype('f')
    xx=x0+(xx+.5)/size;yy=y1-(yy+.5)/size
    mask=np.zeros((h,w),bool)
    for p in polys:
        f=np.zeros_like(mask)
        for (a,b),(c,d) in zip(p,p[1:]+p[:1]):
            if d==b:continue
            f^=((yy>b)!=(yy>d))&(xx<((c-a)*(yy-b)/(d-b)+a))
        mask|=f
    rgba=np.ones((h,w,4),dtype='f')
    rgba[:,:,3]=mask
    im=bpy.data.images.new('INK_r68_'+name,width=w,height=h,alpha=True)
    im.pixels.foreach_set(rgba.ravel());im.update();im.pack()
    coords=rectuv(nt,uv,float(x0/width),float(1-y1/height),float((x1-x0)/width),float((y1-y0)/height))
    node=nt.nodes.new('ShaderNodeTexImage');node.image=im;node.extension='CLIP'
    nt.links.new(coords,node.inputs['Vector'])
    return node.outputs['Alpha']
def tex(nt,im,uv):
    n=nt.nodes.new('ShaderNodeTexImage');n.image=im;n.extension='CLIP'
    nt.links.new(uv,n.inputs['Vector']);return n.outputs
def bounded(nt,sp,a,lo,hi):
    return mathn(nt,'MULTIPLY',mathn(nt,'GREATER_THAN',sp.outputs[a],lo),mathn(nt,'LESS_THAN',sp.outputs[a],hi))
def finish():
    nt,bs=surface('Livery_main')
    p,sp=position(nt);uv=projection(nt,p,62)
    # Keep the unique owner's small right-side sign, but remove the
    # headlights/guard reflections and the old white ghost under MOTUL.
    base=bs.inputs['Base Color'].links[0].from_socket
    right=mathn(nt,'GREATER_THAN',sp.outputs[0],0)
    rightcol=mix(nt,BLUE,base,mathn(nt,'MULTIPLY',bounded(nt,sp,1,.483,.599),bounded(nt,sp,2,.635,.736)))
    mark=ink(nt,'UKI',uv,62,[
      [(754,940),(790,906),(824,904),(789,932),(788,936),(796,941),(809,943),(818,941),(824,936),(841,905),(870,904),(853,946),(847,956),(839,962),(830,965),(813,965),(792,959),(769,949)],
      [(877,906),(905,906),(897,937),(932,922),(973,939),(916,957),(939,1014),(902,994),(890,959),(882,980),(855,971)],
      [(983,944),(1016,957),(958,1021),(944,1013)]])
    rightcol=mix(nt,rightcol,WHITE,mark)
    # Lower body follows the descending graphite wedge and angled white
    # border. Print sits within the white field, on the shield itself.
    dark=ink(nt,'Keel',uv,62,[[(628,1191),(792,1080),(854,1097),(884,1139),(934,1187),(974,1219),(951,1243),(618,1230)]])
    rightcol=mix(nt,rightcol,BLACK,dark)
    wedge=ink(nt,'KeelWhite',uv,62,[[(684,1203),(746,1152),(960,1214),(854,1220),(748,1214)]])
    rightcol=mix(nt,rightcol,(.83,.85,.82,1),wedge)
    pin=ink(nt,'KeelKeyline',uv,62,[[(753,1161),(898,1202),(910,1212),(896,1204),(753,1164)],[(755,1177),(716,1210),(714,1209),(752,1175)]])
    rightcol=mix(nt,rightcol,BLACK,pin)
    yellow=ink(nt,'KeelYellow',uv,62,[[(650,1205),(675,1186),(684,1190),(712,1166),(732,1165),(709,1185),(693,1190),(677,1205)]])
    rightcol=mix(nt,rightcol,(.98,.72,.006,1),yellow)
    # Retain both original embedded typographic sources, avoiding resampling.
    label=next(n.image for n in nt.nodes if n.type=='TEX_IMAGE' and n.image.name.startswith('suzuki_black'))
    mtl=next(n.image for n in nt.nodes if n.type=='TEX_IMAGE' and n.image.name.startswith('motul'))
    sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(uv,sep.inputs[0])
    u=mathn(nt,'SUBTRACT',mathn(nt,'MULTIPLY',sep.outputs[0],1280),773)
    v=mathn(nt,'ADD',mathn(nt,'SUBTRACT',mathn(nt,'MULTIPLY',sep.outputs[1],1706),1706-1190),mathn(nt,'MULTIPLY',u,.20))
    tx=tex(nt,label,combine(nt,mathn(nt,'DIVIDE',u,85),mathn(nt,'DIVIDE',v,18)))
    rightcol=mix(nt,rightcol,tx['Color'],tx['Alpha'])
    tx=tex(nt,mtl,rectuv(nt,uv,995/1280,1-941/1706,48/1280,18/1706))
    rightcol=mix(nt,rightcol,tx['Color'],tx['Alpha'])
    # Keep the 250R / GoPro / SUZ print and the black lower field of IMG69.
    leftcol=mix(nt,base,BLACK,mathn(nt,'LESS_THAN',sp.outputs[2],.252))
    leftcol=mix(nt,leftcol,base,bounded(nt,sp,2,.225,.37))
    nt.links.new(mix(nt,leftcol,rightcol,right),bs.inputs['Base Color'])
    metallic=bs.inputs['Metallic'].links[0].from_socket
    mt=mix(nt,(.52,.52,.52,1),(.07,.07,.07,1),mathn(nt,'MAXIMUM',mark,wedge))
    nt.links.new(mix(nt,metallic,mt,right),bs.inputs['Metallic'])
    # Keep the front yellow slash strictly on the cheek below the eyebrow.
    nt,bs=surface('NoseBlue');p,sp=position(nt)
    u=mathn(nt,'ABSOLUTE',sp.outputs[0])
    f=mathn(nt,'MULTIPLY',mathn(nt,'GREATER_THAN',sp.outputs[1],.65),bounded(nt,sp,2,.766,.862))
    point=mathn(nt,'ADD',mathn(nt,'MULTIPLY',mathn(nt,'SUBTRACT',u,.146),.50),.776)
    edge=mathn(nt,'GREATER_THAN',sp.outputs[2],mathn(nt,'SUBTRACT',.774,mathn(nt,'MULTIPLY',mathn(nt,'SUBTRACT',u,.146),.16)))
    f=mathn(nt,'MULTIPLY',f,mathn(nt,'MULTIPLY',edge,mathn(nt,'LESS_THAN',sp.outputs[2],point)))
    f=mathn(nt,'MULTIPLY',f,mathn(nt,'LESS_THAN',u,.187))
    nt.links.new(mix(nt,BLUE,(.95,.82,.001,1),f),bs.inputs['Base Color'])
    # The visor should read through to the instrument surround.
    nt,bs=surface('OwnerWindscreen');bs.inputs['IOR'].default_value=1.405
    bs.inputs['Coat Weight'].default_value=.12
    nt,bs=surface('Amber');bs.inputs['Transmission Weight'].default_value=.06
    bs.inputs['Base Color'].default_value=(1,.237,.006,1)
    nt,bs=surface('BlackPlastic');bs.inputs['Coat Weight'].default_value=.04
    # Make the inner mask matte to suppress a false silver rim at oblique
    # angles, and keep its original boolean optics in place.
    m=MA['COL_R67_BlackPlastic'].copy();m.name='COL_R68_OpticSurround'
    b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value=.53;b.inputs['Specular IOR Level'].default_value=.28
    O['Headlight_InnerMask'].data.materials[0]=m
    # Dashboard face: deeper graphite. Avoid a bright rectangle behind glass.
    for n in ['Cockpit_R65_HoodBack','Dashboard_CowlRim','Dashboard_Bezel']:
        O[n].data.materials[0]=MA['COL_R67_BlackPlastic']
