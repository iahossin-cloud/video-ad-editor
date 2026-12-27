#!/usr/bin/env python3
"""REx five-video pipeline.

base  : FFmpeg builds the 4K/60 video track from the spec (trim, speed by frame
        duplication, freeze, punch-in, grade, HLG->SDR, range->tv) and
        concatenates the segments losslessly (stream copy).
mix   : numpy mixes music / allowed original audio / SFX at 48 kHz.
final : overlays the transparent Remotion render and encodes H.264 4K60.

Usage: rex.py <spec.json> base|mix|final|all
Env:   REX_SRC (media root), REX_WORK (work dir), REX_OUT (delivery dir)
"""
import json, os, subprocess, sys, math, shutil
from concurrent.futures import ThreadPoolExecutor
import numpy as np

FPS = int(os.environ.get("REX_FPS", 60))
W, H = int(os.environ.get("REX_W", 2160)), int(os.environ.get("REX_H", 3840))
SR = 48000
SRC = os.environ.get("REX_SRC", "/tmp/claude-0/s/809004609554/scratchpad/src")
WORK = os.environ.get("REX_WORK", "/tmp/claude-0/s/809004609554/scratchpad/work")
OUT = os.environ.get("REX_OUT", "/home/user/video-ad-editor/rex-project/out")
HERE = os.path.dirname(os.path.abspath(__file__))
BANK = os.path.join(HERE, "..", "..", "video-ad-editor", "sfx", "bank.npz")

HLG = {"prep_entry/prep_entry_04.mp4", "prep_entry/prep_entry_11.mp4"}


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(" ".join(cmd) + "\n" + p.stderr[-3000:])
    return p.stdout


def timeline(spec):
    """Frame-exact start/length of every segment (no drift)."""
    t, out = 0.0, []
    for s in spec["segments"]:
        a = round(t * FPS)
        t += s["dur"]
        out.append((a, round(t * FPS) - a))
    return out


def probe_size(path):
    o = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height:stream_side_data=rotation", "-of", "json", path])
    j = json.loads(o)["streams"][0]
    w, h = j["width"], j["height"]
    rot = 0
    for sd in j.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(sd["rotation"])
    if abs(rot) == 90:
        w, h = h, w
    return w, h


