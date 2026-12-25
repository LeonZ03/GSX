"""r71. Operate on a freshly opened, verified r70 only. One disk source.
All checks before saving. A disposable second process handles inspection."""
from pathlib import Path
from detail_tools_r70 import *
import time,json,hashlib
from color_owner_r67 import digest
from integrate_owner_r68 import snapshot,record
from integrate_details_r70 import check as inherited
from audit_assemblies_r71 import audit
from forms_r71 import finishes,lamp
from driver_r71 import dashboard,key
from undertail_r71 import tray,tail_light

PARENT='5fb906c3687fe5b00b637633e2775a3e0ab48afee864eb5f039bc0a666af43f5'
SCRIPTS=['detail_tools_r70.py','forms_r71.py','driver_r71.py','undertail_r71.py',
         'audit_details_r70.py','integrate_details_r70.py','audit_owner_r68.py','integrate_optics_r69.py',
         'audit_assemblies_r71.py','integrate_assemblies_r71.py']

def baseline():
    assert bpy.context.scene['revision']=='r70' and digest(SOURCE)==PARENT
    assert not any(n.name.startswith('R71_') for n in bpy.context.scene.objects)

def log(tag,text):
    with (Q/('r71_'+tag+'_log.txt')).open('a',encoding='utf8') as fp:
        fp.write(time.strftime('%H:%M:%S')+' '+str(text)+'\n')

def read(p):return json.loads(p.read_text(encoding='utf8'))
def check(tag):
    log(tag,'Details')
    a=audit(tag)
    log(tag,a)
    b=inherited('r71_'+tag)
    log(tag,b)
    for k in ('bad','cross'):a[k].update(b[k])
    a['miss'].extend(b['miss'])
    a['skipped'].extend(b['skipped'])
    result=read(Q/f'r70_r71_{tag}_audit.json')
    details=read(Q/f'r71_{tag}_detail.json')
    result['parts'].update(details['parts'])
    for key in ['fitted','check']:result[key].update({n:{'count':val} for n,val in details[key].items()})
    result['issues']=a
    result['revision']='r71'
    record(Q/f'r71_{tag}_audit.json',result)
    return a

def apply():
    baseline();s=bpy.context.scene
    finishes()
    lamp();dashboard();key();tray();tail_light()
    for o in s.objects:
        if o.type=='MESH' and o.data.name.startswith(o.name+'_R70') and (
            o.name.startswith(('Taillight_','Headlight_','Dashboard','R71_','ForkCap','Ignition_','LicensePlate_RootBolt_')) or o.name=='R70_OpticalBrow'):
            o.data.name=o.name+'_R71'
            o['finish_revision']='r71'
            for m in o.modifiers:
                if m.name.startswith('R70_'):m.name='R71_'+m.name[4:]
    s['revision']=s['geometry_revision']='r71'
    s['r71_parent_sha256']=PARENT
    s['stage_B']=s['stage_C']=s['visual_acceptance']='NOT_PASSED'
    s['review_note']='Owner IMG 63, 65, 66 and 72. Lamp, dash and key. Undertail inferred from Suzuki Fig. 474A and stock fender removal, no measured owner underside.'
    s.name='GSX250R_Owner_r71'
    bpy.context.view_layer.update()

def build(tag,commit=False):
    baseline()
    assert Path(bpy.data.filepath).resolve()==SOURCE.resolve()
    impl={n:digest(V/'scripts'/n) for n in SCRIPTS}
    log(tag,'Loaded original')
    before=snapshot();log(tag,'Begin model')
    apply();log(tag,'Updated')
    rec=snapshot()
    delta=sorted(n for n,h in rec['objects'].items() if before['objects'].get(n)!=h or before['materials'].get(n)!=rec['materials'].get(n))
    for n in delta:O[n]['revision']='r71'
    assert all(n.startswith(('Headlight_', 'Dashboard', 'R71_', 'R70_OpticalBrow', 'ForkCap', 'Ignition_', 'LicensePlate_RootBolt_', 'Tool_R53NoseCage', 'R68_NoseShoulder', 'R68_DuctFloor', 'Taillight_','Reflector_Rear','LicensePlate_Carrier')) for n in delta),delta
    results=check(tag)
    rec.update(parent=PARENT,tag=tag,changed=delta,
        created=sorted(set(rec['objects'])-set(before['objects'])),removed=sorted(set(before['objects'])-set(rec['objects'])),
        protected_count=len(rec['objects'])-len(delta),blender=bpy.app.version_string,implementation=impl,
        audit=digest(Q/f'r71_{tag}_audit.json'),issues=results)
    record(Q/f'r71_{tag}_candidate.json',rec)
    if any(results.values()) or not commit:return {'saved':False,'issues':results,'delta':len(delta)}
    assert all(digest(V/'scripts'/n)==h for n,h in impl.items())
    assert all(O[n].type=='MESH' for n in rec['created'])
    assert not rec['removed'] and not rec['uncolored'] and not rec['missing'] and rec['tank_donor']
    assert rec['packed']==before['packed']
    assert snapshot()['objects']==rec['objects'] and digest(SOURCE)==PARENT
    assert O['SideStand_Spring'].hide_render and O['SideStand_Spring'].hide_viewport
    assert not any('OwnerPlate' in k for k in rec['materials']['LicensePlate'])
    log(tag,'Saving')
    bpy.context.preferences.filepaths.save_version=0
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE),compress=True)
    rec['sha256']=digest(SOURCE);record(Q/'r71_saved.json',rec)
    log(tag,'Saved '+rec['sha256'])
    return dict(saved=True,sha256=rec['sha256'],changed=len(delta),created=len(rec['created']),protected=rec['protected_count'])

def verify(tag='readback'):
    log(tag,'Loaded saved file')
    saved=read(Q/'r71_saved.json')
    assert digest(SOURCE)==saved['sha256'] and bpy.context.scene['revision']=='r71'
    now=snapshot()
    diff={k:sorted(n for n in set(now[k])|set(saved[k]) if now[k].get(n)!=saved[k].get(n)) for k in ['objects','materials']}
    diff.update({k:now[k] for k in ['visible','missing','uncolored','packed','tank_donor','revision'] if now[k]!=saved[k]})
    rec=dict(diff=diff,sha256=digest(SOURCE),verified_objects=len(now['objects']),material_owners=len(now['materials']),
        visible=now['visible'],packed_count=len(now['packed']),tank_donor=now['tank_donor'])
    log(tag,rec)
    record(Q/'r71_snapshot.json',rec)
    if not any(diff.values()):
        from export_owner_r68 import capture_grids
        rec['grids']=capture_grids('r71')
    rec['audit']=check(tag)
    assert digest(SOURCE)==saved['sha256']
    record(Q/'r71_readback.json',rec)
    log(tag,'Done')
    return rec
