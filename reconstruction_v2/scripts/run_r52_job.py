"""Launch through Blender MCP. Candidate never saves; save mode validates first."""
import bpy,sys,json,hashlib,traceback
from pathlib import Path
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'scripts'))
MODE=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'candidate'
STATUS=V/('qa/r52_'+MODE+'_status.json')
SOURCE=V/'model_history/GSX250R.blend'
try:
    original=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    STATUS.write_text(json.dumps({'state':'applying','mode':MODE}))
    from refine_front_r52 import apply,validate,export_controls
    report=apply(bpy.context.scene)
    STATUS.write_text(json.dumps({'state':'validating','mode':MODE}))
    quality=validate(bpy.context.scene)
    report['quality_objects']=len(quality['quality']);report['neighbor_pairs']=len(quality['surface_crossing_candidates'])
    report['parent_sha256']=original
    if MODE=='save':
        export_controls(bpy.context.scene,report)
        s=bpy.context.scene;s['revision']='r52';s.name='GSX250R_Reconstruction_V2_Gray_r52'
        s['stage_B']=s['stage_C']=s['visual_acceptance']='NOT_PASSED'
        s['review_note']='r52 front proportions and lower screen mask; body/tank/tail likeness still open'
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE))
        report['source_sha256']=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
        (V/'qa/r52_integration.json').write_text(json.dumps(report,indent=2))
    else:
        (V/'qa/r52_candidate.json').write_text(json.dumps(report,indent=2))
    STATUS.write_text(json.dumps({'state':'rendering','mode':MODE}))
    from review_reference_r52 import render_views
    render_views('r52' if MODE=='save' else 'r52_candidate')
    if MODE=='candidate':
        STATUS.write_text(json.dumps({'state':'rendering_parent','mode':MODE}))
        bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
        render_views('r51')
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==report.get('source_sha256',original)
    STATUS.write_text(json.dumps({'state':'complete','mode':MODE,'source_unchanged_by_render':True,'report':{k:v for k,v in report.items() if k!='protected_signatures'}},indent=2))
except Exception:
    STATUS.write_text(json.dumps({'state':'failed','mode':MODE,'error':traceback.format_exc()}));raise
