"""Reference-derived r65 body candidate; run only on the fresh r64 scene.

No save, export, scene revision, material replacement, or legacy apply calls.
Coordinates are construction estimates, not physical measurements.
"""
import math
import bpy
import bmesh
from mathutils import Vector
from mathutils.kdtree import KDTree


def ease(x):
    x = max(0.0, min(1.0, x))
    return x*x*(3-2*x)


def bell(x, center, width):
    return math.exp(-((x-center)/width)**2)


def _world_edit(o, fn):
    inv = o.matrix_world.inverted()
    for v in o.data.vertices:
        v.co = inv @ (fn(o.matrix_world @ v.co * 1000) * .001)
    o.data.update()


def _surface(o, subdivision=3, relax=.28, iterations=5):
    """Prevent coarse control-cell normals from being baked into voxel skins."""
    for m in o.modifiers:
        if m.type == 'SUBSURF':
            m.levels = m.render_levels = max(m.levels, subdivision)
        elif m.type == 'SMOOTH':
            m.factor = max(m.factor, relax)
            m.iterations = max(m.iterations, iterations)
        elif m.type == 'REMESH':
            m.use_smooth_shade = True
    for f in o.data.polygons:
        f.use_smooth = True


def _replace_grid_keep_modifiers(o, rows, folds=None):
    old = o.data
    nr, nc = len(rows), len(rows[0])
    verts = [list(p*.001) for row in rows for p in row]
    faces = [(r*nc+c, r*nc+c+1, (r+1)*nc+c+1, (r+1)*nc+c)
             for r in range(nr-1) for c in range(nc-1)]
    me = bpy.data.meshes.new(o.name+'_R65SectionControl')
    me.from_pydata(verts, [], faces)
    me.update()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me); bm.free()
    for mat in old.materials:
        me.materials.append(mat)
    counts = {}
    for p in me.polygons:
        p.use_smooth = True
        for edge in p.edge_keys:
            key = tuple(sorted(edge)); counts[key] = counts.get(key, 0)+1
    crease = me.attributes.new('crease_edge', 'FLOAT', 'EDGE')
    for e in me.edges:
        i,j = e.vertices
        value = .85 if counts[tuple(sorted((i,j)))] == 1 else 0
        if i%nc == j%nc and folds:
            value = max(value, folds.get(i%nc, 0))
        crease.data[e.index].value = value
    o.data = me


def _tank(s, changed):
    o = s.objects['Body_Tank']; me = o.data
    donor = s.objects['Tool_TankR47SurfaceNormals']
    assert donor.data == me and len(me.vertices) == 378
    # Keep the entire central crown/cap land and lower assembly rails fixed.
    for r in range(3,18):
        w = math.sin(math.pi*(r-3)/14)**2
        for c, a in [(5,.35),(6,.75),(7,1),(8,.85),(9,.30)]:
            p = me.vertices[r*18+c].co
            p.x += .0035*w*a
            p.z += .0018*w*a
    me.update()
    changed.update([o.name, donor.name])
    return {'shoulder_fill_mm':3.5, 'cap_land_columns_0_to_4_fixed':True,
            'bottom_columns_10_to_17_fixed':True, 'shared_normal_donor_preserved':True}


def _main(s, changed):
    o = s.objects['Body_SideFairing']; me = o.data
    assert len(me.vertices)==1849 and not me.attributes.get('r58_u')
    counts = {}
    for f in me.polygons:
        for e in f.edge_keys:
            key=tuple(sorted(e)); counts[key]=counts.get(key,0)+1
    border = {i for e,n in counts.items() if n==1 for i in e}
    tree = KDTree(len(border))
    for j,i in enumerate(sorted(border)):
        p=me.vertices[i].co*1000; tree.insert(Vector((0,p.y,p.z)),j)
    tree.balance(); moved=0
    for i,v in enumerate(me.vertices):
        if i in border: continue
        p=v.co*1000
        _,_,dist=tree.find(Vector((0,p.y,p.z)))
        taper=ease(dist/38)
        dx=taper*(5.5*bell(p.y,265,180)*bell(p.z,589,125)
                  -2.8*bell(p.y,115,120)*bell(p.z,550,75))
        v.co.x += dx*.001; moved += abs(dx)>1e-6
    me.update(); changed.add(o.name)
    return {'boundary_vertices_locked':len(border), 'interior_vertices_refined':moved,
            'yz_unchanged':True, 'maximum_field_amplitude_mm':5.5}


