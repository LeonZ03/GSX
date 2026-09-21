"""Compare actual saved head renders with the user's local reference images."""
from pathlib import Path
from PIL import Image,ImageDraw
from compose_head_r55 import panel,font
V=Path(__file__).resolve().parents[1];ROOT=V.parent

def run(tag='r56'):
    folder=V/'renders/head_r56';parent=V/'renders/head_r55'
    out=V/'renders';a=Image.new('RGB',(2040,1210),'#eeeeee');d=ImageDraw.Draw(a)
    d.text((20,10),'r56 · 灯口曲线、薄翻边、上眉折面及侧接缝',font=font(32),fill='#151515')
    for i,t in enumerate(['参考图','本轮开始 r54','当前 r56']):d.text((680*i+20,66),t,font=font(26),fill='#222222')
    panel(a,ROOT/'references/3d/Suzuki_GSX250R_2023_1000_0010.jpg',(330,200,670,440),(10,110,660,460))
    panel(a,parent/'r54_front.png',(125,295,975,895),(690,110,660,460))
    panel(a,folder/(tag+'_front.png'),(125,295,975,895),(1370,110,660,460))
    panel(a,ROOT/'references/3d/Suzuki_GSX250R_2023_1000_0011.jpg',(175,100,625,550),(10,590,660,530))
    panel(a,parent/'r54_left.png',(100,100,1050,1050),(690,590,660,530))
    panel(a,folder/(tag+'_left.png'),(100,100,1050,1050),(1370,590,660,530))
    d.text((20,1145),'改前/改后相机与灰模显示一致；参考相机未精确标定，全角度 1:1 仍未通过。',font=font(23),fill='#555555')
    a.save(out/'r56_head_comparison.jpg',quality=94)
    a=Image.new('RGB',(1800,2460),'#eeeeee');d=ImageDraw.Draw(a)
    specs=[('front','正面'),('left','左前'),('right','右前'),('left_side','左侧'),('right_side','右侧'),('top','俯斜'),('cockpit','驾驶位'),('optics','灯碗：临时隐藏透镜'),('reference_front','参考方向：整车前侧'),('reference_rear','参考方向：整车后侧')]
    d.text((20,12),'r56 · 保存源回读后的十视图检查',font=font(30),fill='#151515')
    for i,(key,title) in enumerate(specs):
        x=600*(i%3);y=65+590*(i//3)
        d.text((x+16,y),title,font=font(23),fill='#222222')
        panel(a,folder/(tag+'_'+key+'.png'),None,(x+5,y+35,590,550))
    d.text((620,1900),'形体检查不等于参考匹配通过。',font=font(28),fill='#333333')
    d.text((620,1950),'光学曲面、上眉外侧拐点和驾驶位内衬仍待精校。',font=font(23),fill='#555555')
    a.save(out/'r56_head_all_angles.jpg',quality=94)
    return [out/'r56_head_comparison.jpg',out/'r56_head_all_angles.jpg']

if __name__=='__main__':
    for p in run():print(p)
