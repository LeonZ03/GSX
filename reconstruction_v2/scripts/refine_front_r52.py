"""r51 -> r52 front proportion correction. Visual estimates, not metrology."""
import bpy,bmesh,json,math,hashlib
from pathlib import Path
from mathutils import Vector
from integrate_r47 import signature
V=Path(__file__).resolve().parents[1]

def clamp(v):return max(0.,min(1.,v))

def warp(p):
    x,y,z=p
    influence=clamp((y-.57)/.18)
    width=clamp(1-(abs(x)/.185)**4)*clamp((.887-z)/.045)*influence
    lift=clamp(1-(abs(x)/.130)**4)*clamp((.900-z)/.205)*influence
    return Vector((x*(1-.18*width),y,z+.050*lift))

def bounds(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
    p=[e.matrix_world@v.co for v in m.vertices];e.to_mesh_clear()
    return {'min_mm':[min(v[i] for v in p)*1000 for i in range(3)],'max_mm':[max(v[i] for v in p)*1000 for i in range(3)]}

def apply(s):
    assert s.get('revision')=='r51','Only the committed r51 parent is accepted'
    changed=[o.name for o in s.objects if o.name.startswith('Headlight_') and o.type=='MESH']+['Tool_R51NoseCage','Windscreen']
    protected={o.name:signature(o) for o in s.objects if o.name not in changed}
    before={n:bounds(s.objects[n]) for n in ['Headlight_Lens','Body_NoseAssembly']}
    seen=set()
    for name in changed:
        if name=='Windscreen':continue
        o=s.objects[name]
        if o.data.as_pointer() in seen:raise RuntimeError('Unexpected shared headlamp mesh '+name)
        seen.add(o.data.as_pointer())
        if o.data.users>1:raise RuntimeError('Mesh also used outside modification scope '+name)
        if name.startswith(('Headlight_PositionLens_','Headlight_PositionReflector_')):
            bm=bmesh.new();bm.from_mesh(o.data)
            bmesh.ops.triangulate(bm,faces=list(bm.faces))
            bmesh.ops.subdivide_edges(bm,edges=list(bm.edges),cuts=3,use_grid_fill=True)
            bm.to_mesh(o.data);bm.free()
        inv=o.matrix_world.inverted()
        for v in o.data.vertices:v.co=inv@warp(o.matrix_world@v.co)
        o.data.update()
    cage=s.objects['Tool_R51NoseCage']
    assert len(cage.data.vertices)==234
    # Both interface boundaries remain fixed; only the intermediate brow sweeps.
    weights=[0,.025,.14,.38,.70,.96,1,.96,.82,.58,.28,.04,0]
    deltas={1:Vector((0,-.027,-.007)),2:Vector((0,-.050,0)),3:Vector((0,-.008,-.018))}
    for v in cage.data.vertices:
        row,sector=divmod(v.index,18);sector=min(sector,18-sector)
        if sector in deltas:v.co+=deltas[sector]*weights[row]
    cage.data.update()
    # Lower opaque treatment follows the existing glass, with no extra shell.
    screen=s.objects['Windscreen']
    mask=bpy.data.materials.new('MAT_R52_WindscreenLowerMask')
    mask.diffuse_color=(.045,.048,.053,1);mask.use_nodes=True
    bs=next((n for n in mask.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if bs is None:
        bs=mask.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
        output=mask.node_tree.nodes.new('ShaderNodeOutputMaterial')
        mask.node_tree.links.new(bs.outputs['BSDF'],output.inputs['Surface'])
    bs.inputs['Base Color'].default_value=(.045,.048,.053,1)
    bs.inputs['Roughness'].default_value=.31;bs.inputs['Alpha'].default_value=1
    screen.data.materials.append(mask);idx=len(screen.data.materials)-1
    count=0
    for p in screen.data.polygons:
        if max(screen.data.vertices[i].co.z for i in p.vertices)<=1.016:
            p.material_index=idx;count+=1
    if not count:raise RuntimeError('No lower screen faces found')
    bpy.context.view_layer.update()
    for n,h in protected.items():
        if signature(s.objects[n])!=h:raise RuntimeError('Protected source changed '+n)
    after={n:bounds(s.objects[n]) for n in before}
    return {'changed':changed,'protected_count':len(protected),'protected_signatures':protected,'bounds_before':before,'bounds_after':after,'masked_screen_faces':count,'acceptance':'NOT_PASSED; first reference-led front proportion correction only'}

def export_controls(s,report):
    out=V/'data/current_controls'
    for n in report['changed']:
        o=s.objects[n]
        data={'name':n,'revision':'r52','units':'mm','vertices_mm':[[float(c)*1000 for c in v.co] for v in o.data.vertices],'faces':[list(p.vertices) for p in o.data.polygons],'material_indices':[p.material_index for p in o.data.polygons],'materials':[m.name for m in o.data.materials],'status':'VISUAL_ESTIMATE_NOT_PASSED'}
        path=out/(n+'_r52.json');path.write_text(json.dumps(data,indent=2))
        o['control_cage_source']='reconstruction_v2/data/current_controls/'+path.name

def validate(s):
    from audit_r51 import run
    q=run(s,'r52',V/'qa/r52_geometry.json')
    bad={n:d for n,d in q['quality'].items() if d['boundary'] or d['nonmanifold'] or d['zero_area'] or d['self_unresolved'] or not d['vertices']}
    if bad:raise RuntimeError('Geometry failed '+str(bad))
    if any(q['surface_crossing_candidates'].values()):raise RuntimeError('Adjacent surface crossings '+str(q['surface_crossing_candidates']))
    for n,d in q['quality'].items():
        expected=2 if n in ['Body_SideFairing','Cockpit_InnerPanel'] else 1
        if len(d['components'])!=expected:raise RuntimeError('Disconnected part '+n)
    return q
