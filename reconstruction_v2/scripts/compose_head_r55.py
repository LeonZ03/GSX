"""Local comparison of actual source renders; no generated replacement imagery."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
V=Path(__file__).resolve().parents[1];ROOT=V.parent
FONT='C:/Windows/Fonts/msyh.ttc'
def font(n):return ImageFont.truetype(FONT,n)
def panel(board,p,box,rect):
    im=Image.open(p).convert('RGB')
    if box:im=im.crop(box)
    x,y,w,h=rect;im=ImageOps.contain(im,(w,h))
    board.paste(im,(x+(w-im.width)//2,y+(h-im.height)//2))
def run(tag='r55'):
    folder=V/'renders/head_r55';out=V/'renders'
    a=Image.new('RGB',(2040,1120),'#eeeeee');d=ImageDraw.Draw(a)
    d.text((20,10),'r55 · 主灯、位置灯、下沿与侧接缝联动修改',font=font(32),fill='#151515')
    for i,t in enumerate(['参考图','修改前 r54','修改后 r55']):d.text((680*i+20,66),t,font=font(26),fill='#222222')
    panel(a,ROOT/'references/3d/Suzuki_GSX250R_2023_1000_0010.jpg',(330,245,670,425),(10,110,660,390))
    for i,t in enumerate(['r54',tag]):panel(a,folder/(t+'_front.png'),(125,445,975,895),(690+680*i,110,660,390))
    panel(a,ROOT/'references/3d/Suzuki_GSX250R_2023_1000_0011.jpg',(175,100,625,550),(10,520,660,530))
    for i,t in enumerate(['r54',tag]):panel(a,folder/(t+'_left.png'),(100,100,1050,1050),(690+680*i,520,660,530))
    d.text((20,1070),'模型改前/改后相机与灰模显示一致；参考相机尚未精确标定，不能据此宣称 1:1 通过。',font=font(23),fill='#555555')
    a.save(out/'r55_head_comparison.jpg',quality=94)
    a=Image.new('RGB',(1800,1900),'#eeeeee');d=ImageDraw.Draw(a)
    specs=[('front','正面'),('left','左前'),('right','右前'),('left_side','左侧'),('right_side','右侧'),('top','俯斜'),('cockpit','驾驶位'),('optics','灯碗检查：临时隐藏透镜'),('reference_front','参考方向：整车投影')]
    d.text((20,12),'r55 · 多角度检查',font=font(30),fill='#151515')
    for i,(key,title) in enumerate(specs):
        x=600*(i%3);y=70+605*(i//3)
        d.text((x+16,y),title,font=font(23),fill='#222222')
        panel(a,folder/(tag+'_'+key+'.png'),None,(x+5,y+38,590,560))
    a.save(out/'r55_head_all_angles.jpg',quality=94)
    return [out/'r55_head_comparison.jpg',out/'r55_head_all_angles.jpg']
if __name__=='__main__':
    for p in run():print(p)
