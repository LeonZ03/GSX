import bpy,sys,json,hashlib,traceback
from pathlib import Path
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'scripts'))
SOURCE=V/'model_history/GSX250R.blend';STATUS=V/'qa/r54_candidate_status.json'
try:
    original=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    STATUS.write_text(json.dumps({'state':'building','source_sha256':original}))
    from rebuild_upper_head_r54 import apply,export
    report=apply(bpy.context.scene)
    report.update(parent_sha256=original,implementation_sha256=hashlib.sha256((V/'scripts/rebuild_upper_head_r54.py').read_bytes()).hexdigest())
    (V/'qa/r54_candidate.json').write_text(json.dumps(report,indent=2));export(bpy.context.scene,V/'qa/r54_candidate_controls')
    STATUS.write_text(json.dumps({'state':'checking'}))
    from audit_upper_head_r54 import run as audit
    audit(bpy.context.scene)
    STATUS.write_text(json.dumps({'state':'rendering_candidate'}))
    from render_upper_head_r54 import run
    after=run('r54_candidate')
    before={k:str(V/'renders/upper_head_r54'/('r53_'+k+'.png')) for k in after}
    if not all(Path(p).exists() for p in before.values()):
        STATUS.write_text(json.dumps({'state':'rendering_parent'}));bpy.ops.wm.open_mainfile(filepath=str(SOURCE));before=run('r53')
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==original
    STATUS.write_text(json.dumps({'state':'complete','source_unchanged':True,'after':after,'before':before},indent=2))
except Exception:
    STATUS.write_text(json.dumps({'state':'failed','error':traceback.format_exc()}));raise
