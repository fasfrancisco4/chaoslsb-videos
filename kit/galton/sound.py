import numpy as np, wave, sys
from render import S, N, ROWS, TCURVE, TCURVE_END, TMSG, THOLD, TEND
SR=48000; n=int(TEND*SR); out=np.zeros(n); t=np.arange(n)/SR
rng=np.random.default_rng(5)
def add(sig,t0,a=1.0):
    i=int(t0*SR); j=min(n,i+len(sig))
    if i<0: sig=sig[-i:]; i=0
    if i<n and j>i: out[i:j]+=a*sig[:j-i]
# pin ticks: impulse trains per row band, convolved with glassy click kernels (pitch falls down the board)
for (k0,k1,fq) in [(0,5,3200),(5,10,2500),(10,14,1900)]:
    imp=np.zeros(n)
    tt=S['tc'][:,k0:k1].ravel(); idx=(tt*SR).astype(int); ok=(idx>=0)&(idx<n)
    np.add.at(imp,idx[ok],rng.uniform(0.5,1.0,ok.sum()))
    kt=np.arange(int(0.03*SR))/SR
    ker=np.sin(2*np.pi*fq*kt)*np.exp(-kt*260)+0.4*np.sin(2*np.pi*fq*1.51*kt)*np.exp(-kt*400)
    out+=0.05*np.convolve(imp,ker)[:n]
# landings: soft woody taps, pitch by bin
imp=np.zeros((ROWS+1,n))
idx=(S['tland']*SR).astype(int)
for i in range(N):
    if 0<=idx[i]<n: imp[S['b'][i],idx[i]]+=1
kt=np.arange(int(0.08*SR))/SR
for b in range(ROWS+1):
    f=330*2**((b-ROWS/2)/14)
    ker=(np.sin(2*np.pi*f*kt)+0.3*np.sin(4*np.pi*f*kt))*np.exp(-kt*55)
    out+=0.06*np.convolve(imp[b],ker)[:n]
# low drone that rises with the number dropped
dropped=np.searchsorted(np.sort(S['t0']),t)/N
ph=2*np.pi*np.cumsum(55*(1+0.5*dropped))/SR
out+=0.05*(np.sin(ph)+0.35*np.sin(2*ph))*np.minimum(1,t/0.4)*(t<TCURVE+0.5)
# curve reveal: rising arpeggio following the pen, then chord + thump
tt=np.arange(int(3.5*SR))/SR
notes=[261.6,329.6,392.0,523.3,659.3,784.0,1046.5]
for k,f in enumerate(notes):
    add(np.sin(2*np.pi*f*tt)*np.minimum(1,tt*80)*np.exp(-tt*3),TCURVE+k*(TCURVE_END-0.4-TCURVE)/len(notes),0.09)
for k,f in enumerate((261.6,329.6,392.0,523.3)):
    add((np.sin(2*np.pi*f*tt)+0.2*np.sin(4*np.pi*f*tt))*np.minimum(1,tt*20)*np.exp(-tt*0.8),TCURVE_END-0.3+0.04*k,0.08)
add(0.4*np.sin(2*np.pi*(55+45*np.exp(-tt*10))*tt)*np.exp(-tt*4),TCURVE_END-0.3)
out*=np.clip((TEND-t)/1.0,0,1)
out=np.tanh(out*1.4); out*=0.9/np.abs(out).max()
st=np.stack([out,out],1)
with wave.open(sys.argv[1],'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st*32767).astype(np.int16).tobytes())
