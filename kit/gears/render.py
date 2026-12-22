"""Tren de engranajes 10:1: ¿cuántos hasta que el último tarde más que la edad del universo? Uso: render.py keys DIR t… | mp4 SALIDA"""
import sys,os; D_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[D_,os.path.join(D_,'../common')]
from short import *
TEND=25.0
BG0,BG1,GOLD,COP,CREAM,CYAN,RED='#06141F','#0E2B3C','#E9B949','#D9774A','#FFF4DC','#5CE1E6','#FF5A6A'
NG=19; R,r=150,15; DY=113; XS=(480,600)
CEN=[(XS[k%2],470+k*DY) for k in range(NG)]
def gear_pts(N,rad,dep):
    P=[]
    for i in range(N):
        a=2*math.pi*i/N; s=2*math.pi/N
        for f,rr_ in ((-.5,rad-dep),(-.22,rad+dep*.75),(.22,rad+dep*.75),(.5,rad-dep)):
            P.append((a+f*s*.5*2*.5*2,rr_))
    return P
BIG=gear_pts(60,R,8); PIN=gear_pts(6,r,7)
# instante de aparición de cada engranaje (se aceleran)
TA=[0.0]
for k in range(1,NG): TA.append(TA[-1]+(1.25 if k<4 else .95 if k<10 else .75))
TA=[t+3.6 if k>0 else 0 for k,t in enumerate(TA)]
TZ=TA[-1]+1.2   # zoom out final
def ang(k,t):
    if k==0: return 2*math.pi*t
    p=CEN[k-1]; g=CEN[k]; th=math.atan2(g[1]-p[1],g[0]-p[0])
    ap=ang(k-1,t)
    return th+math.pi+math.pi/60-(ap-th)/10
def fmt(k):
    s=10.0**k  # segundos por vuelta del engranaje k (0-index)
    if s<60: return f'{s:.0f} s'
    if s<3600: return f'{s/60:.1f} min'
    if s<86400*2: return f'{s/3600:.1f} h'
    if s<86400*365*2: return f'{s/86400:.1f} days'
    y=s/(86400*365.25)
    if y<1e6: return f'{y:,.0f} years'
    if y<1e9: return f'{y/1e6:,.0f} million yrs'
    return f'{y/1e9:,.1f} billion yrs'
NOTE={9:'≈ A HUMAN LIFETIME',13:'≈ ALL OF HUMAN HISTORY',16:'DINOSAURS? NOT EVEN CLOSE',17:'ALMOST…'}
def draw_gear(cx,cy,a,P,col1,col2,spokes,al=1):
    c.save(); c.translate(cx,cy); c.rotate(a); c.new_path()
    for ph,rad in P: c.line_to(rad*math.cos(ph),rad*math.sin(ph))
    c.close_path()
    if spokes:
        Rin=P[0][1]-22; c.new_sub_path(); c.arc_negative(0,0,Rin,0,-2*math.pi); c.close_path()
    g=cairo.RadialGradient(-60,-60,10,0,0,P[0][1]*1.3); g.add_color_stop_rgba(0,*hx(col1,al)); g.add_color_stop_rgba(1,*hx(col2,al))
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(0,0,0,.35*al); c.set_line_width(2); c.stroke()
    if spokes:
        Rin=P[0][1]-22
        for i in range(5):
            c.save(); c.rotate(2*math.pi*i/5); c.rectangle(0,-11,Rin,22); c.restore()
        c.set_source(g); c.fill()
        c.new_path(); c.arc(0,0,30,0,7); c.set_source(g); c.fill()
    c.restore()
def cam(t):
    k=0
    for i in range(NG):
        if t>=TA[i]: k=i
    # sigue al último engranaje
    u=ss((t-TA[k])/.6) if k>0 else 0
    yk=lerp(CEN[max(k-1,0)][1],CEN[k][1],u)
    y=max(870,yk-60); s=1.0
    z=ss((t-TZ)/2.2); yall=(CEN[0][1]+CEN[-1][1])/2; sall=1180/(CEN[-1][1]-CEN[0][1]+440)
    return lerp(y,yall,z)+z*40/sall,lerp(s,sall,z)
