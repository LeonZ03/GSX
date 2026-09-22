"""Lay out actual saved-source renders; no synthesized model imagery."""
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont
V=Path(__file__).resolve().parents[1]
FONT='C:/Windows/Fonts/msyh.ttc'

def run():
    f=ImageFont.truetype(FONT,29);small=ImageFont.truetype(FONT,24)
    board=Image.new('RGB',(1800,1910),'white');d=ImageDraw.Draw(board)
    d.text((28,15),'车头接缝修正｜相同检查角度',font=f,fill='#202830')
    d.text((28,56),'左：修改前 r57    右：保存后 r58；下方仍保留前叉活动空间',font=small,fill='#58616a')
    for row,key in enumerate(['low_front','under']):
        for col,tag in enumerate(['r57','r58']):
            p=V/'renders/seam_r58'/(tag+'_'+key+'.png')
            im=ImageOps.contain(Image.open(p).convert('RGB'),(890,870))
            x=col*900;y=110+row*900
            d.text((x+20,y),('修改前' if col==0 else '修改后')+' · '+('前侧仰视' if row==0 else '接边底面'),font=small,fill='#202830')
            board.paste(im,(x+(900-im.width)//2,y+35))
    board.save(V/'renders/r58_seam_before_after.jpg',quality=95)
    views=['low_front','low_side','under','right_low','side','oblique','front','top']
    allview=Image.new('RGB',(2400,1270),'white');d=ImageDraw.Draw(allview)
    for i,key in enumerate(views):
        im=ImageOps.contain(Image.open(V/'renders/seam_r58'/('r58_'+key+'.png')).convert('RGB'),(600,600))
        x=(i%4)*600;y=(i//4)*635
        allview.paste(im,(x,y+30));d.text((x+12,y+2),key,font=small,fill='#202830')
    allview.save(V/'renders/r58_seam_review.jpg',quality=94)

if __name__=='__main__':run()
