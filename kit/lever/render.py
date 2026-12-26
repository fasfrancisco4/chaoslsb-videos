"""¿Qué largo debe tener una palanca para que 1 kg levante…? perro → coche → ballena → barco → Luna → Tierra. Uso: render.py keys DIR t… | mp4 SALIDA"""
import sys,os; D_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[D_,os.path.join(D_,'../common')]
from short import *
TEND=24.5
INK,CREAM,GOLD,ROSE='#1E1433','#FFF6E6','#FFC23D','#FF5C8A'
FX,FY=360,1180  # fulcro
# nombre, masa, longitud (texto), comparación, t0, t1(fin cuenta), log10(L m)
S=[('A DOG','20 kg','20 m','≈ 2 BUSES',0.0,2.4,1.30),
   ('A CAR','1.5 tonnes','1.5 km','≈ 15 FOOTBALL FIELDS',3.4,5.6,3.18),
   ('A BLUE WHALE','150 tonnes','150 km','HIGHER THAN SPACE BEGINS',6.6,8.8,5.18),
   ('A CRUISE SHIP','100,000 tonnes','100,000 km','¼ OF THE WAY TO THE MOON',9.8,12.0,8.0),
   ('THE EARTH','6 × 10²⁴ kg','634 MILLION LIGHT-YEARS','',17.2,19.2,24.78)]
TQ=13.0
SKY=[('#8FD3FF','#FFE9C7'),('#FF9F7A','#FFD6A0'),('#3B2C7A','#C26AA8'),('#140F3A','#4B2A7A'),('#05030F','#1A0F36')]
def scene(t): return next(i for i in range(len(S)-1,-1,-1) if t>=S[i][4])
def u_of(s,t): return cl((t-s[4])/(s[5]-s[4]))
def angle(t):
    i=scene(t); s=S[i]
    if i==4 and t<S[4][4]+.01: pass
    u=u_of(s,t); a0=-.20 if t-s[4]>.35 or i==0 else lerp(.16,-.20,ss((t-s[4])/.35))
    if u<=0: return a0
    if u<1: return lerp(a0,-.02,ss(u))
    return lerp(-.02,.16,back((t-s[5])/.5))
def lenfmt(i,u):
    lg=S[i][6]; L=10**(lerp(0,lg,u))
    if u>=1: return S[i][2]
    ly=9.461e15
    if L<1000: return f'{L:,.0f} m'
    if L<1e9: return f'{L/1000:,.0f} km'
    if L<ly: return f'{L/1e12:,.0f} BILLION km'
    return f'{L/ly/1e6:,.1f} MILLION LY' if L/ly>=1e6 else f'{L/ly:,.0f} LY'
def stars(t,a):
    rng=np.random.default_rng(5)
    for k in range(140):
        x,y=rng.uniform(0,W),rng.uniform(0,1500); r=rng.uniform(1,3.2)
        circ(x,y,r,'#FFFFFF',a*(.5+.5*math.sin(t*2+k)))
def galaxy(x,y,s,a,rot):
    if a<=0: return
    c.save(); c.translate(x,y); c.rotate(rot); c.scale(1,.45)
    g=cairo.RadialGradient(0,0,0,0,0,s); g.add_color_stop_rgba(0,1,.95,.85,a); g.add_color_stop_rgba(.3,.85,.6,1,a*.5); g.add_color_stop_rgba(1,.5,.3,.9,0)
    c.arc(0,0,s,0,7); c.set_source(g); c.fill(); c.restore()
def bg(t):
    i=scene(t); j=min(i+1,4)
    # el cielo cambia mientras crece la palanca
    s=S[i]; u=ss(cl((t-s[5]-.4)/1.0)) if i<4 else 0
    if i==3 and t>TQ: u=0
    top=[lerp(a,b,u) for a,b in zip(hx(SKY[i][0])[:3],hx(SKY[j][0])[:3])]
    bot=[lerp(a,b,u) for a,b in zip(hx(SKY[i][1])[:3],hx(SKY[j][1])[:3])]
    if i==3 and t>=TQ:
        top=hx(SKY[3][0])[:3]; bot=hx(SKY[3][1])[:3]
    if i==4:
        v=ss((t-S[4][4])/1.5); top=[lerp(a,b,v) for a,b in zip(hx(SKY[3][0])[:3],hx(SKY[4][0])[:3])]; bot=[lerp(a,b,v) for a,b in zip(hx(SKY[3][1])[:3],hx(SKY[4][1])[:3])]
    g=cairo.LinearGradient(0,0,0,H); g.add_color_stop_rgb(0,*top); g.add_color_stop_rgb(1,*bot); c.set_source(g); c.paint()
    sa=cl((i-1.5+u)/1.2) if i<4 else 1
    if sa>0: stars(t,sa)
    if i>=3:
        ga=ss((t-S[4][4])/1.5) if i==4 else 0
        for k,(x,y,s_) in enumerate([(820,420,110),(220,620,70),(700,900,60),(950,1000,45),(160,330,50)]):
            galaxy(x,y,s_,ga*.9,k*.7+t*.03)
    # suelo solo en las primeras escenas
    ga=1-cl((i-1+u)/1.0) if i<3 else 0
    if ga>0:
        c.rectangle(0,1480,W,H-1480); col('#6BC48A',ga); c.fill()
