"""Local narration (Kokoro) and word timing (faster-whisper).

The recogniser listens to the finished narration without being told the script, so it doubles as an
independent check that every word was actually spoken.
"""
import difflib
import json
import re
from functools import lru_cache

import numpy as np
import soundfile as sf

from . import config
from .research import WORDS, flat

SR = 48000
_k = None


def engine():
    global _k
    if _k is None:
        from kokoro_onnx import Kokoro
        m, v = config.MODELS / "kokoro-v1.0.onnx", config.MODELS / "voices-v1.0.bin"
        if not m.exists() or not v.exists():
            raise RuntimeError("The narration voice is not installed. Run scripts/setup.sh")
        _k = Kokoro(str(m), str(v))
    return _k


def lexicon():
    d = json.loads((config.ROOT / "assets" / "pronunciation.json").read_text())
    return {k: v for k, v in d.items() if not k.startswith("_")}


def phonemes(text):
    tok = engine().tokenizer
    out = tok.phonemize(text, "en-us")
    for word, ipa in lexicon().items():
        if re.search(rf"\b{re.escape(word)}\b", text, re.I):
            heard = tok.phonemize(word, "en-us").strip()
            out = out.replace(heard, ipa) if heard in out else out
    return out


def _raw(ph, cfg):
    a, sr = engine().create(ph, voice=cfg["voice"], speed=cfg["voice_speed"], is_phonemes=True)
    a = np.asarray(a, dtype=np.float32).squeeze()
    if not (np.abs(a) > .012).any():
        raise RuntimeError("The narrator produced silence")
    n = int(len(a) * SR / sr)
    return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)


def _trim(a):
    loud = np.flatnonzero(np.abs(a) > .010)
    if not len(loud):
        raise RuntimeError("A sentence came out silent")
    a = a[max(0, loud[0] - int(.03 * SR)): loud[-1] + int(.11 * SR)].copy()
    f = int(.012 * SR)
    a[:f] *= np.linspace(0, 1, f)
    a[-f:] *= np.linspace(1, 0, f)
    return a


def sentences(text):
    return re.split(r"(?<=[.?!])\s+", text.strip())


def perform(lines, cfg, limit=430):
    """Read many sentences in one breathless take per passage, so the melody carries across them, then cut between sentences.

    Reading each line alone gives every line the same tune and sounds like a list.
    """
    ph, groups_ = [phonemes(x) for x in lines], [[]]
    for i, p in enumerate(ph):
        if groups_[-1] and sum(len(ph[k]) + 1 for k in groups_[-1]) + len(p) > limit:
            groups_.append([])
        groups_[-1].append(i)
    todo, out = groups_, []
    while todo:
        g = todo.pop(0)
        a = _raw(" ".join(ph[i].strip() for i in g), cfg)
        if len(g) == 1:
            out.append(_trim(a))
            continue
        shots = [{"id": str(i), "narration": lines[i], "voice_start": 0, "duration": len(a) / SR} for i in g]
        words, matched = align(shots, listen(a))
        if matched < .9:  # never cut on timings that are not trusted
            out += [_trim(_raw(ph[i], cfg)) for i in g]
            continue
        cuts = [0]
        for x, y in zip(g, g[1:]):
            e = [q for q in words if q["shot"] == str(x)][-1]
            b = [q for q in words if q["shot"] == str(y)][0]
            cuts.append(pause(a, e["s"] + .3 * (e["e"] - e["s"]), b["s"] + .12))
        if None in cuts:  # two sentences ran together: cutting there would chop a word, so they are read again as two passages
            k = cuts.index(None)
            todo[:0] = [g[:k], g[k:]]
            continue
        out += [_trim(a[p:q]) for p, q in zip(cuts, cuts[1:] + [len(a)])]
    return out


