"""Builds Milo's face from the owner's own artwork: python scripts/milo_from_art.py open.png closed.png

Keeps the original soft shading, and repaints cleanly only what video compression broke (whiskers, eye edges).
Writes to assets/milo/. The owner agreed to publish these files with the project; the photo and video themselves stay out.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 2316, 1236               # same window on the drawing as scripts/draw_face.py
K = 1.12                        # points below were traced on a view reduced by this much
OUT = Path(__file__).parents[1] / "assets" / "milo"
EYES = {"L": (702, 405), "R": (1626, 397)}  # patch centres on the canvas
PW, PH = 620, 460


def curve(pts, closed=False, n=24):
    """Smooth curve through points."""
    p = [np.array(q, float) for q in pts]
    p = [p[-1], *p, p[0], p[1]] if closed else [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + ([] if closed else [p[-2]])


def mask(size, draw, blur, ss=3):
    m = Image.new("L", (size[0] * ss, size[1] * ss), 0)
    draw(ImageDraw.Draw(m), ss)
    return np.asarray(m.resize(size, Image.LANCZOS).filter(ImageFilter.GaussianBlur(blur)), float)[..., None] / 255


def poly(size, pts, blur, ox=0, oy=0):
    return mask(size, lambda d, s: d.polygon([((x - ox) * s, (y - oy) * s) for x, y in pts], fill=255), blur)


def stroke(size, pts, w0, w1, blur, ox=0, oy=0):
    c = curve(pts, n=int(sum(np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])) / (len(pts) - 1)) + 2)

    def draw(d, s):
        for i, (x, y) in enumerate(c):
            t = i / (len(c) - 1)
            r = (w0 + (w1 - w0) * t) * min(1, .35 + 5 * t) * s / 2
            x, y = (x - ox) * s, (y - oy) * s
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    return mask(size, draw, blur)


def over(img, value, m):
    return img + (np.array(value, float) - img) * m


def k(pts):
    return [(x * K, y * K) for x, y in pts]


FACE = k([(330, 420), (470, 200), (800, 150), (1035, 140), (1260, 150), (1610, 190), (1760, 420), (1740, 660), (1640, 860), (1330, 1000), (1035, 1050), (760, 1000), (450, 860), (350, 660)])
WHISKERS = [([(720, 742), (520, 694), (335, 680)], 9), ([(660, 772), (520, 764), (400, 772)], 5), ([(640, 822), (520, 812), (400, 834)], 8), ([(775, 868), (610, 880), (435, 890)], 9), ([(750, 902), (640, 918), (515, 945)], 8), ([(775, 928), (690, 945), (590, 970)], 6),
            ([(1425, 738), (1600, 696), (1830, 690)], 9), ([(1470, 742), (1630, 716), (1800, 716)], 7), ([(1450, 770), (1560, 764), (1650, 770)], 5), ([(1420, 822), (1560, 813), (1730, 836)], 9), ([(1340, 868), (1490, 880), (1640, 890)], 9), ([(1365, 900), (1470, 916), (1580, 944)], 8), ([(1320, 925), (1400, 950), (1495, 985)], 6)]


def shading(path):
    """The drawing's own soft greys, without whiskers, eyes or anything beyond the face."""
    im = Image.open(path).convert("RGB").crop((367, 465, 947, 774))
    small = (580, 309)
    inside = np.asarray(Image.fromarray((poly((W, H), FACE, 1)[..., 0] * 255).astype("uint8")).resize(small)) > 100
    a = np.asarray(im, float) * inside[..., None]
    lum = Image.fromarray(a.mean(2).astype("uint8"))
    opened = lum.filter(ImageFilter.MinFilter(7)).filter(ImageFilter.MaxFilter(7))
    hole = np.asarray(lum, float) - np.asarray(opened, float) > 16
    hole[:115] = False
    hole = np.asarray(Image.fromarray((hole * 255).astype("uint8")).filter(ImageFilter.MaxFilter(5))) > 0
    keep = np.zeros_like(hole)
    keep[155:205, 235:350] = True                                   # nose: its highlight belongs to the shading
    hole &= ~keep
    hole |= np.asarray(lum) > 125
    y, x = np.mgrid[0:309, 0:580]
    for cx, cy in EYES.values():
        hole |= ((x - cx / 4) / 66) ** 2 + ((y - cy / 4 - 2) / 48) ** 2 < 1
    # fill holes from their surroundings
    b = a.copy()
    b[hole] = 0
    w = (~hole).astype(float)
    fill, seen = np.zeros_like(a), np.zeros(hole.shape)
    for r in (3, 7, 16, 36):
        num = np.stack([blur(b[..., c], r) for c in range(3)], -1)
        den = blur(w, r)
        ok = (den > .06) & (seen == 0)
        fill[ok] = (num / np.maximum(den, 1e-6)[..., None])[ok]
        seen[ok] = 1
    a[hole] = fill[hole]
    a = np.stack([blur(a[..., c], 1.1) for c in range(3)], -1)
    g = a.mean(2, keepdims=True)
    a = g + (a - g) * .35                                           # compression left coloured blotches
    big = np.stack([np.asarray(Image.fromarray(a[..., c].astype("float32")).resize((W, H), Image.BICUBIC)) for c in range(3)], -1)
    return big * poly((W, H), FACE, 46)


