"""Local reference comparison; image panels are not camera calibration evidence."""
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont
V=Path(__file__).resolve().parents[1]
ROOT=V.parent
F=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',24)
S=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
canvas=Image.new('RGB',(1800,1250),'#ececec');d=ImageDraw.Draw(canvas)
def panel(img,box,title):
    x,y,w,h=box;d.text((x+12,y+10),title,font=F,fill='#202020')
    fitted=ImageOps.contain(img.convert('RGB'),(w-20,h-54))
    canvas.paste(fitted,(x+(w-fitted.width)//2,y+48+(h-54-fitted.height)//2))
ref=Image.open(ROOT/'references/3d/Suzuki_GSX250R_2023_1000_0011.jpg').crop((175,125,660,500))
refwire=Image.open(ROOT/'references/3d/Suzuki_GSX250R_2023_1000_0003.jpg').crop((175,135,550,445))
for i,(img,title) in enumerate([(ref,'参考 0011：车头局部'),(Image.open(V/'renders/head_r53/r52_oblique.png').crop((100,275,840,805)),'修改前 r52'),(Image.open(V/'renders/head_r53/r53_oblique.png').crop((100,275,840,805)),'修改后 r53')]):
    panel(img,(600*i,0,600,580),title)
for i,(img,title) in enumerate([(refwire,'参考 0003：线框局部'),(Image.open(V/'renders/head_r53/r53_front.png').crop((115,215,875,880)),'r53：正面检查'),(Image.open(V/'renders/head_r53/r53_wire.png').crop((100,275,840,805)),'r53：一级细分控制线框')]):
    panel(img,(600*i,590,600,580),title)
d.text((24,1200),'参考与检查相机仍有透视差；局部曲面重建，不代表已通过 1:1 验收。',font=S,fill='#444444')
out=V/'renders/r53_head_comparison.jpg';canvas.save(out,quality=94)
print(out)