# ---------- objetos (base en (0,0), hacia arriba) ----------
def dog():
    col('#C9844E'); rr(-110,-150,200,95,45); c.fill()
    for lx in (-90,-40,30,70): rr(lx,-70,26,70,12); col('#B06F3E'); c.fill()
    circ(110,-175,62,'#C9844E'); c.new_path(); c.move_to(70,-230); c.line_to(60,-160); c.line_to(100,-200); c.close_path(); col('#8A5530'); c.fill()
    circ(130,-185,9,INK); circ(170,-165,13,INK)
    c.set_line_width(18); c.set_line_cap(1); col('#C9844E'); c.move_to(-105,-120); c.curve_to(-150,-150,-160,-200,-140,-230); c.stroke()
def car():
    c.new_path(); c.move_to(-210,-40); c.line_to(-210,-110); c.line_to(-120,-125); c.line_to(-60,-195); c.line_to(80,-195); c.line_to(145,-120); c.line_to(210,-105); c.line_to(210,-40); c.close_path(); col('#3FA9F5'); c.fill()
    c.new_path(); c.move_to(-50,-180); c.line_to(5,-180); c.line_to(5,-125); c.line_to(-100,-125); c.close_path(); col('#DDF4FF'); c.fill()
    c.new_path(); c.move_to(20,-180); c.line_to(72,-180); c.line_to(122,-125); c.line_to(20,-125); c.close_path(); col('#DDF4FF'); c.fill()
    for wx in (-125,125): circ(wx,-40,42,'#23243A'); circ(wx,-40,17,'#C9CCE0')
def whale():
    c.new_path(); c.move_to(-230,-90); c.curve_to(-200,-230,120,-250,200,-120); c.curve_to(220,-80,200,-20,140,-10); c.line_to(-150,-10); c.curve_to(-200,-20,-230,-50,-230,-90); c.close_path(); col('#4C6FB8'); c.fill()
    c.new_path(); c.move_to(-150,-12); c.curve_to(-60,-50,60,-50,140,-12); c.close_path(); col('#B9CCF2'); c.fill()
    c.new_path(); c.move_to(-225,-100); c.line_to(-300,-170); c.line_to(-280,-90); c.line_to(-300,-20); c.close_path(); col('#4C6FB8'); c.fill()
    circ(130,-110,10,INK)
    c.set_line_width(8); col('#BFE6FF'); c.set_line_cap(1)
    for dx in (-20,0,20): c.move_to(60,-225); c.line_to(60+dx*1.6,-275); c.stroke()
def ship():
    c.new_path(); c.move_to(-250,-110); c.line_to(250,-110); c.line_to(200,0); c.line_to(-220,0); c.close_path(); col('#F4F4F8'); c.fill()
    c.rectangle(-230,-35,450,35); col('#2C3E7A'); c.fill()
    for k,y in enumerate((-170,-225)):
        c.rectangle(-190+k*25,y,360-k*60,60); col('#FFFFFF'); c.fill()
        for wx in range(-175+k*25,160-k*35,28): c.rectangle(wx,y+22,14,14); col('#5EC8FF'); c.fill()
    for k in (0,1): rr(40+k*75,-300,48,80,8); col(ROSE); c.fill()
def earth(t):
    R=170; circ(0,-R,R,'#2F7FE0')
    c.save(); c.new_path(); c.arc(0,-R,R,0,7); c.clip()
    for (x,y,r) in [(-60,-250,60),(-20,-200,55),(70,-120,70),(-90,-90,40),(40,-280,35)]:
        circ(x+((t*20)%60)-30,y,r,'#5BC27A')
    g=cairo.RadialGradient(-60,-240,20,0,-R,R); g.add_color_stop_rgba(0,1,1,1,.25); g.add_color_stop_rgba(1,0,0,.2,.35); c.set_source(g); c.paint()
    c.restore()
    c.new_path(); c.arc(0,-R,R+6,0,7); col('#9FD8FF',.5); c.set_line_width(8); c.stroke()
OBJ=[dog,car,whale,ship,None]
def draw_obj(i,t):
    if i==4: earth(t)
    else: OBJ[i]()
