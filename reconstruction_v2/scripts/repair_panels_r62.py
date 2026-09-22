"""Repair visible panel layering, seam rails, radiator cavity and belly profile.
Fresh r61 only; reference-derived construction coordinates are millimetres.
"""
import bpy,bmesh,json,math,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
from rebuild_five_r61 import signature as geometry_signature,replace,loft,box,ease,interp
from rebuild_owner_structure import init
from rebuild_owner_shapes import rounded_path
V=Path(__file__).resolve().parents[1]
CHANGED=[]
LEGACY=['Body_UpperCowling','Body_CowlingSide','Body_UpperSideCowl']

def signature(o):
 d=[geometry_signature(o),o.hide_render,o.hide_viewport,o.hide_select,o.display_type,o.show_in_front,o.show_wire]
 return hashlib.sha256(json.dumps(d).encode()).hexdigest()

def grid(s,name,rows,mat,thickness=2.5):
 nr,nc=len(rows),len(rows[0]);fs=[(i*nc+j,i*nc+j+1,(i+1)*nc+j+1,(i+1)*nc+j) for i in range(nr-1) for j in range(nc-1)]
 o=replace(s,name,sum(rows,[]),fs,mat);me=o.data
 a=me.attributes.new('crease_edge','FLOAT','EDGE');counts={}
 for p in me.polygons:
  for e in p.edge_keys:counts[tuple(sorted(e))]=counts.get(tuple(sorted(e)),0)+1
 for e in me.edges:a.data[e.index].value=.85 if counts[tuple(sorted(e.vertices))]==1 else 0
 m=o.modifiers.new('R62_BilateralShell','MIRROR');m.use_clip=True
 m=o.modifiers.new('R62_ContinuousQuads','SUBSURF');m.levels=m.render_levels=2
 m=o.modifiers.new('R62_ShellWall','SOLIDIFY');m.thickness=thickness*.001;m.offset=-1;m.use_even_offset=True;m.solidify_mode='NON_MANIFOLD';m.thickness_clamp=.5;m.use_thickness_angle_clamp=True
 CHANGED.append(name);return o

def visibility(s):
 for n in LEGACY:
  o=s.objects[n];assert o.hide_render
  o.hide_viewport=True;o.hide_select=True;o.show_wire=False;o.show_in_front=False
  for vl in s.view_layers:o.hide_set(True,view_layer=vl)
  o['r62_note']='Retired shell retained as history, excluded from viewport and render';CHANGED.append(n)
 return {'retired_shells_disabled':LEGACY,'cause':'Legacy shells were viewport-visible while excluded from render.'}

def saddle_joints(s):
 o=s.objects['Body_SeatSide'];assert len(o.data.vertices)==231
 rail=[(8,(105,-133,751)),(9,(112,-120,762)),(10,(116,-105,774)),(11,(119,-90,784)),(12,(121,-76,790)),(13,(121,-70,791)),(14,(121,-68,791))]
 for row,target in rail:
  old=o.data.vertices[row*11].co*1000;delta=Vector(target)-old
  for col in range(11):o.data.vertices[row*11+col].co+=delta*.001*(1-col/10)**1.5
 o.data.update();CHANGED.append(o.name)
 # Do not cut a raised sheet through the seat panel to discover its edge.
 # Place its top rail below the actual lower seat-side contour first.
 bpy.context.view_layer.update()
 from rebuild_shell_r49 import section_lines,outer_low
 lines=section_lines(o);mid=s.objects['Body_MidSideCover'];records=[]
 old=[[mid.data.vertices[r*7+c].co.copy()*1000 for c in range(7)] for r in range(8)]
 rows=[[] for _ in range(8)]
 for col in range(25):
  u=col*6/24;i=min(int(u),5);t=u-i
  vals=[row[i].lerp(row[i+1],t) for row in old]
  target=outer_low(lines,vals[0].y)+Vector((-.6,0,-3.2));delta=target-vals[0]
  vals[0]=target;vals[2]+=delta*.65;vals[3]+=delta*.15
  vals[1]=target.lerp(vals[2],.09)
  for row in range(8):rows[row].append(list(vals[row]))
  records.append(list(target))
 # Remove the inherited lateral hump at the narrow lower tip: a 2.5 mm
 # shell cannot fold around the old S-shaped 1 mm support band.
 for r in [4,5,6,7]:
  a,b=Vector(rows[r][0]),Vector(rows[r][-1])
  weight=.4 if r==4 else 1
  for c in range(25):
   line=a.lerp(b,c/24);rows[r][c][0]+=(line.x-rows[r][c][0])*weight
 mid=grid(s,mid.name,rows,mid.data.materials[0])
 from rebuild_five_r61 import volume_finish,retain_main_pair
 volume_finish(mid,.0006);retain_main_pair(mid)
 bpy.context.view_layer.update()
 return {'seat_upper_rail':rail,'mid_panel_top_targets_mm':records,'nominal_gap_mm':3.2}

def trim_return(s):
 o=s.objects['Body_TankSideTrim'];me=o.data
 us=[p.value for p in me.attributes['r59_u'].data];vs=[p.value for p in me.attributes['r59_v'].data]
 for i,p in enumerate(me.vertices):
  p.co.x-=.024*ease((us[i]-3.4)/1.6)*ease((vs[i]-.15)/.85)
 me.update();CHANGED.append(o.name)
 fair=s.objects['Body_SideFairing'];m=fair.modifiers.get('R50_AdjacentPanelFit')
 if m:fair.modifiers.remove(m)
 CHANGED.append(fair.name)
 return {'lower_front_return_inset_max_mm':24,'reason':'Inner trim return must stay behind the exterior fairing instead of cutting scars through it.'}


