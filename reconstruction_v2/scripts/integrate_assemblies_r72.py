"""Photo-led GSX250R r72, from the single r71 disk source only.
No rendering or lighting changes in this migration."""
from pathlib import Path
from detail_tools_r70 import *
import time,json,hashlib
from color_owner_r67 import digest
from integrate_owner_r68 import snapshot,record
from integrate_assemblies_r71 import check as inherited
from audit_assemblies_r72 import audit
from surfaces_r72 import colors,nose,tank
from livery_r72 import redraw
from hardware_r72 import guards,carrier
from wheelwork_r72 import discs,drive
from controls_r72 import strap,mirrors,cap,switches
from instruments_r72 import backlight

PARENT='d74366f822e00a4f2e02a5e61ae9451c6139a7bdd437c61d0f9c190c0bc08161'
SCRIPTS=['detail_tools_r70.py','color_owner_r67.py','tail_and_hardware_r70.py','driver_r71.py',
         'surfaces_r72.py','livery_r72.py','hardware_r72.py','wheelwork_r72.py',
         'controls_r72.py','instruments_r72.py','audit_assemblies_r72.py','integrate_assemblies_r72.py',
         'audit_assemblies_r71.py','integrate_assemblies_r71.py','audit_owner_r68.py']

def baseline():
    assert bpy.context.scene['revision']=='r71' and digest(SOURCE)==PARENT
    assert not any(o.name.startswith('R72_') for o in bpy.context.scene.objects)

def log(tag,text):
    with (Q/('r72_'+tag+'_log.txt')).open('a',encoding='utf8') as fp:
        fp.write(time.strftime('%H:%M:%S')+' '+str(text)+'\n')

def read(p):return json.loads(p.read_text(encoding='utf8'))
def check(tag):
    log(tag,'Details')
    a=audit(tag)
    log(tag,a)
    b=inherited('r72_'+tag)
    log(tag,b)
    for k in ('bad','cross'):a[k].update(b[k])
    a['miss'].extend(b['miss'])
    a['skipped'].extend(b['skipped'])
    result=read(Q/f'r71_r72_{tag}_audit.json')
    details=read(Q/f'r72_{tag}_detail.json')
    result['parts'].update(details['parts'])
    for key in ['fitted','check']:result[key].update({n:{'count':val} for n,val in details[key].items()})
    result['issues']=a
    result['revision']='r72'
    record(Q/f'r72_{tag}_audit.json',result)
    return a

def lighting():
    O['Dashboard'].update_tag()
    bpy.context.scene.frame_set(bpy.context.scene.frame_current)
    assert abs(O['Dashboard']['Backlight']-2.7)<1e-6
    assert 'INK_r72_Instruments' in bpy.data.images
    for tag in ('NegativeLCD','NeutralMark','NeutralLens'):
        nt=MA['COL_R72_'+tag].node_tree
        assert nt.animation_data and len(nt.animation_data.drivers)==1
        d=nt.animation_data.drivers[0].driver
        assert d.variables[0].targets[0].id==O['Dashboard'] and d.is_valid,tag
        val=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength'].default_value
        assert abs(val-2.7)<1e-5,(tag,val)

