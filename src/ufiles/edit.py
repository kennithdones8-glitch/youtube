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
PHOTO_Y = 560  # centre of a real picture
OVERLAP = 8  # frames shared by neighbouring shots for transitions


@lru_cache
def font(name, size):
    f = ImageFont.truetype(str(config.FONTS / {"anton": "Anton-Regular.ttf", "archivo": "Archivo-Variable.ttf"}[name]), size)
    if name == "archivo":
        f.set_variation_by_axes([112, 700] if f.get_variation_axes()[0].get("maximum", 0) < 200 else [700, 112])
    return f


def groups(words):
    """Caption cards: up to 3 short words, never crossing a sentence or a shot."""
    out, cur = [], []
    for w in words:
        if cur and (w["shot"] != cur[-1]["shot"] or len(cur) >= 3 or sum(len(x["w"]) + 1 for x in cur) + len(w["w"]) > 17 or re.search(r"[.?!,;:]$", cur[-1]["w"]) or w["s"] - cur[-1]["e"] > .6):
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
    """THE UNKNOWN FILES set as a case-file label: small line, big line, tab notch."""
    a, _, b = name.partition(" ")
    if not b:
        a, b = "", name
    f1, f2 = font("archivo", int(size * .30)), font("anton", size)
    w = int(f2.getlength(b)) + size
    im = Image.new("RGBA", (w, int(size * 2.1)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((size * .5, 0), a, font=f1, fill=(*AMBER, 255))
    d.text((size * .5, size * .28), b, font=f2, fill=(*BONE, 255))
    y = int(size * 1.68)
    d.polygon([(size * .5, y), (size * 1.5, y), (size * 1.62, y + size * .09), (w - size * .5, y + size * .09), (w - size * .5, y + size * .13), (size * .5, y + size * .13)], fill=(*AMBER, 255))
    return im


def alpha(im, k):
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * max(0, min(1, k)))))
    return im


def label(number, title):
    """Opening tag: the case-file stamp that replaces a channel intro."""
    f, g = font("archivo", 34), font("anton", 46)
    a, b = f"FILE {number:03d}", title.upper()
    w = int(max(f.getlength(a), min(820, g.getlength(b)))) + 60
    im = Image.new("RGBA", (w, 132), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 8, 131), fill=(*AMBER, 255))
    d.rectangle((8, 0, w, 131), fill=(*INK, 175))
    d.text((32, 12), a, font=f, fill=(*AMBER, 255))
    d.text((32, 52), b, font=g, fill=(*BONE, 255))
    return im


