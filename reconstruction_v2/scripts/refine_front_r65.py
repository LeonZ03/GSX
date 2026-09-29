"""Photo-led r65 front/cockpit refinement, applied to a freshly opened r64.

No save, revision switch, render setup, or external file write. Dimensions are
construction estimates from IMG63/65/66/72, never physical measurements.
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

CHANGED = set()
CREATED = set()
PAIRS = []
SCREEN_PROFILE = None


def ease(t):
    t = max(0., min(1., t))
    return t*t*(3-2*t)


def scalar(keys, t):
    if t <= keys[0][0]: return keys[0][1]
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if t <= b: return x+(y-x)*ease((t-a)/(b-a))
    return keys[-1][1]


def rounded(points, radius=4, steps=5):
    out=[]
    for i,p in enumerate(points):
        p=Vector(p); a=Vector(points[i-1]); b=Vector(points[(i+1)%len(points)])
        r=min(radius,(a-p).length*.24,(b-p).length*.24)
        a=p+(a-p).normalized()*r; b=p+(b-p).normalized()*r
        for j in range(steps):
            t=j/(steps-1); out.append(a*(1-t)**2+p*(2*t*(1-t))+b*t*t)
    return out


def material(s,name):
    return s.objects[name].data.materials[0]


def mesh(s,name,points,faces,mat=None,bevel=0,smooth=True):
    o=s.objects.get(name)
    assert o is None or o.type=='MESH', ('Expected mesh identity',name)
    if mat is None: mat=o.data.materials[0]
    me=bpy.data.meshes.new(name+'_R65')
    me.from_pydata([tuple(Vector(p)*.001) for p in points],[],faces); me.update()
    bm=bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces)); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    for f in me.polygons: f.use_smooth=smooth
    if o:
        o.data=me; o.modifiers.clear(); o.matrix_world=Matrix.Identity(4)
    else:
        o=bpy.data.objects.new(name,me)
        s.objects['Dashboard'].users_collection[0].objects.link(o); CREATED.add(name)
    o.hide_render=False; o.hide_set(False); o.hide_viewport=False
    o['export_exclude']=False; o['r65_front_refined']=True
    if bevel:
        m=o.modifiers.new('R65_MouldedEdge','BEVEL'); m.width=bevel*.001; m.segments=3
    CHANGED.add(name)
    return o


def loft(s,name,rings,mat=None,bevel=0,smooth=True):
    n=len(rings[0]); assert all(len(r)==n for r in rings)
    faces=[tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))]
    faces += [(j*n+k,j*n+(k+1)%n,(j+1)*n+(k+1)%n,(j+1)*n+k)
              for j in range(len(rings)-1) for k in range(n)]
    return mesh(s,name,[p for ring in rings for p in ring],faces,mat,bevel,smooth)


def surface(s,name,rows,mat,thick=2,sub=1):
    n=len(rows[0]); faces=[(j*n+k,j*n+k+1,(j+1)*n+k+1,(j+1)*n+k)
                         for j in range(len(rows)-1) for k in range(n-1)]
    o=mesh(s,name,[p for row in rows for p in row],faces,mat)
    if sub:
        m=o.modifiers.new('R65_ContinuousSkin','SUBSURF');m.levels=m.render_levels=sub
        count={}
        for f in o.data.polygons:
            for e in f.edge_keys: count[tuple(sorted(e))]=count.get(tuple(sorted(e)),0)+1
        a=o.data.attributes.new('crease_edge','FLOAT','EDGE')
        for e in o.data.edges:
            if count[tuple(sorted(e.vertices))]==1:a.data[e.index].value=.72
    m=o.modifiers.new('R65_Wall','SOLIDIFY');m.thickness=thick*.001;m.offset=-1;m.use_even_offset=True
    return o


def directed_wall(s,o,delta):
    """Close a smoothed sheet by a fixed vector instead of singular mitres.

    The windscreen is a single-valued XZ graph, so the two Y-separated skins
    cannot fold into one another as normal-offset corner mitres did.
    """
    for m in list(o.modifiers):
        if m.type=='SOLIDIFY':o.modifiers.remove(m)
    bpy.context.view_layer.update()
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    try:
        front=[ev.matrix_world@v.co*1000 for v in me.vertices]
        # Freeze the same diagonal on both skins. Reversed nonplanar quads can
        # otherwise choose opposite tessellations and cross within a thin wall.
        me.calc_loop_triangles()
        faces=[tuple(f.vertices) for f in me.loop_triangles]
        edges={}
        for f in faces:
            for a,b in zip(f,f[1:]+f[:1]):
                key=tuple(sorted((a,b)))
                if key in edges:edges[key]=None
                else:edges[key]=(a,b)
    finally:ev.to_mesh_clear()
    n=len(front);shift=Vector(delta)
    allfaces=faces+[tuple(n+i for i in reversed(f)) for f in faces]
    allfaces += [(a,n+a,n+b,b) for e in edges.values() if e for a,b in [e]]
    result=mesh(s,o.name,front+[p+shift for p in front],allfaces,o.data.materials[0])
    result['r65_skin_vertex_count']=n
    return result


def fit_sheet_y(o,target,gap,front=True):
    """Move each paired skin vertex together; never collapse shell thickness."""
    bpy.context.view_layer.update()
    tree=BVHTree.FromObject(target,bpy.context.evaluated_depsgraph_get())
    count=int(o['r65_skin_vertex_count']);vs=o.data.vertices;inv=o.matrix_world.inverted()
    for i in range(count):
        a=o.matrix_world@vs[i].co;b=o.matrix_world@vs[i+count].co
        hit,no,idx,dist=tree.ray_cast(Vector((a.x,2,a.z)),Vector((0,-1,0)))
        if hit is None:continue
        if front:delta=max(0,hit.y+gap*.001-min(a.y,b.y))
        else:delta=min(0,hit.y-gap*.001-max(a.y,b.y))
        a.y+=delta;b.y+=delta;vs[i].co=inv@a;vs[i+count].co=inv@b
    o.data.update()


def sheet_front_y(o,p):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    ok,hit,n,idx=ev.ray_cast(Vector((p.x*.001,2,p.z*.001)),Vector((0,-1,0)))
    return hit.y*1000 if ok else p.y


def annulus(s,name,outer,inner,depth,mat):
    n=len(outer); depth=Vector(depth)
    points=list(outer)+list(inner)+[Vector(p)+depth for p in outer]+[Vector(p)+depth for p in inner]
    faces=[]
    for i in range(n):
        j=(i+1)%n
        faces += [(i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),
                  (i,2*n+i,2*n+j,j),(n+i,n+j,3*n+j,3*n+i)]
    return mesh(s,name,points,faces,mat,.25)


def rod(s,name,a,b,rx,ry,mat,n=24):
    a,b=Vector(a),Vector(b);d=(b-a).normalized();u=d.cross(Vector((0,0,1)))
    if u.length<.1:u=d.cross(Vector((0,1,0)))
    u.normalize();v=d.cross(u)
    return loft(s,name,[[p+u*(rx*math.cos(k*math.tau/n))+v*(ry*math.sin(k*math.tau/n))
                         for k in range(n)] for p in [a,b]],mat,.25)


def deform(o,fn):
    assert o.type=='MESH',o.name
    inv=o.matrix_world.inverted()
    # Copy shared data so applying a coordinate field to one object never
    # silently moves a protected second object using the same data block.
    if o.data.users>1:o.data=o.data.copy()
    for v in o.data.vertices:v.co=inv@(fn((o.matrix_world@v.co)*1000)*.001)
    o.data.update();o['r65_front_refined']=True;CHANGED.add(o.name)


def screen_point(t,q):
    # One continuous screen from the lamp shoulder to the curved upper lip.
    # Width pulses form real side ears; narrow recesses separate the mounts.
    w=scalar([(0,64),(.075,82),(.20,104),(.28,121),(.36,111),
              (.48,134),(.58,119),(.76,139),(1,145)],t)
    y=790-266*t-25*q*q
    z=912+211*t+4*q*q*(1-t)**3-19*q*q*t**3
    y+=5*(1-q*q)*math.sin(math.pi*t)
    if SCREEN_PROFILE:
        f=max(0,min(len(SCREEN_PROFILE)-1,t*(len(SCREEN_PROFILE)-1)))
        i=min(len(SCREEN_PROFILE)-2,int(f));u=f-i
        y+=SCREEN_PROFILE[i]*(1-u)+SCREEN_PROFILE[i+1]*u
    return Vector((w*q,y,z))


def prepare_screen_profile(s):
    """Smooth conservative Y envelope, shared across each entire screen row.

    Maximum dilation radius exceeds the averaging radius, so each smoothed
    sample remains above its own measured clearance demand. No hit/miss edge
    becomes a cross-screen pointwise spike.
    """
    global SCREEN_PROFILE
    SCREEN_PROFILE=None
    bpy.context.view_layer.update()
    tree=BVHTree.FromObject(s.objects['Body_NoseAssembly'],bpy.context.evaluated_depsgraph_get())
    required=[];N=160
    for i in range(N+1):
        t=i/N;need=0.
        for j in range(121):
            p=screen_point(t,-1+j/60)
            hit,n,k,d=tree.ray_cast(Vector((p.x*.001,2,p.z*.001)),Vector((0,-1,0)))
            if hit is not None:need=max(need,hit.y*1000+11.6-p.y)
        required.append(need)
    dilated=[max(required[max(0,i-10):min(N+1,i+11)]) for i in range(N+1)]
    profile=[]
    for i in range(N+1):
        vals=[(dilated[j],math.exp(-((j-i)/3)**2)) for j in range(max(0,i-6),min(N+1,i+7))]
        profile.append(sum(v*w for v,w in vals)/sum(w for v,w in vals))
    assert all(p+1e-7>=r for p,r in zip(profile,required))
    SCREEN_PROFILE=profile


def screen_normal(t,q):
    a=screen_point(min(1,t+.001),q)-screen_point(max(0,t-.001),q)
    b=screen_point(t,min(1,q+.001))-screen_point(t,max(-1,q-.001))
    n=a.cross(b).normalized()
    return n if n.y>0 else -n


def windscreen(s):
    glass=material(s,'Windscreen');black=material(s,'Headlight_InnerMask')
    prepare_screen_profile(s)
    ts=[0,.012,.04,.075,.13,.20,.24,.28,.32,.36,.42,.48,.53,.58,.65,.76,.88,.97,1]
    # Resolve the measured smooth clearance envelope between ear landmarks.
    ts=sorted(set(ts+[i/40 for i in range(41)]))
    qs=[-1,-.985,-.94,-.88,-.78,-.62,-.4,-.2,0,.2,.4,.62,.78,.88,.94,.985,1]
    screen=surface(s,'Windscreen',[[screen_point(t,q) for q in qs] for t in ts],glass,2.5,2)
    screen=directed_wall(s,screen,(0,-2.8,0))
    # The graph is fitted after subdivision to the current evaluated brow.
    # Move both skins together, leaving a real gap above the painted moulding.
    # Keep the already verified continuous sheet. Pointwise silhouette ray
    # hits/misses are discontinuous and must not become vertex displacements.
    # A U-shaped mounting return follows the side/lower edges. There is no
    # broad opaque trapezoid behind the clear screen and no transverse top bar.
    path=[(.66,-1),(.6,-1),(.49,-1),(.36,-1),(.25,-1),(.14,-1),(.06,-1),(0,-1),
          (0,-.75),(0,-.4),(0,0),(0,.4),(0,.75),(0,1),(.06,1),(.14,1),(.25,1),
          (.36,1),(.49,1),(.6,1),(.66,1)]
    rows=[]
    for t,q in path:
        a=screen_point(t+.008,q*.96)+Vector((0,-6.2,0))
        b=screen_point(t+.033*(1-ease(t/.1)),q*.90)+Vector((0,-6.2,0))
        rows.append([a.lerp(b,v) for v in [0,.1,.9,1]])
    seat=surface(s,'Body_WindscreenSeat',rows,black,2.3,1)
    seat=directed_wall(s,seat,(0,-2.3,0))
    # Project only onto the already smooth final glass, not discontinuous
    # nose hit/miss data. Both skins keep the same fixed triangulation.
    bpy.context.view_layer.update()
    glass_tree=BVHTree.FromObject(screen,bpy.context.evaluated_depsgraph_get())
    count=int(seat['r65_skin_vertex_count'])
    for i in range(count):
        a=seat.data.vertices[i].co.copy();b=seat.data.vertices[i+count].co.copy()
        hit,n,j,d=glass_tree.ray_cast(Vector((a.x,2,a.z)),Vector((0,-1,0)))
        assert hit is not None,('U return outside screen',i,list(a))
        delta=hit.y-.0062-a.y;a.y+=delta;b.y+=delta
        seat.data.vertices[i].co=a;seat.data.vertices[i+count].co=b
    seat.data.update()
    # Reuse the old seal identity for a lower perimeter lip, not a horizontal
    # seam that visually divides the screen into two unrelated panels.
    seal=surface(s,'Windscreen_R54_UpperSeal',[[screen_point(t,q)+Vector((0,-1.8,0))
              for q in qs] for t in [0,.007,.014,.022]],black,1.1,1)
    seal=directed_wall(s,seal,(0,-1.1,0))
    for sign,lab in [(-1,'L'),(1,'R')]:
        for j,t in enumerate([.25,.49]):
            q=sign*.88;n=screen_normal(t,q);c=screen_point(t,q)
            hit,n,idx,dist=glass_tree.ray_cast(Vector((c.x*.001,2,c.z*.001)),Vector((0,-1,0)))
            assert hit is not None
            if n.y<0:n=-n
            c=hit*1000
            u=(screen_point(t+.01,q)-screen_point(t-.01,q)).normalized()
            v=n.cross(u).normalized()
            outline=rounded([(-13,-9,0),(11,-9,0),(14,5,0),(5,11,0),(-12,7,0)],3)
            # The mounting pad follows the actual screen curvature, avoiding
            # a broad tangent-plane wedge that cuts through the glass.
            padrows=[]
            for dy in [-6,-2.6]:
                row=[]
                for p in outline:
                    a=screen_point(t+p.x/335,q+p.y/140)
                    hit,no,ii,dd=glass_tree.ray_cast(Vector((a.x*.001,2,a.z*.001)),Vector((0,-1,0)))
                    assert hit is not None,('Ear outside screen',lab,j)
                    a.y=hit.y*1000+dy;row.append(a)
                padrows.append(row)
            loft(s,'Windscreen_R54_Mount_'+lab+'_'+str(j),padrows,black,.2)
            # Actual triangular ventilation slot, with a bounded hidden cutter.
            slot=[]
            for tt,qq in [(t-.077,sign*.75),(t-.016,sign*.79),(t-.061,sign*.91)]:
                slot.append(screen_point(tt,qq))
            tool=loft(s,'Tool_R65ScreenSlot_'+lab+'_'+str(j),
                      [[p+n*d for p in slot] for d in [-18,12]],black)
            tool.hide_render=True;tool.hide_set(True);tool['export_exclude']=True;tool.display_type='WIRE'
            m=screen.modifiers.new('R65_SideSlot_'+lab+'_'+str(j),'BOOLEAN');m.object=tool;m.operation='DIFFERENCE';m.solver='EXACT'
            m=seat.modifiers.new('R65_SideSlot_'+lab+'_'+str(j),'BOOLEAN');m.object=tool;m.operation='DIFFERENCE';m.solver='EXACT'
            for suffix,offset in [('Grommet',-1),('Washer',.7),('Bolt',2.)]:
                o=s.objects.get('Windscreen_R53_'+lab+'_'+str(j)+'_'+suffix)
                if o:
                    o.location=(c+n*offset)*.001;o.rotation_mode='QUATERNION';o.rotation_quaternion=n.to_track_quat('Z','Y');CHANGED.add(o.name)
            tie=s.objects.get('Windscreen_R54_Tie_'+lab+'_'+str(j))
            if tie:
                # Keep the mounting identity and replace a floating old tie.
                rod(s,tie.name,c-n*5,c-n*15,3,4,black)
            PAIRS.append(('Windscreen','Windscreen_R54_Mount_'+lab+'_'+str(j),'mount'))
            PAIRS.extend([('Windscreen','Windscreen_R53_'+lab+'_'+str(j)+'_Grommet','mount'),
                          ('Windscreen_R53_'+lab+'_'+str(j)+'_Grommet','Windscreen_R53_'+lab+'_'+str(j)+'_Washer','mount'),
                          ('Windscreen_R53_'+lab+'_'+str(j)+'_Washer','Windscreen_R53_'+lab+'_'+str(j)+'_Bolt','mount')])
    # Location/quaternion edits must be evaluated before reading matrix_world.
    # The former rigid translation read stale r64 matrices and floated bolts.
    bpy.context.view_layer.update()
    nose_tree=BVHTree.FromObject(s.objects['Body_NoseAssembly'],bpy.context.evaluated_depsgraph_get())
    # Reshape the short hidden ties to meet the painted shell after the rigid
    # move, rather than leaving the screen supported by floating cylinders.
    for sign,lab in [(-1,'L'),(1,'R')]:
        for j,t in enumerate([.25,.49]):
            c=screen_point(t,sign*.88)
            hit,nn,ii,dd=glass_tree.ray_cast(Vector((c.x*.001,2,c.z*.001)),Vector((0,-1,0)))
            assert hit is not None
            c=hit*1000+Vector((0,-5,0))
            p,n,idx,dist=nose_tree.find_nearest(c*.001)
            assert p is not None
            rod(s,'Windscreen_R54_Tie_'+lab+'_'+str(j),c,p*1000-n*.6,3,4,black)
            PAIRS.extend([('Windscreen_R54_Tie_'+lab+'_'+str(j),'Body_NoseAssembly','mount'),
                          ('Windscreen_R54_Tie_'+lab+'_'+str(j),'Windscreen_R54_Mount_'+lab+'_'+str(j),'mount')])
    PAIRS.extend([('Windscreen','Body_WindscreenSeat','nonpair'),
                  ('Windscreen','Body_NoseAssembly','nonpair'),
                  ('Body_WindscreenSeat','Body_NoseAssembly','nonpair'),
                  ('Windscreen','Windscreen_R54_UpperSeal','mount')])


def front_field(p):
    q=p.copy();x=abs(p.x)
    # Smooth shared coordinate map keeps lamp, mask and cutter interfaces.
    # The lower main lamp becomes an acute rounded shield, not a flat U.
    low=1-ease((p.z-761)/106)
    core=1-ease((x-77)/43)
    q.x*=1-.29*low*core
    q.z-=8*low*core
    q.y+=2.5*low*core
    # The upper shoulders spread slightly, with a shallow central saddle.
    q.x*=1+.055*math.exp(-((p.z-885)/21)**2)*core
    return q


def renew_position_aperture(s,lab):
    """Cut the actual transformed optical envelope from the baked mask."""
    points=[]
    for name in ['Headlight_PositionLens_'+lab,'Headlight_PositionSeat_'+lab]:
        o=s.objects[name]
        points += [(float(p.x),float(p.z)) for p in [o.matrix_world@v.co*1000 for v in o.data.vertices]]
    points=sorted(set(points))
    def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    lower=[]
    for p in points:
        while len(lower)>1 and cross(lower[-2],lower[-1],p)<=0:lower.pop()
        lower.append(p)
    upper=[]
    for p in reversed(points):
        while len(upper)>1 and cross(upper[-2],upper[-1],p)<=0:upper.pop()
        upper.append(p)
    hull=lower[:-1]+upper[:-1]
    cx=sum(p[0] for p in hull)/len(hull);cz=sum(p[1] for p in hull)/len(hull)
    expanded=[]
    for x,z in hull:
        d=Vector((x-cx,0,z-cz)).normalized()*.75
        expanded.append((x+d.x,z+d.z))
    name='Tool_R53PositionOpening_'+lab
    tool=loft(s,name,[[Vector((x,y,z)) for x,z in expanded] for y in [500,1100]],
              material(s,'Headlight_InnerMask'))
    tool.hide_render=True;tool.hide_set(True);tool['export_exclude']=True;tool.display_type='WIRE'
    mask=s.objects['Headlight_InnerMask']
    m=mask.modifiers.new('R65_CurrentOpticAperture_'+lab,'BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=tool


def refine_cheek_sections(cage):
    """Use the existing r57 cheek columns to form a recessed upper shoulder.

    No new tessellation. The outer/top rail, first/last section and all points
    below z860 remain fixed; an existing longitudinal column gains a mild fold.
    """
    assert len(cage.data.vertices)==707,'Unexpected current nose control topology'
    original=[v.co.copy()*1000 for v in cage.data.vertices]
    rails=[]
    for sign in [-1,1]:
        indices=[]
        for row in range(9):
            weight=math.sin(math.pi*row/8)**2
            rail=None
            for col,amount in [(0,1.),(1,3.),(2,1.5)]:
                p=original[126+10*row+col].copy();p.x*=sign
                idx=min(range(len(original)),key=lambda i:(original[i]-p).length_squared)
                assert (original[idx]-p).length<.03,('Cheek source layout changed',row,col)
                if col==1:rail=idx
                if p.z<860:continue
                fade=ease((p.z-860)/20)
                p.x-=sign*amount*weight*fade
                cage.data.vertices[idx].co=p*.001
            indices.append(rail)
        rails.extend(tuple(sorted((indices[i],indices[i+1]))) for i in range(2,6))
    attr=cage.data.attributes.get('crease_edge')
    assert attr is not None
    railset=set(rails)
    for edge in cage.data.edges:
        if tuple(sorted(edge.vertices)) in railset:attr.data[edge.index].value=.15
    cage.data.update()


def front_and_optics(s):
    names=[o.name for o in s.objects if (o.name.startswith(('Headlight_','Tool_R53PositionOpening_'))
           and not o.hide_render) or o.name.startswith('Tool_R53PositionOpening_')]
    # Preserve the nose's lower seam: only the central upper brow is reshaped.
    cage=s.objects['Tool_R53NoseCage']
    def brow(p):
        if p.z<860:return p.copy()
        q=p.copy();w=math.exp(-((abs(p.x)-88)/30)**2)*math.exp(-((p.z-917)/28)**2)*ease((p.y-700)/70)
        q.z-=7*w;q.y+=3*w;return q
    refine_cheek_sections(cage)
    deform(cage,brow);CHANGED.add('Body_NoseAssembly')
    for name in names:
        o=s.objects[name]
        if o.type=='MESH':deform(o,front_field)
    # Position lenses are formed leaf wedges set into their existing dark
    # seats. Shared lens/seat/cutter map preserves the apertures.
    for lab in ['L','R']:
        # Do not add another coordinate field to only the lamp/cutter: the
        # already baked mask would then retain its old aperture and intersect.
        seat=s.objects['Headlight_PositionSeat_'+lab]
        lens=s.objects['Headlight_PositionLens_'+lab]
        pts=[lens.matrix_world@v.co*1000 for v in lens.data.vertices]
        cen=sum(pts,Vector())/len(pts)
        # Close the construction seating clearance by growing only the seat's
        # inner side slightly towards the optical centroid, behind the lens.
        def seatfit(p):
            q=p.copy();q.x=cen.x+(p.x-cen.x)*.989;q.z=cen.z+(p.z-cen.z)*.989
            q.y+=.65;return q
        deform(seat,seatfit)
        renew_position_aperture(s,lab)
        PAIRS.extend([('Headlight_PositionLens_'+lab,'Headlight_PositionSeat_'+lab,'mount'),
                      ('Headlight_PositionLens_'+lab,'Headlight_InnerMask','nonpair'),
                      ('Headlight_PositionSeat_'+lab,'Headlight_InnerMask','nonpair')])
    m=s.objects['Headlight_InnerMask'].modifiers.new('R65_OpticCutMicroWeld','WELD')
    m.merge_threshold=.0000008
    # Replace regular rows of rectangular reflector facets by nested, unequal
    # angular sectors. The optical details remain geometry, not printed lines.
    old=s.objects['Headlight_Reflector'];silver=old.data.materials[0]
    bpy.context.view_layer.update()
    lens=s.objects['Headlight_Lens'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    center=Vector((0,0,833));angles=[0,.30,.72,1.10,1.32,1.57,1.83,2.08,2.42,2.84,math.pi,
                                3.46,3.85,4.15,4.45,4.71,4.98,5.29,5.65,6.00]
    outline=[]
    # Use transformed r64 reflector envelope as the safe optical working area.
    source=[old.matrix_world@v.co*1000 for v in old.data.vertices]
    for a in angles:
        dx,dz=math.cos(a),math.sin(a);best=None
        for r in range(3,100):
            p=Vector((r*dx,2000,833+r*dz))*.001
            hit,loc,n,idx=lens.ray_cast(lens.matrix_world.inverted()@p,Vector((0,-1,0)))
            if hit: best=Vector((r*dx,(lens.matrix_world@loc).y*1000,833+r*dz))
            elif best is not None:break
        assert best is not None,('Optic envelope ray failed',a)
        outline.append(best)
    n=len(outline);points=[]
    scales=[.94,.83,.64,.42,.23,.09]
    for stage,scale in enumerate(scales):
        for j,p in enumerate(outline):
            # Ring sectors are staggered nonuniformly; the visible bowl has
            # broad side/upper facets and smaller lower inner reflector zones.
            a=angles[j];twist=(.026*math.sin(3*a)+.018*math.sin(7*a))*math.sin(math.pi*stage/5)
            x=p.x*math.cos(twist)-(p.z-833)*math.sin(twist)
            z=p.x*math.sin(twist)+(p.z-833)*math.cos(twist)
            q=Vector((x*scale,0,833+z*scale))
            hit,loc,no,idx=lens.ray_cast(Vector((q.x*.001,2,q.z*.001)),Vector((0,-1,0)))
            assert hit,('Optic inner ray failed',stage,j)
            depth=[6,11,25,38,47,49][stage]+(1.2*math.sin(a*3+.4)+.8*math.cos(a*5))*math.sin(math.pi*stage/5)
            q.y=loc.y*1000-depth;points.append(q)
    # Central cap closes the shell and is offset from the emitter, which stays.
    points.append(Vector((0,points[-1].y,833)))
    faces=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(5) for i in range(n)]
    faces += [(5*n+i,5*n+(i+1)%n,6*n) for i in range(n)]
    o=mesh(s,'Headlight_Reflector',points,faces,silver,smooth=True)
    # Alternating upper and shoulder sectors retain moulded optical creases;
    # the whole bowl is not a giant flat radial fan.
    for f in o.data.polygons:
        if f.index//n in [1,3] and f.index%n in [1,2,6,7,11,16]:f.use_smooth=False
    m=o.modifiers.new('R65_ReflectorWall','SOLIDIFY');m.thickness=.0011;m.offset=-1
    # Retire the three artificial full-width horizontal shelves. Their object
    # identities remain for historical links; the new bowl carries the zones.
    for o in s.objects:
        if o.name.startswith('Headlight_OpticShelf_'):
            o.hide_render=True;o.hide_set(True);o['export_exclude']=True;CHANGED.add(o.name)
    PAIRS.extend([('Headlight_Lens','Headlight_Reflector','nonpair'),
                  ('Body_NoseAssembly','Body_SideFairing','nonpair'),
                  ('Headlight_Lens','Headlight_InnerMask','nonpair')])


def mirrors_signals(s):
    black=material(s,'Mirror_L');silver=material(s,'Mirror_Glass_L')
    bpy.context.view_layer.update();tree=BVHTree.FromObject(s.objects['Body_NoseAssembly'],bpy.context.evaluated_depsgraph_get())
    for side,lab in [(-1,'L'),(1,'R')]:
        normal=Vector((side*.13,-.98,.14)).normalized()
        u=Vector((side*.95,.13,.285));u=(u-normal*u.dot(normal)).normalized();v=u.cross(normal).normalized()
        if v.z<0:v=-v
        c=Vector((side*357,606,1113))
        outline=rounded([(-74,0,-25),(-70,0,14),(-30,0,35),(68,0,48),(77,0,24),
                         (72,0,-3),(51,0,-35),(-24,0,-40)],8,7)
        contour=lambda scale,d:[c+u*p.x*scale+v*p.z*scale+normal*d for p in outline]
        loft(s,'Mirror_'+lab,[contour(.98,0),contour(1,-4),contour(.97,-13),
                              contour(.84,-29),contour(.42,-39)],black,.6)
        loft(s,'Mirror_Glass_'+lab,[contour(.92,.55),contour(.92,-1.3)],silver,.25)
        p,n,idx,d=tree.find_nearest(Vector((side*.130,.662,.987)));root=p*1000
        end=c-u*62-v*12-normal*17
        path=[root,root+Vector((side*13,-3,11)),root.lerp(end,.38)+Vector((0,-5,-3)),
              root.lerp(end,.72)+Vector((0,-3,3)),end]
        rings=[]
        for j,p in enumerate(path):
            axis=(path[min(j+1,4)]-path[max(0,j-1)]).normalized()
            a=axis.cross(Vector((0,1,0))).normalized();b=axis.cross(a)
            w,h=[(17,7),(14,6.2),(11,4.4),(8.4,4),(10,6)][j]
            rings.append([p+a*w*math.cos(k*math.tau/16)+b*h*math.sin(k*math.tau/16) for k in range(16)])
        loft(s,'Mirror_Stem_'+lab,rings,black,.5)
        tangent=Vector((side,0,0));tangent=(tangent-n*tangent.dot(n)).normalized();up=n.cross(tangent)
        poly=rounded([(-20,-15,0),(20,-12,0),(15,17,0),(-10,21,0),(-21,5,0)],4)
        loft(s,'Mirror_MountBase_'+lab,[[root+tangent*p.x*scale+up*p.y*scale+n*h for p in poly]
             for scale,h in [(1,-2),(1,4),(.8,12)]],black,.6)
        rod(s,'Mirror_R65_Hinge_'+lab,root+n*7,root+n*17,10,10,black)
        rod(s,'Mirror_InternalBallSeat_'+lab,end,c-u*49-v*9-normal*19,7,7,black)
        # Transform each complete head using one leaf-shaped coordinate field;
        # the stem root and nose mounting remain stationary.
        lens=s.objects['Indicator_'+lab]
        pts=[lens.matrix_world@v.co*1000 for v in lens.data.vertices]
        center=sum(pts,Vector())/len(pts); xmin=min(side*p.x for p in pts);xmax=max(side*p.x for p in pts)
        def signal(p):
            q=p.copy();t=max(0,min(1,(side*p.x-xmin)/max(1,xmax-xmin)))
            q.x=side*(xmin+(side*p.x-xmin)*1.22)
            factor=.98-.42*ease((t-.52)/.48)
            q.z=center.z+(p.z-center.z)*factor+1.8*math.sin(math.pi*t)
            q.y=center.y+(p.y-center.y)*(1-.28*ease((t-.65)/.35))
            return q
        for name in ['Indicator_'+lab,'Indicator_Bulb_'+lab]:
            o=s.objects.get(name)
            if o and o.type=='MESH':deform(o,signal)
        PAIRS.extend([('Mirror_Stem_'+lab,'Mirror_MountBase_'+lab,'mount'),
                      ('Mirror_'+lab,'Mirror_Glass_'+lab,'mount'),
                      ('Indicator_'+lab,'Indicator_Stem_'+lab,'mount')])


def cockpit(s):
    black=material(s,'Dashboard');screenmat=material(s,'Dashboard_LCD')
    c=Vector((0,526,971));up=Vector((0,.4,.916515));n=Vector((0,-.916515,.4));u=Vector((1,0,0))
    outline=rounded([(-99,-24,0),(-98,26,0),(-91,43,0),(-75,51,0),(-57,43,0),
                     (48,43,0),(66,51,0),(87,45,0),(99,29,0),(101,-22,0),
                     (91,-38,0),(69,-47,0),(47,-38,0),(-50,-38,0),(-74,-47,0),(-94,-38,0)],9,7)
    def rim(scale,dep):return [c+u*p.x*scale+up*p.y*scale+n*dep for p in outline]
    loft(s,'Dashboard',[rim(.90,-29),rim(1,-12),rim(1,0),rim(.97,3)],black,.5)
    annulus(s,'Dashboard_Bezel',rim(.975,3.5),rim(.91,4),-n*3,black)
    lcd=rounded([(-65,-27,0),(-65,27,0),(65,27,0),(65,-27,0)],4,6)
    loft(s,'Dashboard_LCD',[[c+u*p.x+up*p.y+n*d for p in lcd] for d in [2.7,5]],screenmat,.2)
    # Place buttons and warning windows on the new moulding's face instead of
    # leaving them floating at the retired bevel plane.
    for side,lab in [(-1,'L'),(1,'R')]:
        name='Dashboard_Button_'+lab
        if name in s.objects:
            poly=rounded([(-12,-3,0),(12,-3,0),(12,3,0),(-12,3,0)],2)
            cc=c+u*side*73-up*34
            loft(s,name,[[cc+u*p.x+up*p.y+n*d for p in poly] for d in [2.5,5.4]],material(s,name),.2)
        for j in range(4):
            name='Dashboard_IndicatorWindow_'+str(side)+'_'+str(j)
            if name in s.objects:
                cc=c+u*side*79+up*(22-j*13)
                rod(s,name,cc+n*2.6,cc+n*4.5,2.6,2.6,material(s,name),20)
    # Surround has a deep upper hood and continuous left/right returns, which
    # close the view onto fixed instrument stays without filling the steering.
    inner=rim(1.055,1)
    outer=[]
    for p in outline:
        top=ease((p.y+5)/50);side=ease((abs(p.x)-48)/48)
        outer.append(c+u*(p.x*(1.38+.07*top))+up*(p.y*(1.5+.25*top))+n*(-5-17*top-8*side))
    annulus(s,'Dashboard_CowlRim',outer,inner,-n*5,black)
    # Close the upper back of the hood to the under-screen panel; keep this
    # as a curved shell, not a front-facing bar over the instruments.
    rows=[]
    for t in [0,.08,.35,.70,.95,1]:
        row=[]
        for q in [-1,-.94,-.75,-.45,0,.45,.75,.94,1]:
            a=c+u*(140*q)+up*(77-20*q*q)-n*(18+7*q*q)
            b=screen_point(.68,q*.88)-screen_normal(.68,q)*12
            row.append(a.lerp(b,t))
        rows.append(row)
    surface(s,'Cockpit_R65_HoodBack',rows,black,2.5,1)
    for side,lab in [(-1,'L'),(1,'R')]:
        rows=[]
        for y,z,ix,ox in [(468,883,58,139),(493,914,61,159),(520,931,72,164),(550,951,104,146)]:
            rows.append([Vector((side*(ix+(ox-ix)*t),y,z-5*math.sin(math.pi*t))) for t in [0,.06,.3,.65,.94,1]])
        surface(s,'Cockpit_InnerDeck_'+lab,rows,black,3,1)
        rows=[]
        for t in [0,.05,.3,.65,.95,1]:
            a=Vector((side*(107+8*t),543-38*t,977-63*t))
            b=Vector((side*(146+14*t),550-48*t,965-56*t))
            rows.append([a.lerp(b,q) for q in [0,.06,.35,.75,.94,1]])
        surface(s,'Cockpit_GaugeCheek_'+lab,rows,black,3,1)
    # Round the existing cast upper yoke while retaining fork bores and the
    # steering attachment identity/modifiers.
    o=s.objects.get('TripleClamp_Upper')
    if o:
        def cast(p):
            q=p.copy();w=math.exp(-(p.x/65)**2)*math.exp(-((p.y-448)/39)**2)
            q.z+=3.5*w*ease((p.z-879)/8);return q
        deform(o,cast)
        for m in o.modifiers:
            if m.type=='BEVEL':m.segments=4
    # The phone holder in IMG65 is a broad contoured rubber cradle. Extend
    # existing arms and jaws with the same field to keep all four contacts.
    pc=Vector((-185,408,1001));pu=Vector((1,0,0));pv=Vector((0,.30,.953939));pn=pu.cross(pv)
    def phonefield(p):
        d=p-pc;x=d.dot(pu);z=d.dot(pv);depth=d.dot(pn)
        w=ease((z+70)/40)
        return pc+pu*(x*(1+.24*w))+pv*(z*(1+.25*w))+pn*depth
    for o in s.objects:
        if o.name=='PhoneMount' or o.name.startswith(('PhoneMount_RubberPad','PhoneMount_Arm_',
                    'PhoneMount_Jaw_','PhoneMount_Contact_')):
            if o.type=='MESH':deform(o,phonefield)
    # Replace the flat backplate with the characteristic broad rounded cradle;
    # its socket anchor and the already transformed four jaw tips are retained.
    phonepoly=rounded([(-31,-44,0),(-40,-27,0),(-40,37,0),(-30,52,0),
                       (29,52,0),(39,38,0),(39,-26,0),(29,-45,0)],8,7)
    loft(s,'PhoneMount',[[pc+pu*p.x*scale+pv*p.y*scale+pn*d for p in phonepoly]
                        for scale,d in [(.83,-7),(.97,-4),(1,5),(.96,7)]],black,.6)
    rubber=material(s,'PhoneMount_RubberPad')
    loft(s,'PhoneMount_RubberPad',[[pc+pu*p.x*.83+pv*p.y*.86+pn*d for p in phonepoly]
                                 for d in [6.6,8.5]],rubber,.3)
    PAIRS.extend([('PhoneMount','PhoneMount_RubberPad','mount'),
                  ('PhoneMount','PhoneMount_Socket','mount')])
    PAIRS.extend([('Dashboard','Dashboard_Bezel','mount'),('Dashboard','Dashboard_LCD','mount'),
                  ('Dashboard','Dashboard_CowlRim','nonpair'),('Windscreen','Cockpit_R65_HoodBack','nonpair'),
                  ('Body_WindscreenSeat','Cockpit_R65_HoodBack','nonpair'),
                  ('Dashboard','PhoneMount','nonpair')])


def damper_and_controls(s):
    black=material(s,'SteeringDamper');metal=material(s,'SteeringDamper_Rod')
    # Stepped cylinder end lands and tapered end cap keep the existing eye and
    # clevis centers. The fixed/moving steering bracket identities are retained.
    stations=[(-96,10.8),(-92,12),(-86,12),(-84,11.3),(39,11.3),
              (42,12),(48,12),(53,9.5),(56,7.3)]
    rings=[[Vector((x,406+r*math.cos(k*math.tau/40),913+r*math.sin(k*math.tau/40)))
            for k in range(40)] for x,r in stations]
    loft(s,'SteeringDamper',rings,black,.25)
    # Integral circumferential steps avoid disconnected decorative rings.
    stations=[(-114,10),(-112,13),(-108,13),(-107,11),(-101,11),(-99,13),(-95,13),(-94,10)]
    rings=[]
    for x,r in stations:
        rings.append([Vector((x,406+(r+(0.5 if k%2==0 else -.5))*math.cos(k*math.tau/40),
                             913+(r+(0.5 if k%2==0 else -.5))*math.sin(k*math.tau/40))) for k in range(40)])
    loft(s,'SteeringDamper_Adjuster',rings,black,.18)
    # Cast switch boxes gain a waisted underside and crown while their grip
    # aperture centers, rocker locations, reservoir and hoses stay in place.
    for lab in ['L','R']:
        o=s.objects.get('SwitchHousing_'+lab)
        if o and o.type=='MESH':
            pts=[o.matrix_world@v.co*1000 for v in o.data.vertices]
            c=sum(pts,Vector())/len(pts)
            def shape(p):
                q=p.copy();f=ease((c.z-p.z+7)/30)
                q.x=c.x+(p.x-c.x)*(1-.10*f)
                q.y=c.y+(p.y-c.y)*(1-.08*f)
                return q
            deform(o,shape)
        if o:
            for m in o.modifiers:
                if m.type=='BEVEL':m.segments=4
    lid=s.objects.get('BrakeReservoir_Lid')
    if lid:
        for m in lid.modifiers:
            if m.type=='BEVEL':m.segments=4
        CHANGED.add(lid.name)
    PAIRS.extend([('SteeringDamper','SteeringDamper_Rod','mount'),
                  ('SteeringDamper','SteeringDamper_Adjuster','mount'),
                  ('SteeringDamper','SteeringDamper_Clamp','mount'),
                  ('SteeringDamper_MovingBracket','TripleClamp_Upper','mount')])


def apply(s):
    assert s.get('revision')=='r64','Requires freshly opened r64; never replay on r65'
    assert not s.objects['Windscreen'].get('r65_front_refined'), 'Module already applied'
    CHANGED.clear();CREATED.clear();PAIRS.clear()
    front_and_optics(s);windscreen(s);mirrors_signals(s);cockpit(s);damper_and_controls(s)
    bpy.context.view_layer.update()
    return {'changed':sorted(CHANGED),'created':sorted(CREATED),
            'pairs':[{'a':a,'b':b,'kind':kind} for a,b,kind in PAIRS],
            'notes':['IMG63/65/66/72 and r64 front/nose/nose_oblique/cockpit actually inspected',
                     'Whole-length windscreen with side ears, physical slots and four mounts',
                     'Shared optical contour deformation; irregular reflector sectors',
                     'Convex mirror backs, tapered flat stalks, thick bases and leaf signals',
                     'Round-shouldered instrument with continuous hood and inner returns',
                     'Coordinates are reference-derived construction, not measured accuracy',
                     'No scene revision, save, camera or render setting modified'],
            'acceptance':'PENDING_PARENT_RENDER_AND_GEOMETRY_REVIEW'}
