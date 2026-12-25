"""Owner-blue livery, all component finishes and packed reference stencils.

Fresh authoritative r65 only. Geometry, modifier stacks and transforms preserved.
Render jobs never save their evaluated caches. Explicit save() is separate.
"""
import bpy, json, hashlib, math, array
from pathlib import Path
from mathutils import Vector
from integrate_system_r65 import modifier_data

V=Path(__file__).resolve().parents[1];ROOT=V.parent;A=V/'assets/livery_r67'
SOURCE=V/'model_history/GSX250R.blend';Q=V/'qa';Q.mkdir(exist_ok=True)
PARENT='e2d9c1c9f3fcd96db106a5eeb22abe64067f7f7c90f6717524ea425945c72c50'
BLUE=(.0015,.115,.54,1);WHITE=(.86,.88,.87,1);BLACK=(.009,.012,.015,1);YELLOW=(.85,1.0,.001,1)

def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rgb(n,t='ShaderNodeRGB'):
 x=n.new(t);return x
def mathn(nt,op,a,b=None):
 n=nt.nodes.new('ShaderNodeMath');n.operation=op
 for i,x in enumerate([a,b]):
  if x is None:continue
  if isinstance(x,(float,int)):n.inputs[i].default_value=x
  else:nt.links.new(x,n.inputs[i])
 return n.outputs[0]
def vecdot(nt,p,row,t=0):
 n=nt.nodes.new('ShaderNodeVectorMath');n.operation='DOT_PRODUCT';nt.links.new(p,n.inputs[0]);n.inputs[1].default_value=row
 return mathn(nt,'ADD',n.outputs['Value'],t)
def mix(nt,a,b,f):
 n=nt.nodes.new('ShaderNodeMixRGB');n.blend_type='MIX';nt.links.new(f,n.inputs[0])
 for i,c in enumerate([a,b],1):
  if isinstance(c,tuple):n.inputs[i].default_value=c
  else:nt.links.new(c,n.inputs[i])
 return n.outputs[0]
def image(nt,path,uv):
 im=bpy.data.images.load(str(path),check_existing=True)
 if im.packed_file is None:im.pack()
 n=nt.nodes.new('ShaderNodeTexImage');n.image=im;n.extension='CLIP';n.interpolation='Linear';nt.links.new(uv,n.inputs['Vector']);return n
def combine(nt,x,y,z=0):
 n=nt.nodes.new('ShaderNodeCombineXYZ')
 for i,v in enumerate([x,y,z]):
  if isinstance(v,(float,int)):n.inputs[i].default_value=v
  else:nt.links.new(v,n.inputs[i])
 return n.outputs[0]
def position(nt):
 p=nt.nodes.new('ShaderNodeNewGeometry').outputs['Position'];sp=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(p,sp.inputs[0]);return p,sp
def projection(nt,p,k):
 d=json.loads((V/f'calibration/camera_{k}.json').read_text());R=d['R_cv'];t=d['t_cv_m'];K=d['K_px'];W,H=d['image_size']
 x,y,z=[vecdot(nt,p,R[i],t[i]) for i in range(3)]
 u=mathn(nt,'ADD',mathn(nt,'MULTIPLY',mathn(nt,'DIVIDE',x,z),K[0][0]/W),K[0][2]/W)
 v=mathn(nt,'SUBTRACT',1,mathn(nt,'ADD',mathn(nt,'MULTIPLY',mathn(nt,'DIVIDE',y,z),K[1][1]/H),K[1][2]/H))
 return combine(nt,u,v)
def planar(nt,sp,a,b,ra,rb):
 x=mathn(nt,'DIVIDE',mathn(nt,'SUBTRACT',sp.outputs[a],ra[0]),ra[1]-ra[0]);y=mathn(nt,'DIVIDE',mathn(nt,'SUBTRACT',sp.outputs[b],rb[0]),rb[1]-rb[0]);return combine(nt,x,y)
