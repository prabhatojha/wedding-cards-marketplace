"""Champagne silk drapes part to show embossed cotton paper. 8 s, 48 fps, 1080x1920 full screen.
usage: python3 wedding_silk.py             all frames + mp4
       python3 wedding_silk.py 0 150 383   only those frames
"""
import os, shutil, subprocess, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates

W, H, FPS, N = 1080, 1920, 48, 384
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'output'); FRAMES = os.path.join(OUT, 'silk_frames')
FD = '/System/Library/Fonts/Supplemental/'
TEXT = dict(top='TOGETHER WITH THEIR FAMILIES', bride='Aanya', groom='Arjun',
            invite=('request the pleasure of your company', 'at their wedding celebration'),
            date='SUNDAY  ·  14 FEBRUARY 2027', time='at six in the evening', place='The Garden Palace, Jaipur')
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)

def font(name, size, index=0):
    return ImageFont.truetype(FD + name, size * 2, index=index)
def noise(shape, sigma, seed):
    n = gaussian_filter(np.random.RandomState(seed).randn(*shape).astype(np.float32), sigma)
    return n / n.std()
def smooth(a, b, t):
    u = np.clip((t - a) / (b - a), 0, 1)
    return u * u * u * (u * (u * 6 - 15) + 10)
def rgb(*c):
    return np.array(c, np.float32) / 255
LIGHT = np.array((-.45, -.55, .70), np.float32); LIGHT /= np.linalg.norm(LIGHT)

def mask2x(draw):
    m = Image.new('L', (W * 2, H * 2), 0); draw(ImageDraw.Draw(m))
    return np.asarray(m.resize((W, H), Image.LANCZOS), np.float32) / 255

def spaced(d, cx, y, text, fnt, gap, fill=255):
    ws = [d.textlength(c, font=fnt) for c in text]
    x = cx * 2 - (sum(ws) + gap * 2 * (len(text) - 1)) / 2
    for c, w in zip(text, ws):
        d.text((x, y * 2), c, font=fnt, fill=fill, anchor='ls'); x += w + gap * 2

def bez(p0, p1, p2, n=60):
    s = np.linspace(0, 1, n)[:, None]
    return (1 - s) ** 2 * np.array(p0) + 2 * s * (1 - s) * np.array(p1) + s * s * np.array(p2)

def leaf(d, x, y, a, ln, wd):
    t = np.linspace(0, 1, 16); side = np.sin(np.pi * t) * wd
    u = np.concatenate([t * ln, t[::-1] * ln]); v = np.concatenate([side, -side[::-1]])
    d.polygon([((x + p * np.cos(a) - q * np.sin(a)) * 2, (y + p * np.sin(a) + q * np.cos(a)) * 2) for p, q in zip(u, v)], fill=255)

def blossom(d, x, y, r, rot):
    for i in range(5):
        a = rot + i * 2 * np.pi / 5
        t = np.linspace(0, 2 * np.pi, 30)
        u, v = r * .55 + r * .48 * np.cos(t), r * .4 * np.sin(t)
        d.polygon([((x + p * np.cos(a) - q * np.sin(a)) * 2, (y + p * np.sin(a) + q * np.cos(a)) * 2) for p, q in zip(u, v)], fill=255)
    d.ellipse([(x - r * .24) * 2, (y - r * .24) * 2, (x + r * .24) * 2, (y + r * .24) * 2], fill=0)
    d.ellipse([(x - r * .13) * 2, (y - r * .13) * 2, (x + r * .13) * 2, (y + r * .13) * 2], fill=255)

def garland(d, sx, sy, seed):
    """botanical spray growing from one corner"""
    r = np.random.RandomState(seed)
    ox, oy = (0 if sx > 0 else W), (0 if sy > 0 else H)
    for end, bend in [((430, 90), (200, 20)), ((80, 520), (20, 250)), ((270, 260), (180, 90))]:
        pts = bez((10, 10), bend, end)
        d.line([((ox + sx * x) * 2, (oy + sy * y) * 2) for x, y in pts], fill=255, width=7)
        for i in range(6, 60, 4):
            x, y = ox + sx * pts[i][0], oy + sy * pts[i][1]
            tang = np.array([sx, sy]) * (pts[min(i + 1, 59)] - pts[i - 1])
            a = np.arctan2(tang[1], tang[0])
            for side in (-1, 1):
                leaf(d, x, y, a + side * r.uniform(.6, 1.05), r.uniform(34, 62) * (1 - i / 110), r.uniform(9, 15))
        blossom(d, ox + sx * pts[-1][0], oy + sy * pts[-1][1], 24, r.uniform(0, 6))
    for x, y, rad in [(88, 92, 66), (222, 70, 40), (66, 232, 44), (170, 172, 28)]:
        blossom(d, ox + sx * x, oy + sy * y, rad, r.uniform(0, 6))

