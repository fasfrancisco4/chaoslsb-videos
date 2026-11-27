import numpy as np
from scipy.spatial import cKDTree, Delaunay
W,H=1080,1920; FLOOR=1480; FPS=30; SUB=10; DT=1/FPS/SUB; G=2600.0
class Body:
    def __init__(s,P,col,grp,groups,bonds,sp,iters):
        s.p=np.array(P,float); s.prev=s.p.copy(); s.n=len(s.p); s.col=np.array(col,float); s.grp=np.array(grp); s.sp=sp; s.iters=iters
        s.groups=groups; solid=np.array([groups[g].get("solid",True) for g in s.grp])
        s.free=~solid|np.array([groups[g].get("dots",False) for g in s.grp]); s.e=np.array([groups[g].get("bounce",0.0) for g in s.grp]); s.dr=np.array([groups[g].get("r",0.45) for g in s.grp])*sp
        cell=np.zeros(s.n,int)
        rng=np.random.default_rng(3)
        for gi,g in enumerate(groups):
            m=s.grp==gi
            if g.get("cellfn") is not None: cell[m]=g["cellfn"](s.p[m])+gi*1000
            elif g.get("cells",0) and m.sum():
                pts=s.p[m]; seeds=pts[rng.choice(len(pts),min(g["cells"],len(pts)),replace=False)]
                cell[m]=np.argmin(((pts[:,None]-seeds[None])**2).sum(2),1)+gi*1000
        pairs=cKDTree(s.p).query_pairs(sp*1.5,output_type='ndarray')
        a,b=pairs[:,0],pairs[:,1]; ga,gb=s.grp[a],s.grp[b]
        ks=np.zeros(len(pairs)); br=np.zeros(len(pairs)); pl=np.zeros(len(pairs)); keep=np.zeros(len(pairs),bool)
        for gi,g in enumerate(groups):
            if not g.get("solid",True): continue
            m=(ga==gi)&(gb==gi); keep|=m; ks[m]=g["k"]; pl[m]=g.get("plastic",0)
            same=cell[a]==cell[b]; br[m&same]=g.get("brk_in",99); br[m&~same]=g.get("brk",99)
        for (g1,g2),(k,bk) in bonds.items():
            m=((ga==g1)&(gb==g2))|((ga==g2)&(gb==g1)); keep|=m; ks[m]=k; br[m]=bk
        s.ij=pairs[keep]; s.ks=ks[keep]; s.brk=br[keep]; s.pl=pl[keep]
        s.rest=np.linalg.norm(s.p[s.ij[:,1]]-s.p[s.ij[:,0]],axis=1); s.rest0=s.rest.copy(); s.alive=np.ones(len(s.ij),bool)
        cnt=np.bincount(s.ij.ravel(),minlength=s.n); s.inv=1/np.maximum(cnt,1)
        key={(int(i),int(j)):k for k,(i,j) in enumerate(s.ij)}
        sm=solid&~s.free; tri=Delaunay(s.p[sm]).simplices; idx=np.nonzero(sm)[0]; tri=idx[tri]
        T=[];E=[]
        for t in tri:
            e=[key.get((min(t[x],t[y]),max(t[x],t[y]))) for x,y in ((0,1),(1,2),(0,2))]
            if None not in e: T.append(t);E.append(e)
        s.tri=np.array(T); s.tri_e=np.array(E); s.allow=False; s.hits=0
    def reset_rest(s):
        s.rest=np.linalg.norm(s.p[s.ij[:,1]]-s.p[s.ij[:,0]],axis=1); s.rest0=s.rest.copy(); s.prev=s.p.copy()
    def step(s,py):
        v=(s.p-s.prev)*0.999; s.prev=s.p.copy(); s.p=s.p+v; s.p[:,1]+=G*DT*DT
        for it in range(s.iters):
            al=s.alive; ij=s.ij[al]; r=s.rest[al]
            d=s.p[ij[:,1]]-s.p[ij[:,0]]; L=np.linalg.norm(d,axis=1)+1e-9
            corr=(s.ks[al]*0.5*(L-r)/L)[:,None]*d
            acc=np.zeros_like(s.p); np.add.at(acc,ij[:,0],corr); np.add.at(acc,ij[:,1],-corr)
            s.p+=acc*s.inv[:,None]*1.6; s.collide(py)
        L=np.linalg.norm(s.p[s.ij[:,1]]-s.p[s.ij[:,0]],axis=1); strain=(L-s.rest)/s.rest
        m=(s.pl>0)&(np.abs(strain)>s.pl)
        if m.any(): s.rest[m]+=(L[m]-s.rest[m])*0.5; s.rest=np.clip(s.rest,s.rest0*0.3,s.rest0*3)
        broke=0
        if s.allow:
            nb=s.alive&(np.abs(strain)>s.brk); broke=int(nb.sum()); s.alive[nb]=False
        R=s.sp*0.85
        for _ in range(2):
            pr=cKDTree(s.p).query_pairs(R,output_type='ndarray')
            if not len(pr): break
            d=s.p[pr[:,1]]-s.p[pr[:,0]]; L=np.linalg.norm(d,axis=1)+1e-9
            c=((R-L)*0.5/L)[:,None]*d; np.add.at(s.p,pr[:,0],-c); np.add.at(s.p,pr[:,1],c)
        s.collide(py,True)
        return broke
    def collide(s,py,count=False):
        lo=s.p[:,1]>FLOOR
        if lo.any():
            vy=s.p[lo,1]-s.prev[lo,1]
            if count: s.hits+=int(((vy>3)&s.free[lo]).sum())
            s.p[lo,1]=FLOOR; s.prev[lo,1]=FLOOR+vy*s.e[lo]
            f=np.where(s.free[lo],0.9,0.6); s.prev[lo,0]=s.prev[lo,0]*f+s.p[lo,0]*(1-f)
        hi=s.p[:,1]<py; s.p[hi,1]=py; s.prev[hi,0]=s.prev[hi,0]*0.6+s.p[hi,0]*0.4
        s.p[:,0]=np.clip(s.p[:,0],-400,W+400)