def blur(a, r):
    n = int(3 * r) + 1
    q = np.exp(-np.arange(-n, n + 1) ** 2 / (2 * r * r))
    q /= q.sum()
    p = np.pad(a, n, "edge")
    p = np.apply_along_axis(lambda v: np.convolve(v, q, "valid"), 0, p)
    return np.apply_along_axis(lambda v: np.convolve(v, q, "valid"), 1, p)


def eye(side):
    """Open eye, traced from the drawing: bright ring thick at the sides, black round, cloudy highlight, dark grey iris."""
    cx, cy = EYES[side]
    ox, oy, m, size = cx - PW / 2, cy - PH / 2, (-1 if side == "L" else 1), (PW, PH)
    img = np.zeros((PH, PW, 3))
    ring, n = [], 90
    ic = (cx + 4 * m, cy - 6)
    for i in range(n + 1):
        t = i / n
        a = np.radians(-68 + 293 * t)                                # from the outer upper tip, under, to the inner upper tip
        fat = min(1, 3.2 * t, 5 * (1 - t)) ** .75
        c, s = np.cos(a), np.sin(a)
        th = (34 + 36 * c * c * (1 if c > 0 else .72)) * fat
        ring.append(((c * 158 * m, s * 141), (c * (158 + th) * m, s * (141 + th))))
    tilt = -.13 * m
    rot = lambda x, y: (ic[0] + x * np.cos(tilt) - y * np.sin(tilt), ic[1] + x * np.sin(tilt) + y * np.cos(tilt))
    pts = [rot(*p[0]) for p in ring] + [rot(*p[1]) for p in ring[::-1]]
    img = over(img, (150, 150, 165), poly(size, pts, 11, ox, oy) * .5)   # soft bloom
    img = over(img, (250, 250, 253), poly(size, pts, 1.7, ox, oy))
    oval = lambda x, y, rx, ry: [(x + rx * np.cos(q), y + ry * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 80, endpoint=False)]
    iris = poly(size, oval(ic[0], ic[1] + 6, 126, 116), 4, ox, oy)
    y = (np.arange(PH) + oy - ic[1])[:, None, None]
    img = img * (1 - iris) + iris * (np.array([64, 63, 70]) * np.clip(.45 + (y + 40) / 190, .35, 1.05))
    for a in range(20, 165, 14):                                     # faint fibres
        q = np.radians(a)
        img = over(img, (88, 87, 95), stroke(size, [(ic[0] + 48 * np.cos(q), ic[1] + 44 * np.sin(q)), (ic[0] + 80 * np.cos(q), ic[1] + 74 * np.sin(q)), (ic[0] + 112 * np.cos(q), ic[1] + 100 * np.sin(q))], 7, 3, 4, ox, oy) * .35)
    H_ = {"L": [(534, 326), (536, 290), (566, 254), (625, 240), (682, 256), (717, 298), (700, 332), (640, 346), (560, 345)],
          "R": [(1342, 338), (1346, 306), (1378, 262), (1436, 226), (1496, 226), (1520, 256), (1510, 300), (1476, 328), (1400, 344)]}[side]
    img = over(img, (246, 247, 252), poly(size, curve(k(H_), True), 3, ox, oy))
    d = {"L": (596, 368), "R": (1386, 371)}[side]
    img = over(img, (225, 226, 232), poly(size, oval(d[0] * K, d[1] * K, 15, 13), 3, ox, oy))
    tear = {"L": (834, 474), "R": (1254, 466)}[side]
    img = over(img, (0, 0, 0), poly(size, oval(tear[0] * K, tear[1] * K, 46, 38), 9, ox, oy) * .8)
    img = over(img, (244, 244, 248), poly(size, oval(tear[0] * K, tear[1] * K, 15, 14), 2.2, ox, oy))
    al = poly(size, [rot(*(q * r for q, r in zip((np.cos(a), np.sin(a)), (252, 196)))) for a in np.linspace(0, 2 * np.pi, 90)], 14, ox, oy)
    al = np.maximum(al, poly(size, oval(tear[0] * K, tear[1] * K, 38, 34), 8, ox, oy))
    return np.concatenate([img, al * 255], -1)


