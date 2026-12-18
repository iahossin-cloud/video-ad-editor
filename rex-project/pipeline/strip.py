#!/usr/bin/env python3
"""strip.py out.jpg clip:a:b:step [clip:a:b:step ...] -> one row per clip."""
import os, subprocess, sys
SRC = os.environ.get("REX_SRC", "/tmp/claude-0/s/809004609554/scratchpad/src")
out = sys.argv[1]; rows = []
for k, arg in enumerate(sys.argv[2:]):
    clip, a, b, st = arg.split(":"); a, b, st = float(a), float(b), float(st)
    fs = []; t = a; j = 0
    while t <= b + 1e-6:
        f = f"{out}_{k}_{j}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", f"{SRC}/{clip}", "-frames:v", "1", "-vf",
                        f"scale=120:-2,drawtext=text='{os.path.basename(clip)[:-4]} {t:.1f}':fontcolor=yellow:fontsize=11:x=2:y=2", f])
        if os.path.exists(f): fs.append(f)
        t += st; j += 1
    r = f"{out}_row{k}.jpg"; subprocess.run(["montage", *fs, "-tile", "x1", "-geometry", "+1+1", "-background", "black", r]); rows.append(r)
subprocess.run(["montage", *rows, "-tile", "1x", "-geometry", "+0+2", "-background", "black", out])
subprocess.run("rm -f " + out + "_*", shell=True); print(out)
