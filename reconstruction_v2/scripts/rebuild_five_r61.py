"""Reference-led mirrors, stock-style carrier, tail profile, fender and fairing.

Only fresh r60 is accepted. Coordinates are construction estimates in mm.
"""
import bpy,bmesh,json,math
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from integrate_r47 import signature as mesh_signature
import hashlib

def signature(o):
 base=mesh_signature(o)
 if o.type!='CURVE':return base
 payload=[base,o.data.bevel_depth,o.data.resolution_u,[(sp.type,sp.use_cyclic_u,[[list(q.co),list(q.handle_left),list(q.handle_right),q.radius,q.tilt] for q in sp.bezier_points] if sp.type=='BEZIER' else [[list(q.co),q.radius,q.tilt] for q in sp.points]) for sp in o.data.splines]]
 return hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()
from rebuild_owner_structure import init,box_basis
from rebuild_owner_shapes import rounded_path
V=Path(__file__).resolve().parents[1]
CHANGED=[]

def ease(x):
 x=max(0,min(1,x));return x*x*(3-2*x)

def interp(path,t):
 if t<=path[0][0]:return Vector(path[0][1:])
 if t>=path[-1][0]:return Vector(path[-1][1:])
 for a,b in zip(path,path[1:]):
  if a[0]<=t<=b[0]:return Vector(a[1:]).lerp(Vector(b[1:]),(t-a[0])/(b[0]-a[0]))

def replace(s,name,verts,faces,mat=None,bevel=0,smooth=True):
 o=s.objects.get(name);col=next(iter(o.users_collection)) if o else next(c for c in s.collection.children if c.name.startswith('Collection_Details'))
 if mat is None:mat=o.data.materials[0]
 if o and o.type!='MESH':bpy.data.objects.remove(o,do_unlink=True);o=None
 me=bpy.data.meshes.new(name+'_R61');me.from_pydata([[c*.001 for c in p] for p in verts],[],faces);me.update()
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
 me.materials.append(mat)
 for f in me.polygons:f.use_smooth=smooth
 if o:o.data=me;o.modifiers.clear();o.matrix_world=Matrix.Identity(4)
 else:o=bpy.data.objects.new(name,me);col.objects.link(o)
 if bevel:
  m=o.modifiers.new('R61_MouldedEdge','BEVEL');m.width=bevel*.001;m.segments=3
 o['revision']='r61';CHANGED.append(name);return o

def loft(s,name,rings,mat=None,bevel=0):
 n=len(rings[0]);faces=[tuple(reversed(range(n)))]+[(j*n+k,j*n+(k+1)%n,(j+1)*n+(k+1)%n,(j+1)*n+k) for j in range(len(rings)-1) for k in range(n)]+[tuple(range((len(rings)-1)*n,len(rings)*n))]
 return replace(s,name,sum(rings,[]),faces,mat,bevel)

def rod(s,name,a,b,r,mat,n=32):
 a,b=Vector(a),Vector(b);axis=(b-a).normalized();u=axis.cross(Vector((0,0,1)))
 if u.length<.1:u=axis.cross(Vector((0,1,0)))
 u.normalize();v=axis.cross(u)
 return loft(s,name,[[list(p+r*(u*math.cos(k*math.tau/n)+v*math.sin(k*math.tau/n))) for k in range(n)] for p in [a,b]],mat,.35)

def box(s,name,c,u,v,n,w,h,d,mat,bev=1):
 c,u,v,n=map(Vector,[c,u,v,n]);return loft(s,name,[[list(c+u*x+v*z+n*t) for x,z in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]] for t in [-d/2,d/2]],mat,bev)

