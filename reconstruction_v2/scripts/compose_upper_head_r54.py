"""Lay out unaltered fixed-camera Blender renders for local visual review."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

V = Path(__file__).resolve().parents[1]
OUT = V / 'renders'
FONT = 'C:/Windows/Fonts/msyh.ttc'

def font(size):
    return ImageFont.truetype(FONT, size)

def run():
    board = Image.new('RGB', (1560, 1650), '#eeeeee')
    draw = ImageDraw.Draw(board)
    draw.text((24, 16), 'r54 · 风挡下座与上眉折面', font=font(32), fill='#151515')
    draw.text((24, 62), '固定视角 / 相同灰模显示；上：俯斜角度，下：侧面', font=font(21), fill='#555555')
    for row, view in enumerate(['user_oblique', 'side']):
        for col, (tag, label) in enumerate([('r53', '修改前 r53'), ('r54', '修改后 r54')]):
            x, y = 12 + 780 * col, 112 + 754 * row
            draw.text((x + 12, y), label, font=font(26), fill='#222222')
            im = Image.open(OUT / 'upper_head_r54' / (tag + '_' + view + '.png')).convert('RGB')
            # Identical rectangular crops preserve the before/after camera relationship.
            im = im.crop((50, 160, 1050, 1090))
            im = ImageOps.contain(im, (756, 700))
            board.paste(im, (x, y + 42))
    draw.text((24, 1615), '局部结构修正；主灯比例、灯碗与整车形似仍未达到 1:1。', font=font(20), fill='#555555')
    path = OUT / 'r54_upper_head_comparison.jpg'
    board.save(path, quality=94)
    return path

if __name__ == '__main__':
    print(run())
