"""فحص الأخضر: كل قطعة على أخضر صافي بمربعها مع عدّ الثقوب الشفافة جوّاها
  python3 greencheck.py <out.jpg> <piece.png>... [--scale 2]
القطعة RGBA بمقاس الصورة كاملة والثقب = مكان شفاف محاط بالقطعة من كل جهة (مو الفراغ اللي برا حدودها)
يطبع لكل قطعة: المربع ونسبتها من الصورة ومساحة الثقوب ٪ وعددها
"""
import sys, json
import numpy as np, cv2
from PIL import Image, ImageDraw

def holes(alpha, min_px):
    m = (alpha > 128).astype(np.uint8)
    inv = (1 - m).astype(np.uint8)
    h, w = m.shape
    ff = inv.copy()
    mask = np.zeros((h + 2, w + 2), np.uint8)
    for x, y in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        if ff[y, x]:
            cv2.floodFill(ff, mask, (x, y), 2)
    # كل بكسل شفاف ما وصله التعبئة من الأطراف = ثقب
    border = np.zeros_like(inv)
    border[0, :] = border[-1, :] = 1; border[:, 0] = border[:, -1] = 1
    n, lab, st, _ = cv2.connectedComponentsWithStats(inv, 8)
    outside = set(np.unique(lab[border.astype(bool) & (inv > 0)]))
    hole_px, count = 0, 0
    for i in range(1, n):
        if i in outside: continue
        a = st[i, cv2.CC_STAT_AREA]
        if a >= min_px: hole_px += a; count += 1
    return hole_px, count, int(m.sum())

def bbox(alpha):
    ys, xs = np.where(alpha > 12)
    if not len(xs): return None
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]

def main():
    args = sys.argv[1:]; scale = 1.0
    if '--scale' in args:
        i = args.index('--scale'); scale = float(args[i + 1]); del args[i:i + 2]
    out, files = args[0], args[1:]
    import os; os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    tiles, report = [], []
    for f in files:
        im = Image.open(f).convert('RGBA'); a = np.asarray(im)[..., 3]
        b = bbox(a)
        if b is None: report.append({'file': f, 'empty': True}); continue
        hp, hc, area = holes(a, 60)
        r = {'file': f.split('/')[-1], 'box': b, 'area_pct': round(area / a.size * 100, 2), 'holes_pct': round(hp / max(area, 1) * 100, 2), 'holes': hc}
        report.append(r)
        crop = im.crop(b)
        if scale != 1: crop = crop.resize((int(crop.width * scale), int(crop.height * scale)), Image.LANCZOS)
        bg = Image.new('RGBA', crop.size, (0, 255, 0, 255)); bg.alpha_composite(crop)
        tiles.append((bg.convert('RGB'), r))
    if tiles:
        H = 520
        row = [t.resize((max(1, int(t.width * H / t.height)), H)) for t, _ in tiles]
        W = sum(t.width for t in row) + 20 * (len(row) + 1)
        sheet = Image.new('RGB', (W, H + 70), (20, 20, 20)); d = ImageDraw.Draw(sheet); x = 20
        for t, (_, r) in zip(row, tiles):
            sheet.paste(t, (x, 10)); d.text((x, H + 18), f"{r['file']}  {r['area_pct']}%  holes {r['holes_pct']}% ({r['holes']})", fill=(230, 230, 230)); x += t.width + 20
        sheet.save(out, quality=92)
    print(json.dumps(report, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
