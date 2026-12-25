"""Local narration (Kokoro) and word timing (faster-whisper).

The recogniser listens to the finished narration without being told the script, so it doubles as an
independent check that every word was actually spoken.
"""
import difflib
import json
import re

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


def say(text, cfg, speed=None):
    a, sr = engine().create(phonemes(text), voice=cfg["voice"], speed=speed or cfg["voice_speed"], is_phonemes=True)
    a = np.asarray(a, dtype=np.float32).squeeze()
    loud = np.flatnonzero(np.abs(a) > 0.012)
    if not len(loud):
        raise RuntimeError(f"The narrator produced silence for: {text}")
    a = a[max(0, loud[0] - int(.03 * sr)): loud[-1] + int(.09 * sr)]
    n = int(len(a) * SR / sr)
    a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a)
    f = int(.008 * SR)
    a[:f] *= np.linspace(0, 1, f)
    a[-f:] *= np.linspace(1, 0, f)
    return a.astype(np.float32)


def narrate(shots, cfg, out, lead=0.12, gap=0.22, tail=1.5):
    """Speak each shot; its length sets the shot's length, so pictures always follow the voice."""
    parts, t = [np.zeros(int(lead * SR), np.float32)], lead
    for i, s in enumerate(shots):
        a = say(s["narration"], cfg)
        a = a * (0.11 / max(1e-4, float(np.sqrt(np.mean(a[np.abs(a) > .01] ** 2)))))  # even level from line to line
        g = tail if i == len(shots) - 1 else gap
        s["voice_start"] = round(t, 3)
        s["start"] = 0.0 if i == 0 else round(t - .08, 3)
        parts += [a, np.zeros(int(g * SR), np.float32)]
        t += len(a) / SR + g
    for a, b in zip(shots, shots[1:]):
        a["duration"] = round(b["start"] - a["start"], 3)
    shots[-1]["duration"] = round(t - shots[-1]["start"], 3)
    x = np.concatenate(parts)
    sf.write(out, np.clip(x, -1, 1), SR)
    return len(x) / SR


def _for_listener(path):
    x, sr = sf.read(path, dtype="float32")
    k = sr // 16000
    return np.convolve(x, np.hanning(2 * k + 1) / np.hanning(2 * k + 1).sum(), "same")[::k].astype(np.float32)


def listen(path):
    from faster_whisper import WhisperModel
    w = WhisperModel("base.en", device="cpu", compute_type="int8", download_root=str(config.MODELS / "whisper"))
    segs, _ = w.transcribe(_for_listener(path), language="en", word_timestamps=True, beam_size=5, condition_on_previous_text=False)
    return [(x.word.strip(), float(x.start), float(x.end)) for s in segs for x in s.words]


def lipsync(wav, words, fps, frames, start):
    """Per-frame mouth openness and vowel for one shot, measured from the recording itself."""
    x, sr = sf.read(wav, dtype="float32")
    hop, out = sr / fps, []
    peak = np.percentile(np.abs(x), 98) + 1e-6
    for f in range(frames):
        t = start + f / fps
        i = int(t * sr)
        seg = x[max(0, i - int(hop * .6)): i + int(hop * .6)]
        op = float(np.sqrt(np.mean(seg ** 2)) / peak * 1.9) if len(seg) else 0.0
        w = next((w for w in words if w["s"] - .02 <= t <= w["e"] + .02), None)
        v = "A"
        if w:
            vow = re.findall(r"[aeiouy]+", w["w"].lower()) or ["a"]
            g = vow[min(len(vow) - 1, int(len(vow) * max(0, t - w["s"]) / max(.05, w["e"] - w["s"])))]
            v = "O" if g[0] in "ou" else "E" if g[0] in "eiy" else "A"
        out.append([round(min(1.0, op), 2), v])
    return out


def key(w):
    k = flat(w).replace(" ", "")
    return WORDS.get(k, k)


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
            if difflib.SequenceMatcher(None, "".join(a[i0:i1]), "".join(b[j0:j1])).ratio() > .55:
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
