import sys,json
from pathlib import Path
sys.path.insert(0,'D:/Work/gadgets/GSX/reconstruction_v2/scripts')
from color_owner_r67 import render
try:result=render(tag='color_r67_refined',keys=['right','left','front_right','rear_right','front'])
except Exception:
 import traceback
 Path('D:/Work/gadgets/GSX/reconstruction_v2/qa/r67_render_error.txt').write_text(traceback.format_exc())
 raise
