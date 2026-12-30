"""The voice actors. Runs in its own environment (.voice-env), started by ufiles.actor: python act.py job.json

Every take is said in the voice of a short recording. Those were designed from written descriptions, so nobody's voice is copied. Prints one JSON line per finished take.
"""
import json
import os
import sys
import time

job = json.load(open(sys.argv[1]))
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
from huggingface_hub import hf_hub_download  # noqa: E402

files = [hf_hub_download(job["model"], f, revision=job["revision"]) for f in ("ve.safetensors", "t3_cfg.safetensors", "s3gen.safetensors", "tokenizer.json", "conds.pt")]  # once; after that it works without internet
import librosa  # noqa: E402
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
import torch  # noqa: E402
from chatterbox.tts import ChatterboxTTS  # noqa: E402

if job.get("fetch"):  # the voices are here and the program starts
    print(json.dumps({"fetched": True}), flush=True)
    sys.exit()
if job.get("sound"):  # takes of the light voices: the words and the way they are said stay, the sound is made in this person's voice
    from chatterbox.vc import ChatterboxVC  # noqa: E402
    for dev in ["cuda"] * torch.cuda.is_available() + ["mps"] * torch.backends.mps.is_available() + ["cpu"]:
        try:
            m = ChatterboxVC.from_local(os.path.dirname(files[0]), dev)
            for x in job["sound"]:
                if x.get("ok"):
                    continue
                torch.manual_seed(1)
                m.set_target_voice(x["like"])
                with torch.inference_mode():  # from the speech sounds themselves: hearing the finished take and making it again sounds robotic
                    w, _ = m.s3gen.inference(speech_tokens=torch.from_numpy(np.load(x["file"] + ".npy"))[None].to(dev), ref_dict=m.ref_dict)
                w = m.watermarker.apply_watermark(w.squeeze(0).cpu().numpy(), sample_rate=m.sr)
                if not np.isfinite(w).all() or abs(w).max() < .02:
                    raise RuntimeError("no usable sound")
                sf.write(x["file"] + ".part.wav", w, m.sr)
                os.replace(x["file"] + ".part.wav", x["file"])
                x["ok"] = True
                print(json.dumps({"sounds": x["file"]}), flush=True)
            sys.exit()
        except Exception as e:  # noqa: BLE001
            print(json.dumps({"note": f"{dev}: {e}"[:300]}), flush=True)
            if dev == "cpu":
                raise
voices = {}


def speak(m, x, seed):
    if x["clip"] not in voices:
        m.prepare_conditionals(x["clip"], exaggeration=.6)
        voices[x["clip"]] = m.conds
    m.conds = voices[x["clip"]]
    torch.manual_seed(seed)
    return m.generate(x["text"], exaggeration=.6, cfg_weight=.45, temperature=.8).squeeze().numpy()


def fine(x, w, sr):
    """Did they say the line, or lose the thread? Long silences and endless babble show in the length."""
    n, sec = len(x["text"].split()), len(w) / sr
    return .12 * n + .1 < sec < .75 * n + 2.2 and abs(w).max() > .02 and abs(w).max() == abs(w).max()


def stray(x, w, sr):
    """How far a take is from how this person speaks: under 1 is right, over 1 is too high, too low, or a croak without a tone."""
    y = librosa.resample(np.asarray(w, np.float32), orig_sr=sr, target_sr=16000)
    p, r = librosa.yin(y, fmin=60, fmax=500, sr=16000), librosa.feature.rms(y=y)[0]
    v = librosa.pyin(y, fmin=65, fmax=480, sr=16000)[1]
    n = min(len(p), len(r), len(v))
    loud = r[:n] > .25 * r.max()
    p = p[:n][loud & v[:n]]
    if len(p) < 4:
        return 5.0
    return max(abs(12 * np.log2(float(np.median(p)) / x["pitch"])) / 4, .25 / max(.01, len(p) / loud.sum()))


for dev in ["cuda"] * torch.cuda.is_available() + ["mps"] * torch.backends.mps.is_available() + ["cpu"]:  # the graphics card if it works, else the processor
    try:
        voices.clear()
        m = ChatterboxTTS.from_local(os.path.dirname(files[0]), dev)
        hello = {**job["items"][0], "text": "Okay, so listen."}
        if not fine(hello, speak(m, hello, 1), m.sr):
            raise RuntimeError("no usable sound")
        break
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"note": f"{dev}: {e}"[:300]}), flush=True)
        if dev == "cpu":
            raise
print(json.dumps({"device": dev}), flush=True)
t = time.time()
for i, x in enumerate(job["items"]):
    if os.path.exists(x["out"]):
        continue
    best = None
    for go in range(4 if len(x["text"].split()) > 6 else 10):  # a few words go wrong more often, and cost little
        print(json.dumps({"try": go}), flush=True)
        w = speak(m, x, job.get("seed", 1) * 1000 + 20 * i + go)
        far = stray(x, w, m.sr) if fine(x, w, m.sr) else 99
        if best is None or far < best[0]:
            best = far, w
        if far < 1:
            break
    sf.write(x["out"] + ".part.wav", best[1], m.sr)
    os.replace(x["out"] + ".part.wav", x["out"])
    print(json.dumps({"done": x["out"], "sec": round(len(best[1]) / m.sr, 2), "stray": round(best[0], 2), "tries": go + 1, "t": round(time.time() - t)}), flush=True)