def mirrors(s,b):
 tree=BVHTree.FromObject(s.objects['Body_NoseAssembly'],bpy.context.evaluated_depsgraph_get());reports=[]
 for side,lab in [(-1,'L'),(1,'R')]:
  normal=Vector((side*.13,-.98,.14)).normalized();u=Vector((side*.95,.13,.285));u=(u-normal*u.dot(normal)).normalized();v=u.cross(normal).normalized()
  if v.z<0:v=-v
  c=Vector((side*357,606,1113));outline=rounded_path([(-77,0,-29),(-69,0,13),(-29,0,36),(73,0,51),(75,0,1),(54,0,-38),(-22,0,-44)],7)
  def contour(scale,depth):return [list(c+u*p.x*scale+v*p.z*scale+normal*depth) for p in outline]
  shell=loft(s,'Mirror_'+lab,[contour(.96,0),contour(1, -3),contour(.97,-17),contour(.74,-26)],b.M['black'],1.1)
  glass=loft(s,'Mirror_Glass_'+lab,[contour(.93,.6),contour(.93,-1.2)],b.M['silver'],.35)
  target=Vector((side*130,662,987));p,n,j,d=tree.find_nearest(target*.001);root=p*1000
  end=c-u*63-v*14-normal*12
  path=[root,root+Vector((side*16,-1,16)),root.lerp(end,.48)+Vector((0,-4,8)),end]
  rings=[]
  for i,p in enumerate(path):
   axis=(path[min(i+1,len(path)-1)]-path[max(0,i-1)]).normalized();a=axis.cross(Vector((0,1,0))).normalized();z=axis.cross(a)
   rr=[(13,9),(11,7),(7.5,5.4),(6.5,5.5)][i]
   rings.append([list(p+a*rr[0]*math.cos(k*math.tau/12)+z*rr[1]*math.sin(k*math.tau/12)) for k in range(12)])
  loft(s,'Mirror_Stem_'+lab,rings,b.M['black'],1)
  rod(s,'Mirror_InternalBallSeat_'+lab,end,c-u*47-v*9-normal*13,7,b.M['black'])
  tangent=Vector((side,0,0));tangent=(tangent-n*tangent.dot(n)).normalized();vertical=n.cross(tangent).normalized()
  box(s,'Mirror_MountBase_'+lab,root-n*1.5,tangent,vertical,n,35,26,9,b.M['black'],1.3)
  reports.append({'side':lab,'root_mm':list(root),'glass_center_mm':list(c),'normal':list(normal)})
 return reports

def tail(s):
 names=['Body_Tail','Body_PillionBase','Body_PillionSidePanel','Seat_Pillion','Seat_Pillion_Pan','Seat_Pillion_FrontSeam','Tool_PillionClearance','Taillight_Housing','Taillight_Lens','Tool_TaillightAperture','Tool_TailFrameClearance_L','Tool_TailFrameClearance_R','Frame_SeatRail_L','Frame_SeatRail_R','Frame_Subframe_L','Frame_Subframe_R']
 def deform(p,seat=False):
  p=p.copy();d=max(0,-p.y-490);p.y+=d*.10;p.z-=d*.014
  if seat:
   w=1-ease((-p.y-495)/310)
   p.y-=35*w;p.z-=30*w
   # Remove the excessive middle cushion crown without raising the tail tip.
   p.z-=10*math.exp(-((p.y+700)/105)**2)
  return p
 done=set();records={}
 for name in names:
  o=s.objects.get(name)
  if not o:continue
  seat=name.startswith(('Seat_Pillion','Tool_PillionClearance'))
  if o.data.as_pointer() not in done:
   done.add(o.data.as_pointer());inv=o.matrix_world.inverted()
   if o.type=='MESH':
    for q in o.data.vertices:q.co=inv@(deform(o.matrix_world@q.co*1000,seat)*.001)
    o.data.update()
   elif o.type=='CURVE':
    for sp in o.data.splines:
     if sp.type=='BEZIER':
      for q in sp.bezier_points:
       for a in ['co','handle_left','handle_right']:setattr(q,a,inv@(deform(o.matrix_world@getattr(q,a)*1000,seat)*.001))
     else:
      for q in sp.points:q.co=tuple(inv@(deform(o.matrix_world@Vector(q.co[:3])*1000,seat)*.001))+(q.co[3],)
  o['revision']='r61';CHANGED.append(name);records[name]='seat profile' if seat else 'shortened tail profile'
 # The independent side/base lips follow the altered cushion along their upper
 # band; their lower join continues to use the live tail clearance.
 for name in ['Body_PillionSidePanel','Body_PillionBase']:
  o=s.objects[name]
  for q in o.data.vertices:
   p=q.co*1000;w=ease((p.z-840)/85)*(1-ease((-p.y-495)/310));p.y-=35*w;p.z-=30*w;q.co=p*.001
  o.data.update()
 bpy.context.view_layer.update();return records

