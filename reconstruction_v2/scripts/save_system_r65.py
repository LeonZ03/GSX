"""Strictly replay the reviewed r65 candidate into the sole working source."""
import bpy,json,sys,traceback
from pathlib import Path
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'scripts'))
SOURCE=V/'model_history/GSX250R.blend';STATUS=V/'qa/r65_save_status.json'
def state(x,**kw):STATUS.write_text(json.dumps(dict(state=x,**kw),indent=2))
try:
 from integrate_system_r65 import apply,export,digest,signature
 cert=json.loads((V/'qa/r65_visual_review.local.json').read_text())
 candidate=json.loads((V/'qa/r65_candidate.json').read_text())
 assert digest(SOURCE)==candidate['parent_sha256']==cert['parent_sha256']
 for n,h in candidate['implementation'].items():assert digest(V/'scripts'/n)==h,n
 assert cert['geometry_sha256']==digest(V/'qa/r65_geometry.json')
 assert len(cert['reviewed_images'])>=16
 for entry in cert['reviewed_images'].values():assert digest(Path(entry['path']))==entry['sha256'],entry['path']
 qa=json.loads((V/'qa/r65_geometry.json').read_text())
 assert not cert.get('unresolved_new_defects',True),'Review must explicitly resolve new defects'
 assert not qa['missing'] and not qa['skipped'] and not qa['visible_nonrender_geometry']
 for n,q in qa['quality'].items():
  assert not q['empty'] and not any(q[k] for k in ['boundary','nonmanifold','zero_area','self_unresolved']),(n,q)
 assert not any(p['count'] for p in qa['nonmating_pairs'].values()),'Unresolved nonmating surface intersections'
 assert all(p['count']>0 for p in qa['installation_pairs'].values()),'Missing installation contact'
 state('replaying_reviewed_candidate')
 report=apply(bpy.context.scene)
 expected={k:v for k,v in candidate.items() if k!='implementation'}
 (V/'qa/r65_replay_report.json').write_text(json.dumps(report,indent=2))
 if json.loads(json.dumps(report))!=expected:
  export(bpy.context.scene,report['changed'],V/'qa/r65_replay_controls')
 assert json.loads(json.dumps(report))==expected,'Candidate source replay mismatch'
 current=V/'data/current_controls';export(bpy.context.scene,report['changed'],current)
 for n in report['changed']:
  filename=n+'_r65.json';assert digest(current/filename)==digest(V/'qa/r65_candidate_controls'/filename),n
 s=bpy.context.scene;s['revision']='r65';s.name='GSX250R_Reconstruction_V2_Gray_r65'
 s['stage_B']=s['stage_C']=s['visual_acceptance']='NOT_PASSED'
 s['review_note']='r65 full-system owner-photo refinement; multi-angle reviewed; not calibrated physical 1:1 certification'
 s['mechanical_r65_status']='INTEGRATED_REFERENCE_REVIEW; photo likeness NOT_PASSED'
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE))
 report['source_sha256']=digest(SOURCE);report['implementation']=candidate['implementation']
 report['geometry_report_sha256']=cert['geometry_sha256']
 (V/'qa/r65_integration.json').write_text(json.dumps(report,indent=2))
 manifest=json.loads((current/'manifest.json').read_text())
 manifest.update(revision='r65',status='NOT_PASSED',model_local_commit=None,source_sha256=report['source_sha256'],model_sha256=report['source_sha256'])
 for n in report['changed']:
  filename=n+'_r65.json';manifest['files'][filename]=digest(current/filename)
 manifest['r65']={'entry':'integrate_system_r65.apply, fresh r64 only','changed':report['changed'],'created':report['created'],'removed':report['removed'],
  'authoritative':'model_history/GSX250R.blend','basis':'IMG62/63/65/66/69/70/72/74/75 and commercial reference details; current owner attachments preserved',
  'shape_acceptance':'NOT_PASSED; multi-angle optimization, not calibrated 1:1','render_caches':'Disposable process only; never save'}
 (current/'manifest.json').write_text(json.dumps(manifest,indent=2))
 state('saved_reading_back',source_sha256=report['source_sha256'])
 bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
 from readback_system_r65 import run
 run(report)
except Exception:
 state('failed',error=traceback.format_exc());raise