def shut(path, side):
    """Closed eye, straight from the drawing."""
    v = Image.open(path).convert("RGB")
    s, nose, at = 8.87, (218.8, 348.0), (1148, 797)                  # where that frame's nose lies on the canvas
    cx, cy = EYES[side]
    cy += 40
    box = tuple((q - a) / s + n for q, a, n in ((cx - PW / 2, at[0], nose[0]), (cy - PH / 2, at[1], nose[1]), (cx + PW / 2, at[0], nose[0]), (cy + PH / 2, at[1], nose[1])))
    img = np.asarray(v.resize((PW, PH), Image.BICUBIC, box=box).filter(ImageFilter.GaussianBlur(5)), float)
    g = img.mean(2, keepdims=True)
    img = g + (img - g) * .35
    ln = {"L": [(562, 401), (712, 479), (850, 514), (906, 506)], "R": [(1425, 491), (1537, 470), (1737, 389), (1837, 354)]}[side]
    ox, oy = cx - PW / 2, cy - PH / 2
    soft_ = np.stack([blur(np.minimum(img[..., c], 92), 7) for c in range(3)], -1)
    img = over(img, soft_, stroke((PW, PH), ln, 60, 60, 9, ox, oy))      # its pixel steps go, a clean lash line replaces them
    img = over(img, (0, 0, 0), stroke((PW, PH), [(x, y - 17) for x, y in ln], 22, 22, 7, ox, oy) * .8)
    img = over(img, (196, 196, 198), stroke((PW, PH), ln if side == "R" else ln[::-1], 9, 3, 1.8, ox, oy))
    al = mask((PW, PH), lambda d, q: d.ellipse([50 * q, 75 * q, (PW - 50) * q, (PH - 75) * q], fill=255), 26)
    return np.concatenate([img, al * 255], -1)


def save(a, name):
    Image.fromarray(np.clip(a, 0, 255).round().astype("uint8")).save(OUT / name)


def main(opened, closed):
    OUT.mkdir(exist_ok=True)
    f = shading(opened)
    for pts, w in WHISKERS:
        f = over(f, (238, 238, 242), stroke((W, H), k(pts), w, 2, 1.3) * (.95 if w > 5 else .45))
    for s, a, b, c in ((-1, (885, 722), (915, 750), (945, 778)), (1, (1190, 735), (1150, 760), (1102, 786))):
        f = over(f, (6, 6, 7), stroke((W, H), k([(a[0] - s * 22, a[1] - 6), (b[0] - s * 22, b[1]), (c[0] - s * 18, c[1])]), 14, 20, 5))
        f = over(f, (225, 225, 228), stroke((W, H), k([a, b, c]), 5, 12, 2) * (.95 if s < 0 else .7))
    save(f, "milo_face.png")
    for e in "LR":
        save(eye(e), f"milo_open_{e}.png")
        save(shut(closed, e), f"milo_shut_{e}.png")


if __name__ == "__main__":
    main(*sys.argv[1:3])
