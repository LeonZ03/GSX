"""Photo-guided bodywork in mm. A single half cage per bilateral moulding.
The radial sweeps and the inboard channels remain editable independently.
Run inside Blender, from the packed r67 parent only. No implicit save.
"""
import math, json, hashlib
from pathlib import Path
import bpy,bmesh
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

V=Path(__file__).resolve().parents[1]
PARENT='6001e55c8997dac41e893c2bde570d1caf472b50e3e7d1c50f6cc68e660636a5'
SOURCE=V/'model_history/GSX250R.blend'
Q=V/'qa'
O=bpy.data.objects
MA=bpy.data.materials
BASE=V/'data/current_controls'
def original(n):
    return json.loads((BASE/(n+'_r65.json')).read_text())
def smooth(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)
def bell(t,c,w):
    return math.exp(-((t-c)/w)**2)
def vec(a):
    return np.asarray(a,dtype=float)
def lerp(a,b,t):
    return vec(a)*(1-t)+vec(b)*t
def mm(o,fn):
    mat=o.matrix_world.copy()
    inv=mat.inverted()
    for v in o.data.vertices:
        v.co=inv@Vector(fn(vec(mat@v.co)*1000)*.001)
    o.data.update()

class Skin:
    def __init__(self):
        self.pts=[];self.faces=[];self.slots=[];self.idx={};self.hard={}
    def add(self,p):
        k=tuple(round(float(x),5) for x in p)
        if k not in self.idx:
            self.idx[k]=len(self.pts);self.pts.append(tuple(p))
        return self.idx[k]
    def grid(self,rows,folds=None,stations=None,ink=None):
        ids=[[self.add(x) for x in row] for row in rows]
        h,w=len(ids),len(ids[0])
        assert all(len(row)==w for row in ids)
        for i in range(h-1):
            for j in range(w-1):
                f=(ids[i][j],ids[i][j+1],ids[i+1][j+1],ids[i+1][j])
                assert len(set(f))==4,(i,j,f)
                self.faces.append(f);self.slots.append(ink(i,j) if ink else 0)
        for j,k in (folds or {}).items():
            for i in range(h-1):self.hard[tuple(sorted([ids[i][j],ids[i+1][j]]))]=k
        for i,k in (stations or {}).items():
            for j in range(w-1):self.hard[tuple(sorted([ids[i][j],ids[i][j+1]]))]=k
    def put(self,n,wall=2,sub=2,mirror=True,edge=.64,more=(),keep=(),side=1):
        o=O[n]
        mats=list(o.data.materials)
        me=bpy.data.meshes.new(n+'_r68_Surface')
        me.from_pydata((vec(self.pts)*.001).tolist(),[],self.faces)
        me.update()
        for m in mats:me.materials.append(m)
        for m in more:me.materials.append(MA['COL_R67_'+m])
        bm=bmesh.new();bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        if sum(f.normal.x*f.calc_area()*side for f in bm.faces)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
        count={tuple(sorted(v.index for v in e.verts)):e.is_boundary for e in bm.edges}
        bm.to_mesh(me);bm.free()
        for f,idx in zip(me.polygons,self.slots):
            f.material_index=idx;f.use_smooth=True
        cr=me.attributes.new('crease_edge','FLOAT','EDGE')
        for e in me.edges:
            k=tuple(sorted(e.vertices))
            cr.data[e.index].value=self.hard.get(k,edge if count[k] else 0)
        o.data=me
        # Keep live sleeve passages and any selected assembly interfaces after
        # a new, continuous, natively quad skin. No voxel bake on the finish.
        keepmods=[m for m in o.modifiers if m.type=='BOOLEAN' and any(t in m.name for t in keep)]
        for m in list(o.modifiers):
            if m not in keepmods:o.modifiers.remove(m)
        if mirror:
            m=o.modifiers.new('R68_Bilateral','MIRROR');m.use_mirror_merge=False
        m=o.modifiers.new('R68_Surface','SUBSURF');m.levels=m.render_levels=sub
        m=o.modifiers.new('R68_Wall','SOLIDIFY');m.thickness=.001*wall;m.offset=-1
        m.use_even_offset=False;m.thickness_clamp=1.6
        for m in keepmods:o.modifiers.move(o.modifiers.find(m.name),len(o.modifiers)-1)
        return o

