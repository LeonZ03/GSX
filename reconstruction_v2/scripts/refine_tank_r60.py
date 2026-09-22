"""Round the pinched r59 shoulder and fill the rider-end hollow locally."""
import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector
from integrate_r47 import signature
V=Path(__file__).resolve().parents[1]
CHANGED=['Body_Tank','Tool_TankR47SurfaceNormals']


def apply(s):
    assert s.get('revision')=='r59','Fresh committed r59 required'
    o=s.objects['Body_Tank'];donor=s.objects['Tool_TankR47SurfaceNormals']
    assert o.data==donor.data and len(o.data.vertices)==378
    protected={p.name:signature(p) for p in s.objects if p.name not in CHANGED}
    me=o.data;old=[p.co.copy() for p in me.vertices];new=[p.copy() for p in old]
    rear=[0,0,0,.35,.9,1,.8,.35,0,0,0,0,0,0,0,0,0,0,0,0,0]
    for r in range(21):
        row=old[r*18:(r+1)*18]
        fade=min(1.,r/3.,(20-r)/3.)
        # Spread the two support rails across the round-over instead of
        # clustering them within a few millimetres of the maximum width.
        for c,target in [(6,row[5].lerp(row[7],.58)),
                         (8,row[7].lerp(row[9],.38)),
                         (7,row[7].lerp((row[6]+row[8])*.5,.28))]:
            new[r*18+c]=row[c].lerp(target,fade)
        # Fill only the rear upper volume; the cap land and lower assembly
        # seam remain outside this edit. Amounts are construction values.
        for c in range(10):
            p=new[r*18+c];w=rear[r]
            p.z+=.008*w*[1,1,1,.95,.85,.65,.50,.35,.20,0][c]
            p.x+=.004*w*[0,.05,.12,.25,.4,.65,.8,1,.8,.45][c]
    for v,p in zip(me.vertices,new):v.co=p
    a=me.attributes['crease_edge'];creases=[]
    for e in me.edges:
        r0,c0=divmod(e.vertices[0],18);r1,c1=divmod(e.vertices[1],18)
        before=a.data[e.index].value
        if c0==c1 and c0==7:a.data[e.index].value=before*.18
        if r0==r1 and r0==13 and min(c0,c1)>=4 and max(c0,c1)<=14:a.data[e.index].value=before*.36
        if a.data[e.index].value!=before:creases.append([e.index,before,a.data[e.index].value])
    me.update()
    for p in [o,donor]:p['revision']='r60'
    o['control_cage_source']='reconstruction_v2/data/current_controls/Body_Tank_r60.json'
    bpy.context.view_layer.update()
    for n,h in protected.items():assert signature(s.objects[n])==h,n
    moved=[(i,(a-b).length*1000) for i,(a,b) in enumerate(zip(old,new)) if (a-b).length>1e-9]
    return {'revision':'r60','changed':CHANGED,'protected_count':len(protected),'protected_signatures':protected,'control_points_moved':len(moved),'maximum_control_displacement_mm':max(d for i,d in moved),'creased_edges_softened':len(creases),'crease_changes':creases,'rear_upper_fill_mm':8,'cap_and_lower_interface_controls_unchanged':all(old[r*18+c]==new[r*18+c] for r in range(21) for c in range(10,18)),'acceptance':'NOT_PASSED; local owner feedback refinement, no measured likeness certification'}


def export(s,folder):
    folder.mkdir(parents=True,exist_ok=True)
    for name in CHANGED:
        o=s.objects[name];me=o.data;a=me.attributes.get('crease_edge')
        d={'name':name,'revision':'r60','units':'mm','vertices_mm':[[c*1000 for c in v.co] for v in me.vertices],'faces':[list(p.vertices) for p in me.polygons],'matrix_world':[list(r) for r in o.matrix_world],'creases':[v.value for v in a.data] if a else None,'materials':[m.name for m in me.materials],'material_indices':[p.material_index for p in me.polygons],'status':'REFERENCE_DERIVED_NOT_MEASURED'}
        (folder/(name+'_r60.json')).write_text(json.dumps(d,indent=2))