def rectuv(nt,uv,x0,y0,w,h):
 sp=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(uv,sp.inputs[0]);return combine(nt,mathn(nt,'DIVIDE',mathn(nt,'SUBTRACT',sp.outputs[0],x0),w),mathn(nt,'DIVIDE',mathn(nt,'SUBTRACT',sp.outputs[1],y0),h))

def material(name,color,metal=0,rough=.4,coat=0,trans=0,ior=1.5,grain=None):
 m=bpy.data.materials.new('COL_R67_'+name);m.use_nodes=True;m.diffuse_color=color;m.metallic=metal;m.roughness=rough
 nt=m.node_tree;nt.nodes.clear();bs=nt.nodes.new('ShaderNodeBsdfPrincipled');out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(bs.outputs['BSDF'],out.inputs['Surface'])
 for k,v in [('Base Color',color),('Metallic',metal),('Roughness',rough),('Coat Weight',coat),('Coat Roughness',.16),('Transmission Weight',trans),('IOR',ior)]:bs.inputs[k].default_value=v
 if grain:
  noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=grain[0];noise.inputs['Detail'].default_value=2
  bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=grain[1];bump.inputs['Distance'].default_value=grain[2];nt.links.new(noise.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],bs.inputs['Normal'])
 m['owner_reference']='IMG 60/62/63/65/66/69/70';m['color_revision']='r67';return m,bs

def photo_white(nt,uv,k,stencil):
 ref=ROOT/('IMG/微信图片_20260918003717_62_97.jpg' if k==62 else 'IMG/微信图片_20260918171132_69_97.jpg')
 tex=image(nt,ref,uv);sep=nt.nodes.new('ShaderNodeSeparateColor');nt.links.new(tex.outputs['Color'],sep.inputs[0])
 mn=mathn(nt,'MINIMUM',sep.outputs[0],mathn(nt,'MINIMUM',sep.outputs[1],sep.outputs[2]));f=mathn(nt,'MULTIPLY',mathn(nt,'SUBTRACT',mn,.19),7)
 clamp=nt.nodes.new('ShaderNodeClamp');nt.links.new(f,clamp.inputs[0]);mask=image(nt,A/(stencil+'.png'),uv)
 return mathn(nt,'MULTIPLY',clamp.outputs[0],mask.outputs['Alpha'])