def fairing():
    # The upper moulding is lofted BETWEEN two design lines. Columns 5-12
    # continue around the motor into the keel, sharing the same vertices.
    #  x  y  z along the lip, x y z along the lower arris, transverse crown
    sections=[
        (200, 12,593, 197, 16,579, 1),
        (202, 17,597, 199, 22,575, 2),
        (211, 53,622, 201, 52,558, 5),
        (221,102,645, 205, 98,534, 8),
        (224,142,650, 212,146,505,10),
        (224,159,651, 210,165,490,10),
        (223,190,651, 210,184,481,11),
        (223,229,650, 210,210,471,12),
        (224,266,649, 209,238,465,12),
        (226,288,651, 207,276,459,12),
        (228,316,660, 205,318,457,12),
        (231,354,673, 202,345,460,11),
        (233,390,686, 201,363,466,10),
        (235,418,695, 203,370,480, 9),
        (236,454,707, 206,388,501, 8),
        (237,498,720, 210,424,528, 7),
        (237,530,724, 213,467,554, 6),
        (234,555,721, 215,518,582, 5),
        (231,604,712, 216,580,611, 4),
        (223,662,702, 212,641,640, 4),
        (209,708,694, 205,691,665, 3),
        (191,746,692, 193,730,681, 2),
        (170,765,695, 178,758,688, 1),
        (150,776,698, 156,774,694, .4),
        (142,778,699, 144,778,696, .2)]
    skin=Skin();rows=[]
    for i,raw in enumerate(sections):
        a,b=vec(raw[:3]),vec(raw[3:6]);w=raw[-1]
        row=[]
        for t in [0,.018,.065,.23,.49,.70,.84,.91,.96,.99,1]:
            p=lerp(a,b,t)
            p[0]+=w*(.93*math.sin(math.pi*t)+.28*math.sin(2*math.pi*t))
            row.append(p)
        rows.append(row)
    skin.grid(rows,{2:.18,7:.12})
    a0=5;a1=12
    rails=[[r[-1] for r in rows[a0:a1+1]]]
    # Bottom contour follows the real painted edge above the black lower pan.
    # Unequal station spacing keeps the re-entrant motor corner round.
    for y0,y1,z0,z1,x0,x1,crown,bow in [
        (181,367,475,451,209,199,2,-3),
        (193,369,453,418,209,194,3,-4),
        (202,369,423,383,208,187,4,-5),
        (208,367,390,351,205,182,7,-3),
        (201,366,365,329,202,179,9,0),
        (170,368,335,302,201,175,9,1),
        (111,374,301,278,195,171,8,1),
        ( 33,380,265,254,179,166,7,1),
        (-39,381,242,240,161,160,6,1),
        (-92,375,225,232,150,156,2,1),
        (-98,370,220,230,149,155,0,0)]:
        row=[]
        for j,t in enumerate([0,.075,.20,.37,.60,.82,.95,1]):
            y=y0*(1-t)+y1*t;z=z0*(1-t)+z1*t+bow*math.sin(math.pi*t)
            x=x0*(1-t)+x1*t+crown*math.sin(math.pi*t)
            if z0<=225:
                z=np.interp(y,[-100,-30,40,123,202,276,327,354,371],[220,218,216,214,215,218,223,227,230])+(5 if z0==225 else 0)
                x=np.interp(y,[-100,40,123,202,276,327,371],[149,154,157,159,160,158,155])+(2 if z0==225 else 0)
            row.append((x,y,z))
        rails.append(row)
    skin.grid(rails,{5:.08},{7:.23})
    skin.put('Body_SideFairing',2.2,3,keep=('SleeveClearance',))

