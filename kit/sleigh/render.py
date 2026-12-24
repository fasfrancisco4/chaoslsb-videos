"""¿A qué velocidad tendría que volar un trineo para visitar todas las casas en una noche? Uso: render.py keys DIR t… | mp4 SALIDA
Supuestos: ~800 millones de hogares, ~0,5 km entre casas → ruta ≈ 400 millones de km; 32 h de noche con los husos horarios."""
import sys,os; D_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[D_,os.path.join(D_,'../common')]
from short import *
TEND=24.0
BG1,BG2,RED,GOLD,CREAM,TEAL='#06202B','#0E4A55','#E8384F','#FFC94D','#FFF6E6','#3FD1C0'
ROUTE=4e8
MS=[(0.6,'A CAR',100),(3.6,'A JET',900),(6.6,'10× SOUND',12350),(9.6,'A ROCKET',28000)]
TQ=12.6; TR=16.8; VF=1.25e7
def speed(t):
    if t<TR:
        v=MS[0][2]
        for tm,_,vv in MS:
            if t>=tm-.4: v0=v; v=vv; u=ss((t-tm+.4)/.6); vcur=math.exp(lerp(math.log(v0),math.log(vv),u))
        return vcur if t>=MS[0][0]-.4 else 100
    u=ss((t-TR)/2.0); return math.exp(lerp(math.log(28000),math.log(VF),u))
def fmt_time(h):
    if h>24*365*1.5: return f'{h/24/365:,.0f} YEARS' if h/24/365>=10 else f'{h/24/365:.1f} YEARS'
    if h>48: return f'{h/24:,.0f} DAYS'
    return f'{h:,.0f} HOURS'
# posición acumulada del paisaje (px) — integra velocidad visual (log)
TT=np.arange(0,TEND+.1,1/FPS)
VIS=np.array([180+260*math.log10(speed(x)/100) for x in TT]); POS=np.cumsum(VIS)/FPS
def pos(t): return float(np.interp(t,TT,POS))
def house(x,y,w,h,roof,lit):
    c.rectangle(x,y-h,w,h); col('#123744'); c.fill()
    c.new_path(); c.move_to(x-8,y-h); c.line_to(x+w/2,y-h-w*.45); c.line_to(x+w+8,y-h); c.close_path(); col(roof); c.fill()
    c.new_path(); c.move_to(x-8,y-h); c.line_to(x+w/2,y-h-w*.45); c.line_to(x+w+8,y-h); col(CREAM,.9); c.set_line_width(6); c.stroke()
    c.rectangle(x+w*.6,y-h-w*.42,w*.14,w*.3); col('#0E2F3A'); c.fill()
    for wx in (x+w*.15,x+w*.58): c.rectangle(wx,y-h*.7,w*.25,h*.28); col(GOLD if lit else '#2A5866'); c.fill()
def sleigh(x,y,t,v):
    bob=8*math.sin(t*3)
    c.save(); c.translate(x,y+bob); c.rotate(-.06)
    # estela
    L=80+120*math.log10(v/100)
    for k in range(6):
        g=cairo.LinearGradient(-L*2.2,0,-30,0); g.add_color_stop_rgba(0,*hx(GOLD)[:3],0); g.add_color_stop_rgba(1,*hx(GOLD)[:3],.5)
        c.rectangle(-L*2.2,-60+k*18,L*2.2-30,5); c.set_source(g); c.fill()
    # cuerpo
    c.new_path(); c.move_to(-120,-70); c.curve_to(-130,0,-90,20,60,20); c.curve_to(110,20,130,-10,120,-50); c.line_to(80,-50); c.curve_to(70,-20,40,-30,30,-70); c.close_path(); col(RED); c.fill()
    c.new_path(); c.move_to(-120,-70); c.line_to(30,-70); col(GOLD); c.set_line_width(8); c.stroke()
    # patín
    c.new_path(); c.move_to(-130,45); c.line_to(100,45); c.curve_to(150,45,160,15,140,0); col(GOLD); c.set_line_width(8); c.set_line_cap(1); c.stroke()
    for sx in (-80,40): c.move_to(sx,20); c.line_to(sx,45); c.stroke()
    # saco de regalos
    c.new_path(); c.arc(-60,-100,58,0,7); col('#7A5BD6'); c.fill()
    for gx,gy,gc in ((-10,-95,TEAL),(-100,-80,GOLD)):
        rr(gx-24,gy-24,48,48,6); col(gc); c.fill(); c.rectangle(gx-4,gy-24,8,48); col(RED); c.fill()
    c.restore()
