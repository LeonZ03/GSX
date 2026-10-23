"""REJECTED r66 prototype: replace lateral skin beside evaluated brow.

Final candidate retained ripples, nonmanifold geometry and self-intersections.
This implementation is archived evidence, not an accepted production method.
"""
import bpy,bmesh,math
from pilot_surface_r66 import triangulate_patch

def build(o,boundary,remove_faces):
 old=o.data
 # Integer face ownership survives Catmull-Clark. Temporary source attribute
 # only identifies lateral faces; it is removed from the final source.
 probe=o.copy();probe.data=old.copy();probe.name='R66_DisposableNoseProbe';bpy.context.scene.collection.objects.link(probe)
 probe.hide_viewport=False;probe.hide_set(False);probe.hide_render=True
 attr=probe.data.attributes.new('r66_patch_owner','INT','FACE')
 remove=set(remove_faces)
 assert len(remove)==320 and max(remove)<len(old.polygons)
 for f in probe.data.polygons:attr.data[f.index].value=int(f.index in remove)
 walls=[m for m in o.modifiers if m.type=='SOLIDIFY']
 for m in list(probe.modifiers):
  if m.type!='SUBSURF':probe.modifiers.remove(m)
 try:
  bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
  me=bpy.data.meshes.new_from_object(probe.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)
 finally:bpy.data.objects.remove(probe,do_unlink=True)
 owner=me.attributes.get('r66_patch_owner');assert owner
 removed={f.index for f in me.polygons if owner.data[f.index].value==1}
 assert len(removed)==320*16,('Subsurf ownership mismatch',len(removed))
 # Find the shared boundary on the positive side, independent of numbering.
 incidence={}
 for f in me.polygons:
  for a,b in zip(f.vertices,list(f.vertices[1:])+[f.vertices[0]]):
   incidence.setdefault(tuple(sorted((a,b))),[]).append(f.index)
 adj={}
 for (a,b),fs in incidence.items():
  if len(fs)==2 and sum(f in removed for f in fs)==1 and me.vertices[a].co.x>0 and me.vertices[b].co.x>0:
   adj.setdefault(a,[]).append(b);adj.setdefault(b,[]).append(a)
 ends=[i for i,ns in adj.items() if len(ns)==1];assert len(ends)==2,ends
 assert all(len(ns) in (1,2) for ns in adj.values())
 start=min(ends,key=lambda i:me.vertices[i].co.y);ids=[start];prev=-1
 while True:
  ns=[i for i in adj[ids[-1]] if i!=prev]
  if not ns:break
  prev,cur=ids[-1],ns[0];ids.append(cur)
 assert len(ids)==len(adj),'Disconnected interface boundary'
 interface=[tuple(me.vertices[i].co) for i in ids]
 # Same photographic free edge, with uniform support samples to avoid long
 # triangle fans at the boundary. Shared interface points stay exactly fixed.
 tail=[p for p in boundary[27:] ]
 # boundary layout in design_pilot: 17 upper + 10 front = 27 points.
 raw=[interface[-1]]+tail+[interface[0]]
 dense=[]
 for a,b in zip(raw,raw[1:]):
  steps=max(1,math.ceil(math.dist(a,b)/.004))
  dense.extend(tuple(a[k]+(b[k]-a[k])*t/steps for k in range(3)) for t in range(1,steps+1))
 outline=interface+dense[:-1]
 me.calc_loop_triangles()
 source={'vertices':[tuple(v.co) for v in me.vertices], 'faces':[tuple(t.vertices) for t in me.loop_triangles if t.polygon_index in removed and all(me.vertices[i].co.x>0 for i in t.vertices)]}
 pv,pf,report=triangulate_patch(outline,.006,source,interface)
 bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table()
 bmesh.ops.delete(bm,geom=[bm.faces[i] for i in sorted(removed)],context='FACES')
 for sign in [1,-1]:
  added=[bm.verts.new((sign*x,y,z)) for x,y,z in pv]
  for f in pf:bm.faces.new([added[i] for i in (f if sign==1 else f[::-1])])
 bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
 if me.attributes.get('r66_patch_owner'):me.attributes.remove(me.attributes['r66_patch_owner'])
 o.data=me
 for m in list(o.modifiers):
  if m.type=='SUBSURF':o.modifiers.remove(m)
 for m in walls:m.use_even_offset=False
 report['retained_evaluated_interface_vertices']=len(interface)
 report['brow_and_optical_surface']='Original subdivided positions preserved; no subdivision on new triangular side patch'
 return me,report
