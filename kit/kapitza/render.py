"""Péndulo de Kapitza: un palo que se queda de pie solo porque lo sacuden. Uso: render.py keys DIR t… | mp4 SALIDA"""
import sys,os; D_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[D_,os.path.join(D_,'../common')]
from short import *
from sim import run
TEND=32.0
B0,B1,MINT,YEL,COR,WHITE,LIL='#170B2E','#4A1663','#6CFFC4','#FFD84A','#FF5D73','#FFFFFF','#BFA6E8'
off=lambda ts,d=.02:(lambda t: cl(1-(t-ts)/d))
# actos: t0, t1 (vídeo), espera, tramos de cámara lenta [(duración, factor)], N, escala, f, a, sim
class Act:
    def __init__(s,t0,t1,wait,seg,N,sc,f,a,th0,py,stop=None,kick=None):
        s.__dict__.update(locals()); s.L=.2; T=sum(d/k for d,k in seg)+.2
        s.S=run(N,.2,a,f,th0,T,dt=1e-4 if N==1 else 2e-4,damp=.8,kick=kick,f_of_t=off(stop) if stop else None,every=10 if N==1 else 5); s.dts=1e-3
    def ts(s,t):
        u=t-s.t0-s.wait
        if u<0: return 0,s.seg[0][1]
        x=0
        for d,k in s.seg:
            if u<d: return x+u/k,k
            x+=d/k; u-=d
        return x,s.seg[-1][1]
    def at(s,x): q=min(x/s.dts,len(s.S)-1.001); i=int(q); return s.S[i]+(s.S[i+1]-s.S[i])*(q-i)
A=[Act(0,3.4,.0,[(3.4,5)],1,2100,0,.0,.22,1190),
   Act(3.4,7.2,.15,[(4,4.4)],1,2100,12,.02,.22,1190),
   Act(7.2,20.6,3.9,[(8,5),(1.6,3)],1,2100,20,.02,.15,1190,stop=1.6,kick=(.74,2.0)),
   Act(20.6,TEND,2.6,[(5.0,10),(4,4)],3,1060,40,.015,[.10,.05,-.04],1290,stop=.5)]
TQ=11.1; T3=23.2; TSTOP=T3+5.0
def act(t): return next(a for a in A[::-1] if t>=a.t0)
def pts(a,x,r):
    p=[(540,a.py-r[-1]*a.sc)]
    for j in range(a.N): p.append((p[-1][0]+a.L*a.sc*math.sin(r[1+j]),p[-1][1]-a.L*a.sc*math.cos(r[1+j])))
    return p
def scene(t):
    g=cairo.LinearGradient(0,0,0,H); g.add_color_stop_rgb(0,*hx(B0)[:3]); g.add_color_stop_rgb(1,*hx(B1)[:3]); c.set_source(g); c.paint()
    a=act(t); x,k=a.ts(t); r=a.at(x); on=1-(cl((x-a.stop)/.02) if a.stop else 0); run_=a.f>0 and t>a.t0+a.wait and on>0
    g=cairo.RadialGradient(540,a.py-250,40,540,a.py-250,720); g.add_color_stop_rgba(0,*hx('#B44BFF',.34)); g.add_color_stop_rgba(1,*hx('#B44BFF',0)); c.set_source(g); c.paint()
    c.save(); c.set_dash([14,16]); line([(540,a.py-30),(540,a.py-a.N*.2*a.sc-70)],LIL,4,.35); c.restore()
    for d in range(-90,91,15):                    # transportador
        q=math.radians(d); R=.2*a.sc*a.N+62
        if a.N==1: line([(540+R*math.sin(q),a.py-R*math.cos(q)),(540+(R+(26 if d%45==0 else 13))*math.sin(q),a.py-(R+(26 if d%45==0 else 13))*math.cos(q))],LIL,5,.5)
    # motor con biela: el perno gira de verdad y mueve el pivote
    w=2*math.pi*a.f*x; yp=r[-1]*a.sc; cy=a.py+235; am=a.a*a.sc*on
    c.rectangle(250,cy+118,580,30); col('#2C1747'); c.fill(); rr(395,cy-105,290,228,34); col('#8F7BB8'); c.fill(); rr(403,cy-97,274,212,28); col('#34204F'); c.fill()
    circ(540,cy,78,'#8F7BB8'); circ(540,cy,66,'#4B3370')
    for i in range(3): q=w+i*2.094; line([(540,cy),(540+60*math.cos(q),cy-60*math.sin(q))],'#8F7BB8',8)
    px,pyy=540+am*math.cos(w),cy-am*math.sin(w); py=a.py-yp; line([(px,pyy),(540,py+62)],COR,20); circ(px,pyy,15,YEL)
    for sx in (-1,1): line([(540+sx*62,a.py-48),(540+sx*62,a.py+122)],'#8F7BB8',12)
    rr(492,py-6,96,74,16); col(COR); c.fill(); rr(492,py-6,96,22,11); col('#FF95A4'); c.fill()
    # estela de la punta
    n=46; tr=[pts(a,0,a.at(max(0,x-.16*i/n)))[-1] for i in range(n)] if x>0 else []
    for i in range(1,len(tr)): line([tr[i-1],tr[i]],YEL,16*(1-i/n)+2,.5*(1-i/n))
    p=pts(a,x,r)
    for j in range(a.N): line([p[j],p[j+1]],'#0D0620',34); line([p[j],p[j+1]],MINT if j%2==0 else '#3EC9FF',22)
    for j in range(a.N): circ(*p[j],17,WHITE); circ(*p[j],8,B0)
    for j in range(1,a.N): circ(*p[j],24,WHITE); circ(*p[j],12,B0)
    R=46 if a.N==1 else 38; circ(*p[-1],R+6,'#0D0620'); circ(*p[-1],R,YEL); circ(p[-1][0]-R*.3,p[-1][1]-R*.32,R*.26,'#FFF6CC')
    return a,x,k,r,p,run_
