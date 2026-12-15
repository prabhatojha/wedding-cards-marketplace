"""The first maroon-and-gold paper card, full screen, opening as a heart. 9 s, 40 fps, 1080x1920.
The heart splits down the middle, its halves swing open, then the heart window grows past the screen.
usage: python3 wedding_heart.py             all frames + mp4
       python3 wedding_heart.py 0 60 179    only those frames
"""
import os, shutil, subprocess, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import wedding as wd
from wedding import TEXT, GOLD, IVORY, MAROON, paper, foil, flower, vine, border, spaced, font, coeffs, smooth

W, H, FPS, N = 1080, 1920, 40, 360
FRAMES = os.path.join(wd.OUT, 'heart_frames')
wd.S = T = 3                       # texture detail: pages are 800x1422 units, drawn at 3x
PW, PH = 800, 1422
OUT2 = (W * 2, H * 2)              # compositing size
CX, CY = 540, 930                  # heart centre on screen
HW = 340                           # heart half width on screen

def heart_points(n=240):
    t = np.linspace(0, 2 * np.pi, n)
    x = 16 * np.sin(t) ** 3
    y = 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
    k = HW / 16
    return np.stack([CX + x * k, CY - (y + 2.5) * k], 1)
HEART = heart_points()
HTOP, HBOT = HEART[:, 1].min(), HEART[:, 1].max()

def page(rgb, grain, seed):
    return paper(PW * T, PH * T, rgb, grain, seed)

def make_inside():
    im = page(IVORY, 3.0, 1)
    orn = Image.new('L', im.size, 0); d = ImageDraw.Draw(orn)
    border(d, PW, PH, 26, 6); border(d, PW, PH, 42, 2)
    for x, sx in ((60, 1), (PW - 60, -1)):
        for y, sy in ((60, 1), (PH - 60, -1)):
            vine(d, x, y, sx, sy, 190)
    o = 95                                               # centre the wording on the taller page
    flower(d, PW / 2, 205 + o, 62, 12, 3)
    for y in (706 + o, 935 + o):
        for a, b in ((230, 360), (440, 570)):
            d.line([(a * T, y * T), (b * T, y * T)], fill=255, width=2 * T)
        flower(d, PW / 2, y, 24, 8, 2)
    names = Image.new('L', im.size, 0); n = ImageDraw.Draw(names)
    script = font('SnellRoundhand.ttc', 128, 1)
    n.text((PW / 2 * T, (455 + o) * T), TEXT['bride'], font=script, fill=255, anchor='ms')
    n.text((PW / 2 * T, (540 + o) * T), '&', font=font('SnellRoundhand.ttc', 68), fill=255, anchor='ms')
    n.text((PW / 2 * T, (660 + o) * T), TEXT['groom'], font=script, fill=255, anchor='ms')
    im.alpha_composite(foil(orn))
    d = ImageDraw.Draw(im)
    d.bitmap((0, 0), names, fill=MAROON + (255,))
    spaced(d, PW / 2, 306 + o, TEXT['top'], font('Didot.ttc', 24), (90, 66, 52), 4)
    for i, ln in enumerate(TEXT['invite'].split('\n')):
        d.text((PW / 2 * T, (784 + o + i * 46) * T), ln, font=font('Baskerville.ttc', 32, 2), fill=(80, 58, 48), anchor='ms')
    spaced(d, PW / 2, 1025 + o, 'SUNDAY  ·  14 FEBRUARY 2027', font('Didot.ttc', 30), MAROON, 2)
    d.text((PW / 2 * T, (1074 + o) * T), TEXT['time'], font=font('Baskerville.ttc', 29, 2), fill=(80, 58, 48), anchor='ms')
    d.text((PW / 2 * T, (1134 + o) * T), TEXT['place'], font=font('Baskerville.ttc', 34), fill=(80, 58, 48), anchor='ms')
    return im.resize(OUT2, Image.LANCZOS)

