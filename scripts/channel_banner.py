"""The channel banner, 2560x1440. Everything that matters sits in the middle 1235x338, the part phones show."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

R = Path(__file__).resolve().parents[1] / "assets"
milo = Image.open(R / "channel" / "logo.png").convert("RGB")
amber, ink = milo.getpixel((400, 12)), (16, 11, 8)
W, H, floor = 2560, 1440, 720 + 165
im = Image.new("RGB", (W, H), amber)
d = ImageDraw.Draw(im)
s = 420
m = milo.resize((s, s), Image.LANCZOS).crop((0, 0, s, 330))
im.paste(m, (W // 2 - 617, floor - 330))
d.rectangle((0, floor, W, H), fill=ink)
x = W // 2 - 617 + s + 24


def fit(text, width):
    n = 300
    while ImageFont.truetype(str(R / "fonts" / "Anton-Regular.ttf"), n).getlength(text) > width:
        n -= 1
    return ImageFont.truetype(str(R / "fonts" / "Anton-Regular.ttf"), n)


f = fit("UNKNOWN KITTY FILES", W // 2 + 617 - x)
d.text((x, 715), "UNKNOWN KITTY FILES", font=f, fill=ink, anchor="ls")
t = ImageFont.truetype(str(R / "fonts" / "Archivo-Variable.ttf"), 38)
t.set_variation_by_axes([600, 100])
d.text((x + 3, 775), "True stories nobody told you.", font=t, fill=ink, anchor="ls")
d.text((x + 3, 822), "Dinosaurs, lost worlds and space, with Milo.", font=t, fill=ink, anchor="ls")
im.save(R / "channel" / "banner.png")
