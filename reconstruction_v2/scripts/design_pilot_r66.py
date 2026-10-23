"""REJECTED r66 prototype: explicit free edges, last used for candidate E.

Source outlines improving does not imply evaluated assembly acceptance.
See reviews/r66_pilot_rebuild.md before any reuse.
"""
import json,numpy as np
from fit_shell_r66 import V,load,regions
from design_shell_r66 import design

def build():
 design()
 out=json.loads((V/'qa/r66_design.json').read_text());d=load();g=regions(d)
 pts={k:np.array(v['xyz']) for k,v in out['observations'].items()}
 orig=np.array(d['objects']['Tool_R53NoseCage']['vertices'])
 rows=np.r_[g['return_R'],g['cheek_R'][-2::-1]]
 # A moulded upper tongue is a true boundary reversal, not an internal dent.
 outline=[orig[i].tolist() for i in rows[:,0]]
 outline.extend(orig[i].tolist() for i in rows[-1,1:])
 outline.extend(orig[i].tolist() for i in g['cheek_R'][1:,-1])
 outline.extend([[.215,.575,.753],[.211,.535,.763],pts['fin_upper_tip'].tolist(),
                 (pts['fin_upper_tip']+[0,.003,-.005]).tolist(),
                 [.193,.515,.727],[.191,.465,.711],pts['s_front'].tolist()])
 # Back edge follows the new S termination, retaining the upper mounting rail.
 a,b=pts['s_front'],orig[rows[0,0]]
 outline.extend((a*(1-t)+b*t).tolist() for t in [.03,.15,.35,.60,.85,.97])
 lateral_ids=list(range(104,264))+list(range(368,528))
 out['meshes']['Tool_R53NoseCage']={'patch_boundary':outline,'remove_face_indices':lateral_ids,'new_topology':True,'step':.008}
 p=np.array(d['objects']['Body_SideFairing']['vertices']);faces=d['objects']['Body_SideFairing']['faces'];ed={}
 for f in faces:
  for a,b in zip(f,f[1:]+f[:1]):
   k=tuple(sorted((a,b)));ed[k]=ed.get(k,0)+1
 adj={}
 for (a,b),n in ed.items():
  if n==1:adj.setdefault(a,[]).append(b);adj.setdefault(b,[]).append(a)
 back=min(adj,key=lambda i:np.linalg.norm(p[i]-[.218,.023,.580]));front=max(adj,key=lambda i:p[i,1])
 paths=[]
 for first in adj[back]:
  path=[back,first]
  while path[-1]!=front:path.append(next(v for v in adj[path[-1]] if v!=path[-2]))
  paths.append(path)
 lower=min(paths,key=lambda ids:np.mean(p[ids,2]));upper=max(paths,key=lambda ids:np.mean(p[ids,2]))
 # Preserve wheel aperture and belly boundary; blend the rear upper endpoint.
 delta=pts['blue_rear']-p[back];outline=[]
 for i in lower:
  q=p[i].copy();w=max(0,min(1,(q[2]-.40)/(.580-.40))) if q[1]<.22 else 0
  outline.append((q+delta*w).tolist())
 # Forepart shares the unchanged optical/nose lower seam.
 outline.extend(p[i].tolist() for i in upper[-2::-1] if p[i,1]>.565)
 outline.extend([[.210,.560,.747],pts['channel_close'].tolist(),
                 pts['fin_lower_tip'].tolist(),(pts['fin_lower_tip']+[0,.003,-.005]).tolist(),
                 [.193,.490,.714],pts['s_front'].tolist(),
                 [.177,.305,.669],[.147,.164,.622],[.126,.025,.583]])
 out['meshes']['Body_SideFairing']={'patch_boundary':outline,'new_topology':True,'step':.009}
 # Inner backing follows the new trim envelope. Do not collapse the old cage
 # under its old even-wall/remesh modifiers (rejected attempt A).
 trim=out['meshes']['Body_TankSideTrim'];tv=np.array(trim['vertices']).reshape(trim['rows'],trim['columns'],3)
 back=[]
 for row in tv:
  a=row[0].copy();b=row[-1].copy();a[0]-=.018;a[2]+=.006;b[0]-=.020;b[2]-=.060
  for t in [0,.03,.25,.6,.97,1]:back.append((a*(1-t)+b*t).tolist())
 bf=[(i*6+j,(i+1)*6+j,(i+1)*6+j+1,i*6+j+1) for i in range(len(tv)-1) for j in range(5)]
 out['meshes']['Body_TankUnderCowl']={'vertices':back,'faces':bf,'new_topology':True}
 out['attempt']='b_explicit_two_free_edges'
 out['limits'].append('Side panel and nose lips have independent boundaries; upper tongue inferred front-cowl ownership; lower tongue inferred main-panel ownership')
 (V/'qa/r66_design.json').write_text(json.dumps(out,indent=2))
 print('EXPLICIT BOUNDARIES',len(out['meshes']['Tool_R53NoseCage']['patch_boundary']),len(out['meshes']['Body_SideFairing']['patch_boundary']))

if __name__=='__main__':build()
