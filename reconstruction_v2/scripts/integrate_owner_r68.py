"""r68 integration and verification. Local, single-file history only.

In a fresh Blender MCP CLI process run integrate_owner_r68.build('tag').
The check-only mode is the default. A write requires commit=True, the exact
packed r67 parent, and the local static checks on the evaluated model.
Use verify(tag) in a second process, before any studio setup.
"""
from pathlib import Path
import json,hashlib,bpy
from owner_shell_r68 import V,Q,SOURCE,PARENT,apply
from color_owner_r67 import geom_signature,digest
from audit_owner_r68 import check
from outline_owner_r68 import from_scene

SCRIPTS=['owner_shell_r68.py','owner_running_gear_r68.py','owner_finish_r68.py',
         'outline_owner_r68.py','audit_owner_r68.py','integrate_owner_r68.py']

def record(f,data):
    f.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')

def snapshot():
    s=bpy.context.scene
    objects={o.name:geom_signature(o) for o in s.objects}
    materials={o.name:[m.name if m else None for m in o.data.materials] for o in s.objects if hasattr(o.data,'materials')}
    visible=[o.name for o in s.objects if o.type in ('CURVE','MESH') and not o.hide_render]
    uncolored=[n for n in visible if not materials.get(n) or any(not m or not m.startswith('COL_R') for m in materials[n])]
    missing=[im.name for im in bpy.data.images if im.source=='FILE' and not im.packed_file]
    packed=sorted(im.name for im in bpy.data.images if im.packed_file)
    donor=s.objects['Tool_TankR47SurfaceNormals'].data==s.objects['Body_Tank'].data
    return dict(objects=objects,materials=materials,visible=len(visible),uncolored=uncolored,
                missing=missing,packed=packed,tank_donor=donor,revision=s['revision'])

def capture(before,tag):
    rec=snapshot()
    after=rec['objects']
    rec.update(parent=PARENT,changed=sorted(n for n in after if before.get(n)!=after[n]),
               created=sorted(set(after)-set(before)),removed=sorted(set(before)-set(after)),
               protected_count=sum(before.get(n)==after[n] for n in after),
               implementation={n:digest(V/'scripts'/n) for n in SCRIPTS},
               audit=digest(Q/f'r68_{tag}_audit.json'),blender=bpy.app.version_string)
    record(Q/f'r68_{tag}_candidate.json',rec)
    return rec

def policy(a,rec):
    return (not any(a[k] for k in ('bad','cross','miss')) and
            not rec['removed'] and not rec['uncolored'] and not rec['missing'] and
            rec['tank_donor'] and len(rec['packed'])>=24 and rec['revision']=='r68')

def save(rec,tag):
    s=bpy.context.scene
    assert Path(bpy.data.filepath).resolve()==SOURCE.resolve()
    assert digest(SOURCE)==PARENT==rec['parent']
    assert rec['audit']==digest(Q/f'r68_{tag}_audit.json')
    assert all(digest(V/'scripts'/k)==val for k,val in rec['implementation'].items())
    # No render caches, changes of modifier state, lighting or extra cameras.
    assert snapshot()['objects']==rec['objects']
    assert all(s.objects[n].type=='MESH' for n in rec['created'])
    for n in rec['changed']:s.objects[n]['revision']='r68'
    s['stage_B']=s['stage_C']=s['visual_acceptance']='NOT_PASSED'
    s['review_note']='r68 owner reference reconstruction; selected static interfaces, provisional photo poses'
    s['r68_parent_sha256']=PARENT
    bpy.context.preferences.filepaths.save_version=0
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE),compress=True)
    rec.update(sha256=digest(SOURCE),tag=tag)
    record(Q/'r68_saved.json',rec)
    return {'source':str(SOURCE),'sha256':rec['sha256'],'changed':len(rec['changed']),'created':len(rec['created']),'protected':rec['protected_count']}

def build(tag,commit=False):
    before={o.name:geom_signature(o) for o in bpy.context.scene.objects}
    apply()
    audit=check(tag);from_scene(bpy.context.scene,tag)
    rec=capture(before,tag)
    if commit and policy(audit,rec):return save(rec,tag)
    return {'saved':False,'issues':audit,'missing':rec['missing'],'uncolored':rec['uncolored']}

def verify(tag='readback'):
    saved=json.loads((Q/'r68_saved.json').read_text(encoding='utf8'))
    assert digest(SOURCE)==saved['sha256'] and bpy.context.scene.get('revision')=='r68'
    now=snapshot()
    changed={k:[n for n in set(now[k])|set(saved[k]) if now[k].get(n)!=saved[k].get(n)] for k in ['objects','materials']}
    changed.update({k:now[k] for k in ['visible','missing','uncolored','packed','tank_donor','revision'] if now[k]!=saved[k]})
    result={'diff':changed,'sha256':digest(SOURCE),'verified_objects':len(now['objects']),'material_owners':len(now['materials']),
            'visible':now['visible'],'packed_count':len(now['packed']),'tank_donor':now['tank_donor']}
    record(Q/'r68_readback.json',result)
    audit=check(tag)
    result['audit']=audit
    outlines=from_scene(bpy.context.scene,tag)
    result['lower_seat_edge_px']={k:{u:q['mean_abs_px'] for u,q in frame.items()} for k,frame in outlines.items()}
    record(Q/'r68_readback.json',result)
    assert not any(changed.values()),changed
    assert policy(audit,saved),audit
    assert digest(SOURCE)==saved['sha256']
    return result
