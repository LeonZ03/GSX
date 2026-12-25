"""Matched inspection cameras. Process-local lights and frozen meshes only."""
import bpy,time,json
from mathutils import Vector,Matrix
from owner_shell_r68 import V,Q,SOURCE
from render_owner_r68 import studio
from color_owner_r67 import digest

VIEWS={
 'exhaust':((1.36,-2.45,.881),(.247,-.743,.47),1130,896,149),
 'stand':((-1.54,.22,.22),(-.191,.015,.146),1000,1100,123),
 'back':((2.62,-2.94,1.04),(0,-.21,.568),1536,1024,61),
 'profile':((3.65,.53,1.015),(.145,.534,.877),1280,900,142),
 'oblique':((1.93,2.37,1.32),(.067,.485,.842),1344,920,94),
 'front':((.06,2.90,1.01),(0,.575,.870),1090,960,106),
 'rider':((0,-.125,1.505),(-.008,.430,.958),1344,942,43),
 'mount':((.40,.01,1.29),(-.042,.396,.969),1280,870,53),
 'tail':((.032,-2.30,.92),(0,-.893,.831),1136,1060,78),
 'carrier':((1.48,-1.65,1.049),(.0,-.841,.807),1300,955,87),
 'all':((3.85,.603,1.002),(0,-.035,.609),1664,1030,57),
 'hero':((3.5,2.38,1.55),(0,0,.62),1750,1150,62),
 'port':((-2.43,1.65,1.34),(0,.197,.735),1460,965,64),
 'tail_side':((1.92,-.72,.990),(0,-.820,.809),1120,890,103)}
CROPS={62:(766,549,1260,945),63:(610,590,1160,1025)}
def render(tag,keys,samples=10,scale=1):
    s=bpy.context.scene;folder=V/'renders'/tag;folder.mkdir(parents=True,exist_ok=True)
    start=time.time();source=digest(SOURCE)
    def log(x):
        with (folder/'progress.txt').open('a') as f:f.write(f'{time.time()-start:.2f} {x}\n')
    log('freeze '+s.get('revision',''))
    o=studio(s);c=o.data;s.cycles.samples=samples
    for key in keys:
        c.shift_x=c.shift_y=0
        if key in CROPS:
            d=json.loads((V/f'calibration/camera_{key}.json').read_text())
            x,y,x1,y1=CROPS[key];w=x1-x;h=y1-y;K=d['K_px']
            M=Matrix(d['R_cv']).to_4x4();M.translation=Vector(d['t_cv_m'])
            o.matrix_world=M.inverted()@Matrix.Diagonal((1,-1,-1,1))
            c.type='PERSP';c.lens=36*K[0][0]/w
            c.shift_x=(x+w/2-K[0][2])/w;c.shift_y=(K[1][2]-y-h/2)/w
            w*=2;h*=2
        else:
            eye,target,w,h,lens=VIEWS[key]
            c.type='PERSP';c.lens=lens
            o.location=eye;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
        s.render.resolution_x=round(w*scale);s.render.resolution_y=round(h*scale)
        s.render.filepath=str(folder/f'{key}.png');log(str(key)+' '+s.cycles.device)
        try:bpy.ops.render.render(write_still=True)
        except RuntimeError as e:
            log(str(e));s.cycles.device='CPU';bpy.ops.render.render(write_still=True)
        log('done '+str(key))
    assert digest(SOURCE)==source
    log('source verified')
    return {'folder':str(folder),'n':len(keys),'device':s.cycles.device,'seconds':time.time()-start,'sha256':source}
