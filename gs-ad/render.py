# paper-collage ad renderer: pure function of time -> frame
import cv2,numpy as np,sys,os,subprocess,functools
cv2.setNumThreads(1)
OW,OH,FPS,DUR=1080,1920,24,35.6; NF=int(round(DUR*FPS)); B=OH/1672
W,H=941,1672
f32=np.float32
# ---------- helpers
def cl(x,a=0.,b=1.): return max(a,min(b,x))
def pr(t,a,b): return cl((t-a)/(b-a))
def ss(x): return x*x*(3-2*x)
def eo(x,p=3): return 1-(1-x)**p
def ei(x,p=2.5): return x**p
def eio(x,p=3): return .5*(2*x)**p if x<.5 else 1-.5*(2-2*x)**p
def back(x,s=1.4): x-=1; return x*x*((s+1)*x+s)+1
def lerp(a,b,x): return a+(b-a)*x
def tw(t): return int(t*FPS/2+1e-6)*2/FPS            # pieces move on twos
def jit(t,seed,a=1.): 
    r=np.random.RandomState(int(t*FPS/2+1e-6)*7+seed*131); return (r.rand()*2-1)*a
def Tr(x,y): return np.array([[1,0,x],[0,1,y],[0,0,1.]])
def Sc(a,b=None): return np.diag([a,a if b is None else b,1.])
def Ro(d): c,s=np.cos(np.radians(d)),np.sin(np.radians(d)); return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
def at(px,py,dx=0,dy=0,s=1,r=0,sx=1,sy=1): return Tr(px+dx,py+dy)@Ro(r)@Sc(s*sx,s*sy)@Tr(-px,-py)
def cam(cx,cy,z,r=0,clamp=True):
    if clamp:
        hx=OW/2/(z*B);hy=OH/2/(z*B); cx=cl(cx,hx,W-hx) if hx<W/2 else W/2; cy=cl(cy,hy,H-hy) if hy<H/2 else H/2
    return Tr(OW/2,OH/2)@Ro(r)@Sc(z*B)@Tr(-cx,-cy)
@functools.lru_cache(None)
def plate(n,blur=0.):
    im=cv2.imread(f'al/{n}.png') if n[0] in 'pvfwb' else cv2.resize(cv2.imread(f'src/{n}.png'),(W*2,H*2),interpolation=cv2.INTER_LANCZOS4)
    return cv2.GaussianBlur(im,(0,0),blur) if blur else im
class L: pass
@functools.lru_cache(None)
def piece(n,mask=None):
    p=cv2.imread(f'pc/{n}.png',-1); return mk(p)
def mk(p):
    ys,xs=np.where(p[...,3]>3); o=L(); o.x,o.y=max(xs.min()-4,0),max(ys.min()-4,0); q=p[o.y:ys.max()+5,o.x:xs.max()+5].astype(f32); q[...,:3]*=q[...,3:]/255
    o.im=np.clip(q+.5,0,255).astype(np.uint8); a=cv2.resize(q[...,3],None,fx=.25,fy=.25,interpolation=3); a=np.pad(a,24); o.sh=cv2.GaussianBlur(a,(0,0),6)/255; return o
def bg(n,M,blur=0.): 
    return cv2.warpAffine(plate(n,blur),(M@Sc(.5))[:2],(OW,OH),flags=1,borderMode=cv2.BORDER_REPLICATE).astype(f32)
def roi(M,w,h):
    c=(M@np.array([[0,w,0,w],[0,0,h,h],[1,1,1,1.]]))[:2]; x0,y0=np.floor(c.min(1)).astype(int)-1; x1,y1=np.ceil(c.max(1)).astype(int)+2
    return max(x0,0),max(y0,0),min(x1,OW),min(y1,OH)
def put(C,o,M,al=1.,sh=0.,off=(9,13),tint=None):
    if sh>0:
        N=Tr(*[v*1.0 for v in off])@M@Sc(.5)@Tr(o.x,o.y)@Sc(4)@Tr(-24,-24); h,w=o.sh.shape; x0,y0,x1,y1=roi(N,w,h)
        if x1>x0 and y1>y0:
            a=cv2.warpAffine(o.sh,(Tr(-x0,-y0)@N)[:2],(x1-x0,y1-y0),flags=1); C[y0:y1,x0:x1]*=(1-a*sh*al)[...,None]
    N=M@Sc(.5)@Tr(o.x,o.y); h,w=o.im.shape[:2]; x0,y0,x1,y1=roi(N,w,h)
    if x1<=x0 or y1<=y0: return C
    q=cv2.warpAffine(o.im,(Tr(-x0,-y0)@N)[:2],(x1-x0,y1-y0),flags=1).astype(f32)
    if tint is not None: q[...,:3]*=tint
    if al<1: q*=al
    s=C[y0:y1,x0:x1]; s*=1-q[...,3:]/255; s+=q[...,:3]; return C
@functools.lru_cache(None)
def shd(n): return cv2.imread(f'pc/{n}.png',0)
def gshadow(C,n,M,k=1.):
    a=cv2.warpAffine(shd(n),(M@Sc(.5))[:2],(OW,OH),flags=1,borderMode=1).astype(f32)/255*k; C*=(1-a)[...,None]; return C
@functools.lru_cache(None)
def nz(seed,n=4096,sc=1.):
    r=np.random.RandomState(seed); x=np.arange(n)*1.; o=np.zeros(n)
    for step,am in((420,34),(150,15),(52,6.5),(17,3.2),(6,1.7),(2.5,.9)): k=np.arange(0,n+step,step); o+=np.interp(x,k,(r.rand(len(k))*2-1))*am
    return (o*sc).astype(f32)