# ------------------------------------------------------------------ cotton paper with blind emboss and foil
def make_paper():
    fibre = noise((H, W), .7, 1) * .010 + noise((H, W), (1, 7), 2) * .004 + noise((H, W), (7, 1), 3) * .004
    cloud = noise((H, W), 24, 4) * .006
    def draw_emboss(d):
        for sx, sy, s in ((1, 1, 1), (-1, 1, 2), (1, -1, 3), (-1, -1, 4)):
            garland(d, sx, sy, s)
        for inset, wd in ((40, 10), (64, 4)):
            d.rectangle([inset * 2, inset * 2, (W - inset) * 2, (H - inset) * 2], outline=255, width=wd)
    em = mask2x(draw_emboss)
    height = gaussian_filter(em, 2.6) * 3.4 + gaussian_filter(em, 8) * 3 + fibre * 45
    gy, gx = np.gradient(height)
    nl = np.sqrt(gx * gx + gy * gy + 1)
    lam = (-gx * LIGHT[0] - gy * LIGHT[1] + LIGHT[2]) / nl
    tone = 1 + (lam - LIGHT[2]) * .42 + cloud + fibre * .5
    vig = 1 - .12 * smooth(.3, .75, np.hypot((XX - W / 2) / W, (YY - H / 2) / H))
    paper = rgb(249, 244, 235) * (tone * vig)[..., None]

    def draw_foil(d):
        cx = W / 2
        for i in range(12):                                   # small rosette
            a = i * np.pi / 6
            leaf(d, cx + 8 * np.cos(a), 372 + 8 * np.sin(a), a, 40, 8)
        spaced(d, cx, 508, TEXT['top'], font('Didot.ttc', 30), 6)
        script = font('SnellRoundhand.ttc', 178, 1)
        d.text((cx * 2, 725 * 2), TEXT['bride'], font=script, fill=255, anchor='ms')
        d.text((cx * 2, 836 * 2), '&', font=font('SnellRoundhand.ttc', 90), fill=255, anchor='ms')
        d.text((cx * 2, 1000 * 2), TEXT['groom'], font=script, fill=255, anchor='ms')
        for yy in (1070, 1330):
            for a, b in ((330, 505), (575, 750)):
                d.line([(a * 2, yy * 2), (b * 2, yy * 2)], fill=255, width=4)
            d.polygon([(cx * 2, (yy - 11) * 2), ((cx + 11) * 2, yy * 2), (cx * 2, (yy + 11) * 2), ((cx - 11) * 2, yy * 2)], fill=255)
        for i, line in enumerate(TEXT['invite']):
            d.text((cx * 2, (1148 + i * 58) * 2), line, font=font('Baskerville.ttc', 40, 2), fill=255, anchor='ms')
        spaced(d, cx, 1428, TEXT['date'], font('Didot.ttc', 40), 3)
        d.text((cx * 2, 1488 * 2), TEXT['time'], font=font('Baskerville.ttc', 36, 2), fill=255, anchor='ms')
        d.text((cx * 2, 1562 * 2), TEXT['place'], font=font('Baskerville.ttc', 44), fill=255, anchor='ms')
    fm = mask2x(draw_foil)
    press = gaussian_filter(fm, 1.1)                          # letterpress bite
    py, px = np.gradient(press * 3)
    bite = np.clip((px * LIGHT[0] + py * LIGHT[1]), -.5, .5)
    k = (.5 + .5 * np.sin((XX + YY * .6) / 120))[..., None]
    gold = rgb(134, 94, 40) * (1 - k) + rgb(186, 142, 70) * k
    paper = paper * (1 + bite * .22 * (1 - fm))[..., None]
    paper = paper * (1 - fm[..., None]) + gold * (1 + bite * .5)[..., None] * fm[..., None]
    return np.clip(paper, 0, 1).astype(np.float32), fm

# ------------------------------------------------------------------ silk
def make_embroidery():
    """gold stitching carried by the fabric: borders, sprays and the split monogram"""
    def draw(d):
        garland(d, 1, 1, 7); garland(d, -1, 1, 8); garland(d, 1, -1, 9); garland(d, -1, -1, 10)
        for inset, wd in ((34, 7), (52, 3)):
            d.rectangle([inset * 2, inset * 2, (W - inset) * 2, (H - inset) * 2], outline=255, width=wd)
    m = mask2x(draw)
    stitch = .78 + .22 * np.sin((XX + YY) * 1.7)
    words = mask2x(lambda d: (spaced(d, W / 2, 470, 'THE WEDDING OF', font('Didot.ttc', 46), 10),
                              d.text((W, 640 * 2), f"{TEXT['bride']} & {TEXT['groom']}", font=font('SnellRoundhand.ttc', 112, 1),
                                     fill=255, anchor='ms', stroke_width=2, stroke_fill=255)))
    return np.stack([m * stitch * .85, words]).astype(np.float32)

