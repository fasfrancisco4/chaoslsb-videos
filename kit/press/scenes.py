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

# ---- video 4: layer cake, light bulb, treasure chest ----
def cake():
    sp=12; w=230; F=FLOOR; top=F-250
    P=grid(CX-w,CX+w,top,F,sp)
    r=36; cx_=np.clip(P[:,0],CX-w+r,CX+w-r); cy_=np.maximum(P[:,1],top+r); P=P[np.hypot(P[:,0]-cx_,P[:,1]-cy_)<=r+0.1]
    y=F-P[:,1]; edge=np.minimum(P[:,0]-(CX-w),CX+w-P[:,0])
    col=[];grp=[]
    for i in range(len(P)):
        if y[i]>222 or edge[i]<1.6*sp: col.append((0.38,0.2,0.11,1) if h01(P[i:i+1])[0]>0.15 else (0.46,0.26,0.15,1)); grp.append(3)
        elif 70<y[i]<=92: col.append((0.86,0.1,0.28,1)); grp.append(1)
        elif 92<y[i]<=124: col.append((1,0.97,0.9,1)); grp.append(2)
        else: col.append((0.95,0.8,0.52,1) if h01(P[i:i+1])[0]>0.1 else (0.85,0.68,0.4,1)); grp.append(0)
    ch=[]
    for k in range(5):
        x0=CX-160+80*k; Q=grid(x0-20,x0+20,top-40,top+2,sp*0.8); Q=Q[np.hypot(Q[:,0]-x0,Q[:,1]-(top-18))<=19]; ch.append(Q)
    ch=np.vstack(ch); P=np.vstack([P,ch]); col+=[(0.9,0.05,0.12,1)]*len(ch); grp+=[4]*len(ch)
    soft=lambda k,pl,b:dict(k=k,plastic=pl,brk=b,brk_in=b)
    groups=[soft(0.35,0.04,0.7),soft(0.2,0.03,0.6),soft(0.2,0.03,0.6),soft(0.45,0.04,0.45),dict(k=1.0,brk=99,brk_in=99)]
    bonds={(0,1):(0.3,0.5),(1,2):(0.3,0.5),(2,0):(0.3,0.5),(0,3):(0.35,0.4),(1,3):(0.3,0.4),(2,3):(0.3,0.4),(3,4):(0.5,0.3)}
    return P,col,grp,groups,bonds,sp,12,"LAYER CAKE"

