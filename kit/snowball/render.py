"""¿Cuánto tiene que rodar una bola de nieve para ser una montaña? Uso: render.py keys DIR t… | mp4 SALIDA
Modelo: recoge una capa de 2 cm de nieve con ancho de contacto ≈ r → r² = r0² + h·x/(2π)."""
import sys,os; D_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[D_,os.path.join(D_,'../common')]
from short import *
TEND=24.5
INK,SNOW,ACC,GOLD='#1E2A5A','#FFFFFF','#FF5A7A','#FFC94D'
HS=0.02; R0=0.1
def dist(r): return 2*math.pi*(r*r-R0*R0)/HS
KEYS=[(0,.1),(2.6,.9),(3.4,1.0),(5.6,2),(6.4,2.2),(8.6,5),(9.4,5.5),(11.8,15),(12.6,16),(16.8,22),(20.6,500),(TEND,500.01)]
def rad(t):
    for (t0,r0),(t1,r1) in zip(KEYS,KEYS[1:]):
        if t<=t1:
            u=(t-t0)/(t1-t0); u=ss(u) if t1-t0<3 else u*u*(3-2*u)
            return math.exp(lerp(math.log(r0),math.log(r1),u))
    return KEYS[-1][1]
GY=1420  # suelo en pantalla
def rscreen(t): return lerp(110,240,cl(t/20))
def scale(t): return rscreen(t)/rad(t)   # px por metro
MIL=[(2.6,'A PERSON',.9,'254 m'),(5.6,'A CAR',2,'1.3 km'),(8.6,'A HOUSE',5,'7.9 km'),(11.8,'A 10-STOREY BUILDING',15,'71 km')]
TQ=12.8; TR=16.8
def person(x,y,s,a):
    h=1.8*s; col(INK,a); circ(x,y-h*.9,h*.1,INK,a)
    c.set_line_width(max(1,h*.07)); c.set_line_cap(1); col(INK,a)
    for p in [((x,y-h*.8),(x,y-h*.45)),((x,y-h*.45),(x-h*.12,y)),((x,y-h*.45),(x+h*.12,y)),((x,y-h*.7),(x-h*.15,y-h*.5)),((x,y-h*.7),(x+h*.15,y-h*.5))]:
        c.move_to(*p[0]); c.line_to(*p[1])
    c.stroke()
def carf(x,y,s,a):
    L=4.2*s; h=1.5*s
    c.new_path(); c.move_to(x-L/2,y-h*.25); c.line_to(x-L/2,y-h*.6); c.line_to(x-L*.25,y-h*.65); c.line_to(x-L*.12,y-h); c.line_to(x+L*.22,y-h); c.line_to(x+L*.35,y-h*.62); c.line_to(x+L/2,y-h*.55); c.line_to(x+L/2,y-h*.25); c.close_path(); col('#3B7BFF',a); c.fill()
    for wx in (x-L*.28,x+L*.28): circ(wx,y-h*.22,h*.22,INK,a)
def housef(x,y,s,a):
    w=10*s; h=6*s
    c.rectangle(x-w/2,y-h,w,h); col('#FFE3B8',a); c.fill()
    c.new_path(); c.move_to(x-w*.6,y-h); c.line_to(x,y-h*1.7); c.line_to(x+w*.6,y-h); c.close_path(); col('#C9455B',a); c.fill()
    c.new_path(); c.move_to(x-w*.6,y-h); c.line_to(x,y-h*1.7); c.line_to(x+w*.6,y-h); col(SNOW,a); c.set_line_width(max(1,h*.08)); c.stroke()
    c.rectangle(x-w*.08,y-h*.5,w*.16,h*.5); col('#7A4B33',a); c.fill()
    for wx in (x-w*.33,x+w*.2): c.rectangle(wx,y-h*.75,w*.13,h*.22); col(GOLD,a); c.fill()
def tower(x,y,s,a):
    w=14*s; h=32*s
    c.rectangle(x-w/2,y-h,w,h); col('#5B6BA8',a); c.fill()
    for i in range(10):
        for j in range(4):
            c.rectangle(x-w/2+w*(.1+.22*j),y-h+h*(.04+.095*i),w*.14,h*.05); col(GOLD if (i*3+j)%4 else '#2E3A70',a); c.fill()
