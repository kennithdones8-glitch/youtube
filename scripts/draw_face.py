"""Draws Milo's painted face (muzzle, nose, whiskers) to assets/milo_face.png.

Coordinates are those of the owner's reference drawing, enlarged four times from its point (430, 490).
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

X0, Y0, W, H = -250, -100, 2316, 1236  # canvas window; blender/host.py uses the same numbers
CX = 908


def soft(shapes, blur):
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    for kind, pts in shapes:
        q = [(x - X0, y - Y0) for x, y in pts]
        d.ellipse([*q[0], *q[1]], fill=255) if kind == "o" else d.polygon(q, fill=255)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(blur)), float) / 255


def oval(x, y, rx, ry):
    return ("o", [(x - rx, y - ry), (x + rx, y + ry)])


def both(x, y, rx, ry):
    return [oval(CX - x, y, rx, ry), oval(CX + x, y, rx, ry)]


def stroke(img, pts, w0, w1, value, blur=1.2):
    """Tapered curve through three points."""
    S = 2
    m = Image.new("L", (W * S, H * S), 0)
    d = ImageDraw.Draw(m)
    a, b, c = (np.array(p, float) for p in pts)
    for t in np.linspace(0, 1, 260):
        p = (a * (1 - t) ** 2 + 2 * b * t * (1 - t) + c * t * t - (X0, Y0)) * S
        r = (w0 + (w1 - w0) * t) * S / 2
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=255)
    k = np.asarray(m.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(blur)), float) / 255
    img += (value - img) * k


def main(out):
    g = np.zeros((H, W))

    def layer(shapes, blur, value, amount=1.0):
        nonlocal g
        g = g + (value - g) * soft(shapes, blur) * amount

    layer([oval(CX, 560, 560, 330)], 130, 58)
    layer(both(480, 505, 280, 78), 40, 118, .95)      # light under the eyes
    layer(both(300, 660, 240, 135), 75, 94, .7)
    layer(both(180, 610, 65, 120), 45, 40, .8)       # shadow either side of the nose
    layer([("p", [(CX - 70, 480), (CX + 70, 480), (CX + 125, 700), (CX - 125, 700)])], 26, 116)
    layer(both(165, 840, 215, 130), 46, 100)          # cheeks
    layer([oval(CX, 1045, 170, 60)], 34, 72)         # chin
    layer([oval(CX, 690, 85, 16)], 9, 158, .8)       # light on the nose
    layer([("p", [(CX - 95, 712), (CX + 95, 712), (CX + 26, 800), (CX - 26, 800)])], 13, 66, .8)
    for s in (-1, 1):
        stroke(g, [(CX + s * 150, 712), (CX + s * 120, 742), (CX + s * 62, 774)], 16, 26, 12, 4)
        stroke(g, [(CX + s * 172, 712), (CX + s * 145, 745), (CX + s * 104, 772)], 5, 13, 235, 1.6)
        for a, b, c, w in (((395, 725), (590, 690), (800, 650), 13), ((330, 772), (560, 758), (770, 752), 6), ((400, 822), (560, 806), (745, 826), 13),
                           ((330, 872), (500, 868), (690, 892), 12), ((350, 905), (480, 925), (640, 945), 10), ((330, 938), (420, 975), (520, 1008), 9)):
            stroke(g, [(CX + s * a[0], a[1]), (CX + s * b[0], b[1]), (CX + s * c[0], c[1])], w * .75, 2.5, 248, 1.1)
    stroke(g, [(CX, 790), (CX - 4, 850), (CX, 912)], 26, 13, 14, 4)
    v = (np.clip(g, 0, 255) / 255) ** (1 / .6) * 255  # the reference was studied brightened; undo that
    rgb = np.stack([v, v, np.minimum(255, v * 1.02)], -1).round().astype("uint8")
    Image.fromarray(rgb).save(out, optimize=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parents[1] / "assets" / "milo_face.png")
