"""¿Cuántos globos de helio para levantar…? teléfono → sandía → piano → coche → casa. Uso: render.py keys DIR t… | mp4 SALIDA"""
import sys,os; D_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[D_,os.path.join(D_,'../common')]
from short import *
TEND=25.0
NAVY,WHITE='#1B1F4A','#FFFFFF'
BAL=['#FF6B6B','#FFD166','#B49CFF','#5EC8FF','#6EE7B7','#FF9BD2']
GROUND_Y=1560
# escenas: nombre, masa, globos, t0 (entra), tc0 (empieza a contar), tc1 (llega), tl (despega), t1 (sale)
S=[('PHONE','200 g',20,0.0,0.0,1.9,2.1,3.6),
   ('WATERMELON','8 kg',800,3.6,4.0,6.0,6.2,7.6),
   ('PIANO','300 kg',30000,7.6,8.0,10.4,10.6,12.0),
   ('CAR','1.5 tonnes',150000,12.0,12.4,14.6,14.8,16.2),
   ('HOUSE','120 tonnes',12000000,16.2,19.4,21.6,21.8,TEND)]
TQ=16.6
def scene(t): return next(s for s in S[::-1] if t>=s[3])
def count(s,t):
    u=cl((t-s[4])/(s[5]-s[4])); N=s[2]
    return 0 if u<=0 else int(round(N**(ss(u)*.92+u*.08)))  if u<1 else N
def lift(s,t):
    x=max(0,t-s[6])
    return 260*x*x+40*x if s[0]!='HOUSE' else 45*x*x+25*x
def slide(s,t): return (1-back((t-s[3])/.45))*900
# objetos (centrados en x, base en y)
def phone(x,y):
    rr(x-55,y-200,110,200,18); col('#22253F'); c.fill(); rr(x-45,y-188,90,170,8); col('#7FE3FF'); c.fill(); circ(x,y-12,5,'#555A7A')
def melon(x,y):
    c.save(); c.translate(x,y-95); c.scale(1.35,1)
    c.new_path(); c.arc(0,0,95,0,7); col('#2F9E57'); c.fill()
    c.set_line_width(12); col('#9EE07A')
    for k in (-60,-25,10,45,80):
        c.new_path(); c.arc(0,0,95,0,7); c.save(); c.clip(); c.move_to(k,-100); c.curve_to(k-30,-30,k-30,30,k,100); c.stroke(); c.restore()
    c.restore()
def piano(x,y):
    rr(x-170,y-330,340,300,14); col('#222033'); c.fill()
    c.rectangle(x-160,y-160,320,48); col(WHITE); c.fill()
    for i in range(16): c.rectangle(x-160+i*20,y-160,1.5,48); col('#888888'); c.fill()
    for i in range(15):
        if i%7 in (2,6): continue
        c.rectangle(x-160+i*20+13,y-160,12,28); col('#111111'); c.fill()
    c.rectangle(x-150,y-30,20,30); c.rectangle(x+130,y-30,20,30); col('#222033'); c.fill()
def car(x,y):
    c.new_path(); c.move_to(x-230,y-50); c.line_to(x-230,y-120); c.line_to(x-130,y-135); c.line_to(x-70,y-210); c.line_to(x+90,y-210); c.line_to(x+160,y-130); c.line_to(x+230,y-115); c.line_to(x+230,y-50); c.close_path(); col('#FF6B6B'); c.fill()
    c.new_path(); c.move_to(x-55,y-195); c.line_to(x+5,y-195); c.line_to(x+5,y-135); c.line_to(x-110,y-135); c.close_path(); col('#BDEBFF'); c.fill()
    c.new_path(); c.move_to(x+20,y-195); c.line_to(x+82,y-195); c.line_to(x+135,y-135); c.line_to(x+20,y-135); c.close_path(); col('#BDEBFF'); c.fill()
    for wx in (x-135,x+135): circ(wx,y-48,48,'#23243A'); circ(wx,y-48,20,'#C9CCE0')
def house(x,y):
    c.rectangle(x-230,y-300,460,300); col('#FFF1D6'); c.fill()
    c.new_path(); c.move_to(x-275,y-290); c.line_to(x,y-500); c.line_to(x+275,y-290); c.close_path(); col('#E0533D'); c.fill()
    c.rectangle(x+120,y-470,50,110); col('#B4473A'); c.fill()
    rr(x-45,y-160,90,160,10); col('#8A5A3C'); c.fill()
    for wx in (x-165,x+85):
        c.rectangle(wx,y-230,80,80); col('#7FD3FF'); c.fill(); c.rectangle(wx+38,y-230,4,80); c.rectangle(wx,y-192,80,4); col(WHITE); c.fill()
