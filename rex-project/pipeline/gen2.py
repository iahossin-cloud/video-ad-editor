#!/usr/bin/env python3
"""Round-2 REX reels (1080x1920 / 30 fps): edit decisions as code.

Writes remotion/src/specs2/r1..r5.json, read by both rex.py (picture/sound)
and the Remotion overlay (captions). Times are output seconds unless noted.
Music: src/music/r{n}.* (the user's Pixabay downloads); `beats` snaps the
montage cuts to the track's beat grid once the files are present.
"""
import json, os, glob, sys

FPS = 30
HERE = os.path.dirname(os.path.abspath(__file__))
SPECS = os.path.join(HERE, "..", "remotion", "src", "specs2")
SRC = os.environ.get("REX_SRC", "/tmp/claude-0/s/809004609554/scratchpad/rex2/src")
BEATS = os.path.join(SRC, "..", "beats.json")
GRADE = ("eq=contrast=1.07:saturation=1.10:gamma=0.985,"
         "colorbalance=rs=0.012:bs=0.022:rh=0.022:bh=-0.012,vignette=angle=0.42")


def fr(x):
    return round(x * FPS) / FPS


class B:
    def __init__(self, vid, out_name, title):
        self.spec = {"id": vid, "title": title, "out_name": out_name, "grade": GRADE,
                     "segments": [], "voice": [], "sfx": [], "music": [], "ov": [], "duck_db": -13}
        self.t = 0.0
        self.names = {}
        bj = json.load(open(BEATS)) if os.path.exists(BEATS) else {}
        self.beats = (bj.get(vid) or {}).get("beats", [])

    def snapdur(self, dur, win=0.3, mind=0.5):
        """stretch/shrink a montage shot so its cut lands on the nearest beat"""
        if not self.beats:
            return dur
        end = self.t + dur
        bt = min(self.beats, key=lambda x: abs(x - end))
        if abs(bt - end) <= win and bt - self.t >= mind:
            return bt - self.t
        return dur

    def seg(self, name, src, a, dur, speed=1.0, audio=None, snap=False, **kw):
        if snap:
            dur = self.snapdur(dur)
        dur = fr(dur)
        s = {"src": src, "in": round(a, 4), "dur": dur, **kw}
        if speed != 1.0:
            s["speed"] = speed
        if audio:
            s["audio"] = audio if isinstance(audio, dict) else {"speech": True, "gain_db": 0}
        self.spec["segments"].append(s)
        self.names[name] = (fr(self.t), a, speed, dur)
        self.t = fr(self.t + dur)
        return self.names[name][0]

    def at(self, name, src_t):
        """output time of source time src_t inside segment `name`"""
        t0, a, sp, _ = self.names[name]
        return round(t0 + (src_t - a) / sp, 3)

    def start(self, name):
        return self.names[name][0]

    def end(self, name):
        t0, _, _, d = self.names[name]
        return fr(t0 + d)

    def finale(self, name, src, a, src_len, speed=0.5, **kw):
        """last shot of the reel: uncovered, in slow motion (30 fps sources are motion-interpolated)"""
        import subprocess
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=r_frame_rate",
                            "-of", "csv=p=0", os.path.join(SRC, src)], capture_output=True, text=True).stdout.strip().strip(",")
        n, d = (r.split("/") + ["1"])[:2]
        if float(n) / float(d) < 50:
            kw["interp"] = True
        return self.seg(name, src, a, src_len / speed, speed=speed, **kw)
    def endscreen(self, src, dur=3.0, **endkw):
        """closing message on its own screen, after the last shot"""
        t0 = self.t
        self.seg("zz", src, 0.0, dur, vf="lutyuv=y=16:u=128:v=128")
        self.ov("end", t0, 99, bgTo=1.0, **endkw)
        return t0
    def ov(self, type_, a, b, **kw):
        self.spec["ov"].append({"type": type_, "a": round(a, 3), "b": round(b, 3), **kw})

    def fx(self, name, t, gain=-8, **kw):
        self.spec["sfx"].append({"name": name, "t": round(t, 3), "gain_db": gain, **kw})

    def voice(self, file, offset, length, at, gain=0, **kw):
        self.spec["voice"].append({"file": file, "offset": offset, "len": length, "at": round(at, 3), "gain_db": gain, **kw})

    def music(self, n, offset, gain=-3, env=None, fade_out=1.2):
        m = sorted(glob.glob(os.path.join(SRC, "music", f"r{n}.*")))
        self.spec["music"] = [{"file": m[0] if m else f"music/r{n}.mp3", "offset": offset, "at": 0,
                               "gain_db": gain, "fade_in": 0.05, "fade_out": fade_out, **({"env": env} if env else {})}]

    def write(self):
        self.spec["total"] = self.t
        for it in self.spec["ov"]:          # user caption rules (round-2 final pass)
            for k in ("text", "l1", "l2", "cta", "line"):
                if isinstance(it.get(k), str):
                    it[k] = clean(it[k])
            if it.get("items"):
                for c in it["items"]:
                    c["text"] = clean(c["text"])
        # speech-to-music balance (measured from stems: aim >= 12 dB under talk)
        vd, dk = {"r1": (6, -18), "r2": (5, -17), "r3": (0, -13), "r4": (4, -17), "r5": (7, -19), "r6": (5, -18)}.get(self.spec["id"], (5, -18))
        self.spec["voice_db"], self.spec["duck_db"] = vd, dk
        os.makedirs(SPECS, exist_ok=True)
        p = os.path.join(SPECS, self.spec["id"] + ".json")
        json.dump(self.spec, open(p, "w"), ensure_ascii=False, indent=1)
        print(self.spec["id"], f"{self.t:.2f}s", len(self.spec["segments"]), "segments ->", p)


