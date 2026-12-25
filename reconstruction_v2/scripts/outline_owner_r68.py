"""Compare the lower projected edge of just the painted seat-side panel.
Manually picked landmarks in the original frames. The photo cameras are
provisional and the landmarks are design observations, not held-out data.
"""
from pathlib import Path
import json
import numpy as np
V=Path(__file__).resolve().parents[1]
MARKS={
    62:[(446,890),(484,913),(522,935),(554,950),(582,944),(628,929),(662,916),(705,899),(751,885)],
    63:[(337,923),(360,948),(382,974),(411,993),(445,987),(476,981),(515,966),(558,952)],
    69:[(922,712),(952,718),(994,730),(1026,740),(1055,744),(1085,726),(1113,706)]
}
def edge(v,faces,k):
    rz=json.loads((V/f'calibration/camera_{k}.json').read_text())
    p=(v@np.array(rz['R_cv']).T+np.array(rz['t_cv_m'])*1000)@np.array(rz['K_px']).T
    image=p[:,:2]/p[:,2:]
    side=(1 if k!=69 else -1)
    f=faces[side*v[faces[:,0],0]>0]
    segments=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
    a,b=image[segments].transpose(1,0,2)
    out=[]
    for x,y in MARKS[k]:
        sel=(a[:,0]>x)!=(b[:,0]>x)
        if not sel.any():continue
        u,w=a[sel],b[sel]
        z=(u[:,1]+(w[:,1]-u[:,1])*(x-u[:,0])/(w[:,0]-u[:,0])).max()
        out.append({'x':x,'photo_y':y,'mesh_y':round(float(z),2),'abs_px':round(abs(float(z)-y),2)})
    return {'points':out,'mean_abs_px':round(float(np.mean([d['abs_px'] for d in out])),2)}
def run(verts,faces):
    baseline=np.load(V/'qa/r68_base.npz')
    n='Body_SeatSide'
    out={str(k):{'r67':edge(baseline[n],baseline[n+'_faces'],k),'r68':edge(verts,faces,k)} for k in MARKS}
    return out
def from_scene(scene,tag):
    import bpy
    ev=scene.objects['Body_SeatSide'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=ev.to_mesh();me.calc_loop_triangles()
    a=run(np.array([list(ev.matrix_world@v.co) for v in me.vertices])*1000,
          np.array([list(f.vertices) for f in me.loop_triangles]))
    ev.to_mesh_clear()
    (V/f'qa/r68_{tag}_outline.json').write_text(json.dumps(a,indent=2))
    return a