def lever(t):
    a=angle(t); i=scene(t)
    c.save(); c.translate(FX,FY)
    # fulcro
    c.new_path(); c.move_to(0,-4); c.line_to(-70,120); c.line_to(70,120); c.close_path(); col('#7A5A3A'); c.fill()
    c.rotate(a)  # a>0: lado izquierdo arriba
    # barra
    rr(-260,-20,920,40,14); col('#E8C07A'); c.fill(); c.rectangle(-260,-20,920,8); col('#FFE2A8'); c.fill()
    # corte «//»
    c.save(); c.translate(470,0)
    c.rectangle(-28,-34,56,68); 
    c.restore()
    c.new_path(); c.move_to(340,-30); c.line_to(370,30); c.line_to(400,30); c.line_to(370,-30); c.close_path(); col(SKYC(t)); c.fill()
    line([(340,-30),(370,30)],INK,5); line([(370,-30),(400,30)],INK,5)
    # objeto a la izquierda (sin girar, apoyado)
    c.save(); c.translate(-170,-20); c.rotate(-a)
    sw=1-ss((t-S[i][4])/.3) if i>0 else 0
    if t<S[i][4]+.3 and i>0:
        c.save(); c.translate(-700*ss((t-S[i][4])/.3),-300*ss((t-S[i][4])/.3)); c.scale(.8,.8); draw_obj(i-1,t); c.restore()
    e=1-back((t-S[i][4])/.45) if i>0 else 0
    c.translate(0,-900*e); c.scale(.8,.8); draw_obj(i,t)
    c.restore()
    # pesa de 1 kg a la derecha
    c.save(); c.translate(590,-20); c.rotate(-a)
    rr(-55,-100,110,100,14); col('#3A2F5C'); c.fill_preserve(); col(GOLD); c.set_line_width(4); c.stroke(); rr(-20,-125,40,35,10); c.set_line_width(10); col('#3A2F5C'); c.stroke()
    text('1 kg',0,-38,40,GOLD)
    c.restore()
    c.restore()
def SKYC(t):
    i=scene(t); return SKY[i][1] if i<4 else '#1A0F36'
def frame(t):
    bg(t); i=scene(t); s=S[i]; u=u_of(s,t)
    # rótulo de longitud sobre la barra
    lever(t)
    dark=i>=2 or (i==1 and t>s[5]+.6)
    tc=CREAM if dark else INK; oc=INK if dark else CREAM
    # cabecera
    a0=cl(t/.2+.5)*(1-ss((t-2.9)/.3))
    text('1 kg VS '+S[0][0],540,170,78,tc,a0,out=oc,ow=12)
    text('how long must the lever be?',540,250,48,tc,a0,w='Inter Bold')
    if 0<i<4 or (i==4 and t>=S[4][4]):
        ah=ss((t-s[4])/.3)*(1-ss((t-TQ+.3)/.3) if i==3 else 1)
        text(('1 kg VS ' if i<4 else 'LIFT ')+s[0],540,170,82 if i<4 else 110,tc if i<4 else GOLD,ah,out=oc,ow=12,scale=back((t-s[4])/.4))
        text(s[1],540,250,44,tc,ah,w='Inter Bold')
    # resultado de cada escena
    if i<4 and t>s[5]:
        ar=ss((t-s[5])/.25)*(1-ss((t-(S[i+1][4] if i<3 else TQ)+.3)/.3))
        text('IT LIFTS!',540,420,96,GOLD,ar,out=oc,ow=14,scale=back((t-s[5])/.35))
        text(s[3],540,520,56,tc,ar,out=oc,ow=10)
    # contador abajo
    show=t<TQ or t>=S[4][4]
    if show:
        ac=1-ss((t-22.3)/.4) if i==4 else 1
        text('LEVER LENGTH',540,1640,40,tc,ac,w='Inter Bold')
        val=lenfmt(i,u) if (t>=s[4]) else ''
        text(val,540,1760,100 if i<4 else 84,GOLD if u>=1 else tc,ac,out=oc,ow=14,maxw=1000,scale=1+.15*cl(1-(t-s[5])/.3)*(t>s[5]))
    # pregunta
    aq=ss((t-TQ)/.35)*(1-ss((t-S[4][4]+.3)/.3))
    if aq>0:
        text('HOW LONG A LEVER',540,170,92,CREAM,aq,out=INK,ow=14,scale=back((t-TQ)/.4))
        text('TO LIFT THE EARTH?',540,280,92,GOLD,aq,out=INK,ow=14,scale=back((t-TQ-.15)/.4))
        for k,o in enumerate(['TO THE SUN?','ACROSS THE GALAXY?','PAST 1,000 GALAXIES?']):
            ao=aq*cl((t-TQ-.7-.4*k)/.25)
            if ao>0:
                y=1560+k*120; rr(140,y,800,96,48); col(CREAM,.95*ao); c.fill_preserve(); col(INK,ao); c.set_line_width(5); c.stroke()
                text(o,540,y+66,50,INK,ao,maxw=740)
        for k in range(3):
            tk=TQ+2.4+k*.6; ak=cl((t-tk)/.1)*(1-cl((t-tk-.5)/.1))
            if ak>0: text(str(3-k),540,700,190,GOLD,ak,out=INK,ow=16,scale=back((t-tk)/.3))
    # final
    tf=S[4][5]+.15; af=ss((t-tf)/.4)
    if af>0:
        text('PAST 1,000s OF GALAXIES',540,440,70,CREAM,af,out=INK,ow=12,scale=back((t-tf)/.45))
        a2=ss((t-tf-1.3)/.4)
        text('to lift it 1 cm, you walk 6 MILLION light-years',540,1880,42,CREAM,a2,w='Inter Bold')
    fo=ss((t-(TEND-1.0))/1.0)
    if fo>0: c.set_source_rgba(0,0,0,fo); c.paint()
