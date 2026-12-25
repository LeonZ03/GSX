"""Locally drafted contours, integrated at sub-pixel coverage into packed masks.
Coordinate frame is the motorcycle in mm, not a camera or a source bitmap.
The upper and lower strokes are deliberately separate across the panel joints.
"""
from surfaces_r72 import *
from color_owner_r67 import position,combine,mix,mathn,BLUE,WHITE
from owner_finish_r68 import tex

def cubic(points):
    p=vec(points[0]);out=[p]
    for cmd in points[1:]:
        if len(cmd)==2:p=vec(cmd);out.append(p);continue
        c,d,end=vec(cmd).reshape(3,2)
        for t in np.arange(1,19)/18:out.append((1-t)**3*p+3*t*(1-t)**2*c+3*t*t*(1-t)*d+t**3*end)
        p=end
    return vec(out)
# Origin top left, width and height 100 each.
S=cubic([(99,31),(98,10,83,0,52,0),(19,0,2,10,2,32),(2,53,18,58,47,62),
         (64,64,68,65,68,70),(68,75,61,77,51,77),(38,77,33,74,32,68),
         (0,68),(1,89,18,100,51,100),(84,100,100,90,100,68),
         (100,48,84,43,55,39),(38,37,33,35,33,31),(33,27,39,23,49,23),
         (60,23,66,26,67,31)])
U=cubic([(0,0),(32,0),(32,58),(32,69,39,73,50,73),(61,73,68,69,68,58),
         (68,0),(100,0),(100,61),(100,89,82,100,50,100),(18,100,0,89,0,61)])
K=vec([(0,0),(33,0),(33,35),(63,0),(104,0),(60,43),(106,100),(64,100),(38,64),(33,69),(33,100),(0,100)])
I=vec([(0,0),(34,0),(34,100),(0,100)])
ZED=vec([(0,0),(99,0),(99,23),(47,75),(99,75),(99,100),(0,100),(0,77),(51,25),(0,25)])
def place(a,origin,u,v):
    return vec(origin)+vec(a)@vec([u,v])/100
def cuts():
    # The 250R side flash has a lean independent of the main wordmark.
    two=[(3,25),(10,5),(22,0),(91,0),(100,9),(100,41),(91,52),(29,69),(26,74),(98,74),(94,100),(0,100),(0,62),(10,51),(70,35),(71,26)]
    five=[(3,0),(100,0),(96,25),(30,25),(28,37),(90,37),(98,47),(98,85),(86,100),(0,100),(4,74),(68,74),(70,62),(0,62)]
    zero=[(0,12),(13,0),(91,0),(100,11),(100,85),(87,100),(9,100),(0,89)]
    r=[(0,0),(89,0),(99,10),(99,42),(86,58),(68,58),(100,100),(62,100),(35,61),(29,61),(29,100),(0,100)]
    marks=[]
    for i,p in enumerate([two,five,zero,r]):
        def badge(q):
            a=vec(q)/100
            t=(i*52+45*a[:,0]-9*a[:,1])
            return np.column_stack([573-t,636+(.29*t)-20*a[:,1]])
        marks.append((badge(p),1))
        if i in (2,3):marks.append((badge([(31,24),(69,24),(69,35 if i==3 else 74),(31,35 if i==3 else 74)]),0))
    return marks
def camera_mark():
    # Stroke outlines of the little camera decal, incl. four registration blocks.
    O=[(0,25),(3,12),(14,2),(26,0),(73,0),(91,6),(99,21),(100,73),(96,87),(81,98),(23,100),(7,94),(0,80)]
    h=[(20,28),(24,22),(33,19),(70,19),(79,25),(80,69),(76,78),(69,81),(32,81),(21,74)]
    g=[(100,27),(80,27),(72,20),(29,20),(20,26),(20,75),(29,81),(71,81),(80,76),(80,61),(52,61),(52,44),(100,44),(100,85),(88,96),(76,100),(21,100),(7,94),(0,82),(0,18),(9,6),(24,0),(77,0),(91,6),(100,14)]
    p=[(0,0),(77,0),(92,5),(100,16),(100,53),(92,64),(77,69),(19,69),(19,100),(0,100)]
    r=[(0,0),(19,0),(19,10),(31,2),(42,0),(100,0),(100,19),(37,19),(21,29),(21,100),(0,100)]
    out=[]
    def add(poly,x,v,w,t,c=1):
        s=x+vec(poly)[:,0]*w/100
        out.append((np.column_stack([646-s,685+(.107*s)-v-vec(poly)[:,1]*t/100]),c))
    for i,(f,x,w,t) in enumerate([(g,0,24,14),(O,27,21,10.7),(p,52,24,14),(r,79,14,11),(O,95,21,11)]):
        add(f,x,14-t,w,t)
        if i in (1,4):add(h,x,14-t,w,t,0)
        if i==2:add([(20,18),(74,18),(80,24),(80,45),(72,50),(20,50)],x,0,w,t,0)
    small=[[(0,0),(27,0),(27,37),(74,37),(74,0),(100,0),(100,100),(74,100),(74,61),(27,61),(27,100),(0,100)],
           [(0,0),(100,0),(100,20),(27,20),(27,38),(87,38),(87,60),(27,60),(27,79),(100,79),(100,100),(0,100)],r_hero(),O]
    for i,f in enumerate(small):
        add(f,i*11.3,18,9.5,6.9)
        if i==3:add(h,i*11.3,18,9.5,6.9,0)
    for i in range(4):add(rect(100,100,12)+50,49+i*17.2,17,15,8.6)
    return out
