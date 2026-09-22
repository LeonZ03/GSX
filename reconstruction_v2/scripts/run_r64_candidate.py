import bpy,sys,json,hashlib,traceback
from pathlib import Path
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'scripts'))
SOURCE=V/'model_history/GSX250R.blend';STATUS=V/'qa/r64_candidate_status.json'
def record(state,**kw):STATUS.write_text(json.dumps(dict(state=state,**kw),indent=2))
try:
 parent=hashlib.sha256(SOURCE.read_bytes()).hexdigest();record('building')
 from rebuild_owner_panels_r64 import apply,export
 report=apply(bpy.context.scene);report.update(parent_sha256=parent,implementation_sha256=hashlib.sha256((V/'scripts/rebuild_owner_panels_r64.py').read_bytes()).hexdigest())
 (V/'qa/r64_candidate.json').write_text(json.dumps(report,indent=2));export(bpy.context.scene,V/'qa/r64_candidate_controls')
 record('checking')
 from audit_owner_panels_r64 import run as audit
 qa=audit(bpy.context.scene,report['changed']);(V/'qa/r64_geometry.json').write_text(json.dumps(qa,indent=2))
 record('rendering')
 from render_owner_panels_r64 import run
 images=run('r64_candidate',keys=['side','front_oblique','head_join','seat_join','right_side'])
 assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==parent
 record('complete',source_unchanged=True,images=images)
except Exception:
 record('failed',error=traceback.format_exc());raise
