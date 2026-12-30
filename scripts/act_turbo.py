"""The light voice actors: the same people, said by Chatterbox Turbo (free, MIT) in a small form that also runs on a Mac with an Intel processor.

Started by ufiles.actor in the studio's own environment: python act_turbo.py job.json     Same questions and answers as act.py.
"""
import json
import os
import sys
import time

import numpy as np
import onnxruntime as ort
import soundfile as sf
from tokenizers import Tokenizer

SR, BEGIN, END, HUSH = 24000, 6561, 6562, 4299
PARTS = ("conditional_decoder", "embed_tokens", "language_model", "speech_encoder")


def load(folder):
    o = ort.SessionOptions()
    o.intra_op_num_threads = max(1, min(8, (os.cpu_count() or 4) - (1 if (os.cpu_count() or 4) > 4 else 0)))
    m = {k: ort.InferenceSession(os.path.join(folder, k + "_q4.onnx"), o, providers=["CPUExecutionProvider"]) for k in PARTS}
    return {**m, "words": Tokenizer.from_file(os.path.join(folder, "tokenizer.json")), "voices": {}}


def clip(path):
    x, sr = sf.read(path, dtype="float32")
    x = x if x.ndim == 1 else x.mean(1)
    return x if sr == SR else np.interp(np.arange(0, len(x) - 1, sr / SR), np.arange(len(x)), x).astype(np.float32)


def speak(m, x, seed, heat=.8, alive=lambda: None, sounds=None):
    """sounds: a list that gets the speech sounds of this take, so that another voice can be given to it without hearing it first."""
    if x["clip"] not in m["voices"]:
        m["voices"][x["clip"]] = m["speech_encoder"].run(None, {"audio_values": clip(x["clip"])[None]})
    who, before, spk, feat = m["voices"][x["clip"]]
    rng, lm = np.random.default_rng(seed), m["language_model"]
    ids = np.array([m["words"].encode(x["text"]).ids], np.int64)
    e = np.concatenate((who, m["embed_tokens"].run(None, {"input_ids": ids})[0]), 1)
    n = e.shape[1]
    past = {i.name: np.zeros([1, 16, 0, 64], np.float16 if "float16" in i.type else np.float32) for i in lm.get_inputs() if "past" in i.name}
    mask, pos, out = np.ones((1, n), np.int64), np.arange(n, dtype=np.int64)[None], [BEGIN]
    for k in range(min(1000, 40 + 25 * len(x["text"].split()))):  # 25 sounds a second; nobody needs a second for every word
        lg, *now = lm.run(None, {"inputs_embeds": e, "attention_mask": mask, "position_ids": pos, **past})
        p = lg[0, -1].astype(np.float64)
        used = np.unique(out)
        p[used] = np.where(p[used] < 0, p[used] * 1.2, p[used] / 1.2)
        top = np.argsort(-p)[:1000]
        q = np.exp((p[top] - p[top[0]]) / heat)
        q /= q.sum()
        keep = int(np.searchsorted(np.cumsum(q), .95)) + 1
        t = int(rng.choice(top[:keep], p=q[:keep] / q[:keep].sum()))
        out.append(t)
        if t == END:
            break
        past, mask, pos = dict(zip(past, now)), np.ones((1, mask.shape[1] + 1), np.int64), pos[:, -1:] + 1
        e = m["embed_tokens"].run(None, {"input_ids": np.array([[t]], np.int64)})[0]
        if k % 50 == 49:
            alive()
    said = [t for t in out[1:] if t < BEGIN]
    if sounds is not None:
        sounds[:] = said
    all_ = np.concatenate([before, [said], np.full((1, 3), HUSH)], 1).astype(np.int64)
    return m["conditional_decoder"].run(None, {"speech_tokens": all_, "speaker_embeddings": spk, "speaker_features": feat})[0].squeeze()


def fine(x, w):
    """Did they say the line, or lose the thread? Long silences and endless babble show in the length."""
    n, sec = len(x["text"].split()), len(w) / SR
    return bool(np.isfinite(w).all()) and .12 * n + .1 < sec < .75 * n + 2.2 and abs(w).max() > .02


def tone(w, lo=65, hi=480):
    """(how high the voice is in Hz, what share of the loud moments has a clear tone)"""
    x = np.convolve(np.asarray(w, np.float64), np.ones(3) / 3, "same")[::3]  # 8000 a second is plenty for a pitch
    sr, n, got, loud = SR / 3, 512, [], 0
    f = [x[i:i + n] for i in range(0, len(x) - n, 160)]
    if not f:
        return 0.0, 0.0
    e = np.array([np.sqrt(np.mean(a ** 2)) for a in f])
    for a, r in zip(f, e):
        if r < .25 * e.max():
            continue
        loud += 1
        a = a - a.mean()
        s = np.fft.irfft(np.abs(np.fft.rfft(a * np.hanning(n), 2 * n)) ** 2)[:n]
        w0 = np.fft.irfft(np.abs(np.fft.rfft(np.hanning(n), 2 * n)) ** 2)[:n]
        s = s / (s[0] + 1e-12) / np.maximum(w0 / w0[0], .05)
        i, j = int(sr / hi), int(sr / lo)
        k = i + int(np.argmax(s[i:j]))
        first = next((q for q in range(i + 1, k) if s[q] > .9 * s[k] and s[q] >= s[q - 1] and s[q] >= s[q + 1]), k)  # the first strong one, not its double
        if s[first] > .45:
            got.append(sr / first)
    return (float(np.median(got)) if got else 0.0), len(got) / max(1, loud)


def stray(x, w):
    """How far a take is from how this person speaks: under 1 is right, over 1 is too high, too low, or a croak without a tone."""
    p, share = tone(w)
    return 5.0 if not p else max(abs(12 * np.log2(p / x["pitch"])) / 4, .25 / max(.01, share))


def main(job):
    say = lambda **d: print(json.dumps(d), flush=True)  # noqa: E731
    m, t = load(job["folder"]), time.time()
    say(device="cpu")
    for i, x in enumerate(job["items"]):
        if os.path.exists(x["out"]):
            continue
        best = None
        for go in range(4):
            say(**{"try": go})
            w = speak(m, x, job.get("seed", 1) * 1000 + 20 * i + go, alive=lambda: say(alive=1), sounds=(sounds := []))
            far = stray(x, w) if fine(x, w) else 99
            if best is None or far < best[0]:
                best = far, w, sounds
            if far < 1:
                break
        if job.get("keep"):
            np.save(x["out"] + ".npy", np.array(best[2] + [HUSH] * 3, np.int64))
        sf.write(x["out"] + ".part.wav", best[1], SR)
        os.replace(x["out"] + ".part.wav", x["out"])
        say(done=x["out"], sec=round(len(best[1]) / SR, 2), stray=round(float(best[0]), 2), tries=go + 1, t=round(time.time() - t))


if __name__ == "__main__":
    main(json.load(open(sys.argv[1])))
