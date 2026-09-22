"""r64 candidate S-emblem trim and recessed channel, authored from IMG62.
Fresh r63 only; no save/render side effects. Photo fit is provisional, not metric.
Only Body_TankSideTrim and Body_SideIntakeInner_L/R may be modified.
"""
import bpy, bmesh, json, math
from pathlib import Path
from mathutils import Matrix, Vector
V=Path(__file__).resolve().parents[1]
TOP_PIX=[(656,815),(688,808),(731,809),(780,817),(831,835),(879,851),(931,866),(978,873)]
BOTTOM_PIX=[(654,826),(688,838),(731,855),(780,877),(831,897),(879,899),(931,885),(978,875)]
TOP_X=[150,175,193,210,221,225,221,213]
BOTTOM_X=[165,190,208,225,238,239,230,213]

def point62(uv,x):
 c=json.loads((V/'calibration/camera_62.json').read_text(encoding='utf-8'))
 R=Matrix(c['R_cv']);K=Matrix(c['K_px']);t=Vector(c['t_cv_m'])
 origin=-(R.transposed()@t)*1000;d=R.transposed()@(K.inverted()@Vector((*uv,1)))
 return origin+d*((x-origin.x)/d.x)

def interp(points,u):
 if u<=0:return points[0].copy()
 if u>=len(points)-1:return points[-1].copy()
 i=int(u);return points[i].lerp(points[i+1],u-i)

def lerp_key(points,u):
 if u<=points[0][0]:return points[0][1].copy()
 for (a,p),(b,q) in zip(points,points[1:]):
  if a<=u<=b:return p.lerp(q,(u-a)/(b-a))
 return points[-1][1].copy()

def apply(s, keep_tank_return=True):
 assert s.get('revision')=='r63','Fresh r63 candidate required'
 o=s.objects['Body_TankSideTrim'];me=o.data
 assert len(me.vertices)==2793,'Expected current r59/r62 dense trim, not stale 7-row cage'
 us=[q.value for q in me.attributes['r59_u'].data];vs=[q.value for q in me.attributes['r59_v'].data]
 old=[q.co.copy()*1000 for q in me.vertices]
 oldtop=sorted((us[i],p.copy()) for i,p in enumerate(old) if abs(vs[i])<1e-6)
 top=[point62(p,x) for p,x in zip(TOP_PIX,TOP_X)]
 bottom=[point62(p,x) for p,x in zip(BOTTOM_PIX,BOTTOM_X)]
 for i,p in enumerate(me.vertices):
  u,t=us[i],vs[i];a=interp(top,u);b=interp(bottom,u)
  # The visible outer face follows the diagonal photo contour. Its upper
  # return reaches the existing tank interface without changing the tank.
  # Review the return in gray: if exposed, correct the interface jointly.
  if keep_tank_return and t<.18:
   inner=lerp_key(oldtop,u);w=max(0,min(1,(3-u)/3));w=w*w*(3-2*w);inner=a.lerp(inner,w);f=t/.18
   q=inner.lerp(a,f)
   q.x-=4*math.sin(math.pi*f)
  else:
   f=(t-.18)/.82 if keep_tank_return else t
   q=a.lerp(b,f)
   q.x+=3.5*math.sin(math.pi*f)*math.sin(math.pi*min(1,max(0,u/7)))
  w=max(0,min(1,(u-3.3)/2));q.x-=20*w*w*(3-2*w)
  p.co=q*.001
 me.update()
 from repair_panels_r62 import grid
 from rebuild_shell_r49 import section_lines
 tanklines=section_lines(s.objects['Body_Tank'])
 def tank_low(y):
  ps=[]
  for a,b in tanklines:
   if (a.y-y)*(b.y-y)<=0 and abs(a.y-b.y)>1e-7:
    p=a.lerp(b,(y-a.y)/(b.y-a.y))
    if p.x>0:ps.append(p)
  assert ps,('No tank section',y)
  xmax=max(p.x for p in ps)
  return min((p for p in ps if p.x>=xmax*.45),key=lambda p:p.z)
 rows=[]
 for u in [0,.1,.5,1,1.5,2,2.5,3,3.5,4,4.5,5]:
  outer=interp(top,u);w=max(0,min(1,(u-3.3)/2));outer.x-=6+20*w*w*(3-2*w)
  rail=tank_low(outer.y)+Vector((-2,0,-1.2))
  rows.append([list(rail.lerp(outer,f)) for f in [0,.035,.20,.50,.80,.965,1]])
 under=grid(s,'Body_TankUnderCowl',rows,o.data.materials[0],2)
 # Cut one side, then mirror after surface cleanup: avoid independent
 # left/right floating-point cuts deleting one half of a narrow inner return.
 for m in list(under.modifiers):
  if m.type=='MIRROR':under.modifiers.remove(m)
 for toolname in ['Tool_R47TankTrimClearance','Tool_R49NoseJoint']:
  m=under.modifiers.new('R64_UnderCowlFit','BOOLEAN');m.operation='DIFFERENCE';m.solver='MANIFOLD';m.object=s.objects[toolname]
 o['revision']='r64';o['r64_trim_basis']='IMG62 native manually traced S-emblem panel; 63/69 cross-check required'
 # Keep the tank-fit Boolean, Mirror, wall, transition subdivision, and
 # Tool_R49TrimJoint object identity. No reference to side/seat is introduced.
 for poly in me.polygons:poly.use_smooth=True
 channel_pixels=[(675,847),(731,861),(780,883),(831,903),(882,904),(842,911),(770,926),(700,940),(667,896)]
 channel_x=[149,168,181,192,196,191,175,157,146]
 rear=[point62(p,x) for p,x in zip(channel_pixels,channel_x)]
 inner_report={}
 for sign,lab in [(-1,'L'),(1,'R')]:
  obj=s.objects['Body_SideIntakeInner_'+lab];materials=list(obj.data.materials)
  vertices=[]
  for depth in [0,-3]:
   vertices.extend([(sign*(p.x+depth)*.001,p.y*.001,p.z*.001) for p in rear])
  n=len(rear);faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
  faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
  mesh=bpy.data.meshes.new(obj.name+'_R64Channel');mesh.from_pydata(vertices,[],faces);mesh.update()
  bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
  for material in materials:mesh.materials.append(material)
  obj.data=mesh
  # Inset channel has no reason to inherit a seat-fit Boolean. Preserve only
  # safe live trim/tank clipping; the body/seat are downstream of the trim.
  for m in list(obj.modifiers):
   if m.type=='BOOLEAN' and m.object and m.object.name=='Tool_R61SeatSideJoint':obj.modifiers.remove(m)
  obj['revision']='r64';obj['r64_channel_note']='Recessed backing only; not a through-hole in the main fairing'
  inner_report[obj.name]={'vertices':len(vertices),'kept_modifiers':[m.name for m in obj.modifiers]}
 bpy.context.view_layer.update()
 return {'changed':['Body_TankSideTrim','Body_SideIntakeInner_L','Body_SideIntakeInner_R','Body_TankUnderCowl'],
 'top_pixels_62':TOP_PIX,'bottom_pixels_62':BOTTOM_PIX,
 'visible_top_mm':[list(p) for p in top],'visible_bottom_mm':[list(p) for p in bottom],
 'tank_attachment_return_preserved':keep_tank_return,'return_band_parameter':.18 if keep_tank_return else None,
 'inner':inner_report,'acceptance':'NOT_PASSED; manually traced single-photo candidate, pending 63/69 and actual evaluated geometry checks',
 'important':'The retained tank attachment can still affect silhouette; inspect gray and do not certify from numeric projection alone.'}
