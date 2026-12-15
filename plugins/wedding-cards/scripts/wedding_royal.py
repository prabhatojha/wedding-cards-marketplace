"""Luxury black / emerald / gold gatefold. 8 s, 30 fps, 1080x1920, slow opening.
Reuses the 3D door and ornament helpers from wedding.py.
usage: python3 wedding_royal.py             all frames + mp4
       python3 wedding_royal.py 0 60 239    only those frames
"""
import os, shutil, subprocess, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
import wedding as wd
from wedding import W, H, S, CW, CH, X0, Y0, font, paper, flower, vine, border, spaced, smooth

FPS, N = 30, 240
FRAMES = os.path.join(wd.OUT, 'royal_frames')
TEXT = dict(top='THE ROYAL WEDDING OF', bride='Aanya', groom='Arjun',
            invite='Together with our families, we invite you\nto celebrate our union',
            date='14 · 02 · 2027', day='SUNDAY  ·  SIX IN THE EVENING', place='The Garden Palace, Jaipur')
CHAMP = (238, 214, 156)

def gold(mask):
    """brushed champagne foil with an embossed edge"""
    w, h = mask.size
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    k = (.5 + .34 * np.sin((x + y * .55) / (150 * S)) + .16 * np.sin((x * .8 - y) / (47 * S)))[..., None]
    a = np.array((150, 108, 44), np.float32) * (1 - k) + np.array((250, 226, 160), np.float32) * k
    a += np.random.RandomState(3).randn(h, w)[..., None] * 5
    soft = np.asarray(mask.filter(ImageFilter.GaussianBlur(1.2 * S)), np.float32)
    emb = (soft - np.roll(np.roll(soft, 2 * S, 0), 2 * S, 1))[..., None]
    im = Image.fromarray(np.clip(a + emb * .55, 0, 255).astype(np.uint8)).convert('RGBA'); im.putalpha(mask)
    return im

