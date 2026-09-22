import bpy,sys,json,hashlib,traceback
from pathlib import Path
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'scripts'))
SOURCE=V/'model_history/GSX250R.blend';STATUS=V/'qa/r62_candidate_status.json'
try:
 original=hashlib.sha256(SOURCE.read_bytes()).hexdigest();STATUS.write_text(json.dumps({'state':'building'}))
 from repair_panels_r62 import apply,export
 report=apply(bpy.context.scene);report.update(parent_sha256=original,implementation_sha256=hashlib.sha256((V/'scripts/repair_panels_r62.py').read_bytes()).hexdigest())
 (V/'qa/r62_candidate.json').write_text(json.dumps(report,indent=2));export(bpy.context.scene,V/'qa/r62_candidate_controls')
 STATUS.write_text(json.dumps({'state':'checking'}));from audit_panels_r62 import run as audit
 qa=audit(bpy.context.scene,report['changed'])
 STATUS.write_text(json.dumps({'state':'rendering'}));from render_panels_r62 import run
 images=run('r62_candidate');assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==original
 STATUS.write_text(json.dumps({'state':'complete','source_unchanged':True,'images':images},indent=2))
except Exception:
 STATUS.write_text(json.dumps({'state':'failed','error':traceback.format_exc()}));raise
