"""Save only the reviewed five-part candidate; render caches are disposable."""
import bpy,sys,json,hashlib,traceback
from pathlib import Path
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'scripts'))
SOURCE=V/'model_history/GSX250R.blend';STATUS=V/'qa/r62_save_status.json'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def record(state,**kw):STATUS.write_text(json.dumps(dict(state=state,**kw),indent=2))
try:
    cert=json.loads((V/'qa/r62_visual_review.local.json').read_text())
    assert cert['parent_sha256']==digest(SOURCE)
    assert cert['implementation_sha256']==digest(V/'scripts/repair_panels_r62.py')
    assert cert['geometry_sha256']==digest(V/'qa/r62_geometry.json')
    assert len(cert['reviewed_images'])==7
    qa=json.loads((V/'qa/r62_geometry.json').read_text())
    paired=['Body_SideFairing','Body_TankSideTrim','Body_SeatSide','Body_MidSideCover','Body_PillionSidePanel','Body_BellyPan','Cockpit_InnerPanel']
    for n,q in qa['quality'].items():
        assert q['vertices'] and q['faces']>=4 and not any(q[k] for k in ['boundary','nonmanifold','zero_area','self_unresolved']),(n,q)
        assert len(q['components'])==(2 if n in paired else 1),(n,q['components'])
    assert not any(q['count'] for q in qa['nonmating_pairs'].values())
    assert qa['head_seam']['max_gap_mm']<3.5
    assert not qa['visible_nonrender_geometry']
    assert all(qa['radiator_frame_contacts'].values())
    record('replaying_reviewed_candidate')
    from repair_panels_r62 import apply,export,signature
    candidate=json.loads((V/'qa/r62_candidate.json').read_text());s=bpy.context.scene
    report=apply(s);replay=json.loads(json.dumps(report))
    assert replay=={k:v for k,v in candidate.items() if k not in ['parent_sha256','implementation_sha256']},'Candidate replay mismatch'
    current=V/'data/current_controls';export(s,current)
    for n in report['changed']:
        f=n+'_r62.json';assert digest(V/'qa/r62_candidate_controls'/f)==digest(current/f),f
    manifest=json.loads((current/'manifest.json').read_text())
    manifest.update(revision='r62',status='NOT_PASSED',model_local_commit=None,replay='Fresh committed r61 -> repair_panels_r62.apply; exact reviewed replay and saved-source readback; never save review caches.')
    for n in report['changed']:
        p=current/(n+'_r62.json');manifest['files'][p.name]=digest(p)
    manifest['r62']={'entry':'repair_panels_r62.apply; fresh committed r61 only','changed':report['changed'],'removed':report.get('removed',[]),'authoritative':'model_history/GSX250R.blend','supersedes':'Retired shell viewport visibility, clean seat-side joint, inset trim return, radiator frame/core alignment, asymmetric vent and swept belly. Tank, mirrors and tail retain previous sources.','acceptance':'NOT_PASSED; construction estimates, not measured or calibrated 1:1 certification'}
    signatures={n:signature(s.objects[n]) for n in report['changed']}
    s['revision']='r62';s.name='GSX250R_Reconstruction_V2_Gray_r62'
    s['stage_B']=s['stage_C']=s['visual_acceptance']='NOT_PASSED'
    s['review_note']='r62 repair owner-marked side panels and viewport layering; calibrated likeness NOT_PASSED'
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE))
    report.update(source_sha256=digest(SOURCE),parent_sha256=cert['parent_sha256'],geometry_report_sha256=cert['geometry_sha256'],changed_signatures=signatures)
    manifest['source_sha256']=manifest['model_sha256']=report['source_sha256']
    (current/'manifest.json').write_text(json.dumps(manifest,indent=2))
    (V/'qa/r62_integration.json').write_text(json.dumps(report,indent=2));record('saved_reading_back',source_sha256=report['source_sha256'])
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE));s=bpy.context.scene
    assert s['revision']=='r62'
    for n,h in signatures.items():assert signature(s.objects[n])==h,n
    for n,h in report['protected_signatures'].items():assert signature(s.objects[n])==h,n
    for n in report.get('removed',[]):assert n not in s.objects,n
    assert s.objects['Body_Tank'].data==s.objects['Tool_TankR47SurfaceNormals'].data
    for n in ['Body_UpperCowling','Body_CowlingSide','Body_UpperSideCowl']:
        assert s.objects[n].hide_viewport and s.objects[n].hide_render and not s.objects[n].visible_get(),n
    (V/'qa/r62_saved_readback.json').write_text(json.dumps({'source_sha256':digest(SOURCE),'changed_match':len(signatures),'protected_match':report['protected_count'],'removed_absent':report.get('removed',[]),'curve_geometry_in_signatures':True,'acceptance':'NOT_PASSED'},indent=2))
    record('rendering_saved_source');from render_panels_r62 import run
    images=run('r62');assert digest(SOURCE)==report['source_sha256']
    record('complete',source_sha256=report['source_sha256'],source_unchanged_by_render=True,images=images)
except Exception:
    record('failed',error=traceback.format_exc());raise