def bulb():
    sp=11; F=FLOOR; gy=F-345; R=165
    def neckw(yy): return 95-25*np.clip((yy-(F-215))/85,0,1)
    G=grid(CX-R,CX+R,gy-R,F,sp); x=G[:,0]; yy=G[:,1]
    inG=(np.hypot(x-CX,yy-gy)<=R)|((yy>gy)&(yy<=F-130)&(np.abs(x-CX)<=neckw(yy)))
    hol=(np.hypot(x-CX,yy-gy)<=R-1.7*sp)|((yy>gy)&(yy<=F-130)&(np.abs(x-CX)<=neckw(yy)-1.7*sp))
    glass=G[inG&~hol&(yy<=F-130)]
    B=grid(CX-75,CX+75,F-130+sp,F,sp); 
    col=[(0.78,0.9,1,0.42) if h01(p[None])[0]>0.12 else (1,1,1,0.6) for p in glass]
    col+=[(0.12,0.12,0.13,1) if p[1]>=F-30 else ((0.78,0.78,0.8,1) if int((p[1]-F)//16)%2 else (0.55,0.55,0.58,1)) for p in B]
    I=G[hol&(yy<=F-130-sp)]
    col+=[(0.85,0.93,1,0.16)]*len(I)
    P=np.vstack([glass,B,I]); grp=[0]*len(glass)+[1]*len(B)+[2]*len(I)
    groups=[dict(k=1.0,cells=26,brk=0.011,brk_in=0.2),dict(k=1.0,plastic=0.03,brk=0.6,brk_in=0.6),dict(k=1.0,cells=30,brk=0.011,brk_in=0.2)]
    return P,col,grp,groups,{(0,1):(1.0,0.03),(0,2):(1.0,0.011),(1,2):(1.0,0.03)},sp,14,"LIGHT BULB"

def chest():
    sp=14; w=220; F=FLOOR; lid=F-225; top=F-330
    G=grid(CX-w,CX+w,top,F,sp); x=G[:,0]; y=G[:,1]
    ins=lambda x,y,s:(np.abs(x-CX)<=w-s)&(y<=F-s)&((y>=lid)|(((x-CX)/(w-s))**2+((y-lid)/(lid-top-s))**2<=1))
    m=ins(x,y,0); G=G[m]; x=G[:,0]; y=G[:,1]; shellm=~ins(x,y,1.7*sp); shell=G[shellm]
    inner=G[ins(x,y,2.3*sp)]
    def wood(p):
        x,y=p
        if abs(abs(x-CX)-150)<14 or abs(y-lid)<12: return (0.96,0.76,0.2,1)
        if abs(x-CX)<28 and lid-8<y<lid+52: return (0.08,0.05,0.03,1) if (abs(x-CX)<6 and lid+14<y<lid+38) else (0.85,0.62,0.15,1)
        return (0.55,0.32,0.15,1) if int((y-F)//28)%2 else (0.45,0.25,0.11,1)
    col=[wood(p) for p in shell]
    rng=np.random.default_rng(11)
    golds=[(1,0.84,0.22,1),(0.95,0.7,0.1,1),(1,0.92,0.5,1)]
    for _ in inner:
        col.append(hsv([0.0,0.33,0.6,0.8][rng.integers(4)],0.8,1) if rng.random()<0.05 else golds[rng.integers(3)])
    P=np.vstack([shell,inner]); grp=[0]*len(shell)+[1]*len(inner)
    groups=[dict(k=1.0,cells=14,brk=0.05,brk_in=0.4),dict(k=0.9,brk=0.05,brk_in=0.05,dots=True,bounce=0.55,r=0.5)]
    hid=[wood(p) for p in P]
    return P,col,grp,groups,{},sp,12,"TREASURE CHEST",hid

VIDEOS[4]=[cake,bulb,chest]
THEMES={4:dict(bg=((0.06,0.10,0.19),(0.01,0.02,0.05)),header="100-TON PRESS vs",qcol=(0.35,0.95,1),
  q={"LAYER CAKE":"SQUISH OR SPLAT?","LIGHT BULB":"HOW MANY TONS TO POP IT?","TREASURE CHEST":"WHAT'S IN THE CHEST?"},
  msg={"LAYER CAKE":(2.5,"SPLAT!",(1,0.6,0.75,1)),"LIGHT BULB":(None,"LIGHTS OUT!",(1,0.85,0.4,1)),"TREASURE CHEST":(None,"JACKPOT!",(1,0.85,0.2,1))},
  floor=0.6)}

# ---- video 5: giant donut, water balloon, jar of marbles ----
def donut():
    sp=12; R,ri=215,72; cy=FLOOR-R-1
    P=grid(CX-R,CX+R,cy-R,cy+R,sp); r=np.hypot(P[:,0]-CX,P[:,1]-cy); m=(r<=R)&(r>=ri); P=P[m]; r=r[m]
    a=np.arctan2(P[:,1]-cy,P[:,0]-CX)
    wav=R-34+10*np.sin(7*a)+5*np.sin(13*a+1)
    glaze=(r<wav)&(r>ri+16+4*np.sin(5*a))
    hv=h01(P); spr=[(1,0.95,0.3,1),(0.3,0.85,1,1),(1,1,1,1),(0.45,1,0.45,1),(0.65,0.4,1,1)]
    col=[];grp=[]
    for i in range(len(P)):
        if glaze[i]:
            col.append(spr[int(hv[i]*1000)%5] if hv[i]<0.09 else ((1,0.45,0.72,1) if hv[i]>0.2 else (1,0.58,0.8,1))); grp.append(1)
        else: col.append((0.86,0.58,0.30,1) if hv[i]>0.15 else (0.74,0.46,0.22,1)); grp.append(0)
    soft=lambda k,pl,b:dict(k=k,plastic=pl,brk=b,brk_in=b)
    return P,col,grp,[soft(0.9,0.06,0.65),soft(0.8,0.05,0.5)],{(0,1):(0.85,0.45)},sp,12,"GIANT DONUT"

def balloon():
    sp=12; R=185; cy=FLOOR-R-1
    G=grid(CX-R,CX+R,cy-R-40,cy+R,sp); x=G[:,0]; y=G[:,1]; r=np.hypot(x-CX,y-cy)
    knot=(y<cy-R+8)&(y>cy-R-40)&(np.abs(x-CX)<12+0.5*(cy-R+8-y))
    shell=G[((r<=R)&(r>R-1.6*sp))|knot]; inner=G[r<=R-2.3*sp]
    col=[(1,0.25,0.4,0.9) if h01(p[None])[0]>0.1 else (1,0.55,0.65,0.9) for p in shell]
    col+=[(0.25,0.62+0.2*h01(p[None])[0],1,0.85) for p in inner]
    P=np.vstack([shell,inner]); grp=[0]*len(shell)+[1]*len(inner)
    groups=[dict(k=0.7,cells=10,brk=0.55,brk_in=0.9),dict(k=0.35,brk=0.06,brk_in=0.06,dots=True,bounce=0.08,r=0.62)]
    return P,col,grp,groups,{},sp,12,"WATER BALLOON"

def jar():
    sp=13; w=165; F=FLOOR; top=F-330; lid=top+40
    G=grid(CX-w,CX+w,top,F,sp); x=G[:,0]; y=G[:,1]
    rr=40; cxx=np.clip(x,CX-w+rr,CX+w-rr); cyy=np.minimum(y,F-rr); body=(y>=lid)&(np.hypot(x-cxx,y-cyy)<=rr+0.1)
    lidm=(y<lid)&(np.abs(x-CX)<=w-14)
    inner_m=(y>=lid+1.7*sp)&(np.abs(x-CX)<=w-1.7*sp)&(y<=F-1.7*sp)
    glass=G[body&~inner_m]; L=G[lidm]
    ins=G[(y>=lid+1.9*sp)&(np.abs(x-CX)<=w-1.9*sp)&(y<=F-1.9*sp)&~(body&~inner_m)]
    col=[(0.78,0.92,1,0.40) if h01(p[None])[0]>0.12 else (1,1,1,0.6) for p in glass]
    col+=[(0.82,0.84,0.88,1) if int((p[1]-top)//10)%2 else (0.62,0.64,0.7,1) for p in L]
    rng=np.random.default_rng(21); pal=[(1,0.3,0.3,1),(1,0.8,0.15,1),(0.2,0.8,1,1),(0.35,0.95,0.45,1),(0.75,0.45,1,1),(1,0.55,0.15,1)]
    col+=[pal[rng.integers(6)] for _ in ins]
    P=np.vstack([glass,L,ins]); grp=[0]*len(glass)+[1]*len(L)+[2]*len(ins)
    groups=[dict(k=1.0,cells=24,brk=0.011,brk_in=0.2),dict(k=1.0,plastic=0.03,brk=0.6,brk_in=0.6),dict(k=0.9,brk=0.05,brk_in=0.05,dots=True,bounce=0.6,r=0.62)]
    hid=list(col)
    return P,col,grp,groups,{(0,1):(1.0,0.02),(0,2):(1.0,0.02),(1,2):(1.0,0.03)},sp,14,"JAR OF MARBLES",hid

VIDEOS[5]=[donut,balloon,jar]
THEMES[5]=dict(bg=((0.24,0.10,0.20),(0.05,0.02,0.05)),header="SLOW-MO PRESS · ROUND {r}/3",qcol=(0.75,1,0.35),
  q={"GIANT DONUT":"BOUNCE BACK OR FLAT?","WATER BALLOON":"HOW MUCH CAN IT STRETCH?","JAR OF MARBLES":"GUESS HOW MANY MARBLES"},
  msg={"GIANT DONUT":(2.2,"DONUT PANCAKE!",(1,0.6,0.85,1)),"WATER BALLOON":(None,"SPLASH!",(0.4,0.8,1,1)),"JAR OF MARBLES":(None,"MARBLE AVALANCHE!",(0.75,1,0.35,1))},
  floor=0.65)

# ---- video 6: soap bar, ice cube with strawberry, mystery rock (geode) ----
def soap():
    sp=12; w,h=210,135; F=FLOOR; cy=F-h-1
    P=grid(CX-w,CX+w,cy-h,cy+h,sp)
    r=70; cx_=np.clip(P[:,0],CX-w+r,CX+w-r); cy_=np.clip(P[:,1],cy-h+r,cy+h-r); P=P[np.hypot(P[:,0]-cx_,P[:,1]-cy_)<=r+0.1]
    x=P[:,0]-CX; y=P[:,1]-cy
    emb=(np.abs(np.hypot(x/150,y/62)-1)<0.07)
    hv=h01(P)
    col=[(0.62,0.5,0.86,1) if emb[i] else ((0.84,0.76,0.98,1) if hv[i]>0.12 else (0.9,0.85,1,1)) for i in range(len(P))]
    top=(y<-h+28)&~emb
    col=[(0.93,0.9,1,1) if top[i] else col[i] for i in range(len(P))]
    return P,col,[0]*len(P),[dict(k=0.55,plastic=0.035,brk=0.75,brk_in=0.75)],{},sp,12,"BAR OF SOAP"

def icecube():
    sp=11; s=360; x0,y0=CX-s/2,FLOOR-s
    P=grid(x0,x0+s,y0,y0+s,sp)
    r=40; cx_=np.clip(P[:,0],x0+r,x0+s-r); cy_=np.clip(P[:,1],y0+r,y0+s-r); P=P[np.hypot(P[:,0]-cx_,P[:,1]-cy_)<=r+0.1]
    cxs,cys=CX,y0+s*0.55
    # strawberry: heart-ish shape pointing down
    dx=P[:,0]-cxs; dy=P[:,1]-cys
    berry=((dx/95)**2+((dy+10)/80)**2<=1)|((np.abs(dx)<95*(1-(dy-20)/95))&(dy>10)&(dy<100))
    leaf=(~berry)&(dy<-60)&(dy>-112)&(np.abs(dx)<70)&(np.abs(np.sin(np.arctan2(dy+75,dx)*5))>0.45)
    hv=h01(P); col=[];grp=[]
    for i in range(len(P)):
        if berry[i]: col.append((0.98,0.9,0.5,1) if hv[i]<0.07 else (0.9,0.1+0.1*hv[i],0.18,1)); grp.append(1)
        elif leaf[i]: col.append((0.2,0.62,0.22,1)); grp.append(1)
        else:
            e=min(P[i,0]-x0,x0+s-P[i,0],P[i,1]-y0,y0+s-P[i,1])
            a=0.62 if e<1.6*sp else 0.32
            col.append((0.88,0.97,1,a+0.25) if hv[i]>0.9 else (0.62,0.85,1,a)); grp.append(0)
    groups=[dict(k=1.0,cells=26,brk=0.02,brk_in=0.25),dict(k=0.55,plastic=0.04,brk=0.5,brk_in=0.5)]
    return P,col,grp,groups,{(0,1):(0.9,0.02)},sp,14,"ICE CUBE"

def geode():
    sp=13; F=FLOOR
    ang=np.linspace(0,2*np.pi,15,endpoint=False); rr=np.array([215,228,220,235,212,224,216,232,222,214,229,218,236,213,226])
    cy=F-200; poly=[(CX+rr[k]*np.cos(ang[k])*1.08,min(F,cy+rr[k]*np.sin(ang[k])*0.9)) for k in range(15)]
    G=grid(CX-270,CX+270,cy-230,F,sp); G=G[pip(poly,G)]; d=dist_poly(poly,G)
    shell=G[d<2.6*sp]; inner=G[d>3.2*sp]
    hv=h01(shell); rock=[(0.42,0.38,0.34,1),(0.5,0.46,0.4,1),(0.35,0.31,0.28,1)]
    col=[rock[int(v*97)%3] for v in hv]
    rng=np.random.default_rng(31); dc=dist_poly(poly,inner)
    am=[(0.62,0.28,0.95,1),(0.78,0.5,1,1),(0.45,0.18,0.8,1),(0.95,0.85,1,1)]
    for k in range(len(inner)):
        col.append((0.92,0.92,0.95,1) if dc[k]<3.6*sp and rng.random()<0.6 else am[rng.integers(4)])
    P=np.vstack([shell,inner]); grp=[0]*len(shell)+[1]*len(inner)
    groups=[dict(k=1.0,cells=11,brk=0.07,brk_in=0.5),dict(k=0.9,brk=0.04,brk_in=0.04,dots=True,bounce=0.62,r=0.56)]
    hid=[rock[int(v*97)%3] for v in h01(P)]
    return P,col,grp,groups,{},sp,12,"MYSTERY ROCK",hid

VIDEOS[6]=[soap,icecube,geode]
THEMES[6]=dict(bg=((0.32,0.15,0.09),(0.07,0.03,0.02)),header="PRESS TEST · OBJECT {r} OF 3",qcol=(0.55,1,0.85),
  q={"BAR OF SOAP":"SLIPPERY ENOUGH TO ESCAPE?","ICE CUBE":"FROZEN SOLID… OR FRAGILE?","MYSTERY ROCK":"IT'S JUST A ROCK… RIGHT?"},
  msg={"BAR OF SOAP":(2.0,"BUBBLE BATH!",(0.85,0.75,1,1)),"ICE CUBE":(None,"STRAWBERRY FREED!",(1,0.45,0.5,1)),"MYSTERY ROCK":(None,"IT WAS A GEODE!",(0.8,0.6,1,1))},
  floor=0.6)

# ---- video 7: spaghetti bundle, snow globe, tungsten cube (press breaks) ----
def spaghetti():
    sp=9; F=FLOOR; hgt=410; top=F-hgt; nstr=11; per=3*sp; x0=CX-(nstr*per-sp)/2
    pts=[];sid=[]
    for k in range(nstr):
        for cc in range(2):
            for y in np.arange(top,F+1e-6,sp): pts.append((x0+k*per+cc*sp,y)); sid.append(k)
    S=np.array(pts); sid=np.array(sid)
    rib=grid(x0-sp,x0+nstr*per,F-hgt*0.52-22,F-hgt*0.52+22,sp); rib=rib[(np.abs(((rib[:,0]-x0)%per))>sp*0.5)&(np.abs(((rib[:,0]-x0)%per)-sp)>sp*0.5)]
    rng=np.random.default_rng(7); pal=[(0.98,0.86,0.52,1),(0.95,0.8,0.42,1),(1,0.9,0.6,1),(0.93,0.76,0.38,1)]
    sc=[pal[rng.integers(4)] for _ in range(nstr)]
    col=[sc[s] for s in sid]+[(0.85,0.12,0.16,1) if int((p[0]-x0)//18)%2 else (0.98,0.95,0.9,1) for p in rib]
    P=np.vstack([S,rib]); grp=[0]*len(S)+[1]*len(rib)
    offs=rng.uniform(0,70,nstr); lens=rng.uniform(55,90,nstr)
    def cf(Q):
        k=np.clip(((Q[:,0]-x0+sp)//per).astype(int),0,nstr-1); return (k*100+((Q[:,1]-top+offs[k])//lens[k])).astype(int)
    groups=[dict(k=1.0,cellfn=cf,brk=0.012,brk_in=0.25),dict(k=0.8,plastic=0.04,brk=0.5,brk_in=0.5)]
    return P,col,grp,groups,{(0,1):(0.9,0.08)},sp,14,"SPAGHETTI"

def snowglobe():
    sp=12; F=FLOOR; R=190; gy=F-95-R+30
    G=grid(CX-R,CX+R,gy-R,F,sp); x=G[:,0]; y=G[:,1]; r=np.hypot(x-CX,y-gy)
    base=(y>F-95)&(np.abs(x-CX)<=150+0.45*(y-(F-95)))
    sph=(r<=R)&(y<=F-95)
    glass=G[sph&(r>R-1.6*sp)]
    ins=G[sph&(r<=R-2.2*sp)]
    hx=np.abs(ins[:,0]-CX); hyb=ins[:,1]
    house=((hx<55)&(hyb>F-95-90)&(hyb<=F-95-2.2*sp+12))|((hyb<=F-95-90)&(hyb>F-95-150)&(hx<75-(F-95-90-hyb)*1.2))
    tree=(np.abs(ins[:,0]-(CX+110))<30-0.3*np.maximum(0,(F-95-ins[:,1])-20))&(ins[:,1]>F-95-110)&(ins[:,1]<=F-95-2.2*sp+12)&~house
    ground=(ins[:,1]>F-95-2.2*sp-14)&~house&~tree
    solid=house|tree|ground
    snow=ins[~solid]; rng=np.random.default_rng(41); snow=snow[rng.random(len(snow))<0.4]
    B=G[base]
    col=[(0.75,0.9,1,0.5) if h01(p[None])[0]>0.12 else (1,1,1,0.8) for p in glass]
    col+=[(0.42,0.24,0.12,1) if int((p[1]-F)//22)%2 else (0.52,0.31,0.16,1) for p in B]
    sol=ins[solid]; sc=[]
    for p,hh,tt in zip(sol,house[solid],tree[solid]):
        if tt: sc.append((0.12,0.5,0.3,1))
        elif hh:
            if p[1]<=F-95-90: sc.append((0.8,0.15,0.18,1))
            elif abs(p[0]-CX)<16 and p[1]>F-95-60: sc.append((0.35,0.2,0.1,1))
            elif abs(abs(p[0]-CX)-34)<10 and F-95-80<p[1]<F-95-58: sc.append((1,0.85,0.35,1))
            else: sc.append((0.96,0.9,0.78,1))
        else: sc.append((0.97,0.98,1,1))
    col+=sc
    col+=[(1,1,1,0.95) for _ in snow]
    P=np.vstack([glass,B,sol,snow]); grp=[0]*len(glass)+[1]*len(B)+[3]*len(sol)+[2]*len(snow)
    groups=[dict(k=1.0,cells=24,brk=0.011,brk_in=0.2),dict(k=1.0,plastic=0.03,brk=0.6,brk_in=0.6),
            dict(k=0.9,brk=0.05,brk_in=0.05,dots=True,bounce=0.3,r=0.4),dict(k=0.8,plastic=0.04,brk=0.5,brk_in=0.5)]
    hid=list(col)
    return P,col,grp,groups,{(0,1):(1.0,0.02),(1,3):(1.0,0.3),(0,3):(1.0,0.02)},sp,14,"SNOW GLOBE",hid

def tungsten():
    sp=11; s=250; x0,y0=CX-s/2,FLOOR-s
    P=grid(x0,x0+s,y0,y0+s,sp)
    col=[]
    for x,y in P:
        u=(x-x0)/s; v=(y-y0)/s
        if u+v<0.35 or (u<0.08) or (v<0.08): col.append((0.78,0.8,0.84,1))
        elif u>0.92 or v>0.92: col.append((0.32,0.33,0.37,1))
        else:
            g=0.52+0.08*np.sin(u*40+v*3)*0.5; col.append((g,g*1.01,g*1.06,1))
    return P,col,[0]*len(P),[dict(k=1.0)],{},sp,14,"TUNGSTEN CUBE"

VIDEOS[7]=[spaghetti,snowglobe,tungsten]

# ---- video 8: chocolate bar (half foil), coconut, piggy bank (coins) ----
def chocolate():
    sp=11; w,h=440,230; x0,y0=CX-w/2,FLOOR-h
    P=grid(x0,x0+w,y0,y0+h,sp)
    nx,ny=4,2; sx,sy=w/nx,h/ny; foilx=x0+w*0.62
    ix=np.clip(((P[:,0]-x0)//sx).astype(int),0,nx-1); iy=np.clip(((P[:,1]-y0)//sy).astype(int),0,ny-1)
    lx=(P[:,0]-x0)-ix*sx; ly=(P[:,1]-y0)-iy*sy
    groove=(np.minimum(lx,sx-lx)<sp*0.8)|(np.minimum(ly,sy-ly)<sp*0.8)
    bevel=(lx<sp*2.2)|(ly<sp*2.2)
    foil=P[:,0]>foilx
    hv=h01(P); col=[];grp=[]
    for i in range(len(P)):
        if foil[i]:
            v=0.62+0.33*((np.sin(P[i,0]*0.21+P[i,1]*0.13)+np.sin(P[i,1]*0.37-P[i,0]*0.05))*0.25+0.5)
            col.append((v,v,v*1.04,1) if hv[i]>0.06 else (1,1,1,1)); grp.append(1)
        elif groove[i]: col.append((0.24,0.12,0.06,1)); grp.append(0)
        elif bevel[i]: col.append((0.55,0.32,0.18,1)); grp.append(0)
        else: col.append((0.42,0.23,0.12,1)); grp.append(0)
    cf=lambda Q:(np.clip(((Q[:,0]-x0)//sx),0,nx-1)+nx*np.clip(((Q[:,1]-y0)//sy),0,ny-1)).astype(int)
    groups=[dict(k=1.0,brk=0.012,brk_in=0.3,cellfn=cf),dict(k=0.7,plastic=0.05,brk=0.6,brk_in=0.6)]
    return P,col,grp,groups,{(0,1):(0.8,0.05)},sp,12,"CHOCOLATE BAR"

def coconut():
    sp=12; rx,ry=190,170; cy=FLOOR-ry-1
    def inside(Q,s=0): return ((Q[:,0]-CX)/(rx-s))**2+((Q[:,1]-cy)/(ry-s))**2<=1
    G=grid(CX-rx,CX+rx,cy-ry,cy+ry,sp); G=G[inside(G)]
    shell=G[~inside(G,1.7*sp)]; flesh=G[inside(G,1.7*sp)&~inside(G,3.4*sp)]; milk=G[inside(G,3.9*sp)]
    hv=h01(shell); ang=np.arctan2(shell[:,1]-cy,shell[:,0]-CX)
    col=[(0.30,0.18,0.09,1) if np.sin(ang[i]*23+hv[i]*3)>0 else (0.45,0.29,0.15,1) for i in range(len(shell))]
    # three "eyes" near top
    for i,p in enumerate(shell):
        for ex in (-30,0,30):
            if np.hypot(p[0]-(CX+ex),p[1]-(cy-ry+16+(8 if ex==0 else 0)))<11: col[i]=(0.14,0.08,0.04,1)
    col+=[(0.98,0.97,0.93,1)]*len(flesh)
    col+=[(0.93,0.95,0.97,0.85) if h01(p[None])[0]>0.2 else (1,1,1,0.95) for p in milk]
    P=np.vstack([shell,flesh,milk]); grp=[0]*len(shell)+[1]*len(flesh)+[2]*len(milk)
    groups=[dict(k=1.0,cells=12,brk=0.03,brk_in=0.45),dict(k=0.8,plastic=0.04,brk=0.35,brk_in=0.35),
            dict(k=0.35,brk=0.06,brk_in=0.06,dots=True,bounce=0.1,r=0.6)]
    hid=[(0.30,0.18,0.09,1) if np.sin(np.arctan2(p[1]-cy,p[0]-CX)*23)>0 else (0.45,0.29,0.15,1) for p in P]
    return P,col,grp,groups,{(0,1):(1.0,0.03)},sp,14,"COCONUT"

def piggy():
    sp=13; rx,ry=205,150; F=FLOOR; legh=45; cy=F-legh-ry+12
    def body(Q,s=0): return ((Q[:,0]-CX)/(rx-s))**2+((Q[:,1]-cy)/(ry-s))**2<=1
    G=grid(CX-rx-60,CX+rx+60,cy-ry-60,F,sp); x=G[:,0]; y=G[:,1]
    snout=np.hypot((x-(CX+rx+8))/34,(y-(cy+5))/44)<=1
    ears=np.zeros(len(G),bool)
    for ex in (-95,55):
        ax,ay=CX+ex,cy-ry+30; ears|=(y<ay)&(y>ay-62)&(np.abs(x-(ax+18))<(y-(ay-62))*0.55)
    legs=np.zeros(len(G),bool)
    for lx_ in (-130,-55,55,130): legs|=(np.abs(x-(CX+lx_))<22)&(y>cy+ry*0.55)&(y<=F)
    tail=np.hypot(x-(CX-rx-14),y-(cy-30))<14
    m=body(G)|snout|ears|legs|tail; G=G[m]
    hollow=body(G,1.7*sp); shell=G[~hollow]; inner=G[body(G,2.3*sp)]
    col=[]
    for p in shell:
        px,py_=p
        if np.hypot((px-(CX+rx+8))/34,(py_-(cy+5))/44)<=1:
            col.append((0.62,0.22,0.36,1) if any(np.hypot(px-(CX+rx+8),py_-(cy+5+d))<8 for d in (-14,14)) else (1,0.62,0.74,1))
        elif np.hypot(px-(CX+rx-55),py_-(cy-50))<11: col.append((0.12,0.06,0.1,1))
        elif abs(px-(CX-10))<38 and abs(py_-(cy-ry+6))<9: col.append((0.35,0.1,0.2,1))
        else: col.append((1,0.5,0.66,1) if h01(p[None])[0]>0.1 else (1,0.72,0.82,1))
    rng=np.random.default_rng(17); cc=[(1,0.82,0.25,1),(0.92,0.7,0.15,1),(0.82,0.84,0.88,1),(0.7,0.72,0.78,1),(0.85,0.5,0.28,1)]
    col+=[cc[rng.integers(5)] for _ in inner]
    P=np.vstack([shell,inner]); grp=[0]*len(shell)+[1]*len(inner)
    groups=[dict(k=1.0,cells=16,brk=0.04,brk_in=0.35),dict(k=0.9,brk=0.05,brk_in=0.05,dots=True,bounce=0.5,r=0.56)]
    hid=list(col[:len(shell)])+[(1,0.5,0.66,1)]*len(inner)
    return P,col,grp,groups,{},sp,12,"PIGGY BANK",hid

VIDEOS[8]=[chocolate,coconut,piggy]
THEMES[8]=dict(bg=((0.03,0.22,0.24),(0.01,0.04,0.05)),header="DAILY CRUSH · NO. {r}",qcol=(1,0.62,0.82),
  q={"CHOCOLATE BAR":"CLEAN SQUARES OR CRUMBS?","COCONUT":"HOW MANY TONS FOR A COCONUT?","PIGGY BANK":"HOW MUCH IS INSIDE?"},
  msg={"CHOCOLATE BAR":(None,"SNAP! SNAP! SNAP!",(1,0.8,0.55,1)),"COCONUT":(None,"COCONUT MILK!",(0.95,0.97,1,1)),"PIGGY BANK":(None,"SAVINGS UNLOCKED!",(1,0.85,0.3,1))},
  floor=0.6)
THEMES[7]=dict(bg=((0.13,0.21,0.14),(0.02,0.05,0.03)),header="PRESS LAB · TRIAL {r}",gap=190,qcol=(1,0.58,0.45),
  q={"SPAGHETTI":"BEND… OR SNAP?","SNOW GLOBE":"WHERE DOES THE SNOW GO?","TUNGSTEN CUBE":"CAN THE PRESS CRUSH METAL?"},
  msg={"SPAGHETTI":(None,"PASTA SHARDS!",(1,0.85,0.5,1)),"SNOW GLOBE":(None,"LET IT SNOW!",(0.85,0.95,1,1)),"TUNGSTEN CUBE":(None,"THE PRESS BROKE!",(1,0.45,0.3,1))},
  floor=0.55)
