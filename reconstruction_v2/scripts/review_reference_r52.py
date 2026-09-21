"""Read-only reference-oriented review; never save the render cache."""
import bpy, sys, json, traceback, hashlib
from pathlib import Path
from mathutils import Vector
V=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(V/'scripts'))
OUT=V/'renders/reference_r52'; OUT.mkdir(parents=True,exist_ok=True)
STATUS=V/'qa/r52_review_status.json'

def render_views(tag):
    s=bpy.context.scene
    from render_front_junction_r50 import run
    run(tag,[])
    s.render.resolution_x=s.render.resolution_y=1000
    s.render.resolution_percentage=100
    s.display.shading.background_type='VIEWPORT'
    s.display.shading.background_color=(.82,.82,.82)
    s.display.shading.show_cavity=True
    for name,eye,target,lens in [
        ('front',(-1.9,3.1,1.65),(0,.04,.61),62),
        ('rear',(1.9,-3.1,1.55),(0,-.05,.62),62),
        ('face',(0,4,1.1),(0,.6,.85),70),
    ]:
        cfg=json.loads((V/'qa/r52_review_cameras.local.json').read_text()).get(name,{})
        eye=cfg.get('eye',eye);target=cfg.get('target',target);lens=cfg.get('lens',lens)
        d=bpy.data.cameras.new('ReferenceReview_'+name)
        o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o)
        o.location=eye;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
        d.type='PERSP';d.lens=lens;d.shift_x=cfg.get('shift_x',0);d.shift_y=cfg.get('shift_y',0);s.camera=o
        s.render.filepath=str(OUT/(tag+'_'+name+'.png'))
        bpy.ops.render.render(write_still=True)

def main():
    src=V/'model_history/GSX250R.blend'
    h=hashlib.sha256(src.read_bytes()).hexdigest()
    s=bpy.context.scene
    names=['Body_SideFairing','Body_UpperSideCowl','Cockpit_InnerPanel','Tool_R51NoseCage','Windscreen','Body_WindscreenSeat','Body_Tank','Body_TankSideTrim','Body_Tail','Seat_Rider','Seat_Pillion']
    data={}
    for n in names:
        o=s.objects[n]
        data[n]={'vertices_mm':[[round(c*1000,4) for c in v.co] for v in o.data.vertices],'faces':[list(f.vertices) for f in o.data.polygons],'matrix':[list(r) for r in o.matrix_world],'props':{k:str(v) for k,v in o.items()},'hidden':o.hide_render,'materials':[(m.name,list(m.diffuse_color)) for m in o.data.materials]}
    (V/'qa/r52_parent_controls.json').write_text(json.dumps(data,indent=2))
    STATUS.write_text(json.dumps({'state':'rendering','source_sha256':h}))
    render_views('r51')
    assert hashlib.sha256(src.read_bytes()).hexdigest()==h
    STATUS.write_text(json.dumps({'state':'complete','source_unchanged':True,'source_sha256':h}))

if __name__=='__main__':
    try:main()
    except Exception:
        STATUS.write_text(json.dumps({'state':'failed','error':traceback.format_exc()}));raise