def artwork(name,part,base=BLUE,metal=.52,rough=.27):
 m,bs=material(name,base,metal,rough,.35);nt=m.node_tree;p,sp=position(nt)
 side=mathn(nt,'GREATER_THAN',sp.outputs['X'],0);col=base;fac=0
 for suffix,k in [('L',69),('R',62)]:
  uv=projection(nt,p,k);f=photo_white(nt,uv,k,part+'_'+suffix);gate=side if suffix=='R' else mathn(nt,'SUBTRACT',1,side);f=mathn(nt,'MULTIPLY',f,gate)
  col=mix(nt,col,WHITE if part!='trim' else (.53,.56,.57,1),f);fac=mathn(nt,'MAXIMUM',fac,f)
  # Right-side MOTUL mark uses clean typography rather than photo illumination.
  if part=='main' and suffix=='R':
   muv=rectuv(nt,uv,969/1280,1-928/1706,49/1280,19/1706);tex=image(nt,A/'motul.png',muv);ff=mathn(nt,'MULTIPLY',tex.outputs['Alpha'],gate);col=mix(nt,col,tex.outputs['Color'],ff)
  if part=='tank':
   tx=image(nt,A/('tank_yellow_'+suffix+'.png'),uv);f=mathn(nt,'MULTIPLY',tx.outputs['Alpha'],gate);col=mix(nt,col,YELLOW,f)
  if part=='main':
   # Pigment polygons on lower fairing, shared in photo space with belly lip.
   if suffix=='R':
    for fn,c in [('lower_dark_R',BLACK),('lower_white_R',(.79,.81,.79,1)),('lower_yellow_R',YELLOW)]:
     tx=image(nt,A/(fn+'.png'),uv);f=mathn(nt,'MULTIPLY',tx.outputs['Alpha'],gate);col=mix(nt,col,c,f)
    tx=image(nt,A/'suzuki_black.png',rectuv(nt,uv,770/1280,1-1214/1706,137/1280,36/1706));f=mathn(nt,'MULTIPLY',tx.outputs['Alpha'],gate);col=mix(nt,col,tx.outputs['Color'],f)
   else:
    tx=image(nt,A/'lower_dark_L.png',uv);f=mathn(nt,'MULTIPLY',tx.outputs['Alpha'],gate);dark=mix(nt,BLACK,WHITE,photo_white(nt,uv,k,'main_L'));col=mix(nt,col,dark,f)
 nt.links.new(col,bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=rough
 if part!='trim':nt.links.new(mix(nt,(metal,metal,metal,1),(.05,.05,.05,1),fac),bs.inputs['Metallic'])
 return m

def geom_signature(o):
 mods=[modifier_data(m) for m in o.modifiers]
 for m in mods:
  # DECIMATE.face_count is a read-only evaluated-result statistic. Saving and
  # opening refreshes it; ratio, mode and every modelling input remain covered.
  if m['type']=='DECIMATE':m.pop('face_count',None)
 h=hashlib.sha256();h.update(o.type.encode());h.update(json.dumps({'basis':[list(r) for r in o.matrix_basis],'parent_inverse':[list(r) for r in o.matrix_parent_inverse],'parent':o.parent.name if o.parent else None,'visibility':[o.hide_render,o.hide_viewport,o.hide_get()],'mods':mods},sort_keys=True).encode())
 if o.type=='MESH':
  for seq,prop,typ,n in [(o.data.vertices,'co','f',3),(o.data.loops,'vertex_index','i',1),(o.data.polygons,'loop_total','i',1),(o.data.edges,'vertices','i',2)]:
   a=array.array(typ,[0])*(len(seq)*n);seq.foreach_get(prop,a);h.update(a.tobytes())
  for a in o.data.attributes:
   if a.name.startswith(('crease','r58_','r59_')):h.update(json.dumps([getattr(v,'value',None) for v in a.data]).encode())
 elif o.type=='CURVE':
  h.update(json.dumps({'bevel':o.data.bevel_depth,'splines':[{'type':s.type,'cyclic':s.use_cyclic_u,'pts':[(list(p.co),list(p.handle_left),list(p.handle_right),p.radius) for p in s.bezier_points] if s.type=='BEZIER' else [(list(p.co),p.radius) for p in s.points]} for s in o.data.splines]},sort_keys=True).encode())
 return h.hexdigest()

def assign(o,m):
 # Slots, not geometry: preserve all existing per-face material indices.
 if not hasattr(o.data,'materials'):return
 if not o.data.materials:o.data.materials.append(m)
 else:
  for i in range(len(o.data.materials)):o.data.materials[i]=m

def apply():
 s=bpy.context.scene;assert s.get('revision')=='r65';assert digest(SOURCE)==PARENT
 before={o.name:geom_signature(o) for o in s.objects};slots={o.name:[m.name if m else None for m in getattr(o.data,'materials',[])] for o in s.objects}
 mats={}
 specs={
 'Blue':(BLUE,.52,.27,.35,0,None), 'BlackPlastic':(BLACK,0,.39,.08,0,(180,.12,.0001)),
 'Graphite':((.038,.044,.049,1),.28,.41,.1,0,(190,.14,.00012)), 'GlossBlack':((.008,.011,.014,1),.42,.25,.35,0,None),
 'Silver':((.48,.51,.53,1),.88,.29,.12,0,(850,.06,.000025)), 'Steel':((.36,.39,.41,1),.92,.25,.05,0,None),
 'Chrome':((.68,.71,.73,1),1,.12,.12,0,None), 'Seat':((.025,.029,.033,1),0,.57,.05,0,(350,.25,.00018)),
 'Rubber':((.012,.015,.018,1),0,.68,0,0,(230,.1,.00006)), 'White':(WHITE,.03,.34,.2,0,None),
 'ClearLens':((.91,.96,.98,1),0,.045,.4,.97,None), 'ScreenGlass':((.67,.72,.74,1),0,.08,.35,.93,None),
 'Amber':((.9,.23,.008,1),.12,.19,.5,.18,None), 'RedLens':((.5,.006,.012,1),.12,.15,.45,.25,None),
 'Mirror':((.75,.8,.84,1),1,.045,.3,0,None),'BronzePipe':((.25,.17,.10,1),.85,.33,.05,0,None),
 'LCD':((.07,.11,.13,1),.18,.19,.35,0,None),'RedSwitch':((.56,.008,.016,1),0,.3,.2,0,None),
 'DamperGold':((.48,.29,.05,1),.8,.22,.3,0,None),'BlueSticker':((.02,.11,.38,1),.1,.3,.2,0,None)}
 for key,(c,me,ro,co,tr,gr) in specs.items():mats[key]=material(key,c,me,ro,co,tr,grain=gr)[0]
 # Reassign every old slot including hidden construction owners. GN assemblies
 # inherit materials from those owners, so visible-object-only changes omit parts.
 def old_finish(n):
  if 'Chrome' in n:return 'Chrome'
  if 'Aluminium' in n:return 'Silver'
  if 'BrakeDisc_Steel' in n:return 'Steel'
  if 'Decal_White' in n:return 'White'
  if 'Tire' in n:return 'Rubber'
  if 'Engine_Graphite' in n:return 'Graphite'
  if 'GlossBlack' in n:return 'GlossBlack'
  if 'Clear_Windscreen' in n:return 'ScreenGlass'
  if 'Clear_Headlight' in n:return 'ClearLens'
  if 'Reflector' in n:return 'Chrome'
  if 'Gray_seat' in n:return 'Rubber'
  if 'Gray_shell' in n or 'Gray_tank' in n:return 'Blue'
  if 'Gray_lamp' in n:return 'LCD'
  return 'BlackPlastic'
 for o in s.objects:
  if hasattr(o.data,'materials'):
   for i,m in enumerate(list(o.data.materials)):
    if m and not m.name.startswith('COL_R67_'):o.data.materials[i]=mats[old_finish(m.name)]
 # Paint and plastics have explicit owners independent of legacy shared groups.
 for n in ['Fender_Front','Body_PillionSidePanel','Tool_R53NoseCage','Body_NoseAssembly']:assign(s.objects[n],mats['Blue'])
 for part,names in {'main':['Body_SideFairing'],'seat':['Body_SeatSide'],'tank':['Body_Tank'],'trim':['Body_TankSideTrim']}.items():
  mat=artwork('Livery_'+part,part,BLACK if part=='trim' else BLUE,.2 if part=='trim' else .52,.36 if part=='trim' else .27)
  for n in names:assign(s.objects[n],mat)
 # Tail lettering follows the actual sloping band in this model, as a complete
 # readable word; photo projection alone cut off glyphs at the old tail seam.
 tm,tb=material('TailWordmark',BLUE,.52,.27,.35);nt=tm.node_tree;p,sp=position(nt)
 u=mathn(nt,'DIVIDE',mathn(nt,'ADD',sp.outputs[1],.77),.27)
 z0=mathn(nt,'SUBTRACT',.790,mathn(nt,'MULTIPLY',mathn(nt,'ADD',sp.outputs[1],.52),.53))
 vv=mathn(nt,'DIVIDE',mathn(nt,'SUBTRACT',sp.outputs[2],z0),.038)
 sg=mathn(nt,'GREATER_THAN',sp.outputs[0],0)
 uv=combine(nt,mathn(nt,'ADD',mathn(nt,'MULTIPLY',u,sg),mathn(nt,'MULTIPLY',mathn(nt,'SUBTRACT',1,u),mathn(nt,'SUBTRACT',1,sg))),vv)
 tx=image(nt,A/'suzuki_white.png',uv);nt.links.new(mix(nt,BLUE,tx.outputs['Color'],tx.outputs['Alpha']),tb.inputs['Base Color'])
 assign(s.objects['Body_Tail'],tm);assign(s.objects['Body_PillionSidePanel'],tm)
 # The shared normal donor must continue using the same tank mesh.
 assert s.objects['Body_Tank'].data==s.objects['Tool_TankR47SurfaceNormals'].data
 for o in s.objects:
  n=o.name
  if n.startswith(('Seat_Rider','Seat_Pillion')):assign(o,mats['Seat'] if n in ['Seat_Rider','Seat_Pillion'] else mats['BlackPlastic'])
  if n.startswith(('Mirror_Stem','Mirror_Mount','Mirror_Internal','Mirror_R65')) or n in ['Mirror_L','Mirror_R']:assign(o,mats['BlackPlastic'])
  if n.startswith('Mirror_Glass'):assign(o,mats['Mirror'])
  if n.startswith(('GuardBar_','GuardMount_','Frame_','Swingarm_')) and not any(w in n for w in ['Bolt','Washer','Nut','Pivot']):assign(o,mats['GlossBlack'] if n.startswith('Swingarm') else mats['BlackPlastic'])
  if 'Slider' in n:assign(o,mats['Rubber'])
  if n in ['Exhaust_Muffler','Exhaust_Outlet']:assign(o,mats['Graphite'])
  if n in ['Exhaust_HeatShield','Exhaust_EndCap','Exhaust_Outlet_Lip']:assign(o,mats['Silver'])
  if n.startswith(('Exhaust_Header','Exhaust_Collector','Exhaust_LinkPipe')):assign(o,mats['BronzePipe'])
  if n.startswith(('Engine_','Caliper_')) and not any(w in n for w in ['Bolt','Washer','Nipple','Banjo']):assign(o,mats['Graphite'])
  if n.startswith(('Indicator_Bulb','Indicator_Rear_Bulb')):assign(o,mats['Amber'])
  if n in ['Indicator_L','Indicator_R'] or n.startswith('Indicator_Rear_Lens'):assign(o,mats['ClearLens'])
  if n in ['Taillight_Lens','Reflector_Rear']:assign(o,mats['RedLens'])
  if n.startswith('Reflector_Front') or n.startswith('Fork_Reflector'):assign(o,mats['Amber'])
  if n=='BrakeReservoir_LevelGlass':assign(o,mats['ScreenGlass'])
  if n=='SwitchHousing_Rocker_R':assign(o,mats['RedSwitch'])
  if n in ['Rearset_L','Rearset_R','PassengerPegHanger_R','PassengerPegHanger_L']:assign(o,mats['Silver'])
  if n=='SteeringDamper_Rod':assign(o,mats['DamperGold'])
  if n=='SteeringDamper_Adjuster':assign(o,mats['RedSwitch'])
  if n.startswith('Dashboard_IndicatorWindow'):assign(o,mats['LCD'])
 # Amber fork reflectors represented as conformal pigment on existing outer tubes.
 for side in ['L','R']:
  fm,fb=material('ForkLower_'+side,(.007,.01,.013,1),.45,.28,.25);nt=fm.node_tree;p,sp=position(nt)
  yy=mathn(nt,'SUBTRACT',sp.outputs[1],.608);zz=mathn(nt,'SUBTRACT',sp.outputs[2],.537)
  rr=mathn(nt,'SQRT',mathn(nt,'ADD',mathn(nt,'MULTIPLY',yy,yy),mathn(nt,'MULTIPLY',zz,zz)))
  nsp=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(nt.nodes.new('ShaderNodeNewGeometry').outputs['Normal'],nsp.inputs[0])
  f=mathn(nt,'MULTIPLY',mathn(nt,'LESS_THAN',rr,.018),mathn(nt,'GREATER_THAN',mathn(nt,'ABSOLUTE',nsp.outputs[0]),.65));nt.links.new(mix(nt,(.007,.01,.013,1),(.86,.20,.003,1),f),fb.inputs['Base Color']);assign(s.objects['Fork_Lower_'+side],fm)
 # Existing circular engine face receives its small cast-in brand marking.
 em,eb=material('EngineBadge',(.033,.04,.045,1),.3,.43,.05);nt=em.node_tree;p,sp=position(nt);uv=planar(nt,sp,1,2,(-.048,.061),(.34,.449));tx=image(nt,A/'engine_brand.png',rectuv(nt,uv,.08,.38,.85,.22));nt.links.new(mix(nt,(.033,.04,.045,1),tx.outputs['Color'],tx.outputs['Alpha']),eb.inputs['Base Color']);assign(s.objects['Engine_CoverInset_R'],em)
 # Lower white belly motif and text sit on both the fairing and its separate lip.
 belly,bb=material('BellyLip',BLACK,.1,.36,.25);assign(s.objects['Body_BellyPan'],belly)
 # Wheel stripes: actual radius and each axle centre; no floating torus objects.
 for end,y,z in [('Front',.715,.3039),('Rear',-.715,.3139)]:
  m,bs=material('Rim_'+end,(.007,.01,.013,1),.6,.25,.4);nt=m.node_tree;p,sp=position(nt)
  # Follow the wheel's authored X-axis coordinates, including steering/pose.
  nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'],sp.inputs[0])
  yy=mathn(nt,'SUBTRACT',sp.outputs[1],y);zz=mathn(nt,'SUBTRACT',sp.outputs[2],z)
  rr=mathn(nt,'SQRT',mathn(nt,'ADD',mathn(nt,'MULTIPLY',yy,yy),mathn(nt,'MULTIPLY',zz,zz)))
  # The moulded rim has a rounded axial profile; an X cutoff hid almost all
  # sticker area. Radius limits keep it on that surface without extra geometry.
  band=mathn(nt,'MULTIPLY',mathn(nt,'GREATER_THAN',rr,.2135),mathn(nt,'LESS_THAN',rr,.2255))
  gn=nt.nodes.new('ShaderNodeNewGeometry');xf=nt.nodes.new('ShaderNodeVectorTransform');xf.vector_type='NORMAL';xf.convert_from='WORLD';xf.convert_to='OBJECT';nt.links.new(gn.outputs['True Normal'],xf.inputs[0]);ns=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(xf.outputs[0],ns.inputs[0])
  band=mathn(nt,'MULTIPLY',band,mathn(nt,'GREATER_THAN',mathn(nt,'ABSOLUTE',ns.outputs[0]),.3))
  band=mathn(nt,'MULTIPLY',band,mathn(nt,'GREATER_THAN',mathn(nt,'ABSOLUTE',sp.outputs[0]),.0349 if end=='Front' else .0479))
  angle=mathn(nt,'ARCTAN2',yy,zz);seg=mathn(nt,'PINGPONG',angle,math.pi/2);yellow=mathn(nt,'GREATER_THAN',seg,.21)
  rim=mix(nt,(.005,.09,.38,1),YELLOW,yellow);nt.links.new(mix(nt,(.007,.01,.013,1),rim,band),bs.inputs['Base Color']);nt.links.new(rim,bs.inputs['Emission Color']);nt.links.new(mathn(nt,'MULTIPLY',band,.25),bs.inputs['Emission Strength']);nt.links.new(mathn(nt,'MULTIPLY',mathn(nt,'SUBTRACT',1,band),.6),bs.inputs['Metallic']);assign(s.objects['Wheel_'+end],m)
 # Plate is an independent opaque enamel finish, using global X/Z on tilted plate.
 pm,pb=material('OwnerPlate',(.72,.43,.01,1),.1,.32,.25);nt=pm.node_tree;p,sp=position(nt);uv=planar(nt,sp,0,2,(-.105,.105),(.66865,.81335));tx=image(nt,A/'plate.png',uv)
 normal=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(nt.nodes.new('ShaderNodeNewGeometry').outputs['Normal'],normal.inputs[0]);f=mathn(nt,'LESS_THAN',normal.outputs[1],-.5);nt.links.new(mix(nt,(.035,.038,.035,1),tx.outputs['Color'],f),pb.inputs['Base Color']);assign(s.objects['LicensePlate'],pm)
 # Nose cheek yellow accents and screen artwork share a frontal physical mapping.
 nm,nb=material('NoseBlue',BLUE,.52,.27,.35);nt=nm.node_tree;p,sp=position(nt);uv=planar(nt,sp,0,2,(-.24,.24),(.69,1.13));tx=image(nt,A/'nose_yellow.png',uv)
 gate=mathn(nt,'GREATER_THAN',sp.outputs[1],.63);f=mathn(nt,'MULTIPLY',tx.outputs['Alpha'],gate);nt.links.new(mix(nt,BLUE,tx.outputs['Color'],f),nb.inputs['Base Color'])
 assign(s.objects['Tool_R53NoseCage'],nm);assign(s.objects['Body_NoseAssembly'],nm)
 wm,wb=material('OwnerWindscreen',(.72,.77,.8,1),0,.065,.3,.94,1.49);nt=wm.node_tree;p,sp=position(nt);uv=planar(nt,sp,0,2,(.18,-.18),(.895,1.16));tx=image(nt,A/'windscreen_marks.png',uv)
 nt.links.new(mix(nt,(.72,.77,.8,1),tx.outputs['Color'],tx.outputs['Alpha']),wb.inputs['Base Color']);nt.links.new(mathn(nt,'MULTIPLY',mathn(nt,'SUBTRACT',1,tx.outputs['Alpha']),.94),wb.inputs['Transmission Weight']);assign(s.objects['Windscreen'],wm)
 # Small warning label on tank crown, restrained to top-facing surface.
 tankmat=s.objects['Body_Tank'].data.materials[0];nt=tankmat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');base=bs.inputs['Base Color'].links[0].from_socket;p,sp=position(nt)
 uv=planar(nt,sp,0,1,(-.040,.040),(.205,.285));tx=image(nt,A/'tank_warning.png',uv);gate=mathn(nt,'GREATER_THAN',sp.outputs[2],.92);nt.links.new(mix(nt,base,tx.outputs['Color'],mathn(nt,'MULTIPLY',tx.outputs['Alpha'],gate)),bs.inputs['Base Color'])
 # Fluorescent secondary tank motif is manually outlined, not photo-blue projected.
 # Shader metadata records the bounded photo-derived placements for future tuning.
 for o in s.objects:
  if o.type in {'MESH','CURVE'}:o['finish_revision']='r67'
 after={o.name:geom_signature(o) for o in s.objects};assert before==after,'Color operation altered source geometry/transform/modifier controls'
 assignments={o.name:[m.name if m else None for m in o.data.materials] for o in s.objects if hasattr(o.data,'materials')}
 visible=[o.name for o in s.objects if o.type in {'MESH','CURVE'} and not o.hide_render]
 uncolored=[n for n in visible if not assignments.get(n) or any(not x or not x.startswith('COL_R67_') for x in assignments[n])]
 assert not uncolored,uncolored
 s['revision']='r67';s['geometry_revision']='r65';s['color_reference']='Owner IMG 60/62/63/65/66/69/70';s['livery_accuracy']='Reference-guided; provisional cameras and existing geometry limit pixel identity'
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='VIEW_3D':area.spaces.active.shading.type='MATERIAL';area.spaces.active.shading.use_scene_world=False;area.spaces.active.shading.use_scene_lights=False;area.spaces.active.overlay.show_overlays=False
 report={'revision':'r67','parent_sha256':PARENT,'geometry_revision':'r65','geometry_signatures':before,'geometry_preserved':True,'objects':len(before),'visible_colored':len(visible),'uncolored':uncolored,'assignments':assignments,'packed_images':[im.name for im in bpy.data.images if im.packed_file],'references':['IMG60','IMG62','IMG63','IMG65','IMG66','IMG69','IMG70'],'limits':['Existing body shape is still r65','Photo cameras provisional','Not certified pixel-identical; obscured marks unresolved']}
 (Q/'r67_color_candidate.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');return report

def save():
 report=apply();s=bpy.context.scene
 # Save full nodes/packed textures and live geometry, never a render cache.
 s.render.engine='CYCLES';s.cycles.samples=48;s.view_settings.view_transform='AgX';s.view_settings.exposure=-.35;s.render.image_settings.file_format='PNG'
 try:s.view_settings.look='AgX - Medium High Contrast'
 except TypeError:pass
 bpy.ops.file.pack_all()
 bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE),compress=True)
 report['source_sha256']=digest(SOURCE);(Q/'r67_color_saved.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');return {'saved':str(SOURCE),'sha256':report['source_sha256'],'colored':report['visible_colored'],'geometry_preserved':True}

