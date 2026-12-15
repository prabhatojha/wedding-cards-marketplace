"""Wedding card opening: 5 s, 20 fps, 1080x1920. Edit TEXT below, then re-run.
usage: python3 wedding.py            all frames + mp4
       python3 wedding.py 0 40 99    only those frames
"""
import os, shutil, subprocess, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

TEXT = dict(top='TOGETHER WITH THEIR FAMILIES', bride='Aanya', groom='Arjun',
            invite='request the pleasure of your company\nat their wedding celebration',
            date='SATURDAY  ·  14 FEBRUARY 2027', time='at six in the evening', place='The Garden Palace, Jaipur')

W, H, FPS, N = 1080, 1920, 20, 100
S = 2                                         # supersampling
CW, CH = 800, 1240                            # card size on screen
X0, Y0 = (W - CW) // 2, (H - CH) // 2
FOCAL = 2600.0
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'output')
FRAMES = os.path.join(OUT, 'wedding_frames')
FD = '/System/Library/Fonts/Supplemental/'
GOLD, GOLD_HI, IVORY, MAROON = (176, 134, 58), (240, 208, 130), (250, 243, 228), (104, 20, 38)

def font(name, size, index=0):
    return ImageFont.truetype(FD + name, size * S, index=index)

def paper(w, h, rgb, grain, seed):
    r = np.random.RandomState(seed)
    fine = r.randn(h, w) * grain
    soft = np.asarray(Image.fromarray((r.rand(h // 40 + 1, w // 40 + 1) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32)
    a = np.array(rgb, np.float32) + (fine + (soft - 128) / 128 * grain * 1.2)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')

def foil(mask):
    """gold foil: diagonal light bands applied through a mask"""
    w, h = mask.size
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    k = (.5 + .5 * np.sin((x + y * .6) / (95 * S)))[..., None] ** 2
    a = np.array(GOLD, np.float32) * (1 - k) + np.array(GOLD_HI, np.float32) * k
    im = Image.fromarray(a.astype(np.uint8)).convert('RGBA'); im.putalpha(mask)
    return im

def flower(d, cx, cy, r, petals, width):
    for i in range(petals):
        a = 2 * np.pi * i / petals
        pts = []
        for t in np.linspace(0, 2 * np.pi, 50):
            u, v = r * .55 + r * .45 * np.cos(t), r * .2 * np.sin(t)
            pts.append(((cx + u * np.cos(a) - v * np.sin(a)) * S, (cy + u * np.sin(a) + v * np.cos(a)) * S))
        d.line(pts, fill=255, width=width * S, joint='curve')
    d.ellipse([(cx - r * .13) * S, (cy - r * .13) * S, (cx + r * .13) * S, (cy + r * .13) * S], fill=255)

def vine(d, x, y, sx, sy, size):
    """curling corner ornament, mirrored by sx, sy"""
    for a, b, turns in [(1.0, .18, 2.6), (.18, 1.0, 2.6), (.62, .62, 2.2)]:
        pts = []
        for t in np.linspace(0, 1, 90):
            px = a * size * t + np.sin(t * turns * np.pi) * size * .07 * (b / max(a, b))
            py = b * size * t * t + np.sin(t * turns * np.pi) * size * .07 * (a / max(a, b))
            pts.append(((x + sx * px) * S, (y + sy * py) * S))
        d.line(pts, fill=255, width=3 * S, joint='curve')
        for i in range(14, 90, 15):
            px, py = pts[i]; r = size * .028 * S
            d.ellipse([px - r, py - r * 2, px + r, py], fill=255)
    flower(d, x + sx * size * .14, y + sy * size * .14, size * .15, 8, 2)

def border(d, w, h, inset, width):
    d.rectangle([inset * S, inset * S, (w - inset) * S, (h - inset) * S], outline=255, width=width * S)

def spaced(d, cx, y, text, fnt, fill, gap):
    ws = [d.textlength(c, font=fnt) for c in text]
    x = cx * S - (sum(ws) + gap * S * (len(text) - 1)) / 2
    for c, wc in zip(text, ws):
        d.text((x, y * S), c, font=fnt, fill=fill, anchor='ls'); x += wc + gap * S

def make_inside():
    im = paper(CW * S, CH * S, IVORY, 3.0, 1)
    orn = Image.new('L', im.size, 0); d = ImageDraw.Draw(orn)
    border(d, CW, CH, 28, 6); border(d, CW, CH, 44, 2)
    for x, sx in ((62, 1), (CW - 62, -1)):
        for y, sy in ((62, 1), (CH - 62, -1)):
            vine(d, x, y, sx, sy, 190 if sy == 1 else 110)
    flower(d, CW / 2, 205, 62, 12, 3)
    for y in (706, 935):
        d.line([(230 * S, y * S), (360 * S, y * S)], fill=255, width=2 * S)
        d.line([(440 * S, y * S), (570 * S, y * S)], fill=255, width=2 * S)
        flower(d, CW / 2, y, 24, 8, 2)
    names = Image.new('L', im.size, 0); n = ImageDraw.Draw(names)
    script = font('SnellRoundhand.ttc', 128, 1)
    n.text((CW / 2 * S, 455 * S), TEXT['bride'], font=script, fill=255, anchor='ms')
    n.text((CW / 2 * S, 540 * S), '&', font=font('SnellRoundhand.ttc', 68), fill=255, anchor='ms')
    n.text((CW / 2 * S, 660 * S), TEXT['groom'], font=script, fill=255, anchor='ms')
    im.alpha_composite(foil(orn))
    d = ImageDraw.Draw(im)
    d.bitmap((0, 0), names, fill=MAROON + (255,))
    spaced(d, CW / 2, 306, TEXT['top'], font('Didot.ttc', 24), (90, 66, 52), 4)
    for i, line in enumerate(TEXT['invite'].split('\n')):
        d.text((CW / 2 * S, (784 + i * 46) * S), line, font=font('Baskerville.ttc', 32, 2), fill=(80, 58, 48), anchor='ms')
    spaced(d, CW / 2, 1025, TEXT['date'], font('Didot.ttc', 30), MAROON, 2)
    d.text((CW / 2 * S, 1074 * S), TEXT['time'], font=font('Baskerville.ttc', 29, 2), fill=(80, 58, 48), anchor='ms')
    d.text((CW / 2 * S, 1134 * S), TEXT['place'], font=font('Baskerville.ttc', 34), fill=(80, 58, 48), anchor='ms')
    return im

def make_cover():
    im = paper(CW * S, CH * S, MAROON, 4.0, 2)
    orn = Image.new('L', im.size, 0); d = ImageDraw.Draw(orn)
    border(d, CW, CH, 26, 5); border(d, CW, CH, 42, 2)
    for x, sx in ((60, 1), (CW - 60, -1)):
        for y, sy in ((60, 1), (CH - 60, -1)):
            vine(d, x, y, sx, sy, 230)
    cx, cy = CW / 2, CH / 2
    for r, w in ((196, 4), (178, 2)):
        d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], outline=255, width=w * S)
    for i in range(48):
        a = 2 * np.pi * i / 48
        x, y = cx + 216 * np.cos(a), cy + 216 * np.sin(a)
        d.ellipse([(x - 4) * S, (y - 4) * S, (x + 4) * S, (y + 4) * S], fill=255)
    flower(d, cx, cy, 165, 24, 2)
    d.ellipse([(cx - 108) * S, (cy - 108) * S, (cx + 108) * S, (cy + 108) * S], fill=0, outline=255, width=3 * S)
    d.text((cx * S, (cy + 6) * S), f"{TEXT['bride'][0]} & {TEXT['groom'][0]}", font=font('SnellRoundhand.ttc', 82, 1), fill=255, anchor='mm')
    spaced(d, cx, 245, 'WEDDING  INVITATION', font('Didot.ttc', 34), 255, 5)
    spaced(d, cx, CH - 225, 'WITH LOVE', font('Didot.ttc', 26), 255, 8)
    im.alpha_composite(foil(orn))
    return im

def make_lining():
    im = paper(CW * S, CH * S, (132, 34, 52), 3.0, 3)
    orn = Image.new('L', im.size, 0); d = ImageDraw.Draw(orn)
    border(d, CW, CH, 26, 3)
    for j in range(12):
        for i in range(8):
            flower(d, 80 + i * 107 + (j % 2) * 53, 80 + j * 100, 28, 8, 1)
    orn = orn.point(lambda v: v * 3 // 5)
    im.alpha_composite(foil(orn))
    return im

def make_bg():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.exp(-(((x - W / 2) / 820) ** 2 + ((y - H * .46) / 1150) ** 2))[..., None]
    a = np.array((38, 8, 18), np.float32) * (1 - g) + np.array((214, 168, 130), np.float32) * g
    r = np.random.RandomState(4)
    bok = Image.new('L', (W, H), 0); d = ImageDraw.Draw(bok)
    for _ in range(70):
        px, py, pr = r.uniform(0, W), r.uniform(0, H), r.uniform(8, 46)
        d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=int(r.uniform(25, 85)))
    b = np.asarray(bok.filter(ImageFilter.GaussianBlur(9)), np.float32)[..., None] / 255
    a = a + (np.array((255, 214, 140), np.float32) - a) * b
    a += r.randn(H, W)[..., None] * 1.2                      # fixed dither, no banding
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((W * S, H * S), Image.BICUBIC).convert('RGBA')

INSIDE, COVER, LINING, BG = make_inside(), make_cover(), make_lining(), make_bg()
HALF = CW * S // 2
DOORS = {-1: (COVER.crop((0, 0, HALF, CH * S)), LINING.crop((HALF, 0, CW * S, CH * S))),
         1: (COVER.crop((HALF, 0, CW * S, CH * S)), LINING.crop((0, 0, HALF, CH * S)))}

def project(x, y, z):
    k = FOCAL / (FOCAL + z)
    return ((W / 2 + (x - W / 2) * k) * S, (H / 2 + (y - H / 2) * k) * S)

def coeffs(dst, src):
    a, b = [], []
    for (x, y), (u, v) in zip(dst, src):
        a += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        b += [u, v]
    return np.linalg.solve(np.array(a, float), np.array(b, float))

def door(canvas, side, theta):
    """side -1 hinged at the left edge, +1 at the right; theta 0 = closed, swings toward viewer"""
    front, back = DOORS[side]
    tex = front if theta < np.pi / 2 else back
    hinge = X0 if side < 0 else X0 + CW
    free = hinge - side * (CW / 2) * np.cos(theta)
    z = -(CW / 2) * np.sin(theta)
    h_top, h_bot = project(hinge, Y0, 0), project(hinge, Y0 + CH, 0)
    f_top, f_bot = project(free, Y0, z), project(free, Y0 + CH, z)
    # order corners as screen left-top, right-top, right-bottom, left-bottom
    if h_top[0] <= f_top[0]:
        dst = [h_top, f_top, f_bot, h_bot]
    else:
        dst = [f_top, h_top, h_bot, f_bot]
    if abs(dst[1][0] - dst[0][0]) < 2:
        return
    w, h = tex.size
    warped = tex.transform(canvas.size, Image.PERSPECTIVE, coeffs(dst, [(0, 0), (w, 0), (w, h), (0, h)]), Image.BICUBIC)
    shade = 1 - .42 * np.sin(theta)
    r, g, b, a = warped.split()
    rgb = Image.merge('RGB', (r, g, b)).point(lambda v: int(v * shade))
    rgb.putalpha(a)
    canvas.alpha_composite(rgb)

def shadow(canvas, box, blur, alpha):
    small = Image.new('L', (W // 4, H // 4), 0)
    ImageDraw.Draw(small).rectangle([v / 4 for v in box], fill=alpha)
    m = small.filter(ImageFilter.GaussianBlur(blur / 4)).resize(canvas.size, Image.BILINEAR)
    black = Image.new('RGBA', canvas.size, (20, 0, 6, 0)); black.putalpha(m)
    canvas.alpha_composite(black)

def smooth(a, b, t):
    u = min(max((t - a) / (b - a), 0), 1)
    return u * u * u * (u * (u * 6 - 15) + 10)

def scene(t):
    canvas = BG.copy()
    theta = np.radians(162) * smooth(.5, 3.6, t)
    spread = smooth(.5, 2.4, t)
    shadow(canvas, (X0 - 6, Y0 + 30, X0 + CW + 6, Y0 + CH + 40), 40, 170)
    card = INSIDE
    canvas.alpha_composite(card, (X0 * S, Y0 * S))
    # shade on the inner card while the doors still cover the light
    dark = int(150 * (1 - spread))
    if dark:
        canvas.alpha_composite(Image.new('RGBA', (CW * S, CH * S), (30, 8, 10, dark)), (X0 * S, Y0 * S))
    door(canvas, -1, theta)
    door(canvas, 1, theta)
    return canvas

def petals(img, t):
    r = np.random.RandomState(21)
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    a = smooth(1.6, 3.0, t)
    for i in range(34):
        x, y0, v, ph = r.uniform(0, W), r.uniform(-900, 500), r.uniform(150, 300), r.uniform(0, 6.3)
        y = y0 + v * max(t - 1.4, 0)
        px, py = x + 38 * np.sin(t * 1.7 + ph), y
        s = r.uniform(9, 20)
        if X0 + 60 < px < X0 + CW - 60:               # keep the wording clear
            px = X0 + 60 - s if px < W / 2 else X0 + CW - 60 + s
        ang = ph + t * r.uniform(-2, 2)
        squash = .35 + .65 * abs(np.cos(t * 2 + ph))
        pts = []
        for q in np.linspace(0, 2 * np.pi, 20):
            u, w = s * np.cos(q), s * .62 * squash * np.sin(q)
            pts.append(((px + u * np.cos(ang) - w * np.sin(ang)) * S, (py + u * np.sin(ang) + w * np.cos(ang)) * S))
        col = [(196, 36, 64), (228, 88, 104), (240, 196, 110)][i % 3]
        d.polygon(pts, fill=col + (int(225 * a),))
    img.alpha_composite(layer)

def frame(i):
    t = i / FPS
    # motion blur over half a frame makes the 20 fps swing read smoothly
    img = scene(t - .2 / FPS)
    for k, o in enumerate(np.linspace(-.2, .2, 9)[1:]):     # many close samples: blur, not ghost copies
        img = Image.blend(img, scene(t + o / FPS), 1 / (k + 2))
    petals(img, t)
    z = 1 + .085 * smooth(2.0, 5.0, t)                # slow push-in on the invitation
    w, h = W * S / z, H * S / z
    box = ((W * S - w) / 2, (H * S - h) / 2, (W * S + w) / 2, (H * S + h) / 2)
    img.convert('RGB').resize((W, H), Image.LANCZOS, box=box).save(os.path.join(FRAMES, f'f{i:04d}.png'))
    return i

if __name__ == '__main__':
    os.makedirs(FRAMES, exist_ok=True)
    only = [int(a) for a in sys.argv[1:]]
    with Pool(min(6, os.cpu_count() or 2)) as pool:
        list(pool.imap_unordered(frame, only or range(N)))
    if not only:
        out = os.path.join(OUT, 'wedding_card.mp4')
        subprocess.run([shutil.which('ffmpeg'), '-y', '-loglevel', 'error', '-framerate', str(FPS),
                        '-i', os.path.join(FRAMES, 'f%04d.png'), '-c:v', 'libx264', '-crf', '17',
                        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], check=True)
        print('saved', out)
