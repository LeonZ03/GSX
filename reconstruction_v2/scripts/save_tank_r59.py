"""Replay verified tank candidate and save/read back the sole authoritative file."""
import bpy,sys,json,hashlib,traceback
from pathlib import Path
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'scripts'))
SOURCE=V/'model_history/GSX250R.blend';STATUS=V/'qa/r59_save_status.json'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def record(state,**kw):STATUS.write_text(json.dumps(dict(state=state,**kw),indent=2))
try:
    cert=json.loads((V/'qa/r59_visual_review.local.json').read_text())
    assert cert['parent_sha256']==digest(SOURCE)
    assert cert['implementation_sha256']==digest(V/'scripts/rebuild_tank_r59.py')
    assert cert['geometry_sha256']==digest(V/'qa/r59_geometry.json')
    qa=json.loads((V/'qa/r59_geometry.json').read_text())
    two=['Body_TankSideTrim','Body_SeatSide','Body_SideFairing','Cockpit_InnerPanel','Body_BellyPan']
    for n,q in qa['quality'].items():
        assert q['vertices'] and not any(q[k] for k in ['boundary','nonmanifold','zero_area','self_unresolved']),(n,q)
        assert len(q['components'])==(2 if n in two else 1),n
    assert not any(qa['surface_crossing_candidates'].values()),qa['surface_crossing_candidates']
    assert qa['intentional_cap_mount_candidates']['FuelCap_Gasket/Body_Tank']>0
    assert qa['intentional_cap_mount_candidates']['FuelCap_Gasket/FuelCap']>0
    assert qa['gasket_rim_to_recess_wall_mm']['max']<1.0
    assert max(p['gap_mm'] for p in qa['tank_trim_joint'])<5
    assert qa['preserved_head_seam']['max_gap_mm']<3.5
    record('replaying_reviewed_candidate')
    from rebuild_tank_r59 import apply,export
    from integrate_r47 import signature
    candidate=json.loads((V/'qa/r59_candidate.json').read_text());s=bpy.context.scene
    report=apply(s);replay=json.loads(json.dumps(report))
    (V/'qa/r59_replay_report.json').write_text(json.dumps(replay,indent=2))
    assert replay=={k:v for k,v in candidate.items() if k not in ['parent_sha256','implementation_sha256']},'Candidate replay mismatch'
    current=V/'data/current_controls';export(s,current)
    for n in report['changed']:
        f=n+'_r59.json';assert digest(V/'qa/r59_candidate_controls'/f)==digest(current/f),f
    manifest=json.loads((current/'manifest.json').read_text())
    manifest.update(revision='r59',status='NOT_PASSED',model_local_commit=None,replay='Fresh committed r58 -> rebuild_tank_r59.apply; exact reviewed replay and saved-source readback; never save render caches.')
    for n in report['changed']:
        p=current/(n+'_r59.json');manifest['files'][p.name]=digest(p)
    manifest['r59']={'entry':'rebuild_tank_r59.apply; fresh committed r58 only','tank_driver':'Body_Tank_r59.json','trim_driver':'Body_TankSideTrim_r59.json','changed':report['changed'],'supersedes':'r47 tank crown/side control and cap placement; tank-side trim upper interface and obsolete seat cut','acceptance':'NOT_PASSED; reference-derived construction, no measured or calibrated 1:1 certification'}
    (current/'manifest.json').write_text(json.dumps(manifest,indent=2))
    signatures={n:signature(s.objects[n]) for n in report['changed']}
    s['revision']='r59';s.name='GSX250R_Reconstruction_V2_Gray_r59'
    s['stage_B']=s['stage_C']=s['visual_acceptance']='NOT_PASSED'
    s['review_note']='r59 crowned tank with swept shoulder/front facet, knee recess and refitted filler/trim; calibrated likeness NOT_PASSED'
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE))
    report.update(source_sha256=digest(SOURCE),parent_sha256=cert['parent_sha256'],geometry_report_sha256=cert['geometry_sha256'],changed_signatures=signatures)
    manifest['source_sha256']=manifest['model_sha256']=report['source_sha256']
    (current/'manifest.json').write_text(json.dumps(manifest,indent=2))
    (V/'qa/r59_integration.json').write_text(json.dumps(report,indent=2));record('saved_reading_back',source_sha256=report['source_sha256'])
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE));s=bpy.context.scene
    assert s['revision']=='r59'
    for n,h in signatures.items():assert signature(s.objects[n])==h,n
    for n,h in report['protected_signatures'].items():assert signature(s.objects[n])==h,n
    assert s.objects['Body_Tank'].data==s.objects['Tool_TankR47SurfaceNormals'].data
    (V/'qa/r59_saved_readback.json').write_text(json.dumps({'source_sha256':digest(SOURCE),'changed_match':len(signatures),'protected_match':report['protected_count'],'tank_donor_shared_mesh':True,'acceptance':'NOT_PASSED'},indent=2))
    record('rendering_saved_source');from render_tank_r59 import run
    images=run('r59');assert digest(SOURCE)==report['source_sha256']
    record('complete',source_sha256=report['source_sha256'],source_unchanged_by_render=True,images=images)
except Exception:
    record('failed',error=traceback.format_exc());raise