def emboss(base, mask):
    lit = Image.new('RGBA', base.size, (0, 0, 0, 0))
    lit.putalpha(mask.filter(ImageFilter.GaussianBlur(3 * S)).point(lambda v: v * 3 // 5))
    base.alpha_composite(ImageChops.offset(lit, 3 * S, 4 * S))      # raised-foil shadow
    base.alpha_composite(gold(mask))

def damask(d, step, r, level):
    for j in range(int(CH / step) + 2):
        for i in range(int(CW / step) + 2):
            x, y = i * step + (j % 2) * step / 2, j * step
            d.polygon([(x * S, (y - step / 2) * S), ((x + step / 2) * S, y * S), (x * S, (y + step / 2) * S), ((x - step / 2) * S, y * S)], outline=level)
            flower(d, x, y, r, 6, 1)

def make_cover():
    im = paper(CW * S, CH * S, (17, 17, 19), 3.0, 12)
    tex = Image.new('L', im.size, 0); damask(ImageDraw.Draw(tex), 92, 24, 255)
    im.alpha_composite(gold(tex.point(lambda v: v * 22 // 100)))
    m = Image.new('L', im.size, 0); d = ImageDraw.Draw(m)
    border(d, CW, CH, 24, 7); border(d, CW, CH, 42, 2); border(d, CW, CH, 52, 1)
    for x, sx in ((72, 1), (CW - 72, -1)):
        for y, sy in ((72, 1), (CH - 72, -1)):
            vine(d, x, y, sx, sy, 240)
    emboss(im, m)
    return im, m

def make_lining():
    im = paper(CW * S, CH * S, (10, 52, 42), 3.0, 13)
    m = Image.new('L', im.size, 0); d = ImageDraw.Draw(m)
    damask(d, 100, 30, 255)
    m = m.point(lambda v: v * 55 // 100)
    border(ImageDraw.Draw(m), CW, CH, 24, 5)
    im.alpha_composite(gold(m))
    return im

def arch(d, inset, width):
    """palace-style pointed arch frame"""
    l, r, b, cx = inset, CW - inset, CH - inset, CW / 2
    pts = [(l, b), (l, 330)]
    for t in np.linspace(0, 1, 60):
        pts.append((l + (cx - l) * t, 330 - 230 * np.sin(t * np.pi / 2) ** .8 - (inset * -.35) - 40 * t ** 6))
    pts += [(CW - x, y) for x, y in pts[::-1]]
    pts.append(pts[0])
    d.line([(x * S, y * S) for x, y in pts], fill=255, width=width * S, joint='curve')

def make_inside():
    im = paper(CW * S, CH * S, (9, 40, 33), 2.6, 14)
    tex = Image.new('L', im.size, 0); damask(ImageDraw.Draw(tex), 110, 22, 255)
    im.alpha_composite(gold(tex.point(lambda v: v * 9 // 100)))
    m = Image.new('L', im.size, 0); d = ImageDraw.Draw(m)
    border(d, CW, CH, 24, 6); border(d, CW, CH, 40, 2)
    arch(d, 62, 4); arch(d, 76, 1)
    flower(d, CW / 2, 200, 58, 16, 2)
    for y in (738, 935):
        for a, b in ((215, 368), (432, 585)):
            d.line([(a * S, y * S), (b * S, y * S)], fill=255, width=2 * S)
        flower(d, CW / 2, y, 24, 8, 2)
    for x, sx in ((100, 1), (CW - 100, -1)):
        vine(d, x - sx * 8, CH - 92, sx, -1, 62)
    script = font('SnellRoundhand.ttc', 134, 1)
    d.text((CW / 2 * S, 468 * S), TEXT['bride'], font=script, fill=255, anchor='ms')
    d.text((CW / 2 * S, 558 * S), '&', font=font('SnellRoundhand.ttc', 70), fill=255, anchor='ms')
    d.text((CW / 2 * S, 688 * S), TEXT['groom'], font=script, fill=255, anchor='ms')
    spaced(d, CW / 2, 1015, TEXT['date'], font('Didot.ttc', 54), 255, 4)
    emboss(im, m)
    d = ImageDraw.Draw(im)
    spaced(d, CW / 2, 312, TEXT['top'], font('Didot.ttc', 26), CHAMP, 6)
    for i, line in enumerate(TEXT['invite'].split('\n')):
        d.text((CW / 2 * S, (810 + i * 44) * S), line, font=font('Baskerville.ttc', 31, 2), fill=(240, 232, 214), anchor='ms')
    spaced(d, CW / 2, 1066, TEXT['day'], font('Didot.ttc', 22), CHAMP, 3)
    d.text((CW / 2 * S, 1122 * S), TEXT['place'], font=font('Baskerville.ttc', 34), fill=(240, 232, 214), anchor='ms')
    return im, m

def make_medallion():
    s = 440
    m = Image.new('L', (s * S, s * S), 0); d = ImageDraw.Draw(m)
    c = s / 2
    for r, w in ((168, 6), (150, 2), (104, 3)):
        d.ellipse([(c - r) * S, (c - r) * S, (c + r) * S, (c + r) * S], outline=255, width=w * S)
    for i in range(36):
        a = 2 * np.pi * i / 36
        for r, pr in ((192, 7), (210, 3)):
            x, y = c + r * np.cos(a + (r > 200) * .087), c + r * np.sin(a + (r > 200) * .087)
            d.ellipse([(x - pr) * S, (y - pr) * S, (x + pr) * S, (y + pr) * S], fill=255)
    flower(d, c, c, 146, 32, 2)
    im = Image.new('RGBA', m.size, (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([(c - 150) * S, (c - 150) * S, (c + 150) * S, (c + 150) * S], fill=(14, 14, 16, 255))
    emboss(im, m)
    core = Image.new('L', m.size, 0); d = ImageDraw.Draw(core)
    ImageDraw.Draw(im).ellipse([(c - 102) * S, (c - 102) * S, (c + 102) * S, (c + 102) * S], fill=(9, 40, 33, 255))
    d.text((c * S, (c + 4) * S), f"{TEXT['bride'][0]} & {TEXT['groom'][0]}", font=font('SnellRoundhand.ttc', 76, 1), fill=255, anchor='mm')
    emboss(im, core)
    return im

def make_bg():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.exp(-(((x - W / 2) / 640) ** 2 + ((y - H * .46) / 1000) ** 2))[..., None]
    a = np.array((4, 5, 7), np.float32) * (1 - g) + np.array((58, 46, 30), np.float32) * g
    r = np.random.RandomState(4)
    a += r.randn(H, W)[..., None] * 1.1
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((W * S, H * S), Image.BICUBIC).convert('RGBA')

COVER, COVER_GOLD = make_cover()
LINING = make_lining()
INSIDE, INSIDE_GOLD = make_inside()
MEDAL, BG = make_medallion(), make_bg()
HALF = CW * S // 2
wd.DOORS = {-1: (COVER.crop((0, 0, HALF, CH * S)), LINING.crop((HALF, 0, CW * S, CH * S))),
            1: (COVER.crop((HALF, 0, CW * S, CH * S)), LINING.crop((0, 0, HALF, CH * S)))}

def sweep(canvas, mask, u, strength):
    """a soft bar of light crossing the gold, u goes 0 -> 1"""
    if not 0 < u < 1:
        return
    w, h = mask.width // 8, mask.height // 8
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    pos = -w * .6 + u * (w * 1.6 + h * .5)
    band = np.exp(-(((x + y * .5 - pos) / (w * .13)) ** 2)) * 255 * strength
    band = Image.fromarray(band.astype(np.uint8)).resize(mask.size, Image.BILINEAR)
    light = Image.new('RGBA', mask.size, (255, 248, 218, 0))
    light.putalpha(ImageChops.multiply(mask, band))
    canvas.alpha_composite(light, (X0 * S, Y0 * S))

def dust(img, t):
    """slow gold motes; brightness changes gently so nothing flickers"""
    r = np.random.RandomState(8)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(230):
        x, y, v, ph = r.uniform(0, W), r.uniform(0, H), r.uniform(8, 36), r.uniform(0, 6.3)
        size = r.uniform(1.0, 3.6) * (2.4 if i < 14 else 1)
        px, py = x + 18 * np.sin(t * .5 + ph), (y - v * t) % H
        inside = X0 - 20 < px < X0 + CW + 20 and Y0 < py < Y0 + CH
        al = (.45 + .4 * np.sin(t * 1.6 + ph)) * (.3 if inside else 1) * (.35 if i < 14 else 1)
        k = 4
        d.ellipse([px - size, py - size, px + size, py + size], fill=(255, 214, 138, int(255 * max(al, 0))))
    glow = lay.filter(ImageFilter.GaussianBlur(7))
    big = (W * S, H * S)
    img.alpha_composite(glow.resize(big, Image.BILINEAR))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(.7)).resize(big, Image.BICUBIC))

def frame(i):
    t = i / FPS
    canvas = BG.copy()
    theta = np.radians(163) * smooth(2.2, 6.4, t)
    spread = smooth(2.2, 4.6, t)
    wd.shadow(canvas, (X0 - 10, Y0 + 36, X0 + CW + 10, Y0 + CH + 52), 52, 215)
    canvas.alpha_composite(INSIDE, (X0 * S, Y0 * S))
    sweep(canvas, INSIDE_GOLD, (t - 5.7) / 1.9, .85)
    dark = int(185 * (1 - spread))
    if dark:
        canvas.alpha_composite(Image.new('RGBA', (CW * S, CH * S), (0, 0, 0, dark)), (X0 * S, Y0 * S))
    wd.door(canvas, -1, theta)
    wd.door(canvas, 1, theta)
    if theta == 0:
        sweep(canvas, COVER_GOLD, (t - .2) / 1.9, .9)
    go = smooth(1.5, 2.7, t)                               # medallion turns, lifts and melts away
    if go < 1:
        k = 1 + .28 * go
        med = MEDAL.rotate(75 * go, Image.BICUBIC)
        med = med.resize((int(med.width * k), int(med.height * k)), Image.BICUBIC)
        med.putalpha(med.getchannel('A').point(lambda v: int(v * (1 - go))))
        canvas.alpha_composite(med, (W * S // 2 - med.width // 2, H * S // 2 - med.height // 2))
    dust(canvas, t)
    z = 1 + .11 * smooth(2.6, 7.8, t)                      # very slow push-in
    w, h = W * S / z, H * S / z
    box = ((W * S - w) / 2, (H * S - h) / 2, (W * S + w) / 2, (H * S + h) / 2)
    img = canvas.convert('RGB').resize((W, H), Image.LANCZOS, box=box)
    fade = smooth(0, .7, t)
    if fade < 1:
        img = img.point(lambda v: int(v * fade))
    img.save(os.path.join(FRAMES, f'f{i:04d}.png'))
    return i

if __name__ == '__main__':
    os.makedirs(FRAMES, exist_ok=True)
    only = [int(a) for a in sys.argv[1:]]
    with Pool(min(6, os.cpu_count() or 2)) as pool:
        list(pool.imap_unordered(frame, only or range(N)))
    if not only:
        out = os.path.join(wd.OUT, 'wedding_royal.mp4')
        subprocess.run([shutil.which('ffmpeg'), '-y', '-loglevel', 'error', '-framerate', str(FPS),
                        '-i', os.path.join(FRAMES, 'f%04d.png'), '-c:v', 'libx264', '-crf', '17',
                        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], check=True)
        print('saved', out)