def clean(x):
    """no ، ' : or quote marks; event name written REx; هني -> هنا"""
    import re
    x = x.replace("ريكس", "REx")
    x = re.sub(r"(?<![\u0600-\u06FF])هني(?![\u0600-\u06FF])", "هنا", x)
    x = re.sub(r"[،,:'\"«»“”‘’]", "", x)
    return re.sub(r"\s+", " ", x).strip()


def music_offset(n, default=0.0):
    """start offset in the track, chosen by beats.py so a downbeat lands on the drop"""
    if os.path.exists(BEATS):
        b = json.load(open(BEATS)).get(f"r{n}")
        if b:
            return b["offset"]
    return default


# ----------------------------------------------------------------- R1 -----
def r1():
    b = B("r1", "REX_01_أصعب_خط.mp4", "أصعب خط")
    # scene 1: walks up, points at the start line
    b.seg("s1a", "v1/scene_1.mp4", 1.45, 4.0, audio=True, zoom=[1.0, 1.05], zy=0.6)
    b.seg("s1b", "v1/scene_1.mp4", 5.45, 0.733, audio={"speech": True, "gain_db": 4}, zoom=[1.14, 1.18], zy=0.72)
    b.ov("slam", b.at("s1a", 1.90), b.at("s1a", 3.30), text="أصعب شي", size=330, y=1050, from_=2.0)
    b.ov("slam", b.at("s1a", 2.71), b.at("s1a", 3.30), text="في السباق", size=200, y=1440, from_=1.6)
    b.ov("slam", b.at("s1a", 3.36), b.start("s1b") - 0.05, text="مو خط النهاية", size=240, y=1150, out="up")
    b.ov("bar", b.at("s1a", 3.67), b.start("s1b") - 0.05, y=1450, w=1100)
    hit = b.at("s1b", 5.55)
    b.ov("slam", hit, b.end("s1b"), text="هذا.", size=560, y=760, color="#B1D135", from_=2.2, out="zoom")
    b.fx("bank:swish_1", 0.0, -20)
    b.fx("bank:swish_3", b.at("s1a", 3.36) - 0.05, -18)
    # «هذا»: no impact. A soft inhale pulls into the word, the music drops out, a felt (not heard) sub under it
    b.fx("swell", hit - 0.93, -22, args={"len": 0.9, "f": 110})
    b.fx("boom", hit + 0.02, -19, args={"len": 1.0, "f0": 50, "f1": 30, "decay": 4})
    # scene 2: the excuses
    b.seg("s2", "v1/scene_2.mp4", 0.95, 6.45, audio=True, zoom=[1.0, 1.06], zy=0.4)
    b.ov("sub", b.at("s2", 1.10), b.at("s2", 3.55), text="أكثرنا واقف ورا الخط ويقول:",
         times=[b.at("s2", x) for x in (1.15, 1.62, 1.95, 2.10, 3.0)])
    ex = [(3.68, "أنا مو عدّاء"), (5.08, "لياقتي تعبانة"), (6.63, "أبدأ بعدين")]
    vo_at = b.end("s2") + 0.05
    b.ov("chips", b.at("s2", 3.6), vo_at + 0.75, y=430, strike=vo_at + 0.1,
         items=[{"t": b.at("s2", a), "text": s} for a, s in ex])
    for (a, _), n in zip(ex, ("paper_1", "paper_2", "paper_4")):
        b.fx("bank:" + n, b.at("s2", a), -18)
    # VO 1 over race footage (gap after «المستويات» shortened)
    b.voice("v1/vo_1.m4a", 2.10, 4.25, vo_at)
    vo2_at = vo_at + 4.25 + 0.30
    b.voice("v1/vo_1.m4a", 7.65, 3.65, vo2_at)
    va = lambda s: vo_at + (s - 2.10)
    vb = lambda s: vo2_at + (s - 7.65)
    b.seg("b1", "adults/adults_06.mp4", 0.2, va(3.70) - b.t)          # بس هني في ريكس
    b.seg("b2", "kids/kids_15.mp4", 2.2, va(4.95) - b.t)             # كل جمعة
    b.seg("b3", "adults/adults_03.mp4", 0.25, va(5.45) - b.t)         # تلقى كل
    b.seg("b4", "kids/kids_02.mp4", 1.85, vb(7.65) - b.t)             # المستويات
    b.seg("b5", "kids/kids_19.mp4", 9.55, vb(8.60) - b.t)         # واحد ينافس على
    b.seg("b6", "winners/winners_17.mp4", 1.55, vb(9.55) - b.t, speed=0.5, zoom=[1.12, 1.18], zy=0.4)  # المركز (slow)
    b.seg("b7", "adults/adults_09.mp4", 4.55, vb(11.35) - b.t + 0.15)  # وواحد ينافس زمنه القديم
    b.ov("sub", va(2.15), va(3.70), text="بس هني في ريكس،", times=[va(x) for x in (2.2, 2.5, 2.75, 2.8)], y=2700)
    b.ov("slam", va(3.75), va(4.95), text="كل جمعة", size=280, y=820, color="#B1D135")
    b.ov("big", va(5.0), vb(7.65), l1="تلقى", l2="كل المستويات", hit=va(5.5), y=600)
    b.ov("sub", vb(7.72), vb(9.35), text="واحد ينافس على المركز،", times=[vb(x) for x in (7.75, 8.15, 8.5, 8.65)], y=2700)
    b.ov("sub", vb(9.5), vb(11.3), text="وواحد ينافس زمنه القديم.", times=[vb(x) for x in (9.6, 10.0, 10.4, 10.8)], y=2700)
    b.fx("riser", vo_at - 1.6, -14, args={"len": 1.6, "top": 7000})
    b.fx("boom", vo_at, -13, args={"len": 1.6})
    b.fx("whoosh", b.start("b6") - 0.2, -13, args={"len": 0.5})
    # scene 3: crosses the line (slow), then the line to camera
    b.seg("s3a", "v1/scene_3.mp4", 2.75, 0.9, speed=0.5)
    b.seg("s3b", "v1/scene_3.mp4", 3.20, 3.433, audio=True, zoom=[1.0, 1.04], zy=0.3)
    b.fx("bank:air_2", b.start("s3a"), -14)
    b.ov("big", b.at("s3b", 4.40), b.end("s3b"), l1="الخطوة الأولى عليك", l2="والباقي علينا",
         hit=b.at("s3b", 5.85), y=2450, s1=160, s2=230)
    # ending: walk to the finish arch, VO 2, logo
    e0 = b.t
    b.seg("e", "kids/kids_16.mp4", 15.0, 2.45, zoom=[1.0, 1.05], zy=0.35)
    b.finale("es", "kids/kids_16.mp4", 17.45, 1.2, zoom=[1.05, 1.09], zy=0.35)
    b.voice("v1/vo_2.m4a", 1.25, 2.95, e0 + 0.2)
    v2 = lambda s: e0 + 0.2 + (s - 1.25)
    b.ov("top", v2(1.3), v2(3.4), l1="الجمعة الجاية", l2="مكانك هني", hit=v2(2.4), y=380)
    b.fx("bank:ding_1", v2(2.4), -14)
    z0 = b.endscreen("kids/kids_16.mp4", cta="احجز الحين")
    b.fx("bank:impact_1", z0 + 0.15, -12)
    b.music(1, music_offset(1), gain=-2,
            env=[[0, -7], [hit - 0.35, -6.2], [hit - 0.12, -45], [hit + 0.55, -45], [hit + 0.9, -6.0], [vo_at - 1.5, -5], [vo_at, 0], [b.start("s3a"), -1], [b.start("s3b"), -9], [e0, -6], [v2(3.4), -1], [z0, 0]])
    b.spec["drop"] = vo_at
    b.spec["prefer_entrance"] = 20.0   # quiet intro under the talk, full band on the VO
    return b


