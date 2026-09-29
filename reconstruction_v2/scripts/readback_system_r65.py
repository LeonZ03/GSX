"""Read-only saved-source verification, including hidden transform caches."""
import bpy,json,sys,traceback
from pathlib import Path
V=Path(__file__).resolve().parents[1];sys.path.insert(0,str(V/'scripts'))
from integrate_system_r65 import signature,digest
SOURCE=V/'model_history/GSX250R.blend';STATUS=V/'qa/r65_save_status.json'
def state(x,**kw):STATUS.write_text(json.dumps(dict(state=x,**kw),indent=2))

def run(report):
 s=bpy.context.scene
 assert s['revision']=='r65' and digest(SOURCE)==report['source_sha256']
 mismatches=[n for n,h in report['changed_signatures'].items() if signature(s.objects[n])!=h]
 # Disabled objects have an uncomputed world-matrix cache after reopening.
 # Refresh only fully retired mismatches; never assign or repair transforms.
 for n in mismatches:
  o=s.objects[n];assert o.hide_viewport and o.hide_render and o.hide_get() and o.get('r65_retired'),n
 channels={n:([list(row) for row in s.objects[n].matrix_basis],[list(row) for row in s.objects[n].matrix_parent_inverse],s.objects[n].parent) for n in mismatches}
 for n in mismatches:s.objects[n].hide_viewport=False;s.objects[n].hide_set(False)
 bpy.context.view_layer.update()
 for n in mismatches:s.objects[n].hide_viewport=True;s.objects[n].hide_set(True)
 bpy.context.view_layer.update()
 for n,initial in channels.items():
  o=s.objects[n];assert initial==([list(row) for row in o.matrix_basis],[list(row) for row in o.matrix_parent_inverse],o.parent),n
 for n,h in report['changed_signatures'].items():assert signature(s.objects[n])==h,n
 for n,h in report['protected_signatures'].items():assert signature(s.objects[n])==h,n
 assert s.objects['Body_Tank'].data==s.objects['Tool_TankR47SurfaceNormals'].data
 (V/'qa/r65_saved_readback.json').write_text(json.dumps({'source_sha256':digest(SOURCE),'changed_match':len(report['changed_signatures']),'protected_match':len(report['protected_signatures']),'tank_shared_source':True,'hidden_transform_caches_refreshed':mismatches,'source_transform_channels_unchanged':True},indent=2))
 state('rendering_saved_source')
 from render_system_r65 import run as render
 images=render('system_r65')
 assert digest(SOURCE)==report['source_sha256']
 state('complete',source_sha256=report['source_sha256'],source_unchanged_by_render=True,images=images)

if __name__=='__main__':
 try:run(json.loads((V/'qa/r65_integration.json').read_text()))
 except Exception:
  state('failed',error=traceback.format_exc());raise
