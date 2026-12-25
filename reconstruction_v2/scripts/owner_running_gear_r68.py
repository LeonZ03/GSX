"""Moulded road tyres, fender returns and exhaust shield for the owner's bike."""
import bpy,numpy as np,math
from owner_shell_r68 import vec, smooth, bell, O, MA

def tire(label,center,width,rim):
    # A continuous carcass from the bead seat to the shoulder and tread.
    # A seam at the back of the rim, never at the top of the tyre.
    o=O['Tire_'+label]
    me=bpy.data.meshes.new(o.name+'_r68_Carcass')
    y0,z0=center
    outer=z0
    wall=[(rim-.55,224.65),(rim+1,225.55),(rim+2.4,226.4),(rim+3.1,227.4),
          (rim+3.6,228.6),(rim+3.9,229.2),(rim+4.5,229.7),(rim+4.5,230.5),
          (rim+4.0,231.3),(.46*width,235.5),(.481*width,242),(.495*width,251),
          (.499*width,outer-42),(.5*width,outer-35),(.498*width,outer-31),
          (.495*width,outer-30),(.493*width,outer-29),(.493*width,outer-27),(.487*width,outer-25)]
    u=np.linspace(-1,1,79)
    cross=np.array([(-x,r) for x,r in wall]+[(k*width*.477,outer-22*abs(k)**2.2) for k in u]+wall[::-1])
    # Interleaved, swept main slots with offset shoulder cuts. Use wrapped
    # angular distance and a smooth fade at each end to avoid torn seams.
    count=1728 if label=='Front' else 1680
    pitch=24 if label=='Front' else 28
    angle=np.arange(count)[:,None]*math.tau/count
    r=np.broadcast_to(cross[:,1],(count,len(cross))).copy()
    u=u[None,:];w=np.abs(u);phase=angle*pitch/math.tau
    sign=np.where(u<0,0.,.5)
    ramp=lambda x:np.minimum(1,np.maximum(0,x))
    centerline=phase+sign+.30*w+.28*w**2+.045*np.sin(6*w)
    slot=lambda a,span:np.exp(-((a-np.round(a))/span)**4)
    intensity=ramp((w-.045-.11*(np.round(centerline)%2))/.075)*ramp((.985-w)/.105)
    carve=3.3*slot(centerline,.041+.013*w)*intensity
    fork=phase+sign+.35+.29*w+.17*w**2
    carve+=2.65*slot(fork,.034)*ramp((w-.41)/.085)*ramp((.945-w)/.175)
    cuts=phase+sign-.14+.17*w
    carve+=1.65*slot(cuts,.029)*ramp((w-.69)/.08)*ramp((.976-w)/.068)
    r[:,len(wall):-len(wall)]-=carve
    pts=np.stack([np.broadcast_to(cross[:,0],r.shape),y0+r*np.sin(angle),z0+r*np.cos(angle)],axis=-1).reshape(-1,3)
    h=len(cross);ix=np.arange(len(pts)).reshape(count,h)
    a=np.roll(ix,-1,0);faces=np.stack([ix,a,np.roll(a,-1,1),np.roll(ix,-1,1)],axis=-1).reshape(-1,4)
    me.vertices.add(len(pts));me.vertices.foreach_set('co',(pts*.001).astype('f').ravel())
    me.loops.add(faces.size);me.loops.foreach_set('vertex_index',faces.astype('i').ravel())
    me.polygons.add(len(faces));me.polygons.foreach_set('loop_start',np.arange(0,faces.size,4,dtype='i'))
    me.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    me.update(calc_edges=True)
    me.materials.append(o.data.materials[0])
    assert not me.validate(),o.name
    o.data=me
    o['r68_tread']='Staggered water grooves and shoulder sipes, revised visible bead seat; design inferred from IMG 62,63,69'
    # The sidewall is dark and soft. Luminous pigment remains on the
    # original machined wheel, with a narrow registration seam at each join.
    m=MA['COL_R67_Rim_'+label]
    nt=m.node_tree
    angle=next(x for x in nt.nodes if x.type=='MATH' and x.operation=='ARCTAN2')
    from color_owner_r67 import mathn
    col=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED').inputs['Base Color'].links[0].from_node
    band=col.inputs[0].links[0].from_socket
    a=mathn(nt,'ADD',angle.outputs[0],.22 if label=='Front' else -.13)
    repeat=mathn(nt,'MULTIPLY',a,16)
    seam=mathn(nt,'GREATER_THAN',mathn(nt,'ABSOLUTE',mathn(nt,'SINE',repeat)),.044)
    mask=mathn(nt,'MULTIPLY',band,seam)
    nt.links.new(mask,col.inputs[0])
    # Shift the blue break off the vertical symmetry axis.
    for n in list(nt.nodes):
        if n.type=='MATH' and n.operation=='PINGPONG':nt.links.new(a,n.inputs[0])