def belly(s,b):
 side=s.objects['Body_SideFairing'];me=side.data
 path=sorted([(v.co.y*1000,v.co.x*1000,v.co.z*1000) for i,v in enumerate(me.vertices) if abs(me.attributes['r58_v'].data[i].value-1)<1e-6])
 rows=[];records=[]
 for y in [-124,-120,-65,20,115,210,290,337,354,359]:
  x,z=interp(path,y);t=(y+124)/483;depth=4+25*math.sin(math.pi*t)**.8
  row=[]
  for v in [0,.04,.20,.45,.72,.96,1]:
   row.append([x-1.0-8*v-.8*math.sin(math.pi*v),y,z-3.5-depth*v])
  rows.append(row);records.append({'y_mm':y,'top_mm':row[0],'bottom_mm':row[-1]})
 grid(s,'Body_BellyPan',rows,s.objects['Body_BellyPan'].data.materials[0])
 return {'sections':records,'reason':'Lower lip follows main panel; middle belly deepens gently and both ends taper upward.'}

def radiator(s,b):
 R=Matrix.Rotation(math.radians(15),3,'X');center=Vector((0,392,557))
 def world(p):return list(center+R@Vector(p))
 outer=[(-146.7,-117),(146.7,-117),(146.7,117),(-146.7,117)]
 inner=[(-130.5,-97),(130.5,-97),(130.5,97),(-130.5,97)]
 rings=[[world((x,y,z)) for x,z in shape] for shape,y in [(outer,14),(inner,14),(inner,-14),(outer,-14)]]
 vs=sum(rings,[]);fs=[(j*4+i,j*4+(i+1)%4,((j+1)%4)*4+(i+1)%4,((j+1)%4)*4+i) for j in range(4) for i in range(4)]
 replace(s,'Radiator',vs,fs,b.M['black'],1.4);CHANGED.append('Radiator')
 for o in s.objects:
  if not o.name.startswith(('Radiator_Fin','Radiator_Core')):continue
  # The previous fins were vertical while the solid box was tilted; fit all
  # core pieces to one frame plane, preserving their existing connectivity.
  old=o.matrix_world.copy();inv=old.inverted()
  if o.data.users>1:o.data=o.data.copy()
  for q in o.data.vertices:
   p=old@q.co*1000;q.co=inv@(Vector(world((p.x*.9,14+(p.y-438)*.6,p.z-557)))*.001)
  o.data.update();CHANGED.append(o.name)
 screen=box(s,'Radiator_CoreBacking',world((0,11,0)),R@Vector((1,0,0)),R@Vector((0,0,1)),R@Vector((0,1,0)),263,196,1.0,b.M['black'],.3)
 CHANGED.append(screen.name)
 return {'frame_outer_mm':[293.4,234,28],'lean_deg':15,'center_mm':list(center),'core_and_case_share_plane':True}

def vent(s):
 pts=rounded_path([(0,300,305),(0,374,328),(0,469,448),(0,518,561),(0,526,625),(0,488,663),(0,430,656),(0,362,575),(0,285,470),(0,279,380)],28)
 o=loft(s,'Tool_R61FairingVent',[[[x,p.y,p.z] for p in pts] for x in [-330,330]],s.objects['Body_SideFairing'].data.materials[0])
 o.hide_render=True;o.hide_set(True);o.hide_select=True;o.display_type='WIRE';o['export_exclude']=True
 CHANGED.append(o.name);CHANGED.append('Body_SideFairing')
 return {'outline_yz_mm':[[p.y,p.z] for p in pts],'shape':'Asymmetric rounded sweep, wider near the upper front and drawn inward toward the lower rear.'}

def apply(s):
 assert s.get('revision')=='r61','Fresh committed r61 required';CHANGED.clear()
 before={o.name:signature(o) for o in s.objects};b=init(s)
 report={'visibility':visibility(s),'trim_return':trim_return(s),'saddle_joints':saddle_joints(s),'belly':belly(s,b),'radiator':radiator(s,b),'vent':vent(s)}
 bpy.context.view_layer.update();changed=sorted(set(CHANGED))
 for n in changed:s.objects[n]['revision']='r62'
 protected={n:h for n,h in before.items() if n not in changed}
 for n,h in protected.items():assert signature(s.objects[n])==h,n
 report.update(changed=changed,protected_signatures=protected,protected_count=len(protected),acceptance='NOT_PASSED; local panel repair, no calibrated 1:1 validation')
 return report

def export(s,folder):
 folder.mkdir(parents=True,exist_ok=True)
 for n in sorted(set(CHANGED)):
  o=s.objects[n];me=o.data;a=me.attributes.get('crease_edge')
  d={'name':n,'revision':'r62','matrix_world':[list(r) for r in o.matrix_world],'hide_render':o.hide_render,'hide_viewport':o.hide_viewport,'hide_select':o.hide_select,'display_type':o.display_type,'vertices_mm':[[c*1000 for c in v.co] for v in me.vertices],'faces':[list(p.vertices) for p in me.polygons],'creases':[p.value for p in a.data] if a else None,'materials':[m.name for m in me.materials]}
  d['parameters']={a.name:[p.value for p in a.data] for a in me.attributes if a.name in ['r58_u','r58_v','r59_u','r59_v']}
  (folder/(n+'_r62.json')).write_text(json.dumps(d,indent=2))
