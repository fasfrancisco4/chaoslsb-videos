import numpy as np
W,H,FPS=1080,1920,30
CX,CY=540,960
def simulate(T_EAT=19.5,seed=11,k0=0.03,k1=0.016):
    rng=np.random.default_rng(seed)
    nx,ny,sp=42,54,23.0
    gx,gy=np.meshgrid(np.arange(nx),np.arange(ny))
    x=CX+(gx.ravel()-(nx-1)/2)*sp; y=CY+(gy.ravel()-(ny-1)/2)*sp
    row=gy.ravel()/(ny-1)
    p=np.stack([x,y],1).astype(float); p+=rng.normal(0,0.6,p.shape)
    home=p.copy(); N=len(p)
    GM0=2.2e6
    d=p-[CX,CY]; r=np.hypot(*d.T)+1e-6
    tang=np.stack([-d[:,1],d[:,0]],1)/r[:,None]
    v=tang*(0.62*np.sqrt(GM0/np.maximum(r,60)))[:,None]*rng.uniform(0.9,1.1,N)[:,None]
    alive=np.ones(N,bool); eat_t=np.full(N,np.inf)
    frames=[]; rhs=[]; eats=[]
    nf=int(T_EAT*FPS); sub=6; dt=1/FPS/sub; ate=0
    for f in range(nf):
        t=f/FPS
        frac=ate/N; GM=GM0*(1+1.5*frac); rh=34+46*frac
        k=k0+k1*t+ (0 if t<T_EAT-4 else 1.5*(t-(T_EAT-4))**2)
        cnt=0
        if t>T_EAT-1.3:
            a=alive; ang=0.18
            d=p[a]-[CX,CY]; c,sn=np.cos(ang),np.sin(ang)
            d=np.stack([c*d[:,0]-sn*d[:,1],sn*d[:,0]+c*d[:,1]],1)*0.86
            p[a]=d+[CX,CY]
        for s in range(sub):
            a=alive
            d=p[a]-[CX,CY]; r2=(d**2).sum(1)+400; r=np.sqrt(r2)
            acc=-GM*d/(r2*r)[:,None]
            v[a]+=acc*dt; v[a]*=(1-k*dt); p[a]+=v[a]*dt
            rr=np.hypot(*(p-[CX,CY]).T)
            new=alive&(rr<rh)
            if new.any():
                alive[new]=False; eat_t[new]=t; cnt+=new.sum(); ate+=new.sum()
        frames.append(p.astype(np.float32).copy()); rhs.append(rh); eats.append(cnt)
    return dict(frames=frames,rh=np.array(rhs),eats=np.array(eats),eat_t=eat_t,row=row,home=home,N=N,alive_end=alive.copy())
if __name__=="__main__":
    S=simulate()
    left=S['N']-np.cumsum(S['eats'])
    for s in range(0,23,1): print(s,left[s*FPS])
    print('end',left[-1],np.isfinite(S['eat_t']).sum())
