"""Resection of the upper fairing, with a common optical datum for the lens,
apertures and their reflectors. Parent r69, length units mm. No save."""
from detail_tools_r70 import *
def optical(p):
    x,y,z=p
    return vec([x,y-.411*(z-711),z])

def glass(p):
    x,y,z=p
    return vec([x,y-73.569+.204*(z-890),z-.159*(z-890)])

def fairing(p):
    x,y,z=p
    t=smooth((y-478)/210)
    # Taper back to the fixed lower joint and spread the angle between
    # the rear black return and the upper lens edge.
    if z<889:d=optical(p)-p
    else:d=glass(p)-p
    q=p+t*d
    q[2]-=smooth((y-238)/177)*(1-t)*smooth((z-810)/106)*26
    q[0]-=np.sign(x)*smooth((abs(x)-179)/34)*smooth((z-805)/85)*9.7
    return q

def indices(me,start,h,w):
    uses={}
    for i,f in enumerate(me.polygons[start:start+(h-1)*(w-1)]):
        for vi in f.vertices:uses.setdefault(vi,set()).add(i)
    lookup={tuple(sorted(fs)):vi for vi,fs in uses.items()}
    return np.array([[lookup[tuple(sorted(r*(w-1)+c for r in (i-1,i) for c in (j-1,j) if 0<=r<h-1 and 0<=c<w-1))]
                       for j in range(w)] for i in range(h)])

def crease_panels():
    # Split the two facets of the black dash cheek along a diagonal spine.
    # Carry this line through the blue side down to the lower lantern corner.
    ob=O['Tool_R53NoseCage'];me=ob.data
    for o in (ob,O['Body_NoseAssembly']):
        o.data.materials.append(mat('Cushion'))
    a=vec([v.co[:] for v in me.vertices])*1000
    cr=me.attributes['crease_edge']
    keys={tuple(sorted(e.vertices)):e.index for e in me.edges}
    def hard(v,w,amount):cr.data[keys[tuple(sorted((v,w)))]].value=amount
    for k,sign in enumerate([1,-1]):
        base=k*264;ret=indices(me,base+184,9,11);side=indices(me,base+104,9,11)
        for i in range(3,9):
            # The parting line runs from just below the high fold at the
            # back to the forward tip of the dark insert at the flasher.
            fac=[0,0,0,.125,.145,.18,.31,.478,.688][i]
            p=a[ret[i,0]];q=a[ret[i,5]]
            ridge=lerp(p,q,fac)+vec([sign*4.15,0,0])
            a[ret[i,1]]=lerp(p,ridge,.27)+[sign*.62,0,0]
            a[ret[i,2]]=ridge
            a[ret[i,3]]=lerp(ridge,q,.76)+[sign*.62,0,0]
            a[ret[i,4]]=lerp(ridge,q,.926)+[-sign*.54,0,0]
            if i>=5:
                for j in range(2):me.polygons[base+184+10*(i-1)+j].material_index=2
            hard(ret[i-1,2],ret[i,2],.83 if i>=5 else .48)
            hard(ret[i-1,5],ret[i,5],.84)
        for i in range(1,8):
            # Inset the flasher pocket below the diagonal break.
            amp=[0,.2,.71,1,1,.82,.54,.27,0][i]
            q=a[side[i,5]]
            r=a[side[i,0]]
            mid=lerp(q,r,.20+.033*i)+vec([sign*10.8*amp,0,0])
            a[side[i,2]]=lerp(a[side[i,2]],lerp(r,mid,.32),amp*.73)
            a[side[i,3]]=lerp(a[side[i,3]],mid,amp)
            a[side[i,4]]=lerp(a[side[i,4]],lerp(mid,q,.83),amp)
            for j,dx in [(5,-3.4),(6,-3.8),(7,-2.8)]:a[side[i,j],0]+=sign*amp*dx
            hard(side[i-1,3],side[i,3],.63 if i<6 else .45)
        hard(side[7,3],side[8,3],.38)
        # Blend the three forward support stations into the high fold.
        for i,d in [(5,.16),(6,.56),(7,.86)]:
            for j in (1,2,3,4):
                q=a[side[i,j]]
                z=a[ret[-1,j],2]+(a[side[i,0],2]-a[ret[-1,0],2])*.4
                q[2]=q[2]*(1-d)+d*z
                # Maintain ordered spans: the side of the brow and the dash
                # insert parameterize the diagonal at different heights.
                q[1]=q[1]*(1-d)+d*(a[ret[-1,j],1]+{5:27,6:15,7:7.3}[i])
                q[0]=q[0]*(1-d*.62)+a[ret[-1,j],0]*d*.62
    me.vertices.foreach_set('co',(a*.001).astype('f').ravel());me.update()

