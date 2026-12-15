"""Beige boho card: ribbon unties, cover opens like a book. 7 s, 30 fps, 1080x1920.
usage: python3 wedding_beige.py             all frames + mp4
       python3 wedding_beige.py 0 60 209    only those frames
"""
import os, shutil, subprocess, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
import wedding as wd
from wedding import W, H, S, CW, CH, X0, Y0, font, paper, spaced, smooth

FPS, N = 30, 210
FRAMES = os.path.join(wd.OUT, 'beige_frames')
TEXT = dict(top='YOU ARE INVITED', bride='Aanya', groom='Arjun',
            invite='to share in the joy of our wedding day',
            date='14 · 02 · 2027', day='SUNDAY  ·  SIX IN THE EVENING', place='The Garden Palace, Jaipur')
BROWN, TAN, IVORY = (94, 70, 52), (164, 132, 100), (248, 242, 232)

def linen(w, h, rgb, seed, k=1.0):
    r = np.random.RandomState(seed)
    def noise(sx, sy):
        a = (r.rand(h // sy + 1, w // sx + 1) * 255).astype(np.uint8)
        return np.asarray(Image.fromarray(a).resize((w, h), Image.BILINEAR), np.float32) / 255 - .5
    tex = noise(2 * S, 30 * S) * 9 + noise(30 * S, 2 * S) * 9 + noise(S, S) * 8 + noise(150, 150) * 8
    return Image.fromarray(np.clip(np.array(rgb, np.float32) + tex[..., None] * k, 0, 255).astype(np.uint8)).convert('RGBA')

def stroke(d, pts, fill, width):
    d.line([(x * S, y * S) for x, y in pts], fill=fill, width=max(1, int(width * S)), joint='curve')

def pampas(im, base, tip, spread, seed):
    """feathery plume: a curved stem with many fine drooping strands"""
    r = np.random.RandomState(seed)
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    b, t = np.array(base, float), np.array(tip, float)
    mid = (b + t) / 2 + np.array([(t[1] - b[1]) * .12, -(t[0] - b[0]) * .12])
    at = lambda s: (1 - s) ** 2 * b + 2 * s * (1 - s) * mid + s * s * t
    stroke(d, [at(s) for s in np.linspace(0, 1, 40)], (150, 118, 86, 255), 4)
    for _ in range(900):
        s = r.uniform(.34, 1.0)
        p = at(s); tang = at(min(s + .02, 1)) - at(s - .02); tang /= np.linalg.norm(tang)
        a = np.arctan2(tang[1], tang[0]) + r.choice([-1, 1]) * r.uniform(.15, .85)
        ln = spread * np.sin(np.pi * (s - .28) / .8) ** .7 * r.uniform(.5, 1.15)
        pts = [p + np.array([np.cos(a), np.sin(a)]) * ln * q + np.array([0, ln * .42 * q * q]) for q in np.linspace(0, 1, 10)]
        col = [(214, 190, 158), (196, 168, 134), (230, 212, 186), (176, 146, 114)][r.randint(4)]
        stroke(d, pts, col + (int(r.uniform(90, 185)),), 1.6)
    im.alpha_composite(lay)

def arch_pts(w, l, r, top, bottom):
    cx, rad = (l + r) / 2, (r - l) / 2
    pts = [(l, bottom), (l, top + rad)]
    pts += [(cx - rad * np.cos(a), top + rad - rad * np.sin(a)) for a in np.linspace(0, np.pi, 70)]
    return pts + [(r, bottom), (l, bottom)]

def make_cover():
    im = linen(CW * S, CH * S, (208, 188, 164), 2)
    m = Image.new('L', im.size, 0); d = ImageDraw.Draw(m)
    stroke(d, arch_pts(CW, 80, CW - 80, 90, CH - 80), 255, 5)
    stroke(d, arch_pts(CW, 98, CW - 98, 108, CH - 98), 255, 2)
    d.text((CW / 2 * S, 420 * S), f"{TEXT['bride'][0]} & {TEXT['groom'][0]}", font=font('SnellRoundhand.ttc', 130, 1), fill=255, anchor='ms')
    spaced(d, CW / 2, 530, 'WEDDING INVITATION', font('Didot.ttc', 28), 255, 7)
    hi = Image.new('RGBA', im.size, (255, 248, 234, 0)); hi.putalpha(m.point(lambda v: v * 7 // 10))
    im.alpha_composite(ImageChops.offset(hi, 2 * S, 3 * S))           # debossed lettering
    ink = Image.new('RGBA', im.size, (132, 100, 70, 0)); ink.putalpha(m)
    im.alpha_composite(ink)
    ImageDraw.Draw(im).rectangle([2 * S, 0, 20 * S, CH * S], fill=(182, 160, 136, 255))  # spine
    return im

def make_inside():
    im = linen(CW * S, CH * S, IVORY, 3, .5)
    d = ImageDraw.Draw(im)
    d.polygon([(x * S, y * S) for x, y in arch_pts(CW, 55, CW - 55, 55, CH - 55)], fill=(238, 226, 208, 255))
    stroke(d, arch_pts(CW, 72, CW - 72, 72, CH - 72), TAN + (255,), 3)
    pampas(im, (-10, CH + 10), (150, CH - 390), 74, 4)
    pampas(im, (-30, CH - 40), (290, CH - 170), 58, 5)
    pampas(im, (CW + 10, -10), (CW - 160, 300), 68, 6)
    pampas(im, (CW + 30, 70), (CW - 280, 110), 48, 7)
    d = ImageDraw.Draw(im)
    cx = CW / 2
    spaced(d, cx, 300, TEXT['top'], font('Didot.ttc', 28), BROWN, 8)
    script = font('SnellRoundhand.ttc', 134, 1)
    d.text((cx * S, 460 * S), TEXT['bride'], font=script, fill=BROWN, anchor='ms')
    d.text((cx * S, 545 * S), '&', font=font('SnellRoundhand.ttc', 68), fill=TAN, anchor='ms')
    d.text((cx * S, 670 * S), TEXT['groom'], font=script, fill=BROWN, anchor='ms')
    d.text((cx * S, 752 * S), TEXT['invite'], font=font('Baskerville.ttc', 30, 2), fill=BROWN, anchor='ms')
    stroke(d, [(cx - 70, 800), (cx + 70, 800)], TAN + (255,), 2)
    spaced(d, cx, 885, TEXT['date'], font('Didot.ttc', 52), BROWN, 4)
    spaced(d, cx, 942, TEXT['day'], font('Didot.ttc', 21), BROWN, 3)
    d.text((cx * S, 1012 * S), TEXT['place'], font=font('Baskerville.ttc', 33), fill=BROWN, anchor='ms')
    return im

def make_back():
    im = linen(CW * S, CH * S, (228, 213, 192), 9)
    stroke(ImageDraw.Draw(im), arch_pts(CW, 80, CW - 80, 90, CH - 80), TAN + (255,), 3)
    pampas(im, (CW / 2, CH - 150), (CW / 2 + 40, 420), 110, 11)
    return im

def make_bg():
    im = linen(W * S, H * S, (196, 176, 153), 20)
    pampas(im, (-60, 420), (380, 40), 120, 31)
    pampas(im, (-80, 240), (210, 330), 85, 32)
    pampas(im, (W + 60, H - 380), (W - 380, H - 40), 130, 33)
    pampas(im, (W + 80, H - 200), (W - 190, H - 390), 90, 34)
    y, x = np.mgrid[0:H * S, 0:W * S].astype(np.float32)
    light = 1.14 - .3 * np.clip((x * .6 + y) / (H * S * 1.2), 0, 1)
    a = np.asarray(im.convert('RGB'), np.float32) * light[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')

COVER, INSIDE, BACK, BG = make_cover(), make_inside(), make_back(), make_bg()

def ribbon_band(length, height):
    """satin: soft light and dark bands across the width"""
    y = np.linspace(0, 1, height * S)[:, None]
    shade = 1 + .16 * np.sin(y * np.pi * 2.2) - .22 * (np.abs(y - .5) * 2) ** 4
    a = np.clip(np.array((172, 138, 108), np.float32) * shade[..., None], 0, 255)
    return Image.fromarray(np.repeat(a, length * S, 1).astype(np.uint8)).convert('RGBA')

def ribbon(canvas, t):
    go = smooth(1.0, 2.3, t)
    if go >= 1:
        return
    y = Y0 + 800
    loose = smooth(.7, 1.4, t)                               # bow comes undone
    for side in (-1, 1):                                     # the band parts and slides away
        band = ribbon_band(CW // 2 + 6, 62)
        x = W // 2 - (CW // 2 + 6 if side < 0 else 6) + side * go * 900
        wd.shadow(canvas, (x + 4, y - 20, x + CW // 2 + 6, y + 48), 12, int(70 * (1 - go)))
        if -band.width < int(x * S) < canvas.width:          # skip once fully off screen
            canvas.alpha_composite(band, (max(int(x * S), 0), int((y - 31) * S)), (max(int(-x * S), 0), 0))
    lay = Image.new('RGBA', canvas.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    cx, fall = W / 2, go * go * 900
    def band_line(pts, width):
        stroke(d, pts, (132, 102, 78, 255), width)
        stroke(d, pts, (176, 142, 112, 255), width * .72)
        stroke(d, [(px, py - width * .16) for px, py in pts], (206, 176, 146, 255), width * .16)
    for side in (-1, 1):
        band_line([(cx + side * (12 * q + 110 * q * q * (1 - .5 * loose)), y + 190 * q * (1 + .25 * loose) + fall) for q in np.linspace(0, 1, 30)], 34)
        lw = 150 * (1 - loose)
        if lw > 6:
            band_line([(cx + side * lw * np.sin(q), y + fall - 74 * (1 - loose) * np.sin(2 * q) * .55 - 26 * np.sin(q) * (1 - loose)) for q in np.linspace(0, np.pi, 40)], 36)
    d.rounded_rectangle([(cx - 34) * S, (y - 34 + fall) * S, (cx + 34) * S, (y + 34 + fall) * S], 16 * S, fill=(158, 124, 96, 255))
    canvas.alpha_composite(lay)

def cover(canvas, theta):
    """whole front cover hinged on the left edge, swinging toward the viewer"""
    tex = COVER if theta < np.pi / 2 else BACK
    free, z = X0 + CW * np.cos(theta), -CW * np.sin(theta) * .72
    h_top, h_bot = wd.project(X0, Y0, 0), wd.project(X0, Y0 + CH, 0)
    f_top, f_bot = wd.project(free, Y0, z), wd.project(free, Y0 + CH, z)
    dst = [h_top, f_top, f_bot, h_bot] if h_top[0] <= f_top[0] else [f_top, h_top, h_bot, f_bot]
    if abs(dst[1][0] - dst[0][0]) < 2:
        return
    w, h = tex.size
    warped = tex.transform(canvas.size, Image.PERSPECTIVE, wd.coeffs(dst, [(0, 0), (w, 0), (w, h), (0, h)]), Image.BICUBIC)
    r, g, b, a = warped.split()
    shade = 1 - .3 * np.sin(theta)
    rgb = Image.merge('RGB', (r, g, b)).point(lambda v: int(v * shade)); rgb.putalpha(a)
    canvas.alpha_composite(rgb)

def frame(i):
    t = i / FPS
    canvas = BG.copy()
    theta = np.radians(176) * smooth(2.1, 5.2, t)
    wd.shadow(canvas, (X0 + 4, Y0 + 26, X0 + CW + 16, Y0 + CH + 34), 34, 135)
    canvas.alpha_composite(INSIDE, (X0 * S, Y0 * S))
    under = int(115 * (1 - smooth(2.1, 3.9, t)))
    if under:
        canvas.alpha_composite(Image.new('RGBA', (CW * S, CH * S), (60, 40, 20, under)), (X0 * S, Y0 * S))
    cover(canvas, theta)
    ribbon(canvas, t)
    z = 1 + .12 * smooth(3.2, 7.0, t)                        # slow push-in
    w, h = W * S / z, H * S / z
    box = ((W * S - w) / 2, (H * S - h) / 2, (W * S + w) / 2, (H * S + h) / 2)
    img = canvas.convert('RGB').resize((W, H), Image.LANCZOS, box=box)
    img.save(os.path.join(FRAMES, f'f{i:04d}.png'))
    return i

if __name__ == '__main__':
    os.makedirs(FRAMES, exist_ok=True)
    only = [int(a) for a in sys.argv[1:]]
    with Pool(min(6, os.cpu_count() or 2)) as pool:
        list(pool.imap_unordered(frame, only or range(N)))
    if not only:
        out = os.path.join(wd.OUT, 'wedding_beige.mp4')
        subprocess.run([shutil.which('ffmpeg'), '-y', '-loglevel', 'error', '-framerate', str(FPS),
                        '-i', os.path.join(FRAMES, 'f%04d.png'), '-c:v', 'libx264', '-crf', '17',
                        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], check=True)
        print('saved', out)
