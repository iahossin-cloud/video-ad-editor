#!/usr/bin/env python3
"""Beat grid + start offset for each round-2 track.

For track r{n} it finds the beats and the strongest energy entrance (the
drop / chorus), then picks the offset into the track so that entrance lands
on the reel's `drop` time (from the spec). Writes rex2/beats.json, which
gen2.py reads to set the music offset and snap montage cuts to beats.
Usage: beats2.py [r1 r2 ...]
"""
import json, os, sys, glob
import numpy as np
import librosa

SRC = os.environ.get("REX_SRC", "/tmp/claude-0/s/809004609554/scratchpad/rex2/src")
OUTF = os.path.join(SRC, "..", "beats.json")
SPECS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "remotion", "src", "specs2")


def analyse(path, drop, total, prefer=None):
    y, sr = librosa.load(path, sr=22050, mono=True)
    dur = len(y) / sr
    tempo, bt = librosa.beat.beat_track(y=y, sr=sr, units="time")
    rms = librosa.feature.rms(y=y, hop_length=512)[0]
    rt = librosa.frames_to_time(np.arange(len(rms)), sr=sr, hop_length=512)
    sm = np.convolve(rms, np.ones(20) / 20, mode="same")
    # energy jump: mean of next 2 s vs previous 2 s, evaluated on beats
    def jump(t):
        a = np.searchsorted(rt, t - 2); m = np.searchsorted(rt, t); b = np.searchsorted(rt, t + 2)
        return (sm[m:b].mean() + 1e-6) / (sm[a:m].mean() + 1e-6) if m > a and b > m else 0
    cands = [t for t in bt if t - drop >= 0 and t - drop + total <= dur - 0.5]
    if prefer is not None:
        t_ent = min(cands, key=lambda t: abs(t - prefer)) if cands else bt[0]
    else:
        t_ent = max(cands, key=jump) if cands else bt[0]
    off = max(0.0, t_ent - drop)
    return {"file": path, "dur": round(dur, 2), "bpm": float(np.atleast_1d(tempo)[0]), "entrance": round(float(t_ent), 3),
            "offset": round(float(off), 3), "beats": [round(float(t - off), 3) for t in bt if 0 <= t - off <= total + 1],
            "jump": round(float(jump(t_ent)), 2)}


if __name__ == "__main__":
    data = json.load(open(OUTF)) if os.path.exists(OUTF) else {}
    for r in sys.argv[1:] or ["r1", "r2", "r3", "r4", "r5"]:
        m = sorted(glob.glob(os.path.join(SRC, "music", r + ".*")))
        if not m:
            print(r, "no music"); continue
        sp = json.load(open(os.path.join(SPECS, r + ".json")))
        prefer = sp.get("prefer_entrance")
        data[r] = analyse(m[0], sp.get("drop", 0.0), sp["total"], prefer)
        d = data[r]
        print(r, os.path.basename(m[0]), f"dur {d['dur']}s bpm {d['bpm']:.1f} entrance {d['entrance']}s offset {d['offset']}s jump x{d['jump']}")
    json.dump(data, open(OUTF, "w"), indent=1)
