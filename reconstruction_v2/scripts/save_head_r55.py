"""Replay a visually reviewed candidate, validate, save only the original source."""
import bpy,sys,json,hashlib,traceback
from pathlib import Path
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'scripts'))
SOURCE=V/'model_history/GSX250R.blend';STATUS=V/'qa/r55_save_status.json'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def record(state,**kw):STATUS.write_text(json.dumps(dict(state=state,**kw),indent=2))
try:
    cert=json.loads((V/'qa/r55_visual_review.local.json').read_text())
    assert cert['parent_sha256']==digest(SOURCE)
    assert cert['implementation_sha256']==digest(V/'scripts/rebuild_head_r55.py')
    assert cert['geometry_sha256']==digest(V/'qa/r55_geometry.json')
    qa=json.loads((V/'qa/r55_geometry.json').read_text())
    for n,q in qa['quality'].items():
        assert q['vertices'] and not any(q[k] for k in ['boundary','nonmanifold','zero_area']),n
        if q['self_unresolved']:
            existing=qa.get('known_unchanged_issues',{}).get(n)
            assert n=='Body_TankSideTrim' and existing and existing['self_candidates']==q['self_unresolved'] and existing['evaluated_sha256']==q['evaluated_sha256'],n
        assert len(q['components'])==(2 if n in ['Cockpit_InnerPanel','Body_SideFairing','Body_TankSideTrim','Body_BellyPan'] else 1),n
    assert not any(qa['surface_crossing_candidates'].values()),qa['surface_crossing_candidates']
    assert all(qa['intentional_mount_candidates'].values()),'An upper-cowl mounting connection has no surface contact'
    record('replaying_reviewed_candidate')
    from rebuild_head_r55 import apply,export
    from integrate_r47 import signature
    candidate=json.loads((V/'qa/r55_candidate.json').read_text());s=bpy.context.scene
    report=apply(s)
    # Canonical JSON normalizes tuple/list containers while retaining every value.
    replay=json.loads(json.dumps(report))
    (V/'qa/r55_replay_report.json').write_text(json.dumps(replay,indent=2))
    assert replay=={k:v for k,v in candidate.items() if k not in ['parent_sha256','implementation_sha256']},'Replay mismatch'
    current=V/'data/current_controls';export(s,current)
    # Match the raw controls independently of object-name based signatures.
    candidate_controls=V/'qa/r55_candidate_controls'
    for n in report['changed']:
        f=n+'_r55.json'
        if (candidate_controls/f).exists():assert digest(candidate_controls/f)==digest(current/f),f
    manifest=json.loads((current/'manifest.json').read_text())
    manifest.update(revision='r55',status='NOT_PASSED',model_local_commit=None,
        replay='Fresh committed r54 -> rebuild_head_r55.apply; full candidate review then exact replay and saved-source readback. Update model_local_commit after local Git archival; never save render caches.')
    for p in current.glob('*_r55.json'):manifest['files'][p.name]=digest(p)
    manifest['r55']={'entry':'rebuild_head_r55.apply; fresh committed r54 only','shell_driver':'Tool_R53NoseCage_r55.json','changed':report['changed'],'supersedes':'r54 upper width, r53 lamp frame and position optics, old main optics and side-fairing upper interface','acceptance':'NOT_PASSED; no measured or calibrated 1:1 certification'}
    (current/'manifest.json').write_text(json.dumps(manifest,indent=2))
    changed_signatures={n:signature(s.objects[n]) for n in report['changed']}
    s['revision']='r55';s.name='GSX250R_Reconstruction_V2_Gray_r55'
    s['stage_B']=s['stage_C']=s['visual_acceptance']='NOT_PASSED'
    s['review_note']='r55 coordinated head proportions, continuous main-lamp lower contour, optical rim steps, raised cheek return and refitted side-fairing joint; multi-angle likeness remains NOT_PASSED'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE))
    report['known_unchanged_issues']=qa.get('known_unchanged_issues',{})
    report.update(source_sha256=digest(SOURCE),parent_sha256=cert['parent_sha256'],geometry_report_sha256=cert['geometry_sha256'],changed_signatures=changed_signatures)
    (V/'qa/r55_integration.json').write_text(json.dumps(report,indent=2))
    record('saved_reading_back',source_sha256=report['source_sha256'])
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE));s=bpy.context.scene
    assert s['revision']=='r55'
    for n,h in changed_signatures.items():assert signature(s.objects[n])==h,n
    for n,h in report['protected_signatures'].items():assert signature(s.objects[n])==h,n
    (V/'qa/r55_saved_readback.json').write_text(json.dumps({'source_sha256':digest(SOURCE),'changed_match':len(changed_signatures),'protected_match':report['protected_count'],'acceptance':'NOT_PASSED'},indent=2))
    record('rendering_saved_source')
    from render_head_r55 import run
    images=run('r55')
    assert digest(SOURCE)==report['source_sha256']
    record('complete',source_sha256=report['source_sha256'],source_unchanged_by_render=True,images=images)
except Exception:
    record('failed',error=traceback.format_exc());raise
