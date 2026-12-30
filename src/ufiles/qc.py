"""Independent quality control. Measures the finished file itself, not what earlier stages claim about it."""
import json
import re
import subprocess
from pathlib import Path

import av
import numpy as np
from PIL import Image

from . import comedy, config
from .research import BY_HAND, citable, flat, numbers, quote_in


def flickers(m):
    """Does the brightness flash? A cut to another camera angle is one clean step and is fine; a flash comes straight back, or steps keep coming."""
    if len(m) < 7:
        return False
    k = np.lib.stride_tricks.sliding_window_view(np.pad(m, 2, mode="edge"), 5)
    return bool(np.abs(m - np.median(k, 1)).max() > 5 or (np.abs(np.diff(m)) > 5).sum() > 4)


def _look(path):
    """Decode every frame once; collect what is needed to spot blank, frozen or flickering pictures."""
    luma, thumbs, audio = [], [], 0
    with av.open(str(path)) as c:
        v, a = c.streams.video[0], (c.streams.audio[0] if c.streams.audio else None)
        v.thread_type = "AUTO"
        info = {"width": v.width, "height": v.height, "fps": float(v.average_rate), "vcodec": v.codec_context.name, "pix_fmt": v.codec_context.pix_fmt,
                "acodec": a.codec_context.name if a else None, "arate": a.rate if a else None, "duration": float(c.duration / av.time_base)}
        for p in c.demux():
            for f in p.decode():
                if isinstance(f, av.VideoFrame):
                    g = f.reformat(54, 96, "gray").to_ndarray()
                    luma.append((g.mean(), np.percentile(g, 95)))
                    thumbs.append(g)
                else:
                    audio += f.samples
    info["frames"], info["audio_seconds"] = len(luma), audio / (info["arate"] or 1)
    return info, np.array(luma), np.stack(thumbs)


def _loud(path):
    r = subprocess.run([config.ffmpeg(), "-hide_banner", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    tail = r[r.rindex("Summary:"):]
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", tail)[1]), float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", tail)[1])


def runs(mask):
    best = cur = 0
    for m in mask:
        cur = cur + 1 if m else 0
        best = max(best, cur)
    return best


def _story(db, topic_id, shots, cfg, check):
    """The first group of checks for a made-up story: is it whole, clean and new?"""
    job = db.one("SELECT s.output FROM stages s JOIN jobs j ON j.id=s.job_id WHERE j.topic_id=? AND s.name='script' ORDER BY j.created DESC LIMIT 1", topic_id)
    bad = comedy.check(json.loads(job["output"])) if job and job["output"] else []
    check("story", "The story can be told", not bad, "complete" if not bad else " ".join(bad), fix="script")
    raw = [s["id"] for s in shots if comedy.bleep(s["narration"]) != s["narration"]]
    check("story", "Swearing is bleeped", not raw, "all covered" if not raw else ", ".join(raw), fix="script")
    who = {s["who"] for s in shots}
    check("story", "Several voices", len(who) >= 2 or who == {"jay"}, ", ".join(comedy.CAST[w][3] for w in sorted(who)), critical=False)
    old = [set(flat(" ".join(x["line"] for x in json.loads(r["output"])["lines"])).split()) for r in db.q("SELECT s.output FROM stages s JOIN jobs j ON j.id=s.job_id WHERE s.name='script' AND s.output IS NOT NULL AND j.topic_id<>?", topic_id) if '"lines"' in r["output"]]
    me = set(flat(" ".join(s["narration"] for s in shots)).split())
    like = max((len(me & o) / len(me | o) for o in old), default=0)
    check("story", "Not a repeat", like < .5, f"at most {like:.0%} the same words as an earlier video", critical=False)


