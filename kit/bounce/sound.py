import numpy as np, wave, sys
from render import S, TEND, TD, B, NB
SR=48000; n=int(TEND*SR); out=np.zeros(n)
rng=np.random.default_rng(4)
scale=[0,3,5,7,10]  # minor pentatonic
def note(k): return 196*2**((scale[k%5]+12*(k//5))/12)
def add(sig,t,g=1.0):
    i=int(t*SR); j=min(n,i+len(sig))
    if 0<=i<n: out[i:j]+=g*sig[:j-i]
for k,(t,x,y,m) in enumerate(B):
    idx=int(k*14/NB); f=note(idx)*rng.uniform(0.997,1.003)
    d=0.4; tt=np.arange(int(d*SR))/SR
    s=(np.sin(2*np.pi*f*tt)+0.25*np.sin(2*np.pi*2.0*f*tt)+0.1*np.sin(2*np.pi*4.02*f*tt))*np.exp(-tt*(10+k*0.25))*np.minimum(1,tt*900)
    click=rng.normal(0,1,240)*np.exp(-np.arange(240)/40)
    add(0.26*s,t); add(0.05*click,t)
# rising whoosh tied to speed
fr=S['frames']; tt=np.arange(n)/SR
mult=np.interp(tt,np.arange(len(fr))/30,[q[2] for q in fr])
ph=np.cumsum(2*np.pi*(60+18*mult)/SR)
hum=0.03*np.sin(ph)*np.clip(mult/19,0,1)**0.7*(tt<TD)
out+=hum
pad=0.03*(np.sin(2*np.pi*98*tt)+0.5*np.sin(2*np.pi*146.8*tt+1))*np.minimum(1,tt/1.5)*np.clip((TEND-tt)/1.5,0,1)
out+=pad
# finale: burst + shimmer chord
nz=rng.normal(0,1,int(0.8*SR)); e=np.exp(-np.arange(len(nz))/SR*7)
from scipy.signal import butter,lfilter
b,a=butter(2,[300/(SR/2),6000/(SR/2)],'band'); add(0.35*lfilter(b,a,nz)*e,TD)
t2=np.arange(int(4.5*SR))/SR
for k,f in enumerate((196,293.7,392,466.2,587.3,784)):
    add(0.1*np.sin(2*np.pi*f*t2+k)*np.minimum(1,t2*8)*np.exp(-t2*0.8)*(1+0.2*np.sin(2*np.pi*5*t2)),TD+0.03*k)
for k in range(25):
    f=rng.uniform(1800,4000); t3=np.arange(int(0.2*SR))/SR
    add(0.04*np.sin(2*np.pi*f*t3)*np.exp(-t3*25),TD+rng.uniform(0.1,3))
out*=np.clip((TEND-tt)/1.0,0,1)
out=np.tanh(out*1.4); out*=0.9/np.abs(out).max()
st=np.stack([out,out],1)
with wave.open(sys.argv[1],'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st*32767).astype(np.int16).tobytes())
