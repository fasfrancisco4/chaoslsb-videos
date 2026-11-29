import numpy as np, wave, sys, colorsys
from render import S, N, TDONE, TREV, THOLD, TEND, SUN
SR=48000; n=int(TEND*SR); out=np.zeros(n); t=np.arange(n)/SR
rng=np.random.default_rng(3)
def add(sig,t0,a=1.0):
    i=int(t0*SR); j=min(n,i+len(sig))
    if i<0: sig=sig[-i:]; i=0
    if i<n and j>i: out[i:j]+=a*sig[:j-i]
# launch "pfft": short filtered noise bursts
imp=np.zeros(n); idx=(S['tl']*SR).astype(int); ok=(idx>=0)&(idx<n); np.add.at(imp,idx[ok],1)
kt=np.arange(int(0.04*SR))/SR
ker=rng.standard_normal(len(kt))*np.exp(-kt*120); ker=np.convolve(ker,np.ones(6)/6,'same')
out+=0.025*np.convolve(imp,ker)[:n]
# landing plips: pentatonic pitch from brightness
scale=[0,2,4,7,9]; notes=[392*2**((12*(k//5)+scale[k%5])/12) for k in range(12)]
kt=np.arange(int(0.12*SR))/SR
L=np.array([colorsys.rgb_to_hls(*c)[1] for c in S['col']])
q=np.clip((L*12).astype(int),0,11)
for k,f in enumerate(notes):
    imp=np.zeros(n); idx=(S['ta'][q==k]*SR).astype(int); idx=idx[(idx>=0)&(idx<n)]
    np.add.at(imp,idx,1)
    ker=(np.sin(2*np.pi*f*kt)+0.3*np.sin(2*np.pi*2.01*f*kt))*np.exp(-kt*45)*np.minimum(1,kt*2000)
    out+=0.05*np.convolve(imp,ker)[:n]
# rising pad as canvas fills
done=np.searchsorted(np.sort(S['ta']),t)/N
ph=2*np.pi*np.cumsum(98*(1+0.5*done))/SR
out+=0.04*(np.sin(ph)+0.4*np.sin(1.5*ph))*np.minimum(1,t/0.3)*(t<TREV)
# reveal: whoosh with the ripple + chord + low boom
tt=np.arange(int(4*SR))/SR
sw=rng.standard_normal(len(tt)); sw=np.convolve(sw,np.ones(20)/20,'same')*np.exp(-((tt-0.6)/0.4)**2)
add(sw,TREV,0.25)
for k,f in enumerate((196,246.9,293.7,392,493.9,587.3)):
    add((np.sin(2*np.pi*f*tt)+0.2*np.sin(4*np.pi*f*tt))*np.minimum(1,tt*30)*np.exp(-tt*0.7),TREV+0.05*k,0.07)
add(0.45*np.sin(2*np.pi*(50+50*np.exp(-tt*9))*tt)*np.exp(-tt*4),TREV)
out*=np.clip((TEND-t)/1.0,0,1)
out=np.tanh(out*1.4); out*=0.9/np.abs(out).max()
st=np.stack([out,out],1)
with wave.open(sys.argv[1],'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st*32767).astype(np.int16).tobytes())
