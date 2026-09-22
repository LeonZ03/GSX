"""r64 single-valued side surface from a simple YZ outline.
Inputs are world millimetres on the positive-X side. No NumPy/SciPy.
Only the named object's mesh and modifier stack are replaced. Object identity,
materials, transforms, and downstream references are retained. Caller adds the
new nose/trim clearance modifiers after build. This module never saves/renders.
"""
import math
import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

BOUNDARY_STEP_MM=4.0
GRID_STEP_MM=12.0
BULGE_MM=6.0
EPS_MM=1e-7

def _cross(a,b,c):
 return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def _polygon_area(poly):
 return .5*sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))

def _on_segment(a,b,p):
 return abs(_cross(a,b,p))<=EPS_MM and min(a[0],b[0])-EPS_MM<=p[0]<=max(a[0],b[0])+EPS_MM and min(a[1],b[1])-EPS_MM<=p[1]<=max(a[1],b[1])+EPS_MM

def _intersects(a,b,c,d):
 aa,bb,cc,dd=_cross(a,b,c),_cross(a,b,d),_cross(c,d,a),_cross(c,d,b)
 if ((aa>EPS_MM and bb<-EPS_MM) or (aa<-EPS_MM and bb>EPS_MM)) and ((cc>EPS_MM and dd<-EPS_MM) or (cc<-EPS_MM and dd>EPS_MM)):return True
 return _on_segment(a,b,c) or _on_segment(a,b,d) or _on_segment(c,d,a) or _on_segment(c,d,b)

def _inside(p,poly):
 hit=False
 for a,b in zip(poly,poly[1:]+poly[:1]):
  if (a[1]>p[1])!=(b[1]>p[1]) and p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]:hit=not hit
 return hit

def _nearest(p,outline):
 """Squared YZ distance and linearly interpolated boundary X in mm."""
 best=float('inf');value=None
 for a,b in zip(outline,outline[1:]+outline[:1]):
  dy,dz=b[1]-a[1],b[2]-a[2];den=dy*dy+dz*dz
  t=max(0.,min(1.,((p[0]-a[1])*dy+(p[1]-a[2])*dz)/den))
  d=(p[0]-a[1]-t*dy)**2+(p[1]-a[2]-t*dz)**2
  if d<best:best=d;value=a[0]+t*(b[0]-a[0])
 return best,value

