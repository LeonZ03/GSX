"""Save only the reviewed five-part candidate; render caches are disposable."""
import bpy,sys,json,hashlib,traceback
from pathlib import Path
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'scripts'))
SOURCE=V/'model_history/GSX250R.blend';STATUS=V/'qa/r61_save_status.json'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def record(state,**kw):STATUS.write_text(json.dumps(dict(state=state,**kw),indent=2))
try:
    cert=json.loads((V/'qa/r61_visual_review.local.json').read_text())
    assert cert['parent_sha256']==digest(SOURCE)
    assert cert['implementation_sha256']==digest(V/'scripts/rebuild_five_r61.py')
    assert cert['geometry_sha256']==digest(V/'qa/r61_geometry.json')
    assert len(cert['reviewed_images'])==9
    qa=json.loads((V/'qa/r61_geometry.json').read_text())
    paired=['Body_SideFairing','Body_TankSideTrim','Body_SeatSide','Body_MidSideCover','Body_PillionSidePanel','Body_BellyPan','Cockpit_InnerPanel']
    for n,q in qa['quality'].items():
        assert q['vertices'] and q['faces']>=4 and not any(q[k] for k in ['boundary','nonmanifold','zero_area','self_unresolved']),(n,q)
        assert len(q['components'])==(2 if n in paired else 1),(n,q['components'])
    assert not any(q['count'] for q in qa['nonmating_pairs'].values())
    assert qa['head_seam']['max_gap_mm']<3.5
    for n,count in qa['intentional_mount_contacts'].items():
        assert count>0 or qa['contained_mount_probes'].get(n,{}).get('center_inside_shell'),n
    record('replaying_reviewed_candidate')
    from rebuild_five_r61 import apply,export,signature
    candidate=json.loads((V/'qa/r61_candidate.json').read_text());s=bpy.context.scene
    report=apply(s);replay=json.loads(json.dumps(report))
    assert replay=={k:v for k,v in candidate.items() if k not in ['parent_sha256','implementation_sha256']},'Candidate replay mismatch'
    current=V/'data/current_controls';export(s,current)
    for n in report['changed']:
        f=n+'_r61.json';assert digest(V/'qa/r61_candidate_controls'/f)==digest(current/f),f
    manifest=json.loads((current/'manifest.json').read_text())
    manifest.update(revision='r61',status='NOT_PASSED',model_local_commit=None,replay='Fresh committed r60 -> rebuild_five_r61.apply; exact reviewed replay and saved-source readback; never save review caches.')
    for n in report['changed']:
        p=current/(n+'_r61.json');manifest['files'][p.name]=digest(p)
    manifest['r61']={'entry':'rebuild_five_r61.apply; fresh committed r60 only','changed':report['changed'],'removed':report['removed'],'authoritative':'model_history/GSX250R.blend','supersedes':'Mirrors, carrier/plate, rear profile, front fender, continuous side panels. Reference carrier supersedes previous owner short carrier. Tank remains r60.','acceptance':'NOT_PASSED; construction estimates, not measured or calibrated 1:1 certification'}
    signatures={n:signature(s.objects[n]) for n in report['changed']}
    s['revision']='r61';s.name='GSX250R_Reconstruction_V2_Gray_r61'
    s['stage_B']=s['stage_C']=s['visual_acceptance']='NOT_PASSED'
    s['review_note']='r61 reference-led five-part body/hardware refinement; multi-angle visual review, calibrated likeness NOT_PASSED'
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE))
    report.update(source_sha256=digest(SOURCE),parent_sha256=cert['parent_sha256'],geometry_report_sha256=cert['geometry_sha256'],changed_signatures=signatures)
    manifest['source_sha256']=manifest['model_sha256']=report['source_sha256']
    (current/'manifest.json').write_text(json.dumps(manifest,indent=2))
    (V/'qa/r61_integration.json').write_text(json.dumps(report,indent=2));record('saved_reading_back',source_sha256=report['source_sha256'])
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE));s=bpy.context.scene
    assert s['revision']=='r61'
    for n,h in signatures.items():assert signature(s.objects[n])==h,n
    for n,h in report['protected_signatures'].items():assert signature(s.objects[n])==h,n
    for n in report['removed']:assert n not in s.objects,n
    assert s.objects['Body_Tank'].data==s.objects['Tool_TankR47SurfaceNormals'].data
    (V/'qa/r61_saved_readback.json').write_text(json.dumps({'source_sha256':digest(SOURCE),'changed_match':len(signatures),'protected_match':report['protected_count'],'removed_absent':report['removed'],'curve_geometry_in_signatures':True,'acceptance':'NOT_PASSED'},indent=2))
    record('rendering_saved_source');from render_five_r61 import run
    images=run('r61');assert digest(SOURCE)==report['source_sha256']
    record('complete',source_sha256=report['source_sha256'],source_unchanged_by_render=True,images=images)
except Exception:
    record('failed',error=traceback.format_exc());raise