def frame(t):
    v=speed(t); g=cairo.LinearGradient(0,0,0,H); g.add_color_stop_rgb(0,*hx(BG1)[:3]); g.add_color_stop_rgb(.75,*hx(BG2)[:3]); c.set_source(g); c.paint()
    P=pos(t); rng=np.random.default_rng(4)
    # estrellas con estela según velocidad
    sl=min(400,2+VIS[min(int(t*FPS),len(VIS)-1)]*.02*(1+math.log10(v/100)**2))
    for i in range(110):
        x0=rng.uniform(0,W*3); y=rng.uniform(0,1250); d=rng.uniform(.05,.2)
        x=(x0-P*d)%(W*1.4)-100
        c.move_to(x,y); c.line_to(x+sl*d*5,y); col(CREAM,rng.uniform(.3,.8)); c.set_line_width(2.5); c.set_line_cap(1); c.stroke()
    # luna
    circ(860,640,80,'#FFF1C9',.95); circ(895,618,70,BG1,1)
    # tejados (dos filas paralaje)
    for row,(yb,sp,sc_) in enumerate([(1380,.45,.7),(1520,1.0,1.0)]):
        step=260*sc_; off=(P*sp)%step; k0=int(P*sp//step)
        for j in range(-1,7):
            x=j*step-off; idx=k0+j; r2=np.random.default_rng(abs(int(idx))*7+row+20)
            w=150*sc_*r2.uniform(.8,1.15); h=140*sc_*r2.uniform(.8,1.3)
            lit=(x<360) or row==0
            house(x,yb,w,h,['#B83246','#2F7F7A','#8B5ACF'][idx%3],lit)
            if row==1 and 300<x+w/2<420 and t<TR+3:
                circ(x+w/2,yb-h-w*.5,30,GOLD,.6)
    c.rectangle(0,1520,W,H-1520); col('#E9F4F6'); c.fill()
    # trineo
    sleigh(560,880,t,v)
    # anillos de choque al final
    if t>TR+.8:
        for k in range(4):
            u=((t-TR-.8)*1.2+k*.25)%1
            c.new_path(); c.save(); c.translate(560,880); c.scale(.6,1); c.arc(0,0,60+500*u,0,7); c.restore(); col(CREAM,.5*(1-u)); c.set_line_width(5); c.stroke()
    # textos de inicio
    a0=1-ss((t-3.2)/.3)
    text('ONE NIGHT.',540,170,100,CREAM,a0,out=BG1,ow=14,scale=back(t/.35))
    text('800 MILLION HOMES.',540,275,76,GOLD,a0*ss((t-.3)/.3),out=BG1,ow=12)
    # hitos «too slow»
    for i,(tm,name,vv) in enumerate(MS):
        if i==0: tm2=tm+.4; 
        else: tm2=tm+.4
        a=ss((t-tm2-.3)/.25)*(1-ss((t-tm2-2.4)/.3))
        if i==0: a*=0  # el titular ocupa el arranque
        if a<=0 and i==0:
            a=ss((t-1.0)/.25)*(1-ss((t-3.0)/.2))*0
        if a>0:
            text(f'AS FAST AS {name}?',540,170,74,CREAM,a,out=BG1,ow=12)
            text(f'it would take {fmt_time(ROUTE/vv)}',540,262,60,GOLD,a,w='Inter Bold',out=BG1,ow=10)
            as_=ss((t-tm2-1.1)/.2)*a
            if as_>0:
                c.save(); c.translate(540,500); c.rotate(-.15); s_=back((t-tm2-1.1)/.3)
                c.scale(s_,s_); rr(-260,-70,520,140,20); col(RED,.9*as_); c.fill(); c.restore()
                c.save(); c.translate(540,500); c.rotate(-.15); text('TOO SLOW! ✗'.replace(' ✗',''),0,30,84,CREAM,as_,scale=back((t-tm2-1.1)/.3)); c.restore()
    # pregunta
    aq=ss((t-TQ)/.35)*(1-ss((t-TR+.1)/.3))
    text('HOW FAST FOR',540,165,84,CREAM,aq,out=BG1,ow=12,scale=back((t-TQ)/.4))
    text('EVERY HOME?',540,285,120,RED,aq,out=CREAM,ow=14,scale=back((t-TQ-.15)/.4))
    text('(32 hours of night, all time zones)',540,355,40,CREAM,aq,w='Inter Bold',out=BG1,ow=8)
    for i,o in enumerate(['100× SOUND?','1,000× SOUND?','10,000× SOUND?']):
        ao=aq*cl((t-TQ-.8-.35*i)/.25)
        if ao>0:
            y=440+i*118; rr(260,y,560,96,48); col(CREAM,.94*ao); c.fill_preserve(); col(RED,ao); c.set_line_width(5); c.stroke()
            text('ABC'[i]+'   '+o,540,y+66,46,BG1,ao,maxw=500)
    for k in range(3):
        tk=TQ+2.2+k*.6; ak=cl((t-tk)/.1)*(1-cl((t-tk-.5)/.1))
        if ak>0: text(str(3-k),540,1180,190,GOLD,ak,out=BG1,ow=16,scale=back((t-tk)/.3))
    # revelación
    tf=TR+2.0; af=ss((t-tf)/.35)
    if af>0:
        text('10,000×',540,200,170,RED,af,out=CREAM,ow=16,scale=back((t-tf)/.45))
        text('THE SPEED OF SOUND',540,300,70,CREAM,af,out=BG1,ow=12)
        a2=ss((t-tf-1.0)/.35)
        text('6,900 homes',540,450,84,GOLD,a2,out=BG1,ow=12,scale=back((t-tf-1.0)/.4))
        text('EVERY SECOND',540,535,64,CREAM,a2,out=BG1,ow=10)
        a3=ss((t-tf-1.9)/.35)
        text('(~0.5 km between homes · no air friction counted)',540,1640,34,BG1,a3*(1-ss((t-TEND+1.2)/.4)),w='Inter Bold')
    # panel inferior
    ab=cl(t/.3)*(1-ss((t-(TEND-1.3))/.5))
    rr(70,1680,940,200,40); col(BG1,.88*ab); c.fill()
    text('SPEED',300,1745,36,'#9FC9CF',ab,w='Inter Bold')
    text(f'{v:,.0f} km/h',300,1830,62,CREAM,ab,maxw=400)
    text('TIME NEEDED',780,1745,36,'#9FC9CF',ab,w='Inter Bold')
    hneed=ROUTE/v; ok=hneed<=32.5
    text(fmt_time(hneed)+(' ✓' if ok else ''),780,1830,62,TEAL if ok else GOLD,ab,maxw=400)
    fo=ss((t-(TEND-1.0))/1.0)
    if fo>0: c.set_source_rgba(0,0,0,fo); c.paint()
def audio(p):
    M=Mix(TEND); rng=np.random.default_rng(21); bpm=132; bt=60/bpm
    root=196.0  # Sol mixolidio
    sc=[0,2,4,5,7,9,10]
    def bell(f,d=.9):
        x=np.arange(int(d*SR))/SR; return sum(a*np.sin(2*math.pi*f*m*x)*np.exp(-x*(4+m*1.5)) for m,a in ((1,1),(2.76,.5),(5.4,.3),(8.93,.15)))
    def pizz(f,d=.35):
        x=np.arange(int(d*SR))/SR; return (np.sin(2*math.pi*f*x)+.4*np.sin(4*math.pi*f*x))*np.exp(-x*9)*np.clip(x*300,0,1)
    def jingle():
        n=int(.12*SR); w=rng.standard_normal(n); w=w-np.convolve(w,np.ones(6)/6,'same'); return w*np.exp(-np.arange(n)/SR*35)*.5
    melody=[0,4,7,9,7,4,5,4,2,4,0,-3,0,2,4,2]
    nb=int(TR/bt)
    for b in range(nb):
        tb=b*bt
        if b%2==0:
            d=melody[(b//2)%16]; o=0
            while d<0: d+=7; o-=1
            M.add(bell(root*2*2**((sc[d%7]+12*(d//7)+12*o)/12)),tb,.28,pan=.25)
        bass=[0,0,4,4,3,3,4,6][(b//2)%8]
        if b%2==0: M.add(pizz(root/2*2**(sc[bass]/12)),tb,.45,pan=-.2)
        M.add(jingle(),tb+bt*(.5 if b%2 else 0),.35 if b%2 else .2,pan=.5)
    # whoosh que sube con la velocidad
    n=int(TEND*SR); tt=np.arange(n)/SR
    vs=np.interp(tt,TT,[math.log10(speed(x)/100) for x in TT])/5.1
    w=rng.standard_normal(n); lo=np.convolve(w,np.ones(40)/40,'same')*4; hi=w-np.convolve(w,np.ones(4)/4,'same')
    M.add((lo*(1-vs)+hi*vs)*(.05+.25*vs**1.5),0,1)
    # «stamp» TOO SLOW
    for tm,_,_ in MS:
        x=np.arange(int(.3*SR))/SR; M.add(np.sin(2*math.pi*(90*np.exp(-x*6)+50)*x)*np.exp(-x*10),tm+1.5,.7)
    # cuenta atrás
    for k in range(3):
        M.add(bell(1568-k*200,.4),TQ+2.2+k*.6,.4)
    # boom sónico y acorde final
    for k in range(3):
        x=np.arange(int(1.0*SR))/SR; M.add(np.sin(2*math.pi*(60*np.exp(-x*3)+35)*x)*np.exp(-x*3)+rng.standard_normal(len(x))*np.exp(-x*12)*.3,TR+.8+k*.45,.6)
    for j,d in enumerate([0,7,10,12,16,19,24]): M.add(bell(root*2**(d/12),3.0),TR+2.0+.07*j,.35)
    M.save(p)
main(frame,audio,TEND)