def trim():
    # Ridge, S badge face, and a rolled undercut. The S-surround edge is
    # independent of the nose and the grey inner return.
    rows=[]
    for y,tx,tz,bx,bz,crown in [
       (-50,144,789,146,784,1),(-45,148,794,149,782,2),
       (-24,160,801,164,773,5),(12,176,805,178,764,8),
       (58,187,804,191,751,11),(107,188,802,197,737,12),
       (147,192,799,200,719,12),(178,196,794,201,697,13),
       (200,196,787,201,681,13),(232,196,774,202,666,12),
       (258,195,762,203,662,11),(278,195,753,203,661,10),
       (304,196,741,204,665,9),(350,195,722,203,678,7),
       (393,194,704,201,691,3),(404,194,699,199,695,1)]:
        row=[]
        for t,fac in [(0,0),(.035,.19),(.13,.47),(.31,.85),(.38,.96),(.41,1),(.46,1.01),(.76,.84),(.91,.56),(.98,.15),(1,0)]:
            row.append((tx+(bx-tx)*t+crown*fac,y,tz+(bz-tz)*t))
        rows.append(row)
    skin=Skin();skin.grid(rows,{5:.57,8:.26},{7:.20,11:.28})
    skin.put('Body_TankSideTrim',1.95,3,keep=('TankClearance',))
    # Recessed connectors bridging the tank underside and dark S-trim.
    rows=[]
    for y,x,z,bx,bz in [(-62,84,782,112,765),(-47,98,790,125,762),(-10,114,793,145,758),
                        (55,130,798,165,751),(121,162,791,178,745),(175,164,788,184,739),
                        (220,165,784,187,728),(283,143,803,184,714),(340,97,819,178,707),(388,105,809,179,707),(432,125,789,178,703)]:
        a=[x,y,z];b=[bx-30*(1-smooth((y-50)/90)),y,bz]
        rows.append([lerp(a,b,t)+vec([4*math.sin(math.pi*t),0,0]) for t in [0,.05,.4,.78,.96,1]])
    skin=Skin();skin.grid(rows,{2:.32})
    skin.put('Body_TankUnderCowl',1.8,2,keep=('UnderCowlFit',))
    # Shoulder behind the silver-grey flange: the dark inner liner continues
    # down behind the fairing so the frame stays visible only below the intake.
    for side,label in [(-1,'L'),(1,'R')]:
        rows=[]
        for y,x,tz,bz in [(-63,133,713,637),(-46,136,717,597),(-21,142,721,580),
                          (12,160,727,566),(65,167,735,562),(116,174,737,580),
                          (159,177,720,596),(215,176,687,618),(270,176,678,624),
                          (310,174,680,639),(378,175,699,665),(417,176,697,685)]:
            rows.append([(side*(x+dx),y,tz+(bz-tz)*t) for t,dx in [(0,0),(.08,1),(.33,4),(.56,3),(.67,1),(.92,-2),(1,-3)]])
        skin=Skin();skin.grid(rows,{3:.35})
        skin.put('Body_SideIntakeInner_'+label,1.8,2,False,side=side)
    rows=[]
    for y,x,z,tx,tz in [(-37,174,606,173,612),(-32,179,599,174,616),
                          (-5,189,586,176,633),(19,195,593,179,645),(60,205,621,182,658),
                          (103,214,644,185,671),(145,216,649,186,677),(180,217,650,185,674),
                          (215,215,649,184,662),(239,213,650,185,657),(256,210,649,188,654)]:
        a=[x,y,z];b=[tx,y,tz]
        rows.append([lerp(a,b,t)+vec([1.2*math.sin(math.pi*t),0,.3*math.sin(math.pi*t)]) for t in [0,.05,.28,.52,.60,.91,1]])
    skin=Skin();skin.grid(rows,{3:.65},{3:.65,5:.40})
    skin.put('Body_SideUpperReturn',1.8,2)

def seat_panels():
    # The upper roll meets the rider pad. The indented spear cuts diagonally
    # across the body and dies into the lower right corner of the panel.
    rows=[]
    # y, inner and outer upper X/Z, outer Y/Z/X, channel position and depth
    for y,xin,zin,xt,zt,yb,zb,xb,f,d in [
       (-490,114,799,143,791,-490,731,139,.48,0),
       (-485,118,798,144,789,-481,728,141,.49,0),
       (-460,129,780,146,774,-448,717,144,.50,0),
       (-418,139,761,158,754,-397,696,151,.52,0),
       (-382,142,744,164,735,-353,670,157,.55,0),
       (-358,138,737,164,727,-315,646,162,.56,0),
       (-320,138,729,163,719,-269,622,168,.59,0),
       (-289,134,726,158,715,-233,603,175,.63,0),
       (-272,128,726,154,715,-216,596,178,.66,1),
       (-263,122,726,152,715,-207,596,178,.67,6),
       (-250,116,725,151,715,-193,599,178,.68,7),
       (-210,108,729,145,723,-154,610,180,.68,7),
       (-168,98,739,142,736,-112,625,182,.70,6),
       (-152,98,742,142,742,-97,631,183,.71,4),
       (-145,100,746,141,746,-91,633,183,.72,1),
       (-136,102,750,141,750,-83,636,184,.72,0),
       (-105,109,775,141,760,-56,647,185,.72,0),
       (-78,120,787,143,768,-30,658,187,.72,0),
       (-50,128,792,148,773,-3,668,188,.72,0),
       (-21,137,783,159,765,32,678,189,.72,0),
       (30,157,768,176,747,81,693,191,.72,0),
       (80,169,751,189,730,123,707,194,.72,0),
       (120,182,736,193,719,151,710,196,.72,0),
       (126,184,733,194,718,154,710,196,.72,0)]:
        # Relocate the transition into the rear cowl. Opposite obliques
        # constrain the shoulder break more than the near-side photo does.
        rear=bell(yb,-306,90)
        front=smooth((yb+210)/105)*smooth((170-yb)/100)
        zb+=12*rear-8*front
        yb+=13*rear
        a=vec([xt,y,zt]);b=vec([xb,yb,zb])
        row=[[xin,y,zin],lerp([xin,y,zin],a,.54)+[0,0,2],lerp([xin,y,zin],a,.85)+[0,0,1],a]
        for t,amount in [(.08,0),(.26,0),(f-.13,0),(f-.055,0),(f-.03,.1),(f-.012,.92),(f+.013,1),(f+.033,.2),(f+.06,0),(.89,0),(.976,0),(1,0)]:
            p=lerp(a,b,t);p[0]+=(4+6*bell(y,-200,156))*math.sin(math.pi*t)-d*amount
            row.append(p)
        rows.append(row)
    skin=Skin();skin.grid(rows,{3:.31,8:.32,11:.35,14:.40},{8:.42,9:.21,13:.20},lambda i,j:int(8<=i<14 and j in (8,9,10)))
    skin.put('Body_SeatSide',1.9,2,more=['BlackPlastic'],keep=('SeatClearance','TankInterface','PanelSeam'))
    # Folded lower side covers have a broad upper facet and a narrow lower
    # heel. They sit behind the painted upper, with a real panel line.
    rows=[]
    for y,x,zt,yb,xb,zb in [
        (-425,139,704,-421,133,693),(-416,141,705,-405,134,676),
        (-366,147,690,-324,139,624),(-303,153,661,-235,141,528),
        (-239,158,627,-181,132,454),(-215,161,618,-156,126,417),
        (-191,162,618,-139,124,411),(-151,165,626,-108,133,416),
        (-100,166,645,-77,140,480),(-62,167,663,-50,147,550),
        (-39,166,679,-33,153,601),(-26,164,685,-24,159,652)]:
        row=[]
        for t,swell in [(0,0),(.05,1),(.20,6),(.33,10),(.38,11),(.44,9),(.75,3),(.96,0),(1,-1)]:
            p=lerp([x,y,zt],[xb,yb,zb],t)
            p[0]+=swell*min(1,(zt-zb)/120);row.append(p)
        rows.append(row)
    skin=Skin();skin.grid(rows,{4:.74},{5:.52,8:.32})
    skin.put('Body_MidSideCover',2.1,3)

