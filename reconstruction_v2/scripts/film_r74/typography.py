"""Camera-space vector artwork for the final tracking shot. No external font dependency."""
from pathlib import Path
import math
import bpy

# 100-unit, cut-corner display capitals. Inner contours have opposite winding.
GLYPHS={
'G':[[(16,0),(86,0),(86,21),(27,21),(23,25),(23,75),(27,79),(64,79),(64,61),(44,61),(44,43),(86,43),(86,100),(16,100),(0,84),(0,16)]],
'S':[[(16,0),(84,0),(84,21),(26,21),(22,25),(22,36),(26,40),(68,40),(84,56),(84,84),(68,100),(0,100),(0,79),(57,79),(62,74),(62,64),(58,60),(16,60),(0,44),(0,16)]],
'X':[[(0,0),(28,0),(47,31),(67,0),(94,0),(62,49),(95,100),(67,100),(47,68),(27,100),(-1,100),(32,49)]],
'2':[[(0,0),(65,0),(81,16),(81,44),(65,60),(26,60),(22,64),(22,79),(81,79),(81,100),(0,100),(0,55),(16,39),(55,39),(59,35),(59,25),(55,21),(0,21)]],
'5':[[(0,0),(81,0),(81,21),(22,21),(22,39),(65,39),(81,55),(81,84),(65,100),(0,100),(0,79),(55,79),(59,75),(59,64),(55,60),(0,60)]],
'0':[[(16,0),(66,0),(82,16),(82,84),(66,100),(16,100),(0,84),(0,16)],[(27,21),(22,26),(22,74),(27,79),(55,79),(60,74),(60,26),(55,21)]],
'R':[[(0,0),(70,0),(86,16),(86,47),(70,63),(60,63),(89,100),(59,100),(32,63),(23,63),(23,100),(0,100)],[(23,21),(23,43),(59,43),(63,39),(63,25),(59,21)]]
}
# Lightweight tracked maker line. Co-ordinates are relative to the 24 px cap height.
MAKER={
'S': [[(3,0),(19,0),(19,4),(5,4),(5,10),(16,10),(19,13),(19,21),(16,24),(0,24),(0,20),(14,20),(14,14),(3,14),(0,11),(0,3)]],
'U': [[(0,0),(5,0),(5,19),(6,20),(14,20),(15,19),(15,0),(20,0),(20,20),(16,24),(4,24),(0,20)]],
'Z': [[(0,0),(20,0),(20,4),(7,20),(20,20),(20,24),(0,24),(0,20),(13,4),(0,4)]],
'K': [[(0,0),(5,0),(5,10),(7,10),(15,0),(21,0),(11,12),(22,24),(16,24),(7,14),(5,14),(5,24),(0,24)]],
'I': [[(0,0),(5,0),(5,24),(0,24)]]
}

def easing(t):
    t=min(1,max(0,t))
    return 1-(1-t)**3
