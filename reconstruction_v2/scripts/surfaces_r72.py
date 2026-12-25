"""Shared fairing profiles and tank shoulder for the r71 parent. Units mm."""
from detail_tools_r70 import *
from owner_shell_r68 import bell

def alloy(n,rgb,metal,rough,coat=.08,grain=None):
    m,b=material('R72_'+n,(*rgb,1),metal,rough,coat,grain=grain)
    m.name='COL_R72_'+n;m['color_revision']='r72'
    return m

def colors():
    alloy('WheelWell',(.012,.015,.020),.02,.58,.02,(128,.16,.00010))
    alloy('Moulding',(.025,.029,.035),.06,.42,.075,(145,.115,.00008))
    alloy('Powder',(.016,.019,.023),.42,.355,.22,(160,.105,.00004))
    alloy('Polymer',(.008,.010,.012),.025,.53,.045,(160,.2,.000065))
    alloy('Burnish',(.267,.255,.233),.79,.33,.145,(195,.05,.000025))
    alloy('Steel',(.37,.36,.345),.86,.275,.11,(200,.03,.00002))
    alloy('Zinc',(.47,.454,.402),.76,.275,.15)
    alloy('Parker',(.072,.069,.064),.71,.385,.12)
    alloy('Cast',(.039,.044,.054),.56,.36,.11)
    alloy('Lip',(.005,.12,.50),.48,.267,.42)
def coat(key):return MA['COL_R72_'+key]

def nose():
    # Pitch the final section of the nose, not the screen, indicators or
    # fork. Use the same world field on the solid tools and lamp inserts.
    def shaped(p):
        x,y,z=p
        t=max(0,(y-654)/133)
        k=smooth((865-z)/106)
        drop=(21.0*t*t+6.8*t)*k
        return vec([x,y-.272*drop,z-drop])
    for o in list(bpy.context.scene.objects):
        if o.type!='MESH':continue
        n=o.name
        if n.startswith(('Headlight_','R71_Vane','R71_Intake','R71_Return_','R71_Duct','R71_Sill','R71_Optic','R71_Reflector','R71_UpperFlute','R71_BridgeApron')) or n in (
            'Tool_R53NoseCage','R68_NoseShoulder','R68_DuctFloor','Body_SideFairing'):
            if n.startswith('Headlight_Mount'):continue
            if not any((o.matrix_world@v.co).y>.654 and (o.matrix_world@v.co).z<.865 for v in o.data.vertices):continue
            mm(o,shaped)
    # The original main panel has a 2.2 mm skin. Keep its guard bores and
    # assign a separate material to the inside of the mould and the edge.
    main=O['Body_SideFairing']
    main.data.materials.append(coat('WheelWell'))
    main.data.materials.append(coat('Lip'))
    wall=main.modifiers['R68_Wall']
    wall.material_offset=1;wall.material_offset_rim=2
    # Return on the opening follows the live source rail. The first strip
    # nests behind the paint, rolls across the edge, then turns back into
    # the shadowed wheel well. No graphic can project through this reveal.
    ids=list(range(354,281,-8))+[i*11+10 for i in range(12,21)]
    edge=vec([main.matrix_world@main.data.vertices[i].co for i in ids])*1000
    edge=vec(run_curve(edge[1:],5))
    for e,side in [(-1,'L'),(1,'R')]:
        section=[]
        for i,(p,tan) in enumerate(zip(edge,np.gradient(edge,axis=0))):
            x,y,z=p
            d=unit([0,tan[2],-tan[1]])
            k=.18+.82*smooth(i/14)*smooth((len(edge)-1-i)/13)
            w=(23+14*bell(z,465,115)+12*bell(z,573,63))*k
            r=(14+13*bell(z,459,145))*k
            a=vec([.0,.09,.22,.45,.56,.66,.92,1,1, .9,.68,.53,.35,.14,.0])
            # section: blue rolled return, black inset and small back lip
            b=vec([-.09,.022,.048,.039,.0,-.094,-.31,-.48,-1,-1.07,-.47,-.231,-.19,-.15,-.24])
            row=p-np.outer(.84+a*w,X)+np.outer(b*r,d)
            row[:,0]*=e;section.append(row)
        mats=[coat('Lip'),coat('WheelWell'),coat('Moulding')]
        skin=loft('R72_InletReturn_'+side,mats,section,0,True)
        for f in skin.data.polygons:
            j=f.index%len(a)
            f.material_index=0 if j<=4 else 2 if j==5 else 1
        skin['construction']='Painted outboard roll with recessed wheel-well turnback'
    # The same convention for the open upper and lower edges.
    for n in ['Body_SeatSide','R68_NoseShoulder','R68_DuctFloor']:
        o=O[n];m=o.modifiers.get('R68_Wall')
        if m:
            m.material_offset=len(o.data.materials)
            o.data.materials.append(coat('WheelWell'))

def tank():
    o=O['Body_Tank'];me=o.data
    assert len(me.vertices)==378 and me==O['Tool_TankR47SurfaceNormals'].data
    # Move the high shoulder forward and round off the rear dome. Leave
    # the entire filler land and the mounting rim in the original frame.
    for v in me.vertices:
        i,j=divmod(v.index,18)
        x,y,z=vec(v.co)*1000
        # The nose of the tank passes under the cockpit cheek. Keep the
        # last five stations intact and blend back over three stations.
        a=smooth((i-1)/3)*smooth((16-i)/3)*smooth((244-y)/76)
        flank=smooth((j-2)/4)*smooth((12-j)/3)
        back=bell(y,-77,83);front=bell(y,194,86)
        land=smooth((math.hypot(x,y-140)-83)/42)
        dx=(4*front-12.6*back-6.3*bell(y,37,65))*flank
        dx+=a*{5:-2,6:-3.5,7:-5,8:-1,9:4.8,10:2.5}.get(j,0)
        dy=(13.5*bell(y,71,109)+7*front+5*back)*flank
        dz=(-13.4*back-3.3*bell(y,21,65)+5.5*front)*smooth((12-j)/4)
        dz+=(-5.3*bell(j,6,1.85)+4.6*bell(j,8.6,1.42))*flank
        v.co+=Vector((a*land*.001*vec([dx,dy,dz])).tolist())
    cr=me.attributes.get('crease_edge')
    if cr:
        for ed in me.edges:
            i,j=ed.vertices
            if 3<=i%18<=9 and 3<=j%18<=9:cr.data[ed.index].value*=.32
    me.update()
