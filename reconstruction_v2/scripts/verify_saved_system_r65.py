"""Verify saved-source render identity and immutable source after inspection."""
import hashlib,json
from pathlib import Path
from PIL import Image,ImageChops
V=Path(__file__).resolve().parents[1]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def run():
 status=json.loads((V/'qa/r65_save_status.json').read_text())
 candidate=json.loads((V/'qa/r65_candidate_status.json').read_text())
 readback=json.loads((V/'qa/r65_saved_readback.json').read_text())
 assert status['state']==candidate['state']=='complete'
 assert status['source_unchanged_by_render']
 source=digest(V/'model_history/GSX250R.blend')
 assert source==status['source_sha256']==readback['source_sha256']
 assert set(status['images'])==set(candidate['images'])
 images={}
 for key,path in status['images'].items():
  a=Image.open(path).convert('RGB');b=Image.open(candidate['images'][key]).convert('RGB')
  assert a.size==b.size and ImageChops.difference(a,b).getbbox() is None,key
  images[key]={'saved_sha256':digest(Path(path)),'candidate_sha256':digest(Path(candidate['images'][key])),'rgb_identical':True}
 report={'source_sha256':source,'readback':readback,'images':images,'rgb_identical_count':len(images),
  'scope':'Saved source signatures and 19 render comparisons; full geometry audit belongs to strictly identical replayed candidate.'}
 (V/'qa/r65_saved_visual_verified.json').write_text(json.dumps(report,indent=2))
 print(json.dumps({'source_sha256':source,'rgb_identical_count':len(images),'readback':readback}))
 return report
if __name__=='__main__':run()
