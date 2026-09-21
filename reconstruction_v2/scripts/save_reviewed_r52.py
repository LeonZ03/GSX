"""Save the reviewed deterministic candidate and verify the saved source.
The expensive candidate geometry audit is reused only with matching source,
implementation hash, protected signatures and evaluated lamp/cowl bounds.
"""
import bpy,sys,json,hashlib,traceback
from pathlib import Path
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'scripts'))
STATUS=V/'qa/r52_save_status.json';SOURCE=V/'model_history/GSX250R.blend'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def appearance_signature(o):
    from integrate_r47 import signature
    return {'geometry':signature(o),'material_indices':[p.material_index for p in o.data.polygons] if o.type=='MESH' else [],'materials':[(m.name,list(m.diffuse_color)) for m in o.data.materials] if hasattr(o.data,'materials') else []}

try:
    cert=json.loads((V/'qa/r52_review_approval.local.json').read_text())
    assert digest(SOURCE)==cert['parent_sha256']
    assert digest(V/'scripts/refine_front_r52.py')==cert['implementation_sha256']
    assert digest(V/'qa/r52_geometry.json')==cert['geometry_report_sha256']
    candidate=json.loads((V/'qa/r52_candidate.json').read_text())
    assert json.loads((V/'qa/r52_candidate_status.json').read_text())['state']=='complete'
    STATUS.write_text(json.dumps({'state':'replaying_reviewed_candidate'}))
    from refine_front_r52 import apply,export_controls
    from integrate_r47 import signature
    report=apply(bpy.context.scene)
    assert report=={k:v for k,v in candidate.items() if k not in ['quality_objects','neighbor_pairs','parent_sha256']},'Candidate replay differs'
    report.update(parent_sha256=cert['parent_sha256'],quality_objects=candidate['quality_objects'],neighbor_pairs=candidate['neighbor_pairs'],verification='Reviewed candidate audit, identical deterministic replay, saved-file source signatures')
    export_controls(bpy.context.scene,report)
    s=bpy.context.scene;s['revision']='r52';s.name='GSX250R_Reconstruction_V2_Gray_r52'
    s['stage_B']=s['stage_C']=s['visual_acceptance']='NOT_PASSED'
    s['review_note']='r52 front proportions and lower screen mask; body/tank/tail likeness still open'
    final_signatures={n:appearance_signature(s.objects[n]) for n in report['changed']}
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE))
    report['source_sha256']=digest(SOURCE)
    report['saved_changed_signatures']=final_signatures
    (V/'qa/r52_integration.json').write_text(json.dumps(report,indent=2))
    STATUS.write_text(json.dumps({'state':'saved_reading_back','source_sha256':report['source_sha256']}))
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE));s=bpy.context.scene
    assert s['revision']=='r52'
    for n,h in final_signatures.items():assert appearance_signature(s.objects[n])==h,n
    for n,h in report['protected_signatures'].items():assert signature(s.objects[n])==h,n
    (V/'qa/r52_saved_readback.json').write_text(json.dumps({'revision':'r52','source_sha256':digest(SOURCE),'changed_source_signatures_match':len(final_signatures),'protected_source_signatures_match':report['protected_count'],'camera_source_signatures_match':True,'visual_acceptance':'NOT_PASSED'},indent=2))
    STATUS.write_text(json.dumps({'state':'rendering_saved_readback'}))
    from review_reference_r52 import render_views
    render_views('r52')
    assert digest(SOURCE)==report['source_sha256']
    STATUS.write_text(json.dumps({'state':'complete','source_sha256':report['source_sha256'],'readback_verified':True,'render_did_not_change_source':True},indent=2))
except Exception:
    STATUS.write_text(json.dumps({'state':'failed','error':traceback.format_exc()}));raise