def pill(s,x,y,t,t0,cf,ct,sz=60):
    k=back((t-t0)/.3)
    if t<t0: return
    font(sz); w=c.text_extents(s).width+80; rr(x-w*k/2,y-58*k,w*k,96*k,48*max(k,.05)); col(cf); c.fill(); text(s,x,y+12,sz,ct,scale=k)
def frame(t):
    c.identity_matrix(); c.new_path(); a,x,k,r,p,run_=scene(t); u=t-a.t0; I=A.index(a)
    hd=[('CAN SHAKING KEEP','A STICK STANDING UP?'),('SHAKE THE BASE','12 TIMES A SECOND'),None,('3 STICKS, JUST HINGED','40 SHAKES A SECOND')][I]
    if I==2: hd=('HOW FAST BEFORE IT','STAYS UP BY ITSELF?') if t<TQ else ('SHAKE THE BASE','20 TIMES A SECOND') if t<A[2].t0+3.9+8 else ('SWITCH OFF','THE SHAKING…')
    if I==3 and t<T3: hd=('OK… BUT CAN IT HOLD','3 LOOSE STICKS?')
    if I==3 and t>TSTOP: hd=('STOP SHAKING…','AND IT ALL COLLAPSES')
    text(hd[0],540,245,62,WHITE); text(hd[1],540,342,84,YEL)
    wr=lambda v:abs((math.degrees(v)+180)%360-180); tilt=max(wr(v) for v in r[1:1+a.N])
    if I<2:
        fell=next((i for i in range(int(u*30)+1) if abs(a.at(a.ts(a.t0+i/30)[0])[1])>1.5),None)
        if fell is not None: pill('IT FELL!' if I==0 else 'STILL FALLS!',540,480,t,a.t0+fell/30,COR,WHITE)
    if I==2 and t<TQ:
        for i,o in enumerate(('20 / sec','200 / sec','2,000 / sec')):
            q=back((u-.3-.15*i)/.3)
            if u>.3+.15*i: rr(200+i*340-155*q,470-60*q,310*q,120*q,60*max(q,.05)); col('#2C1747'); c.fill_preserve(); col(MINT); c.set_line_width(6); c.stroke(); text(o,200+i*340,487,50,WHITE,maxw=265,scale=q)
        if t>TQ-3: v=TQ-t; circ(900,900,62,YEL); text(str(math.ceil(v)),900,927,76,B0); c.new_path(); c.arc(900,900,76,-math.pi/2,-math.pi/2+6.283*(v%1)); col(YEL); c.set_line_width(10); c.stroke()
    tk=TQ+.74*5
    if I==2 and TQ<=t:
        if t<tk-.9: pill('IT STANDS!',540,480,t,TQ+.5,MINT,B0)
        elif t<tk+.75: pill('NOW PUSH IT…',540,480,t,tk-.9,WHITE,B0)
        elif t<A[2].t0+11.9: pill('IT COMES BACK!',540,480,t,tk+.75,MINT,B0)
        if tk-.9<t<tk+.5:                          # dedo-empujador
            tip=pts(a,0,a.at(.74))[-1]; q=ss((t-tk+.5)/.5) if t<tk else 1-ss((t-tk)/.45)
            X=lerp(-60,tip[0]-50,q); line([(-60,tip[1]),(X-34,tip[1])],'#FFB27A',66); circ(X-34,tip[1],33,'#FFB27A')
    if I==3:
        if T3+.5<t<T3+2.6: pill('NO WAY…',540,480,t,T3+.5,WHITE,B0)
        elif T3+2.6<=t<TSTOP: pill('3 STICKS. NO GLUE.',540,480,t,T3+2.6,MINT,B0)
    sl=f'SLOW-MO {k:g}×'
    text(sl,1010,1600,38,LIL,.9,align=1)
    rr(110,1660,860,96,48); col('#0D0620',.85); c.fill()
    text('SHAKES / SEC',155,1723,34,LIL,align=0); text(str(a.f if run_ else 0),560,1725,52,YEL,align=1)
    text('TILT',610,1723,34,LIL,align=0); text(f'{min(tilt,180):.0f}°',925,1725,52,MINT if tilt<60 else COR,align=1)
    for tc in (A[1].t0,A[2].t0,A[3].t0):
        if tc<=t<tc+.18: col(WHITE,.35*(1-(t-tc)/.18)); c.paint()
    if t>TEND-.7: col('#000000',cl((t-TEND+.7)/.55)); c.paint()
