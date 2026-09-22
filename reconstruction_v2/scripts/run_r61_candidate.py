import bpy,sys,json,hashlib,traceback
from pathlib import Path
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'scripts'))
SOURCE=V/'model_history/GSX250R.blend';STATUS=V/'qa/r61_candidate_status.json'
try:
 original=hashlib.sha256(SOURCE.read_bytes()).hexdigest();STATUS.write_text(json.dumps({'state':'building'}))
 from rebuild_five_r61 import apply,export
 report=apply(bpy.context.scene);report.update(parent_sha256=original,implementation_sha256=hashlib.sha256((V/'scripts/rebuild_five_r61.py').read_bytes()).hexdigest())
 (V/'qa/r61_candidate.json').write_text(json.dumps(report,indent=2));export(bpy.context.scene,V/'qa/r61_candidate_controls')
 STATUS.write_text(json.dumps({'state':'checking'}));from audit_five_r61 import run as audit
 qa=audit(bpy.context.scene,report['changed'])
 for n,q in qa['quality'].items():
  assert q['vertices'] and q['faces']>=4 and not any(q[k] for k in ['boundary','nonmanifold','zero_area','self_unresolved']),(n,q)
  assert len(q['components'])<=2,(n,q['components'])
 assert not any(q['count'] for q in qa['nonmating_pairs'].values()),'Nonmating intersection'
 for n,count in qa['intentional_mount_contacts'].items():
  assert count>0 or qa['contained_mount_probes'].get(n,{}).get('center_inside_shell'),('Mount missing',n)
 STATUS.write_text(json.dumps({'state':'rendering'}));from render_five_r61 import run
 images=run('r61_candidate');assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==original
 STATUS.write_text(json.dumps({'state':'complete','source_unchanged':True,'images':images},indent=2))
except Exception:
 STATUS.write_text(json.dumps({'state':'failed','error':traceback.format_exc()}));raise
