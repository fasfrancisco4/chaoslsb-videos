"""¿Cuántos imanes (acelerador magnético ideal) para lanzar una bola al espacio? Uso: render.py keys DIR t… | mp4 SALIDA"""
import sys,os; D_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[D_,os.path.join(D_,'../common')]
from short import *
TEND=24.5
BG1,BG2,LIME,CYAN,MAG,WH='#0B1F24','#123A3F','#C6FF3D','#3DE7FF','#FF3D8B','#F2FBFF'
TY=1150
# hitos: n final, etiqueta, t0, t1
S=[(90,'AS FAST AS A FASTBALL',1.6,3.8),
   (1000,'RACE-CAR FAST',4.6,6.8),
   (11800,'SPEED OF SOUND!',7.6,9.8),
   (100000,'FASTER THAN A BULLET',10.6,12.8),
   (12500000,'ESCAPE SPEED!',17.6,19.6)]
TQ=13.6; TZ=20.4
def n_at(t):
    if t<1.0: return 0
    if t<S[0][2]: return 1+int(3*cl((t-1)/.6))
    prev=4
    for i,(n,_,t0,t1) in enumerate(S):
        if t<t0: return prev
        if t<t1:
            u=ss((t-t0)/(t1-t0)); return int(round(prev*(n/prev)**u))
        prev=n
    return prev
def v_of(n): return math.sqrt(10*n)
def fmt_v(v):
    return f'{v:,.0f} m/s' if v<1000 else f'{v/1000:,.1f} km/s'
SCROLL=[0.0]
def frame(t):
    g=cairo.LinearGradient(0,0,0,H); g.add_color_stop_rgb(0,*hx(BG1)[:3]); g.add_color_stop_rgb(1,*hx(BG2)[:3]); c.set_source(g); c.paint()
    # rejilla
    c.set_line_width(2); col(CYAN,.06)
    for x in range(0,W,90): c.move_to(x,0); c.line_to(x,H)
    for y in range(0,H,90): c.move_to(0,y); c.line_to(W,y)
    c.stroke()
    n=n_at(t); v=v_of(n)
    z=ss((t-TZ)/1.2)
    if z<1:
        c.save(); c.translate(540,TY); c.scale((1-z*.95)*1.5,(1-z*.95)*1.5); c.translate(-540,-TY)
        track(t,v); c.restore()
    if z>0: earth_view(t,z)
    hud(t,n,v,z)
    fo=ss((t-(TEND-1.0))/1.0)
    if fo>0: c.set_source_rgba(0,0,0,fo); c.paint()
def pos(t):
    # desplazamiento visual: px/s crece con log de la velocidad
    tt=np.linspace(0,t,max(2,int(t*60)))
    sp=[0 if x<1 else 60+220*math.log10(1+v_of(n_at(x))) for x in tt]
    return np.trapezoid(sp,tt) if hasattr(np,'trapezoid') else np.trapz(sp,tt)
