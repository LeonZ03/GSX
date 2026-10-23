"""Reconstruct the pilot's 3D rails from observed semantic photo features.
Camera parameters are deliberately held provisional; errors are not certification.
"""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.tools/calibration'))
import numpy as np
from scipy.optimize import least_squares
from scipy.interpolate import PchipInterpolator,RBFInterpolator
from fit_shell_r66 import V,load,regions,project

OBS={
 's_rear':([665,818],[521,867],6),
 's_shoulder':([723,808],[559,871],8),
 's_upper_mid':([806,818],[620,887],8),
 's_front':([982,876],[755,967],7),
 's_lower_corner':([880,902],[677,987],6),
 'fin_upper_tip':([1012,820],[789,914],6),
 'fin_lower_tip':([979,838],[760,930],6),
 'channel_close':([1047,845],[823,950],8),
 'return_rear':([663,938],[502,998],6),
 'blue_rear':([693,966],[522,1026],8),
}

def design():
 d=load();g=regions(d);out={'parent':'r65','observations':{},'meshes':{},'limits':['Provisional cameras held fixed','Manual feature uncertainty 6-8 px','No all-angle or measured accuracy claim']}
 points={}
 for n,(a,b,unc) in OBS.items():
  def residual(p):return np.r_[project([p],62)[0]-a,project([p],63)[0]-b]
  fit=least_squares(residual,[.18,.3,.75]);points[n]=fit.x
  assert 0.04<fit.x[0]<.32,(n,fit.x)
  out['observations'][n]={'photo62':a,'photo63':b,'uncertainty_px':unc,'xyz':fit.x.tolist(),'residual_px':residual(fit.x).tolist()}
 # S panel: four photo-derived longitudinal stations, two explicit section
 # rails, variable shoulder roll. Clean editable quads; no arbitrary four-corner polygon.
 rear,shoulder,mid,front=[points[n] for n in ['s_rear','s_shoulder','s_upper_mid','s_front']]
 lower=points['s_lower_corner']
 toppts=np.array([rear,shoulder,mid, [.178,.280,.744],front])
 botpts=np.array([rear+[.002,0,-.013],[.132,.040,.739],[.145,.150,.655],lower,front+[0,0,-.004]])
 ts=np.array([0,.17,.43,.70,1.0]);top=PchipInterpolator(ts,toppts,axis=0);bot=PchipInterpolator(ts,botpts,axis=0)
 us=np.unique(np.r_[np.linspace(0,1,21),.012,.988]);vs=np.array([0,.025,.12,.34,.56,.78,.94,.985,1.])
 verts=[]
 for u in us:
  a,b=top(u),bot(u)
  for v in vs:
   q=a*(1-v)+b*v
   # Broad moulded roll, shallow turn-under; no constant-width tube.
   q[0]+=(.007*np.sin(np.pi*u))*(np.sin(np.pi*v))
   verts.append(q.tolist())
 faces=[(i*len(vs)+j,(i+1)*len(vs)+j,(i+1)*len(vs)+j+1,i*len(vs)+j+1) for i in range(len(us)-1) for j in range(len(vs)-1)]
 out['meshes']['Body_TankSideTrim']={'vertices':verts,'faces':faces,'new_topology':True,'rows':len(us),'columns':len(vs)}
 # Rebuild lateral nose sections while retaining the lamp/brow interfaces.
 orig=np.array(d['objects']['Tool_R53NoseCage']['vertices']);new=orig.copy()
 U=np.array([0,.025,.1,.27,.47,.66,.83,.96,1.]);T=np.array([0,.025,.10,.26,.42,.45,.48,.65,.82,.965,1.])
 end=orig[g['return_R'][-1,-1]].copy();end[2]-=.018
 lowstations=np.array([points['s_front'],[.202,.453,.704],[.203,.486,.716],points['channel_close'],[.211,.557,.741],end])
 lowcurve=PchipInterpolator([0,.23,.45,.66,.84,1],lowstations,axis=0)
 for i,u in enumerate(U):
  ids=g['return_R'][i];a=orig[ids[0]];b=lowcurve(u)
  for j,v in enumerate(T):
   q=a*(1-v)+b*v
   # Reduce balloon-like side volume and describe a broad shoulder above the fins.
   q[0]+=.006*np.sin(np.pi*v)
   new[ids[j]]=q
 # Two observed free tips and the recessed closure, built into the continuous
 # side-cowl mesh instead of separate floating plates or fictional seams.
 for n,ri,cj in [('fin_upper_tip',4,7),('fin_lower_tip',2,9)]:
  ids=g['return_R'];vi=ids[ri,cj];target=points[n];delta=target-new[vi]
  for r in range(max(1,ri-1),min(8,ri+2)):
   for c in range(max(1,cj-1),min(10,cj+2)):
    w=(1 if r==ri else .40)*(1 if c==cj else .35)
    new[ids[r,c]]+=delta*w
 # Main cheek uses the shared return section; front optical border stays exact.
 ids=g['cheek_R'];cs=np.array([0,.0278,.1389,.3333,.5278,.7222,.9167,.9722,1.])
 for i,u in enumerate(cs):
  for j,v in enumerate(T):
   if j==0 or i==0:continue
   delta=new[g['return_R'][-1,j]]-orig[g['return_R'][-1,j]]
   new[ids[i,j]]=orig[ids[i,j]]+delta*u
   new[ids[i,j],0]-=.010*np.sin(np.pi*u)*np.sin(np.pi*v)
 # Mirror source ids through the named patch correspondence, preserving centre bridge.
 for right,left in [('return_R','return_L'),('cheek_R','cheek_L')]:
  for ir,il in zip(g[right].ravel(),g[left].ravel()):new[il]=new[ir]*[-1,1,1]
 out['meshes']['Tool_R53NoseCage']={'vertices':new.tolist(),'faces':d['objects']['Tool_R53NoseCage']['faces'],'new_topology':False,'regions':{k:v.tolist() for k,v in g.items()}}
 # Fairing keeps its useful interior tessellation, but NOT its old outline.
 # Refit all XYZ from the new common upper rail and photo-derived rear corner;
 # bottom and wheel-clearance anchors keep this pilot bounded.
 p=np.array(d['objects']['Body_SideFairing']['vertices']);edges={}
 for face in d['objects']['Body_SideFairing']['faces']:
  for a,b in zip(face,face[1:]+face[:1]):
   key=tuple(sorted([a,b]));edges[key]=edges.get(key,0)+1
 border=sorted({i for e,c in edges.items() if c==1 for i in e})
 adjacency={}
 for (a,b),count in edges.items():
  if count==1:adjacency.setdefault(a,[]).append(b);adjacency.setdefault(b,[]).append(a)
 chain=[min(adjacency)]
 while True:
  nxt=next(v for v in adjacency[chain[-1]] if len(chain)<2 or v!=chain[-2])
  if nxt==chain[0]:break
  chain.append(nxt)
 back=min(border,key=lambda i:np.linalg.norm(p[i]-[.218,.023,.580]));frontid=max(border,key=lambda i:p[i,1])
 def route(step):
  a=chain.index(back);out=[chain[a]]
  while out[-1]!=frontid:a=(a+step)%len(chain);out.append(chain[a])
  return out
 routes=[route(1),route(-1)];topset=set(max(routes,key=lambda ids:np.mean(p[ids,2])))
 oldrail=np.r_[orig[g['return_R'][:,-1]],orig[g['cheek_R'][::-1,-1]][1:]]
 newrail=np.r_[new[g['return_R'][:,-1]],new[g['cheek_R'][::-1,-1]][1:]]
 order=np.argsort(oldrail[:,1]);oldrail=oldrail[order];newrail=newrail[order]
 anchor=[];goal=[];used=set()
 for idx in border:
  q=p[idx];yy=q[1]
  if idx in topset and yy>=oldrail[0,1]-.003:
   k=int(np.argmin(abs(oldrail[:,1]-yy)))
   zref=np.interp(yy,oldrail[:,1],oldrail[:,2])
   if abs(q[2]-zref)<.025:
    target=np.array([np.interp(yy,oldrail[:,1],newrail[:,c]) for c in range(3)])
    target[2]-=.002
    anchor.append(q);goal.append(target);used.add(idx)
  if q[2]<.40 and idx%3==0:
   anchor.append(q);goal.append(q);used.add(idx)
  if idx not in topset and yy>.65 and q[2]>.66:
   target=q.copy();target[2]-=.002
   anchor.append(q);goal.append(target);used.add(idx)
 # Photo-corresponding upper-rear endpoint and a controlled shoulder transition.
 for old,target in [([.218,.023,.580],points['blue_rear']),([.230,.085,.623],[.151,.083,.615]),([.237,.218,.655],[.182,.222,.657])]:
  idx=int(np.argmin(np.linalg.norm(p-np.array(old),axis=1)))
  if idx not in used:anchor.append(p[idx]);goal.append(target);used.add(idx)
 A=np.array(anchor);B=np.array(goal)
 # Thin-plate displacement uses a sparse boundary cage; unlike r65 it can move
 # depth, front/back and height. It does not add guessed holes or planar patches.
 field=RBFInterpolator(A,B-A,kernel='thin_plate_spline',smoothing=1e-7)
 moved=p+field(p)
 outline=moved[chain]
 out['meshes']['Body_SideFairing']={'vertices':moved.tolist(),'faces':d['objects']['Body_SideFairing']['faces'],'new_topology':False,'control_from':A.tolist(),'control_to':B.tolist(),'all_xyz_free':True,'boundary':outline.tolist(),'retriangulate':True}
 # Gray return is a real surface behind the blue rear point, not a blank cutout.
 ret_top=np.array([points['return_rear'],[.143,.040,.633],[.167,.120,.652],[.190,.222,.679],points['s_front']+[0,0,-.006]])
 ret_bot=np.array([points['blue_rear']+[0,0,.004],[.149,.083,.617],[.180,.222,.660],[.202,.340,.677],points['s_front']+[0,0,-.009]])
 rows=[]
 for a,b in zip(ret_top,ret_bot):
  rows.append([(a*(1-v)+b*v+np.array([-.003*np.sin(np.pi*v),0,0])).tolist() for v in [0,.03,.25,.6,.97,1]])
 rv=[q for row in rows for q in row];rf=[(i*6+j,(i+1)*6+j,(i+1)*6+j+1,i*6+j+1) for i in range(4) for j in range(5)]
 out['meshes']['Body_SideUpperReturn']={'vertices':rv,'faces':rf,'new_topology':True}
 # Inner channel follows new S lower rail, with a narrow visible return and a
 # deeper curtain, while retaining actual engine exposure below the pilot.
 for sign,lab in [(-1,'L'),(1,'R')]:
  cv=[];nr=13;nc=5
  for u in np.linspace(0,1,nr):
   q=bot(u)
   for dx,dz in [(0,-.006),(-.006,-.012),(-.025,-.025),(-.036,-.070),(-.040,-.092)]:
    cv.append([sign*(q[0]+dx),q[1],q[2]+dz])
  cf=[(i*nc+j,(i+1)*nc+j,(i+1)*nc+j+1,i*nc+j+1) for i in range(nr-1) for j in range(nc-1)]
  # Recessed inner wall behind the two lips, above the real engine opening.
  # It blocks a through-view of the fork without sealing the engine below.
  off=len(cv)
  for y in [.385,.40,.46,.52,.59,.64]:
   for z in [.675,.68,.72,.77,.795,.80]:
    cv.append([sign*(.156+.015*(y-.385)/.255),y,z])
  cf.extend((off+i*6+j,off+(i+1)*6+j,off+(i+1)*6+j+1,off+i*6+j+1) for i in range(5) for j in range(5))
  out['meshes']['Body_SideIntakeInner_'+lab]={'vertices':cv,'faces':cf,'new_topology':True}
 (V/'qa/r66_design.json').write_text(json.dumps(out,indent=2))
 print(json.dumps({'landmarks':{n:{'mm':np.round(p*1000,1).tolist(),'rms':float(np.sqrt(np.mean(np.array(out['observations'][n]['residual_px'])**2)))} for n,p in points.items()},'meshes':{n:len(x['vertices']) for n,x in out['meshes'].items()}},indent=2))

if __name__=='__main__':design()
