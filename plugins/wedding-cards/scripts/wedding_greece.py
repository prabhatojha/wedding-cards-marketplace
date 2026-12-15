"""Santorini: full-screen Aegean-blue doors open from the centre, the camera walks
through to a golden-hour caldera. 8 s, 30 fps, 1080x1920.
usage: python3 wedding_greece.py             all frames + mp4
       python3 wedding_greece.py 0 75 239    only those frames
"""
import os, shutil, subprocess, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import map_coordinates
from lib import fbm, sm, C
from wedding import coeffs, smooth

W, H, FPS, N, S = 1080, 1920, 30, 240, 2
HOR = 1150
SUN = (330, 1085)
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'output'); FRAMES = os.path.join(OUT, 'greece_frames')
FD = '/System/Library/Fonts/Supplemental/'
TEXT = dict(top='TWO HEARTS · ONE ODYSSEY', bride='Aanya', groom='Arjun',
            date='14 · 02 · 2027', day='SUNDAY AT SUNSET', place='Oia, Santorini')

def font(name, size, index=0):
    return ImageFont.truetype(FD + name, int(size * S), index=index)
def blank():
    return Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
def P(pts):
    return [(x * S, y * S) for x, y in pts]
def ramp(t, stops):
    xs = [s[0] for s in stops]; cols = np.array([C(s[1]) for s in stops])
    return np.stack([np.interp(t, xs, cols[:, i]) for i in range(3)], -1).astype(np.float32)
