import numpy as np, wave, sys
from render import EV, SP, SLOW0, SLOWK, TLIM, TSLOW_END, THOLD, TEND, FPS
SR=48000; n=int(TEND*SR); out=np.zeros(n); t=np.arange(n)/SR
rng=np.random.default_rng(11)
def vt(s): return s if s<SLOW0 else SLOW0+(s-SLOW0)*SLOWK   # sim time -> video time
def add(sig,t0):
    i=int(t0*SR); j=min(n,i+len(sig))
    if 0<=i<n: out[i:j]+=sig[:j-i]
BASE=[293.7,370.0,440.0,554.4]   # D major-ish per colour of the eater
def pop(f,size):
    d=0.12+0.25*size; tt=np.arange(int(d*SR))/SR
    fs=f*(1+0.6*np.exp(-tt*60))
    ph=2*np.pi*np.cumsum(fs)/SR
    return (np.sin(ph)+0.3*np.sin(2*ph))*np.exp(-tt*(28-14*size))*np.minimum(1,tt*1500)
cnt={}
for (te,ex,ey,er,ecol,acol,ar) in EV:
    tv=vt(te); fb=int(tv*FPS); cnt[fb]=cnt.get(fb,0)+1
    if cnt[fb]>4: continue
    size=min(1,er/60); f=BASE[acol]*(2 if er<14 else 1)*(1.0 if er<30 else 0.5)
    add((0.10+0.25*size)*pop(f*rng.uniform(0.99,1.01),size),tv)
b=np.exp(-np.arange(int(0.5*SR))/SR*9)
for (ts,sx,sy,sr,sc) in SP:
    tv=vt(ts); L=int(0.5*SR); nz=rng.normal(0,1,L); nz=np.convolve(nz,np.ones(6)/6,'same')
    add(0.22*nz*b,tv)
    tt=np.arange(L)/SR
    for k,m in enumerate((1,1.5,2,3)):
        add(0.05*np.sin(2*np.pi*BASE[sc]*m*tt)*np.exp(-tt*(6+k*2)),tv+0.02*k)
# soft pad bed
ph=2*np.pi*73.4*t
pad=(np.sin(ph)+0.4*np.sin(1.5*ph+0.2)+0.2*np.sin(2*ph))*0.045*np.minimum(1,t/0.5)*(t<TSLOW_END)
out+=pad
# clock ticks last 5 sim seconds
for s in np.arange(19.0,TLIM,0.5):
    tv=vt(s); tt=np.arange(int(0.05*SR))/SR
    add((0.14 if s%1==0 else 0.08)*np.sin(2*np.pi*(1800 if s%1==0 else 1400)*tt)*np.exp(-tt*120),tv)
# start thump
tt=np.arange(int(0.5*SR))/SR; add(0.45*np.sin(2*np.pi*(50+70*np.exp(-tt*14))*tt)*np.exp(-tt*7),0)
# finale: gong + chord
tt=np.arange(int(4.0*SR))/SR
add(0.35*np.sin(2*np.pi*(60+40*np.exp(-tt*8))*tt)*np.exp(-tt*2.5),TSLOW_END)
for k,f in enumerate((293.7,370.0,440.0,587.3,880.0)):
    add(0.08*np.sin(2*np.pi*f*tt)*np.minimum(1,tt*30)*np.exp(-tt*0.9),TSLOW_END+0.3+0.06*k)
out*=np.clip((TEND-t)/1.0,0,1)
out=np.tanh(out*1.3); out*=0.9/np.abs(out).max()
st=np.stack([out,out],1)
with wave.open(sys.argv[1],'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st*32767).astype(np.int16).tobytes())
