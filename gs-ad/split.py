# split approved images into pieces (premultiplied-ready RGBA, 2x) + shadow layers + edge checks
import cv2,numpy as np,sys
from scipy import ndimage as ni
W,H=941,1672
def full(n):
    if n[0] in 'pvfwb': return cv2.imread(f'al/{n}.png')
    return cv2.resize(cv2.imread(f'src/{n}.png'),(W*2,H*2),interpolation=cv2.INTER_LANCZOS4)
def small(n):
    im=cv2.imread(f'al/{n}.png') if n[0] in 'pvfwb' else cv2.imread(f'src/{n}.png')
    return cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA)
def lab(im,s=.8): return cv2.cvtColor(cv2.GaussianBlur(im.astype(np.float32)/255,(0,0),s),cv2.COLOR_BGR2Lab)
def diff(a,b): return np.sqrt((((lab(a)-lab(b))*[.8,1.5,1.5])**2).sum(2))
def poly(*p):
    m=np.zeros((H,W),np.uint8); cv2.fillPoly(m,[np.int32(p)],1); return m
def biggest(m,k=1):
    n,l,s,_=cv2.connectedComponentsWithStats(m.astype(np.uint8)); o=np.argsort(-s[1:,4])[:k]+1
    return np.isin(l,o).astype(np.uint8)
def K(r): return cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1))
def make(a,b,roi,thr=9,close=5,opn=1,holes=True,gc=None,keepholes=None):
    A,B=small(a),small(b); m=((diff(A,B)>thr)&(roi>0)).astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,K(close)); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,K(opn)); m=biggest(m)
    if holes: m=ni.binary_fill_holes(np.pad(m,1)[1:-1,1:-1]).astype(np.uint8)
    if gc is not None: m=grab(A,m,gc,roi)
    return m
def grab(A,m,band,roi):
    t=np.full((H,W),cv2.GC_BGD,np.uint8); t[cv2.dilate(m,K(band))>0]=cv2.GC_PR_BGD; t[m>0]=cv2.GC_PR_FGD; t[cv2.erode(m,K(band*2),borderValue=1)>0]=cv2.GC_FGD; t[roi==0]=cv2.GC_BGD
    cv2.grabCut(A,t,None,np.zeros((1,65)),np.zeros((1,65)),4,cv2.GC_INIT_WITH_MASK)
    r=((t==1)|(t==3)).astype(np.uint8); return ni.binary_fill_holes(biggest(cv2.morphologyEx(r,cv2.MORPH_OPEN,K(2)))).astype(np.uint8)
def soft(m,shrink=.35,s=1.1):
    # smooth 2x alpha, slightly pulled in; image-border sides stay solid
    p=np.pad(m.astype(np.float32),8,mode='edge'); p=cv2.resize(p,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC); p=cv2.GaussianBlur(p,(0,0),s*1.6)
    return np.clip((p-.5-shrink*.25)*2.6+.5,0,1)[16:-16,16:-16]
def save(name,img2,al):
    cv2.imwrite(f'pc/{name}.png',np.dstack([img2,(al*255+.5).astype(np.uint8)]),[cv2.IMWRITE_PNG_COMPRESSION,1])
def shadow(name,a,b,m,zone,ext=9,blur=2):
    A=cv2.cvtColor(small(a),6).astype(np.float32)+4;B=cv2.cvtColor(small(b),6).astype(np.float32)+4
    r=np.clip(1-cv2.GaussianBlur(A,(0,0),1.2)/cv2.GaussianBlur(B,(0,0),1.2),0,.85); r[r<.05]=0
    z=cv2.GaussianBlur(zone.astype(np.float32),(0,0),5); hole=cv2.dilate(m,K(ext)); r8=(r*255).astype(np.uint8); r8[zone==0]=0
    r8=cv2.inpaint(cv2.resize(r8,(W//2,H//2)),cv2.resize(((hole>0)&(cv2.dilate(zone,K(3))>0)).astype(np.uint8),(W//2,H//2),interpolation=0),5,cv2.INPAINT_TELEA)
    full_=cv2.resize(r8,(W,H)).astype(np.float32)/255; r=np.where(hole>0,full_,r)*z
    cv2.imwrite(f'pc/{name}.png',(cv2.resize(cv2.GaussianBlur(r,(0,0),blur),(W*2,H*2))*255).astype(np.uint8))
def green(name):
    p=cv2.imread(f'pc/{name}.png',-1).astype(np.float32); a=p[:,:,3:]/255
    return p[:,:,:3]*a+np.array([0,255,0.])*(1-a)
if __name__=='__main__':
    ALL=np.ones((H,W),np.uint8); M={}
    # 02 cart
    ground=poly((0,1130),(941,1130),(941,1510),(0,1510))
    m=make('02','f02',ALL,thr=8,close=3); 
    A=small('02');B=small('f02')
    # remove cast shadow: below wheel/feet line = darker-only, same hue. use w/ seed poly
    body=poly((0,560),(941,560),(941,1020),(930,1390),(800,1390),(690,1372),(600,1372),(470,1350),(430,1300),(360,1330),(250,1340),(180,1385),(60,1375),(0,1300))
    M['cart']=m&body
    M['cartwheel']=None
    np.save('work/m_cart0.npy',m)
    M['ribbon']=make('04','p04',ALL,thr=10,close=2)
    M['box']=make('04','x424',ALL,thr=14,close=4)
    M['man']=make('03','p03a',poly((260,160),(941,160),(941,1520),(260,1520)),thr=8,close=4)
    M['man2']=make('v03','p03a',poly((260,160),(941,160),(941,1520),(260,1520)),thr=8,close=4)
    M['truck']=make('p03a','p03b',ALL,thr=8,close=4)
    M['suv']=make('06','f06',ALL,thr=8,close=4)
    M['boy']=make('01','p01',ALL,thr=8,close=6)
    M['hand1']=make('01','v01',ALL,thr=8,close=3)
    M['dad']=make('05','p05',ALL,thr=8,close=6)
    M['hand5']=make('05','v05',ALL,thr=8,close=3)
    M['thumb']=make('07','p07',poly((0,540),(400,540),(400,960),(0,960)),thr=8,close=3)
    M['thread']=make('07','p07',poly((600,60),(941,60),(941,420),(600,420)),thr=9,close=1,opn=0,holes=False)
    M['wheel8']=make('08','p08',ALL,thr=8,close=3,holes=True)
    M['two']=make('09','p09',ALL,thr=8,close=6)
    M['parcel']=make('10','p10',ALL,thr=9,close=4)
    M['card']=make('11','p11a',ALL,thr=9,close=3)
    M['son']=make('p11a','p11b',ALL,thr=8,close=6)
    M['phone']=make('12','p12',ALL,thr=10,close=4)
    srcs=dict(cart='02',ribbon='04',box='04',man='03',man2='v03',truck='p03a',suv='06',boy='01',hand1='01',dad='05',hand5='05',thumb='07',thread='07',wheel8='08',two='09',parcel='10',card='11',son='p11a',phone='12')
    np.savez_compressed('work/m0.npz',**{k:v for k,v in M.items() if v is not None})
    T=[]
    for k,s in srcs.items():
        v=small(s).copy(); v[M[k]==0]=(0,255,0); T.append(cv2.resize(v,(300,533),interpolation=3)); cv2.putText(T[-1],k,(6,24),0,.7,(0,0,255),2)
    while len(T)%7: T.append(T[0]*0)
    for i in range(0,len(T),7): cv2.imwrite(f'chk/m{i//7}.jpg',np.hstack(T[i:i+7]))
