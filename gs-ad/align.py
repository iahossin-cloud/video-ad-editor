# align each generated plate to its source, report outside-diff, build sheets
import cv2,numpy as np,glob,os,sys
from concurrent.futures import ThreadPoolExecutor
os.makedirs('al',exist_ok=True)
S=2 # working scale: 1882x3344
def go(f):
    n=os.path.basename(f)[:-4]; o=cv2.imread(f'src/{n[1:3]}.png'); g0=cv2.imread(f)
    H,W=o.shape[:2]; g=cv2.resize(g0,(W,H),interpolation=cv2.INTER_AREA)
    sift=cv2.SIFT_create(6000); a=cv2.cvtColor(o,6); b=cv2.cvtColor(g,6)
    k1,d1=sift.detectAndCompute(a,None);k2,d2=sift.detectAndCompute(b,None)
    m=[x for x,y in cv2.BFMatcher().knnMatch(d2,d1,k=2) if x.distance<.75*y.distance]
    P=np.float32([k2[x.queryIdx].pt for x in m]);Q=np.float32([k1[x.trainIdx].pt for x in m])
    A,inl=cv2.estimateAffine2D(P,Q,ransacReprojThreshold=1.5,maxIters=5000)
    sc=np.array([[W*S/g0.shape[1],0,0],[0,H*S/g0.shape[0],0]],np.float64)
    A2=A.copy();A2[:,2]*=S
    M=np.vstack([A2,[0,0,1]])@np.vstack([sc,[0,0,1]])
    w=cv2.warpAffine(g0,M[:2],(W*S,H*S),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE)
    cv2.imwrite(f'al/{n}.png',w)
    d=np.abs(cv2.resize(w,(W,H),interpolation=cv2.INTER_AREA).astype(int)-o).max(2)
    return n,len(m),int(inl.sum()),np.round(A,3).tolist(),'med',np.median(d),'p60',np.percentile(d,60)
if __name__=='__main__':
    for r in ThreadPoolExecutor(4).map(go,sorted(glob.glob('gen/*.png'))): print(*r)
    ns=sorted(os.path.basename(x)[:-4] for x in glob.glob('gen/*.png'))
    for i in range(0,18,6):
        cv2.imwrite(f'work/pl{i//6}.jpg',np.hstack([cv2.resize(cv2.imread(f'al/{n}.png'),(400,711),interpolation=3) for n in ns[i:i+6]]))
    print(ns)
