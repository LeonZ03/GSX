import bpy,sys,json,hashlib,traceback,time
from pathlib import Path
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'scripts'))
STATUS=V/'qa/r53_preview_status.json';SOURCE=V/'model_history/GSX250R.blend'
try:
    h=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    STATUS.write_text(json.dumps({'state':'building','source_sha256':h}))
    from rebuild_front_r53 import apply,export
    report=apply(bpy.context.scene)
    from audit_front_r53 import run as audit
    qa=audit(bpy.context.scene)
    report['parent_sha256']=h
    report['implementation_sha256']=hashlib.sha256((V/'scripts/rebuild_front_r53.py').read_bytes()).hexdigest()
    (V/'qa/r53_candidate.json').write_text(json.dumps(report,indent=2))
    export(bpy.context.scene,V/'qa/r53_candidate_controls')
    STATUS.write_text(json.dumps({'state':'rendering_candidate'}))
    from render_head_r53 import run
    images=run('r53_candidate')
    STATUS.write_text(json.dumps({'state':'rendering_parent'}))
    before={k:str(V/'renders/head_r53'/('r52_'+k+'.png')) for k in ['oblique','front','side','top']}
    if not all(Path(p).exists() for p in before.values()):
        bpy.ops.wm.open_mainfile(filepath=str(SOURCE));before=run('r52')
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==h
    STATUS.write_text(json.dumps({'state':'complete','source_unchanged':True,'candidate':images,'before':before},indent=2))
except Exception:
    STATUS.write_text(json.dumps({'state':'failed','error':traceback.format_exc()}));raise
