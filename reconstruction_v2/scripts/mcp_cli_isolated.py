"""Use installed Blender MCP CLI helper without syncing an unrelated open UI.

The interactive Blender is another project; the user's explicit source is on disk.
No server/package settings are changed and no interactive commands are sent.
Default candidate job is the REJECTED r66 experiment, not a production update.
"""
import json,os,subprocess,sys
from pathlib import Path
os.environ['BLENDER_PATH']=r'D:\Program Files\Steam\steamapps\common\Blender\blender.exe'
_run=subprocess.run
def isolated(args,*a,**kw):
 if isinstance(args,(list,tuple)) and str(args[0]).lower().endswith('blender.exe'):
  kw['stdin']=subprocess.DEVNULL;kw['creationflags']=subprocess.CREATE_NO_WINDOW
 return _run(args,*a,**kw)
subprocess.run=isolated
from blmcp.tools_helpers.blender_cli import run_blender_cli
V=Path(__file__).resolve().parents[1]
job=sys.argv[1] if len(sys.argv)>1 else 'candidate'
code="import sys\nsys.path.insert(0,'D:/Work/gadgets/GSX/reconstruction_v2/scripts')\n"
if job=='candidate':code+="from rebuild_shell_r66 import candidate\nresult=candidate()\n"
else:code+=Path(job).read_text(encoding='utf-8')
try:
 r=run_blender_cli(str(V/'model_history/GSX250R.blend'),code,timeout=900)
 print(json.dumps(r,ensure_ascii=False),flush=True)
except Exception as e:
 print(str(e),flush=True);raise
