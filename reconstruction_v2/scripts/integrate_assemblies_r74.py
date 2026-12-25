"""Verified r73 to r74 finish only. No rendering setup in saved scene."""
from pathlib import Path
from detail_tools_r70 import *
import time,json,hashlib
from color_owner_r67 import digest
from integrate_owner_r68 import snapshot,record
from integrate_assemblies_r73 import check as inherited,lighting
from audit_assemblies_r74 import audit
from fairing_r74 import front
from carrier_r74 import rear
PARENT='4d2b0e7b29ad6ad4bdc3aea86100ff08b0c96cfa1a9c85ce7de88c7378fe5153'
SCRIPTS=['fairing_r74.py','carrier_r74.py','owner_shell_r68.py','surfaces_r72.py','audit_assemblies_r74.py','integrate_assemblies_r74.py','detail_tools_r70.py','integrate_assemblies_r73.py','audit_assemblies_r73.py']
def baseline():
    assert bpy.context.scene['revision']=='r73' and digest(SOURCE)==PARENT
    assert not any(o.name.startswith('R74_') for o in bpy.context.scene.objects)

def log(tag,text):
    with (Q/('r74_'+tag+'_log.txt')).open('a',encoding='utf8') as fp:
        fp.write(time.strftime('%H:%M:%S')+' '+str(text)+'\n')

def read(p):return json.loads(p.read_text(encoding='utf8'))
def check(tag):
    log(tag,'Details')
    a=audit(tag)
    log(tag,a)
    b=inherited('r74_'+tag)
    log(tag,b)
    for k in ('bad','cross'):a[k].update(b[k])
    a['miss'].extend(b['miss'])
    a['skipped'].extend(b['skipped'])
    result=read(Q/f'r73_r74_{tag}_audit.json')
    details=read(Q/f'r74_{tag}_detail.json')
    result['parts'].update(details['parts'])
    for key in ['fitted','check']:result[key].update({n:{'count':val} for n,val in details[key].items()})
    result['issues']=a
    result['revision']='r74'
    record(Q/f'r74_{tag}_audit.json',result)
    return a

def apply(tag):
    baseline();s=bpy.context.scene
    ink=[o for o in s.objects if o.name=='LicensePlate' or o.name.startswith(('R70_Print_', 'R70_PlatePinstripe','R70_PlateWasher','LicensePlate_Bolt_'))]
    def points(o):return vec([o.matrix_world@p.co for p in o.data.vertices])*1000
    plate={o.name:points(o) for o in ink}
    front();rear()
    drift=max(float(np.max(np.abs(points(o)-plate[o.name]+17*Z))) for o in ink)
    assert drift<.001,drift
    s['r74_plate_translation_mm']=-17.
    s['review_note']='IMG 61, 62, 63, 66, 69, 72 cheek folds. IMG 57, 59, 64, 69 and 70 stock stay. Static checks only, photo cameras provisional.'
    log(tag,'Rigid plate group '+str(len(ink))+', maximum residual mm '+str(drift))
    for o in s.objects:
        if o.name.startswith('R74_'):
            o.data.name=o.name+'_R74';o['finish_revision']='r74'
    s['revision']=s['geometry_revision']='r74'
    s['r74_parent_sha256']=PARENT
    s.name='GSX250R_Owner_r74'
    lighting()

def build(tag,commit=False):
    baseline()
    assert Path(bpy.data.filepath).resolve()==SOURCE.resolve()
    impl={n:digest(V/'scripts'/n) for n in SCRIPTS}
    log(tag,'Loaded original')
    before=snapshot();log(tag,'Begin model')
    apply(tag);log(tag,'Updated')
    rec=snapshot()
    delta=sorted(n for n,h in rec['objects'].items() if before['objects'].get(n)!=h or before['materials'].get(n)!=rec['materials'].get(n))
    for n in delta:O[n]['revision']='r74'
    allowed=('R74_','Body_SideFairing','R68_DuctFloor','R68_NoseShoulder','LicensePlate','R70_Plate','R70_Print_','Reflector_Rear','R71_Lid','Indicator_Rear_','R72_PlateRail','R72_TagLight','R72_TurnBoot','R72_LicenseStay','R72_Fairlead')
    assert all(n.startswith(allowed) for n in delta),[n for n in delta if not n.startswith(allowed)]
    results=check(tag)
    rec.update(parent=PARENT,tag=tag,changed=delta,
        created=sorted(set(rec['objects'])-set(before['objects'])),removed=sorted(set(before['objects'])-set(rec['objects'])),
        protected_count=len(rec['objects'])-len(delta),blender=bpy.app.version_string,implementation=impl,
        audit=digest(Q/f'r74_{tag}_audit.json'),issues=results)
    record(Q/f'r74_{tag}_candidate.json',rec)
    if any(results.values()) or not commit:return {'saved':False,'issues':results,'delta':len(delta)}
    assert all(digest(V/'scripts'/n)==h for n,h in impl.items())
    assert all(O[n].type=='MESH' for n in rec['created'])
    assert not rec['removed'] and not rec['uncolored'] and not rec['missing'] and rec['tank_donor']
    assert before['packed']==rec['packed']
    assert snapshot()['objects']==rec['objects'] and digest(SOURCE)==PARENT
    assert O['SideStand_Spring'].hide_render and O['SideStand_Spring'].hide_viewport
    assert not any('OwnerPlate' in k for k in rec['materials']['LicensePlate'])
    log(tag,'Saving')
    bpy.context.preferences.filepaths.save_version=0
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE),compress=True)
    rec['sha256']=digest(SOURCE);record(Q/'r74_saved.json',rec)
    log(tag,'Saved '+rec['sha256'])
    return dict(saved=True,sha256=rec['sha256'],changed=len(delta),created=len(rec['created']),protected=rec['protected_count'])

def verify(tag='readback'):
    log(tag,'Loaded saved file')
    saved=read(Q/'r74_saved.json')
    assert digest(SOURCE)==saved['sha256'] and bpy.context.scene['revision']=='r74'
    lighting();now=snapshot()
    diff={k:sorted(n for n in set(now[k])|set(saved[k]) if now[k].get(n)!=saved[k].get(n)) for k in ['objects','materials']}
    diff.update({k:now[k] for k in ['visible','missing','uncolored','packed','tank_donor','revision'] if now[k]!=saved[k]})
    rec=dict(diff=diff,sha256=digest(SOURCE),verified_objects=len(now['objects']),material_owners=len(now['materials']),
        visible=now['visible'],packed_count=len(now['packed']),tank_donor=now['tank_donor'])
    log(tag,rec)
    record(Q/'r74_snapshot.json',rec)
    if not any(diff.values()):
        from export_owner_r68 import capture_grids
        rec['grids']=capture_grids('r74')
    rec['audit']=check(tag)
    assert digest(SOURCE)==saved['sha256']
    record(Q/'r74_readback.json',rec)
    log(tag,'Done')
    return rec
