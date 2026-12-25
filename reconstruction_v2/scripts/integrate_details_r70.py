"""r70. Operate on a freshly opened, verified r69 only. One disk source.
All checks before saving. A disposable second process handles inspection."""
from pathlib import Path
from detail_tools_r70 import *
import time,json,hashlib
from color_owner_r67 import digest
from integrate_owner_r68 import snapshot,record
from integrate_optics_r69 import audit as inherited
from audit_details_r70 import audit
from tail_and_hardware_r70 import plate,stand,exhaust
from cockpit_accessories_r70 import phone,damper
from front_r70 import head

PARENT='17521987ffd8ceaadec5e2a3bd2462503db2610fdae0dc2586515cc99d647c0d'
SCRIPTS=['detail_tools_r70.py','tail_and_hardware_r70.py','cockpit_accessories_r70.py','front_r70.py',
         'audit_details_r70.py','integrate_details_r70.py','audit_owner_r68.py','integrate_optics_r69.py']

def log(tag,text):
    with (Q/('r70_'+tag+'_log.txt')).open('a',encoding='utf8') as fp:
        fp.write(time.strftime('%H:%M:%S')+' '+str(text)+'\n')

def read(p):return json.loads(p.read_text(encoding='utf8'))
def check(tag):
    log(tag,'Details')
    a=audit(tag)
    log(tag,a)
    b=inherited('r70_'+tag)
    log(tag,b)
    for k in ('bad','cross'):a[k].update(b[k])
    a['miss'].extend(b['miss'])
    result=read(Q/f'r69_r70_{tag}_audit.json')
    details=read(Q/f'r70_{tag}_detail.json')
    result['parts'].update(details['parts'])
    for key in ['fitted','check']:result[key].update({n:{'count':val} for n,val in details[key].items()})
    result['issues']=a
    result['revision']='r70'
    record(Q/f'r70_{tag}_audit.json',result)
    return a

def apply():
    baseline();s=bpy.context.scene
    # The r67 bitmap is now an unused resource. Keep its packed image with
    # the historic material. The visible plate uses only independent solids.
    for m in O['LicensePlate'].data.materials:
        if m:m.use_fake_user=True
    init()
    plate();exhaust();stand();phone();damper();head()
    s['revision']=s['geometry_revision']='r70'
    s['r70_parent_sha256']=PARENT
    s['stage_B']=s['stage_C']=s['visual_acceptance']='NOT_PASSED'
    s['review_note']='Owner IMG 57/59, 61/62/63, 65, 69/70. Optical datum, carrier, cockpit, exhaust and kickstand. Approximate poses.'
    s.name='GSX250R_Owner_r70'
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
    for n in delta:O[n]['revision']='r70'
    results=check(tag)
    rec.update(parent=PARENT,tag=tag,changed=delta,
        created=sorted(set(rec['objects'])-set(before['objects'])),removed=sorted(set(before['objects'])-set(rec['objects'])),
        protected_count=len(rec['objects'])-len(delta),blender=bpy.app.version_string,implementation=impl,
        audit=digest(Q/f'r70_{tag}_audit.json'),issues=results)
    record(Q/f'r70_{tag}_candidate.json',rec)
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
    rec['sha256']=digest(SOURCE);record(Q/'r70_saved.json',rec)
    log(tag,'Saved '+rec['sha256'])
    return dict(saved=True,sha256=rec['sha256'],changed=len(delta),created=len(rec['created']),protected=rec['protected_count'])

def verify(tag='readback'):
    log(tag,'Loaded saved file')
    saved=read(Q/'r70_saved.json')
    assert digest(SOURCE)==saved['sha256'] and bpy.context.scene['revision']=='r70'
    now=snapshot()
    diff={k:sorted(n for n in set(now[k])|set(saved[k]) if now[k].get(n)!=saved[k].get(n)) for k in ['objects','materials']}
    diff.update({k:now[k] for k in ['visible','missing','uncolored','packed','tank_donor','revision'] if now[k]!=saved[k]})
    rec=dict(diff=diff,sha256=digest(SOURCE),verified_objects=len(now['objects']),material_owners=len(now['materials']),
        visible=now['visible'],packed_count=len(now['packed']),tank_donor=now['tank_donor'])
    log(tag,rec)
    record(Q/'r70_snapshot.json',rec)
    if not any(diff.values()):
        from export_owner_r68 import capture_grids
        rec['grids']=capture_grids('r70')
    rec['audit']=check(tag)
    assert digest(SOURCE)==saved['sha256']
    record(Q/'r70_readback.json',rec)
    log(tag,'Done')
    return rec