def front_map(p):
    # Common headlight, screen, brow and optical-tool space, in millimetres.
    x,y,z=p
    return vec([x,y+.215*(z-750)-79,z+.128*(z-750)-44])

def nose():
    o=O['Tool_R53NoseCage']
    assert len(o.data.vertices)==707
    me=o.data
    # These IDs are the original, uncut upper brow/cheek interface in r65.
    # Keep its front optical rim and replace the broad lateral return with
    # directed spans and an inset upper black panel.
    co=vec([v.co[:] for v in me.vertices])*1000
    out=vec([front_map(p) for p in co])
    # Traverse the existing face strip on each side instead of relying on
    # a left-hand vertex offset across the welded bridge.
    def indexing(start,h,w):
        cells=me.polygons[start:start+(h-1)*(w-1)]
        uses={}
        for i,f in enumerate(cells):
            for vi in f.vertices:uses.setdefault(vi,set()).add(i)
        lookup={tuple(sorted(fs)):vi for vi,fs in uses.items()}
        return np.array([[lookup[tuple(sorted(r*(w-1)+c for r in (i-1,i) for c in (j-1,j) if 0<=r<h-1 and 0<=c<w-1))]
                           for j in range(w)] for i in range(h)])
    for k,sign in enumerate([1,-1]):
        s=k*264
        cheek=indexing(s+104,9,11)
        ret=indexing(s+184,9,11)
        # upper edge, lower edge of the black inner panel, lower lip
        stations=[
            (166,207,808, 177,207,804, 190,207,796),
            (165,220,811, 179,220,803, 190,220,791),
            (162,262,817, 181,262,801, 191,262,771),
            (154,319,842, 189,322,797, 194,322,745),
            (158,374,875, 195,377,799, 198,378,718),
            (163,421,902, 201,424,805, 201,427,701),
            (171,460,930, 207,464,811, 204,469,706),
            (181,494,950, 212,514,817, 207,510,715),
            (188,519,960, 215,556,824, 209,539,719)]
        for i,rr in enumerate(stations):
            a,b,c=vec(rr).reshape(3,3)
            if i==8:a=out[ret[i,0]]*[sign,1,1]
            h=min(1,(b[2]-c[2])/70)
            w=min(1,(a[2]-b[2])/55)
            row=[a,lerp(a,b,.06)+[w*1.5,0,0],lerp(a,b,.30)+[w*4,0,0],
                 lerp(a,b,.83)+[w*1,0,0],lerp(a,b,.96)+[-w*1.4,0,0],b,
                 lerp(b,c,.055)+[h*4,0,0],lerp(b,c,.29)+[h*7,0,0],
                 lerp(b,c,.66)+[h*6,0,0],lerp(b,c,.93)+[h*1,0,0],c]
            for vi,p in zip(ret[i],row):out[vi]=vec(p)*[sign,1,1]
        # Preserve the lamp aperture. The aft cheek rows flow into the
        # black return and rejoin the swept blue lower shoulder.
        for i,weight in [(2,.04),(3,.12),(4,.35),(5,.75),(6,.96),(7,1)]:
            top=out[cheek[i,0]]*[sign,1,1]
            rail={2:(136,747,715),3:(152,686,716),4:(174,629,715),
                  5:(193,589,713),6:(205,562,717),7:(208,549,719)}[i]
            mid={2:(151,735,756),3:(179,681,772),4:(201,630,787),
                 5:(211,590,801),6:(215,572,814),7:(214,563,821)}[i]
            mid,rail=vec(mid),vec(rail)
            row=[top,lerp(top,mid,.06)+[1,0,0],lerp(top,mid,.30)+[5,0,0],
                 lerp(top,mid,.83)+[3,0,0],lerp(top,mid,.96)+[.6,0,0],mid,
                 lerp(mid,rail,.055)+[3,0,0],lerp(mid,rail,.29)+[6,0,0],
                 lerp(mid,rail,.66)+[5,0,0],lerp(mid,rail,.93)+[1,0,0],rail]
            for j,vi in enumerate(cheek[i]):
                out[vi]=lerp(out[vi],row[j]*[sign,1,1],weight)
        for i in range(8):
            for j in range(5):
                me.polygons[s+184+10*i+j].material_index=1
        # Support edges either side of the cowl reveal.
        cr=me.attributes['crease_edge']
        bykey={tuple(sorted(e.vertices)):e.index for e in me.edges}
        for j,crease in [(5,.66),(8,.17)]:
            for i in range(8):
                cr.data[bykey[tuple(sorted((ret[i,j],ret[i+1,j])))]].value=crease
        for j in range(5):
            cr.data[bykey[tuple(sorted((ret[-1,j],ret[-1,j+1])))]].value=.68
    me.vertices.foreach_set('co',(out*.001).astype('f').ravel());me.update()
    o.modifiers[-1].use_even_offset=False
    o.modifiers[-1].thickness=.00215

