from split3 import *
def polmask(cx,cy,rx,ry,spokes,w,rin,hub,rout=1.0):
    y,x=np.mgrid[:2*H,:2*W].astype(np.float32); x=x/2-cx; y=y/2-cy; R=np.hypot(x/rx,y/ry); A=np.degrees(np.arctan2(y/ry,x/rx))%360
    ri=np.interp(A,np.array(rin[0]+[360]),np.array(rin[1]+[rin[1][0]])).astype(np.float32); e=1.0/min(rx,ry)/2*1.6
    s=lambda d:np.clip(d/e+.5,0,1)
    a=np.maximum(s(R-ri),s(hub-R))
    for c in spokes:
        d=np.abs((A-c+180)%360-180); a=np.maximum(a,s(w-np.radians(d)*R)*(d<60))
    return a*s(rout-R),R,A
v02l=[[(780,1400),(840,1400),(832,1500),(812,1580),(802,1640),(788,1700),(792,1745),(818,1787),(753,1790),(746,1755),(733,1735),(737,1690),(748,1640),(754,1580),(756,1520)],
[(800,1400),(900,1400),(950,1455),(903,1512),(882,1552),(898,1600),(938,1670),(948,1740),(964,1765),(962,1795),(903,1776),(900,1742),(914,1738),(877,1690),(812,1590),(810,1500)],
[(1030,1420),(1125,1420),(1115,1500),(1108,1560),(1115,1600),(1106,1680),(1108,1745),(1133,1780),(1153,1823),(1083,1825),(1072,1800),(1057,1730),(1052,1640),(1047,1580),(1032,1465)],
[(1105,1420),(1215,1380),(1185,1470),(1198,1530),(1215,1590),(1208,1640),(1183,1700),(1168,1740),(1142,1796),(1107,1762),(1109,1730),(1132,1715),(1142,1640),(1145,1590),(1112,1500)],
[(770,1440),(800,1440),(790,1500),(745,1560),(715,1590),(705,1580),(720,1530),(750,1490)]]
def tight(img,cm,LGm,y0=1130):
    # refine leg contours with grabcut inside a narrow band
    roi=cv2.dilate(LGm,K(4)); roi[:y0]=0
    I=small(img); t=np.full((H,W),cv2.GC_BGD,np.uint8); t[roi>0]=cv2.GC_PR_BGD; t[(LGm>0)&(roi>0)]=cv2.GC_PR_FGD; t[(cv2.erode(LGm,K(5))>0)&(roi>0)]=cv2.GC_FGD
    x=slice(400,941); y=slice(1100,1420); tt=t[y,x].copy(); cv2.grabCut(I[y,x].copy(),tt,None,np.zeros((1,65)),np.zeros((1,65)),4,cv2.GC_INIT_WITH_MASK)
    g=np.zeros((H,W),np.uint8); g[y,x]=((tt==1)|(tt==3)); g=cv2.morphologyEx(g,cv2.MORPH_OPEN,K(1))
    g=(cv2.GaussianBlur(g.astype(np.float32),(0,0),1.6)>.5).astype(np.uint8)
    r=cm.copy(); z=(roi>0)|(LGm>0); r[z]=0; return ((r|g)|((LGm>0)&(np.arange(H)[:,None]<y0))).astype(np.uint8)