YY,XX=np.mgrid[:OH,:OW].astype(f32)
_t=np.random.RandomState(5).rand(OH//2,OW//2).astype(f32); FIB=cv2.resize(cv2.GaussianBlur(_t,(0,0),1.1),(OW,OH)); FIB=(FIB-FIB.mean())/FIB.std()
CREAM=np.array([214,231,242],f32)
def torn(A,Bm,ang,pos,seed=1,w=13,amp=1.,shade=.55):
    """B replaces A where n·p < pos ; torn fibre lip on B's edge"""
    c,s=np.cos(np.radians(ang)),np.sin(np.radians(ang)); u=(XX-OW/2)*c+(YY-OH/2)*s; v=(-(XX-OW/2)*s+(YY-OH/2)*c+2048).astype(np.int32)
    n1=nz(seed)[v]*amp; n2=nz(seed+50)[v]; d=u-pos-n1; lip=w+np.abs(n2)*.35
    a=np.clip(.5-d,0,1)[...,None]; f=np.clip(.5-(d-lip),0,1)[...,None]; sh=np.clip(1-(d-lip)/46,0,1)**2*shade
    lipc=CREAM*(1+.045*FIB[...,None])*(.86+.14*np.clip(1-d/lip,0,1))[...,None]
    base=A*(1-sh)[...,None]; return (base*(1-f)+lipc*f)*(1-a)+Bm*a
def dissolve(A,Bm,x): return A*(1-x)+Bm*x
def zoomblur(I,k,c=(OW/2,OH/2),n=6):
    if k<=.002: return I
    o=I.copy(); u=np.clip(I,0,255).astype(np.uint8)
    for i in range(1,n): z=1+k*i/(n-1); o+=cv2.warpAffine(u,(Tr(*c)@Sc(z)@Tr(-c[0],-c[1]))[:2],(OW,OH),flags=1,borderMode=1)
    return o/n
def spline(P,n=400):
    P=np.array(P,float); d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; from scipy.interpolate import PchipInterpolator as I
    t=np.linspace(0,d[-1],n); return np.c_[I(d,P[:,0])(t),I(d,P[:,1])(t)]
def thread(C,P,M,a,b,wd=5.,sh=.4,twist=True):
    """orange sewing thread along P (scene coords) from fraction a to b"""
    n=len(P); i0,i1=int(cl(a)*(n-1)),int(cl(b)*(n-1))
    if i1-i0<2: return C
    q=(M@np.c_[P[i0:i1+1],np.ones(i1-i0+1)].T)[:2].T; x0,y0=np.floor(q.min(0)).astype(int)-30; x1,y1=np.ceil(q.max(0)).astype(int)+30
    x0,y0,x1,y1=max(x0,0),max(y0,0),min(x1,OW),min(y1,OH)
    if x1<=x0 or y1<=y0: return C
    k=np.int32(np.round((q-[x0,y0])*16)); m=np.zeros((y1-y0,x1-x0),np.uint8); cv2.polylines(m,[k],False,255,max(1,int(round(wd))),cv2.LINE_AA,4)
    s=C[y0:y1,x0:x1]
    if sh: z=cv2.warpAffine(cv2.GaussianBlur(m,(0,0),4),np.float32([[1,0,5],[0,1,9]]),(x1-x0,y1-y0)).astype(f32)/255; s*=(1-z*sh)[...,None]
    e=cv2.GaussianBlur(m,(0,0),1.1).astype(f32); g=(np.roll(e,(2,2),(0,1))-np.roll(e,(-2,-2),(0,1)))/255
    ph=.5+.5*np.sin((XX[y0:y1,x0:x1]*.9+YY[y0:y1,x0:x1]*.55)*.62) if twist else .5
    col=np.array([12,112,240],f32)*(.82+.20*ph[...,None] if twist else 1)-g[...,None]*38; al=(m.astype(f32)/255)[...,None]; s*=1-al; s+=col*al; return C
# ---------- atmosphere
_g=[np.random.RandomState(100+i).randn(OH//2+40,OW//2+40).astype(f32) for i in range(6)]
VIG=1-.26*np.clip((np.hypot((XX-OW/2)/OW*1.25,(YY-OH/2)/OH*1.12)-.34)/.5,0,1)**1.6
_r=np.random.RandomState(9); DU=[(_r.rand(),_r.rand(),_r.rand()*.5+.5,_r.rand()*6.28,_r.rand()) for _ in range(46)]
def beams(t,warm,k):
    u=(XX*.80+YY*.60)/OW; q=XX*.60-YY*.80; f=np.exp(-((XX/OW)*1.15+(YY/OH)*1.05)*1.5)
    b=(.55+.45*np.sin(q*.0125+t*.22))*(.6+.4*np.sin(q*.031-t*.13)); return np.clip(b,0,1)*f*k
def finish(C,t,warm=1.,k=20,dust=1.):
    b=beams(t,warm,k); C=C+b[...,None]*np.array([.42,.74,1.],f32)
    if dust>0:
        m=np.zeros((OH//2,OW//2),f32)
        for x,y,s,p,d in DU:
            px=(x+.018*np.sin(t*.5+p)+t*.008*d)%1; py=(y-t*.013*s+.01*np.sin(t*.8+p))%1; a=.35+.65*(.5+.5*np.sin(t*1.3+p)); cv2.circle(m,(int(px*OW/2*16),int(py*OH/2*16)),int((1.0+2.2*d)*16),float(a*s),-1,cv2.LINE_AA,4)
        C+=cv2.resize(cv2.GaussianBlur(m,(0,0),1.7),(OW,OH))[...,None]*np.array([120,190,235],f32)*.42*dust
    C*=VIG[...,None]; i=int(t*FPS/2+1e-6); g=_g[i%6]; ox,oy=(i*17)%40,(i*29)%40; C+=cv2.resize(g[oy:oy+OH//2,ox:ox+OW//2],(OW,OH),interpolation=1)[...,None]*3.0
    return C
# ---------- piece kit
def polym(p):
    m=np.zeros((H*2,W*2),np.uint8); cv2.fillPoly(m,[np.int32(np.array(p)*2)],255,cv2.LINE_AA); return cv2.GaussianBlur(m,(0,0),.8)
AX=np.array([np.cos(np.radians(-10.3)),np.sin(np.radians(-10.3))])
@functools.lru_cache(None)
def rib():
    src=plate('04'); r=cv2.imread('pc/ribbon.png',-1)[...,3]
    curl=polym([(161,741),(178,775),(195,806),(208,845),(172,868),(150,890),(132,914),(117,942),(106,970),(97,1000),(86,1030),(78,1048),(72,1028),(60,960),(48,888),(60,855),(75,825),(100,793),(130,762)])
    c=mk(np.dstack([src,curl]))
    big=np.float32(Tr(-520,520*np.tan(np.radians(10.3)))[:2]); tex=cv2.warpAffine(src,big,(W*2,H*2),borderMode=1)   # clean ribbon texture slid under the curl
    y,x=np.mgrid[:H*2,:W*2].astype(f32); up=807-(x/2-195)*.193; lo=998-(x/2-125)*.2
    m=np.clip((y/2-up)*2,0,1)*np.clip((lo-y/2)*2,0,1); k=np.clip((x/2-335)/30,0,1)[...,None]; im=(tex*(1-k)+src*k).astype(np.uint8)
    return c,im,m,x/2*AX[0]+y/2*AX[1]
def draw_ribbon(C,M,s,lift):
    c,im,m,p=rib(); p0=100*AX[0]+985*AX[1]+s; a=m*np.clip((p-p0)*1.5,0,1)
    A=cv2.warpAffine(np.dstack([im,(a*255).astype(np.uint8)]),(M@Sc(.5))[:2],(OW,OH),flags=1).astype(f32); q=A[...,3:]/255; C*=1-q; C+=A[...,:3]*q
    N=M@at(100,985,AX[0]*s,AX[1]*s)
    sp=np.array([(200,850),(300+lift*30,955+lift*10),(400+lift*70,1085+lift*30),(180,1000),(100,1012),(118,945)],float); z=np.zeros((OH//4,OW//4),np.uint8); q=(N@np.c_[sp,np.ones(6)].T)[:2].T/4
    cv2.fillPoly(z,[np.int32(q)],255); z=cv2.resize(cv2.GaussianBlur(z,(0,0),1.6+lift*2.5),(OW,OH)).astype(f32)/255; C*=(1-z*.5)[...,None]
    put(C,c,N@at(90,1010,0,0,1+.10*lift,-5*lift,1+.05*lift,1)); return C
@functools.lru_cache(None)
def hole():
    y,x=np.mgrid[:H*2,:W*2].astype(f32); R=np.hypot(x/2-500,y/2-826)/300; hm=cv2.resize(np.load('work/hm.npy').astype(f32),(W*2,H*2)); p=plate('p08'); hsv=cv2.cvtColor(p,cv2.COLOR_BGR2HSV)
    org=(hsv[...,1]>205)&(hsv[...,0]<16)&(hsv[...,2]>95)&(np.abs(x/2-500)>255); m=((hm>.5)&(R<1.24)&~org)|(R<.97); m=cv2.morphologyEx(m.astype(np.uint8),2,np.ones((9,9),np.uint8))
    n,l,s,_=cv2.connectedComponentsWithStats(m); m=(l==1+np.argmax(s[1:,4])); a=cv2.GaussianBlur(m.astype(f32),(0,0),1.6); h=mk(np.dstack([p,(a*255).astype(np.uint8)]))
    fl=cv2.GaussianBlur((np.load('work/fl.npy')*((R<1.3)&(R>.8))).astype(f32),(0,0),1.3)*np.clip((1.24-R)*20,0,1)*(m|(R<1.02)); return h,mk(np.dstack([plate('08'),(np.clip(fl,0,1)*255).astype(np.uint8)]))
def spin(o,cx,cy,ry,ang): return Tr(cx,cy)@Sc(1,ry)@Ro(ang)@Sc(1,1/ry)@Tr(-cx,-cy)
def warp_hand(n,base,dx,dy,x0,x1):
    """slide the hand along the hem: finger-tip moves fully, wrist stays anchored (no seam at the cuff)"""
    p=cv2.imread(f'pc/{n}.png',-1) if (n not in _hc) else _hc[n]; _hc[n]=p; ys,xs=np.where(p[...,3]>2); X0,X1,Y0,Y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1; pad=170
    X0=max(X0-pad,0);Y0=max(Y0-pad,0);X1=min(X1+pad,W*2);Y1=min(Y1+pad,H*2); q=p[Y0:Y1,X0:X1].astype(f32); q[...,:3]*=q[...,3:]/255
    y,x=np.mgrid[Y0:Y1,X0:X1].astype(f32); w=np.clip((x/2-dx*.5-x0)/(x1-x0),0,1); w=w*w*(3-2*w); r=cv2.remap(q,(x-X0-w*dx*2).astype(f32),(y-Y0-w*dy*2).astype(f32),1); b=base[Y0:Y1,X0:X1]; sa=cv2.warpAffine(cv2.GaussianBlur(r[...,3],(0,0),11),np.float32([[1,0,5],[0,1,17]]),(r.shape[1],r.shape[0]))/255*np.clip((x/2-x0-20)/90,0,1); b=b*(1-.42*sa)[...,None]; base=base.copy(); base[Y0:Y1,X0:X1]=np.clip(b*(1-r[...,3:]/255)+r[...,:3],0,255); return base
_hc={}
@functools.lru_cache(None)
def eyemask(k):
    m=np.zeros((H,W),f32)
    for x,y,w,h in {'01':[(520,612,125,75),(300,680,155,85)],'05':[(530,570,110,60),(350,630,110,65)],'09':[(345,805,60,60),(238,842,85,66)],'11':[(500,720,80,60),(432,758,60,60)]}[k]: cv2.ellipse(m,(x+w//2,y+h//2),(w//2,h//2),0,0,360,1.,-1)
    return cv2.resize(cv2.GaussianBlur(m,(0,0),7),(W*2,H*2))[...,None]
@functools.lru_cache(None)
def blinkim(k,half):
    e=eyemask(k); return (plate(k)*(1-e*half)+plate('b'+k)*e*half)
def blink(t,t0): 
    d=(t-t0)*FPS; return 0. if d<0 or d>=7 else [.5,1,1,1,1,.5,.5][int(d)]
@functools.lru_cache(4)
def person(k,pc,bl,hx,hy):
    """full person layer with blink + hand position baked (cached per pose)"""
    al=cv2.imread(f'pc/{pc}.png',-1)[...,3]; im=blinkim(k,bl).astype(f32) if bl else plate(k if k!='11' else 'p11a').astype(f32)
    if k=='11' and bl: e=eyemask(k); im=plate('p11a')*(1-e*bl)+plate('b11')*e*bl
    if k in('01','05'):
        h={'01':'hand1','05':'hand5'}[k]; m=cv2.imread(f'pc/{h}.png',-1)[...,3:]/255.; m0=cv2.imread(f'work/{h}_o.png',0)[...,None]/255.; m=np.maximum(m,m0); m=cv2.dilate(m.astype(f32),np.ones((25,25),np.uint8)); m=cv2.GaussianBlur(m,(0,0),5)[...,None]; v=plate('v'+k); im=im*(1-m)+v*m
        im=warp_hand(h,im,hx,hy,130,330)
    return mk(np.dstack([np.clip(im,0,255).astype(np.uint8),al]))
def persons(k,pc,t,t0,hx=0,hy=0): return person(k,pc,blink(t,t0),round(hx),round(hy))
# ---------- scenes (return float canvas)
def S1(t,rt=None,end=False):
    p=tw(t); 
    if end: z=lerp(1.42,1.26,eo(pr(t,0,.9),2)); M=cam(lerp(215,250,pr(t,0,.9)),880,z); s=150*eio(pr(p,0,.95),2); C=bg('p04',M); return draw_ribbon(C,M,s,.25+.75*pr(p,0,.8))
    a=eio(pr(t,.25,1.15),2.4); d=ei(pr(t,1.75,2.72),2.6); z=lerp(lerp(1.62,1.08,a),1.0,0)*(1+.05*t/2)*lerp(1,2.55/1.13,d); cx=lerp(lerp(225,480,a),500,d); cy=lerp(lerp(885,836,a),826,d)
    M=cam(cx,cy,z,lerp(-1.6,0,a)); k=[0,.16,.30,.46,.63,.80,.93,1.04,1.0][int(cl(round((p-.78)*12),0,8))] if p>.78 else 0
    if k>=1: C=bg('p08',M)
    else:
        C=bg('p04',M); draw_ribbon(C,M,190*eo(pr(p,-.12,1.15),1.7),eo(pr(p,-.15,.9),2))
        if k>0: put(C,hole()[0],M@at(500,826,jit(t,1,4),jit(t,2,4),k,jit(t,3,5)*(1-k)),sh=.35)
    if k>0:
        ws=k*lerp(.55,1,back(pr(p,1.05,1.7),1.1)); o=piece('wheel8'); ang=t*62+40*t*t*.5
        put(C,o,M@spin(o,500,826,1,ang)@at(500,826,0,0,ws),sh=.45,off=(14,20))
        if k>=1: put(C,hole()[1],M)
    return C
@functools.lru_cache(None)
def fore02():
    im=plate('f02'); hsv=cv2.cvtColor(cv2.GaussianBlur(im,(0,0),2),cv2.COLOR_BGR2HSV); teal=((hsv[...,0]>75)&(hsv[...,0]<110)&(hsv[...,1]>70)); teal[:2960]=0; m=np.zeros((H*2,W*2),np.uint8)
    top=np.where(teal.any(0),teal.argmax(0),H*2-20); top=cv2.medianBlur(top.astype(np.uint8 if 0 else np.int16)[None],5)[0]-26
    for x in range(W*2): m[int(top[x]):,x]=255
    return mk(np.dstack([im,cv2.GaussianBlur(m,(0,0),1.4)]))
def S2(t):  # t absolute 2.6..6
    p=tw(t); a=eio(pr(t,2.68,3.75),2.6); z=lerp(2.55*300/152,1.045,a) if 0 else lerp(4.6,1.045,a**.62 if a>0 else 0); z=max(z,1.045)
    cx=lerp(160.7,470,ss(pr(z,4.6,1.045))) if z<4.6 else 160.7; q=pr(z,4.6,1.045); cx=lerp(160.7,470.5,q**2.2); cy=lerp(1220.5,836,q**2.2); M=cam(cx,cy,z,clamp=False)
    dr=lerp(62,-66,pr(t,2.6,6.0)); N=M@at(470,836,dr,0,1.17); C=bg('f02',N)
    pose=int((t-2.6)*6.4)%2; bob=[0,-3.2][pose]+jit(t,4,.6); G=M@at(470,1300,lerp(-6,10,pr(t,2.6,6)),bob,.985,jit(t,5,.12)); gshadow(C,'sh_cart',M@at(470,1300,lerp(-6,10,pr(t,2.6,6)),0,.985),.95)
    put(C,piece('cartA' if pose==0 else 'cartB'),G,sh=.22,off=(7,9)); ang=(t-2.6)*88+215
    o=piece('wheelA'); Gw=M@at(470,1300,lerp(-6,10,pr(t,2.6,6)),bob*.35,.985); mix=pr(z,3.4,2.1)
    if mix<1: put(C,piece('wheel8'),Gw@Tr(160.7,1220.5)@Sc(127/300/.985,152/300/.985)@Ro(ang)@Tr(-500,-826))
    if mix>0: put(C,o,Gw@spin(o,160.7,1220.5,152/127,ang),al=mix)
    # dust kicked behind the wheel
    m=np.zeros((OH//4,OW//4),f32)
    for i in range(12):
        l=((t*.9+i/12)%1); x,y=(G@np.array([110-l*170+20*np.sin(i*9),1352-l*70*(.4+(i%5)/5),1]))[:2]; cv2.circle(m,(int(x/4),int(y/4)),int((8+l*34)*z/1.05),float((1-l)*min(1,l*6)*.5),-1)
    m=cv2.resize(cv2.GaussianBlur(m,(0,0),9),(OW,OH))[...,None]; C=C*(1-m*.55)+np.array([120,170,214],f32)*m*.55
    put(C,fore02(),M@at(470,1672,lerp(150,-170,pr(t,2.6,6.0)),26,1.42),sh=.5,off=(0,-16)); return C
def S3(t):
    a=pr(t,5.6,7.6); p=tw(t); z=lerp(1.02,1.13,a); M=cam(lerp(470,520,a),lerp(836,900,a),z)
    C=bg('p01',M@at(470,836,lerp(16,-14,a),0,1.06),4.5); s=eio(pr(p,6.15,7.45),2); hx,hy=lerp(-46,16,s),lerp(66,-22,s)
    put(C,persons('01','boy',t,6.62,hx,hy),M@at(420,1500,0,1.5*np.sin(p*2.2),1.012,.35*np.sin(p*1.7)),sh=.42,off=(14,16)); 
    return C
HEM=[(-22,1510),(0,1478)]+[(15.0, 1450.0), (29.0, 1420.0), (44.5, 1390.0), (61.2, 1360.0), (77.0, 1330.0), (96.0, 1300.0), (113.5, 1270.0), (130.8, 1240.0), (152.2, 1210.0), (173.2, 1180.0), (193.8, 1150.0), (215.0, 1120.0), (237.2, 1090.0), (256.2, 1060.0), (277.2, 1030.0), (294.5, 1000.0), (312.8, 970.0), (331.5, 940.0), (346.8, 910.0), (363.2, 880.0), (378.0, 850.0), (394.0, 820.0), (410.2, 790.0), (430.0, 760.0), (446.8, 730.0), (463.8, 700.0), (482.2, 670.0), (498.5, 640.0)]+[(519.8, 610.0), (533.0, 590.0), (546.2, 570.0), (559.0, 550.0), (570.8, 530.0), (583.2, 510.0), (597.5, 490.0), (609.8, 470.0), (625.8, 450.0), (640.8, 430.0), (656.0, 410.0), (675.8, 390.0)]+[(700,350),(716,312),(724,250),(744,206),(780,182),(850,172),(905,150),(941,130),(1000,96)]
def camS4(t): a=pr(t,7.4,9.6); return cam(lerp(430,500,a),lerp(900,800,a),lerp(1.20,1.06,ss(a)))
def S4(t):
    p=tw(t); M=camS4(t); C=bg('p07',M); s=eio(pr(p,7.7,8.75),2); put(C,piece('thumb'),M@at(150,690,lerp(-60,0,s),lerp(120,-55,s),1,lerp(4,-3,s)))
    return thread(C,spline(HEM),M,0,eio(pr(p,7.75,8.7),2.2),wd=lerp(6,9,pr(t,8.3,8.8)),sh=.35)
def band(A,Bm,t):
    """the thread swells into the road line and swings down, opening 1996 above it"""
    x=eio(pr(t,8.72,9.5),2.4); M=camS4(9.0); l0=(M@[0,1478,1])[:2]; r0=(M@[600,472,1])[:2]; sl=(r0[1]-l0[1])/(r0[0]-l0[0]); yl0=l0[1]-sl*l0[0]; yr0=yl0+sl*OW
    e=x; M5=camS5(t)[0]; yl=lerp(yl0,(M5@[0,1518,1])[1],e); yr=lerp(yr0,(M5@[941,1705,1])[1],e); wd=lerp(5,38,ss(pr(t,8.72,8.98)))+60*np.sin(np.pi*pr(t,8.8,9.5)); 
    xs=np.arange(OW,dtype=f32); n1=nz(31)[:OW]*.30*min(1,wd/40); n2=nz(47)[:OW]*.30*min(1,wd/40); mid=yl+(yr-yl)*xs/OW; hs=wd/2*np.sqrt(1+((yr-yl)/OW)**2)
    up=mid-hs+n1; lo=mid+hs+n2; d1=YY-up[None]; d2=YY-lo[None]; lip=6+2*np.abs(nz(12)[:OW])[None]*.3
    a_top=np.clip(.5-d1,0,1)[...,None]; ins=(np.clip(d1+.5,0,1)*np.clip(.5-d2,0,1))[...,None]; edge=np.clip(1-np.minimum(d1,-d2)/lip,0,1)[...,None]*min(1,wd/40)
    sh=np.clip(1-d2/50,0,1)*(d2>0)*.5; sh2=np.clip(1+d1/34,0,1)*(d1<0)*.35
    O=np.array([43,112,223],f32)*1.02*(1+.05*FIB[...,None]); O=O*(1-(edge>.02)*1.)+CREAM*(1+.04*FIB[...,None])*((edge>.02)*1.)
    base=A*(1-sh)[...,None]*(1-a_top)+Bm*(1-sh2)[...,None]*a_top; return base*(1-ins)+O*ins
def camS5(t):
    a=pr(t,8.7,10.8); d=eio(pr(t,10.3,10.72),2.2); z=lerp(1.0,1.03,a)*lerp(1,2.6,d); return cam(lerp(470.5,175,d),lerp(836,1206,d),z*1.002,clamp=d==0),d
def S5(t):
    p=tw(t); M,d=camS5(t)
    C=bg('p03a',M@(at(470,836,0,0,1.0))); pose=int((t-8.7)*4.2)%2; dx=lerp(-95,60,pr(p,8.8,10.8)); G=M@at(560,1450,dx,[0,-7][pose]+jit(t,6,1),1,[.5,-.5][pose])
    gshadow(C,'sh_man',M@at(560,1450,dx,0),.9); put(C,piece('man' if pose==0 else 'man2'),G,sh=.4,off=(12,14))
    return zoomblur(C,.09*np.sin(np.pi*pr(t,10.36,10.84)))
@functools.lru_cache(None)
def rimblur():
    p=cv2.imread('pc/rim.png',-1); q=p.astype(f32); q[...,:3]*=q[...,3:]/255; return q
def S6(t):
    p=tw(t); a=eio(pr(t,10.35,11.75),2.6); a=(a-.18)/.82 if a>.18 else 0; z=1/lerp(1/3.2,1,a)*(1+.02*pr(t,11.5,12.6)); M=cam(lerp(720,470,a**1.6),lerp(1399,836,a**1.6),z,clamp=False); k=pr(t,10.6,12.6)
    C=bg('f06',M@at(470,836,lerp(118,-122,k),0,1.27)); C=cv2.blur(C,(9,1)) 
    b=1.6*np.sin(t*17)+1.1*np.sin(t*9.3); G=M@at(470,1500,0,b,1,.10*np.sin(t*8)); gshadow(C,'sh_suv',M,.95); put(C,piece('suv'),G,sh=.18,off=(6,8))
    o=piece('rim')
    for i in range(3): put(C,o,M@at(470,1500,0,b*.3)@spin(o,730,1403,107/84,t*520+i*7),al=[1,.5,.33][i])
    return zoomblur(C,.07*(1-pr(t,10.72,10.95)))
@functools.lru_cache(None)
def card():
    s=plate('11'); q=np.float32([(202,874),(327,863),(366,1141),(241,1152)]); w,h=250,560; P=cv2.getPerspectiveTransform(q*2,np.float32([(8,8),(w+8,8),(w+8,h+8),(8,h+8)]))
    c=cv2.warpPerspective(s,P,(w+16,h+16),flags=2); y=np.arange(h+16)[:,None,None]; k=np.clip((y-300)/70,0,1); c=c*(1-k)+c[::-1,::-1]*k
    m=np.zeros((h+16,w+16),f32); cv2.rectangle(m,(9,9),(w+6,h+6),1,-1); n=np.arange(h+16); 
    r=np.random.RandomState(3); e=cv2.GaussianBlur(r.randn(h+16,w+16).astype(f32),(0,0),3); e/=e.std(); D=cv2.distanceTransform((m>0).astype(np.uint8),2,3); a=np.clip(D-3-e*1.8,0,1); lip=np.clip((8-D+e*2)/5,0,1)[...,None]
    c=c*(1-lip*.8)+CREAM*lip*.8; return np.dstack([np.clip(c,0,255),a*255]).astype(np.uint8)
def putimg(C,im,M,al=1.,sh=0.,shade=1.):
    """rgba image whose centre sits at the origin of M"""
    h,w=im.shape[:2]; N=M@Tr(-w/2,-h/2); x0,y0,x1,y1=roi(N,w,h); x0=max(x0-60,0);y0=max(y0-60,0);x1=min(x1+60,OW);y1=min(y1+60,OH)
    if x1<=x0 or y1<=y0: return C
    q=im.astype(f32); q=np.dstack([q[...,:3]*q[...,3:]/255*shade,q[...,3]]); r=cv2.warpAffine(q,(Tr(-x0,-y0)@N)[:2],(x1-x0,y1-y0),flags=1)*al; s=C[y0:y1,x0:x1]
    if sh: z=cv2.GaussianBlur(r[...,3],(0,0),13); z=cv2.warpAffine(z,np.float32([[1,0,10],[0,1,18]]),(z.shape[1],z.shape[0])); s*=(1-z/255*sh)[...,None]
    s*=1-r[...,3:]/255; s+=r[...,:3]; return C
@functools.lru_cache(None)
def phone_im():
    p=cv2.imread('pc/phone.png',-1); return p[224*2-6:1445*2+6,177*2-6:762*2+6]
SCR=(193,244,551,1178)
@functools.lru_cache(None)
def smask():
    m=np.zeros((SCR[3]*2,SCR[2]*2),np.uint8); r=104; w,h=SCR[2]*2,SCR[3]*2
    cv2.rectangle(m,(r,0),(w-r,h),255,-1);cv2.rectangle(m,(0,r),(w,h-r),255,-1)
    for x,y in((r,r),(w-r-1,r),(r,h-r-1),(w-r-1,h-r-1)): cv2.circle(m,(x,y),r,255,-1,cv2.LINE_AA)
    return cv2.GaussianBlur(m,(0,0),1).astype(f32)/255
@functools.lru_cache(8)
def phone(ri):
    """phone with the REAL recording frame ri (24fps from 3.3s)"""
    p=phone_im().copy(); g=cv2.imread(f'rec/{ri+1:04d}.jpg'); w,h=SCR[2]*2,SCR[3]*2; hh=int(round(g.shape[0]*w/g.shape[1])); g=cv2.resize(g,(w,hh),interpolation=cv2.INTER_CUBIC); o=(hh-h)//2; g=g[o:o+h]
    x,y=(SCR[0]-177)*2+6,(SCR[1]-224)*2+6; m=smask()[...,None]; s=p[y:y+h,x:x+w,:3]; p[y:y+h,x:x+w,:3]=(s*(1-m)+g*m).astype(np.uint8); return p
PC=(469.5,834.5)
def recidx(t):   # splash holds until the brand name, then the real slide to home, then the real home frame held
    if t<18.75: return int(cl((t-16.2)*FPS,0,34))
    return int(cl(35+(t-18.75)*FPS,35,50))
def camS8(t):
    x=eio(pr(t,18.25,18.74),2.4); z=lerp(1.0+.012*pr(t,16,18),1.52,x); return cam(lerp(470.5,469.5,x),lerp(836,672,x),z,clamp=False),x
PH_S,PH_DY=.86,62
@functools.lru_cache(None)
def kraft():
    p=plate('p04')[2*500:2*960,2*330:2*930]; p=cv2.resize(p,(1500,1150),interpolation=2); p=cv2.GaussianBlur(p,(0,0),1.2); return cv2.copyMakeBorder(p,0,1100,0,0,cv2.BORDER_REFLECT)
def kraft_front(C,x,t):
    """torn kraft sheet covering the lower half of the phone (keeps the food category off screen)"""
    if x<=0: return C
    y0=lerp(OH+80,1040,x) if x<=1 else lerp(1040,-140,x-1); xs=np.arange(OW); e=y0-(xs-OW/2)*.022+nz(77)[:OW]*.26; d=YY-e[None]; lip=10+np.abs(nz(78)[:OW])[None]*.3; a=np.clip(d+.5,0,1)[...,None]
    C*=(1-np.clip(1+d/38,0,1)*(d<0)*.42)[...,None]; o=int(y0)-40; K=np.zeros_like(C); k=kraft(); h=OH-max(o,0)
    if h>0: K[max(o,0):]=k[:h,200:200+OW]
    f=np.clip((lip-d)/3,0,1)[...,None]; K=K*(1-f)+CREAM*(1+.045*FIB[...,None])*f; return C*(1-a)+K*a
def loop(C,M,cx,cy,r,x,sd,wd=7):
    th=np.linspace(-1.9,-1.9+2*np.pi*1.12,160); rr=r*(1+.045*np.sin(th*2+sd)+.05*np.linspace(0,1,160)); P=np.c_[cx+rr*np.cos(th)*1.06,cy+rr*np.sin(th)]; return thread(C,P,M,0,x,wd,.3)
def icon(fx,fy): # screen fraction -> phone-local scene coords
    x=SCR[0]+fx*SCR[2]; y=SCR[1]+((fy*2622/1206*551)-10)*1.0; return ((x-PC[0])*PH_S+PC[0],(y-PC[1])*PH_S+PC[1]+PH_DY)
def S8bg(t): return bg('p12',cam(470.5,836,1.03+.03*pr(t,15,25)))
def S8(t,center=True,phoneflip=1.,C=None):
    M,x=camS8(t)
    if C is None: C=S8bg(t)
    p=tw(t); G=M@Tr(PC[0],PC[1]+PH_DY)@Sc(PH_S*max(phoneflip,.001),PH_S)@Sc(.5); putimg(C,phone(recidx(t)),G,sh=.6)
    if x>0:
        ks=eio(pr(t,18.33,18.72),2.2)+eio(pr(tw(t),24.42,24.78),2.2)
        if t<24.45:
            for (fx,t0,sd) in((.817,19.15,1),(.5,21.35,2),(.183,23.7,3)):
                q=eio(pr(p,t0,t0+.55),2)
                if q>0: cx,cy=icon(fx,.258); loop(C,M,cx,cy-1,36,q,sd,6)
        C=kraft_front(C,ks,t)
        if ks>.0:
            # thread lines + parcels delivered from inside / outside
            o=piece('parcel'); dn=lerp(500,0,min(ks,1)); up=max(ks-1,0)
            def par(cx,cy,s,r,q,fx,fy): 
                if q>0: put(C,o,Tr(cx+fx*(1-q),cy+fy*(1-q)+dn)@Ro(r+(1-q)*9*np.sign(fx+.1))@Sc(s)@Tr(-535,-1230),sh=.5,off=(14,20))
            ix,iy=(M@[*icon(.5,.31),1])[:2]; I=np.eye(3)
            if t>21.6 and t<24.45:
                thread(C,spline([(-30,1240),(150,1190),(330,1290),(430,1400)]),I,0,eio(pr(p,21.7,22.5),2),7); thread(C,spline([(1110,1200),(960,1150),(800,1250),(700,1380)]),I,0,eio(pr(p,22.9,23.6),2),7)
            par(235,1330-900*up,.50,-9,back(pr(p,21.95,22.75),1.),-700,-60); par(850,1300-900*up,.46,8,back(pr(p,23.05,23.75),1.),700,-60)
            if center: hero(C,t)
    return C
def S7(t):
    a=pr(t,12.1,16); p=tw(t); z=lerp(1.0,1.06,a); M=cam(lerp(470,455,a),lerp(836,850,a),z); C=bg('p11b',M@at(470,836,lerp(-12,10,a),0,1.05),3.5)
    lift=pr(p,13.72,13.95); put(C,persons('11','son',t,13.15),M@at(520,1500,0,1.3*np.sin(p*2),1.012,.25*np.sin(p*1.6)),sh=.4,off=(12,14))
    teal=eio(pr(t,14.95,15.95),2.2)
    if teal>0: C=torn(C,S8bg(t),-90+5,lerp(-1080,1090,teal)*1.0,seed=5) if 0 else torn(C,S8bg(t),268,lerp(-1090,1090,teal),seed=5)
    # card: in hand -> lifts, folds, opens as the phone
    if t<13.78:
        G=M@at(520,1500,0,1.3*np.sin(p*2),1.012,.25*np.sin(p*1.6)); m=_card_in(); put(C,m,G); return C
    q=eio(pr(p,13.78,14.72),2.4); cx,cy=lerp(284,318,q),lerp(1008,850,q)-90*np.sin(np.pi*q); r=lerp(-7.5,0,q)+jit(t,8,.4); s=lerp(.5,.98,q); f1=ss(pr(p,14.75,15.15)); f2=ss(pr(p,15.15,15.5))
    G=M@Tr(cx,cy)@Ro(r)@Sc(s)
    im=card()
    if f1<=0: putimg(C,im,G,sh=.5)
    elif f2<=0:
        # folds on its horizontal crease: lower half stays, upper half comes down
        h=im.shape[0]//2; low=im[h:]; up=im[:h]; putimg(C,low,G@Tr(0,h/2),sh=.5); k=np.cos(np.pi*f1); 
        if k>0: putimg(C,up,G@Sc(1,max(k,.02))@Tr(0,-h/2),shade=1-.45*f1)
        else: putimg(C,up[:, ::-1],G@Sc(1,min(k,-.02))@Tr(0,-h/2),sh=.3,shade=.62+.38*f1)
    else:
        # the folded paper turns over and is the phone
        g=ss(pr(p,15.45,16.1)); h=im.shape[0]//2
        if f2<.5: putimg(C,im[h:],G@Tr(0,h/2*(1-f2))@Sc(np.cos(np.pi*f2)),sh=.5,shade=1-.4*f2) if 0 else putimg(C,im[h:],G@Tr(0,h/2)@Sc(max(np.cos(np.pi*f2),.02),1),sh=.5,shade=1-.5*f2)
        else:
            k=max(-np.cos(np.pi*f2),.02); y0,s0=cy+h/2*s,.235; M8,_=camS8(max(t,16)); yy=lerp((M@[0,y0,1])[1],(M8@[0,PC[1]+PH_DY,1])[1],g); xx=lerp((M@[318,0,1])[0],(M8@[PC[0],0,1])[0],g); sc=lerp(s0,PH_S,back(g,.9))*B*.5
            putimg(C,phone(0),Tr(xx,yy)@Ro(lerp(-3,0,g))@Sc(sc*k,sc),sh=.6,shade=.6+.4*k)
    return C
def hero(C,t):
    """the parcel that was wrapped around the phone; the same piece later flies to the doorstep"""
    p=tw(t); q=back(pr(p,18.78,19.4),1.1); u=eio(pr(p,24.45,25.05),2.2); M=cam(470,836,1.05*1.012); X=(M@[470,860,1])[:2]; dn=900*(1-q)
    x,y=lerp(540,X[0],u),lerp(1500,X[1],u)-60*np.sin(np.pi*u)+dn; s=lerp(.92,.62*1.05*1.012*B,u); return put(C,piece('parcel'),Tr(x,y)@Ro(lerp(-2,-9,u)+(1-q)*4)@Sc(s)@Tr(-535,-1230),sh=.5,off=(16+14*u,22+26*u))
@functools.lru_cache(None)
def _card_in():
    a=cv2.imread('pc/card.png',-1); return mk(a)
ARC=[(470,860),(330,640),(210,560),(170,660),(230,860),(380,1080),(535,1230)]
def S9(t):
    p=tw(t); a=pr(t,24.7,28.4); d=eio(pr(t,28.1,28.42),2.2); kn=0
    for k0 in(27.75,28.05): kn+=np.exp(-(t-k0)*16)*(t>=k0)
    z=lerp(1.05,1.0,ss(pr(t,24.8,27.2)))*lerp(1,3.26,d); M=cam(lerp(470.5,350,d),lerp(836,1186,d),z*1.012,clamp=d==0)
    M=Tr(kn*5*np.sin(t*150),kn*3*np.cos(t*130))@M if d==0 else M; C=bg('p10',M)
    pts=spline(ARC); j=eio(pr(p,25.45,27.25),1.9); 
    if j<1 or t<27.8: thread(C,pts,M,max(0,j-.35) if t<27.25 else lerp(.65,1,pr(t,27.25,27.7)),min(1,j+.45) if t>25.1 else 0,7)
    i=int(j*(len(pts)-1)); x,y=pts[i]; s=lerp(.62,1,ss(j))*(1-.22*np.sin(np.pi*j)); r=lerp(-9,0,j)+9*np.sin(j*np.pi*2)*(1-j)
    if t>=27.25: q=pr(p,27.25,27.55); y-=9*np.sin(np.pi*q)*(q<1); s=1
    fl=1. if t>=25.12 else 0.; gshadow(C,'sh_parcel',M@at(535,1400,0,0,lerp(.7,1,j)),cl((j-.55)/.45)**2)
    if fl>0: put(C,piece('parcel'),M@Tr(x,y)@Ro(r)@Sc(s*max(np.sin(np.pi/2*fl),.02),s)@Tr(-535,-1230),sh=.45*(1-j)+.12,off=(18+30*(1-j),26+50*(1-j)),tint=.6+.4*fl)
    # dust puff on landing
    q=pr(t,27.25,27.85)
    if 0<q<1:
        m=np.zeros((OH//4,OW//4),f32)
        for i in range(14): x,y=(M@[210+i*50+ (i-7)*q*16,1448-q*22*(1+(i%3)),1])[:2]; cv2.circle(m,(int(x/4),int(y/4)),int(6+q*16),float((1-q)*.55),-1)
        m=cv2.resize(cv2.GaussianBlur(m,(0,0),7),(OW,OH))[...,None]; C=C*(1-m*.5)+np.array([150,190,222],f32)*m*.5
    return zoomblur(C,.05*np.sin(np.pi*pr(t,28.12,28.42)))
def S10(t):
    a=pr(t,29.1,30.95); p=tw(t); M=cam(lerp(470,505,a),lerp(836,880,a),lerp(1.02,1.11,a)); C=bg('p05',M@at(470,836,lerp(14,-12,a),0,1.06),3.5); s=eio(pr(p,29.4,30.55),2); hx,hy=lerp(-46,16,s),lerp(66,-22,s)
    return put(C,persons('05','dad',t,29.98,hx,hy),M@at(420,1500,0,1.2*np.sin(p*2),1.012,.28*np.sin(p*1.6)),sh=.42,off=(14,16))
@functools.lru_cache(None)
def two(b): im=plate('09') if not b else blinkim('09',b); return mk(np.dstack([np.clip(im,0,255).astype(np.uint8),cv2.imread('pc/two.png',-1)[...,3]]))
def S11(t):
    a=pr(t,30.55,33.8); p=tw(t); M=cam(lerp(470,440,ss(a)),lerp(850,905,ss(a)),lerp(1.03,1.17,ss(a))); C=bg('p09',M@at(470,836,lerp(10,-10,a),0,1.05),3.5)
    b=1. if t<31.0 else (.5 if t<31.0+2.01/24 else 0.); d=(t-32.3)*FPS; b=[.5,1,1,.5][int(d)] if 0<=d<4 else b
    return put(C,two(b),M@at(470,1600,0,1.*np.sin(p*1.7),1.012,.16*np.sin(p*1.4)),sh=.42,off=(12,14))
@functools.lru_cache(None)
def logo():
    l=cv2.imread('work/logo.png',-1)[140:990,180:1040].astype(f32); return l
def S12(t):
    M=cam(500,900,1.5+.03*pr(t,33.2,35.6)); C=bg('p12',M)*.92; g=np.exp(-(((XX-540)/620)**2+((YY-930)/560)**2)); C*=(1+.20*g)[...,None]
    q=eo(pr(t,33.52,34.0),3); im=logo(); s=lerp(.93,1.,q)*.92*(1+.012*pr(t,34,35.6))
    if q>0: putimg(C,im,Tr(540,930)@Sc(s),al=q,sh=.38)
    return C
# ---------- captions (paper labels)
CAPS=[(0,.78,2.35,1590),(1,6.05,8.65,1622),(2,10.95,12.1,330),(3,13.62,15.05,1590),(4,16.35,18.25,300),(5,19.15,21.15,300),(6,21.4,23.55,300),(7,23.75,24.62,300),(8,31.02,33.15,430)]
@functools.lru_cache(None)
def label(i):
    tx=cv2.imread(f'work/cap{i}.png',-1).astype(f32); ys,xs=np.where(tx[...,3]>20); tx=tx[ys.min():ys.max()+1,xs.min():xs.max()+1]; px,py=52,34; h,w=tx.shape[0]+2*py,tx.shape[1]+2*px; P=16; Hh,Ww=h+2*P,w+2*P
    y,x=np.mgrid[:Hh,:Ww].astype(f32); n=[nz(200+i*4+k) for k in range(4)]; g=.22
    d=np.minimum.reduce([y-P-n[0][x.astype(int)]*g,Hh-P-y-n[1][x.astype(int)]*g,x-P-n[2][y.astype(int)+500]*g,Ww-P-x-n[3][y.astype(int)+900]*g])
    paper=cv2.resize(plate('p12')[1500:1500+Hh,700:700+Ww] if Ww<1100 else plate('p12')[1500:1500+Hh,700:1800],(Ww,Hh)).astype(f32)*1.12; e=np.clip((8+np.abs(n[1][x.astype(int)])*.22-d)/2,0,1)[...,None]
    im=paper*(1-e)+CREAM*(1+.04*FIB[:Hh,:Ww,None])*e; a=np.clip(d+.5,0,1); sl=im[P+py:P+py+tx.shape[0],P+px:P+px+tx.shape[1]]; k=tx[...,3:]/255; s2=np.roll(k,(3,2),(0,1)); sl*=1-.35*s2; sl*=1-k; sl+=tx[...,:3]*k*np.array([.955,.985,1.],f32)
    return np.dstack([np.clip(im,0,255),a*255]).astype(np.uint8)
def captions(C,t):
    for i,a,b,y in CAPS:
        if a<=t<b:
            p=tw(t); q=back(pr(p,a-.04,a+.29),1.5); o=ei(pr(p,b-.2,b),2); up=y<900; dy=(1-q)*(-130 if up else 130)+o*(-140 if up else 140); C=putimg(C.copy(),label(i),Tr(540,y+dy)@Ro((1-q)*5-1.0+jit(t,20+i,.22)*(p<b-.4))@Sc(.9+.1*q),al=cl(pr(p,a-.04,a+.12)*1.0)*(1-o),sh=.5)
    return C
# ---------- timeline
def frame(t):
    if t<2.62: C=S1(t); at_=(1,14,.6)
    elif t<2.79: C=dissolve(S1(t),S2(t),ss(pr(t,2.6,2.8))); at_=(1,14,.6)
    elif t<5.62: C=S2(t); at_=(1,16,1)
    elif t<6.05: C=torn(S2(t),S3(t),205,lerp(-1150,1150,eio(pr(tw(t),5.6,6.04),2)),seed=2); at_=(1,14,1)
    elif t<7.44: C=S3(t); at_=(1,14,1)
    elif t<7.86: C=torn(S3(t),S4(t),-32,lerp(-1250,1250,eio(pr(tw(t),7.42,7.85),2)),seed=4); at_=(1,14,1)
    elif t<8.72: C=S4(t); at_=(1,14,.6)
    elif t<9.5: C=band(S4(t),S5(t),t); at_=(1,12,.6)
    elif t<10.69: C=S5(t); x=pr(t,9.5,9.63); C=dissolve(band(S5(t),S5(t),9.4999),C,x) if x<1 else C; at_=(1,12,.7)
    elif t<10.83: C=dissolve(S5(t),S6(t),ss(pr(t,10.67,10.85))); at_=(1,12,.5)
    elif t<12.1: C=S6(t); at_=(1,10,.4)
    elif t<12.5: C=torn(S6(t),S7(t),12,lerp(-1000,1000,eio(pr(tw(t),12.08,12.49),2)),seed=3); at_=(1,10,.5)
    elif t<16.1: C=S7(t); at_=(1,10,.8)
    elif t<24.72: C=S8(t); at_=(1,8*(1-.6*pr(t,18,18.7)),.5*(1-pr(t,18,18.6)))
    elif t<25.12: x=eio(pr(tw(t),24.74,25.12),2); C=hero(torn(S8(t,False),S9(t),190,lerp(-1100,1100,x),seed=6),t); at_=(1,8,.4)
    elif t<28.42: C=S9(t); at_=(1,12,.7)
    elif t<28.54: C=dissolve(S9(t),S1(t-28.42,end=True),ss(pr(t,28.39,28.55))); at_=(1,12,.6)
    elif t<29.1: C=S1(t-28.42,end=True); at_=(1,14,.6)
    elif t<29.5: C=torn(S1(t-28.42,end=True),S10(t),-78,lerp(-1250,1250,eio(pr(tw(t),29.08,29.49),2)),seed=7) if 0 else torn(S1(t-28.42,end=True),S10(t),100,lerp(-1250,1250,eio(pr(tw(t),29.08,29.49),2)),seed=7); at_=(1,14,.8)
    elif t<30.5: C=S10(t); at_=(1,14,1)
    elif t<30.92: C=torn(S10(t),S11(t),184,lerp(-1000,1000,eio(pr(tw(t),30.5,30.91),2)),seed=9); at_=(1,16,1)
    elif t<33.2: C=S11(t); at_=(1,16+12*pr(t,31,33),1.2)
    elif t<33.68: C=torn(S11(t),S12(t),-88,lerp(-1100,1100,eio(pr(tw(t),33.18,33.67),2)),seed=8); at_=(1,20,.7)
    else: C=S12(t); at_=(1,5,.35)
    return finish(C,t,*at_)
def u8(C): return np.clip(C+.5,0,255).astype(np.uint8)
if __name__=='__main__':
    if sys.argv[1]=='stills':
        from multiprocessing import Pool
        ts=[float(x) for x in sys.argv[3:]]
        def g(t): return cv2.resize(u8(captions(frame(t),t)),(360,640),interpolation=3)
        with Pool(4) as P: ims=P.map(g,ts,chunksize=1)
        for i,t in zip(ims,ts): cv2.putText(i,f'{t:.2f}',(6,22),0,.6,(0,0,255),2)
        n=6; 
        while len(ims)%n: ims.append(ims[0]*0)
        cv2.imwrite(sys.argv[2],np.vstack([np.hstack(ims[i:i+n]) for i in range(0,len(ims),n)]))
    else: # render chunk a b -> two lossless-ish files (clean / captions)
        a,b=int(sys.argv[2]),int(sys.argv[3]); o=[]
        for k in('clean','cap'):
            o.append(subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{OW}x{OH}','-r',str(FPS),'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset','veryfast','-crf','8','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',f'out/{k}_{a:04d}.mp4'],stdin=subprocess.PIPE))
        for i in range(a,b):
            t=i/FPS; C=frame(t); o[0].stdin.write(u8(C).tobytes()); o[1].stdin.write(u8(captions(C,t)).tobytes())
        for q in o: q.stdin.close(); q.wait()
