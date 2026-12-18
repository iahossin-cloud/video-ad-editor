#!/usr/bin/env python3
"""Contact sheet of each segment's source in/mid/out frames (low-res) for checking a spec."""
import json, os, subprocess, sys
SRC = os.environ.get("REX_SRC", "/tmp/claude-0/s/809004609554/scratchpad/src")
spec = json.load(open(sys.argv[1])); out = sys.argv[2]
tmp = out + "_tmp"; os.makedirs(tmp, exist_ok=True)
files = []
t = 0
for i, s in enumerate(spec["segments"]):
    sp = s.get("speed", 1); L = (s["dur"] - s.get("freeze", 0)) * sp
    for j, ft in enumerate([s["in"], s["in"] + L / 2, s["in"] + L - 0.03]):
        f = f"{tmp}/{i:02d}_{j}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ft:.3f}", "-i", f"{SRC}/{s['src']}", "-frames:v", "1",
                        "-vf", f"scale=160:-2,drawtext=text='{i} {t:.2f}':fontcolor=yellow:fontsize=16:x=4:y=4", f])
        files.append(f)
    t += s["dur"]
subprocess.run(["montage", *files, "-tile", "9x", "-geometry", "+2+2", "-background", "black", out])
print(out)
