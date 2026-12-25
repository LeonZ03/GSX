"""Verified r72 to r73 finish only. No rendering setup in saved scene."""
from pathlib import Path
from detail_tools_r70 import *
import time,json,hashlib
from color_owner_r67 import digest
from integrate_owner_r68 import snapshot,record
from integrate_assemblies_r72 import check as inherited,lighting
from audit_assemblies_r73 import audit
from finish_r73 import right_badge,chain_support,markers
PARENT='ea949ea79dfbe811ced20c3f35da211d7096001a07126adfaaece29737b6447b'
SCRIPTS=['finish_r73.py','audit_assemblies_r73.py','integrate_assemblies_r73.py','detail_tools_r70.py','integrate_assemblies_r72.py','audit_assemblies_r72.py']
def baseline():
    assert bpy.context.scene['revision']=='r72' and digest(SOURCE)==PARENT
    assert not any(o.name.startswith('R73_') for o in bpy.context.scene.objects)

def log(tag,text):
    with (Q/('r73_'+tag+'_log.txt')).open('a',encoding='utf8') as fp:
        fp.write(time.strftime('%H:%M:%S')+' '+str(text)+'\n')

def read(p):return json.loads(p.read_text(encoding='utf8'))
def check(tag):
    log(tag,'Details')
    a=audit(tag)
    log(tag,a)
    b=inherited('r73_'+tag)
    log(tag,b)
    for k in ('bad','cross'):a[k].update(b[k])
    a['miss'].extend(b['miss'])
    a['skipped'].extend(b['skipped'])
    result=read(Q/f'r72_r73_{tag}_audit.json')
    details=read(Q/f'r73_{tag}_detail.json')
    result['parts'].update(details['parts'])
    for key in ['fitted','check']:result[key].update({n:{'count':val} for n,val in details[key].items()})
    result['issues']=a
    result['revision']='r73'
    record(Q/f'r73_{tag}_audit.json',result)
    return a

def apply(tag):
    baseline();s=bpy.context.scene
    right_badge();chain_support();markers()
    for o in s.objects:
        if o.name.startswith('R73_'):
            o.data.name=o.name+'_R73';o['finish_revision']='r73'
    s['revision']=s['geometry_revision']='r73'
    s['r73_parent_sha256']=PARENT
    s.name='GSX250R_Owner_r73'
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
    for n in delta:O[n]['revision']='r73'
    allowed=('R73_Chain','Body_SideFairing','R72_LegendLArrow','R72_Off_','R72_LegendRLight','R72_IconRBeam')
    assert all(n.startswith(allowed) for n in delta),[n for n in delta if not n.startswith(allowed)]
    results=check(tag)
    rec.update(parent=PARENT,tag=tag,changed=delta,
        created=sorted(set(rec['objects'])-set(before['objects'])),removed=sorted(set(before['objects'])-set(rec['objects'])),
        protected_count=len(rec['objects'])-len(delta),blender=bpy.app.version_string,implementation=impl,
        audit=digest(Q/f'r73_{tag}_audit.json'),issues=results)
    record(Q/f'r73_{tag}_candidate.json',rec)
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
    rec['sha256']=digest(SOURCE);record(Q/'r73_saved.json',rec)
    log(tag,'Saved '+rec['sha256'])
    return dict(saved=True,sha256=rec['sha256'],changed=len(delta),created=len(rec['created']),protected=rec['protected_count'])

def verify(tag='readback'):
    log(tag,'Loaded saved file')
    saved=read(Q/'r73_saved.json')
    assert digest(SOURCE)==saved['sha256'] and bpy.context.scene['revision']=='r73'
    lighting();now=snapshot()
    diff={k:sorted(n for n in set(now[k])|set(saved[k]) if now[k].get(n)!=saved[k].get(n)) for k in ['objects','materials']}
    diff.update({k:now[k] for k in ['visible','missing','uncolored','packed','tank_donor','revision'] if now[k]!=saved[k]})
    rec=dict(diff=diff,sha256=digest(SOURCE),verified_objects=len(now['objects']),material_owners=len(now['materials']),
        visible=now['visible'],packed_count=len(now['packed']),tank_donor=now['tank_donor'])
    log(tag,rec)
    record(Q/'r73_snapshot.json',rec)
    if not any(diff.values()):
        from export_owner_r68 import capture_grids
        rec['grids']=capture_grids('r73')
    rec['audit']=check(tag)
    assert digest(SOURCE)==saved['sha256']
    record(Q/'r73_readback.json',rec)
    log(tag,'Done')
    return rec