def seg_filter(spec, s, n):
    speed = s.get("speed", 1.0)
    freeze = s.get("freeze", 0.0)
    moving = n - round(freeze * FPS)
    f = []
    if s["src"] in HLG:
        f.append("zscale=tin=arib-std-b67:min=bt2020nc:pin=bt2020:rin=tv:t=linear:npl=203,"
                 "format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0:peak=4,"
                 "zscale=t=bt709:m=bt709:r=tv,format=yuv420p")
        rng = "in_range=tv:out_range=tv"
    else:
        rng = "in_range=full:out_range=tv"
    f.append(f"setpts=(PTS-STARTPTS)/{speed}")
    interp = s.get("interp")          # motion-interpolated slow-mo for 30 fps sources
    if not interp:
        f.append(f"fps={FPS}")
    sw, sh = probe_size(os.path.join(SRC, s["src"]))
    # fill 2160x3840 (cover), honouring optional static crop centre
    sc = max(W / sw, H / sh) * s.get("scale", 1.0)
    tw, th = math.ceil(sw * sc / 2) * 2, math.ceil(sh * sc / 2) * 2
    cx, cy = s.get("cx", 0.5), s.get("cy", 0.5)
    f.append(f"scale={tw}:{th}:flags=lanczos:{rng}")
    if (tw, th) != (W, H):
        f.append(f"crop={W}:{H}:{int((tw - W) * cx)}:{int((th - H) * cy)}")
    if interp:
        f.append(f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1")
    z = s.get("zoom") if not s.get("zoom_all") else None
    if z:
        z0, z1 = z
        zx, zy = s.get("zx", 0.5), s.get("zy", 0.5)
        D = max(moving, 1)
        Z = f"({z0}+({z1}-{z0})*min(in/{D}\\,1))"
        x0 = f"W*(1-1/{Z})*{zx}"
        y0 = f"H*(1-1/{Z})*{zy}"
        x1 = f"W-W*(1-1/{Z})*(1-{zx})"
        y1 = f"H-H*(1-1/{Z})*(1-{zy})"
        f.append(f"perspective=x0='{x0}':y0='{y0}':x1='{x1}':y1='{y0}':"
                 f"x2='{x0}':y2='{y1}':x3='{x1}':y3='{y1}':interpolation=cubic:eval=frame")
    if spec.get("grade"):
        f.append(spec["grade"])
    if s.get("vf"):
        f.append(s["vf"])
    f.append(f"tpad=stop_mode=clone:stop=60")
    f.append(f"trim=end_frame={moving}")
    if n > moving:
        f.append(f"tpad=stop_mode=clone:stop={n - moving}")
    f.append(f"trim=end_frame={n},setpts=N/({FPS}*TB)")
    if s.get("zoom_all"):
        z0, z1 = s["zoom"]
        Z = f"({z0}+({z1}-{z0})*min(in/{n}\\,1))"
        x0 = f"W*(1-1/{Z})*0.5"; y0 = f"H*(1-1/{Z})*0.5"
        x1 = f"W-W*(1-1/{Z})*0.5"; y1 = f"H-H*(1-1/{Z})*0.5"
        f.append(f"perspective=x0='{x0}':y0='{y0}':x1='{x1}':y1='{y0}':"
                 f"x2='{x0}':y2='{y1}':x3='{x1}':y3='{y1}':interpolation=cubic:eval=frame")
    if s.get("fade_in"):
        f.append(f"fade=t=in:st=0:d={s['fade_in']}")
    if s.get("fade_out"):
        f.append(f"fade=t=out:st={n / FPS - s['fade_out']:.4f}:d={s['fade_out']}")
    if spec.get("post"):
        f.append(spec["post"])
    f.append("format=yuv420p")
    return ",".join(f)


def build_grid(spec, i, s, n, d):
    """2x2 grid of four cells, each a normal segment, with a thin gap."""
    import hashlib
    out = os.path.join(d, f"seg_{i:02d}.mp4")
    cells = []
    for k, c in enumerate(s["grid"]):
        cs = dict(c, dur=s["dur"])
        cells.append(build_segment(spec, f"{i:02d}c{k}", cs, n, d))
    gap = s.get("gap", 12)
    cw, ch = (W - gap) // 2, (H - gap) // 2
    cw -= cw % 2; ch -= ch % 2
    fc = "".join(f"[{k}:v]scale={cw}:{ch}:flags=lanczos,setsar=1[c{k}];" for k in range(4))
    fc += (f"color=c=0x15122E:s={W}x{H}:r={FPS}:d={n / FPS + 1}[bg];"
           f"[bg][c0]overlay=0:0[b0];[b0][c1]overlay={W - cw}:0[b1];[b1][c2]overlay=0:{H - ch}[b2];"
           f"[b2][c3]overlay={W - cw}:{H - ch}:shortest=1,format=yuv420p[v]")
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for c in cells:
        cmd += ["-i", c]
    cmd += ["-filter_complex", fc, "-map", "[v]", "-frames:v", str(n), "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "9", "-pix_fmt", "yuv420p", "-g", "60", "-color_range", "tv", "-colorspace", "bt709",
            "-color_primaries", "bt709", "-color_trc", "bt709", out]
    run(cmd)
    return out


def build_segment(spec, i, s, n, d):
    import hashlib
    if "grid" in s:
        return build_grid(spec, i, s, n, d)
    out = os.path.join(d, f"seg_{i:02d}.mp4" if isinstance(i, int) else f"seg_{i}.mp4")
    key = hashlib.md5((json.dumps(s, sort_keys=True) + str(n) + seg_filter(spec, s, n)).encode()).hexdigest()
    if os.path.exists(out) and open(out + ".key").read() == key if os.path.exists(out + ".key") else False:
        return out
    speed = s.get("speed", 1.0)
    srclen = (s["dur"] - s.get("freeze", 0)) * speed + 0.3
    src = os.path.join(SRC, s["src"])
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{s['in']:.4f}", "-t", f"{srclen:.4f}",
           "-i", src, "-an", "-vf", seg_filter(spec, s, n), "-frames:v", str(n),
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "9", "-pix_fmt", "yuv420p",
           "-g", "60", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709",
           "-color_trc", "bt709", "-threads", "3", out + ".tmp.mp4"]
    run(cmd)
    os.replace(out + ".tmp.mp4", out)
    open(out + ".key", "w").write(key)
    return out


