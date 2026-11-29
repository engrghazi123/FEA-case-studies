"""Combines three Abaqus pictures from post_figures/ into figures/tower_buckle_and_collapse.png.
Usage: python make_tower_picture.py post_figures figures/tower_buckle_and_collapse.png (needs Pillow, numpy)."""
import numpy as np, sys
from PIL import Image, ImageDraw, ImageFont
P = sys.argv[1]; OUT = sys.argv[2]
def trim(path, pad=20):
    im = Image.open(path).convert('RGB'); a = np.array(im).astype(int)
    m = (a.max(2) - a.min(2)) > 30
    ys, xs = np.where(m)
    return im.crop((max(xs.min()-pad,0), max(ys.min()-pad,0), min(xs.max()+pad,a.shape[1]), min(ys.max()+pad,a.shape[0])))
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
f_t, f_s, f_l, f_lb, f_n = ImageFont.truetype(FB, 46), ImageFont.truetype(F, 26), ImageFont.truetype(F, 26), ImageFont.truetype(FB, 28), ImageFont.truetype(F, 22)
INK, INK2 = (25,25,25), (102,102,102)
W, H = 1080, 1350
c = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(c)
d.text((44, 34), 'Where the tower buckles', font=f_t, fill=INK)
d.text((44, 98), '8-MW tower segment, Abaqus, load case LC1 (bending + compression)', font=f_s, fill=INK2)

tower = trim(P + '/lba_LC1_mode1_iso.png')
mode = trim(P + '/lba_LC1_mode1_close_side.png')
coll = trim(P + '/gmnia_LC1_C_after_close_iso.png')

top, bottom = 170, 1240
# left: whole tower
th = bottom - top - 60
tw = int(tower.width * th / tower.height)
tower = tower.resize((tw, th), Image.LANCZOS)
lx = 60
c.paste(tower, (lx, top + 60))
d.text((lx - 16, top), '1  Whole tower', font=f_lb, fill=INK)
d.text((lx - 16, top + 30), '35.9 m', font=f_l, fill=INK2)
# right column: two panels
rx, rw = 330, W - 330 - 40
ph = (bottom - top - 40) // 2
for k, (img, t1, t2) in enumerate([
        (mode, '2  The buckling shape', 'first buckling mode, 8.1 m above the base;\nused as the dent shape (drawn 300 x larger)'),
        (coll, '3  Collapse, class C dent (7.4 mm)', 'after the peak load of 0.82 x design load\nthe wall folds (true scale)')]):
    y0 = top + k * (ph + 40)
    d.text((rx, y0), t1, font=f_lb, fill=INK)
    d.multiline_text((rx, y0 + 36), t2, font=f_l, fill=INK2, spacing=4)
    box_h = ph - 110
    s = min(rw / img.width, box_h / img.height)
    im2 = img.resize((int(img.width * s), int(img.height * s)), Image.LANCZOS)
    c.paste(im2, (rx + (rw - im2.width) // 2, y0 + 110))
# marker on the whole tower at the buckle height (y = 8138 of 35858 mm from the base)
yb = top + 60 + th - int(th * 8138 / 35858)
d.line((lx + tw + 6, yb, lx + tw + 40, yb), fill=(236,70,71), width=4)
d.text((lx + tw + 46, yb - 16), '2', font=f_lb, fill=(236,70,71))
d.multiline_text((44, 1254), 'Colour = size of the displacement (blue = small, red = large).\n'
                 'Picture 3: no self-contact is modelled, so the folded wall passes through itself.\n'
                 'All load factors within 0.35 % of Sadowski & Seidel (2023).',
                 font=f_n, fill=INK2, spacing=4)
c.save(OUT)
print('saved', OUT)
