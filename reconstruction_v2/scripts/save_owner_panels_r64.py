"""Save a visually reviewed r64 candidate, then reopen and render the sole source."""
import bpy,sys,json,hashlib,traceback
from pathlib import Path
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'scripts'))
SOURCE=V/'model_history/GSX250R.blend';STATUS=V/'qa/r64_save_status.json'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def record(state,**kw):STATUS.write_text(json.dumps(dict(state=state,**kw),indent=2))
try:
 cert=json.loads((V/'qa/r64_visual_review.local.json').read_text())
 assert cert['parent_sha256']==digest(SOURCE)
 for n,h in cert['implementation'].items():assert digest(V/'scripts'/n)==h,n
 assert cert['geometry_sha256']==digest(V/'qa/r64_geometry.json')
 assert len(cert['reviewed_images'])>=8
 qa=json.loads((V/'qa/r64_geometry.json').read_text())
 for n,q in qa['quality'].items():
  assert not q['empty_geometry'] and not any(q[k] for k in ['boundary','nonmanifold','zero_area','self_unresolved']),(n,q)
 for n in ['Body_SideFairing','Body_TankSideTrim','Body_TankUnderCowl','Body_SeatSide','Body_MidSideCover','Body_BellyPan','Body_SideUpperReturn']:
  assert len(qa['quality'][n]['components'])==2,(n,qa['quality'][n]['components'])
 for lab in ['L','R']:assert len(qa['quality']['Body_SideIntakeInner_'+lab]['components'])==1
 assert not any(q['count'] for q in qa['nonmating_pairs'].values()),'Unresolved nonmating intersections'
 assert not qa['visible_nonrender_geometry']
 record('replaying_reviewed_candidate')
 from rebuild_owner_panels_r64 import apply,export,signature
 candidate=json.loads((V/'qa/r64_candidate.json').read_text());s=bpy.context.scene
 report=apply(s)
 assert json.loads(json.dumps(report))=={k:v for k,v in candidate.items() if k not in ['parent_sha256','implementation_sha256']},'Candidate replay mismatch'
 current=V/'data/current_controls';export(s,current)
 for n in report['changed']:
  f=n+'_r64.json';assert digest(V/'qa/r64_candidate_controls'/f)==digest(current/f),f
 manifest=json.loads((current/'manifest.json').read_text())
 manifest.update(revision='r64',status='NOT_PASSED',model_local_commit=None,replay='Fresh r63 -> rebuild_owner_panels_r64.apply; reviewed exact replay; source is authoritative; never save render caches')
 for n in report['changed']:
  p=current/(n+'_r64.json');manifest['files'][p.name]=digest(p)
 manifest['r64']={'entry':'rebuild_owner_panels_r64.apply; fresh r63 only','changed':report['changed'],'authoritative':'model_history/GSX250R.blend','basis':'Owner IMG62/63/69/70; real panel boundary, S trim, recessed channel and independent upper return. Shape remains estimated; B/C NOT_PASSED.'}
 signatures={n:signature(s.objects[n]) for n in report['changed']}
 s['revision']='r64';s.name='GSX250R_Reconstruction_V2_Gray_r64'
 s['stage_B']=s['stage_C']=s['visual_acceptance']='NOT_PASSED'
 s['review_note']='r64 owner-photo side panel reconstruction; provisional camera fit; NOT 1:1 certified'
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE))
 report.update(source_sha256=digest(SOURCE),parent_sha256=cert['parent_sha256'],geometry_report_sha256=cert['geometry_sha256'],changed_signatures=signatures)
 manifest['source_sha256']=manifest['model_sha256']=report['source_sha256']
 (current/'manifest.json').write_text(json.dumps(manifest,indent=2))
 (V/'qa/r64_integration.json').write_text(json.dumps(report,indent=2));record('saved_reading_back')
 bpy.ops.wm.open_mainfile(filepath=str(SOURCE));s=bpy.context.scene
 assert s['revision']=='r64'
 for n,h in signatures.items():assert signature(s.objects[n])==h,n
 for n,h in report['protected_signatures'].items():assert signature(s.objects[n])==h,n
 assert s.objects['Body_Tank'].data==s.objects['Tool_TankR47SurfaceNormals'].data
 (V/'qa/r64_saved_readback.json').write_text(json.dumps({'source_sha256':digest(SOURCE),'changed_match':len(signatures),'protected_match':report['protected_count'],'acceptance':'NOT_PASSED'},indent=2))
 record('rendering_saved_source')
 from render_owner_panels_r64 import run
 images=run('r64',keys=['side','front_oblique','head_join','seat_join','right_side'])
 assert digest(SOURCE)==report['source_sha256']
 record('complete',source_sha256=report['source_sha256'],source_unchanged_by_render=True,images=images)
except Exception:
 record('failed',error=traceback.format_exc());raise
