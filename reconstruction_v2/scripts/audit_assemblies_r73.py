"""Static inspection for the r73 assemblies, in a full or isolated scene."""
from detail_tools_r70 import *
from mathutils.bvhtree import BVHTree
import json
def audit(tag):
    s=bpy.context.scene
    dg=bpy.context.evaluated_depsgraph_get()
    def visible(n):
        return n in s.objects and not O[n].hide_render and O[n].type=='MESH'
    names=sorted(o.name for o in s.objects if visible(o.name) and o.name.startswith(
        ('R73_','R72_LegendLArrow','R72_Off_','R72_LegendRLight','R72_IconRBeam')))
    bracket='R73_ChainSupport'
    pairs=[(bracket,o.name) for o in s.objects if visible(o.name) and o.name.startswith(('Chain_','Sprocket_','R72_Crown','R68_RearSplashShield','Tire_Rear','R72_Sprocket','Wheel_Rear'))]
    touches=[(bracket,'ChainGuard')]
    for name in ['Front','Rear']:
        n='R73_ChainSeat'+name
        touches.extend([(n,'Swingarm_L'),(n,bracket),(n,n+'Grommet'),(n+'Grommet',n+'Bolt')])
        pairs.extend((n,b) for a,b in list(pairs) if a==bracket)
    for n in names:
        if n.startswith('R72_'):
            touches.append((n,'R72_TurnBezel' if 'Arrow' in n else 'R72_LightBezel'))
    others={n for pair in pairs+touches for n in pair}-set(names)
    trees={};report={};bad={}
    for n in names+sorted(others):
        if not visible(n):continue
        o=s.objects[n].evaluated_get(dg);me=o.to_mesh();me.calc_loop_triangles()
        v=np.empty(3*len(me.vertices),dtype='f');me.vertices.foreach_get('co',v)
        f=np.empty(3*len(me.loop_triangles),dtype=np.int32);me.loop_triangles.foreach_get('vertices',f)
        mat=np.asarray(o.matrix_world,dtype='f');v=(v.reshape(-1,3)@mat[:3,:3].T+mat[:3,3])*1000
        f=f.reshape(-1,3);o.to_mesh_clear()
        assert len(f),n
        t=BVHTree.FromPolygons(v,f,all_triangles=True);trees[n]=t
        if n not in names:continue
        edges=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
        edges.sort(axis=1);_,inc=np.unique(edges[:,0].astype('int64')*len(v)+edges[:,1],return_counts=True)
        x,y,z=v[f].transpose(1,0,2)
        counts=[int(np.sum(inc!=2)),int(np.sum(np.linalg.norm(np.cross(y-x,z-x),axis=1)<2e-7)),
                sum(i<j and not set(f[i]).intersection(f[j]) for i,j in t.overlap(t))]
        if any(counts):bad[n]=counts
        report[n]=dict(faces=len(f),defects=counts)
    def counts(ps):
        return {a+'/'+b:len(trees[a].overlap(trees[b])) for a,b in ps if a in trees and b in trees}
    hits=counts(pairs);fit=counts(touches)
    res=dict(parts=report,check=hits,fitted=fit,skipped=sorted(others-set(trees)),
        limits='Selected static pairs only. Edges incidence other than two, negligible area, candidates for non-adjacent face intersection. No kinematics.')
    (Q/f'r73_{tag}_detail.json').write_text(json.dumps(res,indent=1),encoding='utf8')
    return dict(bad=bad,cross={n:q for n,q in hits.items() if q},miss=[n for n,q in fit.items() if not q],skipped=res['skipped'])
