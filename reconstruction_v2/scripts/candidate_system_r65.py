import bpy,json,sys,traceback,time
from pathlib import Path
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'scripts'))
STATUS=V/'qa/r65_candidate_status.json'
def state(x,**kw):STATUS.write_text(json.dumps(dict(state=x,**kw),indent=2))
try:
 from integrate_system_r65 import apply,export,digest,MODULES
 state('applying')
 report=apply(bpy.context.scene)
 report['implementation']={n+'.py':digest(V/'scripts'/(n+'.py')) for n in MODULES+['integrate_system_r65','audit_system_r65','render_system_r65']}
 (V/'qa/r65_candidate.json').write_text(json.dumps(report,indent=2))
 export(bpy.context.scene,report['changed'],V/'qa/r65_candidate_controls')
 state('auditing',changed=len(report['changed']))
 from audit_system_r65 import run
 qa=run(bpy.context.scene,report);(V/'qa/r65_geometry.json').write_text(json.dumps(qa,indent=2))
 state('rendering',changed=len(report['changed']))
 from render_system_r65 import run
 images=run('candidate_r65')
 assert digest(V/'model_history/GSX250R.blend')==report['parent_sha256']
 state('complete',images=images,changed=len(report['changed']),parent_source_unchanged=True)
except Exception:
 state('failed',error=traceback.format_exc());raise