def audio(p):
    M=Mix(TEND); rng=np.random.default_rng(11)
    root=185.0  # F#
    scale=[0,2,3,5,7,8,11]  # menor armónica
    def kal(f,d=1.0):
        tt=np.arange(int(d*SR))/SR
        return (np.sin(2*math.pi*f*tt)+.35*np.sin(2*math.pi*f*5.4*tt)*np.exp(-tt*25))*np.exp(-tt*5)*np.clip(tt*800,0,1)
    def creak(d=.35):
        n=int(d*SR); tt=np.arange(n)/SR; fr=90+40*np.sin(tt*25)
        x=np.sign(np.sin(2*math.pi*np.cumsum(fr)/SR))*rng.uniform(.5,1,n); return np.convolve(x,np.ones(30)/30,'same')*np.sin(np.linspace(0,math.pi,n))
    def thunk():
        tt=np.arange(int(.6*SR))/SR; return np.sin(2*math.pi*(70*np.exp(-tt*3))*tt)*np.exp(-tt*7)
    for i,s in enumerate(S):
        # trinquete: clics que suben mientras crece la palanca
        tt=s[4]+.15; k=0
        while tt<s[5]:
            u=(tt-s[4])/(s[5]-s[4]); tk=np.arange(int(.03*SR))/SR
            M.add(np.sin(2*math.pi*(1800+1600*u)*tk)*np.exp(-tk*200),tt,.25,pan=.5); tt+=max(.05,.16-.11*u); k+=1
        M.add(creak(),s[5]-.1,.35)
        M.add(thunk(),s[5]+.1,.9)
        # arpegio de kalimba al levantar
        for j,d in enumerate([0,3,7,12,15] if i<4 else [0,3,7,11,12,15,19,24]):
            M.add(kal(root*2**((d+i*2)/12)*(1 if i<4 else .5)),s[5]+.12+.09*j,.4,pan=(j%3-1)*.4)
    # pulso a 100 ppm con bajo en F# menor armónica
    beat=60/100; tt=np.arange(int(.25*SR))/SR; kick=np.sin(2*math.pi*55*np.exp(-tt*8)*tt)*np.exp(-tt*12)
    bass=[0,0,8,7]
    for b in range(int(TEND/beat)):
        tb=b*beat
        if TQ<=tb<S[4][4]: 
            if b%2==0: M.add(kick,tb,.35)
            continue
        M.add(kick,tb,.5)
        if b%2==0:
            tl=np.arange(int(beat*2*SR))/SR; f=root/4*2**(bass[(b//2)%4]/12)
            M.add(np.tanh(2*np.sin(2*math.pi*f*tl))*np.exp(-tl*1.5)*.6,tb,.35)
    # cuenta atrás
    for k in range(3):
        tk=np.arange(int(.2*SR))/SR; M.add(np.sin(2*math.pi*(660+110*k)*tk)*np.exp(-tk*25),TQ+2.4+k*.6,.6)
    # dron que crece en la pregunta y en la Tierra
    tt=np.arange(int((TEND-TQ)*SR))/SR
    dr=(np.sin(2*math.pi*root/2*tt)+.5*np.sin(2*math.pi*root/2*1.5*tt*(1+.002*np.sin(tt))))*np.clip(tt/4,0,1)*.12
    M.add(dr,TQ,1)
    # acorde final
    for j,d in enumerate([0,7,12,15,19,24]):
        tl=np.arange(int(4*SR))/SR; f=root/2*2**(d/12)
        M.add(np.sin(2*math.pi*f*tl+1.5*np.exp(-tl*2)*np.sin(2*math.pi*f*2*tl))*np.exp(-tl*.9),S[4][5]+.15+.06*j,.4)
    M.save(p)
main(frame,audio,TEND)