def mountain(x,y,s,a):
    h=1000*s; w=2400*s
    c.new_path(); c.move_to(x-w/2,y); c.line_to(x-w*.08,y-h); c.line_to(x+w*.05,y-h*.9); c.line_to(x+w/2,y); c.close_path(); col('#6C78B8',a); c.fill()
    c.new_path(); c.move_to(x-w*.08-w*.12,y-h*.72); c.line_to(x-w*.08,y-h); c.line_to(x+w*.05,y-h*.9); c.line_to(x+w*.15,y-h*.7); c.line_to(x,y-h*.78); c.close_path(); col(SNOW,a); c.fill()
OBJ=[person,carf,housef,tower]
def snowball(x,y,R,ang):
    g=cairo.RadialGradient(x-R*.35,y-R*.4,R*.1,x,y,R); g.add_color_stop_rgb(0,1,1,1); g.add_color_stop_rgb(.7,*hx('#E4ECFF')[:3]); g.add_color_stop_rgb(1,*hx('#AFC2EE')[:3])
    c.new_path(); c.arc(x,y,R,0,7); c.set_source(g); c.fill()
    c.save(); c.new_path(); c.arc(x,y,R,0,7); c.clip()
    for k in range(9):
        a=ang+k*2.4; rr_=R*(.25+.07*k%.6)
        px=x+math.cos(a)*R*(.2+.08*k); py=y+math.sin(a)*R*(.2+.08*k)
        c.new_path(); c.arc(px,py,R*.06,0,7); col('#C7D4F5',.8); c.fill()
    c.restore()
