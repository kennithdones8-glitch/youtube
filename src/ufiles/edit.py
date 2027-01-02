"""Cut the film: frames + captions + branding + sound -> one 1080x1920 H.264/AAC MP4."""
import json
import re
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import config
from .research import flat

W, H = 1080, 1920
AMBER, BONE, INK = (255, 176, 46), (244, 238, 226), (8, 14, 18)
CAP_Y = 1430  # above the Shorts title and buttons
CREDIT_Y = 1590  # who took a real picture, under the captions
OVERLAP = 8  # frames shared by neighbouring shots for transitions


@lru_cache
def font(name, size):
    f = ImageFont.truetype(str(config.FONTS / {"anton": "Anton-Regular.ttf", "archivo": "Archivo-Variable.ttf"}[name]), size)
    if name == "archivo":
        f.set_variation_by_axes([112, 700] if f.get_variation_axes()[0].get("maximum", 0) < 200 else [700, 112])
    return f


def groups(words, most=3):
    """Caption cards: up to 3 short words, never crossing a sentence or a shot."""
    out, cur = [], []
    for w in words:
        if cur and (w["shot"] != cur[-1]["shot"] or len(cur) >= most or sum(len(x["w"]) + 1 for x in cur) + len(w["w"]) > 17 or re.search(r"[.?!,;:]$", cur[-1]["w"]) or w["s"] - cur[-1]["e"] > .6):
            out.append(cur)
            cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    cards = [{"words": g, "s": g[0]["s"], "e": g[-1]["e"]} for g in out]
    for a, b in zip(cards, cards[1:]):
        a["e"] = b["s"] if b["s"] - a["e"] < .5 else a["e"] + .15
    if cards:
        cards[-1]["e"] += .3
    return cards


HEART = ("0110110", "1111111", "1111111", "0111110", "0011100", "0001000")


@lru_cache(maxsize=4)
def heart(kind, px=6):
    """One pixel heart: full, lost, or lit for the moment it is lost."""
    fill = {"full": (232, 36, 48), "lost": (96, 100, 112), "hit": (255, 255, 255)}[kind]
    w, h = len(HEART[0]) + 2, len(HEART) + 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    on = {(x + 1, y + 1) for y, r in enumerate(HEART) for x, c in enumerate(r) if c == "1"}
    for x, y in on:
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            im.putpixel((x + a, y + b), (18, 12, 16, 255))
    for x, y in on:
        im.putpixel((x, y), (*fill, 255))
    if kind == "full":
        im.putpixel((2, 2), (255, 190, 190, 255))
    return im.resize((w * px, h * px), Image.NEAREST)


def hearts(im, shot, heads, k, fps):
    """Everybody's health over their head. Hearts are lost one after another, a third into the shot, or with the blink."""
    bars = []
    for who, (a, b) in (shot.get("hearts") or {}).items():
        if who in heads and heads[who]:
            x, y = heads[who][min(k, len(heads[who]) - 1)]
            if .04 < x < .96:
                bars.append([x * W, y * H, a, b])
    step, wide = 42, 42 * 10
    bars.sort()
    for i, bar in enumerate(bars):
        bar[0] = max(wide / 2 + 24, min(W - wide / 2 - 24, bar[0]))
        if i and bar[0] - bars[i - 1][0] < wide + 24:  # two bars never touch
            mid = min(max((bar[0] + bars[i - 1][0]) / 2, wide + 36), W - wide - 36)
            bars[i - 1][0], bar[0] = mid - wide / 2 - 12, mid + wide / 2 + 12
    late = any(m.get("act") == "blink" for m in shot.get("cast") or [])  # not before the blink that costs them
    t = k / fps - (.72 if late else .33) * shot["duration"]
    for x, y, a, b in bars:
        y = max(190, y - 60)
        for j in range(10):
            gone = t - (a - 1 - j) * .07 if b <= j < a else None  # the last heart goes first
            kind = "full" if j < b or (gone is not None and gone < 0) else "hit" if gone is not None and gone < .12 else "lost"
            g = heart(kind)
            im.paste(g, (int(x - wide / 2 + step * j - 6), int(y - (10 if kind == "hit" else 0))), g)


