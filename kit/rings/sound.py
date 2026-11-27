import numpy as np, wave, sys
from scipy.signal import butter, lfilter
from render import S, TEND, nr
SR=48000; n=int(TEND*SR); out=np.zeros(n)
rng=np.random.default_rng(3)
penta=[0,2,4,7,9]
def note(k): return 220*2**((penta[k%5]+12*(k//5))/12)
def add(sig,t):
    i=int(t*SR); j=min(n,i+len(sig))
    if i<n: out[i:j]+=sig[:j-i]
for (t,kind,ring) in S['events']:
    if kind=='bounce':
        f=note(nr-1-ring+3)*rng.uniform(0.995,1.005); d=0.35; tt=np.arange(int(d*SR))/SR
        s=(np.sin(2*np.pi*f*tt)+0.3*np.sin(2*np.pi*2*f*tt)+0.12*np.sin(2*np.pi*3.01*f*tt))*np.exp(-tt*14)*np.minimum(1,tt*800)
        add(0.28*s,t)
    else:
        d=0.6; tt=np.arange(int(d*SR))/SR
        b,a=butter(2,[2500/(SR/2),9000/(SR/2)],'band'); nz=lfilter(b,a,rng.normal(0,1,len(tt)))*np.exp(-tt*9)
        add(0.35*nz,t)
        for k,dl in enumerate((0,0.06,0.12)):
            f=note(nr-1-ring+8+k*2); tt2=np.arange(int(0.5*SR))/SR
            add(0.18*np.sin(2*np.pi*f*tt2)*np.exp(-tt2*7)*np.minimum(1,tt2*500),t+dl)
te=S['escaped']; tt=np.arange(int(3.5*SR))/SR
for f in (261.6,329.6,392.0,523.3,659.3):
    add(0.12*np.sin(2*np.pi*f*tt)*np.minimum(1,tt*6)*np.exp(-tt*0.9),te)
for k in range(30):
    f=rng.uniform(1500,3500); t2=np.arange(int(0.15*SR))/SR
    add(0.05*np.sin(2*np.pi*f*t2)*np.exp(-t2*30),te+rng.uniform(0,2.5))
# soft pad drone
t=np.arange(n)/SR
pad=0.035*(np.sin(2*np.pi*110*t)+0.6*np.sin(2*np.pi*164.8*t+1))*(0.7+0.3*np.sin(2*np.pi*0.2*t))
pad*=np.minimum(1,t/1.0)*np.clip((TEND-t)/1.2,0,1)
out+=pad
out*=np.clip((TEND-t)/1.0,0,1)
out=np.tanh(out*1.3); out*=0.9/np.abs(out).max()
st=np.stack([out,out],1)
with wave.open(sys.argv[1],'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st*32767).astype(np.int16).tobytes())
