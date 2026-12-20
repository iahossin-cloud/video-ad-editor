import numpy as np, wave
SR=48000; DUR=30.0
out=np.zeros(int(SR*DUR)+SR,np.float32)
rng=np.random.default_rng(7)
def lp(x,a):  # one-pole lowpass, a can be array
    y=np.empty_like(x); s=0.0
    a=np.broadcast_to(a,x.shape)
    for i in range(len(x)): s+= a[i]*(x[i]-s); y[i]=s
    return y
def whoosh(d=0.45,gain=0.25):
    n=int(d*SR); t=np.linspace(0,1,n); x=rng.standard_normal(n)
    cut=0.02+0.25*np.sin(np.pi*t)**2
    y=lp(x,cut)-lp(lp(x,cut),0.01)
    env=np.sin(np.pi*t)**1.5
    return gain*y*env/ (np.abs(y).max()+1e-9)
def paper(d=0.22,gain=0.18):
    n=int(d*SR); t=np.linspace(0,1,n); x=rng.standard_normal(n)
    crk=(rng.random(n)<0.02).astype(float)*rng.random(n)*4
    y=x-lp(x,0.3); y=y*(0.35+crk)
    env=np.exp(-4*t)*(1-np.exp(-60*t))
    return gain*y*env/(np.abs(y).max()+1e-9)
def thud(gain=0.55,f0=62):
    n=int(0.35*SR); t=np.arange(n)/SR
    s=np.sin(2*np.pi*(f0*t+15*(1-np.exp(-30*t))/30))*np.exp(-11*t)
    c=rng.standard_normal(n)*np.exp(-90*t)*0.5
    y=s+lp(c,0.2)*3
    return gain*y/(np.abs(y).max()+1e-9)
def knock(gain=0.4):
    n=int(0.25*SR); t=np.arange(n)/SR
    y=np.sin(2*np.pi*140*t)*np.exp(-25*t)+0.6*np.sin(2*np.pi*310*t)*np.exp(-40*t)+lp(rng.standard_normal(n),0.3)*np.exp(-60*t)
    return gain*y/(np.abs(y).max()+1e-9)
def swell(d=1.0,gain=0.2):
    n=int(d*SR); t=np.linspace(0,1,n); x=rng.standard_normal(n)
    y=lp(x,0.01+0.06*t); env=t**2*(1-t)**0.3
    return gain*y*env/(np.abs(y).max()+1e-9)
def add(sig,t):
    i=int(t*SR); out[i:i+len(sig)]+=sig[:len(out)-i]
for t in [0.0,3.68,5.12,7.36,13.36,13.51,19.92,23.36,25.28]: add(whoosh(0.5,0.22),t)
add(whoosh(0.7,0.2),22.0)
add(swell(1.0,0.22),21.1)
caps_in=[0.60,7.20,9.95,12.30,15.38,20.10,23.36,28.62]
seals=[0.95,7.365,10.525,12.60,15.85,20.40,23.70,29.091,29.33]
for t in caps_in: add(paper(0.25,0.16),t)
for t in seals: add(thud(0.45 if t<29 else 0.6),t)
add(paper(0.35,0.2),1.80)       # banner
add(knock(0.38),9.33); add(knock(0.22),9.45)   # grate lands
for t in [24.25,24.58,25.05]: add(paper(0.2,0.12),t+0.35)
for t in [16.05,16.65,17.20,17.65,18.0]: add(paper(0.15,0.07),t)
out=out[:int(SR*DUR)]
out=np.clip(out,-1,1)
with wave.open('sfx.wav','wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out*32767).astype(np.int16).tobytes())
print('sfx ok', np.abs(out).max())