def title(s,camera):
    col=bpy.data.collections.new('Titles | Vector lettering')
    s.collection.children.link(col)
    anchor=bpy.data.objects.new('End title | Film gate',None)
    col.objects.link(anchor)
    anchor.parent=camera
    anchor.location=(0,0,-.09)
    anchor.empty_display_size=.012
    for f in range(481,577):
        s.frame_set(f)
        unit=.09*36/(1920*camera.data.lens)
        anchor.scale=(unit,unit,unit)
        anchor.keyframe_insert(data_path='scale',frame=f)
    def ink(label,color):
        m=bpy.data.materials.new('Ink | '+label)
        m.use_nodes=True
        m.diffuse_color=(*[min(1,c) for c in color],1)
        nt=m.node_tree
        nt.nodes.clear()
        out=nt.nodes.new('ShaderNodeOutputMaterial')
        e=nt.nodes.new('ShaderNodeEmission')
        e.location=(-310,0)
        e.inputs[0].default_value=(*color,1)
        nt.links.new(e.outputs[0],out.inputs['Surface'])
        m.cycles.emission_sampling='NONE'
        return m
    ice=ink('Cold white',(11,12.2,14))
    yellow=ink('Wheel yellow',(1.87,2.4,.001))
    blue=ink('Racing blue',(.005,.44,2.75))
    slate=ink('Mist',(.56,.88,1.32))
    def component(name,rings,x,y,m,begin,fmt='main'):
        # Wait until the tracking shot has cleared the right edge of the tyre.
        begin=519+round((begin-504)*.742)
        curve=bpy.data.curves.new(name,'CURVE')
        curve.dimensions='2D'
        curve.fill_mode='BOTH'
        curve.resolution_u=1
        for path in rings:
            spl=curve.splines.new('POLY')
            spl.points.add(len(path)-1)
            for p,(dx,dy) in zip(spl.points,path):p.co=(dx,-dy,0,1)
            spl.use_cyclic_u=True
        curve.materials.append(m)
        o=bpy.data.objects.new(name,curve)
        col.objects.link(o)
        o.parent=anchor
        for attr in ('visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter','visible_shadow'):
            setattr(o,attr,False)
        for f,off in [(1,True),(begin-1,True),(begin,False)]:
            o.hide_render=off
            o.hide_viewport=off
            o.keyframe_insert(data_path='hide_render',frame=f)
            o.keyframe_insert(data_path='hide_viewport',frame=f)
        for f in range(begin,begin+12):
            u=easing((f-begin+1)/12)
            if fmt=='line':
                o.location=(x-960,540-y,0)
                o.scale=(u,1,1)
            elif fmt=='small':
                o.location=(x-960+20*(1-u),540-y-12*(1-u),0)
                o.scale=(1,u,1)
            else:
                o.location=(x-960+78*(1-u),540-y,0)
                o.scale=(u,1,1)
            o.keyframe_insert(data_path='location',frame=f)
            o.keyframe_insert(data_path='scale',frame=f)
    x0=1218
    x=x0
    for i,c in enumerate('GSX250R'):
        shape=[[((cx+.29*(100-cy))*.843,cy*.843) for cx,cy in path]for path in GLYPHS[c]]
        component(f'Series {i+1} / {c}',shape,x,505,yellow if c=='R' else ice,511+2*i)
        x+=.843*([95,91,108,90,90,91,93][i])
    x=x0+33
    for i,c in enumerate('SUZUKI'):
        shape=[[(a*1.1,b*.91)for a,b in contour]for contour in MAKER[c]]
        component(f'Maker {i+1} / {c}',shape,x,455,ice,504+i,'small')
        x+=36.5
    component('Accent / cobalt',[[(4,0),(20,0),(16,12),(0,12)]],1465,460,blue,511,'small')
    component('Accent / lime',[[(4,0),(20,0),(16,12),(0,12)]],1489,460,yellow,513,'small')
    component('Rule / chrome',[[(0,0),(272,0),(272,2.1),(0,2.1)]],1527,465,slate,512,'line')
    return col

if __name__=='__main__':
    import sys
    folder=Path(__file__).resolve().parents[2]/'renders'/'film_r74'/sys.argv[sys.argv.index('--')+1]
    folder.mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.frame_end=576
    s.render.engine='CYCLES'
    s.cycles.samples=32
    s.render.threads_mode='FIXED'
    s.render.threads=3
    s.cycles.max_bounces=0
    s.cycles.use_denoising=False
    s.cycles.device='CPU'
    s.render.use_persistent_data=True
    s.render.resolution_percentage=100
    s.render.resolution_x=1920
    s.render.resolution_y=1080
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=-.48
    s.render.film_transparent=True
    s.render.use_border=True
    s.render.use_crop_to_border=True
    s.render.border_min_x=1152/1920
    s.render.border_max_x=1
    s.render.border_min_y=360/1080
    s.render.border_max_y=720/1080
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGBA'
    c=bpy.data.cameras.new('Title film gate')
    c.sensor_width=36
    c.clip_start=.025
    c.lens=54
    o=bpy.data.objects.new('Title camera',c)
    s.collection.objects.link(o)
    s.camera=o
    title(s,o)
    args=sys.argv[sys.argv.index('--')+2:]
    for f in (map(int,args) if args else range(519,545)):
        s.frame_set(f)
        s.render.filepath=str(folder/f'{f:04d}.png')
        bpy.ops.render.render(write_still=True)