def pause(a, start, end, least=.15, step=.01):
    """Where to cut between two sentences: the middle of the longest quiet stretch, or None if the narrator did not stop.

    The quietest single moment is often inside a word, just before the last sound of "practice" or "hats". Cutting there
    leaves the word unfinished and puts its ending in front of the next sentence.
    """
    h = int(step * SR)
    loud = np.sqrt((a[:len(a) // h * h].reshape(-1, h) ** 2).mean(1)) > .008
    i, stop, best = int(start / step), min(len(loud), int(end / step)), (0, 0)
    while i < stop:
        j = i
        while j < len(loud) and not loud[j]:
            j += 1
        if j - i >= best[0]:
            best = (j - i, i)
        i = max(j, i + 1)
    return (best[1] + best[0] // 2) * h if best[0] * step >= least - 1e-9 else None


def recording(name):
    """A real sound from history, free to reuse; assets/sounds/CREDITS.md says who recorded it."""
    return config.ROOT / "assets" / "sounds" / f"real_{name}.flac"


def narrate(shots, cfg, out, lead=0.15, tail=1.7, meow=0.8):
    """Speak the story; each shot lasts as long as its words, so pictures always follow the voice. Milo meows only in a pause of his own."""
    parts, t = [np.zeros(int(lead * SR), np.float32)], lead
    split = [sentences(s["narration"]) for s in shots]
    takes = iter(perform([x for p in split for x in p], cfg))
    for i, (s, p) in enumerate(zip(shots, split)):
        s["voice_start"] = round(t, 3)
        s["start"] = 0.0 if i == 0 else round(t - .12, 3)
        for k, line in enumerate(p):
            a = next(takes)
            a = a * (0.11 / max(1e-4, float(np.sqrt(np.mean(a[np.abs(a) > .01] ** 2)))))  # even level from line to line
            last = k == len(p) - 1
            g = cfg["breath"] * (1.0 if not last else 1.45)  # a breath between sentences, a longer one as the picture changes
            if line.endswith("?"):
                g += .15  # let a question hang
            if last and i == len(shots) - 1:
                g = tail
            if last and s.get("host", {}).get("meow"):
                s["meow_at"] = round(t + len(a) / SR + .20 - s["start"], 3)
                g = max(g, .3 + meow)
            if last and s.get("recording"):  # the narrator stops so everyone can hear the real sound
                n = sf.info(recording(s["recording"]["file"])).duration
                s["recording_at"] = round(t + len(a) / SR + .25 - s["start"], 3)
                s["recording_for"] = round(n, 3)
                g = max(g, .25 + n + .2)
            parts += [a, np.zeros(int(g * SR), np.float32)]
            t += len(a) / SR + g
    for a, b in zip(shots, shots[1:]):
        a["duration"] = round(b["start"] - a["start"], 3)
    shots[-1]["duration"] = round(t - shots[-1]["start"], 3)
    x = np.concatenate(parts)
    sf.write(out, np.clip(x, -1, 1), SR)
    return len(x) / SR


def _for_listener(path):
    x, sr = (path, SR) if isinstance(path, np.ndarray) else sf.read(path, dtype="float32")
    if sr % 16000:  # a voice actor's take has 24000 a second; read as 16000 it would sound slow, and every word would seem to come late
        x, sr = np.interp(np.arange(0, len(x) - 1, sr / 48000), np.arange(len(x)), x).astype(np.float32), 48000
    k = sr // 16000
    return np.convolve(x, np.hanning(2 * k + 1) / np.hanning(2 * k + 1).sum(), "same")[::k].astype(np.float32)


@lru_cache(maxsize=1)
def _listener():
    from faster_whisper import WhisperModel
    return WhisperModel("base.en", device="cpu", compute_type="int8", download_root=str(config.MODELS / "whisper"))


def listen(path):
    w = _listener()  # loaded once: a story asks for it thirty times
    segs, _ = w.transcribe(_for_listener(path), language="en", word_timestamps=True, beam_size=5, condition_on_previous_text=False)
    return [(x.word.strip(), float(x.start), float(x.end)) for s in segs for x in s.words]


def key(w):
    k = flat(w).replace(" ", "")
    return WORDS.get(k, k)


UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
UNITS |= {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}


def number(words):
    """The value of a number said in words, such as "a hundred and ten" or "nine hundred dollars"; None if it isn't one."""
    total = part = 0
    words = [w for w in words if w not in ("and", "dollars", "dollar", "percent")]
    for i, w in enumerate(words):
        if w == "a" and words[i + 1:i + 2] in (["hundred"], ["thousand"]):
            part = 1
        elif w in UNITS:
            part += UNITS[w]
        elif w == "hundred" and part:
            part *= 100
        elif w == "thousand" and part:
            total, part = total + part * 1000, 0
        else:
            return None
    return total + part if words else None


def align(shots, heard):
    """Map each written word to when it was heard; unheard words are spaced between their neighbours."""
    said, times, matched = [w for s in shots for w in s["narration"].split()], [], 0
    a, b = [key(w) for w in said], [key(h[0]) for h in heard]
    slot = [None] * len(said)
    for tag, i0, i1, j0, j1 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            for k in range(i1 - i0):
                slot[i0 + k] = heard[j0 + k][1:]
            matched += i1 - i0
        elif tag == "replace":  # a name heard with a different spelling still gives good timing
            t0, t1 = heard[j0][1], heard[j1 - 1][2]
            for k in range(i1 - i0):
                slot[i0 + k] = (t0 + (t1 - t0) * k / (i1 - i0), t0 + (t1 - t0) * (k + 1) / (i1 - i0))
            if difflib.SequenceMatcher(None, "".join(a[i0:i1]), "".join(b[j0:j1])).ratio() > .55 or str(number([flat(w) for w in said[i0:i1]])) == "".join(b[j0:j1]):  # the listener writes 110 for a hundred and ten
                matched += i1 - i0
    w = 0
    for s in shots:
        n = len(s["narration"].split())
        end = s["voice_start"] + s["duration"]
        for k in range(n):
            if slot[w + k] is None:
                p = slot[w + k - 1][1] if k else s["voice_start"]
                nx = next((slot[w + q][0] for q in range(k + 1, n) if slot[w + q]), min(end, p + .3 * (n - k)))
                slot[w + k] = (p, p + max(.08, (nx - p) / max(1, next((q - k for q in range(k + 1, n) if slot[w + q]), n - k))))
        for k in range(n):
            times.append({"w": said[w + k], "s": round(slot[w + k][0], 3), "e": round(slot[w + k][1], 3), "shot": s["id"]})
        w += n
    for p, c in zip(times, times[1:]):
        c["s"] = max(c["s"], p["s"] + .02)
        c["e"] = max(c["e"], c["s"] + .05)
    return times, matched / max(1, len(said))