def img8(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
def radial(cx, cy, rx, ry, col, strength, size=(W, H)):
    y, x = np.mgrid[0:size[1], 0:size[0]].astype(np.float32)
    a = np.exp(-(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)) * strength
    im = Image.new('RGBA', size, col + (0,)); im.putalpha(img8(a)); return im

# ------------------------------------------------------------------ sky and sea
def make_sky():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    sky = ramp(y / HOR, [(0, '10285c'), (.3, '2f5c9c'), (.55, '8a93bd'), (.72, 'e9a79a'), (.87, 'ffc476'), (1, 'ffe3a0')])
    d = np.hypot(x - SUN[0], (y - SUN[1]) * 1.4)
    sky = 1 - (1 - sky) * (1 - C('ffd27a') * (np.exp(-(d / 380) ** 2) * .7)[..., None])
    depth = np.clip((HOR - y) / HOR, .03, 1)
    u = (x - W / 2) / (depth * 520 + 90); v = 2.4 / (depth + .16)
    warp = fbm(u * 1.1, v, 4) - .5
    a, b = u * .8 + warp * 2 + 5, v * 1.5 + warp * 1.6
    n = fbm(a, b, 7, .58)
    cover = sm(.52, .72, n) * sm(HOR - 30, HOR - 220, y) * sm(150, 700, y) * .9
    lit = np.clip((n - fbm(a, b - .25, 7, .58)) * 7, 0, 1)
    body = ramp(y / HOR, [(0, '3a4a80'), (.6, 'a56f8e'), (1, 'e58c66')])
    hi = ramp(y / HOR, [(0, '9fb0da'), (.6, 'ffb59a'), (1, 'ffe6a8')])
    cc = body + (hi - body) * lit[..., None]
    sky = sky + (cc - sky) * cover[..., None]
    disc = sm(52, 48, np.hypot(x - SUN[0], y - SUN[1]))[..., None]
    return sky * (1 - disc) + C('fff4cc') * disc

SKY = make_sky()
SY, SX = np.mgrid[0:H - HOR + 40, 0:W].astype(np.float32)

def sea(t):
    y = SY + HOR - 20
    dy = np.maximum(y - HOR, 1.0)
    wz = 2200 / dy; wx = (SX - W / 2) * wz / 900
    near = np.clip(dy / (H - HOR), 0, 1)
    r1 = fbm(wx * 1.2 + t * .08, wz * 2.8 + t * .2, 4) - .5
    r2 = fbm(wx * 5 - t * .1, wz * 9 + t * .35, 3) - .5
    ry = np.clip(2 * HOR - y + (r1 * 170 + r2 * 80) * near ** .6, 0, HOR - 1)
    rx = np.clip(SX + r1 * 60 * near, 0, W - 1)
    refl = np.stack([map_coordinates(SKY[..., i], [ry, rx], order=1) for i in range(3)], -1)
    deep = ramp(near, [(0, 'a58596'), (.2, '2f5f8c'), (1, '07284a')])
    mix = np.clip(.68 - .5 * near + r1 * .7 + r2 * .25, 0, 1)[..., None]
    a = deep + (refl - deep) * mix
    path = np.exp(-((SX - SUN[0] + r1 * 90) / (38 + dy * .5)) ** 2)
    dash = sm(.45, .78, fbm(SX / 20 + t * .25, y / 2.6 - t * .5, 3, .6))
    a = 1 - (1 - a) * (1 - C('ffcf6a') * (path * (.25 + dash * .75))[..., None])
    im = img8(a).convert('RGBA')
    im.putalpha(img8(sm(HOR - 2, HOR + 2, y)))
    return im

def make_far():
    """caldera cliffs and the volcano islet on the horizon"""
    im = blank(); d = ImageDraw.Draw(im)
    r = np.random.RandomState(3)
    def ridge(x0, x1, height, col, base):
        xs = np.linspace(x0, x1, 90)
        n = fbm(xs / 90, xs * 0 + height, 5)
        ys = base - height * np.sin(np.pi * (xs - x0) / (x1 - x0)) ** .7 * (.55 + .9 * n)
        d.polygon(P([(x0, base)] + list(zip(xs, ys)) + [(x1, base)]), fill=col)
    ridge(380, 800, 62, (112, 92, 132, 255), HOR + 3)
    ridge(-260, 280, 130, (92, 74, 118, 255), HOR + 6)
    for _ in range(160):                                   # distant village on the far ridge
        x = r.uniform(20, 180); yy = HOR - 70 * np.sin(np.pi * (x + 260) / 540) + r.uniform(-8, 22)
        d.rectangle(P([(x, yy), (x + r.uniform(4, 9), yy + r.uniform(3, 6))]), fill=(238, 204, 196, 255))
    bx, by = 650, HOR + 90                                 # caique
    d.polygon(P([(bx - 46, by), (bx + 52, by - 4), (bx + 34, by + 14), (bx - 32, by + 14)]), fill=(40, 32, 60, 255))
    d.line(P([(bx, by), (bx, by - 86)]), fill=(40, 32, 60, 255), width=3 * S)
    d.polygon(P([(bx + 3, by - 84), (bx + 5, by - 10), (bx + 44, by - 12)]), fill=(250, 232, 212, 255))
    d.polygon(P([(bx - 3, by - 70), (bx - 4, by - 10), (bx - 36, by - 12)]), fill=(232, 206, 196, 255))
    return im

# ------------------------------------------------------------------ village
LIT, MID, SHADE = (255, 240, 222), (228, 204, 208), (152, 140, 184)

def block(im, x, y, w, h, r):
    """whitewashed cube: sunlit left face, shaded right face, soft base shadow"""
    d = ImageDraw.Draw(im)
    side = w * r.uniform(.2, .32)
    sw, shh = int((w + side + 60) * S), int((h + 60) * S)          # soft shadow on whatever is behind
    tile = Image.new('L', (sw, shh), 0)
    ImageDraw.Draw(tile).rounded_rectangle([14 * S, 12 * S, sw - 36 * S, shh], 10 * S, fill=150)
    sdw = Image.new('RGBA', (sw, shh), (84, 56, 110, 0)); sdw.putalpha(tile.filter(ImageFilter.GaussianBlur(9 * S)))
    ox, oy = int((x - 30) * S), int((y - 24) * S)
    im.alpha_composite(sdw, (max(ox, 0), max(oy, 0)), (max(-ox, 0), max(-oy, 0)))
    front = Image.new('RGBA', (int(w * S), int(h * S)))
    g = np.linspace(0, 1, front.height)[:, None, None]
    a = np.array(LIT) * (1 - g ** 2) + np.array(MID) * g ** 2
    front = Image.fromarray(np.repeat(a, front.width, 1).astype(np.uint8)).convert('RGBA')
    m = Image.new('L', front.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, front.width - 1, front.height + 20], 9 * S, fill=255)
    d.rounded_rectangle(P([(x + w - 12, y + 6), (x + w + side, y + h)]), 8 * S, fill=SHADE + (255,))
    im.paste(front, (int(x * S), int(y * S)), m)
    d.line(P([(x + 6, y + 2), (x + w - 6, y + 2)]), fill=(255, 252, 240, 255), width=4 * S)
    n = max(1, int(w // 62))
    for i in range(n):
        if r.rand() < .72 and h > 56:
            cx = x + w * (i + .5) / n; ww = r.uniform(13, 20); wh = ww * r.uniform(1.4, 2.1)
            top = y + r.uniform(18, max(19, h - wh - 12))
            col = [(36, 84, 156), (40, 98, 170), (255, 190, 96), (92, 66, 92)][r.randint(4)]
            d.ellipse(P([(cx - ww / 2, top), (cx + ww / 2, top + ww)]), fill=col + (255,))
            d.rectangle(P([(cx - ww / 2, top + ww / 2), (cx + ww / 2, top + wh)]), fill=col + (255,))
            d.rectangle(P([(cx - ww / 2 - 3, top + wh), (cx + ww / 2 + 3, top + wh + 4)]), fill=(255, 250, 238, 255))

def dome(im, cx, base, rad, r):
    """glossy blue dome on a white drum"""
    d = ImageDraw.Draw(im)
    block(im, cx - rad * 1.08, base, rad * 2.16, rad * .72, np.random.RandomState(1000 + int(cx)))
    s = int(rad * 2 * S)
    y, x = np.mgrid[0:s, 0:s].astype(np.float32)
    nx, ny = (x - s / 2) / (s / 2), (y - s / 2) / (s / 2)
    nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
    lam = np.clip(-.66 * nx - .46 * ny + .59 * nz, 0, 1)
    col = ramp(lam, [(0, '10245c'), (.45, '1c55a8'), (.8, '2f7fd0'), (1, '8fc4f2')])
    spec = np.clip(-.6 * nx - .5 * ny + .62 * nz, 0, 1) ** 28
    col = col + spec[..., None] * .7
    al = sm(1.0, .97, np.hypot(nx, ny)) * (y <= s * .56)
    ball = img8(col).convert('RGBA'); ball.putalpha(img8(al))
    im.alpha_composite(ball, (int((cx - rad) * S), int((base - rad) * S)))
    d.rectangle(P([(cx - rad * 1.04, base - 3), (cx + rad * 1.04, base + 8)]), fill=(255, 246, 230, 255))
    d.rectangle(P([(cx - 8, base - rad - 14), (cx + 8, base - rad + 2)]), fill=(255, 240, 220, 255))
    d.line(P([(cx, base - rad - 14), (cx, base - rad - 52)]), fill=(255, 238, 200, 255), width=5 * S)
    d.line(P([(cx - 13, base - rad - 40), (cx + 13, base - rad - 40)]), fill=(255, 238, 200, 255), width=5 * S)

def make_village():
    im = blank(); d = ImageDraw.Draw(im)
    r = np.random.RandomState(12)
    def top_of(x):                                          # skyline of the hill, a bay left of centre
        return np.interp(x, [-200, 0, 200, 430, 600, 760, 900, 1080, 1300], [1330, 1340, 1500, 1690, 1590, 1400, 1250, 1180, 1160])
    xs = np.linspace(-100, 1180, 120)
    d.polygon(P([(-100, H + 60)] + [(x, top_of(x) + 46) for x in xs] + [(1180, H + 60)]), fill=(122, 90, 120, 255))
    y = 1190
    while y < H + 60:
        x = -90 + r.uniform(0, 60)
        while x < 1150:
            w, h = r.uniform(84, 170), r.uniform(68, 128)
            if y > top_of(x + w / 2):
                block(im, x, y + r.uniform(-16, 16), w, h, r)
            x += w * r.uniform(.78, 1.02)
        y += 72
    dome(im, 870, 1310, 108, r)
    dome(im, 1040, 1500, 74, r)
    dome(im, 120, 1575, 82, r)
    dome(im, 660, 1700, 62, r)
    # bell tower
    bx, by = 725, 1335
    d.polygon(P([(bx - 58, by + 160), (bx - 58, by - 20), (bx, by - 74), (bx + 58, by - 20), (bx + 58, by + 160)]), fill=LIT + (255,))
    for ox, oy in ((-24, 24), (24, 24), (0, -30)):
        d.ellipse(P([(bx + ox - 16, by + oy - 16), (bx + ox + 16, by + oy + 16)]), fill=(120, 130, 190, 255))
        d.rectangle(P([(bx + ox - 16, by + oy), (bx + ox + 16, by + oy + 34)]), fill=(120, 130, 190, 255))
        d.pieslice(P([(bx + ox - 10, by + oy - 2), (bx + ox + 10, by + oy + 26)]), 180, 360, fill=(196, 148, 70, 255))
    a = np.asarray(im, np.float32)
    yy = np.arange(H * S)[:, None] / S
    k = sm(1420, H + 40, yy)[..., None]                           # evening shade toward the foot
    a[..., :3] = a[..., :3] * (1 - k * .62) + np.array((70, 50, 100)) * k * .62
    return Image.fromarray(a.astype(np.uint8))

def make_flora():
    """bougainvillea cascading from both top corners"""
    im = blank(); d = ImageDraw.Draw(im)
    r = np.random.RandomState(21)
    cols = [(206, 24, 104), (232, 46, 128), (246, 92, 156), (168, 12, 88), (255, 134, 178)]
    def cascade(x0, y0, x1, y1, spread, n):
        pts = [(x0 + (x1 - x0) * t + 30 * np.sin(t * 7), y0 + (y1 - y0) * t ** 1.3) for t in np.linspace(0, 1, 50)]
        d.line(P(pts), fill=(78, 56, 44, 255), width=6 * S, joint='curve')
        for i in range(n):
            t = r.rand() ** 1.25
            px, py = pts[int(t * 49)]
            s = spread * (1 - t * .7)
            cx, cy = px + r.randn() * s, py + r.randn() * s * .7
            if i % 6 == 0:
                col = [(62, 104, 66), (92, 128, 70), (44, 80, 60)][r.randint(3)]; size = r.uniform(11, 20)
            else:
                col = cols[r.randint(5)]; size = r.uniform(8, 17)
            a = r.uniform(0, 6.3)
            petals = 1 if i % 6 == 0 else 3
            for k in range(petals):
                q = a + k * 2.09
                tip = (cx + np.cos(q) * size, cy + np.sin(q) * size)
                l = (cx + np.cos(q + .9) * size * .62, cy + np.sin(q + .9) * size * .62)
                rr = (cx + np.cos(q - .9) * size * .62, cy + np.sin(q - .9) * size * .62)
                d.polygon(P([(cx, cy), l, tip, rr]), fill=col + (255,), outline=tuple(int(c * .8) for c in col) + (255,))
            if petals == 3 and r.rand() < .3:
                d.ellipse(P([(cx - 2.5, cy - 2.5), (cx + 2.5, cy + 2.5)]), fill=(255, 236, 160, 255))
    cascade(-40, -10, 390, 190, 66, 1300)
    cascade(-20, 0, 80, 940, 66, 1500)
    cascade(1120, -20, 720, 160, 62, 1100)
    cascade(1105, 0, 1010, 720, 58, 1000)
    return im

# ------------------------------------------------------------------ invitation lettering
def gilded(mask, c0=(126, 82, 30), c1=(176, 126, 52)):
    y, x = np.mgrid[0:mask.height, 0:mask.width].astype(np.float32)
    k = (.5 + .5 * np.sin((x * .7 + y) / 90))[..., None]
    a = np.array(c0) * (1 - k) + np.array(c1) * k
    im = Image.fromarray(a.astype(np.uint8)).convert('RGBA'); im.putalpha(mask); return im

def line_layer(y, text, fnt, color=None, gap=0):
    m = Image.new('L', (W * S, H * S), 0); d = ImageDraw.Draw(m)
    ws = [d.textlength(c, font=fnt) for c in text]
    if gap:
        x = W * S / 2 - (sum(ws) + gap * S * (len(text) - 1)) / 2
        for c, w in zip(text, ws):
            d.text((x, y * S), c, font=fnt, fill=255, anchor='ls'); x += w + gap * S
    else:
        d.text((W * S / 2, y * S), text, font=fnt, fill=255, anchor='ms')
    if color:
        lay = Image.new('RGBA', m.size, color + (0,)); lay.putalpha(m)
    else:
        lay = gilded(m, (255, 226, 160), (255, 248, 214))
    halo = Image.new('RGBA', m.size, (10, 22, 60, 0))
    halo.putalpha(m.filter(ImageFilter.GaussianBlur(9 * S)).point(lambda v: min(255, int(v * 1.7))))
    halo.alpha_composite(halo.copy())                       # denser shade so small type reads
    halo.alpha_composite(lay)
    return halo.resize((W, H), Image.LANCZOS)

def make_words():
    white = (255, 250, 240)
    return [(4.1, line_layer(292, TEXT['top'], font('Didot.ttc', 34), white, 7)),
            (4.45, line_layer(470, TEXT['bride'], font('SnellRoundhand.ttc', 188, 1))),
            (4.75, line_layer(560, '&', font('SnellRoundhand.ttc', 90), white)),
            (5.0, line_layer(720, TEXT['groom'], font('SnellRoundhand.ttc', 188, 1))),
            (5.45, line_layer(838, TEXT['date'], font('Didot.ttc', 62), white, 5)),
            (5.7, line_layer(895, TEXT['day'], font('Didot.ttc', 33), white, 7)),
            (5.95, line_layer(948, TEXT['place'], font('Didot.ttc', 48, 1), white))]

# ------------------------------------------------------------------ the doors
def make_doors():
    """one full-screen texture, cut in half at the centre"""
    r = np.random.RandomState(5)
    w, h = W * S, H * S
    def noise(sx, sy):
        a = (r.rand(h // sy + 1, w // sx + 1) * 255).astype(np.uint8)
        return np.asarray(Image.fromarray(a).resize((w, h), Image.BICUBIC), np.float32) / 255 - .5
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    grain = noise(5, 260) * .5 + noise(14, 700) * .5
    base = ramp(y / h, [(0, '1d63b0'), (.5, '17559c'), (1, '0d3566')])
    base = base * (1 + grain * .24 + noise(150, 150) * .2 + noise(3, 3) * .07)[..., None]
    plank = np.abs(((x / (135 * S)) % 1) - .5) * 2
    base = base * (1 - .3 * sm(.95, 1.0, plank))[..., None]
    base = base + (.05 * sm(.89, .93, plank) * sm(.95, .93, plank))[..., None]
    wear = sm(.2, .34, noise(9, 40) + noise(60, 190) * .7)[..., None]
    base = base * (1 - wear * .3) + C('8fb6cc') * wear * .3
    im = img8(base).convert('RGBA'); d = ImageDraw.Draw(im)
    def panel(x0, y0, x1, y1, arched):
        for off, col, wd_ in [(0, (8, 36, 78), 16), (13, (96, 156, 214), 6), (30, (9, 40, 84), 7), (38, (80, 138, 200), 3)]:
            a, b, c, e = x0 + off, y0 + off, x1 - off, y1 - off
            if arched:
                rad = (c - a) / 2
                pts = [(a, e), (a, b + rad)] + [(a + rad - rad * np.cos(q), b + rad - rad * np.sin(q)) for q in np.linspace(0, np.pi, 60)] + [(c, e), (a, e)]
            else:
                pts = [(a, b), (c, b), (c, e), (a, e), (a, b)]
            d.line(P(pts), fill=col + (255,), width=wd_ * S, joint='curve')
    for x0 in (92, 576):
        panel(x0, 170, x0 + 412, 800, True)
        panel(x0, 1150, x0 + 412, 1745, False)
    gold = Image.new('L', (w, h), 0); g = ImageDraw.Draw(gold)
    def meander(x0, y0, n, step, horiz=True):
        u = step / 5
        key = [(0, 5), (0, 0), (4, 0), (4, 4), (1.4, 4), (1.4, 1.6), (2.8, 1.6), (2.8, 2.6)]
        for i in range(n):
            pts = [(i * 5 + a, b) for a, b in key]
            pts = [(x0 + a * u, y0 + b * u) if horiz else (x0 + b * u, y0 + a * u) for a, b in pts]
            g.line(P(pts), fill=255, width=6 * S)
            end = [(i * 5, 5), (i * 5 + 5, 5)]
            g.line(P([(x0 + a * u, y0 + b * u) if horiz else (x0 + b * u, y0 + a * u) for a, b in end]), fill=255, width=6 * S)
    meander(20, 40, 16, 65); meander(20, 1824, 16, 65)
    meander(20, 125, 26, 65, False); meander(W - 72, 125, 26, 65, False)
    for yy in (880, 1070):
        g.line(P([(100, yy), (W - 100, yy)]), fill=255, width=3 * S)
        for i in range(12):
            cx = 130 + i * 74.5
            g.ellipse(P([(cx - 9, yy - 9), (cx + 9, yy + 9)]), fill=255)
    cx, cy = W / 2, 975                                      # monogram medallion with olive wreath
    g.ellipse(P([(cx - 190, cy - 190), (cx + 190, cy + 190)]), fill=0)
    d.ellipse(P([(cx - 188, cy - 188), (cx + 188, cy + 188)]), fill=(14, 50, 98, 255))
    for rad, wd_ in ((188, 7), (170, 2), (112, 3)):
        g.ellipse(P([(cx - rad, cy - rad), (cx + rad, cy + rad)]), outline=255, width=wd_ * S)
    for side in (-1, 1):
        for i in range(13):
            a = np.pi / 2 + side * (.18 + i * .212)
            px, py = cx + 141 * np.cos(a), cy + 141 * np.sin(a)
            for tilt in (-.62, .62):
                q = a + side * np.pi / 2 + tilt
                ln, wid = 34, 8
                pts = [(px + np.cos(q) * ln * t - np.sin(q) * wid * np.sin(np.pi * t) * s_, py + np.sin(q) * ln * t + np.cos(q) * wid * np.sin(np.pi * t) * s_)
                       for s_, seq in ((1, np.linspace(0, 1, 10)), (-1, np.linspace(1, 0, 10))) for t in seq]
                g.polygon(P(pts), fill=255)
    g.text((cx * S, (cy + 6) * S), f"{TEXT['bride'][0]} & {TEXT['groom'][0]}", font=font('SnellRoundhand.ttc', 108, 1), fill=255, anchor='mm', stroke_width=1 * S, stroke_fill=255)
    soft = gold.filter(ImageFilter.GaussianBlur(3 * S))
    sh = Image.new('RGBA', (w, h), (2, 12, 32, 0)); sh.putalpha(soft)
    im.alpha_composite(ImageChops.offset(sh, 4 * S, 6 * S))
    im.alpha_composite(gilded(gold, (190, 136, 56), (252, 220, 140)))
    d = ImageDraw.Draw(im)
    for side in (-1, 1):                                     # brass knockers and studs
        kx, ky = W / 2 + side * 250, 1105
        d.ellipse(P([(kx - 62, ky - 30), (kx + 62, ky + 94)]), outline=(96, 62, 22, 255), width=19 * S)
        d.ellipse(P([(kx - 58, ky - 28), (kx + 56, ky + 88)]), outline=(214, 166, 78, 255), width=12 * S)
        d.arc(P([(kx - 54, ky - 24), (kx + 52, ky + 84)]), 150, 260, fill=(255, 236, 172, 255), width=4 * S)
        d.ellipse(P([(kx - 30, ky - 56), (kx + 30, ky + 4)]), fill=(178, 128, 56, 255), outline=(96, 62, 22, 255), width=4 * S)
        d.ellipse(P([(kx - 17, ky - 46), (kx + 1, ky - 28)]), fill=(255, 232, 166, 255))
        for sx in (110, 210, 310, 410):
            for sy in (852, 1105 + 640 + 40):
                px = W / 2 + side * sx
                d.ellipse(P([(px - 12, sy - 12), (px + 12, sy + 12)]), fill=(150, 106, 44, 255))
                d.ellipse(P([(px - 8, sy - 9), (px + 2, sy + 1)]), fill=(255, 224, 150, 255))
    d.rectangle([w // 2 - 3 * S, 0, w // 2 + 3 * S, h], fill=(4, 20, 44, 255))
    shade = radial(w * .5, h * .42, w * .95, h * .72, (0, 0, 0), 1.0, (w, h)).getchannel('A')
    dark = Image.new('RGBA', (w, h), (2, 10, 30, 0)); dark.putalpha(shade.point(lambda v: (255 - v) * 2 // 3))
    im.alpha_composite(dark)
    return im.crop((0, 0, w // 2, h)), im.crop((w // 2, 0, w, h))

# ------------------------------------------------------------------ assembled once
FAR, VILLAGE, FLORA = make_far(), make_village(), make_flora()
WORDS = make_words()
LEFT, RIGHT = make_doors()
SKY_IM = img8(SKY).convert('RGBA').resize((W * S, H * S), Image.BICUBIC)
GLOW_SUN = radial(SUN[0], SUN[1], 300, 240, (255, 208, 128), .42)
SUN_CORE = radial(SUN[0], SUN[1], 58, 54, (255, 250, 222), .95)
SEAM = radial(W / 2, H / 2, 16, 760, (255, 232, 170), 1.0)
SEAM_WIDE = radial(W / 2, H / 2, 120, 900, (255, 196, 110), .55)
CENTRE = (W / 2, 1100)

def zoomed(layer, z):
    """1080x1920 view of a 2x layer, scaled by z about the doorway centre"""
    k = S / z
    box = (CENTRE[0] * S - CENTRE[0] * k, CENTRE[1] * S - CENTRE[1] * k,
           CENTRE[0] * S + (W - CENTRE[0]) * k, CENTRE[1] * S + (H - CENTRE[1]) * k)
    return layer.resize((W, H), Image.BICUBIC, box=box)

def door(canvas, tex, side, theta, zoom):
    """side -1 left, +1 right; swings away from the viewer around the outer edge"""
    focal = 1900.0
    hinge = 0 if side < 0 else W
    free = hinge - side * (W / 2) * np.cos(theta)
    z = (W / 2) * np.sin(theta)
    def pr(x, y, depth):
        k = focal / (focal + depth)
        px, py = W / 2 + (x - W / 2) * k, H / 2 + (y - H / 2) * k
        return (CENTRE[0] + (px - CENTRE[0]) * zoom, CENTRE[1] + (py - CENTRE[1]) * zoom)
    h0, h1 = pr(hinge, -4, 0), pr(hinge, H + 4, 0)
    f0, f1 = pr(free, -4, z), pr(free, H + 4, z)
    dst = [h0, f0, f1, h1] if side < 0 else [f0, h0, h1, f1]
    if abs(dst[1][0] - dst[0][0]) < 2 or max(p[0] for p in dst) < 0 or min(p[0] for p in dst) > W:
        return
    w, h = tex.size
    warped = tex.transform((W, H), Image.PERSPECTIVE, coeffs(dst, [(0, 0), (w, 0), (w, h), (0, h)]), Image.BICUBIC)
    r, g, b, a = warped.split()
    sh = 1 - .55 * np.sin(theta)
    out = Image.merge('RGB', (r, g, b)).point(lambda v: int(v * sh)); out.putalpha(a)
    canvas.alpha_composite(out)
    if theta > .02:                                          # warm light catching the opening edge
        e = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ex = 1 if side < 0 else 0
        ImageDraw.Draw(e).line([dst[ex], dst[3 - ex]], fill=(255, 210, 140, 255), width=int(7 * zoom))
        canvas.alpha_composite(e.filter(ImageFilter.GaussianBlur(2)))

def fade(layer, k):
    out = layer.copy(); out.putalpha(layer.getchannel('A').point(lambda v: int(v * k))); return out

def drifting(canvas, t):
    r = np.random.RandomState(41)
    lay = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    a = smooth(2.2, 3.4, t)
    for i in range(46):
        x, y0, v, ph = r.uniform(-100, W), r.uniform(-300, H), r.uniform(60, 190), r.uniform(0, 6.3)
        y = (y0 + v * t) % (H + 300) - 150
        px = x + 24 * t + 30 * np.sin(t * 1.4 + ph)
        if 220 < px < 860 and 240 < y < 970:                 # keep clear of the wording
            continue
        s, ang = r.uniform(8, 19), ph + t * r.uniform(-1.8, 1.8)
        sq = .3 + .7 * abs(np.cos(t * 1.7 + ph))
        q = np.linspace(0, 2 * np.pi, 16)
        u, w = s * np.cos(q), s * .62 * sq * np.sin(q)
        d.polygon(P([(px + a_ * np.cos(ang) - b * np.sin(ang), y + a_ * np.sin(ang) + b * np.cos(ang)) for a_, b in zip(u, w)]),
                  fill=[(226, 40, 120), (246, 96, 160), (255, 244, 236)][i % 3] + (int(235 * a),))
    for bx, by, s, ph in [(620, 1030, 20, 0), (690, 1000, 15, 2), (575, 995, 12, 4), (740, 1045, 11, 1)]:   # gulls
        x, y = bx + 26 * t - 90, by - 9 * t + 6 * np.sin(t + ph)
        f = np.sin(t * 5 + ph) * s * .45
        d.line(P([(x - s, y - f), (x - s * .4, y - f * .6 - 2), (x, y), (x + s * .4, y - f * .6 - 2), (x + s, y - f)]), fill=(52, 40, 72, int(255 * a)), width=4 * S, joint='curve')
    canvas.alpha_composite(lay.resize((W, H), Image.LANCZOS))

def frame(i):
    t = i / FPS
    theta = np.radians(94) * smooth(1.35, 4.5, t)
    walk = smooth(2.0, 6.4, t)                               # camera moves through the doorway
    drift = t / 8
    canvas = zoomed(SKY_IM, 1.0 + .03 * walk)
    water = sea(t)
    full = Image.new('RGBA', (W, H), (0, 0, 0, 0)); full.paste(water, (0, HOR - 20))
    canvas.alpha_composite(zoomed(full.resize((W * S, H * S), Image.BILINEAR), 1.0 + .03 * walk))
    canvas.alpha_composite(zoomed(FAR, 1.0 + .06 * walk + .015 * drift))
    canvas.alpha_composite(GLOW_SUN)
    canvas.alpha_composite(SUN_CORE)
    canvas.alpha_composite(zoomed(VILLAGE, 1.16 - .12 * walk + .025 * drift))
    canvas.alpha_composite(zoomed(FLORA, 1.30 - .28 * walk + .035 * drift))
    for start, layer in WORDS:
        k = smooth(start, start + .9, t)
        if k > 0:
            lay = fade(layer, k)
            canvas.alpha_composite(lay.transform((W, H), Image.AFFINE, (1, 0, 0, 0, 1, -26 * (1 - k)), Image.BICUBIC))
    drifting(canvas, t)
    zoom = 1 + .62 * smooth(2.3, 6.0, t) ** 1.2
    if t < 6.4:
        door(canvas, LEFT, -1, theta, zoom)
        door(canvas, RIGHT, 1, theta, zoom)
    seam = smooth(.3, 1.35, t) * (1 - smooth(1.6, 2.9, t))   # light spills through before opening
    if seam > 0:
        canvas.alpha_composite(fade(SEAM_WIDE, seam))
        canvas.alpha_composite(fade(SEAM, seam))
    canvas.convert('RGB').save(os.path.join(FRAMES, f'f{i:04d}.png'))
    return i

if __name__ == '__main__':
    os.makedirs(FRAMES, exist_ok=True)
    only = [int(a) for a in sys.argv[1:]]
    with Pool(min(6, os.cpu_count() or 2)) as pool:
        list(pool.imap_unordered(frame, only or range(N)))
    if not only:
        out = os.path.join(OUT, 'wedding_greece.mp4')
        subprocess.run([shutil.which('ffmpeg'), '-y', '-loglevel', 'error', '-framerate', str(FPS),
                        '-i', os.path.join(FRAMES, 'f%04d.png'), '-c:v', 'libx264', '-crf', '17',
                        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], check=True)
        print('saved', out)