def make_cover():
    im = page(MAROON, 4.0, 2)
    orn = Image.new('L', im.size, 0); d = ImageDraw.Draw(orn)
    border(d, PW, PH, 24, 5); border(d, PW, PH, 40, 2)
    for x, sx in ((58, 1), (PW - 58, -1)):
        for y, sy in ((58, 1), (PH - 58, -1)):
            vine(d, x, y, sx, sy, 230)
    spaced(d, PW / 2, 255, 'WEDDING  INVITATION', font('Didot.ttc', 36), 255, 5)
    spaced(d, PW / 2, PH - 235, 'WITH LOVE', font('Didot.ttc', 28), 255, 8)
    u = PW / W                                            # screen px -> page units
    centre = np.array([CX, CY])
    for grow, wdt in ((1.06, 6), (1.11, 2)):
        pts = (HEART - centre) * grow + centre
        d.line([(x * u * T, y * u * T) for x, y in pts], fill=255, width=wdt * T, joint='curve')
    for x, y in ((HEART - centre) * 1.17 + centre)[::6]:
        d.ellipse([(x * u - 3.5) * T, (y * u - 3.5) * T, (x * u + 3.5) * T, (y * u + 3.5) * T], fill=255)
    im.alpha_composite(foil(orn))
    return im.resize(OUT2, Image.LANCZOS)

def make_patch(rgb, seed, monogram):
    """the two heart pieces: a full-screen sheet cut along the heart"""
    im = page(rgb, 3.5, seed)
    orn = Image.new('L', im.size, 0); d = ImageDraw.Draw(orn)
    u = PW / W
    centre = np.array([CX, CY])
    d.line([(x * u * T, y * u * T) for x, y in (HEART - centre) * .93 + centre], fill=255, width=4 * T, joint='curve')
    d.line([(x * u * T, y * u * T) for x, y in (HEART - centre) * .88 + centre], fill=255, width=1 * T, joint='curve')
    if monogram:
        flower(d, CX * u, (CY - 30) * u, 175, 24, 1)
        orn = orn.point(lambda v: v)
        ImageDraw.Draw(orn).ellipse([(CX * u - 112) * T, ((CY - 30) * u - 112) * T, (CX * u + 112) * T, ((CY - 30) * u + 112) * T], fill=0, outline=255, width=3 * T)
        ImageDraw.Draw(orn).text((CX * u * T, (CY - 24) * u * T), f"{TEXT['bride'][0]} & {TEXT['groom'][0]}",
                                 font=font('SnellRoundhand.ttc', 92, 1), fill=255, anchor='mm')
    else:
        for j in range(14):
            for i in range(9):
                flower(d, 40 + i * 92 + (j % 2) * 46, 200 + j * 80, 22, 8, 1)
        orn = orn.point(lambda v: v * 3 // 4)
    im.alpha_composite(foil(orn))
    return im.resize(OUT2, Image.LANCZOS)

def heart_mask():
    m = Image.new('L', (W * 4, H * 4), 0)
    ImageDraw.Draw(m).polygon([(x * 4, y * 4) for x, y in HEART], fill=255)
    return m.resize(OUT2, Image.LANCZOS)

INSIDE, COVER = make_inside(), make_cover()
MASK = heart_mask()
FRONT, BACK = make_patch((124, 26, 46), 5, True), make_patch((236, 214, 190), 6, False)
HOLED = COVER.copy()
HOLED.putalpha(Image.fromarray(255 - np.asarray(MASK)))

def half(tex, side):
    """one half of the heart, side -1 left, +1 right, cropped to its box"""
    cut = tex.copy(); cut.putalpha(MASK)
    x0, x1 = (CX - HW - 4, CX) if side < 0 else (CX, CX + HW + 4)
    return cut.crop((x0 * 2, int(HTOP - 4) * 2, x1 * 2, int(HBOT + 4) * 2))
HALVES = {s: (half(FRONT, s), half(BACK, -s)) for s in (-1, 1)}
YT, YB = int(HTOP - 4), int(HBOT + 4)

def project(x, y, z):
    k = 2400 / (2400 + z)
    return ((CX + (x - CX) * k) * 2, (CY + (y - CY) * k) * 2)

def swing(canvas, side, theta):
    front, back = HALVES[side]
    showing_front = theta < np.pi / 2
    tex = front if showing_front else back
    width = HW + 4
    hinge = CX + side * width
    free = hinge - side * width * np.cos(theta)
    z = -width * np.sin(theta)
    h0, h1 = project(hinge, YT, 0), project(hinge, YB, 0)
    f0, f1 = project(free, YT, z), project(free, YB, z)
    dst = [h0, f0, f1, h1] if h0[0] <= f0[0] else [f0, h0, h1, f1]
    if abs(dst[1][0] - dst[0][0]) < 2:
        return
    w, h = tex.size
    warped = tex.transform(OUT2, Image.PERSPECTIVE, coeffs(dst, [(0, 0), (w, 0), (w, h), (0, h)]), Image.BICUBIC)
    drop = warped.getchannel('A').resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(6)).resize(OUT2, Image.BILINEAR)
    sh = Image.new('RGBA', OUT2, (20, 0, 6, 0)); sh.putalpha(drop.point(lambda v: int(v * .5)))
    canvas.alpha_composite(sh, (0, 40))
    r, g, b, a = warped.split()
    shade = 1 - .34 * np.sin(theta)
    rgb = Image.merge('RGB', (r, g, b)).point(lambda v: int(v * shade)); rgb.putalpha(a)
    canvas.alpha_composite(rgb)