def r_hero():
    return [(0,0),(82,0),(100,15),(100,49),(83,60),(69,60),(100,100),(70,100),(37,61),(25,61),(25,100),(0,100),(0,41),(73,41),(73,20),(0,20)]
def mask(name,items,scale=3):
    pts=np.concatenate([a for a,val in items])
    mn=np.floor(pts.min(axis=0))-2;mx=np.ceil(pts.max(axis=0))+2
    w,h=np.asarray((mx-mn)*scale,dtype=int)
    # 4x4 coverage from scanline parity, packed as straight alpha.
    q=4
    out=np.zeros((h*q,w*q),dtype=np.uint8)
    for poly,c in items:
        a=(vec(poly)-mn)*scale*q;b=np.roll(a,-1,axis=0)
        x,y=a.T;dx,dy=(b-a).T
        for j in range(int(y.min()),int(y.max())+1):
            hit=(y>j+.5)!=(b[:,1]>j+.5)
            cut=x[hit]+(j+.5-y[hit])*dx[hit]/dy[hit]
            for lo,hi in np.rint(np.sort(cut)).astype(int).reshape(-1,2):out[j,lo:hi]=c
    alpha=out.reshape(h,q,w,q).mean(axis=(1,3),dtype='f')
    arr=np.ones((h,w,4),dtype='f');arr[:,:,3]=alpha
    im=bpy.data.images.new('INK_r72_'+name,width=int(w),height=int(h),alpha=True)
    im.pixels.foreach_set(arr.ravel());im.update();im.pack()
    assert im.packed_file
    return im,mn*.001,(mx-mn)*.001