def frame(t):
    g=cairo.LinearGradient(0,0,0,H); g.add_color_stop_rgb(0,*hx('#2B3A7A')[:3]); g.add_color_stop_rgb(.5,*hx('#8C7BC8')[:3]); g.add_color_stop_rgb(.74,*hx('#FFB8C6')[:3]); c.set_source(g); c.paint()
    # estrellas y copos
    rng=np.random.default_rng(1)
    for i in range(60):
        x=rng.uniform(0,W); y=rng.uniform(0,700); circ(x,y,rng.uniform(1,2.5),SNOW,.35+.25*math.sin(t*2+i))
    for i in range(70):
        x0=rng.uniform(0,W); y0=rng.uniform(0,H); sp=rng.uniform(60,140)
        x=(x0+30*math.sin(t*.8+i))%W; y=(y0+t*sp)%H; circ(x,y,rng.uniform(2,5),SNOW,.6)
    s=scale(t); r=rad(t); R=r*s; bx=600; by=GY-R
    # colinas lejanas
    c.new_path(); c.move_to(0,GY)
    for x in range(0,W+20,20): c.line_to(x,GY-140-60*math.sin(x/170+.3)-30*math.sin(x/61))
    c.line_to(W,GY); c.close_path(); col('#B9A9E0'); c.fill()
    # suelo
    c.rectangle(0,GY,W,H-GY); col('#F3F6FF'); c.fill()
    c.rectangle(0,GY,W,6); col('#C9D3F2'); c.fill()
    # árboles que pasan (cada 25 m)
    xw=dist(r); th=9*s
    if 6<th<300:
        k0=int((xw-bx/s)/25)-1; k1=int((xw+(W-bx)/s)/25)+2
        for k in range(k0,min(k1,k0+80)):
            px=bx+(k*25-xw)*s
            if -50<px<W+50:
                ta=cl((th-6)/10)
                for j in range(3):
                    c.new_path(); c.move_to(px-th*(.4-.1*j),GY-th*(.15+.28*j)); c.line_to(px,GY-th*(.55+.28*j)); c.line_to(px+th*(.4-.1*j),GY-th*(.15+.28*j)); c.close_path(); col('#3E5C8F',ta); c.fill()
    # surco de nieve detrás de la bola
    c.rectangle(0,GY-3,bx,10); col('#D6DEF7'); c.fill()
    # objeto de comparación
    for i,(tm,name,rm,dd) in enumerate(MIL):
        a=ss((t-tm+.4)/.4)*(1-ss((t-(MIL[i+1][0] if i<3 else TR)+.6)/.5))
        if a>0: OBJ[i](bx-R-30-(14*s if i==3 else 6*s if i==2 else 3*s if i==1 else 1*s),GY,s,a)
    am=ss((t-TR-2.4)/.6)
    if am>0: mountain(bx-R-600*s-40,GY,s,am)
    snowball(bx,by,R,-xw/max(r,1e-3))
    # HUD superior
    a0=1-ss((t-2.2)/.3)
    text('ROLL A SNOWBALL…',540,170,84,SNOW,a0,out=INK,ow=14)
    text('HOW BIG CAN IT GET?',540,265,64,GOLD,a0*ss((t-.4)/.3),out=INK,ow=12)
    for i,(tm,name,rm,dd) in enumerate(MIL):
        a=ss((t-tm)/.25)*(1-ss((t-tm-2.0)/.3))
        if a>0:
            text('AS BIG AS',540,170,56,SNOW,a,out=INK,ow=12)
            text(name,540,275,96,GOLD,a,out=INK,ow=14,scale=back((t-tm)/.35))
            text(f'after rolling {dd}',540,350,48,SNOW,a,w='Inter Bold',out=INK,ow=10)
    # pregunta
    aq=ss((t-TQ)/.35)*(1-ss((t-TR+.1)/.3))
    text('HOW FAR TO ROLL',540,170,90,SNOW,aq,out=INK,ow=14,scale=back((t-TQ)/.4))
    text('A MOUNTAIN?',540,290,124,ACC,aq,out=INK,ow=16,scale=back((t-TQ-.15)/.4))
    text('(a 1 km snowball)',540,365,44,SNOW,aq,w='Inter Bold',out=INK,ow=10)
    for i,o in enumerate(['1,000 km?','10,000 km?','78,500 km?']):
        ao=aq*cl((t-TQ-.8-.35*i)/.25)
        if ao>0:
            y=480+i*120; rr(290,y,500,96,48); col(SNOW,.92*ao); c.fill_preserve(); col(INK,ao); c.set_line_width(5); c.stroke()
            text('ABC'[i]+'   '+o,540,y+66,48,INK,ao,maxw=440)
    for k in range(3):
        tk=TQ+2.2+k*.6; ak=cl((t-tk)/.1)*(1-cl((t-tk-.5)/.1))
        if ak>0: text(str(3-k),540,960,200,ACC,ak,out=SNOW,ow=16,scale=back((t-tk)/.3))
    # revelación
    tf=20.6; af=ss((t-tf)/.35)
    if af>0:
        text('78,500 km',540,190,140,ACC,af,out=INK,ow=16,scale=back((t-tf)/.45))
        text('= TWICE AROUND THE EARTH!',540,290,62,SNOW,af,out=INK,ow=12)
        # globo con dos vueltas
        gx,gy,gr=540,580,150; ga=ss((t-tf-.4)/.4)
        if ga>0:
            circ(gx,gy,gr,'#3E7BD6',ga)
            for dx,dy,rx in ((-50,-40,60),(60,30,50),(-20,70,40)):
                c.save(); c.translate(gx+dx,gy+dy); c.scale(1,.7); c.new_path(); c.arc(0,0,rx,0,7); col('#5FC28B',ga); c.fill(); c.restore()
            u=cl((t-tf-.6)/2.2)
            c.new_path(); c.set_line_width(9); c.set_line_cap(1); col(SNOW,ga)
            n=int(240*u)
            for i in range(n+1):
                a=i/240*4*math.pi; rr_=gr+14+10*(i/240)
                c.line_to(gx+rr_*math.cos(a-math.pi/2),gy+rr_*math.sin(a-math.pi/2)*.5)
            if n>0: c.stroke()
        a2=ss((t-tf-.9)/.4)
        text('(fresh snow 2 cm deep, perfect sticking)',540,820,40,SNOW,a2,w='Inter Bold',out=INK,ow=8)
    # contador inferior
    ab=cl(t/.3)*(1-ss((t-(TEND-1.2))/.5))
    d=dist(r)
    ds=f'{d:,.0f} m' if d<1000 else f'{d/1000:,.1f} km' if d<100000 else f'{d/1000:,.0f} km'
    rr(90,1560,900,240,40); col(INK,.82*ab); c.fill()
    text('ROLLED',300,1640,40,'#BFC8F0',ab,w='Inter Bold')
    text(ds,300,1735,70,SNOW,ab,maxw=380)
    text('DIAMETER',780,1640,40,'#BFC8F0',ab,w='Inter Bold')
    dm=2*r; text(f'{dm*100:.0f} cm' if dm<1 else f'{dm:,.1f} m' if dm<100 else f'{dm:,.0f} m',780,1735,70,GOLD,ab,maxw=380)
    fo=ss((t-(TEND-1.0))/1.0)
    if fo>0: c.set_source_rgba(0,0,0,fo); c.paint()