# ----------------------------------------------------------------- R2 -----
def r2():
    b = B("r2", "REX_02_الأخير_والفخور.mp4", "الأخير والفخور")
    LP = "root/last_place.mp4"
    sp = lambda: {"speech": True, "gain_db": 1, "hp": 80}
    # hook: the scene from its start — «يس!… المركز الأخير!» then «تعتقدون إني زعلان…؟ لا والله…
    # هو مجرد المشاركة في هذا السباق يعتبر فوز» in ONE unbroken take, slow push-in
    b.seg("a", LP, 0.30, 11.15, audio=sp(), zoom=[1.0, 1.24], zy=0.3)
    b.ov("slam", 0.1, b.at("a", 4.45), text="آخر واحد وصل خط النهاية", size=150, y=380, from_=1.4)
    b.ov("slam", b.at("a", 1.35), b.at("a", 2.55), text="يس!", size=300, y=2450, color="#B1D135", from_=1.8)
    b.ov("slam", b.at("a", 2.65), b.at("a", 4.3), text="المركز الأخير!", size=230, y=2450, color="#B1D135", from_=1.6)
    b.ov("sub", b.at("a", 4.6), b.at("a", 6.85), text="تعتقدون إني زعلان عشان المركز الأخير؟")
    b.ov("slam", b.at("a", 6.88), b.at("a", 7.6), text="لا والله", size=280, y=2450, color="#B1D135", from_=1.6)
    b.ov("sub", b.at("a", 7.75), b.at("a", 10.3), text="هو مجرد المشاركة في هذا السباق")
    b.ov("big", b.at("a", 10.3), b.end("a") + 0.2, l1="يعتبر", l2="فوز", hit=b.at("a", 10.75), y=2350, s1=150, s2=260)
    b.fx("bank:pop_1", b.at("a", 1.35), -16)
    # «ولكن أنا ما جيت عشان آخذ المركز الأول، للأمانة»
    b.seg("b", LP, 13.78, 2.50, audio=sp(), zoom=[1.26, 1.28], zy=0.3)
    b.ov("sub", b.start("b") + 0.03, b.end("b"), text="ولكن أنا ما جيت عشان آخذ المركز الأول، للأمانة")
    # «جيت لدعم المبادرة هذه»
    b.seg("c", LP, 16.72, 2.28, audio=sp(), zoom=[1.08, 1.1], zy=0.3)
    b.ov("sub", b.start("c") + 0.03, b.end("c"), text="جيت لدعم المبادرة هذه")
    # «لكن فخور جداً إني شاركت في سباق»
    b.seg("d", LP, 22.72, 2.98, audio=sp(), zoom=[1.24, 1.28], zy=0.3)
    b.ov("sub", b.start("d") + 0.03, b.end("d"), text="لكن فخور جداً إني شاركت في سباق")
    # the one cutaway: «يشاركوا فيه أهل صفوى وأهل المنطقة» over three generations at the REX wall
    b.seg("e", "adults/adults_07.mp4", 3.25, 2.9, audio={"src": LP, "a_in": 25.70, "speech": True, "gain_db": 1, "hp": 80},
          zoom=[1.0, 1.05])
    b.ov("sub", b.start("e") + 0.05, b.end("e"), text="يشاركوا فيه أهل صفوى وأهل المنطقة")
    # climax «نعم الأخير… ولكني فخور»
    b.seg("f", LP, 29.05, 2.40, audio=sp(), zoom=[1.14, 1.32], zy=0.28)
    b.ov("big", b.start("f") + 0.1, b.end("f") + 0.3, l1="نعم الأخير...", l2="ولكني فخور",
         hit=b.at("f", 30.30), y=2350, s1=170, s2=240)
    b.fx("swell", b.at("f", 30.30) - 1.6, -16, args={"len": 1.6})
    b.fx("bank:ding_2", b.at("f", 30.30), -14)
    # end
    e0 = b.t
    b.finale("z", "crowd/crowd_02.mp4", 0.4, 1.6, zoom=[1.0, 1.06])
    z0 = b.endscreen("crowd/crowd_02.mp4", l1="المشاركة بحد ذاتها", l2="فوز")
    b.fx("bank:impact_2", z0 + 0.15, -9)
    b.spec["drop"] = b.at("f", 30.30)
    b.music(2, music_offset(2), gain=-6, env=[[0, -5], [b.start("f"), -3], [b.at("f", 30.3), 0], [e0, 0]], fade_out=1.5)
    return b