def extract_audio(s, d, i):
    out = os.path.join(d, f"aud_{i:02d}.wav")
    src = os.path.join(SRC, s["src"])
    a_in = s.get("a_in", s["in"])
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a_in:.4f}", "-t", f"{s['dur'] + 0.5:.4f}",
         "-i", src, "-vn", "-ac", "2", "-ar", str(SR), "-c:a", "pcm_f32le", out])
    return out


def cmd_base(spec):
    d = os.path.join(WORK, spec["id"])
    os.makedirs(d, exist_ok=True)
    tl = timeline(spec)
    with ThreadPoolExecutor(2) as ex:
        futs = [ex.submit(build_segment, spec, i, s, n, d)
                for i, (s, (a, n)) in enumerate(zip(spec["segments"], tl))]
        segs = [f.result() for f in futs]
    # "xfade_out": D  -> dissolve the last D seconds of this segment into the
    # head of the next one. The next clip is pre-rolled by D (in source time),
    # so it carries on seamlessly at the cut and the total length is unchanged.
    for i, s in enumerate(spec["segments"]):
        D = s.get("xfade_out")
        if not D or i + 1 >= len(spec["segments"]):
            continue
        nxt = spec["segments"][i + 1]
        n_a = tl[i][1]
        nd = round(D * FPS)
        pre = {k: v for k, v in nxt.items() if k not in ("freeze", "zoom", "audio", "xfade_out")}
        pre["in"] = round(nxt["in"] - nd / FPS * nxt.get("speed", 1.0), 4)
        pre["dur"] = nd / FPS
        assert pre["in"] >= 0, "not enough source before the next clip for the dissolve"
        p = build_segment(spec, f"{i:02d}pre", pre, nd, d)
        xf = os.path.join(d, f"seg_{i:02d}_xf.mp4")
        run(["ffmpeg", "-v", "error", "-y", "-i", segs[i], "-i", p, "-filter_complex",
             f"[0:v][1:v]xfade=transition=fade:duration={nd / FPS:.4f}:offset={(n_a - nd) / FPS:.4f},format=yuv420p[v]",
             "-map", "[v]", "-frames:v", str(n_a), "-c:v", "libx264", "-preset", "veryfast", "-crf", "9",
             "-pix_fmt", "yuv420p", "-g", "60", "-color_range", "tv", "-colorspace", "bt709",
             "-color_primaries", "bt709", "-color_trc", "bt709", xf])
        segs[i] = xf
    lst = os.path.join(d, "list.txt")
    with open(lst, "w") as fh:
        for p in segs:
            fh.write(f"file '{p}'\n")
    base = os.path.join(d, "base.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
         "-c", "copy", base])
    nf = int(run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0",
                  "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", base]).strip())
    exp = sum(n for _, n in tl)
    print(f"base {base}: {nf} frames (expected {exp})")
    assert nf == exp, "frame count mismatch"


# ---------------------------------------------------------------- audio ----
def load_audio(path, offset=0.0, dur=None):
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{offset:.4f}"]
    if dur:
        cmd += ["-t", f"{dur:.4f}"]
    cmd += ["-i", path, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()


def db(x):
    return 10 ** (x / 20)


def env_from_points(n, pts):
    """pts: [[t, dB], ...] linear in dB between points."""
    t = np.arange(n) / SR
    if not pts:
        return np.ones(n, np.float32)
    ts = [p[0] for p in pts]
    ds = [p[1] for p in pts]
    return db(np.interp(t, ts, ds)).astype(np.float32)


def place(buf, clip, t, gain=1.0):
    a = int(round(t * SR))
    if a < 0:
        clip = clip[-a:]
        a = 0
    b = min(len(buf), a + len(clip))
    if b > a:
        buf[a:b] += clip[: b - a] * gain


def edge_fade(x, fi=0.01, fo=0.01):
    x = x.copy()
    ni, no = int(fi * SR), int(fo * SR)
    if ni:
        x[:ni] *= np.linspace(0, 1, ni)[:, None]
    if no:
        x[-no:] *= np.linspace(1, 0, no)[:, None]
    return x


# synthesized SFX ---------------------------------------------------------
def _t(sec):
    return np.arange(int(sec * SR)) / SR


def _st(m):
    m = m.astype(np.float32)
    return np.stack([m, m], 1)


def _lp(x, cutoff):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(4, cutoff, "low", fs=SR, output="sos"), x)


