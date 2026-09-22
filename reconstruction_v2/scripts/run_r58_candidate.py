import bpy,sys,json,hashlib,traceback,os
from pathlib import Path
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'scripts'))
SOURCE=V/'model_history/GSX250R.blend';STATUS=V/'qa/r58_candidate_status.json'
try:
    original=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    STATUS.write_text(json.dumps({'state':'building','parent_sha256':original}))
    from repair_head_seam_r58 import apply,export
    report=apply(bpy.context.scene)
    report.update(parent_sha256=original,implementation_sha256=hashlib.sha256((V/'scripts/repair_head_seam_r58.py').read_bytes()).hexdigest())
    (V/'qa/r58_candidate.json').write_text(json.dumps(report,indent=2));export(bpy.context.scene,V/'qa/r58_candidate_controls')
    if os.environ.get('GSX_R58_AUDIT')=='1':
        STATUS.write_text(json.dumps({'state':'checking'}))
        from audit_seam_r58 import run as audit
        audit(bpy.context.scene)
    STATUS.write_text(json.dumps({'state':'rendering'}))
    from render_seam_r58 import run
    out=run('r58_candidate')
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==original
    STATUS.write_text(json.dumps({'state':'complete','source_unchanged':True,'images':out},indent=2))
except Exception:
    STATUS.write_text(json.dumps({'state':'failed','error':traceback.format_exc()}));raise