def apply(tag):
    baseline();s=bpy.context.scene
    colors();nose();tank();redraw();log(tag,'Paint and shell')
    guards();carrier();log(tag,'Hardware')
    discs();drive();log(tag,'Wheels')
    mirrors();cap();switches();backlight()
    strap();log(tag,'Cockpit and seat')
    for o in s.objects:
        if o.type=='MESH' and o.data.name.startswith(o.name+'_R70') and (
            o.name.startswith(('R72_','Guard','LicensePlate_Carrier','LicensePlate_LampHousing','Sprocket_','RotorCarrier','BrakeDisc','Chain','Mirror_','SwitchHousing','FuelCap'))):
            o.data.name=o.name+'_R72'
            o['finish_revision']='r72'
            for m in o.modifiers:
                if m.name.startswith('R70_'):m.name='R72_'+m.name[4:]
    s['revision']=s['geometry_revision']='r72'
    s['r72_parent_sha256']=PARENT
    s['stage_B']=s['stage_C']=s['visual_acceptance']='NOT_PASSED'
    s['review_note']='Owner IMG 57, 59, 62, 63, 65, 69, 70 and 72. Suzuki GSX250R negative LCD. Display values illustrative. Set Dashboard Backlight to zero for off.'
    s.name='GSX250R_Owner_r72'
    bpy.context.view_layer.update()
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
    for n in delta:O[n]['revision']='r72'
    allowed=('R72_','R71_Sill','R71_Duct','R71_Intake','R71_Return','R71_Reflector','R71_Vane','R71_Optic','R71_BridgeApron','R71_UpperFlutes',
        'Headlight_','Tool_R53NoseCage','R68_NoseShoulder','R68_DuctFloor','Body_Tank','Tool_TankR47SurfaceNormals',
        'Body_SeatSide','Body_SideFairing','Tool_Guard_','GuardBar','GuardMount','LicensePlate_Carrier','LicensePlate_LampHousing',
        'Chain','Swingarm_L','RotorCarrier_','BrakeDisc_','Sprocket_','SwitchHousing','Mirror_','FuelCap','R71_DashIcon_L1_0N',
        'Dashboard_IndicatorWindow_-1_1','Dashboard_LCD')
    assert all(n.startswith(allowed) for n in delta),[n for n in delta if not n.startswith(allowed)]
    results=check(tag)
    rec.update(parent=PARENT,tag=tag,changed=delta,
        created=sorted(set(rec['objects'])-set(before['objects'])),removed=sorted(set(before['objects'])-set(rec['objects'])),
        protected_count=len(rec['objects'])-len(delta),blender=bpy.app.version_string,implementation=impl,
        audit=digest(Q/f'r72_{tag}_audit.json'),issues=results)
    record(Q/f'r72_{tag}_candidate.json',rec)
    if any(results.values()) or not commit:return {'saved':False,'issues':results,'delta':len(delta)}
    assert all(digest(V/'scripts'/n)==h for n,h in impl.items())
    assert all(O[n].type=='MESH' for n in rec['created'])
    assert not rec['removed'] and not rec['uncolored'] and not rec['missing'] and rec['tank_donor']
    assert set(before['packed'])<set(rec['packed']) and len([n for n in rec['packed'] if n.startswith('INK_r72_')])==10
    assert snapshot()['objects']==rec['objects'] and digest(SOURCE)==PARENT
    assert O['SideStand_Spring'].hide_render and O['SideStand_Spring'].hide_viewport
    assert not any('OwnerPlate' in k for k in rec['materials']['LicensePlate'])
    log(tag,'Saving')
    bpy.context.preferences.filepaths.save_version=0
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE),compress=True)
    rec['sha256']=digest(SOURCE);record(Q/'r72_saved.json',rec)
    log(tag,'Saved '+rec['sha256'])
    return dict(saved=True,sha256=rec['sha256'],changed=len(delta),created=len(rec['created']),protected=rec['protected_count'])

def verify(tag='readback'):
    log(tag,'Loaded saved file')
    saved=read(Q/'r72_saved.json')
    assert digest(SOURCE)==saved['sha256'] and bpy.context.scene['revision']=='r72'
    lighting();now=snapshot()
    diff={k:sorted(n for n in set(now[k])|set(saved[k]) if now[k].get(n)!=saved[k].get(n)) for k in ['objects','materials']}
    diff.update({k:now[k] for k in ['visible','missing','uncolored','packed','tank_donor','revision'] if now[k]!=saved[k]})
    rec=dict(diff=diff,sha256=digest(SOURCE),verified_objects=len(now['objects']),material_owners=len(now['materials']),
        visible=now['visible'],packed_count=len(now['packed']),tank_donor=now['tank_donor'])
    log(tag,rec)
    record(Q/'r72_snapshot.json',rec)
    if not any(diff.values()):
        from export_owner_r68 import capture_grids
        rec['grids']=capture_grids('r72')
    rec['audit']=check(tag)
    assert digest(SOURCE)==saved['sha256']
    record(Q/'r72_readback.json',rec)
    log(tag,'Done')
    return rec