def head():
    # Keep original object identities for all live lamp and screen cutters.
    for n in ['Tool_R53NoseCage','Body_NoseAssembly']:
        O[n].data.materials.append(MA['COL_R67_BlackPlastic'])
    nose()
    # The two exact aperture subtractions can meet at a valence-four
    # edge. Close the resulting mask, then soften only the final corner.
    mask=O['Headlight_InnerMask']
    m=mask.modifiers.new('R68_OpticalSeal','REMESH')
    m.mode='VOXEL';m.voxel_size=.00049;m.use_smooth_shade=True
    m=mask.modifiers.new('R68_Fillet','SMOOTH');m.factor=.3;m.iterations=4
    for o in list(bpy.context.scene.objects):
        n=o.name
        if o.type!='MESH':continue
        if ((not o.hide_render and n.startswith(('Headlight_','Windscreen','Body_WindscreenSeat','Mirror_')))
                or n.startswith(('Tool_R53PositionOpening_','Tool_R65ScreenSlot_'))):
            mm(o,front_map)
            if n.startswith("Tool_R65ScreenSlot_") and n.endswith("_1"):
                o.location.x+=.00024 if "_R_" in n else -.00024
        elif n=='Cockpit_InnerPanel':
            mm(o,lambda p:lerp(p,front_map(p),smooth((p[1]-280)/220)))
        elif n.startswith(('Cockpit_R65_Hood','Dashboard_CowlRim')):
            mm(o,lambda p:p+[0,-30*smooth((p[2]-936)/52),-11*smooth((p[2]-953)/62)])

def part(n,mat,collection='Collection_Body'):
    assert not O.get(n),n
    me=bpy.data.meshes.new(n+'_r68')
    o=O.new(n,me)
    group=bpy.data.collections.get(collection) or bpy.context.scene.collection
    group.objects.link(o)
    me.materials.append(MA['COL_R67_'+mat])
    o['finish_revision']='r67';o['revision']='r68'
    return o

