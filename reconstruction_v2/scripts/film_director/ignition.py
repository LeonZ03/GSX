"""The filmed self-test is a time-compressed graphic made in the dash's LCD coordinates."""
import numpy as np
import bpy
from instruments_r72 import layout
from livery_r72 import mask

def animate(value,pairs):
    for frame,v in pairs:
        value.default_value=v
        value.keyframe_insert(data_path="default_value",frame=frame)

def extras():
    # Segment extents follow the existing LCD, including the narrower hundreds digit.
    out=layout()
    def eight(x,y,h,w,one=False):
        def hor(t):
            f=min(.134,.205*w/h)
            return [(f,t),(.18,t+f*.44),(.82,t+f*.44),(1-f,t),(.811,t-f*.44),(.19,t-f*.44)]
        def vert(u,v):
            return [(u,v+.034),(u+.092,v+.102),(u+.092,v+.401),(u,v+.47),(u-.092,v+.401),(u-.092,v+.102)]
        seg=[hor(.939),vert(.904,.497),vert(.904,.003),hor(.061),vert(.096,.003),vert(.096,.497),hor(.5)]
        for v in seg[1:3] if one else seg:
            a=np.array(v)-.5
            out.append((np.column_stack([x+w*a[:,0]+.073*h*a[:,1],y+h*a[:,1]]),1))
    for j in range(3):eight(-17-18.65*j,-6.2,26,16.8,j==2)
    for j in range(4):eight(-3.3+5.75*j+1.69*(j>=2),5.95,7.47,4.53)
    for j in range(6):eight(5.29+5.7*j,-17.34,7.4,4.46)
    eight(30.9,3.07,14.34,9.41)
    for i in range(7,61):
        x=-51.4+1.7*i
        y=18.6+1.2*(1-(x/53)**2)+2.02
        out.append((np.array([(x-.49,y-2.425),(x+.71,y-2.425),(x+.49,y+2.425),(x-.71,y+2.425)]),1))
    return out

def install():
    dial=bpy.data.objects['Dashboard']
    for f,v in [(1,0.),(12,0.),(13,1.72),(15,3.15),(20,2.66),(33,2.66),(35,2.1),(38,2.7)]:
        dial['Backlight']=v
        dial.keyframe_insert(data_path='["Backlight"]',frame=f)
    m=bpy.data.materials['COL_R72_NegativeLCD']
    m.cycles.emission_sampling='NONE'
    nt=m.node_tree
    normal=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
    uv=normal.inputs[0].links[0].from_socket
    dest=normal.outputs['Alpha'].links[0].to_socket
    im,mn,sz=mask('Diagnostic',extras(),20)
    print('Diagnostic image',list(im.size),mn,sz,flush=True)
    assert list(im.size)==list(normal.image.size)
    def node(k,c,x,y):
        nd=nt.nodes.new('ShaderNode'+k)
        nd.label=c
        nd.location=(x,y)
        return nd
    def link(src,point):nt.links.new(src,point)
    def mathop(op,a,b,x,y):
        n=node('Math','LCD • '+op,x,y);n.operation=op
        for i,s in enumerate((a,b)):
            if isinstance(s,float):n.inputs[i].default_value=s
            else:link(s,n.inputs[i])
        return n
    test=node('TexImage','Self-test • 188',-1060,-360)
    test.image=im;test.extension='CLIP';link(uv,test.inputs[0])
    xy=node('SeparateXYZ','Panel',-1320,-730)
    link(uv,xy.inputs[0])
    sweep=mathop('LESS_THAN',xy.outputs[0],0.,-1080,-760)
    animate(sweep.inputs[1],[(1,.12),(13,.12),(22,1.),(26,1.),(36,.10)])
    low=mathop('LESS_THAN',xy.outputs[1],.79,-1080,-940)
    combine=mathop('MAXIMUM',sweep.outputs[0],low.outputs[0],-860,-740)
    gate=mathop('MULTIPLY',combine.outputs[0],1.,-670,-650)
    animate(gate.inputs[1],[(1,1.),(33,1.),(35,0.)])
    diagnostic=mathop('MULTIPLY',gate.outputs[0],test.outputs['Alpha'],-465,-445)
    mx=mathop('MAXIMUM',diagnostic.outputs[0],normal.outputs['Alpha'],-243,-320)
    link(mx.outputs[0],dest)
    for short,color,last in [('L2',(1,.29,.008),29),('L2Line',(1,.29,.008),29),('L3',(1,.014,.003),32),
                             ('R1_0O',(1,.035,.005),31),('R2',(1,.35,.01),33),('R2Line',(1,.35,.01),33),('R3',(1,.24,.01),35)]:
        ob=bpy.data.objects['R71_DashIcon_'+short]
        material=ob.data.materials[-1].copy()
        material.name='Self-check | '+short
        ob.data.materials[-1]=material
        material.cycles.emission_sampling='NONE'
        bs=next(n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        bs.inputs['Emission Color'].default_value=(*color,1)
        animate(bs.inputs['Emission Strength'],[(1,0),(12,0),(14,3.25),(last,3.25),(last+2,0)])
    dial.update_tag()
