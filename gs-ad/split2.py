from split import *
m0=dict(np.load('work/m0.npz')); P={}
def ratio(a,b):
    A=cv2.GaussianBlur(small(a).astype(np.float32),(0,0),1)+6;B=cv2.GaussianBlur(small(b).astype(np.float32),(0,0),1)+6
    return A/B
def deshadow(m,a,b,y0,lo=.33,hi=.97,ch=.10):
    r=ratio(a,b); mean=r.mean(2); spread=(r.max(2)-r.min(2))/mean
    sh=(mean<hi)&(mean>lo)&(spread<ch*2)&(np.arange(H)[:,None]>y0)
    k=((m>0)&~sh).astype(np.uint8); k=cv2.morphologyEx(k,cv2.MORPH_OPEN,K(2)); k=cv2.morphologyEx(k,cv2.MORPH_CLOSE,K(4))
    k=biggest(k); inv=1-k; n,l,s,_=cv2.connectedComponentsWithStats(inv)   # fill small holes only
    for i in range(1,n):
        if s[i,4]<350: k[l==i]=1
    return k&m
def gcp(a,fgpoly,band,roi=None):
    m=fgpoly.copy(); return grab(small(a),m,band,np.ones((H,W),np.uint8) if roi is None else roi)
# --- cart: legs/ground without shadow or background in the gaps
r=diff(small('02'),small('f02'))
c=np.load('work/m_cart0.npy'); solid=c.copy(); solid[1130:]=0
raw=((r>9)).astype(np.uint8); raw=cv2.morphologyEx(raw,cv2.MORPH_CLOSE,K(2))
legs=raw.copy(); legs[:1130]=0; cart=((solid|legs)>0).astype(np.uint8)
# upper gaps: under the reins / between grandfather and donkey stay as they are in the diff
up=cv2.morphologyEx((r>7).astype(np.uint8),cv2.MORPH_CLOSE,K(3)); gapzone=poly((505,880),(700,880),(700,930),(560,960),(515,1000)); cart[(gapzone>0)&(up==0)]=0
cart=deshadow(cart,'02','f02',1240)
zone=poly((0,1130),(330,1130),(480,1100),(640,1150),(780,1150),(941,1100),(941,1400),(840,1395),(640,1375),(480,1360),(420,1310),(330,1345),(180,1385),(0,1300)); low=np.zeros((H,W),np.uint8); low[1130:]=1
cart[(low>0)&(zone==0)]=0
P['cart']=('02',cart)
# wheel (front): centre 152,1223
d=diff(small('02'),small('w02')); yy,xx=np.mgrid[:H,:W]
P['cartwheel']=('02',None)
np.save('work/dw02.npy',d)
P['man']=('03',deshadow(m0['man'],'03','p03a',1330,lo=.30))
mm=m0['man2']&(1-poly((715,980),(941,980),(941,1330),(715,1330)))&(1-poly((0,960),(424,960),(436,1330),(436,1520),(0,1520)))
P['man2']=('v03',deshadow(mm,'v03','p03a',1330,lo=.30))
s=m0['suv'].copy(); s[640:1440,:60]=1
s&=poly((0,560),(941,560),(941,1405),(872,1415),(860,1520),(800,1575),(700,1575),(600,1545),(565,1490),(540,1500),(500,1505),(440,1502),(395,1480),(375,1458),(0,1476))
P['suv']=('06',s)
for k,a in dict(boy='01',dad='05').items(): P[k]=(a,m0[k])
P['ribbon']=('04',m0['ribbon'])
bgp=poly((372,690),(392,780),(412,860),(432,940),(442,1000),(436,1050),(470,1035),(510,990),(580,960),(650,935),(692,915),(672,890),(640,860),(622,820),(600,775),(583,735),(568,690),(556,650),(562,610),(585,575),(640,530),(720,500),(800,480),(850,490),(900,530),(935,600),(941,640),(941,300),(0,300),(0,690),(30,680),(90,640),(180,615),(260,615),(310,630),(345,660))
bgl=poly((0,880),(20,960),(48,1010),(80,1045),(110,1062),(50,1072),(10,1110),(0,1120))
P['two']=('09',grab(small('09'),((m0['two']>0)&(bgp==0)&(bgl==0)).astype(np.uint8),9,np.ones((H,W),np.uint8)))
son=poly((590,462),(660,462),(720,495),(765,560),(790,640),(800,720),(812,800),(870,850),(941,868),(941,1672),(0,1672),(0,1215),(30,1200),(70,1215),(75,1150),(85,1090),(120,1075),(180,1065),(262,1080),(276,1150),(300,1140),(340,1080),(370,1020),(430,960),(530,925),(505,890),(480,850),(465,800),(440,765),(425,720),(400,690),(385,650),(390,600),(420,550),(480,500),(540,472))
P['son']=('p11a',cv2.morphologyEx(grab(small('p11a'),son,12,np.ones((H,W),np.uint8)),cv2.MORPH_OPEN,K(3)))
P['parcel']=('10',deshadow(m0['parcel'],'10','p10',1330))
P['card']=('11',m0['card'])
ph=np.zeros((H,W),np.uint8); x0,y0,x1,y1,R=177,224,762,1445,82
cv2.rectangle(ph,(x0+R,y0),(x1-R,y1),1,-1); cv2.rectangle(ph,(x0,y0+R),(x1,y1-R),1,-1)
for cx,cy in((x0+R,y0+R),(x1-R,y0+R),(x0+R,y1-R),(x1-R,y1-R)): cv2.circle(ph,(cx,cy),R,1,-1)
P['phone']=('12',ph)
P['thumb']=('07',m0['thumb']); P['wheel8']=('08',m0['wheel8']); P['hand1']=('01',m0['hand1']); P['hand5']=('05',m0['hand5'])
if __name__=='__main__':
    np.savez_compressed('work/m1.npz',**{k:v[1] for k,v in P.items() if v[1] is not None})
    def z(k,x,y,w,h,s):
        a,m=P[k]; al=soft(m)[...,None]; im=full(a)*al+np.array([0,255,0.])*(1-al); return cv2.resize(im[2*y:2*(y+h),2*x:2*(x+w)].astype(np.uint8),None,fx=s/2,fy=s/2,interpolation=3)
    cv2.imwrite('chk/g1.jpg',z('cart',0,600,941,820,1.9))
    cv2.imwrite('chk/g2.jpg',np.hstack([z('man',280,170,661,1360,.95),z('man2',280,170,661,1360,.95),z('suv',0,560,941,1112*1360//1360,.95)[:1056] if 0 else z('man',280,1000,400,520,1.2)[:10]*0]) if 0 else np.hstack([z('man',280,170,661,1360,1),z('man2',280,170,661,1360,1)]))
    cv2.imwrite('chk/g3.jpg',np.hstack([z('two',0,440,941,1232,1),z('son',0,440,941,1232,1)]))
    cv2.imwrite('chk/g4.jpg',np.hstack([z('suv',0,560,941,1112,1),z('parcel',340,960,601,1112-440,1)[:0]]) if 0 else np.hstack([z('suv',0,560,941,1112,.9),z('phone',130,190,680,1112,.9)]))