def wings():
    # Upper cowl returns from its leading inner edge over a rounded ridge,
    # back down to the lateral panel. Separate swept lower lip below it.
    rows=[]
    for y,x,z,xr,zr,xe,ze in [
       (457,214,768,216,767,215,765),
       (462,214,769,219,766,218,761),
       (482,216,764,226,758,224,747),
       (506,217,758,232,750,230,736),
       (531,217,753,236,743,232,727),
       (559,214,749,237,738,231,721),
       (600,203,744,236,730,229,714),
       (648,184,742,229,722,223,705),
       (696,166,738,218,714,212,697),
       (733,150,730,202,708,195,694),
       (753,141,722,185,705,180,695),
       (770,133,714,161,704,158,698),
       (782,130,710,143,704,140,700),
       (787,128,709,131,706,130,703)]:
        a,b,c=vec([x-3.6*smooth((y-462)/38),y,z]),vec([xr,y,zr]),vec([xe,y,ze])
        f=min(1,(xr-x)/18)
        row=[a,lerp(a,b,.08),lerp(a,b,.38)+[0,0,1.2*f],lerp(a,b,.79)+[0,0,1.6*f],
             lerp(a,b,.95),b,lerp(b,c,.13)+[.3*f,0,0],lerp(b,c,.58)+[f,0,0],lerp(b,c,.93),c]
        rows.append(row)
    n='R68_NoseShoulder';part(n,'Blue')
    skin=Skin();skin.grid(rows,{5:.50,8:.18});skin.put(n,1.55,3,edge=.46)
    # The lateral lip points backwards. Its cantilevered tip has a real
    # underside and a return, rather than a line on the side panel.
    rows=[]
    for y,x,z,xe,ze in [
       (412,216,744,219,742),(418,216,744,222,738),
       (443,218,738,229,726),(474,220,731,234,715),
       (504,219,727,236,714),(522,218,726,236,717),
       (537,217,724,235,718),(550,214,721,232,716),
       (570,211,717,227,714),(589,211,715,224,712)]:
        a,b=vec([x,y,z]),vec([xe+2.0*smooth((y-478)/30),y,ze]);f=min(1,(xe-x)/11)
        rows.append([a,lerp(a,b,.10)+[0,0,.5*f],lerp(a,b,.37)+[2*f,0,2*f],
                     lerp(a,b,.65)+[3*f,0,2*f],lerp(a,b,.76)+[2.5*f,0,1.1*f],lerp(a,b,.94),b])
    n='R68_FairingBlade';part(n,'Blue')
    skin=Skin();skin.grid(rows,{3:.47});skin.put(n,1.55,3,edge=.44)
    # Inset shadow wall joining the S trim to the main cowl and the lamp.
    rows=[]
    for y,x,tz,bx,bz in [
        (246,191,646,217,639),(268,188,659,218,636),(285,187,671,218,638),
        (340,184,681,223,650),(385,182,703,224,663),(420,183,720,226,675),
        (458,188,727,228,693),(506,190,738,228,704),
        (542,190,741,226,704),(582,177,723,221,698),(630,162,716,215,689),
        (680,146,718,205,683),(721,131,728,188,681),(752,126,728,163,686),
        (772,120,717,143,692),(777,119,712,135,695)]:
        a,b=vec([x,y,tz]),vec([bx,y,bz])
        row=[a,lerp(a,b,.09)+[-1,0,-5],lerp(a,b,.32)+[-5,0,-10],lerp(a,b,.66)+[-2,0,-8],lerp(a,b,.91),b]
        rows.append(row)
    n='R68_DuctFloor';part(n,'BlackPlastic')
    skin=Skin();skin.grid(rows,{3:.38});skin.put(n,1.4,2)

def signal():
    # One continuous mapping for lens, housing, rubber, nut and lamp.
    # The original stem axis was at y590 z854. New nut centre lies in the
    # new cowl beside the amber reflector, above the shoulder return.
    def turn(p):
        x,y,z=p;sgn=1 if x>0 else -1
        u=abs(x)-220
        return vec([sgn*(208.5+u*.88),602+(y-590)*(1.15+.76*smooth((u-27)/26))+u*.210,
                    790+(z-854)*1.18-1.7*smooth(u/106)])
    for o in list(bpy.context.scene.objects):
        if o.name.startswith(('Indicator_Stem_','Indicator_MountNut_')):
            mm(o,turn)