# ----------------------------------------------------------------- R3 -----
def r3():
    b = B("r3", "REX_03_جاهزين.mp4", "جاهزين")
    HY = "root/hype.mp4"
    # OPEN: crowd roar + three quick flashes of the line-up, then the one «جاهزين؟»
    b.seg("f1", "kids/kids_13.mp4", 5.55, 0.4, audio={"src": HY, "a_in": 0.55, "gain_db": 3})
    b.seg("f2", "kids/kids_08.mp4", 3.0, 0.4, audio={"src": HY, "a_in": 0.95, "gain_db": 3})
    b.ov("tag", 0.05, 1.9, text="ارفع الصوت", speaker=True)
    b.seg("h", HY, 1.35, 2.05, audio={"speech": True, "gain_db": 3})
    b.ov("slam", b.at("h", 1.5), b.end("h"), text="جاهزين؟", size=430, y=1350, color="#B1D135", from_=2.3)
    drop = b.end("h")
    b.seg("k1", "kids/kids_18.mp4", 4.0, 1.1, snap=True)
    b.seg("k2", "kids/kids_13.mp4", 3.3, 1.0, snap=True)
    b.ov("slam", b.start("k1") + 0.1, b.end("k2"), text="استعد", size=260, y=520)
    # the real start: «بكل قوتهم» lands on the burst off the line
    b.seg("k4", "kids/kids_12.mp4", 0.0, 1.7, snap=True)
    b.ov("slam", b.start("k4"), b.end("k4"), text="بكل قوتهم", size=330, y=640, color="#B1D135", from_=2.4, out="zoom")
    b.seg("k5", "kids/kids_14.mp4", 15.2, 1.4, snap=True)
    b.seg("k6", "kids/kids_21.mp4", 4.5, 1.2, snap=True)
    b.seg("k7", "kids/kids_21.mp4", 8.5, 1.4, snap=True)
    b.seg("k9", "crowd/crowd_04.mp4", 5.5, 2.0, snap=True)
    b.seg("k10", "root/root_07.mp4", 0.15, 2.0, snap=True)
    b.ov("big", b.start("k9"), b.end("k10"), l1="ويرجعون", l2="بميدالية", hit=b.start("k9") + 0.5, y=380)
    # CLOSE: the joy, in slow motion (30 fps source -> motion-interpolated)
    b.seg("joy", "crowd/crowd_01.mp4", 0.0, 3.0, speed=0.5, interp=True, zoom=[1.04, 1.12], zy=0.4)
    e0 = b.t
    # separate end screen (opaque brand card, nothing of the footage behind it)
    b.seg("z", "crowd/crowd_01.mp4", 1.5, 3.0, vf="lutyuv=y=16:u=128:v=128")
    b.ov("end", e0, 99, l1="تجربة جري", l2="ما ينساها", cta="سجّل بطلك الصغير", bgTo=1.0)
    b.fx("bank:pop_2", b.at("h", 1.5), -14)
    b.fx("boom", drop, -9, args={"len": 1.4, "f0": 80})
    b.fx("bank:swish_1", 0.0, -16)
    b.fx("bank:swish_7", b.start("k4") - 0.05, -11)
    b.fx("bank:clink_2", b.start("k9") + 0.5, -12)
    b.fx("bank:impact_4", e0 + 0.15, -12)
    b.music(3, music_offset(3), gain=-2, env=[[0, -11], [drop - 0.4, -10], [drop, 0], [b.start("joy"), -1], [e0, 0]])
    b.spec["drop"] = drop
    return b