def _trim(s, changed):
    o=s.objects['Body_TankSideTrim']; me=o.data
    us=me.attributes['r59_u'].data; vs=me.attributes['r59_v'].data
    for i,v in enumerate(me.vertices):
        u,t=us[i].value,vs[i].value
        w=math.sin(math.pi*max(0,min(1,u/7)))**2
        # Asymmetric moulded shoulder, narrow lower turn-in and pointed ends.
        v.co.x += .001*w*(5.8*math.sin(math.pi*t)-6.0*ease((t-.73)/.27))
        v.co.z += .0035*w*ease((t-.1)/.9)*bell(u,3.8,1.5)
    me.update(); _surface(o,2,.3,5); changed.add(o.name)
    # Keep the tank attachment rails. The lower channel/return is reconstructed
    # separately below, rather than preserving the old oversized tray contour.
    for n,nc,depth in [('Body_TankUnderCowl',7,4.0)]:
        obj=s.objects[n]; nr=len(obj.data.vertices)//nc
        for i,v in enumerate(obj.data.vertices):
            r,c=divmod(i,nc); f=c/(nc-1)
            w=math.sin(math.pi*r/(nr-1))**2
            v.co.x-=.001*depth*w*math.sin(math.pi*f)
            v.co.z+=.001*2.5*w*math.sin(math.pi*f)
        obj.data.update(); _surface(obj,3,.25,5); changed.add(n)
    # Replace the tall triangular backing with a narrow folded recessed strip.
    # Both original upper tips stay in place beneath the S trim. The lower edge
    # now follows that diagonal with changing depth instead of dropping 140 mm
    # into a broad free-standing triangle. This does not alter the main shell.
    top=[Vector(p) for p in [(149,-23.1975,745.9454),(168,58.6024,721.5995),
                             (181,129.0942,686.6506),(192,201.9092,655.0937),
                             (196,275.2869,651.9638)]]
    drops=[3,29,26,18,3]
    # Preserve the original lower coverage valley at y11.16. Without this
    # station, interpolation from y-23 to y59 lifts the backing bottom by
    # roughly 39 mm and opens a false white window above the main-panel tip.
    valley_t=(11.1559-top[0].y)/(top[1].y-top[0].y)
    top.insert(1,top[0].lerp(top[1],valley_t))
    drops.insert(1,3+(29-3)*valley_t)
    # Original lower coverage is retained as a deeper inner curtain. Merely
    # deleting this area would expose frame members absent in the reference.
    deep_bottom_z=[655.66,607.3847,615.5,627.5,640.5,649]
    lower=[Vector((p.x-8,p.y,p.z-d)) for p,d in zip(top,drops)]
    for lab in ['L','R']:
        obj=s.objects['Body_SideIntakeInner_'+lab]
        side=-1 if lab=='L' else 1
        rings=[]
        for p,d,bottom_z in zip(top,drops,deep_bottom_z):
            deep=max(d+3,p.z-bottom_z)
            outer=[(0,0),(-4,-d*.35),(-12,-d*.55),(-8,-d),
                   (-29,-min(deep,d+8)),(-36,-deep)]
            if p.y>=129:
                outer=[(max(dx,150-p.x),dz) for dx,dz in outer]
            profile=outer+[(dx-2.5,dz) for dx,dz in reversed(outer)]
            rings.append([Vector((side*(p.x+dx),p.y,p.z+dz))*.001 for dx,dz in profile])
        verts=[list(p) for row in rings for p in row];nc=12
        nr=len(rings)
        faces=[tuple(reversed(range(nc))),tuple(range((nr-1)*nc,nr*nc))]
        faces += [(r*nc+c,r*nc+(c+1)%nc,(r+1)*nc+(c+1)%nc,(r+1)*nc+c)
                  for r in range(nr-1) for c in range(nc)]
        old=obj.data;me=bpy.data.meshes.new(obj.name+'_R65FoldedChannel')
        me.from_pydata(verts,[],faces);me.update()
        bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(me);bm.free()
        for mat in old.materials:me.materials.append(mat)
        for f in me.polygons:f.use_smooth=True
        obj.data=me
        # A small bevel rounds the real fold without inflating the whole strip.
        m=obj.modifiers.new('R65_ChannelFoldRadius','BEVEL');m.width=.0007;m.segments=3
        bpy.context.view_layer.objects.active=obj
        bpy.ops.object.modifier_move_to_index(modifier=m.name,index=0)
        changed.add(obj.name)
    # Short diagonal return: the old -25..218 mm constant-width scoop is no
    # longer retained. Only the front part turns from the main panel inward to
    # the newly recessed strip, with both ends tapering to a thin lip.
    ret=s.objects['Body_SideUpperReturn']
    original=[ret.data.vertices[r*6].co.copy()*1000 for r in range(6)]
    def at_y(path,y):
        for a,b in zip(path,path[1:]):
            if a.y<=y<=b.y:return a.lerp(b,(y-a.y)/(b.y-a.y))
        return path[0].copy() if y<path[0].y else path[-1].copy()
    rows=[]
    for y,w in [(108,.08),(111,.25),(125,.8),(150,1),(180,1),(205,.6),(215,.2),(218,.08)]:
        a=at_y(original,y);a.x-=1.2
        b=at_y(lower,y);b.x+=3.5;b.z=max(a.z+4,b.z-3)
        b=a.lerp(b,w)
        row=[]
        for f in [0,.035,.18,.42,.55,.68,.84,.965,1]:
            q=a.lerp(b,f)
            # One purposeful inward crease, not a rounded trough.
            q.x-=2.2*w*math.sin(math.pi*f)
            row.append(q)
        rows.append(row)
    _replace_grid_keep_modifiers(ret,rows,{4:.20})
    _surface(ret,3,.28,5);changed.add(ret.name)
    return {'trim':'changing shoulder/turn-in section; top mounting rail retained',
            'return':'short tapered inward fold over y108..218; previous full-width rear scoop removed',
            'channel':'short visible recessed strip over a deeper folded inner curtain; upper tips and lower coverage retained',
            'channel_depth_stations_mm':drops,'main_panel_boundary_unchanged':True}