# --- sonido: motor de válvulas + arpegio chiptune en Do# frigio dominante, 138 ppm
rg=np.random.default_rng(11); tt=lambda d: np.arange(int(d*SR))/SR; f0=lambda m:440*2**((m-69)/12)
def sq(m,d=.2,q=9,pw=.3): x=tt(d); y=np.where((f0(m)*x)%1<pw,1.,-1.); return np.convolve(y,np.ones(8)/8,'same')*np.exp(-x*q)*np.minimum(1,x/.003)
def tri(m,d=.2): x=tt(d); return (2*np.abs(2*((f0(m)*x)%1)-1)-1)*np.exp(-x*5)
def nz(d,q,w=1): x=tt(d); n=rg.normal(0,1,len(x)); return (np.diff(n,prepend=0) if w==0 else np.convolve(n,np.ones(w)/w**.5,'same'))*np.exp(-x*q)
def boom(f=55): x=tt(.6); return np.sin(2*np.pi*(f*x+60*(1-np.exp(-x*28))/28))*np.exp(-x*7)
def spring(up=1): x=tt(.7); return np.sin(2*np.pi*(240*x+(60*np.sin(2*np.pi*13*x)/13)*np.exp(-x*3))*(1.4 if up else 1))*np.exp(-x*5)
def audio(path):
    M=Mix(TEND); sc=[61,62,65,66,68,69,71,73]; e=60/138/4; i=0; t=0.; pat=[0,4,7,4,2,4,7,5,0,4,7,4,1,3,5,3]
    while t<TEND-.8:
        a=act(t); stand=(TQ+.5<t<A[2].t0+11.9) or (T3+2.6<t<TSTOP); q=TQ-3<t<TQ or A[3].t0+.6<t<T3; dead=A[2].t0+11.9<=t<A[3].t0 or t>=TSTOP
        s=i%16
        if stand:
            M.add(sq(sc[pat[s]]+(12 if (i//32)%2 else 0)),t,.16,.3*(-1)**i)
            if s%4==0: M.add(boom(),t,.6)
            if s%8==4: M.add(nz(.15,24),t,.12)
            if s in(0,3,6,10,12): M.add(tri(37+(1 if s==12 else 0),.25),t,.42)
        elif not q and not dead:
            if s%8 in(0,3): M.add(tri(37,.3),t,.45)
            if s%4==2: M.add(sq(sc[(i//4)%3],.12,16),t,.1)
        i+=1; t=i*e
    for T in (TQ,T3):
        for j in range(3 if T==TQ else 2): M.add(sq(61+j,.12,14,.5),T-(3 if T==TQ else 2)+j,.4); M.add(boom(48),T-(3 if T==TQ else 2)+j,.6)
        for j in range(20): M.add(nz(.05,50,0),T-1+j/20,.02+.012*j)
    for a in A:                                    # un golpe de válvula por cada sacudida real
        pv=None
        for f in np.arange(a.t0,a.t1,1/400):
            x,_=a.ts(f)
            if a.f==0 or f<a.t0+a.wait or (a.stop and x>a.stop): continue
            n=int(x*a.f*2)
            if n!=pv: M.add(nz(.05,70,3 if n%2 else 8),f,.2 if n%2 else .34,.25*(-1)**n); pv=n
        if a.f: 
            d=min(a.t1,a.t0+a.wait+(a.seg[0][0]))-a.t0-a.wait; x=tt(d); M.add((np.sin(2*np.pi*a.f*2.5*x)+.5*np.sign(np.sin(2*np.pi*a.f*5*x)))*np.minimum(1,np.minimum(x*8,(d-x)*8)),a.t0+a.wait,.07)
    for a in A[:2]:
        for f in np.arange(a.t0,a.t1,1/60):
            if abs(a.at(a.ts(f)[0])[1])>1.5: M.add(boom(70),f,1.1); M.add(nz(.3,12,12),f,.5); [M.add(sq(61-2*j,.15,10,.5),f+.1*j,.2) for j in range(3)]; break
    tk=TQ+.74*5; M.add(spring(),tk,.7); M.add(nz(.1,30,6),tk,.6)
    for T in (TQ+.5,T3+2.6): [M.add(sq(m,.5,5),T+.05*j,.2,-.4+.2*j) for j,m in enumerate((61,65,68,73,77))]
    for T in (A[2].t0+11.9,TSTOP):
        x=tt(1.3); M.add(np.sin(2*np.pi*np.cumsum(330*np.exp(-x*1.8))/SR)*np.exp(-x*1.2),T,.35)
    for j,d in enumerate((1.25,1.5,1.8)): M.add(boom(75-12*j),TSTOP+d,.9); M.add(nz(.3,12,10),TSTOP+d,.5)
    M.add(tri(37,1.5),TSTOP+2.3,.6); M.save(path)
if __name__=='__main__': main(frame,audio,TEND)