# ----------------------------------------------------------------- R4 -----
def r4():
    """story: (flash-forward hook, kept) track -> effort -> one runner's two races -> 3·2·1 -> the coach steps up."""
    b = B("r4", "REX_04_من_المضمار_للمنصة.mp4", "من المضمار للمنصة")
    # HOOK — opening slow-motion scene kept exactly as approved
    b.seg("a", "root/root_04.mp4", 0.6, 1.7, snap=True)
    b.ov("slam", 0.05, b.end("a"), text="كل منصة", size=280, y=420, from_=1.6)
    b.seg("b", "root/root_04.mp4", 6.2, 2.0, speed=0.5)
    b.seg("c", "root/root_04.mp4", 7.95, 1.1, snap=True)
    b.ov("slam", b.start("b"), b.end("c"), text="بدايتها مضمار", size=250, y=400, box=True, from_=1.8)
    b.fx("bank:swish_2", b.start("b") - 0.05, -14)
    b.fx("boom", b.start("b"), -13, args={"len": 1.2, "f0": 65})
    # THE TRACK — rising effort, one word per cut
    b.seg("t1", "adults/adults_06.mp4", 0.5, 1.2, snap=True)
    b.ov("slam", b.start("t1"), b.end("t1"), text="تركض", size=300, y=300)
    b.seg("t2", "adults/adults_09.mp4", 6.9, 1.2, snap=True)
    b.ov("slam", b.start("t2"), b.end("t2"), text="تتعب", size=300, y=300)
    b.seg("t3", "adults/adults_03.mp4", 0.3, 1.1, snap=True)
    b.ov("slam", b.start("t3"), b.end("t3"), text="وتكمّل", size=320, y=300, color="#B1D135")
    for n in ("t1", "t2", "t3"):
        b.fx("bank:hit_3", b.start(n), -18)
    # ONE RUNNER, TWO RACES (#287): his words, then him on the 3rd step
    sp = {"speech": True, "gain_db": 2, "hp": 90}
    b.seg("v", "comments/comments_03.mp4", 20.95, 4.70, audio=dict(sp), zoom=[1.22, 1.3], zy=0.3)
    b.ov("sub", b.start("v") + 0.05, b.at("v", 23.93), text="في السباق الأول وحصلت المركز الثاني")
    b.ov("sub", b.at("v", 23.95), b.end("v"), text="فهذا السباق حصلت المركز الثالث")
    b.seg("p", "winners/winners_18.mp4", 0.2, 1.8, speed=0.5)
    b.ov("bib", b.start("p") + 0.1, b.end("p"), num="287", line="سباقين ومنصتين")
    # 3 · 2 · 1 — the podium climbs with the beat
    b.seg("m3", "winners/winners_12.mp4", 1.4, 1.0, snap=True)
    b.ov("slam", b.start("m3"), b.end("m3"), text="الثالث", size=280, y=260)
    b.seg("m2", "winners/winners_14.mp4", 0.5, 1.0, snap=True)
    b.ov("slam", b.start("m2"), b.end("m2"), text="الثاني", size=300, y=260)
    b.seg("m1", "winners/winners_08.mp4", 0.0, 1.6, speed=0.5, snap=True)
    b.ov("slam", b.start("m1"), b.end("m1"), text="الأول", size=320, y=230, color="#B1D135")
    for n, k in zip(("m3", "m2", "m1"), ("hit_3", "hit_4", "hit_5")):
        b.fx("bank:" + k, b.start(n), -15)
    # ARRIVAL — the coach steps onto the 1st place
    b.seg("co", "root/coach.mp4", 0.30, 4.75, audio={"speech": True, "gain_db": 1, "hp": 80})
    b.ov("sub", b.at("co", 0.4), b.at("co", 2.75), text="تجربة الجري الرياضية نخلّي الجميع")
    b.ov("slam", b.at("co", 2.75), b.at("co", 4.05), text="يكون المركز الأول", size=210, y=420, box=True)
    b.ov("slam", b.at("co", 4.05), b.end("co") + 0.1, text="وهذا مكانك", size=300, y=420, color="#B1D135", from_=1.8)
    b.fx("bank:impact_5", b.at("co", 2.75), -19)
    e0 = b.t
    b.finale("z", "root/coach.mp4", 5.05, 0.45)
    b.finale("z2", "winners/winners_24.mp4", 0.5, 1.2)
    z0 = b.endscreen("winners/winners_24.mp4", l1="المنصة", l2="تنتظرك", cta="سجّل الحين")
    b.fx("bank:impact_2", z0 + 0.15, -13)
    b.music(4, music_offset(4), gain=-2, env=[[0, -2], [b.start("v") - 0.3, -2], [b.start("v"), -10], [b.start("p"), -2],
                                             [b.start("co"), -10], [e0, 0]])
    b.spec["drop"] = b.start("b")
    return b


