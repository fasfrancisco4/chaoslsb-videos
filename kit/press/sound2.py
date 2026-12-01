import numpy as np, json, wave, sys
from scipy.signal import lfilter, butter
V=sys.argv[1]; ev=json.load(open(f"events{V}.json")); FPS=30; SR=44100; spf=SR//FPS
n=len(ev)*spf; out=np.zeros(n+SR); rng=np.random.default_rng(int(V))
def lp(x,fc,o=2): b,a=butter(o,fc/(SR/2)); return lfilter(b,a,x)
def bp(x,lo,hi): b,a=butter(2,[lo/(SR/2),hi/(SR/2)],'band'); return lfilter(b,a,x)
def env(v): return np.interp(np.arange(n),np.arange(len(v))*spf,np.asarray(v,float))
A=lambda k:np.array([e[k] for e in ev]); mov,con,rnd,brk,hits,stall,crk=A("mov"),A("contact"),A("r"),A("broke"),A("hits"),A("stall"),A("crack")
snd=[e["snd"] for e in ev]; t=np.arange(n)/SR
movE=lp(env(mov>0.05),8,1); conE=lp(env(np.minimum(1,con/60)),10,1); stE=lp(env(stall),3,1)
f0=48-10*conE-8*stE; ph=2*np.pi*np.cumsum(f0)/SR
hum=lp(sum(np.sin(k*ph)/k for k in range(1,9)),400)*0.22*movE*(0.6+0.8*conE)
out[:n]+=hum+bp(rng.standard_normal(n),900,3500)*0.035*movE+lp(rng.standard_normal(n),180)*1.4*conE*(movE>0.2)
# diamond: rising whine + metal creaks
wf=700+1600*np.clip(np.cumsum(stall_e:=env(stall))/SR/4,0,1); out[:n]+=np.sin(2*np.pi*np.cumsum(wf)/SR)*0.06*stE
creak=bp(rng.standard_normal(n),250,700)*(np.sin(2*np.pi*3.3*t)>0.7)*0.5*stE; out[:n]+=creak
for f in range(1,len(ev)):
    if crk[f]>0 and crk[f-1]==0:
        s=f*spf; L=int(0.6*SR); tt=np.arange(L)/SR
        out[s:s+L]+=bp(rng.standard_normal(L),600,6000)*np.exp(-tt*12)*1.3+np.sin(2*np.pi*90*tt)*np.exp(-tt*6)*0.6
for ri in range(3):
    fr=np.nonzero(rnd==ri)[0]; s0=fr[0]*spf; L=int(0.6*SR)
    out[s0:s0+L]+=bp(rng.standard_normal(L),300,2500)*np.sin(np.linspace(0,np.pi,L))**2*0.18
    c=fr[con[fr]>0]
    if len(c):
        s=c[0]*spf; tt=np.arange(int(0.5*SR))/SR
        out[s:s+len(tt)]+=np.sin(2*np.pi*55*tt)*np.exp(-tt*9)*0.8+lp(rng.standard_normal(len(tt)),900)*np.exp(-tt*30)*1.5
for f in np.nonzero(brk>0)[0]:
    k=brk[f]; s=f*spf; a=min(1.0,np.sqrt(k)/10); m=snd[f]
    lo,hi,dec={"wet":(200,1800,40),"paper":(1200,6000,25),"plastic":(1500,7000,70),"egg":(1800,8000,80),"glass":(2500,10000,90),"wood":(250,2200,30),"rock":(180,2600,28)}.get(m,(1000,5000,50))
    L=int(0.08*SR); out[s:s+L]+=bp(rng.standard_normal(L),lo,hi)*np.exp(-np.arange(L)/SR*dec)*a*1.1
    if m in("plastic","glass"):
        for _ in range(min(6,1+k//6)):
            fq=rng.uniform(900,2600) if m=="plastic" else rng.uniform(2800,6500); L=int(0.06*SR); tt=np.arange(L)/SR; o=s+rng.integers(0,spf)
            out[o:o+L]+=np.sin(2*np.pi*fq*tt)*np.exp(-tt*60)*a*0.3
for f in np.nonzero(hits>0)[0]:
    for _ in range(min(14,hits[f])):
        fq=rng.uniform(1200,3800); L=int(0.04*SR); tt=np.arange(L)/SR; o=f*spf+rng.integers(0,spf)
        out[o:o+L]+=np.sin(2*np.pi*fq*tt)*np.exp(-tt*90)*0.09
bangs=np.array([e.get("bang",0) for e in ev])
for f in np.nonzero(bangs>0)[0]:
    s=f*spf; L=int(2.2*SR); tt=np.arange(L)/SR
    boom=lp(rng.standard_normal(L),300)*np.exp(-tt*2.5)*3.0+np.sin(2*np.pi*42*tt*(1-0.15*tt))*np.exp(-tt*2)*1.4
    clang=sum(np.sin(2*np.pi*fq*tt)*np.exp(-tt*dk) for fq,dk in ((523,3),(817,4),(1243,5),(1907,7)))*0.25
    out[s:s+L]+=boom+clang+bp(rng.standard_normal(L),2000,9000)*np.exp(-tt*5)*0.6
    for k in range(9):
        o=s+int(rng.uniform(0.25,1.4)*SR); L2=int(0.3*SR); t2=np.arange(L2)/SR; fq=rng.uniform(300,900)
        out[o:o+L2]+=(np.sin(2*np.pi*fq*t2)+0.5*np.sin(2*np.pi*fq*2.7*t2))*np.exp(-t2*14)*0.35
    L3=int(3*SR); t3=np.arange(L3)/SR; out[s:s+L3]+=bp(rng.standard_normal(L3),800,5000)*np.exp(-t3*0.9)*0.12
pops=np.array([e.get("pops",0) for e in ev])
for f in np.nonzero(pops>0)[0]:
    for _ in range(min(5,pops[f])):
        L=int(0.03*SR); tt=np.arange(L)/SR; o=f*spf+rng.integers(0,spf); fq=rng.uniform(700,1500)
        out[o:o+L]+=np.sin(2*np.pi*fq*(1+8*tt)*tt)*np.exp(-tt*120)*0.12
dc=np.abs(np.diff(con,prepend=0)).astype(float); wet=np.array([s in("wet","egg") for s in snd]); dc[~wet]=0
sq=lp(env(np.minimum(1,dc/20)),25,1); out[:n]+=bp(rng.standard_normal(n),150,900)*(1+0.6*np.sin(2*np.pi*13*t))*sq*1.0
out=out[:n]; out=np.tanh(out*1.3); out/=np.abs(out).max()/0.89
st=(np.stack([out,out],1)*32767).astype(np.int16)
with wave.open(f"a{V}.wav","wb") as w: w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes(st.tobytes())