@lru_cache(maxsize=16)
def photo_card(key, wmax=860, hmax=560):
    """A print from the case file: the real picture, what it is, and whose it is."""
    from . import pictures
    pic = json.loads(key)
    a = pictures.load(pic)
    k = min(wmax / a.width, hmax / a.height)
    a = a.resize((round(a.width * k), round(a.height * k)), Image.LANCZOS)
    f, g, b, foot = font("archivo", 34), font("archivo", 23), 16, 84
    wide = max(a.width, int(max(f.getlength(pictures.KINDS[pic["kind"]]), g.getlength(pic["credit"]))) + 16)  # room for the credit
    im = Image.new("RGBA", (wide + 2 * b, a.height + b + foot), (*BONE, 255))
    im.paste((0, 0, 0), (b, b, b + wide, b + a.height))
    im.paste(a, (b + (wide - a.width) // 2, b))
    d = ImageDraw.Draw(im)
    d.text((b + 4, a.height + b + 7), pictures.KINDS[pic["kind"]], font=f, fill=(*INK, 255))
    d.text((b + 4, a.height + b + 47), pic["credit"], font=g, fill=(70, 74, 78, 255))
    sh = Image.new("RGBA", (im.width + 90, im.height + 90), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle((45, 57, 45 + im.width, 57 + im.height), fill=(0, 0, 0, 190))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    sh.paste(im, (45, 45), im)
    return sh


def lay_photo(im, pic, t, a, b):
    """Drops the print in with a small tilt, lets it drift closer, takes it away before the shot ends."""
    if not a <= t < b:
        return
    q = min(1, (t - a) / .32)
    q = 1 - (1 - q) ** 3
    z = min(1, (b - t) / .22)
    k = (.86 + .14 * q) * (.97 + .03 * (t - a) / max(.1, b - a))
    c = photo_card(json.dumps(pic, sort_keys=True))
    c = c.resize((round(c.width * k), round(c.height * k)), Image.BICUBIC).rotate(-1.6 + 5 * (1 - q), Image.BICUBIC, expand=True)
    c = alpha(c, q * z)
    im.paste(c, ((W - c.width) // 2, PHOTO_Y - c.height // 2 - int(90 * (1 - q))), c)


class Clip:
    """Streams one shot's frames at full size; motion interpolation fills in when frames were rendered on twos."""

    def __init__(self, folder, step, fps, count):
        src = sorted(Path(folder).glob("[0-9]*.png"))
        if not src:
            raise RuntimeError(f"No rendered frames in {folder}")
        lst = Path(folder) / "list.txt"
        lst.write_text("".join(f"file '{p.name}'\nduration {step / fps:.6f}\n" for p in src + [src[-1]] * 3))
        vf = [f"fps={fps / step:.6f}"]
        if step > 1:
            vf.append(f"minterpolate=fps={fps}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none")
        vf += [f"scale={W}:{H}:flags=lanczos", "unsharp=5:5:0.55:5:5:0"]
        self.p = subprocess.Popen([config.ffmpeg(), "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-vf", ",".join(vf), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.last, self.count, self.i = None, count, 0

    def next(self):
        b = self.p.stdout.read(W * H * 3)
        if len(b) == W * H * 3:
            self.last = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        elif self.last is None:
            raise RuntimeError("Could not decode rendered frames")
        self.i += 1
        return self.last

    def close(self):
        self.p.stdout.close()
        self.p.kill()
        self.p.wait()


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


def vignette():
    y, x = np.mgrid[0:H, 0:W]
    v = 1 - .30 * np.clip(((x / W - .5) ** 2 * 1.5 + (y / H - .5) ** 2 * 1.6) * 1.9, 0, 1)
    v *= 1 - .22 * np.exp(-(((y - CAP_Y - 90) / 200.0) ** 2))  # quiet band behind captions
    return (v[..., None] * 256).astype(np.uint16)


def assemble(shots, words, frames_dir, audio, out, cfg, number, subject, progress=lambda *_: None):
    fps, step = cfg["fps"], cfg["frame_step"]
    cards, strong = groups(words), {}
    for s in shots:
        strong[s["id"]] = set(flat(s.get("emphasis") or "").split()) - {"the", "a", "of", "and"}
    total = round((shots[-1]["start"] + shots[-1]["duration"]) * fps)
    starts = [round(s["start"] * fps) for s in shots] + [total]
    vig, mark, tag, end = vignette(), alpha(wordmark(34, cfg["channel"]), .72), label(number, subject), wordmark(150, cfg["channel"])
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
            clip = Clip(Path(frames_dir) / s["id"], step, fps, n + OVERLAP)
            for k in range(n):
                f, t = clip.next(), (starts[i] + k) / fps
                if prev and k < OVERLAP and s["transition"] != "cut":
                    f = blend(prev.next(), f, (k + 1) / (OVERLAP + 1), s["transition"])
                im = Image.fromarray(((f.astype(np.uint16) * vig) >> 8).astype(np.uint8))
                remain = total / fps - t
                im.paste(mark, (52, 150), mark) if 2.6 < t and remain > 1.5 else None
                if t < 2.6:
                    a = min(1, t / .18) * min(1, (2.6 - t) / .3)
                    x = int(60 - 60 * (1 - min(1, t / .22)) ** 3)
                    g = alpha(tag, a)
                    im.paste(g, (x, 230), g)
                if s.get("picture"):
                    w0 = next((w["s"] for w in words if w["shot"] == s["id"] and w["w"] == s["picture"]["word"]), s["start"])
                    end_ = min(s["start"] + s["duration"] - .15, w0 + 4.5)
                    if s.get("meow_at") is not None:  # all eyes on Milo when he meows
                        end_ = min(end_, s["start"] + s["meow_at"] - .02)
                    lay_photo(im, s["picture"], t, w0 - .1, end_)
                while ci < len(cards) - 1 and t >= cards[ci + 1]["s"]:
                    ci += 1
                c = cards[ci]
                if c["s"] <= t < c["e"] and remain > 1.3:
                    ws = c["words"]
                    hot = max((j for j, w in enumerate(ws) if w["s"] <= t + .01), default=0)
                    st = tuple(j for j, w in enumerate(ws) if flat(w["w"]) in strong[ws[0]["shot"]])
                    g = card_image(tuple(w["w"] for w in ws), hot, st)
                    pop = 1 + .10 * max(0, 1 - (t - c["s"]) / .10)
                    if pop > 1.005:
                        g = g.resize((int(g.width * pop), int(g.height * pop)), Image.BILINEAR)
                    im.paste(g, ((W - g.width) // 2, CAP_Y - int((g.height - 220) / 2)), g)
                if remain <= 1.35:  # sign-off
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