# ----------------------------------------------------------------- R5 -----
def r5():
    b = B("r5", "REX_05_جرب_المضمار.mp4", "جرّب المضمار")
    C4 = "comments/comments_04.mp4"
    sp = {"speech": True, "gain_db": 2, "hp": 90}
    b.seg("a", "adults/adults_07.mp4", 0.85, 1.0)
    b.ov("top", 0.0, b.end("a") + 0.75, l1="خلف كل رقم", l2="عدّاء وحكاية", hit=0.45, y=330)
    b.fx("bank:swish_11", 0.0, -15)
    # «أغلب شي ألعب مسافات طويلة… ماراثون ونص ماراثون»
    b.seg("c1", C4, 31.10, 2.25, audio=dict(sp), zoom=[1.3, 1.35], zy=0.25)
    b.seg("c2", C4, 34.10, 1.05, audio=dict(sp), zoom=[1.45, 1.48], zy=0.23)
    b.ov("sub", b.start("c1") + 0.03, b.end("c1"), text="أغلب شي ألعب مسافات طويلة،")
    b.ov("sub", b.start("c2"), b.end("c2"), text="ماراثون ونص ماراثون")
    b.ov("name", b.end("a") + 0.8, b.end("c2"), name="صادق الحجي", num="313", y=700, size=200)
    # «لكن تغيير جميل… إن الواحد يشارك في سباقات المضمار» over the track
    v0 = b.t
    b.seg("r1", "adults/adults_10.mp4", 2.0, 1.3, audio={"src": C4, "a_in": 35.15, **sp})
    b.seg("r2", "adults/adults_10.mp4", 14.0, 0.95, audio={"src": C4, "a_in": 35.15 + 1.3, **sp})
    b.seg("r3", "adults/adults_04.mp4", 0.0, 1.25, audio={"src": C4, "a_in": 35.15 + 2.25, **sp})
    b.ov("sub", v0 + 0.03, b.end("r3"), text="لكن تغيير جميل، إن الواحد يشارك في سباقات المضمار")
    b.fx("bank:air_1", v0 - 0.05, -20)
    b.seg("r4", "adults/adults_10.mp4", 16.0, 1.9, snap=True)
    b.ov("slam", b.start("r4"), b.end("r4"), text="المضمار غير", size=300, y=430, box=True, from_=1.8)
    b.fx("bank:swish_6", b.start("r4"), -15)
    # «بس جميل جداً إن الواحد ينوّع في الرياضة»
    b.seg("c3", C4, 43.82, 3.65, audio=dict(sp), zoom=[1.3, 1.36], zy=0.25)
    b.ov("sub", b.start("c3") + 0.03, b.at("c3", 45.9), text="بس جميل جداً إن الواحد")
    b.ov("name", b.start("c3") + 0.05, b.at("c3", 45.9), name="صادق الحجي", y=720, size=180)
    b.ov("big", b.at("c3", 45.95), b.end("c3") + 0.1, l1="", l2="ينوّع في الرياضة", hit=b.at("c3", 46.0), y=2400, s2=220)
    # reception: «قبل أن تجري في السباق، جهّز رقمك والتيشيرت، وتجري على طول»
    b.seg("rc", "root/reception.mov", 0.05, 5.43, audio={"speech": True, "gain_db": 1, "hp": 90})
    b.ov("sub", b.start("rc") + 0.05, b.at("rc", 1.98), text="قبل أن تجري في السباق،")
    b.ov("sub", b.at("rc", 2.0), b.end("rc"), text="جهّز رقمك والتيشيرت، وتجري على طول")
    e0 = b.t
    b.finale("z", "adults/adults_05.mp4", 2.5, 1.35, zoom=[1.0, 1.06])
    z0 = b.endscreen("adults/adults_05.mp4", l1="نوّع رياضتك", l2="جرّب المضمار")
    b.fx("bank:impact_4", z0 + 0.15, -14)
    b.music(5, music_offset(5), gain=-5, env=[[0, -1], [b.start("c1") - 0.2, -1], [b.start("c1"), -10], [b.start("r4"), -1],
                                             [b.start("c3"), -10], [b.start("rc"), -11], [e0, 0]])
    b.spec["drop"] = 0.0
    b.spec["prefer_entrance"] = 12.0   # start already at full energy for the hook
    return b


# ----------------------------------------------------------------- R6 -----
def r6():
    """«بكلام الصغار»: the kids sell it. 3 s rapid hook = question + the boy's punchline."""
    b = B("r6", "REX_06_بكلام_الصغار.mp4", "بكلام الصغار")
    B1, G2 = "comments/comments_01.mp4", "comments/comments_02.mp4"
    sp = lambda g=2: {"speech": True, "gain_db": g, "hp": 100}
    # HOOK: three 0.3 s flashes + «وتصير أقوى من الناس في العالم» on his face with jump-zooms
    b.seg("h1", "kids/kids_09.mp4", 2.0, 0.3)
    b.seg("h2", "kids/kids_11.mp4", 4.4, 0.3)
    b.seg("h3", "kids/kids_05.mp4", 1.0, 0.3)
    b.ov("slam", 0.0, b.end("h3") + 0.05, text="ليش تسجّل بطلك الصغير؟", size=170, y=1000, from_=1.3)
    b.seg("h4", B1, 23.12, 1.23, audio=sp(), zoom=[1.45, 1.5], zy=0.3)
    b.seg("h5", B1, 24.35, 1.30, audio=sp(), zoom=[1.8, 1.9], zy=0.28)
    b.ov("big", b.start("h4") + 0.05, b.end("h5"), l1="", l2="عشان تصير أقوى", hit=b.at("h5", 24.62),
         y=600, s1=170, s2=200)
    b.fx("riser", 0.0, -20, args={"len": 0.9, "top": 6000})
    b.fx("bank:pop_1", b.start("h4"), -16)
    hook_end = b.t
    # BODY — normal pace
    b.seg("a", B1, 1.62, 3.05, audio=sp(), zoom=[1.3, 1.36], zy=0.32)
    b.ov("tag", b.start("a") + 0.1, b.end("a") - 0.1, text="بكلامهم هم")
    b.ov("sub", b.start("a") + 0.05, b.end("a"), text="أنا أجي هنا عشان أسوّي رياضة")
    b.seg("g1", G2, 5.45, 1.55, audio=sp(3), zoom=[1.2, 1.24], zy=0.36)
    b.ov("sub", b.start("g1") + 0.03, b.end("g1"), text="والسباق كان مرة ممتع")
    b.seg("b2", B1, 11.12, 1.33, audio=sp(), zoom=[1.36, 1.4], zy=0.32)
    b.seg("b3", B1, 12.85, 2.10, audio=sp(), zoom=[1.5, 1.54], zy=0.3)
    b.ov("sub", b.start("b2") + 0.03, b.end("b3"), text="أنصح الجميع اللي ما جوا… يجون")
    b.seg("g2", G2, 9.70, 3.20, audio=sp(3), zoom=[1.3, 1.36], zy=0.36)
    b.ov("sub", b.start("g2") + 0.03, b.end("g2"), text="حتى لو ما تجيب من المراكز… عادي")
    b.seg("m", "crowd/crowd_05.mp4", 4.4, 1.5, audio={"src": G2, "a_in": 12.88, "speech": True, "gain_db": 3, "hp": 100})
    b.ov("big", b.start("m"), b.end("m") + 0.2, l1="تحصّل", l2="ميدالية", hit=b.start("m") + 0.55, y=2300, s1=150, s2=260)
    b.fx("bank:ding_3", b.start("m") + 0.55, -18)
    e0 = b.t
    b.finale("z", "kids/kids_10.mp4", 1.0, 1.35, zoom=[1.0, 1.06])
    z0 = b.endscreen("kids/kids_10.mp4", l1="الصغار جرّبوا", l2="دور بطلك", cta="سجّل بطلك الصغير")
    b.fx("bank:impact_3", z0 + 0.15, -14)
    b.spec["drop"] = 0.0
    b.spec["prefer_entrance"] = 19.5
    b.music(6, music_offset(6), gain=-4, env=[[0, 0], [hook_end - 0.1, 0], [hook_end + 0.2, -3], [e0, -3], [e0 + 0.3, 0]])
    return b


