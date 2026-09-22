"""Reconstruct visible side-panel boundaries from owner images 62/63/69.
Only fresh r63; millimetres are photo-constrained estimates, not measured data.
"""
import bpy,bmesh,json,math
from pathlib import Path
from mathutils import Vector
from repair_panels_r62 import signature
from rebuild_five_r61 import interp,ease,replace,loft
V=Path(__file__).resolve().parents[1]
CHANGED=set()

def nose_warp(p):
 q=p.copy()
 # Lower side skirt only: retain central lamp, brow, screen and indicator mount.
 w=ease((abs(p.x)-105)/80)*(1-ease((p.y-605)/155))*(1-ease((p.z-805)/55))
 q.z-=56*w
 return q

def body(s):
 cage=s.objects['Tool_R53NoseCage']
 for q in cage.data.vertices:q.co=nose_warp(q.co*1000)*.001
 cage.data.update();CHANGED.update([cage.name,'Body_NoseAssembly'])
 o=s.objects['Body_SideFairing'];me=o.data
 us=[q.value for q in me.attributes['r58_u'].data];vs=[q.value for q in me.attributes['r58_v'].data]
 old=[q.co.copy()*1000 for q in me.vertices]
 top=sorted([(us[i],*nose_warp(p)) for i,p in enumerate(old) if abs(vs[i])<1e-6])
 front=sorted([(vs[i],*nose_warp(p)) for i,p in enumerate(old) if abs(us[i]-10)<1e-6])
 topnew=[(0,210,-17,607),(1,225,85,638),(2,233,218,661),(3,235,334,710),(4,*interp(top,4))]
 bottom=[(0,147,-100,220),(1,152,40,216),(2,157,178,214),(3,158,300,219),(4,154,367,230),(5,150,360,249),(6,151,334,316),(7,163,343,415),(8,180,356,516),(9,192,480,621),(10,*interp(front,1))]
 rear=[(0,210,-17,607),(.055,212,-8,584),(.12,215,22,559),(.26,221,135,509),(.40,218,189,455),(.53,208,203,401),(.66,195,193,344),(.80,172,98,281),(.94,153,-48,229),(1,147,-100,220)]
 T0=Vector((218,23,580))
 topnew[0]=(0,*T0);topnew[1]=(1,230,85,623);topnew[2]=(2,237,218,655)
 rear=[(0,*T0),(.04,218,37,568),(.14,216,117,524),(.29,205,187,453),(.48,186,203,376),(.66,188,144,313),(.84,170,28,258),(1,147,-100,220)]
 def smooth_curve(points,step=7):
  out=[]
  for i in range(len(points)-1):
   p0=Vector(points[max(0,i-1)]);p1=Vector(points[i]);p2=Vector(points[i+1]);p3=Vector(points[min(len(points)-1,i+2)])
   n=max(2,int((p2-p1).length/step))
   for j in range(n):
    t=j/n
    out.append((p1*2+(p2-p0)*t+(p0*2-p1*5+p2*4-p3)*t*t+(-p0+p1*3-p2*3+p3)*t*t*t)*.5)
  return out+[Vector(points[-1])]
 # Source boundary follows the whole moulded opening. A planar constrained
 # tessellation avoids the old Coons patch folding across its concave corner.
 upper=[interp(topnew,u) for u in [0,.5,1,1.5,2,2.5,3,3.5]]
 from mathutils.bvhtree import BVHTree
 tree=BVHTree.FromObject(s.objects['Body_NoseAssembly'],bpy.context.evaluated_depsgraph_get())
 fitted=[]
 for q in top:
  if q[0]<4:continue
  p=Vector(q[1:]);hit,normal,idx,d=tree.find_nearest(p*.001)
  p=Vector((hit.x*1000,p.y,hit.z*1000-1.8))
  fitted.append(p)
 upper += fitted
 delta=fitted[-1]-Vector(front[0][1:])
 front=[(t,*(Vector(p)+delta*(1-t))) for t,*p in front]
 fore=[Vector(q[1:]) for q in front][1:]
 lower=smooth_curve([q[1:] for q in reversed(bottom)])[1:]
 back=smooth_curve([q[1:] for q in reversed(rear)])[1:-1]
 boundary=upper+fore+lower+back
 from panel_surface_r64 import build
 built=build(s,[list(p) for p in boundary])
 o=s.objects['Body_SideFairing'];CHANGED.add(o.name)
 # The nose stays a separate moulded part. Its live offset cuts a narrow
 # fitting seam, without remeshing the entire exterior.
 m=o.modifiers.new('R64_NoseJoint','BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=s.objects['Tool_R49NoseJoint']
 # Gray return extends behind the blue rear tip and rolls inward/upward.
 from repair_panels_r62 import grid
 wedge=[]
 for y,x,z in [(-25,189,608),(5,207,595),(24,215,586),(85,227,625),(150,231,641),(218,234,657)]:
  wedge.append([[x-35*v,y,z+22*v] for v in [0,.04,.25,.60,.96,1]])
 ret=grid(s,'Body_SideUpperReturn',wedge,s.objects['Body_MidSideCover'].data.materials[0],2)
 CHANGED.add(ret.name)
 # Remove the obsolete seat/main Boolean, which extended a blue strip down
 # into the real recessed channel when the main boundary moved.
 seat=s.objects['Body_SeatSide']
 m=seat.modifiers.get('R63_SharedMainPanelBoundary')
 if m:seat.modifiers.remove(m)
 CHANGED.add(seat.name)
 # Continuous belly follows the actual new lower boundary, with an inset lip.
 from repair_panels_r62 import grid
 rows=[]
 for u in [0,.04,.5,1,1.6,2.2,2.8,3.4,3.8,4]:
  a=interp(bottom,u);t=u/4;depth=4+22*math.sin(math.pi*t)**.8
  rows.append([[a.x-1-9*v,a.y,a.z-3.4-depth*v] for v in [0,.035,.18,.45,.75,.965,1]])
 belly=grid(s,'Body_BellyPan',rows,s.objects['Body_BellyPan'].data.materials[0])
 CHANGED.add(belly.name)
 return {'surface_build':built,'upper_rear_tip_mm':list(T0),'rear_boundary_mm':rear,'bottom_boundary_mm':bottom,'nose_lower_skirt_max_lowering_mm':56,'reference':'IMG62 actual exterior contour, cross-checked IMG69/63; no internal oval opening'}

def apply(s):
 assert s.get('revision')=='r63','Fresh committed r63 only'
 CHANGED.clear();before={o.name:signature(o) for o in s.objects}
 report={'main_panel':body(s)}
 from trim_structure_r64 import apply as trim
 report['trim']=trim(s,keep_tank_return=False);CHANGED.update(report['trim']['changed'])
 # Small drilled passages for the owner's actual guard mounting sleeves.
 # They are sized from installed hardware, not arbitrary cosmetic apertures.
 from rebuild_five_r61 import volume_finish,retain_main_pair
 from mathutils import Matrix
 main=s.objects['Body_SideFairing']
 for name in ['GuardMount_Upper_L','GuardMount_Upper_R','GuardMount_Lower_L','GuardMount_Lower_R']:
  source=s.objects[name];ev=source.evaluated_get(bpy.context.evaluated_depsgraph_get())
  mesh=ev.to_mesh();points=[ev.matrix_world@v.co*1000 for v in mesh.vertices];ev.to_mesh_clear()
  yy=(min(p.y for p in points)+max(p.y for p in points))/2;zz=(min(p.z for p in points)+max(p.z for p in points))/2
  radius=max(math.hypot(p.y-yy,p.z-zz) for p in points)+2.5
  from rebuild_five_r61 import rod
  sign=-1 if name.endswith('_L') else 1
  tool=rod(s,'Tool_R64Passage_'+name,(sign*95,yy,zz),(sign*350,yy,zz),radius,main.data.materials[0],48)
  tool.hide_render=True;tool.hide_set(True);tool.hide_select=True;tool.display_type='WIRE';tool['export_exclude']=True
  m=main.modifiers.new('R64_SleeveClearance_'+name,'BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=tool
  CHANGED.add(tool.name)
 volume_finish(main,.0008)
 relax=main.modifiers[-1];relax.factor=.55;relax.iterations=7
 dec=main.modifiers.new('R64_SurfaceReduction','DECIMATE');dec.ratio=.25
 retain_main_pair(main)
 trim=s.objects['Body_TankSideTrim']
 m=trim.modifiers.new('R64_NoseInsetFit','BOOLEAN');m.operation='DIFFERENCE';m.solver='MANIFOLD';m.object=s.objects['Tool_R49NoseJoint']
 bpy.context.view_layer.objects.active=trim
 ix=next(i for i,q in enumerate(trim.modifiers) if q.type=='REMESH')
 bpy.ops.object.modifier_move_to_index(modifier=m.name,index=ix)
 under=s.objects['Body_TankUnderCowl'];volume_finish(under,.0007);retain_main_pair(under)
 mirror=under.modifiers.new('R64_UnderCowlSymmetry','MIRROR');mirror.use_clip=True
 ret=s.objects['Body_SideUpperReturn']
 m=ret.modifiers.new('R64_TrimReturnFit','BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=s.objects['Tool_R49TrimJoint']
 volume_finish(ret,.00065);retain_main_pair(ret)
 for lab in ['L','R']:retain_main_pair(s.objects['Body_SideIntakeInner_'+lab])
 bpy.context.view_layer.update()
 for n in CHANGED:s.objects[n]['revision']='r64'
 protected={n:h for n,h in before.items() if n not in CHANGED}
 for n,h in protected.items():assert signature(s.objects[n])==h,n
 report.update(changed=sorted(CHANGED),protected_signatures=protected,protected_count=len(protected),acceptance='NOT_PASSED; actual-owner-photo structure correction, not 1:1 certification')
 return report

def export(s,folder):
 folder.mkdir(parents=True,exist_ok=True)
 for n in sorted(CHANGED):
  o=s.objects[n];me=o.data;a=me.attributes.get('crease_edge')
  d={'name':n,'revision':'r64','matrix_world':[list(r) for r in o.matrix_world],'vertices_mm':[[c*1000 for c in p.co] for p in me.vertices],'faces':[list(p.vertices) for p in me.polygons],'creases':[p.value for p in a.data] if a else None,'materials':[m.name for m in me.materials],'parameters':{a.name:[q.value for q in a.data] for a in me.attributes if a.name in ['r58_u','r58_v','r59_u','r59_v']}}
  (folder/(n+'_r64.json')).write_text(json.dumps(d,indent=2))
