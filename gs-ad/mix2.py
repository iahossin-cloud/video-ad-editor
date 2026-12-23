import numpy as np,librosa,soundfile as sf,pyloudnorm as pyln
from scipy.signal import butter,sosfilt,sosfiltfilt
from scipy.ndimage import uniform_filter1d as UF
SR=48000;DUR=35.6;N=int(SR*DUR);db=lambda x:10**(x/20)
def ld(n,mono=False):
    y,_=librosa.load(f'sfx/{n}.mp3' if not n.startswith('work') else n,sr=SR,mono=mono); return np.vstack([y,y]) if y.ndim==1 else y
def fade(y,a,b):
    y=y.copy();n=y.shape[-1];a=min(int(a*SR),n//2);b=min(int(b*SR),n//2)
    if a:y[...,:a]*=np.sin(np.linspace(0,np.pi/2,a))**1
    if b:y[...,-b:]*=np.cos(np.linspace(0,np.pi/2,b))
    return y
def add(B,y,t):
    i=int(t*SR);j=max(0,-i);i=max(i,0);n=min(y.shape[-1]-j,B.shape[-1]-i)
    if n>0:B[...,i:i+n]+=y[...,j:j+n]
# ---- voice (supplied recording, only the pauses re-timed)
v,_=librosa.load('work/vo2_raw.wav',sr=SR,mono=True); v=sosfiltfilt(butter(2,75,'hp',fs=SR,output='sos'),v)
VO=np.zeros(N)
SEG=((.95,3.0,-.29),(3.7,5.75,-.67),(7.2,10.1,-1.46),(10.5,12.75,-.69),(13.2,14.45,-.99),(14.72,16.95,-1.34),(17.4,18.28,-1.28),(18.42,20.12,-1.34),(20.32,22.2,-1.39),(22.45,25.42,-.85),(25.7,27.13,-1.28),(27.15,28.98,-1.33),(29.55,30.7,1.22),(31.03,32.7,2.34))
def lev(x): e=np.sqrt(np.maximum(UF(x**2,2400),0)); return 20*np.log10(np.sqrt((x[e>e.max()*.1]**2).mean()))
LV=[lev(v[int(a*SR):int(b*SR)]) for a,b,o in SEG]; md=np.median(LV); print('phrase dB',np.round(LV,1))
for (a,b,o),l in zip(SEG,LV): add(VO,fade(v[int(a*SR):int(b*SR)]*db(.6*(md-l)),.02,.05),a+o)
env=np.sqrt(np.maximum(UF(VO**2,960),0))+1e-6; th=db(-20); g=np.where(env>th,(env/th)**(-.35),1); g=UF(g,1440); VO=VO*g
m=pyln.Meter(SR); VO*=db(-15.0-m.integrated_loudness(VO))
# ---- music: oud for the past, modern section for the app, cut dead before the knocks, last chord after the closing line
mu=ld('music_UdK6'); bt=librosa.beat.beat_track(y=librosa.to_mono(mu),sr=SR,units='time')[1]
M=np.zeros((2,N)); off=3.05
c1=bt[np.argmin(abs(bt-(17.4+off)))]; c2=bt[np.argmin(abs(bt-26.1))]; T=c1-off; x=.10
def seg(a,b,fi,fo): return fade(mu[:,int(a*SR):int(b*SR)],fi,fo)
s1=seg(off,c1+x,.25,2*x); add(M,s1,0); STOP=27.32; s2=seg(c2-x,c2+STOP-T,2*x,.05); add(M,s2,T-x)
s3=seg(45.9,51.48,.6,1.5); 
r=[20*np.log10(np.sqrt((mu[:,int(t*SR):int((t+.5)*SR)]**2).mean())+1e-9).round(1) for t in np.arange(44,53.5,.5)]; print('tail',r)
on=librosa.onset.onset_detect(y=librosa.to_mono(mu[:,45*SR:]),sr=SR,units='time')+45; print('onsets',on.round(2)); 
ch=47.59; ST=31.70-(ch-45.9); add(M,s3*db(4),ST); print('chord',ch,'seg3 starts',ST,'join',c1,c2,T)
L=m.integrated_loudness(M.T); M*=db(-17.3-L)
# lift the quiet intro a touch
t=np.arange(N)/SR; M*=np.interp(t,[0,2.2,2.8,40],[db(13),db(10),1,1])
d=(np.abs(VO)>db(-38)).astype(float); k=int(.18*SR); d=UF(d,k); d=np.clip(d*3,0,1); d=UF(d,int(.22*SR)); M*=db(-8.5*d)
# ---- effects, each on the frame of its move
F=np.zeros((2,N))
def fx(n,t,pk,a=0,b=None,fi=.01,fo=.08,lp=None,hp=None,sp=1.,pan=0.):
    y=ld(n)[:,int(a*SR):None if b is None else int(b*SR)]
    if sp!=1: y=np.vstack([np.interp(np.arange(0,y.shape[1]-1,sp),np.arange(y.shape[1]),c) for c in y])
    if lp:y=sosfilt(butter(2,lp,'lp',fs=SR,output='sos'),y)
    if hp:y=sosfilt(butter(2,hp,'hp',fs=SR,output='sos'),y)
    p=np.percentile(np.abs(y),99.95); y=np.tanh(y/p*.8)/np.tanh(.8)*db(pk); y=fade(y,fi,fo)*np.array([[1-max(pan,0)*.6],[1+min(pan,0)*.6]]); add(F,y,t)
fx('peel_eTi7',0,-15,.45,1.35,fi=.005); fx('rip_8GEI',.76,-10,.5,1.15); fx('box_CgYc',1.0,-18,.3,.9)
fx('whoosh_ZxEP',2.66-.48,-15,lp=5000)
fx('cart_nP6y',2.55,-17,.4,3.8,fi=.3,fo=.35); fx('cart_9AuB',2.7,-20,.5,3.7,fi=.3,fo=.4)
fx('rip_H92y',5.58,-17,.55,1.1); fx('fabric_FCUE',6.1,-20,.2,1.7,fi=.15,fo=.25); fx('rip_8GEI',7.42,-18,.5,1.0,sp=1.15); fx('fabric_FCUE',7.75,-21,.6,1.8,fi=.1,fo=.2)
fx('whoosh_PrU5',9.12-.54,-15); fx('truck_6Yrp',9.2,-19,.6,2.9,fi=.5,fo=.5); fx('truck_sH5g',10.55,-17,.9,2.6,fi=.2,fo=.4); fx('whoosh_ZxEP',10.68-.48,-13,sp=1.1)
fx('rip_H92y',12.05,-16,.55,1.1); fx('fold_yxuR',13.74,-22,.2,.6); fx('fold_577S',14.75,-14,.3,.95); fx('fold_yxuR',15.12,-14,.3,.9); fx('whoosh_PrU5',15.62-.54,-17)
fx('tissue_EFJF',18.3,-17,.35,1.1); fx('tap_mMdb',18.75-.2,-20)
for a,pn in((19.2,.5),(21.42,0),(23.76,-.5)): fx('tap_mMdb',a-.2,-14,pan=pn); fx('fabric_FCUE',a,-25,.9,1.5,fi=.05,fo=.2)
for a,pk,pn in((19.12,-17,0),(22.45,-20,-.7),(23.45,-20,.7)): fx('box_LkQ6',a-.18,pk,.05,.8,pan=pn)
fx('fold_577S',24.42,-14,.25,.9); fx('rip_8GEI',24.72,-16,.5,1.0,sp=1.2); fx('whoosh_ZxEP',26.0-.48,-19,lp=3500)
fx('box_CgYc',27.27-.41,-8)
fx('knock_mS0U',27.75-.30,-3.5,0,.75,fo=.3); fx('knock_mS0U',28.05-.30,-4.5,.2,1.3,fo=.4); F[:, :]=F
fx('whoosh_PrU5',28.34-.54,-24,lp=3000); fx('peel_eTi7',28.45,-17,.5,1.2); fx('rip_H92y',29.06,-17,.55,1.1); fx('tissue_EFJF',29.35,-20,.35,1.4); fx('fabric_FCUE',29.4,-20,.2,1.6,fi=.15,fo=.3)
fx('rip_8GEI',30.5,-21,.55,.95,lp=6000); fx('rip_H92y',33.2,-18,.55,1.1); fx('whoosh_PrU5',33.6-.54,-24,lp=3500)
# small room tail on the knocks/box
rng=np.random.RandomState(1); n=int(.5*SR); ir=rng.randn(2,n)*np.exp(-np.arange(n)/SR*11); ir=sosfilt(butter(2,2600,'lp',fs=SR,output='sos'),ir); ir/=np.sqrt((ir**2).sum(1))[:,None]
a,b=int(27.2*SR),int(28.5*SR)
for c in(0,1): w=__import__('scipy.signal',fromlist=['x']).fftconvolve(F[c,a:b],ir[c])*.16; F[c,a:a+len(w)]+=w
rt=sosfilt(butter(2,700,"lp",fs=SR,output="sos"),rng.randn(2,N)); rt*=db(-60)/rt.std(); mix=VO[None]+M+F+rt; mix=fade(mix,0,.25)
mix*=db(-1.0404)  # same gain as the previous mix, so music and effects stay where they were
# look-ahead limiter at -1.3 dB
pk=np.abs(librosa.resample(mix,orig_sr=SR,target_sr=SR*2)).max(0); pk=np.maximum(pk[::2][:N],pk[1::2][:N]); c=db(-1.3); from scipy.ndimage import minimum_filter1d
gr=minimum_filter1d(np.minimum(1,c/np.maximum(pk,1e-9)),481); gr=UF(gr,240); mix*=np.minimum(gr,1)
print('LUFS',m.integrated_loudness(mix.T),'peak',20*np.log10(np.abs(mix).max()),'VO-M in speech dB',20*np.log10(np.sqrt((VO[d>.5]**2).mean())/np.sqrt((M[:,d>.5]**2).mean())))
np.save('out/vo_new.npy',VO.astype('f4')); sf.write('out/mix2.wav',mix.T,SR,subtype='PCM_24')
e=lambda y:[int(round(20*np.log10(np.sqrt((y[...,int(i*SR/2):int((i+1)*SR/2)]**2).mean())+1e-5))) for i in range(int(DUR*2))]
print('VO',e(VO));print('MU',e(M));print('FX',e(F))
