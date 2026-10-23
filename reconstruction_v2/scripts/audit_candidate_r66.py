import bpy,json
from rebuild_shell_r66 import apply,V
from audit_pilot_r66 import run
report=apply(bpy.context.scene)
out=run(report)
result={'quality':{n:{k:v for k,v in q.items() if k!='evaluated_sha256'} for n,q in out['quality'].items()},'pairs':{n:x['raw_surface_pairs'] for n,x in out['pair_intersections'].items()},'design_sha256':report['design_sha256']}
