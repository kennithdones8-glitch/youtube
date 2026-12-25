"""Original score and sound effects, synthesised from scratch: no samples, no licences to track."""
import numpy as np
import soundfile as sf

from . import config

SR = 48000


def _t(sec):
    return np.arange(int(sec * SR)) / SR


def _filter(x, lo, hi):
    """Smooth band filter in the frequency domain."""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / (1 + (f / hi) ** 4) * (1 - 1 / (1 + (f / max(lo, 1)) ** 4) if lo else 1)
    return np.fft.irfft(np.fft.rfft(x) * g, len(x))


def _conv(x, k):
    """Same-length convolution by FFT; direct convolution takes minutes at these sizes."""
    n = len(x) + len(k) - 1
    y = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(k, n), n)
    i = (len(k) - 1) // 2
    return y[i:i + len(x)]


def _noise(sec, rng, lo, hi):
    x = _filter(rng.standard_normal(int(sec * SR)), lo, hi)
    return x / (np.std(x) + 1e-9)


def _fade(x, a, b):
    a, b = min(len(x) // 2, int(a * SR)), min(len(x) // 2, int(b * SR))
    x = x.copy()
    if a:
        x[:a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    if b:
        x[-b:] *= np.cos(np.linspace(0, np.pi / 2, b)) ** 2
    return x


def _add(buf, x, at, pan=0.0, gain=1.0):
    i = max(0, int(at * SR))
    x = x[: max(0, buf.shape[1] - i)]
    buf[0, i:i + len(x)] += x * gain * np.sqrt((1 - pan) / 2) * 1.414
    buf[1, i:i + len(x)] += x * gain * np.sqrt((1 + pan) / 2) * 1.414


def _reverb(b, rng, sec=2.6, wet=.35):
    n = int(sec * SR)
    out = b.copy()
    for ch in range(2):
        ir = _filter(rng.standard_normal(n), 180, 4200) * np.exp(-_t(sec) * 2.6)
        ir /= np.sqrt(np.sum(ir ** 2))
        m = b.shape[1] + n
        out[ch] += wet * np.fft.irfft(np.fft.rfft(b[ch], m) * np.fft.rfft(ir, m), m)[: b.shape[1]]
    return out


def music(sec, seed, turn):
    """Slow minor-key cue: low drone, breathing pads, sparse plucks, a pulse that enters at the story's turn."""
    rng = np.random.default_rng(seed)
    b = np.zeros((2, int(sec * SR)))
    root = 110 * 2 ** (rng.integers(-3, 3) / 12)
    chords = [[0, 3, 7, 14], [-4, 3, 8, 12], [-7, 0, 5, 15], [-2, 2, 7, 10]]
    if seed % 2:
        chords = [[0, 3, 10, 14], [-5, 2, 7, 10], [-4, 3, 8, 15], [-2, 5, 7, 14]]
    bar = 4.8
    for i in range(int(sec / bar) + 1):
        t = _t(bar + 2.2)
        for k, s in enumerate(chords[i % 4]):
            f = root * 2 ** (s / 12)
            x = sum(np.sin(2 * np.pi * f * h * (1 + d) * t + rng.uniform(0, 6)) / h ** 1.7 for h in (1, 2, 3, 4) for d in (-.0022, .0019))
            _add(b, _fade(x * (1 + .15 * np.sin(2 * np.pi * .17 * t + k)), 1.7, 2.2), i * bar, (-.6, .5, -.25, .35)[k], .040)
        low = root / 2 * 2 ** (chords[i % 4][0] / 12)
        _add(b, _fade(np.sin(2 * np.pi * low * t) + .3 * np.sin(4 * np.pi * low * t), .9, 2.0), i * bar, 0, .085)
        for q in range(8):
            if rng.random() < .55:
                f = root * 4 * 2 ** (rng.choice(chords[i % 4]) / 12)
                tt = _t(1.9)
                p = (np.sin(2 * np.pi * f * tt) + .35 * np.sin(2 * np.pi * f * 2.004 * tt) * np.exp(-tt * 5)) * np.exp(-tt * 3.0)
                _add(b, _fade(p, .004, .3), i * bar + q * bar / 8, rng.uniform(-.7, .7), .032)
    tt = _t(.5)
    beat, at = np.sin(2 * np.pi * (46 * tt + 14 * (1 - np.exp(-tt * 28)) / 28 * 6)) * np.exp(-tt * 9), turn
    while at < sec - 2.2:
        _add(b, beat, at, 0, .16)
        _add(b, beat, at + .3, 0, .08)
        at += bar / 4
    b = _reverb(b, rng)
    env = np.ones(b.shape[1])
    n = int(1.6 * SR)
    env[-n:] = np.linspace(1, 0, n) ** 1.5
    return b * env


MOODS = ("mystery", "adventure", "wonder", "folk")
USUAL = {"Animals and wildlife": "wonder", "Science and discoveries": "wonder", "Space and astronomy": "mystery", "Strange and unbelievable facts": "mystery", "History and forgotten events": "folk"}


def mood(category, chosen=None):
    """The story's own choice, or what usually suits its subject."""
    if chosen and chosen not in MOODS:
        raise ValueError(f"Unknown music mood {chosen}; choose from {', '.join(MOODS)}")
    return chosen or USUAL.get(category, "adventure")


def _tone(f, sec, kind, rng):
    """One note of a small synthetic orchestra."""
    t = _t(sec)
    if kind == "strings":  # short bowed note: a few detuned saws with a soft top
        x = sum(np.sin(2 * np.pi * f * h * (1 + d) * t + rng.uniform(0, 6)) / h ** 1.25 * np.exp(-h * f / 5200) for h in range(1, 9) for d in (-.003, .0, .0027))
        return _fade(x * np.exp(-t * 3.2), .012, .06) / 4
    if kind == "horn":  # swelling brass, brighter as it gets louder
        a = np.minimum(1, t / .16) * (1 - .25 * t / sec)
        x = sum(np.sin(2 * np.pi * f * h * t + .035 * h * np.sin(2 * np.pi * 5.1 * t) * np.minimum(1, t / .7)) * a ** (.6 + .35 * h) / h ** 1.15 for h in range(1, 8))
        return _fade(x, .05, .22) / 2.4
    if kind == "bell":
        return _fade(sum(g * np.sin(2 * np.pi * f * r * t) * np.exp(-t * d) for r, g, d in ((1, 1, 2.2), (2.0, .5, 3.4), (3.01, .22, 5.5), (5.4, .08, 9))), .003, .1)
    if kind == "lute":  # plucked string, darker as it rings
        return _fade(sum(np.sin(2 * np.pi * f * h * t * (1 + .0002 * h * h)) / h * np.exp(-t * (2.6 + 1.5 * h)) for h in range(1, 10)), .002, .05) * .8
    if kind == "pipe":  # recorder: nearly pure, a little breath, vibrato arriving late
        v = .012 * np.sin(2 * np.pi * 5.3 * t) * np.minimum(1, t / .5)
        return _fade(np.sin(2 * np.pi * f * t + v * f / 40) + .16 * np.sin(4 * np.pi * f * t) + .05 * np.sin(6 * np.pi * f * t) + .010 * _noise(sec, rng, f, 4 * f), .035, .06)
    if kind == "drum":  # big low drum
        return np.sin(2 * np.pi * (f * t + f * .75 * (1 - np.exp(-t * 22)) / 22)) * np.exp(-t * 7.5) + .10 * _noise(sec, rng, 150, 1400) * np.exp(-t * 45)
    if kind == "frame":  # small hand drum
        return np.sin(2 * np.pi * (f * t + f * .5 * (1 - np.exp(-t * 40)) / 40)) * np.exp(-t * 15) + .16 * _noise(sec, rng, 500, 3800) * np.exp(-t * 60)
    raise ValueError(kind)


def _pad(b, f, at, sec, pan, gain, rng):
    t = _t(sec + 1.6)
    x = sum(np.sin(2 * np.pi * f * h * (1 + d) * t + rng.uniform(0, 6)) / h ** 1.8 for h in (1, 2, 3, 4) for d in (-.0022, .0019))
    _add(b, _fade(x, 1.1, 1.6), at, pan, gain)


def score(sec, seed, turn, mood="mystery"):
    """Music for one story. Every mood builds: quiet under the question, fuller from the story's turn, a held last chord."""
    if mood == "mystery":
        return music(sec, seed, turn)
    rng = np.random.default_rng(seed)
    b, note = np.zeros((2, int(sec * SR))), lambda semi, octave=0: root * 2 ** (semi / 12 + octave)
    stop = sec - 1.9
    if mood == "adventure":
        root, beat = 146.83 * 2 ** (rng.integers(-2, 3) / 12), 60 / 104
        chords = [(0, 3, 7), (-4, 0, 3), (3, 7, 10), (-2, 2, 5)]
        tune = [(0, 7, 1.5), (1.5, 10, .5), (2, 12, 2), (4, 8, 1.5), (5.5, 7, .5), (6, 3, 2), (8, 7, 1.5), (9.5, 10, .5), (10, 15, 2), (12, 14, 1.5), (13.5, 10, .5), (14, 9, 2)]
        bar, i = 4 * beat, 0
        while i * bar < stop:
            at, c, full = i * bar, chords[i % 4], i * bar >= turn - .1
            for k, s in enumerate(c):
                _pad(b, note(s), at, bar, (-.5, .1, .5)[k], .018 if full else .015, rng)
            _pad(b, note(c[0], -1), at, bar, 0, .024, rng)
            for q in range(8):  # driving strings
                if at + q * beat / 2 < stop:
                    _add(b, _tone(note(c[(0, 2, 1, 2, 0, 2, 1, 2)[q]], 1 if q % 4 == 3 else 0), .34, "strings", rng), at + q * beat / 2, -.35 if q % 2 else .35, (.125 if full else .080) * (1.25 if q % 4 == 0 else 1))
            for q, g in ((0, 1), (1.5, .55), (2, .8), (3, .55), (3.5, .7)) if full else ((0, .55),):
                if at + q * beat < stop:
                    _add(b, _tone(52, .8, "drum", rng), at + q * beat, 0, .20 * g)
            i += 1
        for r in range(4):
            for q, s, n in tune:
                at = turn + (r * 16 + q) * beat
                if at + n * beat < stop:
                    _add(b, _tone(note(s), n * beat + .15, "horn", rng), at, .12, .070)
                    _add(b, _tone(note(s, 1), n * beat + .1, "strings" if n < 1 else "pipe", rng), at, -.25, .034)
        last = [(0, -1), (0, 0), (7, 0), (3, 1)]
    elif mood == "wonder":
        root, beat = 130.81 * 2 ** (rng.integers(-2, 3) / 12), 60 / 76
        chords = [(0, 4, 7, 11), (2, 6, 9, 14), (-3, 0, 4, 7), (5, 9, 12, 16)]
        bar, i = 4 * beat, 0
        while i * bar < stop:
            at, c, full = i * bar, chords[i % 4], i * bar >= turn - .1
            for k, s in enumerate(c):
                _pad(b, note(s), at, bar, (-.6, .4, -.2, .6)[k], .032, rng)
            _pad(b, note(c[0], -1), at, bar, 0, .055, rng)
            for q in range(8):
                if at + q * beat / 2 < stop and (full or q % 2 == 0):
                    _add(b, _tone(note(c[(0, 1, 2, 3, 2, 3, 1, 2)[q]], 2), 2.2, "bell", rng), at + q * beat / 2, rng.uniform(-.7, .7), .030 if q % 2 else .040)
            if full:
                _add(b, _tone(note(c[3 if i % 2 else 2], 1), bar * .9, "pipe", rng), at, -.15, .030)
            i += 1
        last = [(0, -1), (0, 0), (7, 0), (4, 1), (11, 1)]
    else:  # folk: a small town band in a minor mode, six quick beats to the bar
        root, beat = 146.83 * 2 ** (rng.integers(-2, 2) / 12), 60 / 116 / 1.5
        roots = (0, 0, -2, -2, 0, -4, -2, 0)
        a = [0, 2, 3, 5, 3, 2, 3, 5, 7, 7, 5, 3, 2, 3, 5, 2, 0, -2, 0, 2, 0, 0, None, None]
        c2 = [7, 8, 7, 5, 7, 10, 12, 10, 8, 7, 5, 3, 5, 7, 5, 3, 2, 3, 2, 0, -2, 0, None, None]
        line, bar, i = a + a + c2 + a, 6 * beat, 0
        while i * bar < stop:
            at, r, full = i * bar, roots[i % 8], i * bar >= turn - .1
            for s in (0, 7):  # drone, like a hurdy-gurdy
                _pad(b, note(s, -1), at, bar, -.2 if s else .2, .042, rng)
            for q, s in ((0, 0), (2, 7), (3, 3 if r in (0, -2) else 4), (5, 7)):
                if at + q * beat < stop:
                    _add(b, _tone(note(r + s), .9, "lute", rng), at + q * beat, .4, .085)
            for q, g in ((0, 1), (2, .45), (3, .8), (4, .35), (5, .5)) if i > 0 else ():
                if at + q * beat < stop:
                    _add(b, _tone(95 if q in (0, 3) else 170, .4, "frame", rng), at + q * beat, -.3, .115 * g * (1.2 if full else .8))
            i += 1
        k = 0
        while (at := bar * 2 + k * beat) < stop:
            s = line[k % len(line)]
            if s is not None:
                _add(b, _tone(note(s, 2 if at >= turn else 1), beat * .95, "pipe" if at >= turn else "lute", rng), at, -.1, .038 if at >= turn else .07)
            k += 1
        last = [(0, -1), (7, -1), (0, 0), (3, 0)]
    for s, o in last:  # the last chord, held under the sign-off
        _add(b, _tone(note(s, o), min(1.9, sec), "horn" if mood == "adventure" else "bell", rng), max(0, stop), 0, .05)
    b = _reverb(b, rng, 2.0, .26)
    n = int(.9 * SR)
    b[:, -n:] *= np.linspace(1, 0, n) ** 1.5
    if sec < 4 or not np.abs(b).max():
        return b
    ref = music(min(sec, 14), 0, 7)  # as loud as the cue the mix was balanced around
    rms = lambda x: np.sqrt(np.mean(x[:, SR:-2 * SR] ** 2)) + 1e-9
    return b * rms(ref) / rms(b)


def boom(rng):
    t = _t(2.6)
    return np.tanh(1.6 * np.sin(2 * np.pi * (38 * t + 9 * (1 - np.exp(-t * 7)))) * np.exp(-t * 2.1)) + .05 * _noise(2.6, rng, 40, 400) * np.exp(-t * 4)


def whoosh(rng, sec=.75):
    t = np.linspace(0, 1, int(sec * SR))
    e = np.exp(-((t - .62) / .17) ** 2)
    return (.6 * _noise(sec, rng, 300, 1700) + .4 * _noise(sec, rng, 1500, 6000) * e) * e


def riser(rng, sec=1.6):
    t = np.linspace(0, 1, int(sec * SR))
    return _fade(_noise(sec, rng, 500, 3800) * t ** 3 + .4 * np.sin(2 * np.pi * np.cumsum(180 + 420 * t ** 2) / SR) * t ** 2, .05, .04)


def ambience(kind, sec, rng):
    t = _t(sec)
    b = np.zeros((2, len(t)))
    if kind == "underwater":
        b += .5 * np.stack([_noise(sec, rng, 30, 260), _noise(sec, rng, 30, 260)]) * (1 + .4 * np.sin(2 * np.pi * .3 * t))
        for _ in range(int(sec * 5)):
            f, tt = rng.uniform(350, 1100), _t(.09)
            _add(b, np.sin(2 * np.pi * (f * tt + f * 3 * tt ** 2)) * np.exp(-tt * 38), rng.uniform(0, max(.1, sec - .2)), rng.uniform(-.8, .8), rng.uniform(.1, .45))
    elif kind == "gears":
        b += .10 * _noise(sec, rng, 60, 500)
        tt = _t(.07)
        for rate, f0, g in ((6.2, 2300, .5), (3.1, 1250, .7), (1.55, 640, .8)):
            for i in range(int(sec * rate)):
                f = f0 * rng.uniform(.97, 1.03)
                c = (np.sin(2 * np.pi * f * tt) + .6 * np.sin(2 * np.pi * f * 2.76 * tt) + .3 * np.sin(2 * np.pi * f * 5.4 * tt)) * np.exp(-tt * 85)
                _add(b, c, i / rate + rng.uniform(0, .008), rng.uniform(-.5, .5), g * rng.uniform(.6, 1))
    elif kind.startswith("sea"):
        s = 1.7 if "storm" in kind else 1
        for ch in range(2):
            b[ch] += s * .55 * _noise(sec, rng, 90, 1300) * (.45 + .55 * np.sin(2 * np.pi * .21 * t + ch * .7) ** 2)
        if "storm" in kind:
            b += .22 * _noise(sec, rng, 2200, 7500)
            n = min(sec, 2.6)
            _add(b, _noise(n, rng, 25, 160) * np.exp(-_t(n) * 1.4), .25, .2, 1.9)
    elif kind == "wind":
        b += .5 * _noise(sec, rng, 180, 700) * (.5 + .5 * np.sin(2 * np.pi * .13 * t + 1) ** 2) + .05 * _noise(sec, rng, 2500, 6000)
    elif kind == "space":
        b += .4 * np.sin(2 * np.pi * 55 * t) * (1 + .5 * np.sin(2 * np.pi * .2 * t)) + .16 * _noise(sec, rng, 400, 1500) * np.sin(2 * np.pi * .11 * t) ** 2
    elif kind == "night":  # crickets over a still garden
        b += .10 * _noise(sec, rng, 120, 600)
        for f0, rate, pan, g in ((4150, 2.3, -.6, .16), (4600, 1.9, .5, .12), (3850, 2.7, .1, .07)):
            chirp = np.sin(2 * np.pi * f0 * _t(.16)) * np.sin(np.pi * _t(.16) / .16) * (.5 + .5 * np.sign(np.sin(2 * np.pi * 42 * _t(.16))))
            for i in range(int(sec * rate)):
                _add(b, _filter(chirp, 2500, 7000), i / rate + rng.uniform(0, .05), pan, g * rng.uniform(.5, 1))
    elif kind.startswith("radio"):  # receiver hiss, mains hum, relays; "radio_loud" lets the signal rise out of the noise
        b += .20 * _noise(sec, rng, 900, 5200) * (1 + .25 * np.sin(2 * np.pi * .7 * t)) + .16 * np.sin(2 * np.pi * 120 * t)
        for _ in range(int(sec * 2.5)):
            _add(b, _noise(.02, rng, 1500, 6000) * np.exp(-_t(.02) * 260), rng.uniform(0, max(.1, sec - .1)), rng.uniform(-.7, .7), .35)
        if kind == "radio_loud":
            b += .62 * np.exp(-((t - sec * .55) / (sec * .22)) ** 2) * np.sin(2 * np.pi * 1420 * t / 2 + 2.2 * np.sin(2 * np.pi * 5 * t))
    elif kind == "candle":
        b += .16 * _noise(sec, rng, 60, 300)
        for _ in range(int(sec * 9)):
            _add(b, _noise(.03, rng, 900, 6500) * np.exp(-_t(.03) * 190), rng.uniform(0, max(.1, sec - .1)), rng.uniform(-.5, .5), rng.uniform(.05, .40))
    elif kind == "crowd":  # a street full of people: murmur, claps and shoes on cobbles
        for _ in range(9):
            f, r = rng.uniform(110, 260), rng.uniform(2.2, 4.2)
            v = _filter(np.sign(np.sin(2 * np.pi * np.cumsum(f * (1 + .10 * np.sin(2 * np.pi * r * .37 * t + rng.uniform(0, 6)))) / SR)), 280, 1300)
            _add(b, v * np.clip(np.sin(2 * np.pi * r * t + rng.uniform(0, 6)), 0, 1) ** 1.5, 0, rng.uniform(-.9, .9), .20)
        for i in range(int(sec * 3.87)):
            _add(b, _noise(.05, rng, 700, 3200) * np.exp(-_t(.05) * 90), i / 3.87 + rng.uniform(0, .02), rng.uniform(-.6, .6), .30 if i % 2 else .16)
    elif kind == "map":
        b += .16 * _noise(sec, rng, 150, 800)
        tt = _t(1.1)
        _add(b, np.sin(2 * np.pi * 880 * tt) * np.exp(-tt * 6) + .5 * np.sin(2 * np.pi * 1320 * tt) * np.exp(-tt * 8), min(1.0, sec * .4), 0, 1.0)
    else:
        b += .22 * _noise(sec, rng, 60, 380)
    if kind.split("_")[0] in ("night", "radio", "candle", "crowd"):
        b *= {"night": .22, "crowd": .30}.get(kind, .24) / (np.sqrt(np.mean(b ** 2)) + 1e-9)
    return np.stack([_fade(b[0], .12, .25), _fade(b[1], .12, .25)])


def meow(n):
    """Milo's cartoon meow, shaped on a real cat (assets/sounds/CREDITS.md), a different call each time."""
    own = config.DATA / "meow" / "milo.flac"  # the owner's own meow, kept on this computer, comes first
    x, sr = sf.read(own if own.exists() else config.ROOT / "assets" / "sounds" / f"meow_{n % 2 + 1}.flac", dtype="float32")
    assert sr == SR
    wet = np.concatenate([x, np.zeros(int(.25 * SR), np.float32)])
    for d, g in ((.023, .10), (.041, .07), (.067, .045), (.109, .025)):  # the same small room as the narrator
        k = int(d * SR)
        wet[k:k + len(x)] += g * x
    return wet / np.abs(wet).max()


def shutter(rng):
    """Two soft camera clicks: a real photograph has just appeared."""
    x = np.zeros(int(.16 * SR))
    for at, g in ((0, 1), (.075, .7)):
        k = _noise(.05, rng, 1200, 7000) * np.exp(-_t(.05) * 120)
        x[int(at * SR):int(at * SR) + len(k)] += g * k
    return x


def mix(voice, shots, seed, mood="mystery", photos=()):
    """Voice up front; everything else ducks out of its way. `photos`: when each real picture appears."""
    rng, n = np.random.default_rng(seed), len(voice)
    sec = n / SR
    turn = next((s["start"] for s in shots if s["start"] > sec * .42), sec / 2)
    mus, fx = score(sec, seed, turn, mood), np.zeros((2, n))
    for i, s in enumerate(shots):
        _add_st(fx, ambience(s["sfx"], s["duration"] + .25, rng), s["start"] - (.1 if i else 0), .040)
        if i and s["transition"] != "cut":
            _add(fx, whoosh(rng), s["start"] - .48, rng.uniform(-.4, .4), .055)
    for at in photos:
        _add(fx, shutter(rng), at, 0, .13)
    _add(fx, boom(rng), 0.0, 0, .30)
    _add(fx, riser(rng), max(0, turn - 1.6), 0, .035)
    _add(fx, boom(rng), turn, 0, .24)
    _add(fx, boom(rng), max(0, sec - 1.45), 0, .20)
    w = int(.05 * SR)
    env = _conv(np.abs(voice), np.ones(w) / w)
    talk = _conv((env > .012).astype(float), np.hanning(int(.36 * SR)) / np.hanning(int(.36 * SR)).sum())
    bed = (mus * 1.15 + fx) * (1 - .52 * np.clip(talk, 0, 1))
    v = np.stack([voice, voice]) * 1.0
    on = talk > .9
    level = lambda b: 20 * np.log10(np.sqrt(np.mean(v[:, on] ** 2)) / (np.sqrt(np.mean(b[:, on] ** 2)) + 1e-9))
    bed *= min(1, 10 ** ((level(bed) - 13) / 20))  # words always win: at least 13 dB above everything else
    ratio = level(bed)
    out = v + bed
    for k, s in enumerate(q for q in shots if q.get("meow_at") is not None):
        if s:  # in its own pause, so it never covers a word
            _add(out, meow(k), s["start"] + s["meow_at"], 0, .19)
    for s in shots:
        if s.get("recording_at") is not None:
            from . import voice
            x, sr = sf.read(voice.recording(s["recording"]["file"]), dtype="float32")
            assert sr == SR
            _add(out, x, s["start"] + s["recording_at"], 0, .60)
    return np.tanh(out * .95) / np.tanh(1), float(ratio)


def _add_st(buf, x, at, gain):
    i = max(0, int(at * SR))
    x = x[:, : max(0, buf.shape[1] - i)]
    buf[:, i:i + x.shape[1]] += x * gain
