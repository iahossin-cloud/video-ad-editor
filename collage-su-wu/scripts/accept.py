"""اختبار القبول: الخلفية النهائية + القطع وهي بمكانها لازم = الصورة المعتمدة
  python3 accept.py <full.png> <pieces_dir> [heat.jpg]
يطبع عدد البكسلات اللي فرقها فوق 20 (ΔE) ووين هي: حافة نص شفافة ولا برا القطع وكم بعدها
"""
import sys, glob, cv2, numpy as np
full = cv2.imread(sys.argv[1]).astype(np.float32); d0 = sys.argv[2]
comp = cv2.imread(f'{d0}/plate_final.png').astype(np.float32); A = np.zeros(full.shape[:2], np.float32)
for f in sorted(glob.glob(f'{d0}/piece_*.png')):
    p = cv2.imread(f, cv2.IMREAD_UNCHANGED).astype(np.float32); a = p[..., 3:] / 255
    comp = p[..., :3] * a + comp * (1 - a); A = np.maximum(A, a[..., 0])
lab = lambda x: cv2.cvtColor(np.clip(x, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
d = np.linalg.norm(lab(comp) - lab(full), axis=2); bad = d > 20
dist = cv2.distanceTransform((A == 0).astype(np.uint8), cv2.DIST_L2, 3); out = A == 0
print(f"bad {int(bad.sum())}  mean {d.mean():.2f}  p99 {np.percentile(d, 99):.1f}  partial {int((bad & (A > 0) & (A < .999)).sum())}  "
      + "  ".join(f"out{lo}-{hi} {int((bad & out & (dist > lo) & (dist <= hi)).sum())}" for lo, hi in [(0, 5), (5, 20), (20, 1e9)]))
if len(sys.argv) > 3:
    vis = (full * 0.35).astype(np.uint8); vis[bad] = (0, 0, 255); cv2.imwrite(sys.argv[3], cv2.resize(vis, None, fx=.5, fy=.5))