def _bp(x, lo, hi):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x)


def synth(name, **k):
    rng = np.random.default_rng(abs(hash(name)) % 2**32)
    if name.startswith("boom"):
        L = k.get("len", 1.8)
        t = _t(L)
        f0, f1 = k.get("f0", 70), k.get("f1", 32)
        ph = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t * 6)) / SR
        x = np.sin(ph) * np.exp(-t * k.get("decay", 2.6))
        x += _lp(rng.standard_normal(len(t)), 300) * np.exp(-t * 18) * 0.25
        return _st(np.tanh(x * 1.6) * 0.9)
    if name.startswith("riser"):
        L = k.get("len", 2.0)
        t = _t(L)
        nz = rng.standard_normal(len(t))
        from scipy.signal import butter, sosfilt
        out = np.zeros_like(t)
        hop = 2400
        for i in range(0, len(t), hop):
            fc = 400 + (k.get("top", 6000) - 400) * (i / len(t)) ** 2
            seg = nz[i:i + hop]
            out[i:i + hop] = _bp(seg, fc * 0.7, min(fc * 1.4, SR / 2 - 100))
        tone = np.sin(2 * np.pi * np.cumsum(120 + 500 * (t / L) ** 2) / SR) * 0.3
        env = (t / L) ** 2.2
        x = (out * 0.8 + tone) * env
        return _st(x / (np.abs(x).max() + 1e-9) * 0.8)
    if name.startswith("heart"):
        beats = k.get("beats", 3)
        bpm = k.get("bpm", 72)
        L = beats * 60 / bpm + 0.4
        x = np.zeros(int(L * SR))
        for b in range(beats):
            for off, amp in ((0.0, 1.0), (0.22, 0.6)):
                t = _t(0.18)
                th = np.sin(2 * np.pi * (55 - 20 * t / 0.18) * t) * np.exp(-t * 26) * amp
                a = int((b * 60 / bpm + off) * SR)
                x[a:a + len(th)] += th
        return _st(np.tanh(_lp(x, 180) * 2.5) * 0.9)
    if name.startswith("breath"):
        L = k.get("len", 0.9)
        t = _t(L)
        x = _bp(rng.standard_normal(len(t)), 500, 3000) * np.sin(np.pi * t / L) ** 2
        return _st(x / (np.abs(x).max() + 1e-9) * 0.5)
    if name.startswith("rewind"):
        L = k.get("len", 0.7)
        t = _t(L)
        f = 1800 * np.exp(-t * 3.5) + 120
        x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.25
        x += _bp(rng.standard_normal(len(t)), 800, 5000) * 0.6
        x = _lp(x, 5000) * np.minimum(1, t * 30) * (1 - t / L)
        return _st(x / (np.abs(x).max() + 1e-9) * 0.7)
    if name.startswith("dtick"):  # digital clock tick
        t = _t(0.045)
        x = np.sin(2 * np.pi * k.get("f", 2600) * t) * np.exp(-t * 120)
        return _st(x * 0.6)
    if name.startswith("whoosh"):
        L = k.get("len", 0.6)
        t = _t(L)
        nz = rng.standard_normal(len(t))
        out = np.zeros_like(t)
        hop = 1200
        for i in range(0, len(t), hop):
            p = i / len(t)
            fc = 300 + 3500 * math.sin(math.pi * p)
            out[i:i + hop] = _bp(nz[i:i + hop], fc * 0.6, min(fc * 1.6, 20000))
        x = out * np.sin(np.pi * t / L) ** 1.5
        return _st(x / (np.abs(x).max() + 1e-9) * 0.7)
    if name.startswith("swell"):  # soft reversed-cymbal-like swell
        L = k.get("len", 2.5)
        t = _t(L)
        x = _bp(rng.standard_normal(len(t)), 3000, 12000) * (t / L) ** 3
        x += np.sin(2 * np.pi * k.get("f", 220) * t) * 0.15 * (t / L) ** 2
        x *= np.minimum(1, (L - t) * 20)
        return _st(x / (np.abs(x).max() + 1e-9) * 0.6)
    if name.startswith("glitch"):
        L = k.get("len", 0.25)
        t = _t(L)
        x = np.sign(np.sin(2 * np.pi * 90 * t)) * (rng.random(len(t)) > 0.5)
        x = _bp(x.astype(float), 600, 7000) * np.exp(-t * 8)
        return _st(x / (np.abs(x).max() + 1e-9) * 0.5)
    if name.startswith("beep"):
        t = _t(k.get("len", 0.12))
        x = np.sin(2 * np.pi * k.get("f", 1000) * t) * np.minimum(1, (len(t) / SR - t) * 80) * np.minimum(1, t * 400)
        return _st(x * 0.4)
    raise KeyError(name)