def audio(p):
    M=Mix(TEND); rng=np.random.default_rng(11); n=int(TEND*SR); tt=np.arange(n)/SR
    # crujido de nieve: ruido filtrado modulado por la rotación; más grave cuanto mayor la bola
    noise=rng.standard_normal(n)
    rs=np.array([rad(x) for x in tt[::441]]); rs=np.interp(tt,tt[::441],rs)
    k1=np.convolve(noise,np.ones(8)/8,'same'); k2=np.convolve(noise,np.ones(80)/80,'same')*3
    mix=np.clip(np.log10(rs/.1)/3.7,0,1)
    rot=.5+.5*np.sin(2*math.pi*np.cumsum(3.5/(1+mix*3))/SR)
    crunch=(k1*(1-mix)+k2*mix)*(.35+.65*rot)*.25
    rumble=np.sin(2*math.pi*np.cumsum(55-20*mix)/SR)*mix*.25
    M.add(crunch+rumble,0,1)
    # celesta FM en Si♭ lidio
    root=233.08; sc=[0,2,4,6,7,9,11]
    def cel(f,d=1.4,dec=3.5):
        x=np.arange(int(d*SR))/SR; return np.sin(2*math.pi*f*x+1.5*np.exp(-x*6)*np.sin(2*math.pi*f*4*x))*np.exp(-x*dec)
    for i,(tm,*_) in enumerate(MIL):
        for j,dg in enumerate([0,4,7,11]):
            d=sc[(dg+i*2)%7]+12*((dg+i*2)//7)
            M.add(cel(root*2*2**(d/12)),tm+.07*j,.35,pan=-.4+.27*j)
    # motivo suave cada medio compás
    for b in range(int(TQ/.5)):
        d=sc[[0,4,2,5,4,1,3,6][b%8]]; M.add(cel(root*2**(d/12),.6,6),b*.5,.12,pan=.3*((-1)**b))
    # pregunta: tic-tac de cuenta atrás + pulso grave
    for k in range(3):
        x=np.arange(int(.2*SR))/SR; M.add(np.sin(2*math.pi*(1200-200*k)*x)*np.exp(-x*35),TQ+2.2+k*.6,.5)
    for b in range(8):
        x=np.arange(int(.4*SR))/SR; M.add(np.sin(2*math.pi*58*x)*np.exp(-x*7),TQ+b*.5,.5)
    # riser hacia la montaña
    x=np.arange(int(3.8*SR))/SR; f=110*2**(x/3.8*2.5); M.add(np.sin(2*math.pi*np.cumsum(f)/SR)*(x/3.8)**2*.3+np.convolve(rng.standard_normal(len(x)),np.ones(20)/20,'same')*(x/3.8)**2*.3,TR,1)
    # acorde final
    for j,d in enumerate([0,7,12,16,18,23,24]): M.add(cel(root/2*2**(d/12),3.5,1.1),20.6+.06*j,.4)
    M.save(p)
main(frame,audio,TEND)