def nshown(t): return sum(1 for x in TA if t>=x)
def frame(t):
    g=cairo.LinearGradient(0,0,0,H); g.add_color_stop_rgb(0,*hx(BG1)[:3]); g.add_color_stop_rgb(1,*hx(BG0)[:3]); c.set_source(g); c.paint()
    cy,s=cam(t)
    c.save(); c.translate(540,1000); c.scale(s,s); c.translate(-540,-cy)
    # rejilla tipo plano
    c.set_line_width(1/s); c.set_source_rgba(*hx(CYAN,.07))
    y0=int((cy-1100/s)//80*80)
    for y in range(y0,int(cy+1100/s),80): c.move_to(-600,y); c.line_to(1700,y)
    for x in range(-600,1700,80): c.move_to(x,cy-1100/s); c.line_to(x,cy+1100/s)
    c.stroke()
    n=nshown(t)
    for k in range(n):
        pop=back((t-TA[k])/.35) if k>0 else 1
        cx,cy_=CEN[k]
        c.save(); c.translate(cx,cy_); c.scale(pop,pop); c.translate(-cx,-cy_)
        last=(k==NG-1)
        draw_gear(cx,cy_,ang(k,t),BIG,'#FFE7A3' if k%2==0 else '#F6B08A',GOLD if k%2==0 else COP,True)
        c.restore()
        if k>0: draw_gear(*CEN[k-1],ang(k-1,t),PIN,'#FFF1C9','#B9852E',False); circ(*CEN[k-1],7,'#3A2A10')
        if k==0:
            circ(cx,cy_,30,'#2A3B48'); 
    # etiquetas
    for k in range(n):
        cx,cy_=CEN[k]; a=cl((t-TA[k]-.15)/.3)*(1-ss((t-TZ)/.8))
        side=1 if cx<540 else -1
        lx=cx+side*(R+30)*.0+(250 if side>0 else -250)
        txt=fmt(k)
        cl_=RED if k==NG-1 else CREAM
        text(txt,cx-side*(R+28), cy_+14, 46,cl_,a,align=1 if side>0 else 0,maxw=280,out='#06141F',ow=10)
    c.restore()
    gb=cairo.LinearGradient(0,0,0,430); gb.add_color_stop_rgba(0,*hx(BG0,.95)); gb.add_color_stop_rgba(.75,*hx(BG0,.8)); gb.add_color_stop_rgba(1,*hx(BG0,0)); c.set_source(gb); c.rectangle(0,0,W,430); c.fill()
    gb=cairo.LinearGradient(0,1560,0,H); gb.add_color_stop_rgba(0,*hx(BG0,0)); gb.add_color_stop_rgba(.3,*hx(BG0,.85)); gb.add_color_stop_rgba(1,*hx(BG0,.95)); c.set_source(gb); c.rectangle(0,1560,W,H-1560); c.fill()
    # HUD superior
    a0=1-ss((t-2.9)/.4)
    text('1 TURN PER SECOND',540,170,74,CREAM,a0*cl(t/.3+1),out=BG0,ow=12)
    text('each gear turns 10× slower',540,240,46,CYAN,a0*cl((t-.6)/.3),w='Inter Bold')
    aq=ss((t-3.0)/.4)*(1-ss((t-(TA[-1]+.1))/.4))
    text('HOW MANY GEARS',540,150,82,CREAM,aq,out=BG0,ow=12,scale=back((t-3.0)/.45))
    text('TO OUTLAST THE UNIVERSE?',540,240,66,GOLD,aq,out=BG0,ow=12,scale=back((t-3.15)/.45))
    for i,o in enumerate(['100?','1,000?','1 MILLION?']):
        ao=aq*cl((t-3.8-.25*i)/.25)*(1-ss((t-9)/.6))
        if ao>0:
            x=220+320*i; rr(x-140,300,280,90,45); col('#0B2433',.85*ao); c.fill_preserve(); col(CYAN,ao); c.set_line_width(4); c.stroke()
            text(o,x,362,46,CREAM,ao,maxw=240)
    # NOTA (comparaciones)
    for k,nt in NOTE.items():
        an=cl((t-TA[k]-.1)/.2)*(1-cl((t-TA[k]-.9)/.2)) if k<NG else 0
        if an>0: text(nt,540,1500,56,CYAN,an,out=BG0,ow=12,scale=back((t-TA[k]-.1)/.3))
    # barra del universo (log)
    n=nshown(t); k=n-1
    if t<TZ+1:
        ab=1-ss((t-TZ)/.6)
        L=math.log10(4.35e17)
        f=lerp(k-1 if k>0 else 0,k,ss((t-TA[k])/.4))/L if k>0 else 0
        x0,x1,y=90,990,1690
        rr(x0,y,x1-x0,46,23); col('#0B2433',.9*ab); c.fill_preserve(); col(CREAM,.6*ab); c.set_line_width(3); c.stroke()
        fw=(x1-x0-8)*min(f,1.08)
        over=f>1
        if fw>20: rr(x0+4,y+4,min(fw,x1-x0-8),38,19); col(RED if over else GOLD,ab*(1 if not over else .6+.4*math.sin(t*20))); c.fill()
        text('AGE OF THE UNIVERSE  13.8 billion yrs',x1,y-20,32,CREAM,ab*.85,align=1,w='Inter Bold')
        text(f'GEAR {n}',x0,y+110,64,CREAM,ab,align=0,out=BG0,ow=10)
        text(f'1 turn = {fmt(k)}',x1,y+110,52,RED if k==NG-1 else GOLD,ab,align=1,w='Inter Black',maxw=560)
    # final
    tf=TZ+.6
    af=ss((t-tf)/.4)
    if af>0:
        text('ONLY 19 GEARS',540,190,104,GOLD,af,out=BG0,ow=14,scale=back((t-tf)/.5))
        a2=ss((t-tf-1.1)/.4)
        text('the last one couldn\'t finish',540,1720,54,CREAM,a2,w='Inter Bold',out=BG0,ow=10)
        text('ONE TURN SINCE THE BIG BANG',540,1800,62,RED,a2,out=BG0,ow=12)
    fo=ss((t-(TEND-1.0))/1.0)
    if fo>0: c.set_source_rgba(0,0,0,fo); c.paint()
SR_=SR
def tone(f,d,dec=4,parts=((1,1),(2.76,.5),(5.4,.25),(8.9,.12))):
    tt=np.arange(int(d*SR))/SR; x=sum(a*np.sin(2*math.pi*f*m*tt)*np.exp(-tt*dec*m**.5) for m,a in parts); return x
def audio(p):
    M=Mix(TEND); rng=np.random.default_rng(7)
    # tic-tac del piñón 1 (8 dientes/s), cada vez más fino al alejarse
    clk=np.diff(np.r_[0,rng.standard_normal(int(.012*SR))])*np.exp(-np.arange(int(.012*SR))/90)
    i=0
    while i/8<TZ+3:
        t=i/8; M.add(clk*(.5 if i%2 else .35),t,.5*(1-cl((t-TZ)/3)*.7),pan=.3 if i%2 else -.3); i+=1
    # escala D dórica descendente, un «clonc» metálico por engranaje
    sc=[0,2,3,5,7,9,10]; base=587.33
    for k in range(1,NG):
        st=-(k*1); o,dg=divmod(st,7); f=base*2**((12*o+sc[dg])/12)
        M.add(tone(f,1.6,dec=3),TA[k],.55,pan=-.4 if k%2 else .4)
        M.add(tone(f/2,1.2,dec=6,parts=((1,1),(3.01,.3))),TA[k],.35)
    # pregunta: dos golpes suaves
    for i,tt in enumerate([3.0,3.15]): M.add(tone(880*(1.5 if i else 1),.8,dec=5),tt,.35)
    # dron grave que sube de tensión
    tt=np.arange(int(TEND*SR))/SR; dr=np.sin(2*math.pi*73.4*tt)+.5*np.sin(2*math.pi*110*tt+.3*np.sin(tt))
    env=np.clip(tt/2,0,1)*(.12+.18*np.clip((tt-3)/(TZ-3),0,1))*np.clip((TEND-.5-tt)/2,0,1)
    M.add(dr*env,0,1)
    # campana final grave + acorde
    for f,g in ((73.4,1),(146.8,.6),(220,.4),(293.7,.35),(349.2,.25)):
        M.add(tone(f,6,dec=.6),TZ+.6,.6*g)
    M.add(tone(1174.7,3,dec=1.5),TZ+1.7,.25)
    M.save(p)
main(frame,audio,TEND)