# ----------------------------------------------------------------- R7 -----
def r7():
    """صادق الحجي #313 — a marathon man in a 1600 m race. His own words carry the story."""
    b = B("r7", "REX_07_صادق_الحجي.mp4", "صادق الحجي")
    C4 = "comments/comments_04.mp4"
    sp = {"speech": True, "gain_db": 2, "hp": 90}
    IV = dict(zoom=[1.3, 1.35], zy=0.25)
    # HOOK (0-3.7): «بالنسبة لي ما هي المسافة اللي متعوّد عليها» -> flash of the 1st place
    b.seg("h1", "adults/adults_07.mp4", 0.85, 0.9, audio={"src": C4, "a_in": 28.5, **sp})
    b.ov("slam", 0.0, b.end("h1"), text="1600 متر", size=330, y=430, from_=2.2)
    b.seg("h2", C4, 29.4, 1.84, audio=dict(sp), zoom=[1.4, 1.45], zy=0.25)
    b.ov("sub", 0.03, b.end("h2"), text="بالنسبة لي ما هي المسافة اللي متعوّد عليها")
    b.seg("h3", "winners/winners_20.mp4", 0.95, 1.0, speed=0.5)
    b.ov("slam", b.start("h3"), b.end("h3"), text="وطلع الأول", size=300, y=2780, box=True, from_=1.9)
    b.fx("bank:swish_1", 0.0, -16)
    b.fx("boom", b.start("h3"), -12, args={"len": 1.3, "f0": 60})
    # WHO: the walk-out, «أغلب شي ألعب مسافات طويلة… ماراثون ونص ماراثون»
    b.seg("w1", "adults/adults_10.mp4", 0.0, 1.6, audio={"src": C4, "a_in": 31.24, **sp}, scale=1.35, cx=0.0)
    b.ov("name", b.start("w1") + 0.1, b.end("w1"), name="صادق الحجي", num="313", y=980, x=-20, size=170)
    b.seg("w2", "adults/adults_10.mp4", 18.2, 1.26, audio={"src": C4, "a_in": 31.24 + 1.6, **sp})
    b.seg("w3", C4, 34.10, 1.1, audio=dict(sp), **IV)
    b.ov("sub", b.start("w1") + 0.03, b.end("w2"), text="أغلب شي ألعب مسافات طويلة")
    b.ov("sub", b.start("w3"), b.end("w3"), text="ماراثون ونص ماراثون")
    # THE RACE, as he tells it
    b.seg("v1", C4, 6.4, 3.54, audio=dict(sp), **IV)
    b.ov("sub", b.start("v1") + 0.03, b.end("v1"), text="كانت فيه منافسة مع حسن")
    b.seg("v2", "adults/adults_10.mp4", 35.0, 1.36, audio={"src": C4, "a_in": 12.94, **sp})
    b.ov("sub", b.start("v2"), b.end("v2"), text="طلعنا بالبداية خفيف")
    b.seg("v3", C4, 17.9, 1.5, audio=dict(sp), **IV)
    b.seg("v4", "adults/adults_07.mp4", 0.2, 1.56, audio={"src": C4, "a_in": 19.4, **sp})
    b.ov("sub", b.start("v3"), b.end("v4"), text="بعدين تقريباً مع ال200 متر تجاوزته")
    b.ov("slam", b.at("v4", 0.9), b.end("v4"), text="تجاوزته", size=300, y=430, color="#B1D135", from_=2.0, out="zoom")
    b.fx("bank:swish_6", b.start("v4"), -16)
    b.seg("v5", C4, 21.2, 1.7, audio=dict(sp), **IV)
    b.ov("sub", b.start("v5"), b.end("v5"), text="بس ما شاء الله عليه ظل معاي")
    # THE PODIUM — the music opens up here
    pod = b.t
    b.seg("p1", "winners/winners_20.mp4", 0.0, 3.2, speed=0.5, zoom=[1.0, 1.08], zy=0.35)
    b.ov("big", pod + 0.2, b.end("p1"), l1="من الماراثون", l2="لمنصة المضمار", hit=pod + 1.0, y=2700)
    b.seg("p2", "winners/winners_25.mp4", 0.05, 1.9, speed=0.5, zoom=[1.0, 1.05], zy=0.3)
    b.fx("bank:impact_4", pod + 1.0, -16)
    # «بس جميل جداً إن الواحد ينوّع في الرياضة»
    b.seg("c", C4, 43.88, 4.2, audio=dict(sp), **IV)
    b.ov("sub", b.start("c") + 0.03, b.end("c"), text="بس جميل جداً إن الواحد ينوّع في الرياضة")
    e0 = b.t
    b.finale("z", "winners/winners_25.mp4", 2.4, 1.3, zoom=[1.0, 1.05])
    z0 = b.endscreen("winners/winners_25.mp4", l1="جرّب مسافة", l2="ما جرّبتها", cta="سجّل الحين")
    b.fx("bank:impact_2", z0 + 0.15, -14)
    # piano builds: soft under the talk, opens on the podium (track section at 33.9 s lands on `pod`)
    b.music(7, max(0.0, 33.9 - pod), gain=-3, env=[[0, -4], [b.start("w1"), -6], [pod - 0.6, -6], [pod, 0],
                                                  [b.start("c"), -5], [e0, 0]], fade_out=1.5)
    b.spec["drop"] = pod
    return b


