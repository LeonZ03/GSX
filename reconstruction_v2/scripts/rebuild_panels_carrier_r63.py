"""Restore actual panel boundaries and a tail-mounted moulded plate carrier.
Fresh r62 only. All construction coordinates are millimetres, not measurements.
"""
import bpy,bmesh,json,math,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from repair_panels_r62 import signature
from rebuild_five_r61 import replace,loft,box,rod,ease,interp
from rebuild_owner_structure import init
V=Path(__file__).resolve().parents[1]
CHANGED=set()

def body(s):
 o=s.objects['Body_SideFairing'];me=o.data
 us=[p.value for p in me.attributes['r58_u'].data];vs=[p.value for p in me.attributes['r58_v'].data]
 original=[p.co.copy()*1000 for p in me.vertices]
 top=sorted([(us[i],*p) for i,p in enumerate(original) if abs(vs[i])<1e-6])
 rear=sorted([(vs[i],*p) for i,p in enumerate(original) if abs(us[i])<1e-6])
 bottom=sorted([(us[i],*p) for i,p in enumerate(original) if abs(vs[i]-1)<1e-6])
 forward=sorted([(vs[i],*p) for i,p in enumerate(original) if abs(us[i]-4)<1e-6])
 mid=s.objects['Body_MidSideCover']
 edge=sorted([(mid.data.vertices[r*25].co.z*1000,*list(mid.data.vertices[r*25].co*1000)[:2]) for r in range(8)])
 targettop=[(0,173.5,-17,696.5),(1,193,86,720),(2,*interp(top,2)),(3,*interp(top,3))]
 # The reference exposes the engine's round side covers, not the rectangular
 # cylinder casting above them. Derive the lower cutback from those covers.
 dg=bpy.context.evaluated_depsgraph_get();case_lines=[]
 for name in ['Engine_AlternatorCover','Engine_ClutchCover','Engine_SprocketCover']:
  ev=s.objects[name].evaluated_get(dg);cm=ev.to_mesh();cv=[ev.matrix_world@p.co*1000 for p in cm.vertices]
  case_lines.extend((cv[e.vertices[0]],cv[e.vertices[1]]) for e in cm.edges);ev.to_mesh_clear()
 def case_front(z):
  values=[]
  for zz in [z-9,z,z+9]:
   for a,b in case_lines:
    if (a.z-zz)*(b.z-zz)<=0 and abs(b.z-a.z)>1e-6:
     values.append(a.y+(b.y-a.y)*(zz-a.z)/(b.z-a.z))
  return max(values)+13 if values else None
 # A fair C-shaped envelope around the cover, with smooth tangent changes.
 # The individual casting vertices must not emboss rectangular steps into it.
 outline=[(247,-125),(252,-90),(267,70),(282,158),(310,213),(350,244),(390,252),(430,237),(460,212),(475,175),(486,110),(490,-25),(500,-78),(515,-74),(535,-72)]
 def fair_curve(z):
  if z<=outline[0][0]:return outline[0][1]
  if z>=outline[-1][0]:return outline[-1][1]
  ds=[(b[1]-a[1])/(b[0]-a[0]) for a,b in zip(outline,outline[1:])]
  slopes=[ds[0]]+[2*a*b/(a+b) if a*b>0 else 0 for a,b in zip(ds,ds[1:])]+[ds[-1]]
  for i,(a,b) in enumerate(zip(outline,outline[1:])):
   if a[0]<=z<=b[0]:
    h=b[0]-a[0];t=(z-a[0])/h
    return (2*t**3-3*t*t+1)*a[1]+(t**3-2*t*t+t)*h*slopes[i]+(-2*t**3+3*t*t)*b[1]+(t**3-t*t)*h*slopes[i+1]
 def loft_x(u,t):
  tx=interp(targettop,u).x if u<3 else interp(top,u).x
  return tx*(1-t)+interp(bottom,u).x*t+9*math.sin(math.pi*t)
 rear_targets={}
 for t in sorted(set(round(t,6) for t in vs)):
  r=interp(rear,t)+(interp(targettop,0)-interp(top,0))*(1-t)**1.25
  x,y=interp(edge,r.z);target=r.lerp(Vector((max(149,x+1),y+2.5,r.z)),ease((r.z-450)/55))
  if r.z<535:
   w=1-ease((r.z-520)/15);target.y=target.y*(1-w)+fair_curve(r.z)*w
  if r.z>=500:target.y=max(target.y,y+2.5)
  cf=case_front(r.z)
  if cf is not None:assert target.y>cf-1.0,(r.z,target.y,cf)
  rear_targets[t]=(r,target)
 for i,p in enumerate(original):
  u,t=us[i],vs[i]
  if u>4:continue
  q=p+(interp(targettop,u)-interp(top,u))*(1-t)**1.25 if u<3 else p.copy()
  r,target=rear_targets[round(t,6)];front=interp(forward,t)
  # Rescale each transverse strip rather than pushing points into each other.
  ratio=(front.y-target.y)/(front.y-r.y)
  assert ratio>.05,(t,ratio)
  q.y=target.y+(q.y-r.y)*ratio
  a=ease(u/4)
  q.x=loft_x(u,t)+(target.x-loft_x(0,t))*(1-a)+(front.x-loft_x(4,t))*a
  me.vertices[i].co=q*.001
 me.update();m=o.modifiers.get('R61_RadiatorSideAperture')
 assert m and m.object.name=='Tool_R61FairingVent';o.modifiers.remove(m);CHANGED.add(o.name)
 # This is a manufactured meeting edge. The existing live 1 mm offset tool
 # cuts only the overlapping lower tip of the seat-side strip.
 seat=s.objects['Body_SeatSide']
 m=seat.modifiers.new('R63_SharedMainPanelBoundary','BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=s.objects['Tool_R50FairingJoint']
 bpy.context.view_layer.objects.active=seat
 ix=next(i for i,q in enumerate(seat.modifiers) if q.type=='REMESH')
 bpy.ops.object.modifier_move_to_index(modifier=m.name,index=ix)
 relax=seat.modifiers.get('R49_SeamRelax')
 if relax:relax.factor=.3;relax.iterations=8
 CHANGED.add(seat.name)
 bpy.context.view_layer.update()
 from rebuild_shell_r49 import section_lines,outer_low
 lines=section_lines(seat);old=[p.co.copy()*1000 for p in mid.data.vertices]
 for col in range(25):
  w=ease((col/24-.42)/.58)
  if w<=0:continue
  yy=old[col].y-100*w
  target=outer_low(lines,yy)+Vector((-.6,0,-2.5));delta=target-old[col]
  for row,amount in [(0,1),(1,1),(2,.8),(3,.5),(4,.2)]:
   mid.data.vertices[row*25+col].co=(old[row*25+col]+delta*amount)*.001
 mid.data.update();CHANGED.add(mid.name)
 return {'false_through_hole_removed':True,'upper_rear_scoop_repaired':True,'upper_targets_mm':targettop,'rear_targets_mm':[list(v[1]) for v in rear_targets.values()],'retained_front_opening':'Original front wheel/radiator boundary; no additional oval Boolean','engine_clearance':'Fair C-shaped outline conservatively outside the projected round-cover envelope'}

def worldtree(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
 vs=[ev.matrix_world@q.co for q in m.vertices];fs=[tuple(p.vertices) for p in m.polygons]
 tree=BVHTree.FromPolygons(vs,fs);ev.to_mesh_clear();return tree

def carrier(s,b):
 old={o.name for o in s.objects if o.name.startswith(('LicensePlate','Reflector_Rear'))}
 for n in old:bpy.data.objects.remove(s.objects[n],do_unlink=True)
 mat,metal,glass=b.M['black'],b.M['steel'],b.M['glass']
 normal=Vector((0,-math.cos(math.radians(18)),math.sin(math.radians(18))))
 up=Vector((0,normal.z,-normal.y));u=Vector((1,0,0));c=Vector((0,-991,745))
 box(s,'LicensePlate',c,u,up,normal,210,160,3,b.M['silver'],.7)
 tree=worldtree(s.objects['Body_Tail']);roots=[]
 for side,lab in [(-1,'L'),(1,'R')]:
  p,n,idx,d=tree.ray_cast(Vector((side*.034,-.808,.70)),Vector((0,0,1)),.4)
  assert p is not None,'Tail underside missing'
  root=p*1000;roots.append(root)
  box(s,'LicensePlate_RootEar_'+lab,root+Vector((0,0,-1.5)),(1,0,0),(0,1,0),(0,0,1),28,38,9,mat,1.2)
  rod(s,'LicensePlate_RootBolt_'+lab,root-Vector((0,0,9)),root+Vector((0,0,5)),3.8,metal)
 z0=sum(p.z for p in roots)/2-4
 rows=[]
 for y in [-808,-812,-834,-865,-898,-930,-954,-958]:
  t=(-y-808)/150;rows.append((y,z0+(817-z0)*t+5*math.sin(math.pi*t),35+29*t))
 rings=[[[x,y+dy,z+dz] for x,dy,dz in [(-w,0,0),(-w+5,4,-12),(0,7,-18),(w-5,4,-12),(w,0,0),(w-5,-2,2),(0,1,-12),(-w+5,-2,2)]] for y,z,w in rows]
 loft(s,'LicensePlate_Carrier',rings,mat,1.1)
 top=c+up*68-normal*4
 box(s,'LicensePlate_Crossmember',top,u,up,normal,190,26,12,mat,1.1)
 for side,lab in [(-1,'L'),(1,'R')]:
  for k,z in enumerate([66,-64]):
   p=c+u*side*88+up*z;rod(s,'LicensePlate_Bolt_'+lab+'_'+str(k),p-normal*6,p+normal*5,3.3,metal,24)
 lamp=c+up*94-normal*12
 box(s,'LicensePlate_LampHousing',lamp,u,up,normal,82,25,27,mat,2.5)
 box(s,'LicensePlate_LampLens',lamp+normal*14-up*6,u,up,normal,64,12,3,glass,1)
 # A single side-mounted round reflector as visible in the supplied rear view.
 rc=c+u*127+up*46
 rod(s,'LicensePlate_ReflectorBridge',top+u*87-normal*5,rc+up*17-normal*5,5,mat)
 def disc(name,center,radius,depth,material):
  rings=[[list(center+u*(radius*math.cos(j*math.tau/48))+up*(radius*math.sin(j*math.tau/48))+normal*t) for j in range(48)] for t in [-depth/2,depth/2]]
  return loft(s,name,rings,material,.6)
 disc('Reflector_Rear_Housing',rc,23,9,mat)
 disc('Reflector_Rear',rc+normal*5,19,3,glass)
 # Existing lamp shells/lenses/stems move together; do not disturb seating.
 delta=Vector((0,58,-61))*.001
 for o in s.objects:
  if o.name.startswith('Indicator_Rear'):
   o.location+=delta;CHANGED.add(o.name)
 rod(s,'LicensePlate_IndicatorBridge',(-93,-915,853),(93,-915,853),9,mat)
 now={o.name for o in s.objects if o.name.startswith(('LicensePlate','Reflector_Rear'))}
 CHANGED.update(now)
 return {'plate_center_mm':list(c),'plate_size_mm':[210,160],'plate_tilt_deg':18,'carrier_stations':rows,'root_surface_mm':[list(p) for p in roots],'removed':sorted(old-now),'reflector':'Round at side of upper plate, per supplied rear reference'}

def apply(s):
 assert s.get('revision')=='r62','Fresh committed r62 only';CHANGED.clear()
 before={o.name:signature(o) for o in s.objects};b=init(s)
 report={'body':body(s),'carrier':carrier(s,b)}
 bpy.context.view_layer.update()
 removed=report['carrier']['removed'];changed=sorted(CHANGED)
 protected={n:h for n,h in before.items() if n not in changed and n not in removed}
 for n,h in protected.items():assert signature(s.objects[n])==h,n
 for n in changed:s.objects[n]['revision']='r63'
 report.update(changed=changed,removed=removed,protected_signatures=protected,protected_count=len(protected),acceptance='NOT_PASSED; reference-guided construction, not calibrated 1:1')
 return report

def export(s,folder):
 folder.mkdir(parents=True,exist_ok=True)
 for n in sorted(CHANGED):
  o=s.objects[n];m=o.data
  if o.type!='MESH':raise TypeError(n)
  a=m.attributes.get('crease_edge')
  d={'name':n,'revision':'r63','matrix_world':[list(r) for r in o.matrix_world],'hide_render':o.hide_render,'hide_viewport':o.hide_viewport,'vertices_mm':[[c*1000 for c in p.co] for p in m.vertices],'faces':[list(p.vertices) for p in m.polygons],'creases':[q.value for q in a.data] if a else None,'materials':[q.name for q in m.materials],'parameters':{a.name:[q.value for q in a.data] for a in m.attributes if a.name in ['r58_u','r58_v','r59_u','r59_v']}}
  (folder/(n+'_r63.json')).write_text(json.dumps(d,indent=2))
