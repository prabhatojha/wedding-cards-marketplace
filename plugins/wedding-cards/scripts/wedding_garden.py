"""Garden-theme invitation: sage envelope, wax seal, card rises out. 5 s, 24 fps, 1080x1920.
usage: python3 wedding_garden.py             all frames + mp4
       python3 wedding_garden.py 0 40 119    only those frames
"""
import os, shutil, subprocess, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

TEXT = dict(top='SAVE THE DATE', bride='Aanya', groom='Arjun',
            invite='are getting married\nand would love to have you there',
            date='14 · 02 · 2027', day='SUNDAY, SIX IN THE EVENING', place='The Garden Palace, Jaipur')

W, H, FPS, N, S = 1080, 1920, 24, 120, 2
EL, ET, EW, EH = 150, 700, 780, 1060          # envelope
CW, CH = 700, 990                             # card
FLAP = 525
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')
FRAMES = os.path.join(OUT, 'garden_frames')
FD = '/System/Library/Fonts/Supplemental/'
SAGE, SAGE_D, CREAM, INK, ROSE = (126, 146, 116), (98, 118, 92), (251, 246, 238), (66, 74, 58), (176, 92, 96)

def font(name, size, index=0):
    return ImageFont.truetype(FD + name, size * S, index=index)

def paper(w, h, rgb, grain, seed):
    r = np.random.RandomState(seed)
    soft = Image.fromarray((r.rand(h // 30 + 1, w // 30 + 1) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    a = np.array(rgb, np.float32) + (r.randn(h, w) * grain + (np.asarray(soft, np.float32) - 128) / 128 * grain)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')

# ---- watercolour botanicals
def wash(im, pts, rgb, alpha, blur=1.2):
    """one translucent watercolour shape, slightly soft, with a darker rim"""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    pad = 8 * S
    x0, y0 = int(min(xs) - pad), int(min(ys) - pad)
    m = Image.new('L', (int(max(xs) - x0 + pad), int(max(ys) - y0 + pad)), 0)
    d = ImageDraw.Draw(m)
    local = [(x - x0, y - y0) for x, y in pts]
    d.polygon(local, fill=alpha)
    d.line(local + local[:1], fill=min(255, alpha + 45), width=2 * S)
    m = m.filter(ImageFilter.GaussianBlur(blur * S))
    layer = Image.new('RGBA', m.size, rgb + (0,)); layer.putalpha(m)
    full = Image.new('RGBA', im.size, (0, 0, 0, 0)); full.paste(layer, (x0, y0))
    im.alpha_composite(full)

def leaf(im, x, y, ang, ln, wd, rgb, alpha):
    t = np.linspace(0, 1, 18)
    side = np.sin(np.pi * t) ** .8 * wd
    u = np.concatenate([t * ln, t[::-1] * ln]); v = np.concatenate([side, -side[::-1]])
    c, s = np.cos(ang), np.sin(ang)
    wash(im, [((x + a * c - b * s) * S, (y + a * s + b * c) * S) for a, b in zip(u, v)], rgb, alpha, .8)

def rose(im, x, y, r, seed, base):
    rg = np.random.RandomState(seed)
    for ring, n, sc, al in [(1.0, 7, 1.0, 140), (.68, 6, .9, 160), (.4, 5, .9, 185)]:
        off = rg.uniform(0, 6.3)
        for i in range(n):
            a = off + 2 * np.pi * i / n + rg.uniform(-.2, .2)
            cx, cy = x + np.cos(a) * r * ring * .5, y + np.sin(a) * r * ring * .5
            q = np.linspace(0, 2 * np.pi, 24)
            wob = 1 + rg.uniform(-.14, .14, 24)
            pr = r * ring * .55 * sc
            col = tuple(int(np.clip(v + (1 - ring) * -46 + rg.uniform(-10, 10), 0, 255)) for v in base)
            wash(im, [((cx + np.cos(k) * pr * j) * S, (cy + np.sin(k) * pr * j) * S) for k, j in zip(q, wob)], col, al)
    for _ in range(12):
        px, py = x + rg.uniform(-.14, .14) * r, y + rg.uniform(-.14, .14) * r
        ImageDraw.Draw(im).ellipse([(px - 2.5) * S, (py - 2.5) * S, (px + 2.5) * S, (py + 2.5) * S], fill=(196, 148, 76, 255))

def sprig(im, x, y, ang, ln, seed):
    rg = np.random.RandomState(seed)
    pts = [(x + np.cos(ang) * ln * t + np.cos(ang + 1.57) * 26 * np.sin(t * 3), y + np.sin(ang) * ln * t + np.sin(ang + 1.57) * 26 * np.sin(t * 3))
           for t in np.linspace(0, 1, 30)]
    ImageDraw.Draw(im).line([(a * S, b * S) for a, b in pts], fill=(118, 132, 96, 255), width=3 * S)
    for i in range(3, 30, 3):
        for side in (-1, 1):
            col = [(128, 150, 118), (150, 166, 134), (104, 130, 104)][rg.randint(3)]
            leaf(im, pts[i][0], pts[i][1], ang + side * rg.uniform(.6, 1.1), 66 * (1 - i / 45) * rg.uniform(.8, 1.15), 17 * (1 - i / 50), col, 175)

def bouquet(im, x, y, sx, sy, seed, k=1.0):
    base = np.arctan2(sy, sx)
    for i, (da, ln) in enumerate([(-.75, 300), (.75, 300), (-.2, 240), (.3, 210)]):
        sprig(im, x, y, base + da, ln * k, seed + i)
    rose(im, x + sx * 40 * k, y + sy * 40 * k, 92 * k, seed + 10, (226, 142, 140))
    rose(im, x + sx * 148 * k, y + sy * 8 * k, 56 * k, seed + 11, (240, 180, 160))
    rose(im, x + sx * 4 * k, y + sy * 150 * k, 50 * k, seed + 12, (244, 204, 180))

def spaced(d, cx, y, text, fnt, fill, gap):
    ws = [d.textlength(c, font=fnt) for c in text]
    x = cx * S - (sum(ws) + gap * S * (len(text) - 1)) / 2
    for c, wc in zip(text, ws):
        d.text((x, y * S), c, font=fnt, fill=fill, anchor='ls'); x += wc + gap * S

def make_card():
    im = paper(CW * S, CH * S, CREAM, 2.6, 1)
    bouquet(im, 40, 40, 1, 1, 3, .82)
    bouquet(im, CW - 18, CH - 18, -1, -1, 40, .5)
    d = ImageDraw.Draw(im)
    d.rectangle([22 * S, 22 * S, (CW - 22) * S, (CH - 22) * S], outline=(188, 150, 92, 255), width=3 * S)
    cx = CW / 2
    spaced(d, cx, 262, TEXT['top'], font('Didot.ttc', 30), INK, 7)
    script = font('SnellRoundhand.ttc', 126, 1)
    d.text((cx * S, 405 * S), TEXT['bride'], font=script, fill=ROSE, anchor='ms')
    d.text((cx * S, 480 * S), '&', font=font('SnellRoundhand.ttc', 62), fill=INK, anchor='ms')
    d.text((cx * S, 590 * S), TEXT['groom'], font=script, fill=ROSE, anchor='ms')
    for i, line in enumerate(TEXT['invite'].split('\n')):
        d.text((cx * S, (660 + i * 40) * S), line, font=font('Baskerville.ttc', 29, 2), fill=INK, anchor='ms')
    spaced(d, cx, 785, TEXT['date'], font('Didot.ttc', 50), INK, 3)
    spaced(d, cx, 830, TEXT['day'], font('Didot.ttc', 19), INK, 3)
    d.text((cx * S, 878 * S), TEXT['place'], font=font('Baskerville.ttc', 29), fill=INK, anchor='ms')
    return im

def make_bg():
    y, x = np.mgrid[0:H * S, 0:W * S].astype(np.float32)
    im = np.asarray(paper(W * S, H * S, (226, 217, 202), 3.2, 8), np.float32)[..., :3]
    light = 1.12 - .34 * np.clip((x * .5 + y) / (H * S * 1.25), 0, 1)
    im = Image.fromarray(np.clip(im * light[..., None], 0, 255).astype(np.uint8)).convert('RGBA')
    bouquet(im, 10, 30, 1, 1, 70, .95)
    bouquet(im, W - 10, H - 20, -1, -1, 90, 1.0)
    return im

def shape(size, pts, tex):
    m = Image.new('L', size, 0); ImageDraw.Draw(m).polygon(pts, fill=255)
    out = tex.copy(); out.putalpha(m); return out

def cast(canvas, layer, dx, dy, blur, alpha):
    """soft drop shadow of a layer, computed small for speed"""
    a = layer.getchannel('A').resize((layer.width // 8, layer.height // 8))
    a = a.filter(ImageFilter.GaussianBlur(blur * S / 8)).resize(layer.size, Image.BILINEAR)
    a = a.point(lambda v: v * alpha // 255)
    sh = Image.new('RGBA', layer.size, (52, 46, 34, 0)); sh.putalpha(a)
    sh = sh.transform(canvas.size, Image.AFFINE, (1, 0, -dx * S, 0, 1, -dy * S), Image.BILINEAR)
    canvas.alpha_composite(sh)

L, T, R, B = EL * S, ET * S, (EL + EW) * S, (ET + EH) * S
MID = (L + R) / 2
SIZE = (W * S, H * S)
ENV = paper(*SIZE, SAGE, 4.0, 3)
LINER = paper(*SIZE, (232, 196, 186), 3.0, 5)
for gy in range(12):
    for gx in range(9):
        leaf(LINER, 140 + gx * 100 + (gy % 2) * 50, 180 + gy * 100, -1.1, 46, 12, (150, 164, 128), 130)
BACK = shape(SIZE, [(L, T), (R, T), (R, B), (L, B)], LINER)
FRONT = shape(SIZE, [(L, T), (MID, T + 500 * S), (R, T), (R, B), (L, B)], ENV)
_d = ImageDraw.Draw(FRONT)
for a, b in [((L, B), (MID, T + 500 * S)), ((R, B), (MID, T + 500 * S))]:
    _d.line([a, b], fill=SAGE_D + (255,), width=3 * S)
_d.line([(L, T), (MID, T + 500 * S), (R, T)], fill=(164, 182, 152, 255), width=4 * S)
CARD, BG = make_card(), make_bg()

def make_seal():
    s = 210 * S
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    r = np.random.RandomState(6)
    q = np.linspace(0, 2 * np.pi, 80)
    wob = 1 + np.convolve(np.tile(r.uniform(-.14, .14, 80), 3), np.ones(7) / 7, 'same')[80:160]
    d.polygon([(s / 2 + np.cos(a) * s * .44 * w, s / 2 + np.sin(a) * s * .44 * w) for a, w in zip(q, wob)], fill=(154, 62, 68, 255))
    d.ellipse([s * .2, s * .2, s * .8, s * .8], fill=(172, 74, 78, 255), outline=(112, 36, 46, 255), width=5 * S)
    d.text((s / 2, s / 2), f"{TEXT['bride'][0]}&{TEXT['groom'][0]}", font=font('SnellRoundhand.ttc', 56, 1), fill=(250, 218, 200, 255), anchor='mm')
    return im
SEAL = make_seal()

def smooth(a, b, t):
    u = min(max((t - a) / (b - a), 0), 1)
    return u * u * u * (u * (u * 6 - 15) + 10)

def place(canvas, layer, cx, cy, scale):
    """layer centred on (cx, cy) in screen px, sub-pixel accurate"""
    k = 1 / scale
    canvas_layer = layer.transform(SIZE, Image.AFFINE,
                                   (k, 0, layer.width / 2 - cx * S * k, 0, k, layer.height / 2 - cy * S * k), Image.BICUBIC)
    cast(canvas, canvas_layer, 6, 20, 24, 110)
    canvas.alpha_composite(canvas_layer)

def flap(canvas, theta):
    tip = T + FLAP * S * np.cos(theta)
    tex = ENV if theta < np.pi / 2 else LINER
    pts = [(L, T), (R, T), (MID, tip)]
    if abs(tip - T) < 2:
        return
    lay = shape(SIZE, pts, tex)
    shade = int(110 * np.sin(theta) ** 2)
    if shade:
        dk = Image.new('RGBA', SIZE, (30, 30, 20, 0)); dk.putalpha(lay.getchannel('A').point(lambda v: v * shade // 255))
        lay.alpha_composite(dk)
    ImageDraw.Draw(lay).line([(L, T), (MID, tip), (R, T)], fill=(164, 182, 152, 255), width=4 * S)
    if theta < np.pi / 2:
        cast(canvas, lay, 0, 14, 16, 90)
    canvas.alpha_composite(lay)

def scene(t):
    canvas = BG.copy()
    theta = np.pi * smooth(.85, 2.05, t)
    rise = smooth(1.85, 3.15, t)
    come = smooth(3.0, 4.35, t)
    drop = smooth(3.0, 4.2, t) * 1500                      # envelope leaves downward
    env = Image.new('RGBA', SIZE, (0, 0, 0, 0))
    env.alpha_composite(BACK)
    if theta >= np.pi / 2:
        flap(env, theta)
    cy_in = ET + 40 + CH / 2                               # resting inside
    cy_out = 70 + CH / 2                                   # fully risen
    cy = cy_in + (cy_out - cy_in) * rise
    cy = cy + (H / 2 - cy) * come
    scale = 1 + .30 * come + .025 * smooth(4.0, 5.0, t)
    shifted = lambda im: im.transform(SIZE, Image.AFFINE, (1, 0, 0, 0, 1, -drop * S), Image.BILINEAR)
    if drop < 1490:
        e = shifted(env); cast(canvas, e, 8, 24, 30, 120); canvas.alpha_composite(e)
    place(canvas, CARD, W / 2, cy, scale)
    if drop < 1490:
        front = Image.new('RGBA', SIZE, (0, 0, 0, 0))
        front.alpha_composite(FRONT)
        if theta < np.pi / 2:
            flap(front, theta)
            pop = smooth(.45, .95, t)
            if pop < 1:
                k = 1 + .45 * pop
                seal = SEAL.resize((int(SEAL.width * k), int(SEAL.height * k)), Image.BICUBIC)
                seal.putalpha(seal.getchannel('A').point(lambda v: int(v * (1 - pop))))
                front.alpha_composite(seal, (int(MID - seal.width / 2), int(T + FLAP * S * np.cos(theta) - seal.height / 2)))
        canvas.alpha_composite(shifted(front))
    return canvas

def petals(img, t):
    r = np.random.RandomState(33)
    a = smooth(2.6, 3.8, t)
    if a <= 0:
        return
    lay = Image.new('RGBA', SIZE, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(30):
        side = -1 if i % 2 else 1                          # only at the margins, off the wording
        x = W / 2 + side * r.uniform(475, 545); y0, v, ph = r.uniform(-500, 1500), r.uniform(120, 240), r.uniform(0, 6.3)
        y = y0 + v * (t - 2.6)
        px = x + 22 * np.sin(t * 1.6 + ph)
        s, ang = r.uniform(12, 22), ph + t * r.uniform(-1.6, 1.6)
        sq = .35 + .65 * abs(np.cos(t * 1.8 + ph))
        q = np.linspace(0, 2 * np.pi, 20)
        u, w = s * np.cos(q), s * .6 * sq * np.sin(q)
        d.polygon([((px + a_ * np.cos(ang) - b * np.sin(ang)) * S, (y + a_ * np.sin(ang) + b * np.cos(ang)) * S) for a_, b in zip(u, w)],
                  fill=[(232, 150, 150), (244, 192, 172), (140, 160, 122)][i % 3] + (int(220 * a),))
    img.alpha_composite(lay)

def frame(i):
    t = i / FPS
    img = scene(t)
    petals(img, t)
    img.convert('RGB').resize((W, H), Image.LANCZOS).save(os.path.join(FRAMES, f'f{i:04d}.png'))
    return i

if __name__ == '__main__':
    os.makedirs(FRAMES, exist_ok=True)
    only = [int(a) for a in sys.argv[1:]]
    with Pool(min(6, os.cpu_count() or 2)) as pool:
        list(pool.imap_unordered(frame, only or range(N)))
    if not only:
        out = os.path.join(OUT, 'wedding_garden.mp4')
        subprocess.run([shutil.which('ffmpeg'), '-y', '-loglevel', 'error', '-framerate', str(FPS),
                        '-i', os.path.join(FRAMES, 'f%04d.png'), '-c:v', 'libx264', '-crf', '17',
                        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], check=True)
        print('saved', out)
