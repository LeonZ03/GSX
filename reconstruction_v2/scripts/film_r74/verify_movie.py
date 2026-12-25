"""Read every encoded frame, check intended cuts, fades and title, and prepare a review strip."""
from pathlib import Path
import sys,subprocess,json
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root.parent/'.tools'/'calibration'))
import numpy as np
work=root/'renders'/'film_r74'
deliver=work/'delivery'
movie=deliver/'GSX250R.mp4'
w,h=480,270
proc=subprocess.Popen(['ffmpeg','-hide_banner','-v','error','-xerror','-threads','4','-i',str(movie),
                       '-vf',f'scale={w}:{h}:flags=area,format=gray','-f','rawvideo','-'],stdout=subprocess.PIPE)
last=None
report={}
for f in range(1,577):
    pixels=proc.stdout.read(w*h)
    assert len(pixels)==w*h,(f,len(pixels))
    a=np.frombuffer(pixels,dtype=np.uint8).reshape((h,w)).astype(np.int16)
    change=0 if last is None else float(np.mean(abs(a-last)))
    ink=float((a[111:151,302:451]>215).mean())
    report[f]={'difference':round(change,4),'luma':round(float(a.mean()),3),'contrast':round(float(a.std()),3),'title_fill':round(ink,5)}
    last=a
assert not proc.stdout.read(1) and proc.wait()==0
cut={49,145,193,241,289,481}
peaks=sorted(report,key=lambda k:-report[k]['difference'])
print('Largest transitions',[(i,report[i]['difference'])for i in peaks[:12]])
print('Cut magnitudes',[(i,report[i]['difference'])for i in sorted(cut)])
print('Smallest motion through frame 558',min((x['difference'],i)for i,x in report.items()if 1<i<=558))
print('Final title',report[550])
print('Fade tail',report[576])
(work/'decode.json').write_text(json.dumps(report,indent=1),encoding='utf8')
assert all(report[i]['difference']>16 for i in cut)
assert min(x['contrast'] for i,x in report.items() if i<564)>6
assert report[550]['title_fill']>.1 and report[492]['title_fill']<.05
assert report[576]['luma']<1.5
assert all(report[i]['difference']>.002 for i in range(2,551))
review=[7,23,57,112,166,228,247,285,310,343,382,423,453,477,500,549]
selector='+'.join(f'eq(n\\,{f-1})' for f in review)
subprocess.run(['ffmpeg','-v','error','-y','-threads','4','-i',str(movie),'-vf',
                f'select={selector},scale=448:252:flags=lanczos,tile=4x4:padding=4:color=black',
                '-frames:v','1','-q:v','2',str(work/'review.jpg')],check=True)
print('Verified all 576 pictures')
