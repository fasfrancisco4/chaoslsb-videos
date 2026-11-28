# Colour battle: bigger ball absorbs smaller ball of another colour. Same colour bounces.
import numpy as np
W,H,FPS=1080,1920,30
CX,CY,HS=540,975,465          # arena centre and half-size (rounded square)
X0,X1,Y0,Y1=CX-HS,CX+HS,CY-HS,CY+HS
def simulate(seed=3,per=85,maxt=40.0,sub=4,vs=1.0,grav=40,rmax=0,pieces=16,rec=FPS):
    rng=np.random.default_rng(seed)
    N=per*4; col=np.repeat(np.arange(4),per)
    r=rng.uniform(9,17,N)
    # each colour starts in its own quadrant
    qx=np.array([-1,1,-1,1])[col]; qy=np.array([-1,-1,1,1])[col]
    x=CX+qx*rng.uniform(40,HS-30,N); y=CY+qy*rng.uniform(40,HS-30,N)
    ang=rng.uniform(0,2*np.pi,N); sp=rng.uniform(180,300,N)*vs
    vx=np.cos(ang)*sp; vy=np.sin(ang)*sp
    # relax initial overlaps
    for _ in range(60):
        dx=x[:,None]-x[None]; dy=y[:,None]-y[None]; d=np.hypot(dx,dy)+np.eye(N)*1e6
        ov=np.clip(r[:,None]+r[None]+2-d,0,None)
        x+= (ov*dx/d).sum(1)*0.5; y+=(ov*dy/d).sum(1)*0.5
        x=np.clip(x,X0+r,X1-r); y=np.clip(y,Y0+r,Y1-r)
    EX=1400 if rmax else 0
    pad=lambda v,fill: np.concatenate([v,np.full(EX,fill,dtype=v.dtype)])
    x,y,r,vx,vy=[pad(v,0.0) for v in (x,y,r,vx,vy)]; col=pad(col,0)
    alive=np.zeros(N+EX,bool); alive[:N]=True; last=np.full(N+EX,-99.0); nxt=N; splits=[]
    dt=1/(rec*sub); frames=[]; events=[]; t=0.0; nf=int(round(maxt*rec))+1
    done_t=None
    for f in range(nf):
        frames.append((x.copy(),y.copy(),r.copy(),col.copy(),alive.copy(),last.copy()))
        if done_t is not None and t>done_t+0.2: break
        for s in range(sub):
            t+=dt
            a=np.where(alive)[0]
            # gentle pull to centre keeps fights going
            gx=CX-x[a]; gy=CY-y[a]; gd=np.hypot(gx,gy)+1
            vx[a]+=gx/gd*grav*dt; vy[a]+=gy/gd*grav*dt
            # speed regulation: big balls slower but never stop
            spd=np.hypot(vx[a],vy[a])+1e-6; tgt=250*vs*(13/r[a])**0.45
            k=1+(tgt/spd-1)*0.03; vx[a]*=k; vy[a]*=k
            x[a]+=vx[a]*dt; y[a]+=vy[a]*dt
            # walls
            for arr,v,lo,hi in ((x,vx,X0,X1),(y,vy,Y0,Y1)):
                m=arr[a]-r[a]<lo; arr[a[m]]=lo+r[a[m]]; v[a[m]]=np.abs(v[a[m]])
                m=arr[a]+r[a]>hi; arr[a[m]]=hi-r[a[m]]; v[a[m]]=-np.abs(v[a[m]])
            # collisions
            xa,ya,ra=x[a],y[a],r[a]
            dx=xa[:,None]-xa[None]; dy=ya[:,None]-ya[None]; d=np.hypot(dx,dy)
            iu=np.triu_indices(len(a),1)
            hit=d[iu]<(ra[:,None]+ra[None])[iu]
            I=a[iu[0][hit]]; J=a[iu[1][hit]]
            used=set()
            for i,j in zip(I,J):
                if i in used or j in used or not(alive[i] and alive[j]): continue
                if col[i]!=col[j]:
                    if r[j]>r[i] or (r[j]==r[i] and rng.random()<.5): i,j=j,i
                    Ai,Aj=r[i]**2,r[j]**2; A=Ai+Aj
                    x[i]=(x[i]*Ai*1.6+x[j]*Aj)/(Ai*1.6+Aj); y[i]=(y[i]*Ai*1.6+y[j]*Aj)/(Ai*1.6+Aj)
                    vx[i]=(vx[i]*Ai+vx[j]*Aj)/A; vy[i]=(vy[i]*Ai+vy[j]*Aj)/A
                    events.append((t,x[j],y[j],r[j],col[j],col[i],r[i]))
                    r[i]=np.sqrt(A); alive[j]=False; last[i]=t
                    x[i]=np.clip(x[i],X0+r[i],X1-r[i]); y[i]=np.clip(y[i],Y0+r[i],Y1-r[i])
                    used.add(i); used.add(j)
                else:
                    ddx=x[i]-x[j]; ddy=y[i]-y[j]; dd=np.hypot(ddx,ddy)+1e-6
                    nx,ny=ddx/dd,ddy/dd; ov=r[i]+r[j]-dd
                    mi,mj=r[i]**2,r[j]**2
                    x[i]+=nx*ov*mj/(mi+mj); y[i]+=ny*ov*mj/(mi+mj)
                    x[j]-=nx*ov*mi/(mi+mj); y[j]-=ny*ov*mi/(mi+mj)
                    rv=(vx[i]-vx[j])*nx+(vy[i]-vy[j])*ny
                    if rv<0:
                        p=2*rv/(mi+mj); vx[i]-=p*mj*nx; vy[i]-=p*mj*ny; vx[j]+=p*mi*nx; vy[j]+=p*mi*ny
            if rmax:
                for i in np.where(alive&(r>rmax))[0]:
                    A=r[i]**2; m=pieces; rr=np.sqrt(A/m)
                    splits.append((t,x[i],y[i],r[i],col[i]))
                    alive[i]=False
                    for k in range(m):
                        if nxt>=len(x): break
                        th=2*np.pi*k/m+rng.uniform(-.2,.2); ring=r[i]*rng.uniform(.35,.8)
                        j=nxt; nxt+=1
                        x[j]=np.clip(x[i]+np.cos(th)*ring,X0+rr,X1-rr); y[j]=np.clip(y[i]+np.sin(th)*ring,Y0+rr,Y1-rr)
                        vx[j]=vx[i]*.3+np.cos(th)*330*vs; vy[j]=vy[i]*.3+np.sin(th)*330*vs
                        r[j]=rr; col[j]=col[i]; alive[j]=True; last[j]=t
            elif done_t is None and len(set(col[alive]))==1: done_t=t
    return dict(frames=frames,events=events,N=len(x),splits=splits if rmax else [],done_t=done_t,winner=int(col[alive][0]) if done_t else -1)
def shares(fr):
    x,y,r,col,al,_=fr; return np.array([(r[al&(col==c)]**2).sum() for c in range(4)])
if __name__=='__main__':
    import sys
    for sd in range(int(sys.argv[1]),int(sys.argv[2])):
        S=simulate(sd)
        sh=np.array([shares(f) for f in S['frames']]); sh/=sh.sum(1,keepdims=True)
        lead=sh.argmax(1); ch=(np.diff(lead)!=0).sum()
        alive_end=[]
        print(sd,'done',S['done_t'] and round(S['done_t'],1),'win',S['winner'],'leadchanges',ch,'events',len(S['events']),'share@60%',np.round(sh[int(len(sh)*.6)],2))