def carrier(s,b):
 # The new owner instruction prioritises reference stock-style hardware over
 # the previously requested short owner-specific carrier.
 mat=b.M['black'];metal=b.M['steel'];glass=b.M['glass']
 for o in list(s.objects):
  if o.name.startswith(('LicensePlate','Reflector_Rear')):
   CHANGED.append(o.name);bpy.data.objects.remove(o,do_unlink=True)
 normal=Vector((0,-math.cos(math.radians(21)),math.sin(math.radians(21))));up=Vector((0,normal.z,-normal.y));u=Vector((1,0,0));c=Vector((0,-1083,755))
 box(s,'LicensePlate',c,u,up,normal,224,176,3,b.M['silver'],.7)
 rows=[(-821,929,41),(-866,919,43),(-925,908,49),(-970,901,57),(-1019,886,58),(-1045,848,65),(-1055,828,68)]
 rings=[[[x,y+dy,z+dz] for x,dy,dz in [(-w,0,0),(-w+7,10,-20),(0,13,-33),(w-7,10,-20),(w,0,0),(w,-5,5),(0,-7,7),(-w,-5,5)]] for y,z,w in rows]
 loft(s,'LicensePlate_Carrier',rings,mat,1.6)
 top=c+up*68-normal*4;box(s,'LicensePlate_Crossmember',top,u,up,normal,190,24,12,mat,1.5)
 for side,lab in [(-1,'L'),(1,'R')]:
  box(s,'LicensePlate_RootEar_'+lab,(side*34,-822,933),(1,0,0),(0,1,0),(0,0,1),30,43,9,mat,1.6)
  rod(s,'LicensePlate_RootBolt_'+lab,(side*34,-822,927),(side*34,-822,947),4,metal)
  for k,z in enumerate([68,-66]):
   p=c+u*side*91+up*z;rod(s,'LicensePlate_Bolt_'+lab+'_'+str(k),p-normal*6,p+normal*5,3.5,metal,24)
 box(s,'LicensePlate_LampHousing',(0,-1027,893),(1,0,0),up,normal,88,29,38,mat,4)
 box(s,'LicensePlate_LampLens',(0,-1042,881),(1,0,0),up,normal,68,12,3,glass,1)
 # Reflector and its web meet the lower plate support.
 r=c-up*104-normal*1
 box(s,'LicensePlate_ReflectorBridge',c-up*88-normal*5,u,up,normal,53,52,7,mat,1)
 box(s,'Reflector_Rear_Housing',r,u,up,normal,78,25,10,mat,2)
 box(s,'Reflector_Rear',r+normal*6,u,up,normal,68,17,3,glass,1)
 # Move the complete existing lamps together and extend their cross bridge to
 # the moulded carrier; lenses retain their seated overlap from r51.
 delta=Vector((0,-30,30))*.001
 for o in s.objects:
  if o.name.startswith('Indicator_Rear'):
   o.location+=delta;o['revision']='r61';CHANGED.append(o.name)
 rod(s,'LicensePlate_IndicatorBridge',(-93,-973,914),(93,-973,914),10,mat)
 return {'plate_center_mm':list(c),'plate_size_mm':[224,176],'plate_tilt_deg':21,'carrier_stations':rows}