# ----------------------------------------------------------------- R8 -----
def r8():
    """فريق التنظيم: everything that happens before you run — closes on the organizer talking to camera."""
    b = B("r8", "REX_08_فريق_التنظيم.mp4", "فريق التنظيم")
    # HOOK
    b.seg("h1", "root/hype.mp4", 2.75, 0.8, audio={"gain_db": 2})
    b.ov("slam", 0.0, b.end("h1"), text="قبل ما تركض", size=280, y=420, from_=2.0)
    b.seg("h2", "root/root_05.mp4", 0.3, 0.9, snap=True)
    b.ov("slam", b.start("h2"), b.end("h2"), text="فيه فريق", size=300, y=420)
    b.seg("h3", "root/judges.mp4", 6.2, 1.1, snap=True)
    b.ov("slam", b.start("h3"), b.end("h3"), text="اشتغل عشانك", size=260, y=420, box=True, from_=1.8)
    b.fx("bank:swish_1", 0.0, -15)
    b.fx("bank:hit_3", b.start("h2"), -15)
    b.fx("bank:hit_4", b.start("h3"), -14)
    drop = b.end("h3")
    # THE TEAM, one word per cut
    b.seg("m1", "root/judges.mp4", 3.0, 1.1, snap=True)
    b.ov("slam", b.start("m1"), b.end("m1"), text="توقيت", size=320, y=420)
    b.seg("m2", "kids/kids_13.mp4", 4.0, 1.0, snap=True)
    b.ov("slam", b.start("m2"), b.end("m2"), text="تنظيم", size=320, y=420)
    b.seg("m3", "root/root_01.mp4", 3.4, 1.0, snap=True)
    b.ov("slam", b.start("m3"), b.end("m3"), text="أجواء", size=320, y=420)
    b.seg("m4", "winners/winners_16.mp4", 1.0, 2.2, speed=0.5, zoom=[1.0, 1.06], zy=0.4)
    b.ov("slam", b.start("m4"), b.end("m4"), text="وتتويج", size=330, y=380, color="#B1D135", from_=2.0)
    b.fx("boom", drop, -10, args={"len": 1.3, "f0": 70})
    for n, k in zip(("m2", "m3"), ("hit_3", "hit_5")):
        b.fx("bank:" + k, b.start(n), -16)
    b.fx("bank:impact_4", b.start("m4"), -15)
    # CLOSE on her: «قبل أن تجري في السباق، جهّز رقمك والتيشيرت، وتجري على طول»
    b.seg("rc", "root/reception.mov", 0.05, 4.27, audio={"speech": True, "gain_db": 1, "hp": 90})
    b.ov("tag", b.start("rc") + 0.1, b.at("rc", 1.98), text="من فريق التنظيم")
    b.ov("sub", b.start("rc") + 0.05, b.at("rc", 1.98), text="قبل أن تجري في السباق")
    b.ov("sub", b.at("rc", 2.0), b.at("rc", 4.4), text="جهّز رقمك والتيشيرت وتجري على طول")
    # her last gesture, replayed slow; the end of her word «طول» carries over the cut
    b.finale("rs", "root/reception.mov", 3.55, 0.66, speed=0.5,
             audio={"src": "root/reception.mov", "a_in": 4.32, "gain_db": 1, "hp": 90, "env": [[0, 0], [0.25, 0], [0.55, -60]]})
    z0 = b.endscreen("root/reception.mov", l1="جهّز نفسك", l2="ونشوفك بالمضمار", cta="سجّل الحين")
    b.fx("bank:impact_2", z0 + 0.15, -14)
    b.music(8, music_offset(8), gain=-3, env=[[0, -2], [drop - 0.3, -2], [drop, 0], [b.start("rc"), -9],
                                             [b.end("rc"), -9], [b.end("rc") + 0.3, -2], [z0, 0]], fade_out=1.4)
    b.spec["drop"] = drop
    b.spec["prefer_entrance"] = 17.2
    return b


if __name__ == "__main__":
    which = sys.argv[1:] or ["r1", "r2", "r3", "r4", "r5", "r6", "r7", "r8"]
    for w in which:
        globals()[w]().write()
