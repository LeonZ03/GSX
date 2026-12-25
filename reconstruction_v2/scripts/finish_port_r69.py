"""Final left-side print pass. Requires the saved r69 optical assembly.
Do not change the geometry, materials owned by other parts, images or cameras.
"""
from pathlib import Path
import bpy,json
from owner_shell_r68 import Q,SOURCE
from color_owner_r67 import digest,position,projection,mix,mathn,combine,BLACK,BLUE,WHITE
from owner_finish_r68 import surface,tex
from integrate_owner_r68 import snapshot,record
PARENT='1aad7b8d78c8b0fc73acd7208358c4527f25a7228026d66fc8894fd96f6554cd'

def pigment():
    nt,bs=surface('Livery_main')
    base=bs.inputs['Base Color'].links[0].from_socket
    metal=bs.inputs['Metallic'].links[0].from_socket
    p,sp=position(nt);x,y,z=sp.outputs[0],sp.outputs[1],sp.outputs[2]
    def op(t,a,b):return mathn(nt,t,a,b)
    def between(a,mn,mx):return op('MULTIPLY',op('GREATER_THAN',a,mn),op('LESS_THAN',a,mx))
    # The three white prints occupy different facets. Move the two small
    # ones inside the new panel. Derive only white ink from the packed frame.
    im=next(i for i in bpy.data.images if '_69_97.jpg' in i.name)
    uv=projection(nt,p,69)
    sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(uv,sep.inputs[0])
    px=op('MULTIPLY',sep.outputs[0],1706)
    py=op('MULTIPLY',op('SUBTRACT',1.,sep.outputs[1]),1280)
    def print_mask(dx,dy,x0,x1,y0,y1,slope=0):
        a=op('SUBTRACT',px,dx);b=op('SUBTRACT',py,dy)
        h=op('ADD',b,op('MULTIPLY',op('SUBTRACT',a,x0),slope))
        gate=op('MULTIPLY',between(a,x0,x1),between(h,y0,y1))
        c=tex(nt,im,combine(nt,op('DIVIDE',a,1706),op('SUBTRACT',1.,op('DIVIDE',b,1280))))
        rgb=nt.nodes.new('ShaderNodeSeparateColor');nt.links.new(c['Color'],rgb.inputs[0])
        r,g,b=rgb.outputs[:3]
        minimum=op('MINIMUM',r,op('MINIMUM',g,b))
        gray=op('MULTIPLY',op('SUBTRACT',minimum,.19),7.)
        return op('MULTIPLY',gate,op('MINIMUM',1.,op('MAXIMUM',0.,gray)))
    brand=print_mask(8,17,582,661,725,758)
    model=print_mask(8,12,625,767,780,800,.325)
    letters=print_mask(0,3,709,935,780,872,.305)
    letters=op('MULTIPLY',letters,op('GREATER_THAN',op('ADD',py,op('MULTIPLY',op('SUBTRACT',px,625),.325)),807))
    mark=op('MAXIMUM',brand,op('MAXIMUM',model,letters))
    # Eliminate the previous projected mark from both the pigment and metal
    # channels, including the strip above the replacement word.
    logo=next(i for i in bpy.data.images if i.name.startswith('suzuki_white'))
    u=op('DIVIDE',op('SUBTRACT',.336,y),.204)
    v=op('DIVIDE',op('SUBTRACT',z,.229),.038)
    stamp=tex(nt,logo,combine(nt,u,v))['Alpha']
    low=op('LESS_THAN',z,op('SUBTRACT',.355,op('MULTIPLY',y,.245)))
    c=mix(nt,mix(nt,BLUE,WHITE,mark),mix(nt,BLACK,WHITE,stamp),low)
    left=op('LESS_THAN',x,0.)
    m=mix(nt,(.52,.52,.52,1),(.07,.07,.07,1),op('MAXIMUM',mark,low))
    for name,sock in [('Base Color',mix(nt,base,c,left)),('Metallic',mix(nt,metal,m,left))]:
        sock.node.label='r69 port | '+name
        nt.links.new(sock,bs.inputs[name])
    bpy.context.view_layer.update()

def links():
    nt,bs=surface('Livery_main')
    return {key:bs.inputs[key].links[0].from_node.label for key in ['Base Color','Metallic']}

def finish(commit=False):
    assert Path(bpy.data.filepath).resolve()==SOURCE.resolve()
    assert digest(SOURCE)==PARENT and bpy.context.scene['revision']=='r69'
    old=snapshot()
    pigment()
    assert snapshot()==old
    assert all(t=='r69 port | '+k for k,t in links().items())
    if not commit:return links()
    assert digest(SOURCE)==PARENT
    bpy.context.preferences.filepaths.save_version=0
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE),compress=True)
    rec=dict(sha256=digest(SOURCE),parent=PARENT,links=links(),implementation=digest(Path(__file__)))
    record(Q/'r69_ink_saved.json',rec)
    return rec

def verify():
    from integrate_optics_r69 import audit
    saved=json.loads((Q/'r69_saved.json').read_text(encoding='utf8'))
    ink=json.loads((Q/'r69_ink_saved.json').read_text(encoding='utf8'))
    assert saved['sha256']==PARENT==ink['parent'] and digest(SOURCE)==ink['sha256']
    assert links()==ink['links'] and digest(Path(__file__))==ink['implementation']
    now=snapshot()
    assert all(now[k]==saved[k] for k in now)
    a=audit('ink')
    assert not any(a.values()),a
    qa=json.loads((Q/'r69_ink_audit.json').read_text())
    previous=json.loads((Q/'r69_readback_audit.json').read_text())
    assert qa==previous
    report={'sha256':digest(SOURCE),'links':links(),'objects':len(now['objects']),'owners':len(now['materials']),
            'packed':len(now['packed']),'mesh_and_slot_signatures_match':True,'audit_equal':True}
    record(Q/'r69_ink_readback.json',report)
    return report
