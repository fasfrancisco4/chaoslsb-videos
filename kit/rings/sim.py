# Ball escaping rotating rings with gaps. Deterministic physics; records events.
import numpy as np, math
W,H,FPS=1080,1920,30
CX,CY=540,930
SUB=16
def simulate(seed=1,nr=12,r0=95,dr=30,gap=0.62,g=900.0,boost=1.012,T=34.0):
    rng=np.random.default_rng(seed)
    R=np.array([r0+i*dr for i in range(nr)],float)
    w=np.array([(0.9+0.5*rng.random())*(1 if i%2==0 else -1) for i in range(nr)])  # rad/s
    ph0=rng.uniform(0,2*np.pi,nr)
    br=13.0
    p=np.array([CX+0.0,CY-20.0]); v=np.array([210.0,-80.0])
    alive=np.ones(nr,bool); cur=0
    dt=1/FPS/SUB; t=0.0
    frames=[]; events=[]  # events: (t,'bounce'/'break',ring)
    escaped_t=None
    nf=int(T*FPS)
    for f in range(nf):
        for s in range(SUB):
            v[1]+=g*dt; p+=v*dt; t+=dt
            if cur<nr:
                d=p-[CX,CY]; dist=math.hypot(*d)
                Rc=R[cur]
                ang=math.atan2(d[1],d[0])
                gc=ph0[cur]+w[cur]*t
                da=(ang-gc+np.pi)%(2*np.pi)-np.pi
                ingap=abs(da)<gap/2-br/Rc*0.7
                if dist+br>=Rc and not ingap and dist<Rc+br:
                    n=d/dist; vn=v@n
                    if vn>0:
                        v=v-2*vn*n
                        # tangential kick from ring rotation (small)
                        tang=np.array([-n[1],n[0]]); v+=tang*w[cur]*Rc*0.04
                        v*=boost
                        sp=math.hypot(*v)
                        if sp>1500: v*=1500/sp
                        events.append((t,'bounce',cur))
                    p=[CX,CY]+n*(Rc-br-0.01)
                elif dist-br>Rc:
                    alive[cur]=False; events.append((t,'break',cur)); cur+=1
                    if cur==nr: escaped_t=t
            else:
                pass
        frames.append((p.copy(),v.copy(),alive.copy(),cur))
    return dict(R=R,w=w,ph0=ph0,frames=frames,events=events,escaped=escaped_t,br=br,nr=nr,gap=gap)
if __name__=="__main__":
    for seed in range(1,40):
        for gap in (0.55,0.62):
            s=simulate(seed,gap=gap,T=30)
            br=[e[0] for e in s['events'] if e[1]=='break']
            if s['escaped'] and 19<s['escaped']<25:
                print(seed,gap,round(s['escaped'],1),[round(x,1) for x in br])