def zoom_about(layer, z):
    k = 1 / z
    return layer.transform(OUT2, Image.AFFINE, (k, 0, CX * 2 * (1 - k), 0, k, CY * 2 * (1 - k)), Image.BILINEAR)

def little_hearts(canvas, t):
    r = np.random.RandomState(17)
    a = smooth(3.8, 4.8, t)
    if a <= 0:
        return
    lay = Image.new('RGBA', OUT2, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    base = (HEART - np.array([CX, CY])) / HW
    for i in range(26):
        side = -1 if i % 2 else 1                          # margins only, clear of the wording
        x = 540 + side * r.uniform(400, 510); y0, v, ph = r.uniform(200, 2300), r.uniform(70, 150), r.uniform(0, 6.3)
        y = y0 - v * (t - 3.8)
        s = r.uniform(10, 24)
        px = x + 16 * np.sin(t * 1.5 + ph)
        col = [(178, 34, 62), (220, 92, 112), GOLD][i % 3]
        d.polygon([((px + bx * s) * 2, (y + by * s) * 2) for bx, by in base[::5]], fill=col + (int(220 * a),))
    canvas.alpha_composite(lay)

def frame(i):
    t = i / FPS / 1.5                                       # story time: everything 1.5x slower
    theta = np.radians(168) * smooth(.9, 3.0, t)
    p = smooth(2.7, 5.0, t)
    grow = 15.0 ** p                                        # heart window expands past the screen
    s = 1.0 + .06 * (1 - smooth(2.7, 5.4, t))               # inside card settles into place
    canvas = zoom_about(INSIDE, s)
    dim = int(120 * (1 - smooth(1.0, 3.2, t)))
    if dim:
        canvas.alpha_composite(Image.new('RGBA', OUT2, (40, 8, 12, dim)))
    if p < 1:
        top = HOLED.copy()
        if theta == 0:
            top = COVER.copy()
        for side in (-1, 1):
            swing(top, side, theta)
        if theta == 0:
            seam = ImageDraw.Draw(top)
            seam.line([(CX * 2, (CY - HW * 2.5 / 16 - 5 * HW / 16) * 2), (CX * 2, HBOT * 2)], fill=(240, 208, 130, 255), width=3)
        if grow > 1.001:
            top = zoom_about(top, grow)
        sh = top.getchannel('A').resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(9)).resize(OUT2, Image.BILINEAR)
        shade = Image.new('RGBA', OUT2, (30, 4, 10, 0)); shade.putalpha(sh.point(lambda v: int(v * .45)))
        canvas.alpha_composite(shade, (0, 30))
        canvas.alpha_composite(top)
    little_hearts(canvas, t)
    canvas.convert('RGB').resize((W, H), Image.LANCZOS).save(os.path.join(FRAMES, f'f{i:04d}.png'))
    return i

if __name__ == '__main__':
    os.makedirs(FRAMES, exist_ok=True)
    only = [int(a) for a in sys.argv[1:]]
    with Pool(min(6, os.cpu_count() or 2)) as pool:
        list(pool.imap_unordered(frame, only or range(N)))
    if not only:
        out = os.path.join(wd.OUT, 'wedding_heart.mp4')
        subprocess.run([shutil.which('ffmpeg'), '-y', '-loglevel', 'error', '-framerate', str(FPS),
                        '-i', os.path.join(FRAMES, 'f%04d.png'), '-c:v', 'libx264', '-crf', '17',
                        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], check=True)
        print('saved', out)
