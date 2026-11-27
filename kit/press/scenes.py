import numpy as np, colorsys
from engine import FLOOR
CX=540
def grid(x0,x1,y0,y1,sp):
    xs=np.arange(x0,x1+1e-6,sp); ys=np.arange(y0,y1+1e-6,sp); X,Y=np.meshgrid(xs,ys); return np.column_stack([X.ravel(),Y.ravel()])
def hexg(x0,x1,y0,y1,sp):
    out=[];j=0;y=y0
    while y<=y1:
        x=x0+(sp/2 if j%2 else 0)
        while x<=x1: out.append((x,y)); x+=sp
        y+=sp*0.866; j+=1
    return np.array(out)
def hsv(h,s=0.85,v=1,a=1): return (*colorsys.hsv_to_rgb(h%1,s,v),a)
def h01(p): return (np.sin(p[:,0]*12.9898+p[:,1]*78.233)*43758.5453)%1
def pip(poly,P):
    x,y=P[:,0],P[:,1]; ins=np.zeros(len(P),bool); n=len(poly)
    for i in range(n):
        x1,y1=poly[i];x2,y2=poly[(i+1)%n]
        c=((y1>y)!=(y2>y))&(x<(x2-x1)*(y-y1)/(y2-y1+1e-12)+x1); ins^=c
    return ins
def dist_poly(poly,P):
    d=np.full(len(P),1e9); n=len(poly)
    for i in range(n):
        a=np.array(poly[i]);b=np.array(poly[(i+1)%n]); ab=b-a; t=np.clip(((P-a)@ab)/(ab@ab),0,1)
        d=np.minimum(d,np.linalg.norm(P-(a+t[:,None]*ab),axis=1))
    return d

def watermelon():
    sp=13; rx,ry=235,178; cy=FLOOR-ry-1
    P=grid(CX-rx,CX+rx,cy-ry,cy+ry,sp); q=np.sqrt(((P[:,0]-CX)/rx)**2+((P[:,1]-cy)/ry)**2); P=P[q<=1]; q=q[q<=1]
    rind=q>1-1.7*sp/ry; white=(q>1-2.5*sp/ry)&~rind
    ang=np.arctan2(P[:,1]-cy,P[:,0]-CX)
    col=[]; grp=[]
    for i in range(len(P)):
        if rind[i]: col.append((0.10,0.38,0.12,1) if np.sin(9*ang[i]+0.6*np.sin(3*ang[i]))>0 else (0.32,0.62,0.22,1)); grp.append(0)
        elif white[i]: col.append((0.85,0.95,0.75,1)); grp.append(1)
        else:
            seed=(0.3<q[i]<0.78) and h01(P[i:i+1])[0]<0.07
            col.append((0.08,0.05,0.05,1) if seed else (0.96,0.16+0.12*(1-q[i]),0.24,1)); grp.append(1)
    groups=[dict(k=1.0,cells=14,brk=0.02,brk_in=0.3),dict(k=0.55,cells=40,brk=0.09,brk_in=0.45)]
    return P,col,grp,groups,{(0,1):(0.8,0.05)},sp,10,"WATERMELON"