OBJ={'PHONE':(phone,210),'WATERMELON':(melon,190),'PIANO':(piano,330),'CAR':(car,210),'HOUSE':(house,500)}
GA=math.pi*(3-math.sqrt(5))
def cluster(cx,cy,n,N,t,seed):
    vis=min(n,230 if N<1e7 else 330); Rc=70+(250 if N<1e7 else 400)*math.sqrt(min(n,N)/N)
    if n<=0: return
    rb=max(17,min(48,Rc*.9/math.sqrt(vis+.5)))
    pts=[]
    for i in range(vis):
        rad=Rc*math.sqrt((i+.5)/vis)*.92; a=i*GA
        pts.append((cx+rad*math.cos(a)+4*math.sin(t*1.7+i),cy+rad*math.sin(a)*.95+4*math.cos(t*1.3+i*.7),i))
    return pts,rb,Rc
def draw_bal(x,y,rb,i,pop=1):
    rb*=pop
    if rb<1: return
    cc=BAL[(i*7)%len(BAL)]
    c.save(); c.translate(x,y); c.scale(1,1.15)
    g=cairo.RadialGradient(-rb*.35,-rb*.4,rb*.1,0,0,rb); g.add_color_stop_rgba(0,1,1,1,.95); g.add_color_stop_rgba(.25,*hx(cc)); g.add_color_stop_rgba(1,*[v*.8 for v in hx(cc)[:3]],1)
    c.new_path(); c.arc(0,0,rb,0,7); c.set_source(g); c.fill(); c.restore()
def frame(t):
    g=cairo.LinearGradient(0,0,0,H); g.add_color_stop_rgb(0,*hx('#6FC7FF')[:3]); g.add_color_stop_rgb(.7,*hx('#CDEBFF')[:3]); g.add_color_stop_rgb(1,*hx('#FFE3EE')[:3]); c.set_source(g); c.paint()
    # nubes
    for i,(x0,y0,s_) in enumerate([(200,520,1),(820,780,.8),(500,1150,.6),(950,350,.7)]):
        x=(x0+t*18*s_)%1400-160
        for dx,dy,r in ((0,0,60),(55,-25,70),(115,0,55),(60,15,60)): circ(x+dx*s_,y0+dy*s_,r*s_,WHITE,.8)
    # suelo
    c.rectangle(0,GROUND_Y,W,H-GROUND_Y); col('#7ED6A6'); c.fill(); c.rectangle(0,GROUND_Y,W,10); col('#5CBF8A'); c.fill()
    s=scene(t); prev=[q for q in S if q[3]<s[3]]
    # objeto anterior saliendo hacia arriba
    for q in prev[-1:]:
        L=lift(q,t); draw_obj(q,t,540,GROUND_Y-L,count(q,t))
    draw_obj(s,t,540+slide(s,t),GROUND_Y-lift(s,t),count(s,t))
    # HUD
    a0=1-ss((t-3.3)/.3)
    text('1 BALLOON LIFTS ABOUT 10 g',540,150,62,NAVY,a0*cl(t/.2+.5),out=WHITE,ow=12)
    n=count(s,t)
    if t<TQ or t>=S[4][4]:
        an=1 if t<TQ else ss((t-S[4][4])/.3)
        text(s[0],540,1700,58,NAVY,an*(1-ss((t-21.9)/.4)),out=WHITE,ow=12)
        text(s[1],540,1760,40,'#3A4080',an*(1-ss((t-21.9)/.4)),w='Inter Bold')
        text(f'{n:,}',540,1870,96,'#E0533D' if n>=s[2] else NAVY,an*(1-ss((t-21.9)/.4)),out=WHITE,ow=14,scale=1+.12*cl(1-(t-s[5])/.3)*(t>s[5]))
        text('BALLOONS',540,1906,30,'#3A4080',0)
    # títulos de escena
    if t>=S[1][3]:
        ia=ss((t-s[5])/.2)*(1-ss((t-s[7]+.3)/.3))
        if s[0]!='HOUSE': text(f'{s[2]:,} BALLOONS!',540,250,74,'#E0533D',ia,out=WHITE,ow=12,scale=back((t-s[5])/.35))
    # pregunta
    aq=ss((t-TQ)/.35)*(1-ss((t-S[4][4]-.2)/.3))
    text('HOW MANY BALLOONS',540,150,80,NAVY,aq,out=WHITE,ow=12,scale=back((t-TQ)/.4))
    text('TO LIFT A HOUSE?',540,250,96,'#E0533D',aq,out=WHITE,ow=14,scale=back((t-TQ-.15)/.4))
    for i,o in enumerate(['100,000?','1 MILLION?','12 MILLION?']):
        ao=aq*cl((t-TQ-.7-.35*i)/.25)
        if ao>0:
            y=1680+i*0; x=190+350*i; rr(x-160,y,320,92,46); col(WHITE,.92*ao); c.fill_preserve(); col(NAVY,ao); c.set_line_width(5); c.stroke()
            text(o,x,y+62,44,NAVY,ao,maxw=280)
    # tiempo restante de la pregunta (cuenta atrás 3-2-1)
    for k in range(3):
        ak=cl((t-(TQ+1.6+k*.55))/.1)*(1-cl((t-(TQ+1.6+k*.55)-.45)/.1))
        if ak>0: text(str(3-k),540,930,170,'#E0533D',ak,out=WHITE,ow=16,scale=back((t-(TQ+1.6+k*.55))/.3))
    # final
    tf=S[4][5]+.1
    af=ss((t-tf)/.35)
    if af>0:
        text('12 MILLION',540,170,120,'#E0533D',af,out=WHITE,ow=16,scale=back((t-tf)/.45))
        text('BALLOONS',540,270,80,NAVY,af,out=WHITE,ow=12)
        a2=ss((t-tf-1.2)/.4)
        text('a balloon cloud as tall as',540,1760,52,NAVY,a2,w='Inter Bold',out=WHITE,ow=10)
        text('A 20-STOREY BUILDING',540,1840,72,'#E0533D',a2,out=WHITE,ow=12)
    fo=ss((t-(TEND-1.0))/1.0)
    if fo>0: c.set_source_rgba(0,0,0,fo); c.paint()