def redraw():
    def panel(n,tag):
        o=O[n]
        orig=o.data.materials[0];orig.use_fake_user=True
        m=orig.copy();m.name='COL_R72_'+tag;m['color_revision']='r72'
        o.data.materials[0]=m
        nt=m.node_tree
        bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        _,sp=position(nt)
        x,y,z=sp.outputs[0],sp.outputs[1],sp.outputs[2]
        def op(k,u,v):return mathn(nt,k,u,v)
        def stencil(n,items,scale=3):
            im,mn,wh=mask(n,items,scale)
            uv=combine(nt,op('DIVIDE',op('SUBTRACT',y,float(mn[0])),float(wh[0])),op('DIVIDE',op('SUBTRACT',z,float(mn[1])),float(wh[1])))
            nd=nt.nodes.new('ShaderNodeTexImage');nd.image=im;nd.extension='CLIP';nd.interpolation='Linear';nd.label=n
            nt.links.new(uv,nd.inputs['Vector'])
            return nd.outputs['Alpha']
        return nt,bs,x,y,z,op,stencil
    def paste(nt,bs,tint,msk,base,mt):
        nt.links.new(mix(nt,base,tint,msk),bs.inputs['Base Color'])
        nt.links.new(mix(nt,mt,(.08,.08,.08,1),msk),bs.inputs['Metallic'])
    def old(bs,name):
        s=bs.inputs[name];return s.links[0].from_socket if s.links else (.50,.50,.50,1)
    # The two sides show different portions of the large sloping word.
    nt,bs,x,y,z,op,st=panel('Body_SideFairing','FactorySide')
    right=op('GREATER_THAN',x,0.)
    leftmarks=[(place(S,(426,598),(-137,41),(-21,-96)),1),
               (place(U,(279,642),(-137,41),(-21,-96)),1),
               (place([(0,0),(78,0),(100,14),(60,67),(0,67)],(134,681),(-99,30),(-20,-87)),1)]
    white=st('LeftSU',leftmarks,3)
    badge=st('Left250R',cuts(),7)
    mini=st('LeftCamera',camera_mark(),10)
    port=op('MAXIMUM',white,op('MAXIMUM',badge,mini))
    # Down-sloping UKI on the exhaust side. Folded under the narrow black
    # upper return. Preserve the lower graphics and the packaged MOTUL mark.
    star=st('RightUKI',[
        (place(U,(84,680),(151,-46),(-36,-104)),1),
        (place(K,(244,631),(153,-46),(-36,-104)),1),
        (place(I,(415,569),(149,-46),(-36,-100)),1)],3)
    def band(s,l,h):return op('MULTIPLY',op('GREATER_THAN',s,l),op('LESS_THAN',s,h))
    cur=old(bs,'Base Color');mt=old(bs,'Metallic')
    lower=op('LESS_THAN',z,.389)
    window=op('MULTIPLY',band(y,.405,.494),band(z,.576,.624))
    keep=op('MAXIMUM',lower,op('MULTIPLY',right,window))
    base=mix(nt,BLUE,cur,keep)
    metal=mix(nt,(.52,.52,.52,1),mt,keep)
    # White surround with blue cut-outs on the small Japanese logo.
    marks=[(rect(100,100,3)+50,1)]
    marks.extend([(vec(a),0) for a in [
       [(5,12),(29,12),(29,88),(5,88),(5,74),(20,74),(20,56),(5,56),(5,43),(20,43),(20,26),(5,26)],
       [(35,14),(47,19),(46,31),(34,26)],[(34,39),(45,44),(44,56),(33,51)],
       [(34,72),(45,65),(53,47),(53,66),(47,80),(34,88)],
       [(63,10),(70,10),(62,71),(69,68),(68,53),(75,53),(78,88),(70,88),(69,81),(53,86)],
       [(77,12),(96,12),(96,26),(77,26)],[(76,35),(96,35),(96,47),(87,87),(80,87),(87,49),(76,49)]]])
    tag=st('RightSign',[(place(a,(496,699),(84,-9),(-4,-50)),v) for a,v in marks],9)
    paste(nt,bs,WHITE,mix(nt,port,op('MAXIMUM',tag,star),right),base,metal)
    nt,bs,x,y,z,op,st=panel('Body_SeatSide','FactorySeat')
    left=st('LeftZUI',[
       (place(ZED,(138,746),(-93,27),(-16,-85)),1),
       (place(U,(36,770),(-133,38),(-24,-107)),1),
       (place(I,(-114,801),(-124,34),(-22,-107)),1)],3)
    r=st('RightUZ',[
       (place(U,(-252,806),(149,-41),(-28,-104)),1),
       (place(ZED,(-98,764),(157,-44),(-29,-106)),1),
       (place(I,(70,737),(140,-40),(-27,-87)),1)],3)
    paste(nt,bs,WHITE,mix(nt,left,r,op('GREATER_THAN',x,0.)),BLUE,(.52,.52,.52,1))
    nt,bs,x,y,z,op,st=panel('Body_Tank','FactoryTank')
    pearl=st('TankPearl',[(vec([(-123,887),(-58,874),(-7,828),(-58,817)]),1)],5)
    lemon=st('TankLemon',[(vec([(-48,872),(96,831),(6,829)]),1)],6)
    side=op('GREATER_THAN',op('ABSOLUTE',x,0.),.073)
    a=op('MULTIPLY',pearl,side);b=op('MULTIPLY',lemon,side)
    paste(nt,bs,(.95,.87,.006,1),b,mix(nt,BLUE,WHITE,a),mix(nt,(.52,.52,.52,1),(.07,.07,.07,1),a))
    # Keep the materials' tuning, remove disconnected historic projection
    # nodes from each active copy, retaining the originals for comparison.
    for tag in ('FactorySide','FactoryTank','FactorySeat'):
        nt=coat(tag).node_tree
        keep=set()
        def mark(n):
            if n in keep:return
            keep.add(n)
            for p in n.inputs:
                for l in p.links:mark(l.from_node)
        for n in nt.nodes:
            if n.type=='OUTPUT_MATERIAL':mark(n)
        for n in list(nt.nodes):
            if n not in keep:nt.nodes.remove(n)