_bank = None


def sfx(name, **k):
    global _bank
    if name.startswith("bank:"):
        if _bank is None:
            _bank = np.load(BANK)
        m = _bank[name[5:]].astype(np.float32) / 32768.0
        return _st(m / (np.abs(m).max() + 1e-9) * 0.9)
    return synth(name, **k)


def cmd_mix(spec):
    d = os.path.join(WORK, spec["id"])
    tl = timeline(spec)
    total = sum(n for _, n in tl) / FPS
    N = int(round(total * SR))
    music = np.zeros((N, 2), np.float32)
    voice = np.zeros((N, 2), np.float32)
    fx = np.zeros((N, 2), np.float32)
    speech_mask = np.zeros(N, np.float32)

    for m in spec.get("music", []):
        mp = m["file"] if m["file"].startswith("/") else os.path.join(SRC, m["file"])
        if not os.path.exists(mp):
            print("WARNING: music missing, mixing without it:", mp)
            continue
        clip = load_audio(os.path.join(SRC, m["file"]) if not m["file"].startswith("/") else m["file"],
                          m.get("offset", 0), m.get("len", total - m.get("at", 0)) + 0.1)
        clip = edge_fade(clip, m.get("fade_in", 0.02), m.get("fade_out", 1.5))
        clip *= db(m.get("gain_db", 0))
        if m.get("env"):
            e = env_from_points(len(clip), [[p[0] - m.get("at", 0), p[1]] for p in m["env"]])
            clip *= e[:, None]
        place(music, clip, m.get("at", 0))

    for i, (s, (a, n)) in enumerate(zip(spec["segments"], tl)):
        ka = s.get("audio")
        if not ka:
            continue
        clip = load_audio(os.path.join(SRC, ka.get("src", s.get("src", ""))), ka.get("a_in", s.get("a_in", s.get("in", 0))), n / FPS)
        clip = edge_fade(clip, ka.get("fi", 0.03), ka.get("fo", 0.05))
        if ka.get("hp"):
            from scipy.signal import butter, sosfilt
            clip = sosfilt(butter(2, ka["hp"], "high", fs=SR, output="sos"), clip, axis=0).astype(np.float32)
        clip *= db(ka.get("gain_db", 0))
        if ka.get("env"):
            e = env_from_points(len(clip), ka["env"])
            clip *= e[:, None]
        place(voice, clip, a / FPS)
        if ka.get("speech"):
            st = int(a / FPS * SR)
            speech_mask[st:st + len(clip)] = 1

    # free-standing voice pieces (voice-over files placed on the timeline)
    for v in spec.get("voice", []):
        clip = load_audio(v["file"] if v["file"].startswith("/") else os.path.join(SRC, v["file"]),
                          v.get("offset", 0), v["len"])
        clip = edge_fade(clip, v.get("fi", 0.02), v.get("fo", 0.04))
        if v.get("hp"):
            from scipy.signal import butter, sosfilt
            clip = sosfilt(butter(2, v["hp"], "high", fs=SR, output="sos"), clip, axis=0).astype(np.float32)
        clip *= db(v.get("gain_db", 0))
        place(voice, clip, v["at"])
        st = int(v["at"] * SR)
        speech_mask[st:st + len(clip)] = 1

    for e in spec.get("sfx", []):
        clip = sfx(e["name"], **e.get("args", {}))
        if e.get("rev"):
            clip = clip[::-1].copy()
        place(fx, clip, e["t"], db(e.get("gain_db", -6)))

    voice *= db(spec.get("voice_db", 0))
    # duck music under speech (smoothed)
    duck = spec.get("duck_db", -12)
    if speech_mask.any():
        k = int(0.25 * SR)
        cs = np.concatenate([[0], np.cumsum(speech_mask, dtype=np.float64)])
        idx = np.arange(N)
        lo = np.clip(idx - k // 2, 0, N); hi = np.clip(idx + k // 2, 0, N)
        sm = ((cs[hi] - cs[lo]) / k).astype(np.float32)
        sm = np.clip(sm * 1.5, 0, 1)
        music *= (1 - sm * (1 - db(duck)))[:, None].astype(np.float32)

    mix = music + voice + fx
    if os.environ.get("REX_STEMS"):
        np.savez_compressed(os.path.join(d, "stems.npz"), music=music, voice=voice, fx=fx,
                            speech=speech_mask.astype(np.uint8))
    pk = float(np.abs(mix).max())
    print("raw peak", round(pk, 3))
    if pk > 0.89:
        mix *= 0.89 / pk
    tmp = os.path.join(d, "mix_raw.wav")
    write_wav(tmp, mix)
    # two-pass loudness normalisation to -14 LUFS / -1.5 dBTP
    m = run(["ffmpeg", "-hide_banner", "-i", tmp, "-af",
             "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"]) if False else \
        subprocess.run(["ffmpeg", "-hide_banner", "-i", tmp, "-af",
                        "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    js = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
          f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    out = os.path.join(d, "mix.wav")
    run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", af + ",alimiter=limit=0.84:level=false",
         "-ar", str(SR), "-c:a", "pcm_s24le", "-t", f"{total:.4f}", out])
    print("mix", out, "input LUFS", js["input_i"])


def write_wav(path, x):
    import wave
    x = np.clip(x, -1, 1)
    pcm = (x * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def cmd_final(spec):
    d = os.path.join(WORK, spec["id"])
    os.makedirs(OUT, exist_ok=True)
    base = os.path.join(d, "base.mp4")
    import glob
    pngs = sorted(glob.glob(os.path.join(d, "ov", "*.png")))
    assert pngs, "no overlay frames"
    stem = os.path.basename(pngs[0])
    digits = len(stem.split("-")[-1].split(".")[0])
    ov = os.path.join(d, "ov", stem.rsplit("-", 1)[0] + f"-%0{digits}d.png")
    mix = os.path.join(d, "mix.wav")
    out = os.path.join(OUT, spec["out_name"])
    fc = "[1:v]format=yuva420p[o];[0:v][o]overlay=0:0:format=yuv420:shortest=1,format=yuv420p[v]"
    run(["ffmpeg", "-v", "error", "-y", "-i", base, "-framerate", str(FPS), "-start_number", "0", "-i", ov, "-i", mix,
         "-filter_complex", fc, "-map", "[v]", "-map", "2:a",
         "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-maxrate", "90M", "-bufsize", "180M",
         "-profile:v", "high", "-level:v", "5.2", "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
         "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-movflags", "+faststart",
         "-threads", "4", out + ".part.mp4"])
    os.replace(out + ".part.mp4", out)
    print("final", out)


def main():
    spec_path, what = sys.argv[1], sys.argv[2]
    spec = json.load(open(spec_path))
    spec["_mtime"] = os.path.getmtime(spec_path) if os.environ.get("REX_STRICT") else 0
    steps = ["base", "mix", "final"] if what == "all" else what.split(",")
    for st in steps:
        {"base": cmd_base, "mix": cmd_mix, "final": cmd_final}[st](spec)


if __name__ == "__main__":
    main()
