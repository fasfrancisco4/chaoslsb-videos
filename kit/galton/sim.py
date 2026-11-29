# Galton board: N balls, ROWS rows of pins, analytic hop paths + stacking in bins
import numpy as np, math
W,H,FPS=1080,1920,30
N=1300; ROWS=14; DX=64; ROWH=48; CX=W/2
PY0=520                          # first pin row y
PEGR=5; BR=6
BIN_TOP=PY0+(ROWS-1)*ROWH+40; BIN_BOT=1800
PER=5; LAYER=11.0
def release_times(t0=-1.3,t1=19.5):
    # release rate ramps up over time
    u=(np.arange(N)+0.5)/N
    return t0+(t1-t0)*(np.sqrt(0.04+0.96*u)-0.2)/0.8
def simulate(seed=7):
    rng=np.random.default_rng(seed)
    t0=release_times()
    steps=rng.integers(0,2,(N,ROWS))*2-1        # -1 left, +1 right
    trow=rng.uniform(0.062,0.082,(N,ROWS))
    c=np.zeros((N,ROWS+1)); c[:,1:]=np.cumsum(steps*0.5,1)
    tc=np.zeros((N,ROWS+1)); tc[:,0]=t0+0.32   # spout -> first pin
    tc[:,1:]=tc[:,[0]]+np.cumsum(trow,1)
    b=(c[:,ROWS]+ROWS/2).astype(int)            # bin 0..ROWS
    slot=np.zeros(N,int); cnt=np.zeros(ROWS+1,int)
    jit=rng.uniform(-1.3,1.3,(N,2))
    for i in np.argsort(tc[:,ROWS]):
        slot[i]=cnt[b[i]]; cnt[b[i]]+=1
    layer=slot//PER; k=slot%PER
    bx=CX+(b-ROWS/2)*DX+(k-(PER-1)/2)*12+((layer%2)*2-1)*1.5+jit[:,0]
    by=BIN_BOT-BR-layer*LAYER+jit[:,1]*0.5
    yend=PY0+(ROWS-1)*ROWH
    drop=np.maximum(by-yend,1); g=2600.0
    tland=tc[:,ROWS]+np.sqrt(2*drop/g)*0.9+0.03
    return dict(t0=t0,c=c,tc=tc,trow=trow,b=b,bx=bx,by=by,tland=tland,cnt=cnt,steps=steps)
def pos(S,i,T):
    """position of ball i at time T or None (not released / landed)"""
    t0=S['t0'][i]; tc=S['tc'][i]; c=S['c'][i]
    if T<t0 or T>=S['tland'][i]: return None
    if T<tc[0]:
        u=(T-t0)/(tc[0]-t0); return CX, 455+(PY0-PEGR-BR-455)*u*u
    if T<tc[ROWS]:
        k=int(np.searchsorted(tc,T,'right')-1); k=min(k,ROWS-1)
        u=(T-tc[k])/(tc[k+1]-tc[k])
        x=CX+DX*(c[k]+(c[k+1]-c[k])*(0.5-0.5*math.cos(math.pi*u)))
        y0=PY0+k*ROWH-PEGR-BR; y1=y0+ROWH if k<ROWS-1 else y0+ROWH*0.6
        y=y0+(y1-y0)*u**1.7-11*math.sin(math.pi*u)
        return x,y
    yend=PY0+(ROWS-1)*ROWH-PEGR-BR+ROWH*0.6; xe=CX+DX*c[ROWS]
    u=(T-tc[ROWS])/(S['tland'][i]-tc[ROWS])
    return xe+(S['bx'][i]-xe)*u, yend+(S['by'][i]-yend)*u*u