def fender(s,b):
 o=s.objects['Fender_Front'];assert len(o.data.vertices)==143
 for i,q in enumerate(o.data.vertices):
  p=q.co*1000;r,c=divmod(i,11);u=c/10
  if p.y>770:p.y=770+(p.y-770)*.82
  if r>=10:
   scale=1+[0,0,0,0,0,0,0,0,0,0,.08,.22,.45][r];p.x*=scale
   p.y-=12*(u**2)*ease((r-9)/3);p.z+=3*ease((r-9)/3)
  # Keep the axle-side mount at z527 while shortening the excessive low skirt.
  p.z+=26*math.exp(-((p.y-640)/63)**2)*ease((u-.68)/.32)
  q.co=p*.001
 o.data.update();o['revision']='r61';CHANGED.append(o.name)
 bpy.context.view_layer.update();tree=BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get())
 for side,lab in [(-1,'L'),(1,'R')]:
  bolt=Vector((side*84,617,527));p,n,idx,dist=tree.find_nearest(bolt*.001)
  rod(s,'Fender_Front_MountSeat_'+lab,p*1000-n*2,bolt,5,b.M['black'])
 return {'front_length_scale':.82,'tip_width_scale':1.45,'side_skirt_lift_max_mm':26}

def fairing(s):
 o=s.objects['Body_SideFairing'];me=o.data;assert len(me.vertices)==3969
 us=[v.value for v in me.attributes['r58_u'].data];vs=[v.value for v in me.attributes['r58_v'].data]
 points=[q.co.copy()*1000 for q in me.vertices]
 top=sorted([(us[i],*p) for i,p in enumerate(points) if abs(vs[i])<1e-6],key=lambda a:a[0])
 bottom=sorted([(us[i],*p) for i,p in enumerate(points) if abs(vs[i]-1)<1e-6],key=lambda a:a[0])
 newtop=[(0,176,-100,650),(1,205,86,690),(2,216,218,748),(3,*interp(top,3))]
 newbottom=[(0,153,-125,247),(1,160,36,227),(2,160,171,216),(3,154,282,219),(4,*interp(bottom,4))]
 for i,p in enumerate(points):
  u,t=us[i],vs[i];oldtop=interp(top,u);oldbottom=interp(bottom,u)
  targettop=interp(newtop,u) if u<3 else oldtop
  targetbottom=interp(newbottom,u) if u<4 else oldbottom
  q=p+(targettop-oldtop)*(1-t)+(targetbottom-oldbottom)*t
  # Continuous rear engine opening: broad at top and base, tucked forward at
  # the engine cover, instead of the old hanging triangular blade.
  q.y+=172*(math.sin(math.pi*t)**2)*(1-ease(u/3))
  q.x+=(7*math.sin(math.pi*t)+8*math.exp(-((t-.34)/.20)**2))*math.exp(-((u-3)/3)**2)
  me.vertices[i].co=q*.001
 me.update();o['revision']='r61';CHANGED.append(o.name)
 # A real radiator-side aperture, with thickness provided by the shell Boolean.
 pts=[Vector((0,420+63*math.sin(i*math.tau/48)+.18*(120*math.cos(i*math.tau/48)),522+120*math.cos(i*math.tau/48))) for i in range(48)]
 tool=loft(s,'Tool_R61FairingVent',[[[x,p.y,p.z] for p in pts] for x in [-330,330]],s.objects['Body_TankSideTrim'].data.materials[0])
 tool.hide_render=True;tool.hide_set(True);tool.display_type='WIRE';tool['export_exclude']=True
 m=o.modifiers.new('R61_RadiatorSideAperture','BOOLEAN');m.object=tool;m.operation='DIFFERENCE';m.solver='EXACT'
 bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_move_to_index(modifier=m.name,index=6)
 # Replace the overly deep, irregular upper trim lip by a narrow continuous
 # return, while keeping the tank-fitted upper rail and all live tool IDs.
 trim=s.objects['Body_TankSideTrim'];tm=trim.data
 u=[v.value for v in tm.attributes['r59_u'].data];v=[x.value for x in tm.attributes['r59_v'].data]
 for i,p in enumerate(tm.vertices):
  q=p.co*1000;weight=ease((v[i]-.16)/.84)
  amount=interp([(0,14,0),(1,25,0),(2,35,0),(3,42,0),(4,48,0),(5,48,0),(6,15,0),(7,0,0)],u[i])[0]
  q.z+=amount*weight;q.x-=12*weight*math.exp(-((u[i]-4)/2)**2);p.co=q*.001
 tm.update();trim['revision']='r61';CHANGED.append(trim.name)
 # Align the upper part of the rear triangular cover with the seat-side strip.
 mid=s.objects['Body_MidSideCover']
 for i,p in enumerate(mid.data.vertices):
  q=p.co*1000;w=ease((q.z-570)/125);rear=ease((i%7)/6)*ease((q.z-570)/100);q.z+=38*w+20*rear;q.y-=8*w+110*rear;p.co=q*.001
 mid.data.update();mid['revision']='r61';CHANGED.append(mid.name)
 bpy.context.view_layer.update()
 from rebuild_shell_r49 import section_lines,outer_low,offset_tool
 lines=section_lines(trim);seatpanel=s.objects['Body_SeatSide']
 for row in range(15,21):
  yy=seatpanel.data.vertices[row*11].co.y*1000
  target=outer_low(lines,yy)+Vector((-1.8,0,-.8))
  old=seatpanel.data.vertices[row*11].co*1000;delta=target-old
  for col in range(11):
   weight=(1-col/10)**1.3
   seatpanel.data.vertices[row*11+col].co+=delta*.001*weight
 seatpanel.data.update();CHANGED.append(seatpanel.name)
 bpy.context.view_layer.update()
 tool=offset_tool(s,'Tool_R61SeatSideJoint',seatpanel,.001);CHANGED.append(tool.name)
 m=mid.modifiers.new('R61_SeatSideFit','BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=tool
 volume_finish(mid,.00065);retain_main_pair(mid)
 from rebuild_owner_structure import init
 black=init(s).M['black']
 for side,lab in [(-1,'L'),(1,'R')]:
  yz=[(-110,784),(-8,801),(75,782),(177,750),(178,690),(43,678),(-110,720)]
  inner=loft(s,'Body_SideIntakeInner_'+lab,[[[side*x,y,z] for y,z in yz] for x in [112,115]],black)
  for name in ['Tool_R47TankTrimClearance','Tool_R49TrimJoint','Tool_R61SeatSideJoint']:
   m=inner.modifiers.new('R61_InsetPanelFit','BOOLEAN');m.object=s.objects[name];m.solver='EXACT';m.operation='DIFFERENCE'
  volume_finish(inner,.00065)
 return {'rear_top_mm':newtop,'rear_bottom_mm':newbottom,'vent_outline_mm':[[p.y,p.z] for p in pts],'construction_not_measured':True}

def volume_finish(o,size):
 m=o.modifiers.new('R61_ContinuousJointVolume','REMESH');m.mode='VOXEL';m.voxel_size=size;m.use_smooth_shade=True
 m=o.modifiers.new('R61_JointRelax','SMOOTH');m.factor=.10;m.iterations=2

def retain_main_pair(o):
 ng=bpy.data.node_groups.new('R61_PrimaryPanels','GeometryNodeTree');ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
 inp=ng.nodes.new('NodeGroupInput');out=ng.nodes.new('NodeGroupOutput');isl=ng.nodes.new('GeometryNodeInputMeshIsland');acc=ng.nodes.new('GeometryNodeAccumulateField');acc.data_type='INT';acc.domain='POINT';acc.inputs['Value'].default_value=1
 stat=ng.nodes.new('GeometryNodeAttributeStatistic');stat.data_type='FLOAT';stat.domain='POINT'
 mul=ng.nodes.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=.48
 cmp=ng.nodes.new('FunctionNodeCompare');cmp.data_type='FLOAT';cmp.operation='LESS_THAN';dele=ng.nodes.new('GeometryNodeDeleteGeometry');dele.domain='POINT'
 for a,b in [(isl.outputs['Island Index'],acc.inputs['Group ID']),(inp.outputs['Geometry'],stat.inputs['Geometry']),(acc.outputs['Total'],stat.inputs['Attribute']),(stat.outputs['Max'],mul.inputs[0]),(mul.outputs[0],cmp.inputs['B']),(acc.outputs['Total'],cmp.inputs['A']),(cmp.outputs['Result'],dele.inputs['Selection']),(inp.outputs['Geometry'],dele.inputs['Geometry']),(dele.outputs['Geometry'],out.inputs['Geometry'])]:ng.links.new(a,b)
 m=o.modifiers.new('R61_RetainPrincipalSidePanels','NODES');m.node_group=ng

def finish_tail(s):
 b=init(s);rings=[]
 for y,w,z in [(-488,113,810),(-510,116,837),(-543,84,874)]:
  upper=[[-w,y,z+5],[0,y,z],[w,y,z+5]]
  lower=[[w,y,z+2],[0,y,z-3],[-w,y,z+2]]
  rings.append(upper+lower)
 base=loft(s,'Body_PillionBase',rings,b.M['black'],.55)
 from rebuild_shell_r49 import offset_tool
 seatfit=offset_tool(s,'Tool_R61PillionSeatJoint',s.objects['Seat_Pillion'],.0008);CHANGED.append(seatfit.name)
 for name in ['Tool_SeatClearance','Tool_R49TailJoint','Tool_R61PillionSeatJoint']:
  m=base.modifiers.new('R61_SeatRiserFit','BOOLEAN');m.object=s.objects[name];m.solver='EXACT';m.operation='DIFFERENCE'
 volume_finish(base,.00065);retain_main_pair(base)
 volume_finish(s.objects['Body_Tail'],.00065);retain_main_pair(s.objects['Body_Tail'])
 # Keep the two main exterior cheek panels; disconnected cut-off strips and
 # numerical chips from the altered tail intersection are not extra panels.
 o=s.objects['Body_PillionSidePanel'];o.modifiers['R50_AdjacentPanelFit'].solver='EXACT'
 retain_main_pair(o)
 bpy.context.view_layer.update()


def apply(s):
 assert s.get('revision')=='r60','Fresh committed r60 required';CHANGED.clear()
 all_before={o.name:signature(o) for o in s.objects};b=init(s)
 report={'mirrors':mirrors(s,b),'tail':tail(s),'carrier':carrier(s,b),'fender':fender(s,b),'fairing':fairing(s)}
 finish_tail(s)
 changed=sorted(set(CHANGED));protected={n:h for n,h in all_before.items() if n not in changed}
 for n,h in protected.items():assert signature(s.objects[n])==h,n
 report.update(changed=[n for n in changed if n in s.objects],removed=[n for n in changed if n not in s.objects],protected_count=len(protected),protected_signatures=protected,acceptance='NOT_PASSED; local reference-derived candidate, no dimensional certification')
 return report

def export(s,folder):
 folder.mkdir(parents=True,exist_ok=True)
 for n in sorted(set(CHANGED)):
  if n not in s.objects:continue
  o=s.objects[n];d={'name':n,'revision':'r61','type':o.type,'matrix_world':[list(r) for r in o.matrix_world]}
  if o.type=='MESH':
   me=o.data;a=me.attributes.get('crease_edge');d.update(vertices_mm=[[c*1000 for c in v.co] for v in me.vertices],faces=[list(p.vertices) for p in me.polygons],creases=[v.value for v in a.data] if a else None,materials=[m.name for m in me.materials])
  elif o.type=='CURVE':
   d['bevel_depth']=o.data.bevel_depth;d['resolution_u']=o.data.resolution_u
   d['splines']=[{'type':sp.type,'cyclic':sp.use_cyclic_u,'points':[{'co':list(p.co),'radius':p.radius,'tilt':p.tilt,**({'handle_left':list(p.handle_left),'handle_right':list(p.handle_right)} if sp.type=='BEZIER' else {})} for p in (sp.bezier_points if sp.type=='BEZIER' else sp.points)]} for sp in o.data.splines]
  (folder/(n+'_r61.json')).write_text(json.dumps(d,indent=2))
