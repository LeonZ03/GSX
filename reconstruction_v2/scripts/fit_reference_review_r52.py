"""Approximate review cameras from hand-read wheel envelopes, not calibration.
Reference pixel observations and fitted results remain in ignored local QA.
"""
import sys,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'.tools/calibration'))
import numpy as np
from scipy.optimize import least_squares
V=ROOT/'reconstruction_v2'

def frame(q):
    az,el,dist,f,cx,cy=q
    target=np.array([0,0,.6])
    eye=target+dist*np.array([np.sin(az)*np.cos(el),np.cos(az)*np.cos(el),np.sin(el)])
    forward=(target-eye)/dist;right=np.cross(forward,[0,0,1]);right/=np.linalg.norm(right)
    up=np.cross(right,forward)
    return eye,np.stack([right,-up,forward])

def project(v,q):
    e,R=frame(q);p=(v-e)@R.T
    return p[:,:2]/p[:,2,None]*q[3]+q[4:6]

def wheel(y,r,w):
    a=np.linspace(0,2*np.pi,240,endpoint=False)
    b=np.linspace(0,2*np.pi,16,endpoint=False)
    return np.array([[w*np.sin(bb),y+(r-.037+.037*np.cos(bb))*np.cos(aa),r+(r-.037+.037*np.cos(bb))*np.sin(aa)] for aa in a for bb in b])

out={}
for tag,az,side,centers,boxes in json.loads((V/'qa/r52_review_observations.local.json').read_text()):
    ww=[wheel(.715,.3039,.055),wheel(-.715,.3139,.070)]
    hubs=np.array([[side*.057,.715,.3039],[side*.066,-.715,.3139]])
    def resid(q):
        r=list(((project(hubs,q)-np.array(centers))*3).ravel())
        for i,v in enumerate(ww):
            p=project(v,q);box=[p[:,0].min(),p[:,1].min(),p[:,0].max(),p[:,1].max()]
            r.extend((np.array(box)-boxes[i])*.6)
        return r
    fit=least_squares(resid,[az,.23,3,1600,500,500],bounds=([az-.6,.03,1.8,800,300,300],[az+.6,.6,6,4000,700,700]),loss='soft_l1',f_scale=8)
    q=fit.x;eye,R=frame(q)
    out[tag]={'eye':eye.tolist(),'target':[0,0,.6],'lens':q[3]*36/1000,'shift_x':(500-q[4])/1000,'shift_y':(q[5]-500)/1000,'parameters':q.tolist(),'manual_hub_observations':centers,'manual_tyre_bbox_observations':boxes,'status':'APPROXIMATE_REVIEW_ONLY_NOT_PHOTO_CALIBRATION'}
(V/'qa/r52_review_cameras.local.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
