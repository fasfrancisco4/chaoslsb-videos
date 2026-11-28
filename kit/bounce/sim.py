import numpy as np, math
W,H,FPS=1080,1920,30
CX,CY,RC,BR=540,980,430,26
def simulate(gain=1.03,g=1500.0,v0=(420.0,-150.0),p0=(-120.0,-180.0),NB=100,T=40):
    p=np.array(p0,float); v=np.array(v0,float); s0=np.hypot(*v)
    dt=1/2400; sub=int(round(1/(FPS*dt)))
    frames=[]; bounces=[]; subs=[]; t=0.0; mult=1.0; done=None
    Rm=RC-BR
    while t<T:
        sp_=[]
        for k_ in range(sub):
            v[1]+=g*dt; p+=v*dt; t+=dt
            r=np.hypot(*p)
            if r>Rm:
                n=p/r; p=n*Rm
                vn=v@n
                if vn>0:
                    v=v-2*vn*n
                    v=v*gain; mult*=gain
                    bounces.append((t,CX+n[0]*RC,CY+n[1]*RC,mult))
                    if len(bounces)>=NB and done is None: done=t
            if k_%4==0: sp_.append((p[0]+CX,p[1]+CY))
        frames.append((p[0]+CX,p[1]+CY,mult,len(bounces))); subs.append(sp_)
        if done is not None and t>done: break
    return dict(subs=subs,frames=frames,bounces=bounces,done=done)
if __name__=="__main__":
    S=simulate(); print(S['done'],len(S['bounces']),S['bounces'][-1][3])
