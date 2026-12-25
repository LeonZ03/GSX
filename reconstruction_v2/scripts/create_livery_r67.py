"""Editable stencil artwork and labels for the owner's photographed livery.

These are vector stencils/typography, not painted-over reference photographs.
Blender uses photo luminance only inside each stencil to recover exact marks.
"""
import json, html
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

V = Path(__file__).resolve().parents[1]
A = V / 'assets/livery_r67'
A.mkdir(parents=True, exist_ok=True)
FONT = 'C:/Windows/Fonts/arialbd.ttf'
BLACK = 'C:/Windows/Fonts/ariblk.ttf'
CN = 'C:/Windows/Fonts/msyhbd.ttc'

STENCILS = {
 'main_R': (62, [[(747,900),(1015,917),(1038,970),(1005,1039),(976,1070),(975,1225),(941,1210),(925,1090),(947,1037),(875,1034),(836,991),(742,978)], [(1033,857),(1095,864),(1093,907),(1031,898)]]),
 'main_L': (69, [[(702,780),(930,738),(957,790),(850,865),(704,886)],[(596,731),(660,720),(662,752),(597,760)],[(629,777),(765,733),(776,752),(636,794)],[(719,965),(900,929),(905,956),(729,993)]]),
 'seat_R': (62, [[(525,822),(743,834),(781,878),(726,929),(520,891)]]),
 'seat_L': (69, [[(937,627),(1122,675),(1119,732),(942,712)]]),
 'tail_R': (62, [[(294,796),(420,837),(414,879),(289,832)]]),
 'tail_L': (69, [[(1175,667),(1258,628),(1269,650),(1181,690)]]),
 'tank_R': (62, [[(631,744),(698,753),(714,809),(661,808)]]),
 'tank_L': (69, [[(972,580),(1008,562),(982,633),(945,642)]]),
 'trim_R': (62, [[(861,840),(902,845),(907,880),(866,882)]]),
 'trim_L': (69, [[(803,708),(835,710),(842,736),(811,738)]]),
}

def stencil(name, photo, polys):
 size = (1280,1706) if photo == 62 else (1706,1280)
 im=Image.new('RGBA',size,(0,0,0,0));d=ImageDraw.Draw(im)
 svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{size[0]}" height="{size[1]}" viewBox="0 0 {size[0]} {size[1]}">']
 for poly in polys:
  d.polygon(poly, fill='white')
  svg.append('<polygon fill="white" points="'+' '.join(f'{x},{y}' for x,y in poly)+'"/>')
 svg.append('</svg>')
 im.save(A/(name+'.png'));(A/(name+'.svg')).write_text('\n'.join(svg),encoding='utf-8')