@lru_cache(maxsize=512)
def loud_card(words, hot):
    """Captions for comedy: wide, heavy letters with a thick dark edge."""
    f = ImageFont.truetype(str(config.FONTS / "Archivo-Variable.ttf"), 92)
    f.set_variation_by_axes([900 if a["maximum"] > 200 else 118 for a in f.get_variation_axes()])
    texts = [w.upper().strip('"') for w in words]
    space = f.getlength(" ") * 1.1
    width = sum(f.getlength(t) for t in texts) + space * (len(texts) - 1)
    im = Image.new("RGBA", (int(width) + 120, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for edge in (True, False):
        x = 60
        for i, t in enumerate(texts):
            if edge:
                d.text((x, 52), t, font=f, fill=(16, 13, 20, 255), stroke_width=15, stroke_fill=(16, 13, 20, 255))
                d.text((x, 59), t, font=f, fill=(16, 13, 20, 255), stroke_width=15, stroke_fill=(16, 13, 20, 255))
            else:
                d.text((x, 52), t, font=f, fill=(255, 218, 51, 255) if i == hot else (255, 255, 255, 255))
            x += f.getlength(t) + space
    k = min(1.0, 940 / width)
    return im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS) if k < 1 else im


@lru_cache(maxsize=512)
def card_image(words, hot, strong):
    f = font("anton", 104)
    texts = [w.upper().strip('"') for w in words]
    space = f.getlength(" ") * 1.15
    width = sum(f.getlength(t) for t in texts) + space * (len(texts) - 1)
    k = min(1.0, 900 / width)
    im = Image.new("RGBA", (int(width) + 120, 220), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    x = 60
    for i, t in enumerate(texts):
        c = AMBER if i == hot or i in strong else BONE
        ImageDraw.Draw(sh).text((x, 32), t, font=f, fill=(0, 0, 0, 235), stroke_width=10, stroke_fill=(0, 0, 0, 235))
        ImageDraw.Draw(im).text((x, 32), t, font=f, fill=(*c, 255), stroke_width=4, stroke_fill=(*INK, 255))
        x += f.getlength(t) + space
    out = Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)), im)
    return out.resize((int(out.width * k), int(out.height * k)), Image.LANCZOS) if k < 1 else out


def wordmark(size, name):
    """The channel name set as a case-file label: small line, big line, tab notch."""
    a, _, b = name.upper().partition(" ")
    if not b:
        a, b = "", name
    lead = ""
    if len(a) < 4 and a:  # "BRO" on its own line would be too small to read: the whole name goes on the big line, its first word in the channel's colour
        lead, a, b = a + " ", "", f"{a} {b}"
    while size > 40 and max(font("anton", size).getlength(b), font("archivo", int(size * .3)).getlength(a)) + size > W - 60:
        size -= 6  # a long name is set smaller, never cut off
    f1, f2 = font("archivo", int(size * .30)), font("anton", size)
    w = int(f2.getlength(b)) + size
    im = Image.new("RGBA", (w, int(size * 2.1)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((size * .5, 0), a, font=f1, fill=(*AMBER, 255))
    d.text((size * .5, size * .28), b, font=f2, fill=(*BONE, 255))
    if lead:
        d.text((size * .5, size * .28), lead, font=f2, fill=(*AMBER, 255))
    y = int(size * 1.68)
    d.polygon([(size * .5, y), (size * 1.5, y), (size * 1.62, y + size * .09), (w - size * .5, y + size * .09), (w - size * .5, y + size * .13), (size * .5, y + size * .13)], fill=(*AMBER, 255))
    return im


def alpha(im, k):
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * max(0, min(1, k)))))
    return im


def colour(c):
    """The channel's own colour, used for everything written in the video."""
    global AMBER
    new = tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    if new != tuple(AMBER):
        AMBER = new
        card_image.cache_clear()


