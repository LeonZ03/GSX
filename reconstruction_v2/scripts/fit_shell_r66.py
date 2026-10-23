"""Photo-space evidence and source-cage inspection. Does not open/save Blender."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.tools/calibration'))
import numpy as np
from scipy.optimize import least_squares

V=Path(__file__).resolve().parents[1]

def load():
    return json.loads((V/'qa/r66_inspect.json').read_text())

def camera(k):
    d=json.loads((V/f'calibration/camera_{k}.json').read_text())
    return np.array(d['R_cv']),np.array(d['t_cv_m']),np.array(d['K_px'])

def project(points,k):
    r,t,c=camera(k)
    q=np.asarray(points)@r.T+t
    q=q@c.T
    return q[...,:2]/q[...,2:]

def regions(d):
    fs=d['objects']['Tool_R53NoseCage']['faces'];out={};start=0
    for name,nr,nc in [('brow_R',14,9),('cheek_R',9,11),('return_R',9,11),('brow_L',14,9),('cheek_L',9,11),('return_L',9,11),('bridge',13,9)]:
        patch=fs[start:start+(nr-1)*(nc-1)]
        incidence={}
        for fidx,face in enumerate(patch):
            for vi in face:incidence.setdefault(vi,set()).add(fidx)
        ids=np.full((nr,nc),-1,dtype=int)
        for i in range(nr):
            for j in range(nc):
                incident={r*(nc-1)+c for r in [i-1,i] for c in [j-1,j] if 0<=r<nr-1 and 0<=c<nc-1}
                matches=[v for v,adj in incidence.items() if adj==incident]
                assert len(matches)==1,(name,i,j,matches)
                ids[i,j]=matches[0]
        assert all(set(patch[i*(nc-1)+j])==set(ids[i:i+2,j:j+2].ravel()) for i in range(nr-1) for j in range(nc-1)),name
        out[name]=ids;start+=(nr-1)*(nc-1)
    return out

def inspect():
    d=load();g=regions(d);p=np.array(d['objects']['Tool_R53NoseCage']['vertices'])
    out={n:{'ids':ids.tolist(),'rows_mm':np.round(p[ids]*1000,2).tolist()} for n,ids in g.items()}
    (V/'qa/r66_nose_regions.json').write_text(json.dumps(out,indent=2))
    # Plot source rails over original photos; diagnostic chart, not edited photo.
    from PIL import Image,ImageDraw
    folder=V/'renders/shell_r66';folder.mkdir(parents=True,exist_ok=True)
    for k in [62,63]:
        fn=next((V.parent/'IMG').glob(f'*_{k}_97.jpg'))
        im=Image.open(fn).convert('RGB');draw=ImageDraw.Draw(im)
        for n,color in [('brow_R','yellow'),('cheek_R','red'),('return_R','cyan')]:
            ids=g[n]
            for j in [0,5,10] if ids.shape[1]==11 else [0,8]:
                q=project(p[ids[:,j]],k)
                draw.line([tuple(a) for a in q],fill=color,width=2)
                for i,a in enumerate(q):
                    x,y=a;draw.ellipse((x-3,y-3,x+3,y+3),fill=color)
                    if i in [0,len(q)-1]:draw.text((x,y),f'{n[0]}{i}/{j}',fill=color)
        im.crop((400,650,1280,1100)).save(folder/f'baseline_rails_{k}.png')
    print(json.dumps({n:{'first':v['rows_mm'][0],'last':v['rows_mm'][-1]} for n,v in out.items() if n in ['cheek_R','return_R']},indent=2))

if __name__=='__main__':inspect()