def label(name,size,text,color=(245,245,242,255),bg=(0,0,0,0),font=FONT,border=None):
 im=Image.new('RGBA',size,bg);d=ImageDraw.Draw(im)
 if border:d.rounded_rectangle((5,5,size[0]-6,size[1]-6),radius=14,outline=border,width=6)
 f=ImageFont.truetype(font,220);b=d.textbbox((0,0),text,font=f)
 glyph=Image.new('RGBA',(b[2]-b[0]+6,b[3]-b[1]+6));gd=ImageDraw.Draw(glyph);gd.text((3-b[0],3-b[1]),text,font=f,fill=color)
 glyph.thumbnail((size[0]-35,size[1]-25),Image.Resampling.LANCZOS)
 im.alpha_composite(glyph,((size[0]-glyph.width)//2,(size[1]-glyph.height)//2));im.save(A/(name+'.png'))
 (A/(name+'.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size[0]} {size[1]}"><rect width="100%" height="100%" fill="rgb{bg[:3]}" fill-opacity="{bg[3]/255}"/><text x="50%" y="70%" text-anchor="middle" font-family="Arial" font-weight="bold" font-size="{int(size[1]*.65)}" fill="rgb{color[:3]}">{html.escape(text)}</text></svg>',encoding='utf-8')

def run():
 for name,(photo,polys) in STENCILS.items():stencil(name,photo,polys)
 for name,photo,polys in [
  ('tank_yellow_R',62,[[(691,769),(765,791),(711,799)]]),
  ('tank_yellow_L',69,[[(948,611),(978,620),(970,636)]]),
  ('lower_dark_R',62,[[(707,1124),(740,1154),(958,1223),(826,1248),(639,1215),(654,1175)]]),
  ('lower_white_R',62,[[(741,1158),(958,1224),(822,1231),(710,1209)]]),
  ('lower_yellow_R',62,[[(685,1154),(715,1157),(726,1169),(701,1199),(677,1197),(699,1179)]]),
  ('lower_dark_L',69,[[(711,951),(903,922),(917,958),(730,991)]]),
 ]:stencil(name,photo,polys)
 label('motul',(512,180),'MOTUL',bg=(205,18,34,255),font=BLACK)
 label('suzuki_white',(1024,220),'SUZUKI',font=BLACK)
 label('suzuki_black',(1024,220),'SUZUKI',color=(12,16,18,255),font=BLACK)
 label('dashboard_brand',(512,100),'SUZUKI',color=(180,192,195,255))
 label('engine_brand',(1024,180),'SUZUKI',color=(72,79,82,255),font=BLACK)
 # Generate a blank display plate for the source-only distribution.
 im=Image.new('RGBA',(1050,700),(232,177,27,255));d=ImageDraw.Draw(im)
 d.rounded_rectangle((16,16,1034,684),22,outline=(36,29,11,255),width=9)
 for x in [90,960]:d.ellipse((x-16,40,x+16,72),fill=(165,165,160,255))
 im.save(A/'plate.png')
 # Front stencil: yellow cheek triangles and the marks on the clear screen.
 im=Image.new('RGBA',(1024,1024));d=ImageDraw.Draw(im)
 for sg in [-1,1]:
  p=[(512+sg*205,594),(512+sg*320,616),(512+sg*408,756),(512+sg*277,722)]
  d.polygon(p,fill=(214,225,4,255))
 im.save(A/'nose_yellow.png')
 im=Image.new('RGBA',(1024,1024));d=ImageDraw.Draw(im)
 d.line([(394,748),(451,710),(474,728),(510,685),(548,728),(571,710),(631,748),(394,748)],fill=(218,222,222,255),width=7)
 for txt,y,sz in [('MOTOMOTOR',750,39),('SUZUKI',802,65)]:
  f=ImageFont.truetype(BLACK,sz);b=d.textbbox((0,0),txt,font=f);d.text(((1024-b[2])/2,y),txt,font=f,fill=(228,231,230,255))
 im.save(A/'windscreen_marks.png')
 im=Image.new('RGBA',(512,512),(0,0,0,0));d=ImageDraw.Draw(im)
 d.rounded_rectangle((30,90,482,390),12,fill=(239,233,208,255),outline=(24,24,20,255),width=5)
 d.rectangle((36,96,476,153),fill=(233,95,15,255))
 f=ImageFont.truetype(CN,29);d.text((215,104),'警告',font=f,fill='black')
 f=ImageFont.truetype(CN,18)
 for i,t in enumerate(['驾驶前请仔细阅读使用说明书','请佩戴安全头盔及防护装备','禁止使用含铅汽油','SUZUKI']):d.text((57,182+i*40),t,font=f,fill=(28,28,23,255))
 im.save(A/'tank_warning.png')
 manifest={'revision':'r67','reference_priority':'owner IMG','reference_images':{'62':'IMG/微信图片_20260918003717_62_97.jpg','69':'IMG/微信图片_20260918171132_69_97.jpg'},'stencils':STENCILS,'method':'Photo-projective alpha recovery inside editable vector stencils; clean pigment and PBR response, no environment RGB projected onto body.','limits':'Existing camera poses provisional. Obscured sticker lettering and back-side placements cannot be certified as pixel-identical.'}
 (A/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps({'assets':len(list(A.iterdir())),'folder':str(A)}))

if __name__=='__main__':run()