def head():
    changed=[]
    def modify(o,fn):
        mm(o,fn);o['form_revision']='r70';changed.append(o.name)
    def gauge(p):
        x,y,z=p
        t=smooth((z-918)/65)
        q=p+vec([0,-18-11*t,-3-14*t])*smooth((z-843)/71)
        if n=='Dashboard_CowlRim':
            # Roll up the inner leading edge to clear the sightline to the LCD.
            q[2]+=16*smooth((z-963)/36)*smooth((549-y)/28)*smooth((113-abs(x))/38)
        return q
    for o in list(O):
        n=o.name
        if o.type!='MESH':continue
        if n=='Tool_R53NoseCage':modify(o,fairing)
        elif n.startswith('Tool_R53PositionOpening_') or (n.startswith('Headlight_') and not o.hide_render):
            modify(o,optical)
        elif n.startswith('Tool_R65ScreenSlot_') or (n.startswith(('Windscreen','Body_WindscreenSeat','Mirror_')) and not o.hide_render):
            if n.startswith('Mirror_') and not n.startswith(('Mirror_MountBase','Mirror_R65_Hinge')):
                modify(o,lambda p:glass(p)+Y*(39*smooth((p[2]-990)/94)))
            else:modify(o,glass)
            if n.endswith("ScreenSlot_L_1"):o.location.x-=.000125
        elif o.hide_render:continue
        elif n.startswith(('Dashboard','Cockpit_R65_Hood','Cockpit_GaugeCheek_','Cockpit_InnerDeck','Cockpit_HarnessConnector')):
            modify(o,gauge)
        elif n.startswith('Indicator_') and not n.startswith('Indicator_Rear'):
            def f(p):
                x,y,z=p;q=abs(x)
                dy=-.411*(z-711)*smooth((y-478)/210)
                return p+vec([-np.sign(x)*4,dy-.535*max(0,q-233)+7.4*smooth((q-211)/30),-7.6])
            modify(o,f)
    crease_panels()
    if O.get('Headlight_InnerMask'):
        O['Headlight_InnerMask'].data.materials[0]=mat('Socket')
        box('R70_OpticalBrow','Socket',[0,643,870],X,Z,193,32,18,6,1.15)
        decal()
    return changed

def decal():
    # Side coordinates prevent the frontal stencil from stretching all the
    # way round the cheek. Keep the small notch seen on IMG 61 and 69.
    from color_owner_r67 import position,mathn,mix,BLUE,YELLOW
    nt=MA['COL_R67_NoseBlue'].node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    _,sp=position(nt)
    x,y,z=list(sp.outputs)[:3]
    def op(k,a,b=None):return mathn(nt,k,a,b)
    a=op('SUBTRACT',y,.625)
    b=op('SUBTRACT',z,.783)
    def above(m,c):return op('GREATER_THAN',b,op('ADD',op('MULTIPLY',a,m),c))
    f=op('GREATER_THAN',op('ABSOLUTE',x),.126)
    for item in [op('GREATER_THAN',a,op('MULTIPLY',b,.32)),above(-.156,0),op('SUBTRACT',1,above(-.637,.042))]:
        f=op('MULTIPLY',f,item)
    cut=op('ABSOLUTE',op('SUBTRACT',a,.035))
    notch=op('GREATER_THAN',b,op('ADD',op('MULTIPLY',cut,2.42),.009))
    f=op('MULTIPLY',f,op('SUBTRACT',1,notch))
    nt.links.new(mix(nt,BLUE,YELLOW,f),bs.inputs['Base Color'])