def build(s,boundary_mm,name='Body_SideFairing'):
 o=s.objects[name]
 assert o.type=='MESH','Target must be mesh'
 assert max(abs(o.matrix_world[i][j]-(1. if i==j else 0.)) for i in range(4) for j in range(4))<1e-8,'World-X mirror requires existing identity transform; do not silently alter transforms'
 outline=[]
 for raw in boundary_mm:
  p=tuple(float(v) for v in raw)
  assert len(p)==3 and all(math.isfinite(v) for v in p) and p[0]>0,'Require finite positive-X xyz boundary'
  if outline and math.hypot(p[1]-outline[-1][1],p[2]-outline[-1][2])<EPS_MM:
   assert abs(p[0]-outline[-1][0])<EPS_MM,'Multiple X values at one boundary YZ'
   continue
  outline.append(p)
 if len(outline)>1 and math.hypot(outline[-1][1]-outline[0][1],outline[-1][2]-outline[0][2])<EPS_MM:
  assert abs(outline[-1][0]-outline[0][0])<EPS_MM,'Inconsistent closing X'
  outline.pop()
 assert len(outline)>=3,'Need at least 3 distinct boundary points'
 yz=[(p[1],p[2]) for p in outline];n=len(yz)
 for i in range(n):
  for j in range(i+1,n):
   if j==i+1 or (i==0 and j==n-1):continue
   assert not _intersects(yz[i],yz[(i+1)%n],yz[j],yz[(j+1)%n]),('Self-intersecting YZ boundary',i,j)
 area=_polygon_area(yz);assert abs(area)>1.,'Degenerate outline'
 if area<0:outline.reverse();yz.reverse();area=-area
 # Preserve the supplied outline exactly: linear resampling, no corner rounding.
 dense=[]
 for a,b in zip(outline,outline[1:]+outline[:1]):
  steps=max(1,int(math.ceil(math.hypot(b[1]-a[1],b[2]-a[2])/BOUNDARY_STEP_MM)))
  dense.extend(tuple(a[k]+(b[k]-a[k])*i/steps for k in range(3)) for i in range(steps))
 nb=len(dense);points=[Vector((p[1],p[2])) for p in dense]
 miny,maxy=min(p[0] for p in yz),max(p[0] for p in yz)
 minz,maxz=min(p[1] for p in yz),max(p[1] for p in yz)
 rows=int(math.ceil((maxz-minz)/GRID_STEP_MM));cols=int(math.ceil((maxy-miny)/GRID_STEP_MM))
 for iz in range(1,rows):
  z=minz+iz*GRID_STEP_MM
  for iy in range(cols):
   y=miny+(iy+.5+.5*(iz%2))*GRID_STEP_MM;p=(y,z)
   if _inside(p,yz) and _nearest(p,outline)[0]>16.:points.append(Vector(p))
 edges=[(i,(i+1)%nb) for i in range(nb)]
 # Bundled API: output_type=1 -> triangles inside constraints. The explicit
 # CCW polygon is essential: using hull output_type=0 would fill the C concavity.
 outv,oute,outf,origv,orige,origf=delaunay_2d_cdt(points,edges,[list(range(nb))],1,EPS_MM,True)
 assert outf,'CDT returned no interior faces'
 used=sorted({i for f in outf for i in f});remap={old:new for new,old in enumerate(used)}
 coords=[(float(outv[i][0]),float(outv[i][1])) for i in used];faces=[];areas=[]
 for f in outf:
  assert len(f)==3,'Inside-constraint CDT must return triangles'
  a,b,c=(remap[i] for i in f);signed=_cross(coords[a],coords[b],coords[c])*.5
  assert abs(signed)>1e-9,('Degenerate YZ triangle',f,signed)
  if signed<0:b,c=c,b;signed=-signed
  center=tuple((coords[a][k]+coords[b][k]+coords[c][k])/3 for k in range(2))
  assert _inside(center,yz),'CDT triangle outside boundary'
  faces.append((a,b,c));areas.append(signed)
 area_error=abs(sum(areas)-area)
 assert area_error<max(.01,area*1e-6),('CDT projected area mismatch',area_error,area)
 edgecounts={};adj=[set() for p in coords]
 for f in faces:
  for a,b in zip(f,f[1:]+f[:1]):
   key=tuple(sorted((a,b)));edgecounts[key]=edgecounts.get(key,0)+1;adj[a].add(b);adj[b].add(a)
 assert all(v in (1,2) for v in edgecounts.values()),'Nonmanifold half-surface triangulation'
 boundary={i for e,c in edgecounts.items() if c==1 for i in e};inside=[i for i in range(len(coords)) if i not in boundary]
 distance=[];field=[]
 for p in coords:
  d,x=_nearest(p,outline);distance.append(math.sqrt(d));field.append(x)
 max_deviation=max(distance[i] for i in boundary)
 assert max_deviation<1e-4,('Triangulation boundary drift mm',max_deviation)
 # Cotangent FEM weights reproduce linear X fields on the irregular CDT.
 # Inverse-edge-length averaging makes even planar regions corrugated.
 conductance=[{} for _ in coords];lumped=[0.]*len(coords)
 for a,b,c in faces:
  for i,j,k in [(a,b,c),(b,c,a),(c,a,b)]:
   u=(coords[i][0]-coords[k][0],coords[i][1]-coords[k][1])
   v=(coords[j][0]-coords[k][0],coords[j][1]-coords[k][1])
   cross=abs(u[0]*v[1]-u[1]*v[0])
   w=.5*(u[0]*v[0]+u[1]*v[1])/cross
   conductance[i][j]=conductance[i].get(j,0.)+w
   conductance[j][i]=conductance[j].get(i,0.)+w
  tri_area=abs(_cross(coords[a],coords[b],coords[c]))*.5
  for i in (a,b,c):lumped[i]+=tri_area/3
 weights=[];forcing=[];linear_error=0.
 for i,entries in enumerate(conductance):
  total=sum(entries.values());assert total>0
  weights.append([(j,w/total) for j,w in sorted(entries.items())])
  forcing.append(lumped[i]/total)
  if i in inside:
   linear_error=max(linear_error,*(abs(sum(coords[j][k]*w for j,w in weights[i])-coords[i][k]) for k in (0,1)))
 assert linear_error<1e-5,('Cotangent linear precision error',linear_error)
 # Area-weighted Poisson field gives smooth crown independent of sampling.
 dome=[0.]*len(coords);max_delta=None
 for iteration in range(2400):
  max_delta=0.;dome_delta=0.
  for i in inside:
   value=sum(field[j]*w for j,w in weights[i]);max_delta=max(max_delta,abs(value-field[i]));field[i]=value
   value=sum(dome[j]*w for j,w in weights[i])+forcing[i]
   dome_delta=max(dome_delta,abs(value-dome[i]));dome[i]=value
  if iteration>=250 and max_delta<.0002 and dome_delta<.0002:break
 peak=max(dome) if dome else 0.
 bulges=[BULGE_MM*v/peak if peak else 0. for v in dome]
 assert max(bulges,default=0)<=BULGE_MM+1e-8
 vertices=[((field[i]+bulges[i])*.001,p[0]*.001,p[1]*.001) for i,p in enumerate(coords)]
 materials=list(o.data.materials)
 oldmods=[{'name':m.name,'type':m.type,'object':m.object.name if m.type=='BOOLEAN' and m.object else None} for m in o.modifiers]
 me=bpy.data.meshes.new(name+'_R64YZSurface');me.from_pydata(vertices,[],faces);me.update()
 for mat in materials:me.materials.append(mat)
 for f in me.polygons:f.use_smooth=True
 o.data=me;o.modifiers.clear()
 m=o.modifiers.new('R64_BilateralSurface','MIRROR');m.use_clip=True;m.use_mirror_merge=True;m.merge_threshold=.0001
 m=o.modifiers.new('R64_ContinuousMouldedSurface','SUBSURF');m.levels=2;m.render_levels=2
 m=o.modifiers.new('R64_PanelWall','SOLIDIFY');m.thickness=.0025;m.offset=-1;m.use_even_offset=True;m.solidify_mode='NON_MANIFOLD';m.thickness_clamp=.5;m.use_thickness_angle_clamp=True
 o['revision']='r64';o['r64_surface_basis']='Single-valued X(Y,Z), fixed photo-derived simple outline, constrained planar CDT'
 return {'object':name,'source_vertices':len(vertices),'source_faces':len(faces),
 'source_is_half_surface':True,'source_boundary_vertices':len(boundary),'interior_vertices':len(inside),
 'boundary_sample_step_mm':BOUNDARY_STEP_MM,'grid_step_mm':GRID_STEP_MM,
 'yz_area_mm2':area,'yz_triangle_area_sum_mm2':sum(areas),'yz_area_error_mm2':area_error,
 'minimum_positive_triangle_area_mm2':min(areas),'nonpositive_projected_triangles':0,
 'boundary_drift_max_mm':max_deviation,'harmonic_iterations':iteration+1,'harmonic_last_delta_mm':max_delta,'linear_precision_error_mm':linear_error,'poisson_last_delta_mm2':dome_delta,
 'added_bulge_max_mm':max(bulges,default=0.),'nominal_wall_mm':2.5,
 'removed_modifiers':oldmods,'new_modifiers':[m.name for m in o.modifiers],
 'dependencies':'Object identity retained; downstream references remain. Caller must install intended r64 clearance modifiers.',
 'acceptance':'NOT_PASSED; YZ graph/area checked at runtime, evaluated wall and photo likeness require separate audit'}
