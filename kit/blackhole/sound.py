import numpy as np, wave, sys
from scipy.signal import butter, lfilter
from render import S, TL, TR, DR, THOLD, TEND, N, FPS
SR=48000; n=int(TEND*SR); out=np.zeros(n); t=np.arange(n)/SR
rng=np.random.default_rng(7)
penta=[0,2,4,7,9]
def note(k): return 196*2**((penta[k%5]+12*(k//5))/12)
def add(sig,t0):
    i=int(t0*SR); j=min(n,i+len(sig))
    if 0<=i<n: out[i:j]+=sig[:j-i]
def pluck(f,d=0.22,dec=22):
    tt=np.arange(int(d*SR))/SR
    return (np.sin(2*np.pi*f*tt)+0.25*np.sin(2*np.pi*2.01*f*tt))*np.exp(-tt*dec)*np.minimum(1,tt*900)
et=S['eat_t']; row=S['row']
fin=np.isfinite(et)
fr=np.where(fin,np.round(et*FPS),-1).astype(int)
# eat plucks (max 5 per frame), pitch from colour row (top = high)
for f in range(fr.max()+1):
    idx=np.where(fr==f)[0]
    if len(idx)==0: continue
    sel=rng.choice(idx,min(5,len(idx)),replace=False)
    g=0.10/np.sqrt(len(sel))
    for k in sel:
        add(g*pluck(note(int((1-row[k])*9)+3)*rng.uniform(0.997,1.003)),f/FPS+rng.uniform(0,1/FPS))
# drone rising with fraction eaten
frac=np.interp(t,np.arange(len(S['eats']))/FPS,np.cumsum(S['eats'])/N)
frq=50+40*frac; ph=2*np.cumsum(np.pi*frq/SR)
dr=(np.sin(ph)+0.5*np.sin(2*ph+0.3)+0.25*np.sin(3*ph))*(0.05+0.09*frac)
dr*=np.minimum(1,t/0.4)*(t<TL+0.75)
out+=dr
# start thump
tt=np.arange(int(0.6*SR))/SR; add(0.5*np.sin(2*np.pi*(45+60*np.exp(-tt*12))*tt)*np.exp(-tt*6),0)
# collapse: swell then whoosh at flash
b,a=butter(2,[300/(SR/2),6000/(SR/2)],'band')
L=int((TR-TL+0.3)*SR); nz=lfilter(b,a,rng.normal(0,1,L)); env=np.linspace(0,1,L)**3
add(0.25*nz*env,TL)
# rewind: rising sweep + sparkles
L=int(DR*SR); tt=np.arange(L)/SR; u=tt/DR
fsw=120*2**(u*4); phs=2*np.pi*np.cumsum(fsw)/SR
add(0.08*np.sin(phs)*np.sin(np.pi*u)**0.5,TR)
for k in range(140):
    uu=rng.uniform(0,1)**0.7; tk=TR+uu*DR
    add(0.035*pluck(rng.choice([note(j) for j in range(8,16)]),0.15,30),tk)
# final chord
tt=np.arange(int(3.0*SR))/SR
for f in (261.6,329.6,392.0,523.3,784.0):
    add(0.09*np.sin(2*np.pi*f*tt)*np.minimum(1,tt*40)*np.exp(-tt*1.1),THOLD)
out*=np.clip((TEND-t)/1.0,0,1)
out=np.tanh(out*1.4); out*=0.9/np.abs(out).max()
st=np.stack([out,out],1)
with wave.open(sys.argv[1],'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st*32767).astype(np.int16).tobytes())