def lathe(n,mat,point,axis,profile,segments=32,trims=None,bevel=0):
    o=part(n,mat,'Collection_Details')
    ctr=Vector(point);axis=Vector(axis).normalized()
    u=axis.cross(Vector((0,0,1)) if abs(axis.z)<.9 else Vector((0,1,0))).normalized()
    w=axis.cross(u)
    v=[];f=[]
    for d,r in profile:
        for i in range(segments):
            t=math.tau*i/segments
            v.append((ctr+axis*d+r*(u*math.cos(t)+w*math.sin(t)))*.001)
    for j in range(len(profile)-1):
        for i in range(segments):
            b=j*segments;k=b+i;l=b+(i+1)%segments
            f.append((k,l,l+segments,k+segments))
    f+=[tuple(reversed(range(segments))),tuple(range(len(v)-segments,len(v)))]
    me=o.data;me.from_pydata(v,[],f);me.update()
    for p in me.polygons:
        p.use_smooth=p.index<len(f)-2
    if trims:
        for name in trims[0]:me.materials.append(MA['COL_R67_'+name])
        for p in me.polygons:
            p.material_index=trims[1].get(p.index//segments,0) if p.index<len(f)-2 else (trims[1].get(-1,0) if p.index==len(f)-1 else 0)
    if bevel:
        m=o.modifiers.new('R68_RolledEdge','BEVEL');m.width=bevel*.001;m.segments=2
        m=o.modifiers.new('R68_Highlights','WEIGHTED_NORMAL')
    return o

def forks():
    # The reflector is a separate ribbed disc with a moulded black backing.
    for s,lab in [(1,'R'),(-1,'L')]:
        c=(s*114,605,537);axis=(s,0,0)
        lathe('R68_ForkPuck_'+lab,'BlackPlastic',c,axis,
              [(-12,8),(-3,11),(-1,22),(1,25.4),(5,25.4),(6,24),(6,21.8),(5,21.6)],64)
        lathe('R68_ForkAmber_'+lab,'Amber',c,axis,
              [(4.8,21),(5.6,22),(6.6,22),(7,21.5),(7.25,20),(7.13,19),(7.4,18),(7.6,12),(7.7,6)],64)
        # The old patch of orange on the fork tube is covered by the new disc.
        O['Fork_Lower_'+lab].data.materials[0]=MA['COL_R67_GlossBlack']

def detail_mounts():
    # Surface-normal fasteners are located on the final subdivided surfaces.
    dg=bpy.context.evaluated_depsgraph_get()
    specs=[('SideFairing',107,574,6.5),('SideFairing',95,244,12),
           ('SideFairing',-27,232,9.5),('SeatSide',93,714,6.6),('MidSideCover',-101,531,9.2)]
    cache={}
    for i,(base,y,z,r) in enumerate(specs):
        obj=O['Body_'+base]
        if base not in cache:cache[base]=BVHTree.FromObject(obj,dg)
        for sign,lab in [(1,'R'),(-1,'L')]:
            p,n,face,dist=cache[base].ray_cast(Vector((sign*.34,y*.001,z*.001)),Vector((-sign,0,0)),.26)
            if p is None:raise ValueError((base,y,z))
            if n.x*sign<0:n=-n
            key='R68_PanelBolt_'+lab+'_'+str(i)
            lathe(key,'BlackPlastic',p*1000,n,[(-2.2,r*.44),(-1.2,r*.92),(.6,r),(1.4,r*.93),(1.57,r*.72),(1.1,r*.64)],32)
            lathe(key+'_Cap','Steel' if i!=4 else 'GlossBlack',p*1000,n,[(1,r*.46),(1.5,r*.64),(2.6,r*.56),(2.8,r*.34),(2.7,r*.27)],24)
            lathe(key+'_Socket','BlackPlastic',p*1000,n,[(2.63,r*.236),(2.82,r*.231)],6)

def tank():
    # Fade out the hard diagonal crease and soften the front shoulder into
    # the knee recess. Leave cap, mounting rails and seat-clearance cutter.
    me=O['Body_Tank'].data
    for v in me.vertices:
        i,j=divmod(v.index,18)
        a=smooth((i-2)/5)*smooth((19-i)/4)
        dx,dz={4:(-1,-.7),5:(-2,-1.2),6:(-3.1,-2.1),7:(-6,-2.2),
               8:(4,-2),9:(11,-2),10:(13,0),11:(6,0),12:(2,0)}.get(j,(0,0))
        v.co+=Vector((a*dx*.001,0,a*dz*.001))
    cr=me.attributes.get('crease_edge')
    if cr:
        for e in me.edges:
            a,b=e.vertices
            if a%18 in (6,7,8) and b%18==a%18:
                cr.data[e.index].value*=.52
    me.update()

def backer():
    # Between the air intake and engine cases is a recessed dark panel, not
    # an extension of the glossy fairing. Keep the cases and rear shock open.
    rows=[]
    for y,x,zt,zb in [(-70,120,605,556),(-58,126,619,519),(-22,132,608,497),
                      (20,143,596,488),(72,152,588,478),(105,155,572,480),
                      (156,154,557,474),(206,152,543,469),(239,149,535,489)]:
        rows.append([(x+dx,y,zt+(max(zb,510)-zt)*t) for t,dx in [(0,0),(.05,0),(.62,-3),(.73,-8),(.93,-11),(1,-12)]])
    n='R68_IntakeBaffle';part(n,'BlackPlastic')
    skin=Skin();skin.grid(rows,{2:.5});skin.put(n,1.8,2)
    # Neutral grey highlight across the recessed upper flange.
    O['Body_SideUpperReturn'].data.materials[0]=MA['COL_R67_Graphite']

def badge():
    # Bevelled stamped silver crest. The centre follows the moulded face.
    dg=bpy.context.evaluated_depsgraph_get()
    tree=BVHTree.FromObject(O['Body_TankSideTrim'],dg)
    for sign,lab in [(1,'R'),(-1,'L')]:
        o=part('R68_SideCrest_'+lab,'Silver','Collection_Details')
        profile=[(-23,7),(-3,21),(1,20),(23,8),(15,3),(0,11),(-4,8),
                 (23,-7),(3,-21),(-1,-20),(-23,-8),(-15,-3),(0,-11),(4,-8)]
        # Mirrored bodies carry a readable insignia on both sides.
        vs=[]
        for h in (-1.2,2.1):
            for u,w in profile:
                y=268+sign*u;z=704+w
                p,normal,face,dist=tree.ray_cast((.32*sign,.001*y,.001*z),(-sign,0,0),.25)
                assert p is not None
                vs.append(p+Vector((h*.001*sign,0,0)))
        k=len(profile)
        fs=[tuple(range(k)),tuple(reversed(range(k,2*k)))]
        fs+=[(i,i+k,k+(i+1)%k,(i+1)%k) for i in range(k)]
        me=o.data;me.from_pydata(vs,[],fs);me.update()
        bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(me);bm.free()
        b=o.modifiers.new('R68_Stamp','BEVEL');b.width=.00075;b.segments=3
        o.modifiers.new('R68_CrestNormals','WEIGHTED_NORMAL')
    m=MA['COL_R67_Livery_trim'];bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    m.node_tree.links.remove(bs.inputs['Base Color'].links[0])
    bs.inputs['Base Color'].default_value=(.022,.025,.03,1)
    bs.inputs['Roughness'].default_value=.41

def indicators():
    # Separate tapered reflective rear shell and convex clear optical lens.
    # The common profile turns into the stalk at its inner end.
    for side,lab in [(-1,'L'),(1,'R')]:
        for isglass in [False,True]:
            n=('Indicator_' if isglass else 'Indicator_Base_')+lab
            o=O[n];mat=o.data.materials[0]
            rings=([(-1.15,.97),(0,1),(4,.98),(10,.86),(15,.6),(17.4,.27),(17.8,.08)] if isglass else
                   [(-28,.09),(-27,.34),(-24,.60),(-17,.83),(-7,.97),(-.4,1),(0,.98)])
            pts=[];faces=[];N=40;inv=o.matrix_world.inverted()
            for d,w in rings:
                for k in range(N):
                    t=math.tau*k/N;c=math.cos(t);h=math.sin(t)
                    x=276+40*w*c+min(d,0)*.42
                    z=790+18*w*h*(1-.28*c)+3.6*w*c
                    y=616+d+.26*(x-276)-5*w*w*c*c
                    pts.append(inv@Vector((x*.001*side,y*.001,z*.001)))
            for j in range(len(rings)-1):
                for k in range(N):
                    a=j*N+k;b=j*N+(k+1)%N
                    faces.append((a,b,b+N,a+N))
            faces.extend([tuple(reversed(range(N))),tuple(range(len(pts)-N,len(pts)))])
            me=bpy.data.meshes.new(n+'_r68_Leaf')
            me.from_pydata(pts,[],faces);me.materials.append(mat);me.update()
            bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
            bm.to_mesh(me);bm.free()
            for p in me.polygons:p.use_smooth=True
            o.modifiers.clear();o.data=me
            m=o.modifiers.new('R68_LensRadius','SUBSURF');m.levels=m.render_levels=2
        # Orange reflector remains under the lens, behind the highest point.
        o=O['Indicator_Bulb_'+lab]
        pts=[o.matrix_world@v.co for v in o.data.vertices]
        ctr=sum(pts,Vector())/len(pts)
        mm(o,lambda p:(p-vec(ctr)*1000)*[.91,.45,.87]+[side*276,622,790])

def hugger():
    # Only the leading sector of the rear tyre has a splash shield. Keep
    # the crown uncovered as in the owner's current right-side views.
    rows=[]
    for ang,rad,w in [(83.7,334,73),(82.5,335,75),(77,335,79),(70,337,84),
                      (61,338,86),(52,339,82),(47,338,77),(45,338,72)]:
        row=[]
        for u in [-1,-.96,-.91,-.83,-.62,-.24,0,.24,.62,.83,.91,.96,1]:
            a=math.radians(ang+4*abs(u)**3*smooth((72-ang)/27))
            r=rad-11*abs(u)**2-6*smooth((abs(u)-.85)/.15)
            # Chain guard passes beside the left shoulder at x=-76 mm.
            half=min(w,70.5) if u<0 else w
            row.append([u*half,-715+r*math.sin(a),313.9+r*math.cos(a)])
        rows.append(row)
    o=part('R68_RearSplashShield','BlackPlastic')
    sk=Skin();sk.grid(rows,{2:.38,10:.38});sk.put(o.name,2.1,2,False)
    # Orient by its radial direction (the surface straddles the centreline).
    bm=bmesh.new();bm.from_mesh(o.data)
    if sum(f.normal.y*f.calc_area() for f in bm.faces)<0:
        bmesh.ops.reverse_faces(bm,faces=list(bm.faces));bm.to_mesh(o.data)
    bm.free()

def apply():
    s=bpy.context.scene
    assert s.get('revision')=='r67' and hashlib.sha256(SOURCE.read_bytes()).hexdigest()==PARENT
    assert Path(bpy.data.filepath).resolve()==SOURCE.resolve()
    from owner_running_gear_r68 import mechanical
    fairing();trim();seat_panels();head();wings();signal();forks();tank();backer()
    mechanical();indicators();hugger()
    bpy.context.view_layer.update()
    detail_mounts();badge()
    from owner_finish_r68 import finish
    finish()
    s['revision']='r68';s['geometry_revision']='r68'
    s.name='GSX250R_Owner_r68'
    s['r68_scope']='IMG62/63/69/70/66 body, front and trim. Design sections, not measured tolerances'
    bpy.context.view_layer.update()
    assert O['Body_Tank'].data==O['Tool_TankR47SurfaceNormals'].data