def make_brooch():
    """domed gold heart that clasps the two silks"""
    cx, cy, hw = W / 2, 980, 165
    t = np.linspace(0, 2 * np.pi, 240)
    hx = cx + 16 * np.sin(t) ** 3 * hw / 16
    hy = cy - (13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t) + 2.5) * hw / 16
    m = mask2x(lambda d: d.polygon([(x * 2, y * 2) for x, y in zip(hx, hy)], fill=255))
    txt = mask2x(lambda d: d.text((cx * 2, (cy - 18) * 2), f"{TEXT['bride'][0]}&{TEXT['groom'][0]}",
                                  font=font('SnellRoundhand.ttc', 100, 1), fill=255, anchor='mm', stroke_width=2, stroke_fill=255))
    dome = np.sqrt(np.clip(gaussian_filter(m, 26), 0, 1)) * 60 * gaussian_filter(m, 1) + gaussian_filter(txt, 1.5) * 7
    gy, gx = np.gradient(dome)
    nl = np.sqrt(gx * gx + gy * gy + 1)
    lam = np.clip((-gx * LIGHT[0] - gy * LIGHT[1] + LIGHT[2]) / nl, 0, 1)
    a = np.clip(lam, 0, 1)[..., None]
    col = rgb(96, 62, 22) + (rgb(226, 184, 100) - rgb(96, 62, 22)) * a + (lam ** 24)[..., None] * rgb(255, 240, 196) * .8
    col = np.where((txt > .5)[..., None], col * .62, col)
    im = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).convert('RGBA')
    im.putalpha(Image.fromarray((m * 255).astype(np.uint8)))
    return im

PAPER, FOIL = make_paper()
EMB = make_embroidery()
BROOCH = make_brooch()
BX = BROOCH.getbbox()
BCUT = BROOCH.crop(BX)
WRINKLE = noise((H, W), (60, 16), 11)
FINE = noise((H, W), .6, 12)

def drape(side, t):
    """one silk panel. returns (alpha, colour). side -1 left, +1 right"""
    x = XX if side < 0 else W - 1 - XX                        # distance from the outer edge
    lag = (np.sqrt((YY - 1000) ** 2 + 420 ** 2) - 420) / H                                # the pull starts at the clasp and spreads
    op = smooth(1.9 + lag * 1.1, 4.9 + lag * 1.5, t)
    swell = np.sin(np.pi * np.clip(op, 0, 1))
    edge = (W / 2 + 14) - (W / 2 + 130) * op + swell * (70 * np.sin(YY / 330 + 1.2 + t * .9) + 110 * (YY / H - .45))
    edge = np.maximum(edge, -60).astype(np.float32)
    u = np.clip(x / np.maximum(edge + 60, 1), 0, 1.2)          # fabric coordinate, bunches as it gathers
    squeeze = np.clip(1 - (edge + 60) / (W / 2 + 74), 0, 1)
    sway = .45 * np.sin(t * 1.25 + YY / 420) + .25 * np.sin(t * .8 - YY / 210)
    wr = WRINKLE
    ph = 1.7 if side > 0 else 0.0
    z = ((24 + 58 * squeeze) * np.sin(2 * np.pi * 2.1 * u + .9 * np.sin(YY / 520 + ph) + sway * .7 + ph)
         + (6 + 30 * squeeze) * np.sin(2 * np.pi * 4.6 * u - 1.4 * np.sin(YY / 390) - sway + ph * 2)
         + (1 + 11 * squeeze) * np.sin(2 * np.pi * 9.3 * u + YY / 160 + sway * 1.6)
         + 7 * np.sin((YY + 220 * u) / 135 + t * 1.1 + ph) * (.4 + .6 * u)
         + wr * .35 - 26 * np.exp(-((edge - x) / 26.0) ** 2))  # rolled hem
    z = z.astype(np.float32)
    gy, gx = np.gradient(z)
    if side > 0:
        pass                                                  # x already mirrored, gradient is in screen space
    nl = np.sqrt(gx * gx + gy * gy + 1)
    nx, ny, nz = -gx / nl, -gy / nl, 1 / nl
    lam = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
    hx, hy, hz = LIGHT[0], LIGHT[1], LIGHT[2] + 1
    hn = np.sqrt(hx * hx + hy * hy + hz * hz)
    nh = np.clip((nx * hx + ny * hy * .35 + nz * hz) / hn, 0, 1)   # stretched along the weave
    valley = np.clip(.5 + z / 150, 0, 1)
    base = rgb(150, 112, 96) + (rgb(243, 224, 204) - rgb(150, 112, 96)) * np.clip(lam * 1.08, 0, 1)[..., None] ** 1.35
    col = base * (.82 + .26 * valley)[..., None]
    col += (nh ** 22)[..., None] * rgb(255, 247, 232) * .30 + (nh ** 7)[..., None] * rgb(255, 214, 196) * .14
    tu = np.clip(x / np.maximum(edge, 1) * (W / 2 + 14), 0, W / 2 + 40)               # texture follows the cloth
    tx = tu if side < 0 else W - 1 - tu
    emb = map_coordinates(EMB[0], [YY, tx], order=1)[..., None]
    words = map_coordinates(EMB[1], [YY, tx], order=1)[..., None]
    goldlit = rgb(120, 82, 34) + (rgb(232, 196, 120) - rgb(120, 82, 34)) * np.clip(lam, 0, 1)[..., None] + (nh ** 20)[..., None] * .5
    col = col * (1 - emb) + goldlit * emb
    col = col * (1 - words) + rgb(128, 86, 36) * (.75 + .45 * np.clip(lam, 0, 1))[..., None] * words
    col += (FINE * .008 + np.sin(tu * 2.3) * .006 + np.sin(YY * 2.1) * .005)[..., None]
    alpha = np.clip(edge - x + .5, 0, 1)
    hem = np.exp(-((edge - 9 - x) / 2.2) ** 2)[..., None]
    col = col * (1 - hem * .75) + rgb(214, 172, 100) * hem * .75
    return alpha.astype(np.float32), np.clip(col, 0, 1).astype(np.float32)

