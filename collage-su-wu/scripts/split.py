"""فك المشهد: الصورة المعتمدة + خلفيتها النظيفة (نفس الصورة بعد ما انشالت منها الأغراض اللي بتتحرك) ← قطع وخلفية نهائية
  python3 split.py <full.png> <plate.png> <outdir> [--keep-edge] [--vision <dir فيه inst_*.png>] [--min 900] [--thr 14]
  --keep-edge: الغرض اللي يلمس حافة الصورة (يد داخلة من الطرف) يصير قطعة لو فرقه قوي ومصمت (بدونه ينتجاهل)
  --align best: يقارن بالتحاذي وبدونه وياخذ الأقل فرق
  --vision (ماك بس واختياري): أقنعة instcut لكل غرض عشان الحافة تطلع أنظف
  --clip-vision N: قناع الغرض ينقص على مكان الفرق موسّع N بكسل

1 الخلفية تتطابق مع الصورة (نفس المقاس ثم ECC) لأن أداة التعديل ممكن تزحزح الصورة شوي
2 الفرق بينهم (ΔE بـLab) = الأماكن اللي انشالت ← كل جزيرة منفصلة قطعة
3 القطعة تنقص من الصورة الأصلية بس (مو من التعديل)
4 الخلفية النهائية = الأصل برا القطع والخلفية النظيفة جوّا مكان القطع (بحافة ناعمة)
   فالقطع وهي بمكانها + الخلفية = الصورة المعتمدة نفسها
يطبع تقرير بالمربع والمساحة لكل قطعة ويكتب split.json
"""
import sys, os, json, glob, argparse
import numpy as np, cv2


def lab(im):
    return cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32)