def pinata():
    sp=13; Ro,Ri=250,140; cy=FLOOR-int(Ro*np.cos(np.radians(36)))-2
    poly=[(CX+(Ro if k%2==0 else Ri)*np.sin(np.radians(36*k)),cy-(Ro if k%2==0 else Ri)*np.cos(np.radians(36*k))) for k in range(10)]
    G=grid(CX-Ro,CX+Ro,cy-Ro,cy+Ro,sp); G=G[pip(poly,G)]; d=dist_poly(poly,G); shell=G[d<1.7*sp]
    inner=grid(CX-Ro,CX+Ro,cy-Ro,cy+Ro,sp); inner=inner[pip(poly,inner)]; inner=inner[dist_poly(poly,inner)>2.4*sp]
    stripes=[(1,0.2,0.6,1),(1,0.85,0.1,1),(0.1,0.8,0.95,1),(1,0.5,0.1,1),(0.6,0.3,1,1),(0.2,0.85,0.35,1)]
    col=[stripes[int((p[1]-cy+Ro)//28)%6] for p in shell]
    rng=np.random.default_rng(5); col+= [hsv(rng.random(),0.75,1) for _ in inner]
    P=np.vstack([shell,inner]); grp=[0]*len(shell)+[1]*len(inner)
    groups=[dict(k=1.0,cells=18,brk=0.045,brk_in=0.35),dict(k=0.9,brk=0.06,brk_in=0.06,dots=True,bounce=0.5,r=0.5)]
    hid=[stripes[int((p[1]-cy+Ro)//28)%6] for p in P]
    return P,col,grp,groups,{},sp,12,"PIÑATA",hid

def mystery():
    sp=14; s=400; x0,y0=CX-s/2,FLOOR-s
    G=grid(x0,x0+s,y0,y0+s,sp); d=np.minimum.reduce([G[:,0]-x0,x0+s-G[:,0],G[:,1]-y0,y0+s-G[:,1]]); shell=G[d<1.7*sp]
    inner=grid(x0+2.2*sp,x0+s-2.2*sp,y0+2.2*sp,y0+s-2.2*sp,sp)
    col=[(0.86,0.74,0.48,1) if abs(p[0]-CX)<22 else (0.70,0.50,0.29,1) for p in shell]
    rng=np.random.default_rng(9); col+=[hsv(rng.random(),0.8,1) for _ in inner]
    P=np.vstack([shell,inner]); grp=[0]*len(shell)+[1]*len(inner)
    groups=[dict(k=1.0,cells=12,brk=0.05,brk_in=0.4),dict(k=0.9,brk=0.05,brk_in=0.05,dots=True,bounce=0.82,r=0.5)]
    hid=[(0.86,0.74,0.48,1) if abs(p[0]-CX)<22 else (0.70,0.50,0.29,1) for p in P]
    return P,col,grp,groups,{},sp,12,"MYSTERY BOX",hid

def rubik():
    sp=11; s=330; x0,y0=CX-s/2,FLOOR-s
    P=grid(x0,x0+s,y0,y0+s,sp); C=[(0.96,0.96,0.96,1),(1,0.83,0,1),(0.85,0.08,0.1,1),(1,0.48,0,1),(0,0.3,0.85,1),(0,0.65,0.27,1)]
    rng=np.random.default_rng(2); face=rng.integers(0,6,9)
    st=s/3; ix=np.clip(((P[:,0]-x0)//st).astype(int),0,2); iy=np.clip(((P[:,1]-y0)//st).astype(int),0,2)
    lx=(P[:,0]-x0)-ix*st; ly=(P[:,1]-y0)-iy*st; gap=(np.minimum(lx,st-lx)<sp*0.9)|(np.minimum(ly,st-ly)<sp*0.9)
    col=[(0.06,0.06,0.07,1) if gap[i] else C[face[iy[i]*3+ix[i]]] for i in range(len(P))]
    groups=[dict(k=1.0,brk=0.012,brk_in=0.35,cellfn=lambda Q:(np.clip(((Q[:,0]-x0)//st),0,2)+3*np.clip(((Q[:,1]-y0)//st),0,2)).astype(int))]
    return P,col,[0]*len(P),groups,{},sp,12,"RUBIK'S CUBE"

def egg():
    sp=12; rx,ry=150,195; cy=FLOOR-ry-1
    def inside(Q,shrink=0):
        yn=(Q[:,1]-cy)/ry; rxe=rx*(1-0.13*(-yn))-shrink; return ((Q[:,0]-CX)/np.maximum(rxe,1))**2+((Q[:,1]-cy)/(ry-shrink))**2<=1
    G=grid(CX-rx,CX+rx,cy-ry,cy+ry,sp); G=G[inside(G)]; shell=G[~inside(G,1.6*sp)]
    inner=grid(CX-rx,CX+rx,cy-ry,cy+ry,sp); inner=inner[inside(inner,2.2*sp)]
    yolk=np.hypot(inner[:,0]-CX,inner[:,1]-(cy+25))<72
    col=[(0.97,0.92,0.82,1) if h01(p[None])[0]>0.08 else (0.85,0.75,0.62,1) for p in shell]
    col+=[(1,0.68,0.05,1) if y else (1,1,1,0.7) for y in yolk]
    P=np.vstack([shell,inner]); grp=[0]*len(shell)+[2 if y else 1 for y in yolk]
    groups=[dict(k=1.0,cells=16,brk=0.012,brk_in=0.25),dict(k=0.6,brk=0.22,brk_in=0.22),dict(k=0.7,brk=0.3,brk_in=0.3)]
    hid=[(0.97,0.92,0.82,1)]*len(P)
    return P,col,grp,groups,{(1,2):(0.6,0.2)},sp,12,"EGG",hid

def diamond():
    sp=11; F=FLOOR
    poly=[(CX-120,F),(CX+120,F),(CX+200,F-75),(CX,F-330),(CX-200,F-75)]
    P=grid(CX-200,CX+200,F-330,F,sp); P=P[pip(poly,P)|(dist_poly(poly,P)<1)]
    col=[]
    for x,y in P:
        if y>F-75: f=int((x-CX+200)//80)
        else:
            t=(F-75-y)/255; hw=200*(1-t); f=int(((x-CX)/max(hw,1)+1)*2.5)+10
        v=[0.55,0.9,0.4,1.0,0.7][f%5]; col.append((0.45+0.55*v,0.75+0.25*v,1.0,1))
    return P,col,[0]*len(P),[dict(k=1.0)],{},sp,14,"DIAMOND"

VIDEOS={2:[watermelon,pinata,mystery],3:[rubik,egg,diamond]}