P={}
def track(t,v):
    key=round(t*30); 
    if key not in P: P[key]=pos(t)
    off=P[key]
    sp=0 if t<1 else 60+220*math.log10(1+v)
    blur=cl((sp-300)/700)
    # raíl
    c.rectangle(-200,TY+40,W+400,26); col('#2E4A50'); c.fill(); c.rectangle(-200,TY+40,W+400,6); col(CYAN,.5); c.fill()
    # imanes (bobinas) cada 240 px
    sp_=240; x0=-(off%sp_)
    for k in range(-1,7):
        x=x0+k*sp_+120
        idx=int(off//sp_)+k
        glow=1 if abs(x-540)<60 else .25
        if blur>0:
            c.rectangle(x-60-80*blur,TY-70,120+160*blur,110); col('#C93A4A',.25*blur); c.fill()
        rr(x-55,TY-70,110,110,16); col('#C93A4A'); c.fill()
        for j in range(5): c.rectangle(x-55,TY-62+j*20,110,7); col('#E8A33D',.9); c.fill()
        rr(x-55,TY-70,110,110,16); col(LIME,glow*.9); c.set_line_width(4); c.stroke()
    # bola
    if blur>0:
        gr=cairo.LinearGradient(540-700*blur,0,540,0); gr.add_color_stop_rgba(0,*hx(CYAN)[:3],0); gr.add_color_stop_rgba(1,*hx(CYAN)[:3],.7)
        c.rectangle(540-700*blur,TY-75,700*blur,70); c.set_source(gr); c.fill()
    g=cairo.RadialGradient(525,TY-55,5,540,TY-40,40); g.add_color_stop_rgb(0,1,1,1); g.add_color_stop_rgb(.4,.75,.8,.85); g.add_color_stop_rgb(1,.3,.33,.38)
    c.new_path(); c.arc(540,TY-40,40,0,7); c.set_source(g); c.fill()
    # chispas en el imán que dispara
    if t>1:
        for k in range(6):
            a=k*1.05+t*13; r=50+20*((t*7+k)%1)
            circ(540+r*math.cos(a),TY-40+r*math.sin(a),4,LIME,.6)
    # anillo del muro del sonido
    tb=S[2][3]; ab=cl(1-(t-tb)/.8)*(t>tb)
    if ab>0:
        for k in range(3):
            r=60+(t-tb)*900+k*60; c.new_path(); c.arc(540,TY-40,r,0,7); col(WH,ab*.6); c.set_line_width(8); c.stroke()
def earth_view(t,z):
    R=330; cx,cy=540,1250
    c.save(); 
    for k in range(120):
        rng=k*7919%997
        circ((rng*13)%W,(rng*29)%1900,1.5+(k%3),WH,z*.6)
    g=cairo.RadialGradient(cx-90,cy-110,40,cx,cy,R); g.add_color_stop_rgb(0,.45,.75,1); g.add_color_stop_rgb(1,.1,.3,.6)
    c.new_path(); c.arc(cx,cy,R,0,7); c.set_source(g); c.fill_preserve()
    c.save(); c.clip()
    for (x,y,r) in [(-80,-120,90),(60,40,110),(-150,90,70),(130,-160,60)]: circ(cx+x,cy+y,r,'#3FA36A',z)
    c.restore()
    c.new_path(); c.arc(cx,cy,R+10,0,7); col(CYAN,.4*z); c.set_line_width(10); c.stroke()
    # pista tangente en la cima y bola que sale
    c.rectangle(cx-200,cy-R-6,200,8); col(LIME,z); c.fill()
    u=cl((t-TZ-.6)/3.0); bx=cx+u**1.3*900; by=cy-R-14-u**1.6*1300
    tr=[(cx+(s*u)**1.3*900,cy-R-14-(s*u)**1.6*1300) for s in np.linspace(0,1,30)]
    if u>0: line(tr,CYAN,8,z*.8)
    circ(bx,by,14,WH,z)
    c.restore()
def hud(t,n,v,z):
    # gancho
    a0=cl(t/.2+.5)*(1-ss((t-S[0][2]+.2)/.3))
    text('EVERY MAGNET',540,190,96,WH,a0,out=BG1,ow=12)
    text('KICKS THE BALL FASTER',540,290,64,LIME,a0,out=BG1,ow=10)
    # hitos
    for i,(N,lab,t0,t1) in enumerate(S[:4]):
        tend=(S[i+1][2] if i<3 else TQ)
        a=ss((t-t1)/.2)*(1-ss((t-tend+.25)/.25))
        if a>0:
            text(lab,540,260,84 if i!=2 else 104,LIME if i!=2 else MAG,a,out=BG1,ow=12,scale=back((t-t1)/.35),maxw=1000)
            text(f'{N:,} MAGNETS',540,360,56,WH,a,out=BG1,ow=10)
    # pregunta
    aq=ss((t-TQ)/.35)*(1-ss((t-S[4][2]+.2)/.3))
    if aq>0:
        text('HOW MANY MAGNETS',540,190,92,WH,aq,out=BG1,ow=14,scale=back((t-TQ)/.4))
        text('TO ESCAPE EARTH?',540,300,104,LIME,aq,out=BG1,ow=14,scale=back((t-TQ-.15)/.4))
        for k,o in enumerate(['1 MILLION?','12.5 MILLION?','1 BILLION?']):
            ao=aq*cl((t-TQ-.7-.35*k)/.25)
            if ao>0:
                y=440+k*115; rr(240,y,600,92,46); col(WH,.95*ao); c.fill_preserve(); col(CYAN,ao); c.set_line_width(5); c.stroke()
                text(o,540,y+64,50,BG1,ao)
        for k in range(3):
            tk=TQ+2.1+k*.6; ak=cl((t-tk)/.1)*(1-cl((t-tk-.5)/.1))
            if ak>0: text(str(3-k),540,880,170,MAG,ak,out=BG1,ow=16,scale=back((t-tk)/.3))
    # resultado final
    t1=S[4][3]; af=ss((t-t1)/.3)
    if af>0:
        text('12.5 MILLION',540,200,124,LIME,af,out=BG1,ow=16,scale=back((t-t1)/.45))
        text('MAGNETS · ESCAPE SPEED',540,290,58,WH,af,out=BG1,ow=10)
        a2=ss((t-TZ-1.4)/.4)
        text('a track 627 km long',540,1720,66,WH,a2,out=BG1,ow=10)
        text('ideal model: no air, no friction',540,1790,36,CYAN,a2,w='Inter Bold')
    # contador
    ac=1-ss((t-TZ)/.4)
    if ac>0:
        text('MAGNETS',300,1620,38,CYAN,ac,w='Inter Bold'); text('SPEED',780,1620,38,CYAN,ac,w='Inter Bold')
        text(f'{n:,}',300,1720,84,WH,ac,out=BG1,ow=10,maxw=460)
        text(fmt_v(v),780,1720,84,LIME,ac,out=BG1,ow=10,maxw=460)
        # barra de velocidad (log) hacia 11.2 km/s
        u=cl(math.log10(1+v)/math.log10(11201))
        rr(140,1780,800,26,13); col('#2E4A50',ac); c.fill()
        if u>0: rr(140,1780,max(26,800*u),26,13); col(MAG if v>=343 else LIME,ac); c.fill()
        text('SPACE',940,1850,30,WH,ac*.8,align=1,w='Inter Bold')
def audio(p):
    M=Mix(TEND); rng=np.random.default_rng(21)
    root=164.81  # Mi dórico
    sc=[0,2,3,5,7,9,10]
    def zap(f,d=.09):
        tt=np.arange(int(d*SR))/SR; fr=f*np.exp(-tt*25)+f*.3
        return (np.sin(2*math.pi*np.cumsum(fr)/SR)*.7+rng.standard_normal(len(tt))*.25)*np.exp(-tt*45)
    def pluck(f,d=.35):
        tt=np.arange(int(d*SR))/SR; x=np.sign(np.sin(2*math.pi*f*tt))*.5+np.sin(2*math.pi*f*2*tt)*.3
        return np.convolve(x,np.ones(8)/8,'same')*np.exp(-tt*9)
    # zaps por imán: frecuencia de disparo sube con la velocidad (limitada)
    tt=1.0
    while tt<TZ:
        v=v_of(max(1,n_at(tt))); M.add(zap(500+300*math.log10(1+v)),tt,.22,pan=rng.uniform(-.3,.3))
        tt+=max(.045,.4/(1+math.log10(1+v)*1.4))
    # bajo saw que sube con la velocidad
    T=np.arange(int(TZ*SR))/SR; ts=T[::441]
    lv=np.array([math.log10(1+v_of(n_at(x))) for x in ts]); lv=np.interp(T,ts,lv)
    f=55*2**(lv/4.05*2)
    ph=2*math.pi*np.cumsum(f)/SR; saw=(ph/(2*math.pi))%1*2-1
    bass=np.tanh(1.5*np.convolve(saw,np.ones(40)/40,'same'))*.18*np.clip((T-1)/.5,0,1)
    M.add(bass,0,1)
    # arpegio a 150 ppm en Mi dórico (silencio en la pregunta)
    st=60/150/2; k=0; tt=1.0
    pat=[0,2,4,6,4,2,7,4]
    while tt<TZ:
        if not (TQ<tt<S[4][2]):
            d=sc[pat[k%8]%7]+12*(pat[k%8]//7); ch=(k//16)%4; d+= [0,3,5,-2][ch]
            M.add(pluck(root*2*2**(d/12)),tt,.18,pan=.4*math.sin(k))
        k+=1; tt+=st
    # hitos: campanazo
    def bell(f,d=2.5):
        tt=np.arange(int(d*SR))/SR; return np.sin(2*math.pi*f*tt+2*np.exp(-tt*3)*np.sin(2*math.pi*f*1.41*tt))*np.exp(-tt*2)
    for i,s in enumerate(S): 
        for j,d in enumerate([0,7,12]): M.add(bell(root*2*2**((d+sc[i%7])/12)),s[3]+.05*j,.3)
    # boom sónico
    tb=np.arange(int(1.2*SR))/SR; boom=np.convolve(rng.standard_normal(len(tb)),np.ones(120)/120,'same')*np.exp(-tb*4)*6+np.sin(2*math.pi*45*tb)*np.exp(-tb*5)
    M.add(boom,S[2][3],.7)
    # cuenta atrás
    for k in range(3):
        tk=np.arange(int(.15*SR))/SR; M.add(np.sin(2*math.pi*(880+0*k)*tk)*np.exp(-tk*30),TQ+2.1+k*.6,.5)
    # despegue final: riser + whoosh + acorde
    n=int(4*SR); tw=np.arange(n)/SR; w=np.convolve(rng.standard_normal(n),np.ones(50)/50,'same')*np.sin(np.linspace(0,math.pi,n))*3
    M.add(w,TZ+.4,.5)
    for j,d in enumerate([0,7,10,14,19,24]): M.add(bell(root*2**(d/12),4),S[4][3]+.08*j,.35)
    M.save(p)
main(frame,audio,TEND)
