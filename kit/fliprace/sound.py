import numpy as np, wave
SR=44100; FPS=30; RACE=26
inc=np.load("inc.npy"); WIN,F=np.load("meta.npy")
N=int(F/FPS*SR); out=np.zeros(N)
t=np.arange(N)/SR
# each color its own pentatonic voice (two octaves)
notes=[[392,440,523.25,587.33],[293.66,329.63,392,440],[523.25,587.33,659.25,783.99],[220,246.94,293.66,329.63]]
rng=np.random.default_rng(3)
def add(sig,start):
    s=int(start*SR); e=min(N,s+len(sig)); out[s:e]+=sig[:e-s]
def pluck(f0,dur=0.5,amp=0.22):
    tt=np.arange(int(dur*SR))/SR
    env=np.exp(-tt*9)*(1-np.exp(-tt*400))
    return amp*env*(np.sin(2*np.pi*f0*tt)+0.35*np.sin(4*np.pi*f0*tt)+0.12*np.sin(6*np.pi*f0*tt))
cnt=[0]*4
for f in range(F):
    for i in range(4):
        if inc[f,i]>0:
            n=notes[i][cnt[i]%4]; cnt[i]+=1
            add(pluck(n),f/FPS+rng.uniform(0,0.01))
# soft airy drone
drone=0.035*(np.sin(2*np.pi*110*t)+0.6*np.sin(2*np.pi*164.81*t))*(0.6+0.4*np.sin(2*np.pi*0.1*t))
drone*=np.clip(t/1.5,0,1)*np.clip((RACE-t)/0.5,0,1)
out+=drone
# swish at start
sw=rng.normal(0,1,int(0.5*SR))*np.exp(-np.linspace(0,6,int(0.5*SR)))*0.08
add(sw,0)
# countdown beeps 21..25
for k in range(21,26):
    tt=np.arange(int(0.12*SR))/SR
    add(0.25*np.sin(2*np.pi*880*tt)*np.exp(-tt*20),k)
# buzzer at 26
tt=np.arange(int(0.6*SR))/SR
add(0.25*np.sign(np.sin(2*np.pi*196*tt))*np.exp(-tt*4)*0.6,RACE)
# winner arpeggio + chord
base=[261.63,329.63,392,523.25,659.25]
for j,fq in enumerate(base): add(pluck(fq,1.6,0.25),RACE+0.35+j*0.11)
for fq in [261.63,329.63,392,523.25]:
    tt=np.arange(int(3.0*SR))/SR
    add(0.08*np.sin(2*np.pi*fq*tt)*np.exp(-tt*0.9)*(1-np.exp(-tt*30)),RACE+0.95)
out*=np.clip((N/SR-t)/0.9,0,1)
out=np.tanh(out*1.1); out=out/np.abs(out).max()*0.9
st=np.stack([out,out],1)
with wave.open("audio.wav","wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st*32767).astype(np.int16).tobytes())
