"""Original score and sound effects, synthesised from scratch: no samples, no licences to track."""
import numpy as np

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
    elif kind == "map":
        b += .16 * _noise(sec, rng, 150, 800)
        tt = _t(1.1)
        _add(b, np.sin(2 * np.pi * 880 * tt) * np.exp(-tt * 6) + .5 * np.sin(2 * np.pi * 1320 * tt) * np.exp(-tt * 8), min(1.0, sec * .4), 0, 1.0)
    else:
        b += .22 * _noise(sec, rng, 60, 380)
    return np.stack([_fade(b[0], .12, .25), _fade(b[1], .12, .25)])


def _mew(sec, lift):
    """One tiny mew. Its melody follows the owner's cat: a quick slide up, a held peak, a soft drop, nearly a pure whistle."""
    t = _t(sec)
    q = t / sec
    f0 = lift * np.interp(q, [0, .10, .22, .34, .46, .58, .70, .82, .92, 1], [905, 940, 1010, 1095, 1130, 1152, 1145, 1080, 950, 850])
    f0 = np.convolve(np.pad(f0, 500, "edge"), np.hanning(1001) / np.hanning(1001).sum(), "same")[500:-500]
    ph = 2 * np.pi * np.cumsum(f0) / SR
    o = np.sin(np.pi * q) ** 1.2
    x = np.sin(ph) + (.03 + .06 * o) * np.sin(2 * ph + .5) + .03 * o * np.sin(3 * ph)
    env = np.interp(q, [0, .10, .30, .55, .72, .88, 1], [0, .45, .62, 1, .92, .40, 0])
    env = np.convolve(np.pad(env, 400), np.hanning(801) / np.hanning(801).sum(), "same")[400:-400]
    return x * env


def meow(rng):
    """Mew-mew: a small one, then a brighter one, in a little room."""
    k = rng.uniform(.98, 1.05)
    a, b = _mew(.21, k), _mew(.27, k * 1.06)
    x = np.zeros(int(.95 * SR))
    x[: len(a)] += .62 * a
    p = int(.33 * SR)
    x[p:p + len(b)] += b
    wet = x.copy()
    for d, g in ((.019, .16), (.031, .12), (.047, .09), (.071, .06), (.103, .035)):
        n = int(d * SR)
        wet[n:] += g * x[:-n]
    f = int(.05 * SR)
    wet[-f:] *= np.linspace(1, 0, f)
    return wet / np.abs(wet).max()


def mix(voice, shots, seed):
    """Voice up front; everything else ducks out of its way."""
    rng, n = np.random.default_rng(seed), len(voice)
    sec = n / SR
    turn = next((s["start"] for s in shots if s["start"] > sec * .42), sec / 2)
    mus, fx = music(sec, seed, turn), np.zeros((2, n))
    for i, s in enumerate(shots):
        _add_st(fx, ambience(s["sfx"], s["duration"] + .25, rng), s["start"] - (.1 if i else 0), .040)
        if i and s["transition"] != "cut":
            _add(fx, whoosh(rng), s["start"] - .48, rng.uniform(-.4, .4), .055)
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
    for s in shots:
        if s.get("meow_at") is not None:  # in its own pause, so it never covers a word
            _add(out, meow(rng), s["start"] + s["meow_at"], 0, .13)
    return np.tanh(out * .95) / np.tanh(1), float(ratio)


def _add_st(buf, x, at, gain):
    i = max(0, int(at * SR))
    x = x[:, : max(0, buf.shape[1] - i)]
    buf[:, i:i + x.shape[1]] += x * gain