def label(number, title, series="FILE"):
    """Opening tag: the case-file stamp that replaces a channel intro."""
    f, g = font("archivo", 34), font("anton", 46)
    a, b = f"{series} {number:03d}", title.upper()
    if g.getlength(b) > 820:  # too wide for the screen: keep the name, then make it smaller if it still does not fit
        b = re.split(r"[,:]", b)[0].strip()
        g = font("anton", min(46, int(46 * 820 / g.getlength(b))))
    w = int(max(f.getlength(a), g.getlength(b))) + 60
    im = Image.new("RGBA", (w, 132), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 8, 131), fill=(*AMBER, 255))
    d.rectangle((8, 0, w, 131), fill=(*INK, 175))
    d.text((32, 12), a, font=f, fill=(*AMBER, 255))
    d.text((32, 52), b, font=g, fill=(*BONE, 255))
    return im


@lru_cache(maxsize=32)
def credit_line(text):
    f = font("archivo", 25)
    im = Image.new("RGBA", (int(f.getlength(text)) + 36, 44), (*INK, 150))
    ImageDraw.Draw(im).text((18, 7), text, font=f, fill=(*BONE, 235))
    return im


FULL = [f"scale={W}:{H}:flags=lanczos", "unsharp=5:5:0.55:5:5:0"]


def damaged(folder):
    """Rendered pictures that were not written to their end."""
    out = []
    for p in Path(folder).glob("*/**/[0-9]*.png"):
        with p.open("rb") as f:
            f.seek(max(0, p.stat().st_size - 12))
            if b"IEND" not in f.read():
                out.append(p)
    return out