def draw_obj(s,t,x,y,n):
    f,h=OBJ[s[0]]
    top=y-h; cy=top-170-110*math.sqrt(min(n,s[2])/s[2])
    if s[0]=='HOUSE': cy=top-140-310*math.sqrt(min(n,s[2])/s[2])
    r=cluster(x,cy,n,s[2],t,0)
    if r:
        pts,rb,Rc=r
        c.set_line_width(2); col('#FFFFFF',.9)
        anchors=[x-40,x,x+40] if s[0]!='PHONE' else [x]
        for i,(px,py,j) in enumerate(pts[::max(1,len(pts)//14)]):
            ax=anchors[i%len(anchors)]; c.move_to(ax,top+(10 if s[0]!='HOUSE' else 40)); c.curve_to(ax,top-40,px,py+60,px,py)
        c.stroke()
        for px,py,j in sorted(pts,key=lambda p:p[1]):
            # globos nuevos entran desde abajo con un pequeño pop
            draw_bal(px,py,rb,j,pop=1)
    f(x,y)
def audio(p):
    M=Mix(TEND); rng=np.random.default_rng(3)
    sc=[0,2,4,7,9]; root=329.63
    def boop(f,d=.18):
        tt=np.arange(int(d*SR))/SR; fr=f*(1+.6*tt/d); ph=2*math.pi*np.cumsum(fr)/SR
        return (np.sin(ph)+.3*np.sin(2*ph))*np.exp(-tt*18)*np.clip(tt*400,0,1)
    def fm(f,d,dec=3,idx=2.0):
        tt=np.arange(int(d*SR))/SR; return np.sin(2*math.pi*f*tt+idx*np.exp(-tt*4)*np.sin(2*math.pi*f*3*tt))*np.exp(-tt*dec)
    for si,s in enumerate(S):
        # «boops» de inflado: cada vez más rápidos
        tt=s[4]; k=0
        while tt<s[5]:
            u=(tt-s[4])/(s[5]-s[4]); deg=sc[k%5]+12*((k//5)%2); f=root*2**((deg+si*2)/12)*(.5 if si>=3 else 1)
            M.add(boop(f),tt,.35*(1-.4*u),pan=rng.uniform(-.6,.6)); k+=1; tt+=max(.06,.22-.16*u)
        # despegue: arpegio mayor ascendente + soplido
        for j,deg in enumerate([0,4,7,12,16]): M.add(fm(root*2**((deg+si*2)/12),1.2),s[5]+.06*j,.4)
        n=int(1.4*SR); w=rng.standard_normal(n); w=np.convolve(w,np.ones(60)/60,'same')*np.sin(np.linspace(0,math.pi,n))
        M.add(w*3,s[6],.5)
    # pregunta: cuenta atrás con «toc» de madera
    for k in range(3):
        tt=np.arange(int(.15*SR))/SR; M.add(np.sin(2*math.pi*(900-150*k)*tt)*np.exp(-tt*40),TQ+1.6+k*.55,.6)
    # cama: acordes suaves E–A–B–E con viento
    tt=np.arange(int(TEND*SR))/SR; bed=np.zeros_like(tt)
    for i,ch in enumerate([[0,4,7],[5,9,12],[7,11,14],[0,4,7]]):
        a=(tt>=i*6.25)&(tt<(i+1)*6.25+.5)
        for d in ch: bed+=a*np.sin(2*math.pi*164.8*2**(d/12)*tt)*(.5+.5*np.sin(2*math.pi*.4*tt+d))
    bed*=.05*np.clip(tt/1.5,0,1)
    wind=np.convolve(rng.standard_normal(len(tt)),np.ones(300)/300,'same')*2
    M.add(bed+wind*.15,0,1)
    # final grande
    for j,deg in enumerate([0,7,12,16,19,24]): M.add(fm(root/2*2**(deg/12),3,dec=1.2,idx=1.2),S[4][5]+.1+.08*j,.5)
    M.save(p)
main(frame,audio,TEND)
