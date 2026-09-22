"""Side-focused review from real Blender renders and local references."""
from pathlib import Path
from PIL import Image,ImageDraw
from compose_head_r55 import panel,font
V=Path(__file__).resolve().parents[1];ROOT=V.parent

def run(tag='r57'):
    folder=V/'renders/head_r57';out=V/'renders'
    a=Image.new('RGB',(2040,1630),'#eeeeee');d=ImageDraw.Draw(a)
    d.text((20,10),'r57 · 车头侧翼截面、后侧回折与上扬下缘',font=font(32),fill='#151515')
    for i,t in enumerate(['参考图 0011','修改前 r56','修改后 r57']):d.text((680*i+20,65),t,font=font(26),fill='#222222')
    panel(a,ROOT/'references/3d/Suzuki_GSX250R_2023_1000_0011.jpg',(175,100,680,550),(10,110,660,590))
    for i,t in enumerate(['r56',tag]):panel(a,folder/(t+'_left.png'),(70,110,1100,1040),(690+680*i,110,660,590))
    d.text((20,725),'相同模型检查相机：侧面',font=font(28),fill='#222222')
    for i,t in enumerate(['r56',tag]):
        d.text((1020*i+20,775),'修改前 r56' if i==0 else '修改后 r57',font=font(24),fill='#333333')
        panel(a,folder/(t+'_left_side.png'),(0,230,1100,960),(1020*i+10,820,1000,700))
    d.text((20,1550),'模型改前/改后相机一致；参考图是透视图，尚未精确标定，不代表 1:1 已通过。',font=font(23),fill='#555555')
    a.save(out/'r57_head_side_comparison.jpg',quality=95)
    a=Image.new('RGB',(1800,2460),'#eeeeee');d=ImageDraw.Draw(a)
    specs=[('side_oblique','侧上方'),('left','左前'),('right','右前'),('left_side','左侧'),('right_side','右侧'),('top','俯斜'),('front','正面回查'),('cockpit','驾驶位'),('optics','灯碗：临时隐藏透镜'),('reference_front','整车前侧'),('reference_rear','整车后侧')]
    d.text((20,12),'r57 · 保存源回读后的十一视图',font=font(30),fill='#151515')
    for i,(key,title) in enumerate(specs):
        x=600*(i%3);y=65+590*(i//3)
        d.text((x+16,y),title,font=font(23),fill='#222222')
        panel(a,folder/(tag+'_'+key+'.png'),None,(x+5,y+35,590,550))
    d.text((1220,1910),'局部几何核对',font=font(26),fill='#333333')
    d.text((1220,1960),'不等于全角度形似通过。',font=font(23),fill='#555555')
    a.save(out/'r57_head_all_angles.jpg',quality=94)
    return [out/'r57_head_side_comparison.jpg',out/'r57_head_all_angles.jpg']

if __name__=='__main__':
    for p in run():print(p)