def _seat_side(s, changed):
    o=s.objects['Body_SeatSide']; assert len(o.data.vertices)==231
    old=[[v.co.copy()*1000 for v in o.data.vertices[r*11:(r+1)*11]] for r in range(21)]
    ts=[0,.035,.10,.20,.36,.53,.64,.675,.70,.725,.75,.80,.92,.97,1]
    rows=[]
    for r,row in enumerate(old):
        # Four upper return controls and the lower assembly rail stay fixed.
        a,b=row[4].copy(),row[10].copy()
        y=a.y; fade=ease(r/2)*ease((20-r)/2)
        a.z-=3.5*fade*bell(y,-160,150)
        out=[p.copy() for p in row[:4]]
        for t in ts:
            p=a.lerp(b,t)
            p.x+=(2.8+4.0*bell(y,-70,130))*math.sin(math.pi*t)*fade
            # Real shallow, narrow seat-side recess; broad lower band rolls in.
            groove_center=.715-.095*max(-1,min(1,(y+205)/75))
            groove_window=ease((y+295)/35)*(1-ease((y+145)/35))
            groove=3.8*bell(y,-205,43)*groove_window*math.exp(-((t-groove_center)/.036)**2)
            p.x-=groove*fade
            p.x-=1.2*bell(y,-205,70)*math.sin(math.pi*t)**2*ease((t-.80)/.20)*fade
            out.append(p)
        # Preserve the end sections exactly by interpolating their old face.
        if r in (0,20):
            key=[0,.04,.20,.50,.80,.96,1]
            for j,t in enumerate(ts):
                k=min(next((k for k in range(6) if t<=key[k+1]),5),5)
                out[4+j]=row[4+k].lerp(row[5+k],(t-key[k])/(key[k+1]-key[k]))
        rows.append(out)
    _replace_grid_keep_modifiers(o,rows,{4:.24})
    _surface(o,3,.35,7); changed.add(o.name)
    mid=s.objects['Body_MidSideCover']; assert len(mid.data.vertices)==200
    for i,v in enumerate(mid.data.vertices):
        r,c=divmod(i,25)
        w=math.sin(math.pi*r/7)**2*math.sin(math.pi*c/24)**2
        # A shallow cast-plastic shoulder, not an extruded flat triangle.
        v.co.x+=.004*w
    mid.data.update(); _surface(mid,3,.28,5);changed.add(mid.name)
    return {'seat_side_control_grid':[21,len(rows[0])],
            'groove_depth_mm':3.8,'top_four_rails_and_lower_boundary_retained':True,
            'end_sections_retained':True,'triangle_boundary_retained':True}