def fender():
    # Preserve both mounting stations but deepen the trailing leaf, pull
    # back the projecting beak and carve the two shoulder changes of plane.
    o=O['Fender_Front'];me=o.data
    assert len(me.vertices)==143
    for k,v in enumerate(me.vertices):
        i,j=divmod(k,11);u=j/10;x,y,z=vec(v.co)*1000
        w=bell(y,760,116)
        if i>=6:
            y-=smooth((y-679)/257)*(66-16*u*u)
            x+=w*(3.5*u)
            z+=smooth((i-8)/4)*(17+4*u)+w*(3*bell(u,.2,.16)-2.4*bell(u,.60,.09)+2.7*bell(u,.76,.1))
        if 3<=i<=7 and j>=8:
            z-=[0,0,0,2,8,29,52,14][i]*smooth((j-8)/2)
            y+=[0,0,0,2,5,19,18,-5][i]*smooth((j-8)/2)
        if 2<=i<=7 and j>=7:
            x-=smooth((j-7)/2)*[0,0,6,11,12,13,12,4][i]
        if i<3:
            y-=22*smooth((3-i)/3)
            z-=42*smooth((3-i)/3)
        v.co=vec([x,y,z])*.001
    me.update()
    o.modifiers['Shell_Thickness'].thickness_clamp=2
    from owner_shell_r68 import mm
    for sign,label in [(-1,'L'),(1,'R')]:
        n='Fender_Front_MountSeat_'+label
        if O.get(n):
            mm(O[n],lambda p:np.array([p[0]-sign*12*smooth((84-abs(p[0]))/9),p[1],p[2]]))
    attr=me.attributes.get('crease_edge') or me.attributes.new('crease_edge','FLOAT','EDGE')
    for e in me.edges:
        a,b=e.vertices
        if a%11==b%11 and a%11 in (4,7) and min(a,b)//11>=5:
            attr.data[e.index].value=.46 if a%11==7 else .21

def heat():
    # Silver stamping on the can. Width is set by its own angular spans
    # over the muffler section. Preserve the original screw's local seat.
    me=O['Exhaust_HeatShield'].data
    assert len(me.vertices)==2064
    A=vec([242,-340,278]);B=vec([251,-819,496]);axis=(B-A)/np.linalg.norm(B-A)
    v=np.cross(axis,vec([1,0,0]));v/=np.linalg.norm(v);u=np.cross(v,axis)
    radii=np.array([[0,32,36],[.12,61,69],[.38,66,79],[.78,68,82],[1,56,67]])
    # The waist lifts toward the hanger; the end wraps around the cap.
    corrected=[(-.187,-53,-39),(-.10,-63,-6),(.12,-68,5),(.29,-44,7),(.43,-24,27),(.63,1,67),(.83,20,95),(.88,37,87)]
    for k,pt in enumerate(me.vertices):
        bank,idx=divmod(k,43*24);i,j=divmod(idx,24)
        m=min(i//6,6);f=smooth((i-m*6)/6)
        t,lo,hi=vec(corrected[m])*(1-f)+vec(corrected[m+1])*f
        if t<0:rx,rz=32+80*t,36+90*t
        else:rx,rz=[np.interp(t,radii[:,0],a) for a in radii[:,1:].T]
        w=j/23;ang=math.radians(lo+(hi-lo)*w);a,b=math.cos(ang),math.sin(ang)
        fold=4.8*max(0,1-abs(w-.42)/.58)*bell(t,.38,.59)
        off=4+bank*2.4+1.4*(bell(j,0,1.6)+bell(j,23,1.6))+fold
        p=A+t*(B-A)+u*(rx*math.copysign(abs(a)**.82,a)+off*a)+v*(rz*math.copysign(abs(b)**.84,b)*(.94 if b<0 else 1)+off*b)
        weight=smooth(abs(t-.22)/.092)
        pt.co=vec(pt.co)*(1-weight)+p*.001*weight
    me.update()

def mechanical():
    tire('Front',(715,303.9),110,42)
    tire('Rear',(-715,313.9),140,55)
    fender();heat()
