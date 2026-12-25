"""Export editable r68 through r74 control grids to a private staging folder for comparison.
Tires are generated parametrically. The five packed print stencils remain in the
blend. Do not generate point clouds for the tread or embed external photos.
"""
import bpy,json
from owner_shell_r68 import V,Q,SOURCE
from integrate_system_r65 import modifier_data
from color_owner_r67 import geom_signature,digest
def capture_grids(revision='r68'):
    assert revision in ('r68','r69','r70','r71','r72','r73','r74')
    scene=bpy.context.scene
    saved=json.loads((Q/f'{revision}_saved.json').read_text(encoding='utf8'))
    assert digest(SOURCE)==saved['sha256'] and scene.get('revision')==revision
    folder=Q/f'{revision}_controls';folder.mkdir(exist_ok=True)
    grids={}
    for n in saved['changed']:
        o=scene.objects[n]
        assert o.type=='MESH' or (revision=='r72' and n.startswith('Tool_Guard_') and o.type=='CURVE') or (revision=='r70' and n=='SideStand_Spring' and o.type=='CURVE' and o.hide_render)
        h=geom_signature(o)
        if h!=saved['objects'][n]:raise RuntimeError('Changed before export '+n)
        d=dict(name=n,revision=revision,type=o.type,matrix_world=[list(r) for r in o.matrix_world],
               hide_render=o.hide_render,hide_viewport=o.hide_viewport,hide_get=o.hide_get(),
               materials=[m.name if m else None for m in o.data.materials],
               modifiers=[modifier_data(m) for m in o.modifiers],source_signature=h)
        if o.type=='CURVE':
            if revision=='r72':d.update(bevel_depth=o.data.bevel_depth,bevel_resolution=o.data.bevel_resolution,fill_caps=o.data.use_fill_caps)
            else:d['retired']='Hidden source retained. Use R70_StandReturnSpring for the active mesh.'
            d['splines']=[dict(type=x.type,points=[list(p.co) for p in x.points],bezier=[list(p.co) for p in x.bezier_points]) for x in o.data.splines]
        elif n in ['Tire_Front','Tire_Rear']:
            d['generator']='owner_running_gear_r68.tire'
            d['parameters']=['Front',[715,303.9],110,42] if n=='Tire_Front' else ['Rear',[-715,313.9],140,55]
        else:
            me=o.data
            d.update(vertices_mm=[[c*1000 for c in v.co] for v in me.vertices],faces=[list(p.vertices) for p in me.polygons],
                     smooth=[p.use_smooth for p in me.polygons],material_indices=[p.material_index for p in me.polygons],attributes={})
            for a in me.attributes:
                if a.name.startswith(('crease','r59_','r58_')):d['attributes'][a.name]=[x.value for x in a.data]
        if n=='Tool_TankR47SurfaceNormals':d['shared_mesh']='Body_Tank'
        f=folder/(n+f'_{revision}.json')
        f.write_text(json.dumps(d,separators=(',',':'))+'\n',encoding='utf8')
        grids[f.name]=digest(f)
    return len(grids)
