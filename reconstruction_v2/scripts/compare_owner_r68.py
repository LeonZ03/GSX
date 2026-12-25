"""Local contact sheets. Images are shown at a common scale within each row.
Keep the images private. No re-registration, photo warping or synthetic content.
"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import argparse
V=Path(__file__).resolve().parents[1]
R=V/'renders'
CROPS={62:(270,510,1280,1290),63:(205,600,1215,1390),69:(300,335,1440,1055)}
def font(size,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',size)
def view(k,revision):
    fn=next((V.parent/'IMG').glob(f'*_{k}_97.jpg'))
    return [Image.open(fn).convert('RGB').crop(CROPS[k])]+[Image.open(R/f'{t}/{k}.png').convert('RGB') for t in ('r68_before',revision+'_final')]
def sheet(revision,detail=False):
    w=698;pad=22;gutter=12;top=132
    specs=([(63,(210,143,950,506),'右前  /  IMG 63'),(62,(125,152,970,510),'右侧  /  IMG 62'),(69,(115,130,908,464),'左前  /  IMG 69')] if detail else
           [(k,(0,0,CROPS[k][2]-CROPS[k][0],CROPS[k][3]-CROPS[k][1]),n) for k,n in [(62,'右侧  /  IMG 62'),(63,'右前  /  IMG 63'),(69,'左前  /  IMG 69')]])
    heights=[round(w*(b[3]-b[1])/(b[2]-b[0])) for _,b,_ in specs]
    out=Image.new('RGB',(2*pad+2*gutter+3*w,top+sum(heights)+3*47+61),(19,28,39))
    draw=ImageDraw.Draw(out)
    draw.text((pad,17),'GSX250R    /    '+('车头、侧板与座侧' if detail else '三角度外形复核'),font=font(35,True),fill='#f6f8ff')
    draw.text((out.width-pad,33),'R67    →    '+revision.upper(),font=font(24,True),fill='#b7dfff',anchor='rm')
    draw.line((pad,75,out.width-pad,75),fill='#49586a',width=1)
    for i,txt in enumerate(['实车照片','r67   原模型',revision+'   新模型']):
        draw.text((pad+i*(w+gutter),89),txt,fill=('#9be0ff' if i==2 else '#f0f4fc'),font=font(25,True))
    y=top
    for h,(k,box,label) in zip(heights,specs):
        draw.text((pad,y+5),label,font=font(21),fill='#b5c5d7')
        y+=39
        for i,p in enumerate(view(k,revision)):
            out.paste(p.crop(box).resize((w,h),Image.Resampling.LANCZOS),(pad+i*(w+gutter),y))
        y+=h+8
    draw.text((pad,y+11),'两版模型使用相同的近似相机与裁切。实车停放倾角和前轮转角不同，尾包与绑绳未建模。',fill='#b5c5d7',font=font(21))
    out.save(R/(revision+('_details.jpg' if detail else '_comparison.jpg')),quality=95,subsampling=0)
def front():
    imgs=[Image.open(next((V.parent/'IMG').glob('*_66_97.jpg'))).crop((318,245,1053,833))]
    imgs.extend(Image.open(R/(r+'_final')/'front.png').crop((222,224,957,812)) for r in ('r68','r69'))
    im=Image.new('RGB',(2273,782),'#131c27')
    draw=ImageDraw.Draw(im)
    draw.text((22,12),'GSX250R    /    主灯、灯眉与前挡泥板',font=font(33,True),fill='white')
    for i,(pic,lab) in enumerate(zip(imgs,['实车   /   IMG 66','r68   /   第一次重建','r69   /   灯组与挡泥板复查'])):
        x=22+747*i
        draw.text((x,76),lab,font=font(24,True),fill='#9be0ff' if i==2 else '#f0f4fc')
        im.paste(pic,(x,121))
    draw.text((22,723),'实车处于倾斜停放状态，前轮已转向。两次建模使用相同的正面检查机位，实拍仅供形状对比。',font=font(21),fill='#b5c5d7')
    im.save(R/'r69_front.jpg',quality=95,subsampling=0)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision',choices=['r68','r69'],default='r68')
    revision=parser.parse_args().revision
    sheet(revision);sheet(revision,True)
    if revision=='r69':front()