def frame(i):
    t = i / FPS
    img = PAPER.copy()
    sweep = smooth(5.6, 7.6, t)                                # light travelling over the foil
    if 0 < sweep < 1:
        band = np.exp(-((XX + YY * .45 - (-300 + sweep * 2400)) / 130) ** 2) * FOIL
        img = img + (rgb(255, 240, 196) - img) * (band * .85)[..., None]
    if t < 7.0:
        left, right = drape(-1, t), drape(1, t)
        cover = np.maximum(left[0], right[0])
        sh = np.asarray(Image.fromarray((cover * 255).astype(np.uint8)).resize((270, 480), Image.BILINEAR)
                        .filter(ImageFilter.GaussianBlur(11)).resize((W, H), Image.BILINEAR), np.float32) / 255
        sh = np.roll(sh, 26, 0)
        lit = smooth(1.9, 5.0, t)
        img = img * (1 - sh * .42 - .12 * (1 - lit))[..., None]
        for alpha, col in (left, right):
            img = img + (col - img) * alpha[..., None]
    out = Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8)).convert('RGBA')
    go = float(smooth(1.3, 2.3, t))                            # heart clasp lifts away
    if go < 1:
        k = 1 + .22 * go
        heart = BCUT.resize((int(BCUT.width * k), int(BCUT.height * k)), Image.BICUBIC)
        a = heart.getchannel('A')
        heart.putalpha(a.point(lambda v: int(v * (1 - go))))
        cx, cy = (BX[0] + BX[2]) // 2, (BX[1] + BX[3]) // 2 - int(90 * go)
        shadow = Image.new('RGBA', heart.size, (70, 40, 26, 0)); shadow.putalpha(a.point(lambda v: int(v * .4 * (1 - go))))
        pad = Image.new('RGBA', (heart.width + 80, heart.height + 80), (0, 0, 0, 0)); pad.paste(shadow, (40, 40))
        out.alpha_composite(pad.filter(ImageFilter.GaussianBlur(14)), (cx - pad.width // 2 + 10, cy - pad.height // 2 + 22))
        out.alpha_composite(heart, (cx - heart.width // 2, cy - heart.height // 2))
    z = 1 + .045 * float(smooth(3.5, 8.0, t))                  # gentle push-in
    box = (W / 2 * (1 - 1 / z), H / 2 * (1 - 1 / z), W / 2 * (1 + 1 / z), H / 2 * (1 + 1 / z))
    out.convert('RGB').resize((W, H), Image.BICUBIC, box=box).save(os.path.join(FRAMES, f'f{i:04d}.png'), compress_level=1)
    return i

if __name__ == '__main__':
    os.makedirs(FRAMES, exist_ok=True)
    only = [int(a) for a in sys.argv[1:]]
    with Pool(min(6, os.cpu_count() or 2)) as pool:
        list(pool.imap_unordered(frame, only or range(N)))
    if not only:
        out = os.path.join(OUT, 'wedding_silk.mp4')
        subprocess.run([shutil.which('ffmpeg'), '-y', '-loglevel', 'error', '-framerate', str(FPS),
                        '-i', os.path.join(FRAMES, 'f%04d.png'), '-c:v', 'libx264', '-crf', '17',
                        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], check=True)
        print('saved', out)
