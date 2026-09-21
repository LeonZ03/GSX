"""Local diagnosis board with explicit inspection modes and no fake alignment."""
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont
V=Path(__file__).resolve().parents[1];ROOT=V.parent
canvas=Image.new('RGB',(1800,1190),'#ededed');d=ImageDraw.Draw(canvas)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',25)
small=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
items=[
('参考 0010：正面','references/3d/Suzuki_GSX250R_2023_1000_0010.jpg',(320,170,680,470)),
('当前 r53：较平视，轮廓检查','reconstruction_v2/renders/head_r53_diagnosis/front_level.png',(190,280,1030,980)),
('当前 r53：临时隐藏透镜看灯碗','reconstruction_v2/renders/head_r53_diagnosis/front_optics_lenses_hidden.png',(190,280,1030,980)),
('参考 0011：上眉与侧翼层次','references/3d/Suzuki_GSX250R_2023_1000_0011.jpg',(185,135,665,470)),
('当前 r53：斜前曲面检查','reconstruction_v2/renders/head_r53_diagnosis/oblique.png',(170,335,1080,985)),
('参考 0003：线流与真实台阶','references/3d/Suzuki_GSX250R_2023_1000_0003.jpg',(190,150,630,455)),
]
for i,(title,path,box) in enumerate(items):
    x=(i%3)*600;y=(i//3)*560
    d.text((x+12,y+12),title,font=font,fill='#202020')
    im=ImageOps.contain(Image.open(ROOT/path).crop(box).convert('RGB'),(580,490))
    canvas.paste(im,(x+10+(580-im.width)//2,y+60+(490-im.height)//2))
d.text((18,1142),'同一 r53 源的只读诊断；参考与检查相机未精确标定，不据此声称毫米或百分比精度。',font=small,fill='#444444')
out=V/'renders/r53_head_differences.jpg';canvas.save(out,quality=94);print(out)