def _seats_tail(s, changed):
    rider=s.objects['Seat_Rider']; assert len(rider.data.vertices)==80
    for i,v in enumerate(rider.data.vertices):
        r,c=divmod(i,10)
        if c<=3:
            p=v.co*1000
            # Slight saddle valley and firmer rear roll, with underside fixed.
            v.co.z+=.001*(3.8*bell(p.y,-445,65)-2.0*bell(p.y,-305,100))*(1-c/4)
    rider.data.update()
    changed.update(o.name for o in s.objects if o.type=='MESH' and o.data==rider.data)
    pillion=s.objects['Seat_Pillion'];assert len(pillion.data.vertices)==42
    for i,v in enumerate(pillion.data.vertices):
        r,c=divmod(i,6)
        if r>=4 and c<=3:
            weight=[0,0,0,0,.28,1,.72][r]*[1,1,.72,.15][c]
            v.co.y+=.008*weight
            v.co.z+=.006*weight
    pillion.data.update()
    crease=pillion.data.attributes.get('crease_edge')
    if crease:
        for e in pillion.data.edges:
            a,b=e.vertices
            if a//6==b//6==5 and max(a%6,b%6)<=3:
                crease.data[e.index].value=max(.24,crease.data[e.index].value)
    changed.update(o.name for o in s.objects if o.type=='MESH' and o.data==pillion.data)
    tail=s.objects['Body_Tail'];assert len(tail.data.vertices)==36
    for r in range(1,5):
        w=[0,.18,.7,1,.65,0][r]
        for c,dx,dz in [(2,2,-1),(3,-6,4),(4,-7,2)]:
            tail.data.vertices[r*6+c].co+=Vector((dx,0,dz))*.001*w
    # Remove the unsupported dome behind the pillion, narrowing the upper
    # tip while retaining the lower taillight seat and root-ear mounting band.
    for r,scale,drop in [(0,.80,4),(1,.85,8),(2,.94,3)]:
        for c in range(3):
            p=tail.data.vertices[r*6+c].co
            p.x*=scale
            p.z-=drop*.001
    crease=tail.data.attributes.get('crease_edge')
    if crease:
        for e in tail.data.edges:
            a,b=e.vertices
            if a%6==b%6==2 and max(a//6,b//6)<=4:
                crease.data[e.index].value=max(.42,crease.data[e.index].value)
    tail.data.update();_surface(tail,4,.35,7);changed.add(tail.name)
    # The independent cheek's existing live tail cut follows the new return.
    cheek=s.objects['Body_PillionSidePanel']
    for i,v in enumerate(cheek.data.vertices):
        r,c=divmod(i,7)
        w=math.sin(math.pi*r/7)**2*math.sin(math.pi*c/6)**2
        v.co.x+=.003*w;v.co.z+=.002*w
    cheek.data.update();_surface(cheek,3,.35,6);changed.add(cheek.name)
    base=s.objects['Body_PillionBase']
    _surface(base,3,.25,5);changed.add(base.name)
    for o in (rider,pillion):_surface(o,3)
    return {'rider':'localized valley/rear roll; underside fixed',
            'pillion':'more upright front shoulder/wall; pan interface fixed',
            'tail':'stronger side ridge/lower return and narrowed upper tip; front boundary and lower taillight land fixed',
            'carrier_mount_region':'must inspect against retained root ears after evaluation'}


def _carrier(s,changed):
    from rebuild_five_r61 import loft
    o=s.objects['LicensePlate_Carrier'];mat=o.data.materials[0]
    old=[o.matrix_world@v.co*1000 for v in o.data.vertices]
    assert len(old)==64
    rings=[];stations=[]
    for r in range(8):
        y,z=old[r*8].y,old[r*8].z
        t=(-y-808)/150
        width=35+29*t+26*(1-ease(t/.40))+16*bell(t,.35,.22)
        # Broad root and shoulders narrow into the rear fold; a single closed
        # moulded part replaces the previous constant rail-like side sections.
        profile=[(-1,0),(-.89,3),(-.65,3),(0,5),(.65,3),(.89,3),(1,0),
                 (1,-4),(.66,-10),(0,-18),(-.66,-10),(-1,-4)]
        rings.append([[width*x,y,z+dz] for x,dz in profile])
        stations.append([y,z,width])
    obj=loft(s,o.name,rings,mat,1.4)
    # Continuous normals along the moulded sweep; mark only genuine cross-
    # section corners sharp. Flat shading each ring would invent a tiled skin.
    for f in obj.data.polygons:f.use_smooth=True
    bm=bmesh.new();bm.from_mesh(obj.data)
    for e in bm.edges:
        if len(e.link_faces)==2:
            e.smooth=e.calc_face_angle(0)<math.radians(36)
    bm.to_mesh(obj.data);bm.free();obj.data.update()
    changed.add(obj.name)
    for lab in ['L','R']:
        side=-1 if lab=='L' else 1
        names=['Indicator_Rear_Housing_'+lab,'Indicator_Rear_Lens_'+lab,
               'Indicator_Rear_Bulb_'+lab]
        for name in names:
            obj=s.objects[name]
            if obj.data.users>1:obj.data=obj.data.copy()
            def deform(p):
                q=p.copy();t=ease((abs(p.x)-143)/43)
                q.z=853+(p.z-853)*(1-.30*t)
                q.x+=side*3*t
                return q
            _world_edit(obj,deform);changed.add(name)
        bridge=s.objects['Indicator_Rear_Bridge_'+lab]
        if bridge.data.users>1:bridge.data=bridge.data.copy()
        def taper(p):
            q=p.copy();t=ease((abs(p.x)-38)/54)
            q.y=-915+(p.y+915)*(1-.28*t)
            q.z=853+(p.z-853)*(1-.20*t)
            return q
        _world_edit(bridge,taper);changed.add(bridge.name)
    return {'moulded_carrier_stations_y_z_halfwidth_mm':stations,
            'plate_pose_root_ears_and_lamp_positions_retained':True,
            'rear_lamps':'shared shell/lens/bulb deformation retains seating'}


def apply(scene):
    assert scene.get('revision')=='r64','Fresh r64 scene required; no replay on r65'
    assert not scene.objects['Body_SeatSide'].get('r65_body_applied'), 'Already applied'
    changed=set(); before=set(scene.objects.keys())
    notes={}
    notes['tank']=_tank(scene,changed)
    notes['main']=_main(scene,changed)
    notes['trim']=_trim(scene,changed)
    notes['seat_side']=_seat_side(scene,changed)
    notes['seats_tail']=_seats_tail(scene,changed)
    notes['carrier']=_carrier(scene,changed)
    for n in changed:
        scene.objects[n]['r65_body_applied']=True
        scene.objects[n]['revision']='r65'
    bpy.context.view_layer.update()
    adjacent=[['Body_TankSideTrim','Body_SideFairing'],['Body_TankSideTrim','Body_Tank'],
              ['Body_SeatSide','Body_MidSideCover'],['Body_SeatSide','Body_Tail'],
              ['Body_PillionSidePanel','Body_Tail'],['Body_Tail','Seat_Pillion'],
              ['Body_SeatSide','Seat_Rider'],['Body_SideUpperReturn','Body_SideFairing'],
              ['Body_SideUpperReturn','Body_SideIntakeInner_L'],
              ['Body_SideUpperReturn','Body_SideIntakeInner_R'],
              ['LicensePlate_Carrier','Tire_Rear']]
    for lab in ['L','R']:
        adjacent += [['Body_SideIntakeInner_'+lab,n]
                     for n in ['Engine_CylinderHead','Engine_HeadCover','Engine_Cylinders']]
    adjacent=[p for p in adjacent if all(n in scene.objects for n in p)]
    installation=[]
    for lab in ['L','R']:
        installation += [['LicensePlate_Carrier','LicensePlate_RootEar_'+lab],
                         ['Indicator_Rear_Housing_'+lab,'Indicator_Rear_Lens_'+lab],
                         ['Indicator_Rear_Stem_'+lab,'Indicator_Rear_Housing_'+lab]]
    installation += [['LicensePlate_Carrier','LicensePlate_Crossmember'],
                     ['LicensePlate_Carrier','LicensePlate_IndicatorBridge']]
    return {'changed':sorted(changed),'created':sorted(set(scene.objects.keys())-before),
            'notes':notes,'adjacent_pairs':adjacent,'installation_pairs':installation,
            'acceptance':'NOT_PASSED; candidate requires integrated views and geometry audit'}