class Clip:
    """Streams one shot's frames at full size. Motion interpolation fills in when frames were rendered on twos,
    separately for each camera angle, so nothing ever smears across a cut."""

    def __init__(self, folder, step, fps, count):
        self.folder, self.step, self.fps = Path(folder), step, fps
        src = sorted(self.folder.glob("[0-9]*.png"))
        if not src:
            raise RuntimeError(f"No rendered frames in {folder}")
        mark = self.folder / "spec.json"
        sp = json.loads(mark.read_text()) if mark.exists() else {}
        cuts = [c[0] for c in sp.get("parts") or sp.get("cuts") or []]
        steps = {p[0]: p[2] for p in sp.get("parts") or []}
        edges = sorted({0, *(c for c in cuts if 0 < c < count)}) + [None]
        self.parts = []  # (frames, how many output frames they cover, one real frame in how many)
        for a, b in zip(edges, edges[1:]):
            part = [p for p in src if int(p.stem) >= a and (b is None or int(p.stem) < b)]
            if part:
                self.parts.append((part, None if b is None else b - a, steps.get(a, step)))
        self.fill = {int(p.stem): p for p in self.folder.glob("fill/[0-9]*.png")}  # really drawn, because he moves too fast there to be worked out
        self.held = 0
        self.p, self.last, self.count, self.i, self.left, self.k = None, None, count, 0, 0, 0
        self.open()

    def open(self):
        if self.p:
            self.close()
        src, self.left, self.step = self.parts[self.k]
        self.at = int(src[0].stem)
        self.k += 1
        lst = self.folder / f"list{self.k}.txt"
        lst.write_text("".join(f"file '{p.name}'\nduration {self.step / self.fps:.6f}\n" for p in src + [src[-1]] * 3))
        rate = f"{self.fps / self.step:.6f}"
        vf = [f"settb=1/90000,setpts=N/{rate}/TB,fps={rate}"]  # counted, not timed: a picture list keeps time in 1/25 s, which showed some frames twice
        if self.step > 1:
            vf.append(f"minterpolate=fps={self.fps}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none")
        vf += FULL
        self.p = subprocess.Popen([config.ffmpeg(), "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-vf", ",".join(vf), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)

    def next(self):
        if self.left == 0:
            self.open()
        b = self.p.stdout.read(W * H * 3)
        if len(b) == W * H * 3:
            self.last, self.held = np.frombuffer(b, np.uint8).reshape(H, W, 3), 0
        elif self.last is None:
            raise RuntimeError("Could not decode rendered frames")
        else:  # a few held frames round off the end of a shot; more means that pictures are missing
            self.held += 1
            if self.held > 2 * OVERLAP:
                raise RuntimeError(f"The pictures of {self.folder.name} stop too early")
        if self.step > 1 and self.at in self.fill:
            self.last = np.frombuffer(subprocess.run([config.ffmpeg(), "-v", "error", "-i", str(self.fill[self.at]), "-vf", ",".join(["format=yuv420p", *FULL]), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], check=True, stdout=subprocess.PIPE).stdout, np.uint8).reshape(H, W, 3)
        self.at += 1
        self.i += 1
        if self.left:
            self.left -= 1
        return self.last

    def close(self):
        self.p.stdout.close()
        self.p.kill()
        self.p.wait()


def moves(shots, fps):
    """Lively cuts for a comedy: for every shot, how far the picture is zoomed in on each frame, and how much it shakes. The rules, all small:
    two pictures of one person in a row are cut closer the second time; a sound effect lands with a short shake; the last line creeps in."""
    out, close = [], False
    for i, s in enumerate(shots):
        n, cam, old = round(s["duration"] * fps) + 2, s["camera"], shots[i - 1]["camera"] if i else {}
        close = not close if cam.get("on") == old.get("on") and cam["kind"] == old.get("kind") else False
        z = np.full(n, 1.09 if close else 1.0)
        shake = np.zeros((n, 2))
        if s.get("hearts"):  # the hearts are placed on the heads, so that picture stays where it is
            out.append((np.ones(n), shake))
            continue
        if i == len(shots) - 1:
            z = z + .07 * np.linspace(0, 1, n) ** 1.5
        if s.get("hit") in ("glass", "thud", "boing", "womp"):  # with the sound, see comedy.mix
            at = max(0, min(n - 8, round((s["duration"] - max(.25, s.get("pause") or 0) if s["hit"] == "womp" else .02) * fps)))
            k = np.arange(min(9, n - at))
            shake[at:at + len(k), 0] = 9 * np.sin(k * 2.6) * np.exp(-k / 3)
            shake[at:at + len(k), 1] = 13 * np.cos(k * 2.2) * np.exp(-k / 3)
            z[at:at + len(k)] += .03 * np.exp(-k / 3)
        out.append((z, shake))
    return out


def moved(f, z, by):
    """One picture, zoomed towards the faces (a little above the middle) and pushed aside. Never shows an edge."""
    if z <= 1.001:
        return f
    w, h = W / z, H / z
    x, y = (W - w) / 2 + by[0], (H - h) * .38 + by[1]
    x, y = min(max(0, x), W - w), min(max(0, y), H - h)
    return np.asarray(Image.fromarray(f).resize((W, H), Image.BICUBIC, box=(x, y, x + w, y + h)))


def blend(a, b, t, kind):
    if kind == "whip":
        k = int(W * (t * t * (3 - 2 * t)))
        f = np.concatenate([a[:, k:], b[:, :k]], 1) if k else a
        n = 24 + int(70 * np.sin(np.pi * t))  # horizontal smear sells the speed
        c = np.cumsum(np.pad(f[::1].astype(np.float32), ((0, 0), (n, 0), (0, 0)), "edge"), axis=1)
        return ((c[:, n:] - c[:, :-n]) / n).astype(np.uint8)
    out = a * (1 - t) + b.astype(np.float32) * t
    if kind == "flash":
        out = out + np.array([255, 214, 160], np.float32) * .75 * np.sin(np.pi * t)
    return np.clip(out, 0, 255).astype(np.uint8)


def vignette(comic=False):
    y, x = np.mgrid[0:H, 0:W]
    v = 1 - .30 * np.clip(((x / W - .5) ** 2 * 1.5 + (y / H - .5) ** 2 * 1.6) * 1.9, 0, 1)
    v *= 1 - .22 * np.exp(-(((y - CAP_Y - 90) / 200.0) ** 2))  # quiet band behind captions
    if comic:  # bright daylight: only a breath of shade in the corners
        v = 1.13 * (1 - .10 * np.clip(((x / W - .5) ** 2 * 1.5 + (y / H - .5) ** 2 * 1.6) * 1.9, 0, 1))
    return (v[..., None] * 256).astype(np.uint16)


def assemble(shots, words, frames_dir, audio, out, cfg, number, subject, progress=lambda *_: None):
    fps, step = cfg["fps"], cfg["frame_step"]
    colour(cfg["color"])
    comic = cfg.get("format") == "comedy"  # no opening tag and no sign-off: the joke starts at once and the video loops
    cards, strong = groups(words, cfg.get("caption_words", 2) if comic else 3), {}
    lively = moves(shots, fps) if comic and cfg.get("cut_style") == "lively" else None
    for s in shots:
        strong[s["id"]] = set(flat(s.get("emphasis") or "").split()) - {"the", "a", "of", "and"}
    total = round((shots[-1]["start"] + shots[-1]["duration"]) * fps)
    starts = [round(s["start"] * fps) for s in shots] + [total]
    vig, mark, tag, end = vignette(comic), alpha(wordmark(34, cfg["channel"]), .72), label(number, subject, cfg["series"]), wordmark(150, cfg["channel"])
    tline = font("archivo", 40)
    tmp = Path(str(out) + ".part.mp4")
    enc = subprocess.Popen([config.ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-i", str(audio),
                            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-maxrate", "16M", "-bufsize", "24M", "-pix_fmt", "yuv420p", "-profile:v", "high", "-g", str(fps * 2),
                            "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", str(tmp)], stdin=subprocess.PIPE)
    clip, prev, ci = None, None, 0
    try:
        for i, s in enumerate(shots):
            n = starts[i + 1] - starts[i]
            clip = Clip(Path(frames_dir) / s["id"], step, fps, n + (0 if comic else OVERLAP))
            heads = Path(frames_dir) / s["id"] / "heads.json"
            heads = json.loads(heads.read_text()) if s.get("hearts") and heads.exists() else {}
            for k in range(n):
                f, t = clip.next(), (starts[i] + k) / fps
                if prev and k < OVERLAP and s["transition"] != "cut":
                    f = blend(prev.next(), f, (k + 1) / (OVERLAP + 1), s["transition"])
                if lively:
                    f = moved(f, lively[i][0][min(k, len(lively[i][0]) - 1)], lively[i][1][min(k, len(lively[i][1]) - 1)])
                im = Image.fromarray(np.minimum((f.astype(np.uint32) * vig) >> 8, 255).astype(np.uint8))
                remain = total / fps - t
                if heads:
                    hearts(im, s, heads, k, fps)
                im.paste(mark, (52, cfg.get("mark_y", 150)), mark) if not heads and 2.6 < t and remain > 1.5 else None
                if t < 2.6 and not comic:
                    a = min(1, t / .18) * min(1, (2.6 - t) / .3)
                    x = int(60 - 60 * (1 - min(1, t / .22)) ** 3)
                    g = alpha(tag, a)
                    im.paste(g, (x, 230), g)
                if s.get("picture"):  # the picture itself hangs in the 3D set; its owner is always named
                    from . import pictures
                    a, b = pictures.window(s, words)
                    if a <= t < b:
                        g = alpha(credit_line("Picture: " + s["picture"]["credit"]), min(1, (t - a) / .3, (b - t) / .2))
                        im.paste(g, ((W - g.width) // 2, CREDIT_Y), g)
                if s.get("recording_at") is not None:  # say plainly that this sound is real, and what was done to it
                    a = s["start"] + s["recording_at"] - .1
                    b = min(a + s["recording_for"] + .2, s["start"] + s["duration"])
                    if a <= t < b:
                        g = alpha(credit_line("REAL RECORDING: " + s["recording"]["credit"]), min(1, (t - a) / .2, (b - t) / .2))
                        im.paste(g, ((W - g.width) // 2, CREDIT_Y), g)
                while ci < len(cards) - 1 and t >= cards[ci + 1]["s"]:
                    ci += 1
                c = cards[ci]
                if c["s"] <= t < c["e"] and (comic or remain > 1.3):
                    ws = c["words"]
                    hot = max((j for j, w in enumerate(ws) if w["s"] <= t + .01), default=0)
                    st = tuple(j for j, w in enumerate(ws) if flat(w["w"]) in strong[ws[0]["shot"]])
                    g = loud_card(tuple(w["w"].strip(".,;:") for w in ws), hot) if comic else card_image(tuple(w["w"] for w in ws), hot, st)
                    pop = 1 + .10 * max(0, 1 - (t - c["s"]) / .10)
                    if pop > 1.005:
                        g = g.resize((int(g.width * pop), int(g.height * pop)), Image.BILINEAR)
                    im.paste(g, ((W - g.width) // 2, CAP_Y - int((g.height - 220) / 2)), g)
                if remain <= 1.35 and not comic:  # sign-off
                    k2 = min(1, (1.35 - remain) / .3)
                    im = Image.blend(im, Image.new("RGB", im.size, INK), .62 * k2)
                    g = alpha(end, k2)
                    im.paste(g, ((W - g.width) // 2, 730), g)
                    tl = Image.new("RGBA", (W, 60), (0, 0, 0, 0))
                    ImageDraw.Draw(tl).text((W / 2, 4), cfg["tagline"], font=tline, fill=(*BONE, int(225 * k2)), anchor="ma")
                    im.paste(tl, (0, 1070), tl)
                enc.stdin.write(im.tobytes())
                if (starts[i] + k) % 45 == 0:
                    progress(starts[i] + k, total)
            if prev:
                prev.close()
            prev, clip = clip, None
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("The video encoder failed")
    finally:
        for c in (prev, clip):
            if c:
                c.close()
        if enc.poll() is None:
            enc.kill()
    tmp.replace(out)
    return {"frames": total, "seconds": round(total / fps, 2), "captions": [{"text": " ".join(w["w"] for w in c["words"]), "s": c["s"], "e": c["e"]} for c in cards]}


def master(x, sr, out):
    """Two-pass loudness to -14 LUFS with true peak held under -1.5 dB."""
    import soundfile as sf
    raw = str(out) + ".raw.wav"
    sf.write(raw, x.T, sr, subtype="PCM_24")
    base = "loudnorm=I=-14:TP=-1.5:LRA=9"
    r = subprocess.run([config.ffmpeg(), "-hide_banner", "-i", raw, "-af", base + ":print_format=json", "-f", "null", "-"], capture_output=True, text=True)
    m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    af = f"{base}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    subprocess.run([config.ffmpeg(), "-v", "error", "-y", "-i", raw, "-af", af, "-ar", str(sr), "-c:a", "pcm_s16le", str(out)], check=True)
    Path(raw).unlink()


def cover(frame, title, cfg, out):
    colour(cfg["color"])
    im = Image.open(frame).convert("RGB")
    im = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS).crop((0, 0, W, H))
    g = Image.linear_gradient("L").resize((W, 900)).point(lambda v: int(v * .92))
    im.paste(Image.new("RGB", (W, 900), INK), (0, H - 900), g)
    f, lines, cur = font("anton", 132), [], ""
    for w in title.upper().split():
        if cur and f.getlength(cur + " " + w) > 920:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    d, y = ImageDraw.Draw(im), 1560 - 150 * (len(lines) - 1)
    for i, ln in enumerate(lines):
        d.text((76, y + 150 * i), ln, font=f, fill=AMBER if i == len(lines) - 1 else BONE, stroke_width=5, stroke_fill=INK)
    m = wordmark(48, cfg["channel"])
    im.paste(m, (52, 110), m)
    im.save(out, quality=93)