if __name__=='__main__':
    # cart body without the front wheel (w02) + donkey poses
    rear=ell(283,1234,115,99)  # rear wheel in w02
    d=diff(small('w02'),small('f02'))
    b=make('w02','f02',ALL,thr=8,close=3)
    under=poly(*[(x/1.5,1000+y/1.5) for x,y in[(10,0),(10,205),(55,212),(58,240),(90,248),(92,288),(210,300),(195,318),(192,350),(225,368),(262,365),(275,355),(560,335),(598,288),(672,265),(675,240),(760,225),(790,180),(1000,0)]])
    top2=(top.copy()); top2[1000:, :530]=0
    t=(b&top2)|under
    up=cv2.morphologyEx((d>7).astype(np.uint8),cv2.MORPH_CLOSE,K(3)); gap=poly((505,880),(700,880),(700,930),(560,960),(515,1000)); t[(gap>0)&(up==0)]=0
    rw=((d>11)&(rear>0)).astype(np.uint8); rw=cv2.morphologyEx(rw,cv2.MORPH_CLOSE,K(1)); rw[:1210]=0
    LB=np.zeros((H,W),np.uint8)
    for l in v02l: LB|=poly(*[(x/1.5,1000+(y-1260)/1.5) for x,y in l])
    body=(t|rw)&ALL
    A=tight('w02',body|LG,LG); Bm=tight('v02',body|LB,LB)
    A=biggest(A);Bm=biggest(Bm)
    wf=full('w02').astype(np.float32); vf=full('v02').astype(np.float32)
    save('cartA',wf,soft(A))
    # pose B: w02 left of the tail, v02 donkey on the right
    ramp=np.clip((np.arange(2*W)-2*470)/60,0,1)[None,:,None]; ramp=ramp*np.clip((np.arange(2*H)-2*1060)/40,0,1)[:,None,None]
    # board/shaft area of v02 = 02 content there
    mixv=wf*(1-ramp)+vf*ramp; save('cartB',mixv,soft(Bm))
    spA=[17,46,71,98,123,152,180,211,238,267,294,322,351]; rA=([0,30,60,90,120,150,180,195,210,240,270,300,330],[.74,.74,.77,.81,.80,.74,.73,.74,.80,.80,.79,.76,.74])
    a,R,Ang=polmask(160.7,1220.5,127,152,spA,.058,rA,.27,1.0); save('wheelA',full('02'),a)
    sp8=[27,60,91,123,154,184,214,243,271,300,329,358]
    a8,R8,A8=polmask(500,826,300,300,sp8,.056,([0,180],[.84,.84]),.245,.985)
    im8=full('08'); ang=(A8>32)&(A8<82)&(R8>.85); ang2=(A8>108)&(A8<140)&(R8>.9); ang3=(A8>150)&(A8<200)&(R8>.85)
    y,x=np.mgrid[:2*H,:2*W].astype(np.float32); f8=im8.copy()
    for sel,rot in((ang,180),(ang2,150),(ang3,150)):
        M=cv2.getRotationMatrix2D((1000,1652),-rot if False else rot,1); r=cv2.warpAffine(im8,M,(2*W,2*H)); s=cv2.GaussianBlur(sel.astype(np.float32),(0,0),4)[...,None]; f8=f8*(1-s)+r*s
    save('wheel8',f8,a8)
    # paper rim of the tear + flaps that sit over the wheel
    p8=full('p08'); dd=diff(small('p08'),small('p04')); hm=biggest(cv2.morphologyEx((dd>9).astype(np.uint8),cv2.MORPH_CLOSE,K(6))); hm=ni.binary_fill_holes(hm).astype(np.uint8)
    np.save('work/hm.npy',hm)
    hsv=cv2.cvtColor(im8,cv2.COLOR_BGR2HSV); br=cv2.GaussianBlur(cv2.cvtColor(im8,6),(0,0),2)
    fl=np.zeros((2*H,2*W),np.uint8); fl[(R8>=.985)]=1; fl[ang&(br>120)]=1; fl[ang3&(hsv[...,1]>170)&(hsv[...,2]>110)]=1
    np.save('work/fl.npy',fl)
    # men
    hem=poly(*[(x+280,y+170) for x,y in[(15,-200),(661,-200),(661,1100),(560,1130),(572,1228),(545,1236),(520,1226),(470,1250),(450,1268),(370,1266),(300,1276),(210,1234),(130,1226),(60,1204),(12,1192),(0,1150),(0,-200)]])
    shoes=poly(*[(x+280,y+170) for x,y in[(15,1180),(4,1232),(45,1264),(68,1294),(130,1302),(162,1301),(160,1280),(127,1240),(122,1222)]])|poly(*[(x+280,y+170) for x,y in[(470,1240),(461,1300),(469,1336),(500,1339),(530,1326),(620,1286),(646,1262),(636,1239),(600,1243),(558,1247),(546,1210)]])
    man=biggest(cv2.morphologyEx((m0['man']&hem)|shoes,cv2.MORPH_OPEN,K(3)))
    save('man',full('03'),soft(man))
    L2=[(862,640),(859,830),(853,950),(836,1080),(828,1140),(818,1246),(817,1312),(900,1322),(976,1320),(980,1331),(1060,1327),(1143,1320),(1143,1298),(1086,1254),(1087,1000),(1090,860),(1085,790),(1100,640),(1100,570),(1322,900),(1322,-200),(661,-200),(661,640)]
    body2=poly(*[(x-661+280,y+170) for x,y in L2])
    man2=m0['man2']&body2; man2|=body2&poly((440,1100),(706,1100),(706,1440),(760,1460),(765,1510),(430,1510)); man2=biggest(cv2.morphologyEx(man2,cv2.MORPH_OPEN,K(3)))
    save('man2',full('v03'),soft(man2))
    s=P['suv'][1].copy(); s&=1-poly((940,1385),(872,1400),(840,1560),(941,1660)); s=cv2.morphologyEx(s,cv2.MORPH_CLOSE,K(7))
    low=(np.arange(H)[:,None]>1490)&(np.arange(W)[None]>520); s[low&(ell(709,1395,163,180)==0)]=0; s|=ell(709,1395,162,178); s[1330:1375,900:]=1
    s=ni.binary_fill_holes(biggest(s)).astype(np.uint8); save('suv',full('06'),soft(s))
    rim=np.clip((1-np.sqrt((((np.mgrid[:2*H,:2*W][1]/2-730)/84)**2+((np.mgrid[:2*H,:2*W][0]/2-1403)/107)**2)))*40+.5,0,1); save('rim',full('06'),rim)
    for k in('boy','dad','two','son','phone'):
        a,m=P[k]; m=ni.binary_fill_holes(np.pad(m,((1,1),(1,1)),mode='edge'))[1:-1,1:-1].astype(np.uint8) if k not in('two','son') else m; save(k,full(a),soft(m)); M_=m
    two=P['two'][1]&(1-poly((325,660),(348,660),(380,770),(372,775),(352,740),(338,690))); save('two',full('09'),soft(biggest(cv2.morphologyEx(two,cv2.MORPH_OPEN,K(3)))))
    sn=P['son'][1]&(1-poly((268,1155),(300,1150),(296,1190),(272,1200))); save('son',full('p11a'),soft(biggest(sn)))
    save('parcel',full('10'),soft(biggest(P['parcel'][1]&poly((0,0),(941,0),(941,1385),(925,1392),(590,1458),(560,1462),(500,1400)))))
    # card: complete paper (thumb notch filled)
    cm=np.zeros((H,W),np.uint8); q=np.int32([(207,874),(325,863),(363,1140),(244,1148)]); 
    cv2.imwrite('chk/card.jpg',cv2.resize(small('11')[840:1180,180:400],None,fx=3,fy=3))
    for k,b in(('hand1','v01'),('hand5','v05'),('thumb','p07'),('thread','p07')):
        a=P[k][0] if k in P else '07'; m=cv2.dilate(m0[k],K(3 if k!='thread' else 1)); save(k,full(a),np.clip(cv2.GaussianBlur(cv2.resize(m.astype(np.float32),(2*W,2*H)),(0,0),4 if k!='thread' else 1.2),0,1))
    save('ribbon',full('04'),soft(m0['ribbon'],shrink=.1))
    gnd=np.zeros((H,W),np.uint8); gnd[1240:1500]=1
    shadow('sh_cart','02','f02',(A|ell(161,1220,127,152)),gnd,ext=3)
    g=np.zeros((H,W),np.uint8); g[1380:1672]=1; shadow('sh_man','03','p03a',man,g&poly((250,1400),(941,1400),(941,1672),(250,1672)),ext=3)
    g=np.zeros((H,W),np.uint8); g[1440:1600]=1; shadow('sh_suv','06','f06',s,g,ext=3)
    g=np.zeros((H,W),np.uint8); g[1280:1500]=1; shadow('sh_parcel','10','p10',P['parcel'][1],g,ext=3)
    shadow('sh_phone','12','p12',P['phone'][1],ALL,ext=3)
