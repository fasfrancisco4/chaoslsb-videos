import numpy as np, wave, sys
from scipy.optimize import brentq
from render import S,TOT,pos,turns,DUR
SR=48000; n=int(SR*DUR); a=np.zeros(n)
def tone(f,d,amp,att=0.003,dec=None):
    t=np.arange(int(d*SR))/SR; e=np.minimum(1,t/att)*np.exp(-t/(dec or d/4)); return amp*np.sin(2*np.pi*f*t)*e
def add(x,t0):
    i=int(t0*SR); j=min(n,i+len(x)); 
    if i<n: a[i:j]+=x[:j-i]
penta=[0,2,4,7,9]
ts=np.linspace(0,DUR,30001); sv=S(ts)
times=np.interp(np.arange(TOT),sv,ts)
rate=np.gradient(sv,ts); rt=np.interp(times,ts,rate)
cache={}
for i in range(TOT):
    x,y,_=pos[i]; hw=i>=9977
    k=(x*3+y*5)%10 if not hw else (i-9977)%104%10
    semi=penta[k%5]+12*(k//5)+(0 if turns[i] else -12)
    f=440*2**((semi-9)/12)*(1 if not hw else 1.5)
    amp=0.32/np.sqrt(max(1,rt[i]/12))
    key=(round(f,1))
    if key not in cache: cache[key]=tone(f,0.09,1,dec=0.025)
    add(cache[key]*amp,times[i])
t=np.arange(n)/SR
# tension drone 11-17.4
env=np.clip((t-11)/6,0,1)*(t<17.4)
a+=0.10*env*np.sin(2*np.pi*(55+30*env)*t)*(1+0.5*np.sin(2*np.pi*6*t))
# highway pulse bass 19-23.6
for k,b in enumerate(np.arange(19,23.6,0.5)): add(tone(73.4,0.4,0.35,dec=0.12),b)
for tt,fs in [(19.0,[293.7,370,440,587]),(23.9,[261.6,329.6,392,523.3,659.3])]:
    for j,f in enumerate(fs): add(tone(f,4,0.14,att=0.02,dec=1.2),tt+0.04*j)
# whooshes
rng=np.random.default_rng(1)
for tt in [6.5,12.3,19.0,23.8]:
    m=int(0.5*SR); w=rng.standard_normal(m); w=np.convolve(w,np.ones(30)/30,'same')*np.sin(np.linspace(0,np.pi,m))**2
    add(w*0.5,tt-0.25)
a*=np.clip((DUR-t)/1.2,0,1)
a=np.tanh(a*1.2); a=a/np.abs(a).max()*0.9
st=np.stack([a,a],1); 
with wave.open(sys.argv[1],'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st*32767).astype(np.int16).tobytes())