def inspect(db, topic_id, video, board, narration, edit, cfg):
    shots, checks = board["shots"], []

    def check(group, name, ok, detail, critical=True, fix=None):
        checks.append({"group": group, "name": name, "ok": bool(ok), "detail": detail, "critical": critical, "fix": None if ok else fix})

    comic = cfg.get("format") == "comedy"
    if comic:
        _story(db, topic_id, shots, cfg, check)
    # facts -------------------------------------------------------------
    good = {c["id"]: c for c in citable(db, topic_id)}
    srcs = {s["id"]: s for s in db.q("SELECT * FROM sources WHERE topic_id=?", topic_id)}
    lines = [] if comic else shots  # a made-up story has no facts to prove
    loose = [s["id"] for s in lines if not s["fact_ids"] or any(i not in good for i in s["fact_ids"])]
    comic or check("facts", "Every line cites a verified fact", not loose, "all lines" if not loose else "check " + ", ".join(loose), fix="script")
    hand = {i for s in shots for i in s["fact_ids"] if i in good and good[i]["note"] == BY_HAND and not srcs[good[i]["source_id"]]["text"]}
    bad = [i for s in shots for i in s["fact_ids"] if i in good and i not in hand and not quote_in(good[i]["quote"], re.sub(r"\s*\[[\d, -]+\]", "", srcs[good[i]["source_id"]]["text"]))]
    comic or check("facts", "Quotes re-checked against sources", not bad, f"{len(good)} usable facts" + (f"; {len(hand)} could not be re-read" if hand else ""), fix="script")
    if hand:  # said plainly instead of passed silently: the page text is not kept for these stories
        check("facts", "Quotes re-read by the studio", False, f"{len(hand)} facts came with a hand-written story. Their quotes were copied from the linked pages; the studio did not read those pages itself", critical=False)
    wild = [s["id"] for s in lines if numbers(s["narration"]) - numbers(" ".join(good[i]["text"] + " " + good[i]["quote"] for i in s["fact_ids"] if i in good))]
    comic or check("facts", "Every number appears in a source", not wild, "all numbers traced" if not wild else "check " + ", ".join(wild), fix="script")
    two = {i for s in shots for i in s["fact_ids"] if i in good and good[i]["status"] == "corroborated"}
    allu = {i for s in shots for i in s["fact_ids"]}
    comic or check("facts", "Independent second source", len(two) >= len(allu) / 3, f"{len(two)} of {len(allu)} facts have one; the rest rest on one source", critical=False)

    # technical ---------------------------------------------------------
    info, luma, th = _look(video)
    check("technical", "1080x1920", (info["width"], info["height"]) == (1080, 1920), f"{info['width']}x{info['height']}", fix="edit")
    check("technical", "30 fps", abs(info["fps"] - cfg["fps"]) < .02, f"{info['fps']:.2f}", fix="edit")
    check("technical", "H.264 + AAC", info["vcodec"] == "h264" and info["acodec"] == "aac" and info["pix_fmt"] == "yuv420p", f"{info['vcodec']} {info['pix_fmt']} + {info['acodec']}", fix="edit")
    check("technical", "Plays to the end", abs(info["frames"] - edit["frames"]) <= 2, f"decoded {info['frames']} of {edit['frames']} frames", fix="edit")
    check("technical", "Sound covers the picture", abs(info["audio_seconds"] - info["frames"] / info["fps"]) < .25, f"{info['audio_seconds']:.2f}s sound, {info['frames'] / info['fps']:.2f}s picture", fix="edit")

    # picture -----------------------------------------------------------
    black = runs(luma[:, 1] < 14)
    check("visual", "No black frames", black == 0, f"longest dark run {black} frames", fix="animation")
    d = np.array([np.abs(a.astype(np.int16) - b).mean() for a, b in zip(th[1:], th)])
    frozen = runs(d < .02)
    check("visual", "No frozen picture", frozen < 20, f"longest still run {frozen} frames", fix="edit")
    fps, flick, dim, flat_ = cfg["fps"], [], [], []
    means = []
    for s in shots:
        a, b = int(s["start"] * fps) + (2 if comic else 10), int((s["start"] + s["duration"]) * fps) - 4
        if s is shots[-1] and not comic:
            b -= int(1.4 * fps)
        seg = th[a:max(a + 5, b)].astype(np.float32)
        m = seg.mean((1, 2))
        means.append(seg.mean(0))
        if flickers(m):
            flick.append(s["id"])
        if np.percentile(seg, 98) < 70:
            dim.append(s["id"])
        if seg.std((1, 2)).mean() < 9:
            flat_.append(s["id"])
    check("visual", "No brightness flicker", not flick, "steady" if not flick else ", ".join(flick), fix="animation")
    check("visual", "Subject is visible", not dim and not flat_, "all shots" if not (dim or flat_) else ", ".join(dim + flat_), fix="animation")
    kinds = {s["template"] for s in shots}
    close = [f"{a['id']}/{b['id']}" for i, a in enumerate(shots) for j, b in enumerate(shots) if j > i and a["template"] != b["template"] and np.corrcoef(means[i].ravel(), means[j].ravel())[0, 1] > .985]
    comic or check("visual", "At least five distinct scenes", len(kinds) >= 5 and not close, f"{len(kinds)} sets" + (f"; near-identical: {close}" if close else ""), fix="storyboard")

    # audio ---------------------------------------------------------------
    lufs, peak = _loud(video)
    check("audio", "Loudness", -16 <= lufs <= -12.5, f"{lufs:.1f} LUFS (target -14)", fix="edit")
    check("audio", "No clipping", peak <= -.5, f"true peak {peak:.1f} dB", fix="edit")
    check("audio", "Every word was spoken", narration["matched"] >= .93, f"{narration['matched']:.0%} of words recognised by an independent listener", fix="narration")
    check("audio", "Voice sits above music", edit["voice_over_bed_db"] >= 9, f"voice is {edit['voice_over_bed_db']:.1f} dB louder", fix="edit")

    # editing ---------------------------------------------------------------
    dur = info["frames"] / info["fps"]
    brief = comic and len(narration["words"]) < comedy.WORDS[0] - 5  # only a story marked short may have so few words (comedy.check)
    lo, hi = (40, 60) if brief else (comedy.SHORT, comedy.LONG) if comic else (30, 60)
    check("editing", f"{lo}-{hi} seconds", lo <= dur <= hi, f"{dur:.1f}s", fix="script")
    first = shots[0]["narration"]
    hook = narration["words"][min(len(re.split(r"(?<=[.?!])\s", first)[0].split()), len(narration["words"])) - 1]["e"]
    check("editing", "Hook lands fast", hook <= 5 and narration["words"][0]["s"] < .6, f"voice starts at {narration['words'][0]['s']:.2f}s, first sentence done by {hook:.1f}s", critical=False)
    lens = [s["duration"] for s in shots]
    check("editing", "Shot lengths", max(lens) <= 11 and min(lens) >= (.4 if comic else 1.8), f"{min(lens):.1f}-{max(lens):.1f}s", critical=False)
    caps = edit["captions"]
    fast = [c["text"] for c in caps if len(c["text"]) / max(.05, c["e"] - c["s"]) > 32]
    check("editing", "Captions readable", len(fast) <= .1 * len(caps) and max(len(c["text"]) for c in caps) <= 26, f"{len(caps)} cards, {len(fast)} very quick", critical=False)
    words = " ".join(c["text"] for c in caps).split()
    check("editing", "Captions complete", words == " ".join(s["narration"] for s in shots).split(), f"{len(words)} words", fix="edit")

    groups = {}
    base = "story" if comic else "facts"
    for g in (base, "visual", "audio", "editing", "technical"):
        cs = [c for c in checks if c["group"] == g]
        w = [2 if c["critical"] else 1 for c in cs]
        groups[g] = round(100 * sum(x for x, c in zip(w, cs) if c["ok"]) / sum(w))
    score = round(.3 * groups[base] + .25 * groups["visual"] + .15 * groups["audio"] + .15 * groups["editing"] + .15 * groups["technical"])
    failed = [c for c in checks if not c["ok"] and c["critical"]]
    order = ["script", "storyboard", "narration", "animation", "edit"]
    fixes = sorted({c["fix"] for c in failed if c["fix"]}, key=order.index)
    return {"score": score, "groups": groups, "passed": not failed and score >= cfg["min_score"], "checks": checks, "repair_from": fixes[0] if fixes else None,
            "human": ["Did you laugh?", "Is the ending a surprise?", "Is anybody made fun of for something they cannot change?"] if comic else ["Do the pictures suit the words?", "Does the narrator say every name properly?", "Is the story worth a viewer's time?"], "info": info}


def frame_ok(path):
    g = np.asarray(Image.open(path).convert("L"), np.float32)
    return bool(np.percentile(g, 98) > 55 and g.std() > 7), {"p98": float(np.percentile(g, 98)), "std": float(g.std())}
