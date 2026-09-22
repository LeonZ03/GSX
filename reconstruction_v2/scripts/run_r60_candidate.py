import bpy,sys,json,hashlib,traceback,os
from pathlib import Path
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'scripts'))
SOURCE=V/'model_history/GSX250R.blend';STATUS=V/'qa/r60_candidate_status.json'
try:
    original=hashlib.sha256(SOURCE.read_bytes()).hexdigest();STATUS.write_text(json.dumps({'state':'building'}))
    from refine_tank_r60 import apply,export
    report=apply(bpy.context.scene)
    report.update(parent_sha256=original,implementation_sha256=hashlib.sha256((V/'scripts/refine_tank_r60.py').read_bytes()).hexdigest())
    (V/'qa/r60_candidate.json').write_text(json.dumps(report,indent=2));export(bpy.context.scene,V/'qa/r60_candidate_controls')
    STATUS.write_text(json.dumps({'state':'checking'}));from audit_tank_r59 import run as audit
    audit(bpy.context.scene,revision='r60')
    STATUS.write_text(json.dumps({'state':'rendering'}));from render_tank_r60 import run
    images=run('r60_candidate')
    if os.environ.get('GSX_R60_PARENT')=='1':
        STATUS.write_text(json.dumps({'state':'rendering_parent'}));bpy.ops.wm.open_mainfile(filepath=str(SOURCE));run('r59')
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==original
    STATUS.write_text(json.dumps({'state':'complete','source_unchanged':True,'images':images},indent=2))
except Exception:
    STATUS.write_text(json.dumps({'state':'failed','error':traceback.format_exc()}));raise