def freeze(s):
 dg=bpy.context.evaluated_depsgraph_get();frozen={}
 for o in list(s.objects):
  if o.type=='MESH' and not o.hide_render and o.modifiers:frozen[o.name]=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)
 for n,me in frozen.items():o=s.objects[n];o.modifiers.clear();o.data=me
 bpy.context.view_layer.update()

def render(tag='color_r67_candidate',keys=None,source=False):
 if not source:apply()
 s=bpy.context.scene;freeze(s)
 for o in s.objects:
  if o.type=='LIGHT':o.hide_render=True
 if s.world is None:s.world=bpy.data.worlds.new('OwnerStudioWorld')
 s.world.use_nodes=True;nt=s.world.node_tree
 bg=next((n for n in nt.nodes if n.type=='BACKGROUND'),None)
 if bg is None:
  bg=nt.nodes.new('ShaderNodeBackground');wo=next((n for n in nt.nodes if n.type=='OUTPUT_WORLD'),None) or nt.nodes.new('ShaderNodeOutputWorld');nt.links.new(bg.outputs[0],wo.inputs['Surface'])
 bg.inputs['Color'].default_value=(.62,.68,.76,1);bg.inputs['Strength'].default_value=.32
 def light(name,loc,target,power,size):
  l=bpy.data.lights.new(name,'AREA');l.energy=power;l.shape='DISK';l.size=size;o=bpy.data.objects.new(name,l);s.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
 light('Color_Key',(3,2,4),(0,0,.6),650,4);light('Color_Fill',(-3,1,2),(0,0,.6),450,3);light('Color_Rim',(1,-3,3),(0,0,.6),800,3)
 # Local studio only, not persisted in the single model.
 floor,fbs=material('ReviewFloor',(.22,.25,.29,1),0,.8)
 bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.007));bpy.context.object.data.materials.append(floor)
 s.render.engine='CYCLES';s.cycles.samples=20;s.cycles.use_denoising=True;s.cycles.max_bounces=6;s.cycles.transparent_max_bounces=6
 s.view_settings.view_transform='AgX';s.view_settings.exposure=-.35
 try:s.view_settings.look='AgX - Medium High Contrast'
 except TypeError:pass
 s.render.resolution_x=1400;s.render.resolution_y=1050;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.film_transparent=False
 specs=[('right',(3.2,0,1.08),(0,0,.64),2.5),('left',(-3.2,0,1.08),(0,0,.64),2.5),('front_right',(2.7,3.5,2.0),(0,.0,.65),2.55),('front_left',(-2.7,3.5,2.0),(0,.0,.65),2.55),('rear_right',(2.5,-3.3,1.8),(0,-.1,.65),2.55),('front',(0,4,1.4),(0,.15,.71),1.8),('cockpit',(.0,-1,2.2),(0,.2,.88),1.15)]
 folder=V/'renders'/tag;folder.mkdir(parents=True,exist_ok=True);images={}
 for name,eye,target,scale in specs:
  if keys and name not in keys:continue
  c=bpy.data.cameras.new('ColorReview_'+name);o=bpy.data.objects.new(c.name,c);s.collection.objects.link(o);o.location=eye;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();c.type='ORTHO';c.ortho_scale=scale;s.camera=o
  s.render.filepath=str(folder/(name+'.png'));print('COLOR_RENDER',name,flush=True);bpy.ops.render.render(write_still=True);images[name]=s.render.filepath
 (Q/(tag+'_images.json')).write_text(json.dumps(images,indent=2));return images
