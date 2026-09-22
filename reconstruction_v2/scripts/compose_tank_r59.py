"""Compose local reference/review boards from actual Blender renders only."""
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont

V = Path(__file__).resolve().parents[1]
R = V / 'renders/tank_r59'
FONT = 'C:/Windows/Fonts/msyh.ttc'


def font(size):
    return ImageFont.truetype(FONT, size)


def paste_fit(board, path, box, crop=None):
    im = Image.open(path).convert('RGB')
    if crop:
        im = im.crop(crop)
    im = ImageOps.contain(im, (box[2] - box[0], box[3] - box[1]))
    board.paste(im, (box[0] + (box[2] - box[0] - im.width) // 2,
                     box[1] + (box[3] - box[1] - im.height) // 2))


def run():
    a = Image.new('RGB', (1800, 1410), 'white')
    d = ImageDraw.Draw(a)
    d.text((28, 16), '油箱改前 / 改后 · 同一相机与灰模光照', fill='#222222', font=font(30))
    keys = [('side', '侧面：冠部与斜向折线'), ('top', '俯视：肩宽与前后收束'), ('context_rear', '装车：肩部、膝窝与盖口')]
    for row, rev in enumerate(['r58', 'r59']):
        y = 70 + row * 640
        for col, (key, title) in enumerate(keys):
            x = col * 600
            d.text((x + 20, y), ('改前 r58  ' if row == 0 else '改后 r59  ') + title,
                   fill='#444444', font=font(21))
            paste_fit(a, R / f'{rev}_{key}.png', (x, y + 38, x + 600, y + 638))
    d.text((28, 1370), '原文件直接修改；检查相机用于版本对照，未作参考图精确标定。', fill='#666666', font=font(22))
    a.save(V / 'renders/r59_tank_before_after.jpg', quality=96)

    a = Image.new('RGB', (1800, 1390), 'white')
    d = ImageDraw.Draw(a)
    d.text((28, 16), '油箱八视角检查 · 保存源 r59', fill='#222222', font=font(30))
    keys = ['context_side', 'context_rear', 'context_front', 'side', 'front', 'rear', 'top', 'rider']
    labels = ['装车侧面', '装车斜后方', '装车斜前方', '独立侧面', '独立斜前方', '独立斜后方', '独立俯视', '骑手方向']
    for i, (key, label) in enumerate(zip(keys, labels)):
        x = (i % 4) * 450; y = 70 + (i // 4) * 640
        d.text((x + 16, y), label, fill='#444444', font=font(23))
        paste_fit(a, R / f'r59_{key}.png', (x, y + 45, x + 450, y + 610))
    d.text((28, 1345), '真实 Blender 灰模检查；形似与实测尺寸尚未验收为 1:1。', fill='#666666', font=font(22))
    a.save(V / 'renders/r59_tank_review.jpg', quality=96)

    a = Image.new('RGB', (1600, 1110), 'white')
    d = ImageDraw.Draw(a)
    d.text((28, 16), '参考图与当前油箱 · 观察折面关系（视角不完全相同）', fill='#222222', font=font(28))
    ref = V.parent / 'references/3d'
    for row, (name, crop, view) in enumerate([
        ('Suzuki_GSX250R_2023_1000_0003.jpg', (450, 200, 680, 385), 'front'),
        ('Suzuki_GSX250R_2023_1000_0004.jpg', (520, 205, 775, 390), 'rear')
    ]):
        y = 70 + row * 495
        d.text((25, y), '参考 ' + name[-8:-4] + '（原图局部）', fill='#444444', font=font(23))
        d.text((825, y), '当前 r59', fill='#444444', font=font(23))
        paste_fit(a, ref / name, (20, y + 40, 780, y + 475), crop)
        paste_fit(a, R / f'r59_{view}.png', (820, y + 40, 1580, y + 475))
    d.text((28, 1070), '局部放大仅作形状参考；未宣称投影一致或毫米级还原。', fill='#666666', font=font(22))
    a.save(V / 'renders/r59_tank_reference.jpg', quality=96)


if __name__ == '__main__':
    run()
