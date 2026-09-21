"""Build local-only comparison sheets from real Blender renders and previews."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys
ROOT=Path(__file__).resolve().parents[2];V=ROOT/'reconstruction_v2'
tag=sys.argv[1] if len(sys.argv)>1 else 'r52'
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',23)
small=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
out=Image.new('RGB',(1800,1310),'#eeeeee');d=ImageDraw.Draw(out)
for row,(view,ref) in enumerate([('front','0003'),('rear','0004')]):
    items=[(ROOT/'references/3d'/('Suzuki_GSX250R_2023_1000_'+ref+'.jpg'),'参考图 '+ref),
           (V/'renders/reference_r52'/('r51_'+view+'.png'),'修改前 r51'),
           (V/'renders/reference_r52'/(tag+'_'+view+'.png'),'前脸候选' if 'candidate' in tag else '修改后 r52')]
    for col,(p,label) in enumerate(items):
        im=Image.open(p).convert('RGB');im.thumbnail((590,590))
        x=col*600;y=row*630
        d.text((x+12,y+8),label,font=font,fill='#111111')
        out.paste(im,(x+(600-im.width)//2,y+40))
d.text((14,1274),'按轮心与轮胎包络估计检查视角；非精确标定。车身、油箱、座尾本轮未改，1:1 尚未通过。',font=small,fill='#333333')
out.save(V/'renders'/('r52_reference_comparison'+('_candidate' if 'candidate' in tag else '')+'.jpg'),quality=92)
print('Comparison sheet written')
