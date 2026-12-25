from pathlib import Path
import bpy, math
from mathutils import Vector
V=Path(__file__).resolve().parents[2]
W=V/'renders'/'film_r74'
s=bpy.context.scene
def camera():
    c=bpy.data.cameras.new('Vista / 36 mm gate')
    o=bpy.data.objects.new('Camera | Tracking',c)
    s.collection.objects.link(o)
    s.camera=o
    c.sensor_width=36
    c.sensor_fit='HORIZONTAL'
    c.clip_start=.025
    c.clip_end=85
    return o

def at(o,eye,target,lens):
    o.location=eye
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    o.data.lens=lens

def area(name,xyz,aim,w,h,power,col=(1,1,1),shadow=True):
    l=bpy.data.lights.new(name,'AREA')
    l.energy=power
    l.shape='RECTANGLE'
    l.size=w
    l.size_y=h
    l.color=col
    l.use_shadow=shadow
    o=bpy.data.objects.new(name,l)
    rig.objects.link(o)
    o.location=xyz
    o.rotation_euler=(Vector(aim)-o.location).to_track_quat('-Z','Y').to_euler()
    return o

def studio():
    global rig
    rig=bpy.data.collections.new('Studio | Cobalt')
    s.collection.children.link(rig)
    s.world=bpy.data.worlds.new('Studio sky')
    s.world.use_nodes=True
    s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.085,.115,.19,1)
    s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.36
    area('Diffusion | ceiling',(.15,.2,3.65),(0,0,0),1.15,4,190,(.93,.95,1))
    area('Strip | starboard',(2.6,1.4,2),(0,.07,.64),2.6,.46,165,(.94,.97,1))
    area('Strip | rear',(-1,-2.9,2.1),(0,0,.52),2.35,.33,320,(.72,.84,1))
    area('Strip | port',(-2.2,.8,1.95),(0,0,.67),2.75,.38,212,(.72,.85,1))
    area('Eyelight',(.1,3.2,1.12),(0,.31,.75),.35,1.65,84,(1,.94,.87))
    area('Kicker | cobalt',(-1.7,-1.4,.52),(0,0,.50),1.75,.24,42,(.09,.38,1))
    area('Kicker | chrome',(1.88,-2.35,.95),(0,-.31,.62),.22,2.4,78,(.48,.69,1))
    # Seamless, circular studio cyc for both the low tracking shots and the high orbit.
    sides=192
    rings=[(.01,-.0004),(2.8,-.0004),(5.4,-.0004)]
    for i in range(1,25):
        a=math.pi*i/48
        rings.append((5.4+1.35*math.sin(a),1.35*(1-math.cos(a))-.0004))
    rings.append((6.75,9))
    verts=[(r*math.cos(2*math.pi*i/sides),r*math.sin(2*math.pi*i/sides),z) for r,z in rings for i in range(sides)]
    faces=[tuple(range(sides))]
    for j in range(len(rings)-1):
        for i in range(sides):
            a=j*sides+i
            b=j*sides+(i+1)%sides
            faces.append((a,a+sides,b+sides,b))
    mesh=bpy.data.meshes.new('Cove')
    mesh.from_pydata(verts,[],faces)
    for f in mesh.polygons:f.use_smooth=True
    g=bpy.data.objects.new('Cyclorama | Dark slate',mesh)
    rig.objects.link(g)
    m=bpy.data.materials.new('Floor / Satin')
    m.use_nodes=True
    m.diffuse_color=(.006,.009,.018,1)
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=m.diffuse_color
    p.inputs['Metallic'].default_value=.0
    p.inputs['Specular IOR Level'].default_value=.037
    p.inputs['Roughness'].default_value=.37
    nt=m.node_tree
    def new(typ,x,y):
        n=nt.nodes.new(typ)
        n.location=(x,y)
        return n
    geom=new('ShaderNodeNewGeometry',-1320,-140)
    length=new('ShaderNodeVectorMath',-1110,-140)
    length.operation='LENGTH'
    nt.links.new(geom.outputs['Position'],length.inputs[0])
    split=new('ShaderNodeSeparateXYZ',-1110,-360)
    nt.links.new(geom.outputs['Position'],split.inputs[0])
    pos=new('ShaderNodeMath',-925,-270)
    pos.operation='MULTIPLY_ADD'
    pos.inputs[1].default_value=1.65
    nt.links.new(split.outputs['Z'],pos.inputs[0])
    nt.links.new(length.outputs['Value'],pos.inputs[2])
    divide=new('ShaderNodeMath',-755,-270)
    divide.operation='DIVIDE'
    divide.inputs[1].default_value=15
    nt.links.new(pos.outputs[0],divide.inputs[0])
    color=new('ShaderNodeValToRGB',-538,-210)
    ramp=color.color_ramp
    ramp.interpolation='B_SPLINE'
    ramp.elements[0].color=(0,0,0,1)
    ramp.elements[1].color=(.002,.004,.012,1)
    for x,val in ((.17,(.001,.002,.006)),(.27,(.018,.04,.085)),(.416,(.077,.157,.305)),(.47,(.033,.073,.155)),(.59,(.006,.015,.039)),(.80,(.002,.004,.014))):
        ramp.elements.new(x).color=(*val,1)
    nt.links.new(divide.outputs[0],color.inputs[0])
    nt.links.new(color.outputs[0],p.inputs['Emission Color'])
    p.inputs['Emission Strength'].default_value=.87
    m.cycles.emission_sampling='NONE'
    g.data.materials.append(m)
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=-.48
    s.render.film_transparent=False
    s.render.use_persistent_data=True
    s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.compression=22
    s.render.image_settings.color_mode='RGB'
    s.render.resolution_x=1600
    s.render.resolution_y=900

def cycles(n=4):
    s.render.engine='CYCLES'
    cy=s.cycles
    cy.use_denoising=True
    cy.denoiser='OPTIX'
    cy.use_adaptive_sampling=False
    cy.max_bounces=3
    cy.diffuse_bounces=1
    cy.glossy_bounces=2
    cy.transmission_bounces=3
    cy.transparent_max_bounces=5
    cy.sample_clamp_indirect=2.5
    cy.samples=n
    cy.use_light_tree=False
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    for d in prefs.devices: d.use=d.type=='OPTIX'
    print('RENDER',[(d.name,d.use) for d in prefs.devices],flush=True)
    cy.device='GPU'
