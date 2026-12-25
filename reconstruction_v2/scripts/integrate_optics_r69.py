"""One-way migration of the verified r68 owner model, and read-only audit."""
from pathlib import Path
import json,bpy,numpy as np
from mathutils.bvhtree import BVHTree
from owner_shell_r68 import V,Q,SOURCE
from color_owner_r67 import digest
from integrate_owner_r68 import record,snapshot
from refine_optics_r69 import apply
from audit_owner_r68 import check
from outline_owner_r68 import from_scene
PARENT='868639e6e910993ea7d9b607582b53edb82cc3ef19c961b0d4c2e992bfd61210'

def extra(tag):
    dg=bpy.context.evaluated_depsgraph_get()
    names=['Headlight_Reflector','Headlight_Housing','Headlight_Lens','Headlight_InnerMask',
           'Headlight_PositionLens_L','Headlight_PositionLens_R','Fender_Front','Tire_Front']
    names+=sorted(o.name for o in bpy.context.scene.objects if o.name.startswith('R69_'))
    stats={};trees={}
    for n in names:
        o=bpy.data.objects[n].evaluated_get(dg)
        me=o.to_mesh();me.calc_loop_triangles()
        v=np.empty(3*len(me.vertices),dtype='f')
        me.vertices.foreach_get('co',v)
        f=np.empty(3*len(me.loop_triangles),dtype=np.int32);me.loop_triangles.foreach_get('vertices',f)
        mat=np.array(o.matrix_world,dtype='f')
        v=v.reshape(-1,3)@mat[:3,:3].T+mat[:3,3];f=f.reshape(-1,3)
        o.to_mesh_clear()
        tr=BVHTree.FromPolygons(v,f,all_triangles=True);trees[n]=tr
        if n.startswith('R69_') or n in ('Headlight_Reflector','Headlight_Housing','Headlight_PositionLens_L','Headlight_PositionLens_R'):
            a,b,c=v[f].transpose(1,0,2)
            ed=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
            ed.sort(axis=1);_,counters=np.unique(ed,axis=0,return_counts=True)
            stats[n]=dict(nonmanifold=int((counters!=2).sum()),
                degenerate=int((np.linalg.norm(np.cross(b-a,c-a),axis=1)<2e-13).sum()),
                self_raw=sum(i<j and not set(f[i]).intersection(f[j]) for i,j in tr.overlap(tr)))
    def count(a,b):return len(trees[a].overlap(trees[b]))
    optical={a+'/'+b:count('Headlight_'+a,'Headlight_'+b) for a,b in [
        ('Lens','InnerMask'),('Lens','Reflector'),('Reflector','InnerMask'),
        ('Lens','PositionLens_L'),('Lens','PositionLens_R'),('Housing','Lens'),('Housing','Reflector')]}
    cross={};fit={}
    for lab in ['L','R']:
        n='R69_FenderFastener_'+lab
        for name in [n,n+'_Steel',n+'_Hex']:cross[name+'/Tire_Front']=count(name,'Tire_Front')
        for a,b in [('Fender_Front',n),(n,n+'_Steel'),(n+'_Steel',n+'_Hex')]:fit[a+'/'+b]=count(a,b)
    results={'parts':stats,'optical':optical,'fitted':fit,'check':cross}
    record(Q/f'r69_{tag}_details.json',results)
    return results

def audit(tag):
    prev=check('r69_'+tag)
    detail=extra(tag)
    data=json.loads((Q/f'r68_r69_{tag}_audit.json').read_text())
    data['parts'].update(detail['parts']);data['check'].update({k:{'count':v} for k,v in detail['check'].items()})
    data['fitted'].update({k:{'count':v} for k,v in detail['fitted'].items()});data['optical_interfaces']=detail['optical']
    for n,x in detail['parts'].items():
        if any(x.values()):prev['bad'][n]=x
    prev['cross'].update({k:v for k,v in detail['check'].items() if v})
    prev['miss'].extend(k for k,v in detail['fitted'].items() if not v)
    for k,v in detail['optical'].items():
        if not k.startswith('Housing/') and v:prev['cross'][k]=v
    record(Q/f'r69_{tag}_audit.json',data)
    return prev

def build(tag,commit=False):
    s=bpy.context.scene
    assert Path(bpy.data.filepath).resolve()==SOURCE.resolve()
    assert s['revision']=='r68' and digest(SOURCE)==PARENT
    before=snapshot();apply()
    s['revision']=s['geometry_revision']='r69';s.name='GSX250R_Owner_r69'
    s['r69_parent_sha256']=PARENT
    s['review_note']='r69 optical assembly and front fender. Approximate cameras, selected static interfaces.'
    rec=snapshot()
    added=sorted(set(rec['objects'])-set(before['objects']))
    changed=sorted(n for n in rec['objects'] if rec['objects'][n]!=before['objects'].get(n)
                   or rec['materials'].get(n)!=before['materials'].get(n))
    for n in changed:s.objects[n]['revision']='r69'
    results=audit(tag)
    rec.update(parent=PARENT,tag=tag,changed=changed,created=added,
        removed=sorted(set(before['objects'])-set(rec['objects'])),blender=bpy.app.version_string,
        implementation={n:digest(V/'scripts'/n) for n in ['refine_optics_r69.py','integrate_optics_r69.py','audit_owner_r68.py']},
        audit=digest(Q/f'r69_{tag}_audit.json'),issues=results)
    record(Q/f'r69_{tag}_candidate.json',rec)
    if any(results.values()) or not commit:return {'saved':False,'issues':results}
    assert not rec['removed'] and not rec['uncolored'] and not rec['missing'] and rec['tank_donor']
    assert rec['packed']==before['packed'] and len(added)==6 and digest(SOURCE)==PARENT
    assert snapshot()['objects']==rec['objects']
    bpy.context.preferences.filepaths.save_version=0
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE),compress=True)
    rec['sha256']=digest(SOURCE);record(Q/'r69_saved.json',rec)
    return {'saved':True,'sha256':rec['sha256'],'changed':len(changed),'created':len(added)}

def verify():
    saved=json.loads((Q/'r69_saved.json').read_text(encoding='utf8'))
    assert digest(SOURCE)==saved['sha256'] and bpy.context.scene['revision']=='r69'
    snap=snapshot();diff={}
    for key in ('objects','materials'):
        diff[key]=[n for n in set(snap[key])|set(saved[key]) if snap[key].get(n)!=saved[key].get(n)]
    diff.update({k:snap[k] for k in ('visible','uncolored','missing','packed','tank_donor','revision') if saved[k]!=snap[k]})
    r={'sha256':digest(SOURCE),'diff':diff,'verified_objects':len(snap['objects']),'material_owners':len(snap['materials']),
       'visible':snap['visible'],'packed_count':len(snap['packed']),'tank_donor':snap['tank_donor']}
    r['audit']=audit('readback')
    shapes=from_scene(bpy.context.scene,'r69_readback')
    for d in shapes.values():d['r69']=d.pop('r68')
    record(Q/'r69_readback_outline.json',shapes)
    r['lower_seat_edge_px']={k:{key:f['mean_abs_px'] for key,f in fr.items()} for k,fr in shapes.items()}
    record(Q/'r69_readback.json',r)
    assert not any(diff.values()) and not any(r['audit'].values()),r
    assert digest(SOURCE)==saved['sha256']
    return r
