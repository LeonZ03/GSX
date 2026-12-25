"""Small editable hard-surface profiles for the owner's GSX. Dimensions in mm."""
import math
import bpy,bmesh
import numpy as np
from mathutils import Vector
from owner_shell_r68 import O,MA,Q,V,SOURCE,vec,mm,smooth,lerp
from color_owner_r67 import material

X=vec([1,0,0]);Y=vec([0,1,0]);Z=vec([0,0,1])
def unit(a):return vec(a)/np.linalg.norm(a)
def mat(name):
    if not isinstance(name,str):return name
    return MA.get('COL_R70_'+name) or MA['COL_R67_'+name]

def finish(name,rgb,metal,rough,coat=.1,grain=None):
    m,bs=material('Stage70_'+name,(*rgb,1),metal,rough,coat,grain=grain)
    m.name='COL_R70_'+name;m['color_revision']='r70'
    return m,bs

def init():
    finish('Anodized',(.016,.021,.029),.69,.26,.21)
    finish('Socket',(.004,.005,.006),.18,.46)
    finish('Textured',(.024,.026,.030),.09,.49,.08,(135,.15,.000085))
    finish('Grip',(.012,.013,.015),.03,.63,0,(145,.25,.00013))
    finish('Cushion',(.037,.041,.047),.1,.51,.04,(180,.18,.00011))
    finish('Satin',(.41,.43,.47),.82,.315,.17,(180,.035,.000045))
    finish('Zinc',(.58,.59,.58),.75,.245,.18)
    finish('WarmAlloy',(.54,.51,.455),.80,.285,.14)
    finish('Bowl',(.27,.24,.21),.77,.342)
    finish('Onyx',(.007,.008,.012),.74,.27,.18)
    finish('Banner',(.76,.77,.77),.17,.38)
    finish('RearRed',(.48,.005,.003),.12,.27,.39,(42,.25,.00026))
    finish('Tangerine',(.83,.20,.012),.1,.225,.4)
    finish('Enamel',(.69,.355,.006),.08,.39,.045,(250,.05,.00003))
    finish('Ink',(.005,.004,.005),.05,.50,0)
    for key in ['Ink','Enamel']:
        next(n for n in mat(key).node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Specular IOR Level'].default_value=.17
    finish('Back',(.085,.09,.091),.58,.395)
    finish('CollarRed',(.51,.015,.007),.63,.28,.25)
    finish('Piston',(.69,.411,.105),.91,.17,.36)
    finish('Carbon',(.015,.017,.021),.43,.28,.35)
    # A fine interleaved twill at the diameter of the damper barrel.
    nt=mat('Carbon').node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    src=nt.nodes.new('ShaderNodeTexCoord')
    tr=nt.nodes.new('ShaderNodeMapping');tr.inputs['Rotation'].default_value=(0,math.radians(42),0)
    nt.links.new(src.outputs['Object'],tr.inputs[0])
    c=nt.nodes.new('ShaderNodeTexChecker');c.inputs['Color1'].default_value=(.008,.009,.012,1)
    c.inputs['Color2'].default_value=(.034,.036,.039,1);c.inputs['Scale'].default_value=550
    nt.links.new(tr.outputs[0],c.inputs[0]);nt.links.new(c.outputs['Color'],bs.inputs['Base Color'])

def retire(n):
    o=O[n];o.hide_set(True);o.hide_render=True;o.hide_viewport=True
    o['retired_r70']='Replaced in the reference-specific assembly. Do not unhide.'

def build(n,pts,faces,m,bevel=0,smooth_faces=False,slots=None,group='Collection_Details'):
    me=bpy.data.meshes.new(n+'_R70')
    if n in O:
        o=O[n]
        assert o.type=='MESH',n
        a=np.array(o.matrix_world.inverted())
        xyz=(vec(pts)*.001)@a[:3,:3].T+a[:3,3]
    else:
        o=O.new(n,me);collection=bpy.data.collections.get(group) or bpy.context.scene.collection
        collection.objects.link(o);xyz=vec(pts)*.001
    assert np.isfinite(xyz).all(),n
    me.from_pydata(xyz.tolist(),[],faces);me.update()
    if me.validate():raise ValueError('Invalid mesh '+n)
    for item in (m if isinstance(m,(list,tuple)) else [m]):me.materials.append(mat(item))
    bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    bm.to_mesh(me);bm.free()
    for f in me.polygons:
        f.use_smooth=bool(smooth_faces(f.index) if callable(smooth_faces) else smooth_faces)
        if slots is not None:f.material_index=slots[f.index]
    o.modifiers.clear();o.data=me;o['revision']='r70';o['finish_revision']='r70'
    if bevel:
        b=o.modifiers.new('R70_EdgeRoll','BEVEL');b.width=bevel*.001;b.segments=3;b.harden_normals=True
        b.use_clamp_overlap=True
        w=o.modifiers.new('R70_FaceNormals','WEIGHTED_NORMAL');w.keep_sharp=True
    return o

def loft(n,m,rings,bevel=0,shade=True,loop=False,inks=None):
    rings=[vec(row) for row in rings]
    count=len(rings[0]);h=len(rings)
    assert all(len(k)==count for k in rings)
    faces=[];ids=[]
    for j in range(h if loop else h-1):
        for i in range(count):
            a=j*count+i;b=j*count+(i+1)%count
            faces.append((a,b,(b+count)%(count*h),(a+count)%(count*h)))
            ids.append(inks.get(j,0) if inks else 0)
    sides=len(faces)
    if not loop:
        faces.extend([tuple(reversed(range(count))),tuple(range((h-1)*count,h*count))])
        ids.extend([inks.get(-2,0) if inks else 0,inks.get(-1,0) if inks else 0])
    return build(n,np.concatenate(rings),faces,m,bevel,lambda i:shade and i<sides,ids)

def basis(axis):
    axis=unit(axis)
    u=unit(np.cross(axis,Z if abs(axis[2])<.94 else Y))
    return u,np.cross(axis,u)

def turned(n,m,c,axis,profile,sides=40,loop=False,bevel=0,inks=None):
    axis=unit(axis);u,v=basis(axis);t=np.arange(sides)*math.tau/sides
    ring=np.outer(np.cos(t),u)+np.outer(np.sin(t),v)
    return loft(n,m,[vec(c)+axis*d+ring*r for d,r in profile],bevel,sides>9,loop,inks)

def tube(n,m,a,b,r,bevel=.25,sides=32):
    d=vec(b)-a
    return turned(n,m,a,d,[(0,r),(np.linalg.norm(d),r)],sides,bevel=bevel)

def border(points,w=1.2,steps=4):
    p=vec(points)
    if not w:return p
    out=[]
    for i,b in enumerate(p):
        a=p[i-1];c=p[(i+1)%len(p)]
        u=lerp(b,a,min(.435,w/np.linalg.norm(a-b)))
        v=lerp(b,c,min(.435,w/np.linalg.norm(c-b)))
        for t in np.linspace(0,1,steps+1):
            out.append(u*(1-t)**2+b*(2*t*(1-t))+v*t*t)
    return vec(out)

def rect(w,h,r,steps=5):
    a=w/2;b=h/2
    if not r:return vec([[-a,-b],[a,-b],[a,b],[-a,b]])
    r=min(a-.01,b-.01,r)
    return vec([(x+r*math.cos(t),y+r*math.sin(t)) for i,(x,y) in enumerate([(a-r,b-r),(r-a,b-r),(r-a,r-b),(a-r,r-b)]) for t in np.linspace(i*math.pi/2,(i+1)*math.pi/2,steps+1)])

def slab(n,m,c,u,v,d,contour,bevel=.35,inks=None):
    u=unit(u);v=unit(v);normal=unit(np.cross(u,v))
    pts=vec(c)+np.outer(contour[:,0],u)+np.outer(contour[:,1],v)
    return loft(n,m,[pts-normal*d/2,pts+normal*d/2],bevel,False,False,inks)

def box(n,m,c,u,v,w,h,d,r=.0,bevel=.35,inks=None):
    return slab(n,m,c,u,v,d,rect(w,h,r),bevel,inks)

def sweep(n,m,points,r,sides=12):
    path=vec(points)
    assert np.min(np.linalg.norm(np.diff(path,axis=0),axis=1))>1.e-5,n
    tang=np.gradient(path,axis=0)
    w=unit(tang[0]);u,v=basis(w);rings=[]
    t=np.arange(sides)*math.tau/sides
    for i,(p,d) in enumerate(zip(path,tang)):
        w=unit(d);u=unit(u-np.dot(w,u)*w);v=np.cross(w,u)
        rings.append(p+(np.outer(np.cos(t),u)+np.outer(np.sin(t),v))*(r if np.isscalar(r) else r[i]))
    return loft(n,m,rings)

def run_curve(nodes,steps=8):
    p=vec(nodes);p=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]])
    out=[]
    for i in range(len(p)-3):
        a,b,c,d=p[i:i+4]
        for t in np.arange(steps)/steps:
            out.append(b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(-a+3*b-3*c+d))))
    return out+[p[-2]]

def bolt(n,c,axis,r=4,m='Zinc'):
    axis=unit(axis);c=vec(c)
    turned(n,m,c,axis,[(-.7,.79*r),(0,r),(.6,r),(1,.89*r),(1.9,.8*r),(2.14,.58*r),(2.08,.37*r)],32)
    tube(n+'_Recess','Socket',c+axis*2.01,c+axis*2.19,.33*r,.015,6)

def baseline():
    from color_owner_r67 import digest
    assert digest(SOURCE)=='17521987ffd8ceaadec5e2a3bd2462503db2610fdae0dc2586515cc99d647c0d'
    assert bpy.context.scene['revision']=='r69'
