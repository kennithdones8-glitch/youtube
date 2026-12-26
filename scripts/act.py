"""The voice actors. Runs in its own environment (.voice-env), started by ufiles.actor: python act.py job.json

Every line is said in the voice of a short recording. Those were designed from written descriptions, so nobody's voice is copied. Prints one JSON line per finished line.
"""
import json
import os
import sys
import time

job = json.load(open(sys.argv[1]))
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
import soundfile as sf  # noqa: E402
import torch  # noqa: E402
from huggingface_hub import snapshot_download  # noqa: E402

path = snapshot_download(job["model"], revision=job["revision"])
if job.get("fetch"):
    print(json.dumps({"fetched": True}), flush=True)
    sys.exit()
from qwen_tts import Qwen3TTSModel  # noqa: E402


def load(dev):
    kind = {"cuda": torch.bfloat16, "mps": torch.float16}.get(dev, torch.float32)
    return Qwen3TTSModel.from_pretrained(path, device_map=dev, dtype=kind, attn_implementation="sdpa")


voices = {}


def speak(m, items, seed):
    for x in items:
        if x["clip"] not in voices:
            voices[x["clip"]] = m.create_voice_clone_prompt(ref_audio=x["clip"], ref_text=x["said"])[0]
    torch.manual_seed(seed)
    waves, sr = m.generate_voice_clone(text=[x["text"] for x in items], language=["English"] * len(items), voice_clone_prompt=[voices[x["clip"]] for x in items], max_new_tokens=60 + 14 * max(len(x["text"].split()) for x in items))
    return [(w, sr) for w in waves]


def fine(x, w, sr):
    """Did they say the line, or lose the thread? Long silences and endless babble show in the length."""
    n, sec = len(x["text"].split()), len(w) / sr
    return .12 * n + .1 < sec < .75 * n + 2.2 and abs(w).max() > .02 and abs(w).max() == abs(w).max()


devs = ["cuda"] if torch.cuda.is_available() else ["mps"] if torch.backends.mps.is_available() else []
for dev in [*devs, "cpu"]:  # the graphics card if it works, else the processor
    try:
        m = load(dev)
        w, sr = speak(m, [{**job["items"][0], "text": "Okay, so listen."}], 1)[0]
        if not fine({"text": "Okay, so listen."}, w, sr):
            raise RuntimeError("no usable sound")
        break
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"note": f"{dev}: {e}"[:300]}), flush=True)
        if dev == "cpu":
            raise
print(json.dumps({"device": dev}), flush=True)
todo, seed, t = [x for x in job["items"] if not os.path.exists(x["out"])], job.get("seed", 5), time.time()
todo.sort(key=lambda x: len(x["text"]))  # lines of one length together: a batch is as slow as its longest line
for go in range(3):
    again = []
    for i in range(0, len(todo), 4):
        for x, (w, sr) in zip(todo[i:i + 4], speak(m, todo[i:i + 4], seed + 100 * go)):
            if fine(x, w, sr) or go == 2:
                sf.write(x["out"] + ".part.wav", w, sr)
                os.replace(x["out"] + ".part.wav", x["out"])
                print(json.dumps({"done": x["out"], "sec": round(len(w) / sr, 2), "t": round(time.time() - t)}), flush=True)
            else:
                again.append(x)
    todo = again
    if not todo:
        break
