"""Compare actual saved-source renders using identical crops and lighting."""
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont
V=Path(__file__).resolve().parents[1];R=V/'renders/tank_r60'

def run():
    font=lambda n:ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
    a=Image.new('RGB',(1600,1170),'white');d=ImageDraw.Draw(a)
    d.text((24,15),'油箱局部修正：肩线圆顺、后段补形',font=font(30),fill='#222222')
    specs=[('context_feedback','侧后上方',(110,210,950,795)),('context_rear','后部与肩线',(210,120,900,735))]
    for row,(key,label,crop) in enumerate(specs):
        y=70+row*525
        for col,tag in enumerate(['r59','r60']):
            x=col*800
            d.text((x+20,y),('改前 r59' if col==0 else '改后 r60')+' · '+label,font=font(24),fill='#444444')
            im=Image.open(R/f'{tag}_{key}.png').convert('RGB').crop(crop)
            im=ImageOps.contain(im,(780,480))
            a.paste(im,(x+10+(780-im.width)//2,y+38+(480-im.height)//2))
    d.text((24,1130),'同相机、同光照、同裁切的 Blender 渲染；局部形状调整，非实测精度验收。',font=font(20),fill='#666666')
    a.save(V/'renders/r60_tank_before_after.jpg',quality=96)
    keys=['context_side','context_rear','context_front','context_feedback','side','front','rear','top','rider']
    labels=['装车侧面','装车斜后方','装车斜前方','侧后上方','独立侧面','独立斜前方','独立斜后方','俯视','骑手方向']
    a=Image.new('RGB',(1500,1635),'white');d=ImageDraw.Draw(a)
    d.text((24,12),'r60 保存源 · 九视角检查',font=font(29),fill='#222222')
    for i,(key,label) in enumerate(zip(keys,labels)):
        x=i%3*500;y=60+i//3*520
        d.text((x+14,y),label,font=font(22),fill='#444444')
        im=Image.open(R/f'r60_{key}.png').convert('RGB');im.thumbnail((495,485))
        a.paste(im,(x+(500-im.width)//2,y+30))
    a.save(V/'renders/r60_tank_review.jpg',quality=96)

if __name__=='__main__':run()