def align(full, plate):
    h, w = full.shape[:2]
    if plate.shape[:2] != (h, w):
        plate = cv2.resize(plate, (w, h), interpolation=cv2.INTER_LANCZOS4)
    g1 = cv2.cvtColor(full, cv2.COLOR_BGR2GRAY).astype(np.float32)
    g2 = cv2.cvtColor(plate, cv2.COLOR_BGR2GRAY).astype(np.float32)
    s = 0.25
    a1, a2 = cv2.resize(g1, None, fx=s, fy=s), cv2.resize(g2, None, fx=s, fy=s)
    M = np.eye(2, 3, dtype=np.float32)
    try:
        _, M = cv2.findTransformECC(a1, a2, M, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-5), None, 5)
        M[:, 2] /= s
    except cv2.error:
        M = np.eye(2, 3, dtype=np.float32)
    warped = cv2.warpAffine(plate, M, (w, h), flags=cv2.INTER_LANCZOS4 + cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
    return warped, M


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('full'); ap.add_argument('plate'); ap.add_argument('out')
    ap.add_argument('--vision'); ap.add_argument('--min', type=int, default=900); ap.add_argument('--thr', type=float, default=14)
    ap.add_argument('--grow', type=int, default=14); ap.add_argument('--solid', type=float, default=0.45); ap.add_argument('--de', type=float, default=20)
    ap.add_argument('--core', type=float, default=90); ap.add_argument('--expand', type=int, default=2)
    ap.add_argument('--tone', type=float, default=64)
    ap.add_argument('--clip-vision', type=int, default=0)
    ap.add_argument('--align', default='ecc', choices=['ecc', 'none', 'best'])
    ap.add_argument('--keep-edge', action='store_true')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    full = cv2.imread(a.full); plate0 = cv2.imread(a.plate)
    h, w = full.shape[:2]
    if a.align == 'ecc':
        plate, M = align(full, plate0)
    else:  # none بلا تحاذي و best ياخذ الأقل فرق (ECC يغلط لما الخلفية سادة والمشال كبير)
        p0 = plate0 if plate0.shape[:2] == (h, w) else cv2.resize(plate0, (w, h), interpolation=cv2.INTER_LANCZOS4)
        plate, M = p0, np.eye(2, 3, dtype=np.float32)
        if a.align == 'best':
            pe, Me = align(full, plate0)
            med = lambda q: float(np.median(np.linalg.norm(cv2.GaussianBlur(lab(full), (0, 0), 1.2) - cv2.GaussianBlur(lab(q), (0, 0), 1.2), axis=2)))
            if med(pe) < med(p0): plate, M = pe, Me

    d = np.linalg.norm(cv2.GaussianBlur(lab(full), (0, 0), 1.2) - cv2.GaussianBlur(lab(plate), (0, 0), 1.2), axis=2)
    m = (d > a.thr).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))

    vis = []
    if a.vision:
        for f in sorted(glob.glob(os.path.join(a.vision, 'inst_*.png'))):
            al = cv2.imread(f, cv2.IMREAD_UNCHANGED)[..., 3]
            if al.shape != (h, w): al = cv2.resize(al, (w, h))
            vis.append(al)
    if a.clip_vision > 0 and vis:
        keep = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * a.clip_vision + 1, 2 * a.clip_vision + 1)))
        out = []
        for al in vis:  # ونقط الفرق الصغيرة اللي جات من تزحزح التعديل على الغرض تنشال (أصغر من --min)
            al = (al.astype(np.float32) * keep).astype(np.uint8)
            n_, lb, st, _ = cv2.connectedComponentsWithStats((al > 128).astype(np.uint8), 8)
            big = np.isin(lb, [i for i in range(1, n_) if st[i, cv2.CC_STAT_AREA] >= a.min]).astype(np.uint8)
            out.append((al.astype(np.float32) * cv2.dilate(big, np.ones((7, 7), np.uint8))).astype(np.uint8))
        vis = out

    pieces, union = [], np.zeros((h, w), np.uint8)

    def save(alpha, src, extra=None):
        alpha = np.clip(alpha, 0, 255).astype(np.uint8); alpha[alpha < 12] = 0
        ys, xs = np.where(alpha > 12)
        if not len(xs): return
        name = f"piece_{len(pieces) + 1:02d}.png"
        cv2.imwrite(os.path.join(a.out, name), np.dstack([full, alpha]))
        np.maximum(union, (alpha > 0).astype(np.uint8), out=union)
        r = {'file': name, 'box': [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1], 'area_pct': round(float((alpha > 128).mean() * 100), 2), 'edge': src}
        if extra: r.update(extra)
        pieces.append(r)

    # حافة القناع ناعمة أعرض من حافة الغرض الحقيقية: بكسل الحافة يطلع نص شفاف وتحته الخلفية النظيفة فيبهت الطرف
    # فالقطعة تاخذ حافتها كاملة (اللي فوق core تتوسع expand بكسل) وكذا القطع بمكانها = الصورة المعتمدة
    def harden(al):
        core = (al > a.core).astype(np.uint8)
        if a.expand > 0:
            core = cv2.dilate(core, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * a.expand + 1, 2 * a.expand + 1)))
        return np.maximum(al.astype(np.float32), cv2.GaussianBlur(core.astype(np.float32) * 255, (0, 0), 0.7))

    # 1 الأغراض من أقنعة Vision لو موجودة (حافتها أنظف) وتنشال من الفرق
    # القناع الواحد ممكن يكون جزرتين منفصلتين: كل جزرة كبيرة قطعة لحالها عشان تتحرك لحالها
    for al in vis:
        core = (al > 128).astype(np.uint8)
        n, lab_, st, _ = cv2.connectedComponentsWithStats(core, 8)
        big = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= a.min]
        if len(big) <= 1:
            if core.sum() >= a.min: save(harden(al), 'vision')
            continue
        for i in big:
            near = cv2.dilate((lab_ == i).astype(np.uint8), np.ones((9, 9), np.uint8))
            save(harden(al * near), 'vision')
    m2 = m.copy()
    if union.any():
        m2[cv2.dilate(union, np.ones((31, 31), np.uint8)) > 0] = 0
    # 2 الباقي من الفرق: جزيرة مصمتة وفرقها قوي (حواف الورق اللي تزحزحت رفيعة وفرقها خفيف) وما تلمس حافة الصورة إلا مع --keep-edge
    n, lab_, st, _ = cv2.connectedComponentsWithStats(m2, 8)
    for i in range(1, n):
        x, y, bw, bh, area = st[i]
        if area < a.min: continue
        cm = (lab_ == i).astype(np.uint8)
        hull = cv2.convexHull(cv2.findNonZero(cm)); sol = area / max(cv2.contourArea(hull), 1)
        de = float(d[cm > 0].mean())
        edge = x <= 2 or y <= 2 or x + bw >= w - 2 or y + bh >= h - 2
        keep = (a.keep_edge or not edge) and sol >= a.solid and de >= a.de
        print(f"  island {i}: box {[int(x), int(y), int(x + bw), int(y + bh)]} area {area} solid {sol:.2f} dE {de:.1f} edge {edge} -> {'piece' if keep else 'skip'}", file=sys.stderr)
        if not keep: continue
        # تعبئة الثقوب جوّا القطعة: الحد بكسل زيادة عشان القطعة اللي تلمس الزاوية ما تعبّي الصورة كلها
        inv = np.pad((1 - cm).astype(np.uint8), 1, constant_values=1); ff = np.zeros((h + 4, w + 4), np.uint8); cv2.floodFill(inv, ff, (0, 0), 0)
        cm = np.maximum(cm, inv[1:-1, 1:-1])
        save(cv2.GaussianBlur(cm.astype(np.float32) * 255, (0, 0), 1.0), 'diff', {'solid': round(sol, 2), 'dE': round(de, 1)})

    grow = cv2.dilate(union, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * a.grow + 1, 2 * a.grow + 1)))
    # أداة التعديل ترجّع الخلفية أفتح أو أغمق شوي من الأصل: لو انحطت كذا يبان شبح فاتح بشكل القطعة لما تتحرك من مكانها
    # فاللون العام (بلا الملمس) ينسحب للأصل: الفرق بينهم برا القطع يتنعّم وينمد لجوّا مكان القطع
    if a.tone > 0:
        valid = ((grow == 0) & (m == 0)).astype(np.float32); ds = 8
        small = lambda x: cv2.resize(x, (w // ds, h // ds), interpolation=cv2.INTER_AREA)
        num = cv2.GaussianBlur(small((full.astype(np.float32) - plate.astype(np.float32)) * valid[..., None]), (0, 0), a.tone / ds)
        den = cv2.GaussianBlur(small(valid), (0, 0), a.tone / ds)[..., None]
        corr = cv2.resize(num / np.maximum(den, 1e-6), (w, h), interpolation=cv2.INTER_CUBIC)
        plate = np.clip(plate.astype(np.float32) + corr, 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(a.out, 'plate_clean.png'), plate)  # الخلفية النظيفة كاملة بعد التحاذي واللون (للظلال)
    wgt = cv2.GaussianBlur(grow.astype(np.float32), (0, 0), a.grow / 2.5)[..., None]
    final = (plate.astype(np.float32) * wgt + full.astype(np.float32) * (1 - wgt)).astype(np.uint8)
    cv2.imwrite(os.path.join(a.out, 'plate_final.png'), final)
    cv2.imwrite(os.path.join(a.out, 'diff_mask.png'), m * 255)
    outside = grow == 0
    if not outside.any(): outside = np.ones_like(outside, bool)
    rep = {'size': [w, h], 'affine': np.round(M, 4).tolist(), 'diff_outside_mean': round(float(d[outside].mean()), 2),
           'diff_outside_p95': round(float(np.percentile(d[outside], 95)), 2), 'pieces': pieces}
    json.dump(rep, open(os.path.join(a.out, 'split.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
