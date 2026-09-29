"""Arrange existing comparison renders, without altering model or source images."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
V=Path(__file__).resolve().parents[1]
FONT=ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc',25)
SMALL=ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc',17)

def run(after='system_r65'):
 sets={'front':[('nose_oblique','车头 / 风挡 / 后视镜'),('cockpit','驾驶位 / 仪表 / 手机支架')],
       'body':[('seat','座侧 / 尾罩 / 牌架'),('rear_oblique','后斜视整体')],
       'mechanical':[('front_wheel','轮辐 / 刹车 / 挡泥板'),('exhaust','排气 / 后制动 / 脚踏') ],
       'panels':[('engine','侧包围 / S 饰板 / 内折 / 机盖'),('carrier','尾下 / 牌照架 / 转向灯') ]}
 for tag,rows in sets.items():
  canvas=Image.new('RGB',(1400,1200),'white');d=ImageDraw.Draw(canvas)
  d.text((24,10),'修改前 r64',font=FONT,fill='#383838');d.text((724,10),'修改后 r65',font=FONT,fill='#383838')
  for j,(key,label) in enumerate(rows):
   y=52+j*565
   for col,folder in enumerate(['system_r64',after]):
    im=Image.open(V/'renders'/folder/(key+'.png')).convert('RGB');im.thumbnail((690,525),Image.Resampling.LANCZOS)
    canvas.paste(im,(col*700+(700-im.width)//2,y+(525-im.height)//2))
   d.text((24,y+530),label,font=SMALL,fill='#333333')
  d.text((24,1170),'同检查视角、灰模显示；这些对比用于查看修改，不代表实车测量精度。',font=SMALL,fill='#555555')
  canvas.save(V/'renders'/('r65_'+tag+'_before_after.jpg'),quality=92)
 return list(sets)
if __name__=='__main__':run()
