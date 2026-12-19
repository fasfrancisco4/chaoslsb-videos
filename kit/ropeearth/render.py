"""Cuerda alrededor de la Tierra + 1 metro: 16 cm en todas partes… o 121 m en un punto.
pip: global-land-mask (costas reales). Uso: render.py keys DIR t… | render.py mp4 SALIDA"""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../common'))
from short import *
from global_land_mask import globe
TEND=32.0
NAVY,ROPE,YEL,WHITE,SKY,GRN='#12275A','#F0402F','#FFC629','#FFFFFF','#CFE6FB','#3FAE6A'
R=6378137.; AL=(3/(2*R))**(1/3); D=R*AL; HM=D*D/(2*R)      # 39.4 km, 121.5 m
T_REV,T_CMP,T_PULL,T_REV2,T_END=7.2,11.6,17.2,22.2,28.4
# --- Tierra ortográfica
N=620; gy,gx=np.mgrid[0:N,0:N]; X=(gx-N/2+.5)/(N/2); Y=-(gy-N/2+.5)/(N/2); r2=X*X+Y*Y; ins=r2<1; Z=np.sqrt(np.clip(1-r2,0,1))
tl=math.radians(18); Yr=Y*math.cos(tl)+Z*math.sin(tl); Zr=-Y*math.sin(tl)+Z*math.cos(tl)
LAT=np.degrees(np.arcsin(np.clip(Yr,-1,1))); LON0=np.degrees(np.arctan2(X,Zr))
la=np.clip(np.linspace(-89.9,89.9,900),-89.9,89.9); lo=np.linspace(-179.9,179.9,1800)
MASK=globe.is_land(*np.meshgrid(la,lo,indexing='ij')); ILAT=np.clip(((LAT+89.9)/179.8*899),0,899).astype(int)
shade=(.80+.28*np.clip(-.45*X+.5*Y+.72*Z,0,1)); edge=np.clip((1-np.sqrt(r2))*N/2,0,1)
def earth(cx,cy,rad,rot,a=1):
    lon=(LON0+rot+180)%360; m=MASK[ILAT,np.clip(lon*5,0,1799).astype(int)]
    ice=(LAT<-66)&m|(LAT>79)
    im=np.where(m[...,None],np.array([0x52,0xBF,0x78]),np.array([0x2B,0x7F,0xE0])).astype(float); im[ice]=(240,248,255)
    g=((np.abs(LAT%30-15)>14.6)|(np.abs(lon%30-15)>14.6))&~ice; im[g]=im[g]*.9+255*.1
    im=np.clip(im*shade[...,None],0,255)
    b=np.zeros((N,N,4),np.uint8); b[...,:3]=(im*edge[...,None])[...,::-1]; b[...,3]=edge*255; b[~ins]=0
    s=cairo.ImageSurface.create_for_data(bytearray(b.tobytes()),cairo.FORMAT_ARGB32,N,N)
    c.save(); c.translate(cx-rad,cy-rad); c.scale(2*rad/N,2*rad/N); c.set_source_surface(s); c.paint_with_alpha(a); c.restore()
def ropeline(pts,w=14,a=1,color=ROPE):
    line(pts,NAVY,w+7,a); line(pts,color,w,a)
    c.save(); c.set_dash([w*.5,w*1.1]); line(pts,'#FF8F78' if color==ROPE else '#FFE9A0',w*.45,a,0); c.restore()
def ring(cx,cy,r,w=14,a=1,bump=0,seg=0):
    th=np.linspace(0,2*np.pi,361); rr_=r+bump*np.maximum(0,1-np.abs((th+np.pi/2+np.pi)%(2*np.pi)-np.pi)/.55)**2
    ropeline([(cx+q*math.cos(u),cy+q*math.sin(u)) for q,u in zip(rr_,th)],w,a)
    if seg>0: ropeline([(cx+r*math.cos(u),cy+r*math.sin(u)) for u in np.linspace(-np.pi/2-.16*seg,-np.pi/2+.16*seg,12)],w,a,YEL)
def bg(top=SKY,bot='#F6FBFF'):
    g=cairo.LinearGradient(0,0,0,H); g.add_color_stop_rgb(0,*hx(top)[:3]); g.add_color_stop_rgb(1,*hx(bot)[:3]); c.set_source(g); c.paint()
def head(l1,l2,t,t0,c2=ROPE,y=250):
    k=back((t-t0)/.35) if t0>0 else 1
    text(l1,540,y,66,NAVY,cl((t-t0)*5) if t0>0 else 1,scale=.8+.2*k); text(l2,540,y+98,92,c2,cl((t-t0)*5) if t0>0 else 1,scale=.8+.2*k)
def options(opts,t,t0,trev,right,y=1405):
    for i,o in enumerate(opts):
        k=back((t-t0-.15*i)/.35)
        if t<t0+.15*i: continue
        x=200+i*340; w,h=312*k,124*k; done=t>=trev; ok=i==right
        rr(x-w/2,y-h/2,w,h,28*max(k,.05)); col(GRN if done and ok else WHITE,1 if not done or ok else .45); c.fill_preserve(); col(NAVY,1 if not done or ok else .3); c.set_line_width(7); c.stroke()
        text(o,x,y+18,52,WHITE if done and ok else NAVY,1 if not done or ok else .3,maxw=270,scale=k)
    if trev-3<=t<trev:
        u=(trev-t)%1; n=math.ceil(trev-t); circ(540,1565,54,NAVY); c.new_path(); c.arc(540,1565,66,-math.pi/2,-math.pi/2+2*math.pi*u); col(ROPE); c.set_line_width(11); c.stroke(); text(str(n),540,1589,66,WHITE)
def counter(gap,t,ex):
    rr(120,1660,840,92,46); col(NAVY); c.fill()
    text('EXTRA ROPE',165,1722,36,'#A9C4F2',align=0); text('1 m' if ex else '0 m',505,1722,46,YEL,align=1)
    text('GAP',560,1722,36,'#A9C4F2',align=0); text(gap,915,1722,46,WHITE,align=1,maxw=260)
def ruler(x,y0,y1,label,a=1,sz=64,side=1):
    line([(x,y0),(x,y1)],NAVY,7,a)
    for y in (y0,y1): line([(x-20,y),(x+20,y)],NAVY,7,a)
    text(label,x+32*side,(y0+y1)/2+sz*.36,sz,NAVY,a,align=0 if side>0 else 1,out=WHITE,ow=12)
def phone(x,yb,h,a=1):
    w=h*.48; rr(x-w/2,yb-h,w,h,w*.14); col('#20242F',a); c.fill(); rr(x-w/2+9,yb-h+9,w-18,h-18,w*.1); col('#7C5CFF',a); c.fill(); text('9:41',x,yb-h*.68,w*.3,WHITE,a); circ(x,yb-h+24,6,'#20242F',a)
    for i in range(3): rr(x-w*.34,yb-h*(.5-.13*i),w*.68,h*.09,10); col(WHITE,.35*a); c.fill()
def ground(y,color='#5BBF6E',dark='#8A5A3C',a=1,xa=0,xb=W,yb=H):
    c.rectangle(xa,y,xb-xa,yb-y); col(dark,a); c.fill(); c.rectangle(xa,y,xb-xa,26); col(color,a); c.fill()
def basket(x,y,r):
    circ(x,y,r,'#F08A32'); c.set_line_width(5); col(NAVY)
    c.new_path(); c.arc(x,y,r,0,7); c.stroke(); line([(x-r,y),(x+r,y)],NAVY,4); line([(x,y-r),(x,y+r)],NAVY,4)
    for s in (-1,1):
        c.save(); c.arc(x,y,r,0,7); c.clip(); c.new_path(); c.arc(x+s*r*1.25,y,r*.85,0,7); col(NAVY); c.set_line_width(4); c.stroke(); c.restore()
def sc_earth1(t):
    bg(); z=ss((t-T_REV+.5)/.5); rad=330*math.exp(3.0*z); cy=880+(rad-330)
    earth(540,cy,rad,-20+t*9) if z<.75 else None
    if z>=.75: ground(cy-rad)
    j=10*math.exp(-5*max(0,t-1.5))*math.sin(34*(t-1.5)) if t>1.5 else 0
    ring(540,cy,rad+9+j*.6,14+10*z,seg=0 if t<1.5 else 1)
    if t<1.5:                                      # trozo de 1 m que cae
        y=lerp(440,540,ss(t/1.4)**2); ropeline([(475,y),(605,y)],16,1,YEL); text('+1 m',650,y+16,54,NAVY,align=0)
    elif z<.1: text('+1 m',540,500,54,NAVY,1-z*9,out=WHITE)
    if z<.3:
        head('ADD JUST 1 METER TO','A ROPE AROUND EARTH',t,0)
        if t>2: text('HOW HIGH DOES IT LIFT?',540,1300,74,ROPE,cl((t-2)*5),scale=.8+.2*back((t-2)/.35))
        options(['A HAIR','A COIN','A PHONE'],t,2.5,T_REV,2)
    counter('?',t,t>1.5)
def sc_gap(t):
    bg(); u=t-T_REV; gy_=1240; ground(gy_,yb=H); k=back(u/.9) if u<.9 else 1; px=560*k
    for i in range(14): circ(40+i*83,gy_+90+(i*57)%160,14+(i*7)%12,'#75482E')
    for x0 in (90,170,330,760,980): line([(x0,gy_),(x0-8,gy_-26)],'#3E9A54',7); line([(x0+8,gy_),(x0+18,gy_-20)],'#3E9A54',7)
    wob=8*math.exp(-3*u)*math.sin(22*u)
    ropeline([(x,gy_-px-12+wob*math.sin(x/170)) for x in range(-20,1120,20)],30)
    if u>1: phone(lerp(-200,380,back((u-1)/.5)),gy_,525)
    if u>.5: ruler(720,gy_,gy_-px+6,f'{16*cl(u/.9):.0f} cm',cl((u-.5)*5),92)
    head('ALL THE WAY AROUND THE PLANET',"16 CM. EVERYWHERE.",t,T_REV+.25)
    counter('16 cm',t,1)
def sc_cmp(t):
    bg('#FFE7C9','#FFF8EC'); u=t-T_CMP; s=7.4; g=15.9*s
    text('SAME +1 METER AROUND…',540,235,62,NAVY,cl(u*5))
    rows=[(.1,'A BASKETBALL'),(1.3,'THE MOON'),(2.3,'THE SUN')]
    def lift(a): return g*(back((u-a-.35)/.5) if u>a+.35 else 0)
    if u>.1:
        a=cl((u-.1)*5); rb=12*s; basket(390,560,rb); ring(390,560,rb+7+lift(.1),11); text('A BASKETBALL',830,650,56,NAVY,a,maxw=400)
        if u>.7: ruler(690,560-rb,560-rb-g,'16 cm',cl((u-.7)*6),62)
        if u>.7:
            c.save(); c.set_dash([10,12]); line([(390,560-rb),(680,560-rb)],NAVY,4,.7); line([(400,560-rb-g),(680,560-rb-g)],NAVY,4,.7); c.restore()
    for (a0,name),y,top,dk in ((rows[1],1080,'#D9DCE6','#A9AEBF'),(rows[2],1420,'#FFD447','#FF9A2E')):
        if u>a0:
            a=cl((u-a0)*5); ground(y,top,dk,a,yb=y+110); ropeline([(x,y-9-lift(a0)) for x in (-20,540,1100)],14,a); text(name,330,y-lift(a0)/2+12,56,NAVY,cl((u-a0-.6)*6),maxw=400)
            if u>a0+.6: ruler(690,y,y-lift(a0)-3,'16 cm',cl((u-a0-.6)*6),62)
    if u>3.4: text("SIZE DOESN'T MATTER!",540,1612,70,ROPE,cl((u-3.4)*5),scale=.8+.2*back((u-3.4)/.35))
    counter('16 cm',t,1)
def hook(x,y,a=1,y0=350):
    line([(x,min(y0,y-60)),(x,y-52)],NAVY,9,a); rr(x-26,y-72,52,34,10); col(YEL,a); c.fill_preserve(); col(NAVY,a); c.set_line_width(6); c.stroke(); c.new_path(); c.arc(x,y-14,22,-math.pi/2,math.pi*.8); col(NAVY,a); c.set_line_width(11); c.stroke()
def sc_pull(t):
    bg(); u=t-T_PULL; y0=880-330-9; b=46*ss((u-1.1)/.8)
    earth(540,880,330,-20+t*9); ring(540,880,339,14,bump=b,seg=0); hook(540,lerp(330,y0+6,ss(u/1.0))-b)
    text('NOW PULL ALL THE SLACK',540,232,64,NAVY,cl(u*5)); text('UP AT ONE SPOT',540,322,86,ROPE,cl(u*5),out=SKY,ow=24)
    if u>1.2: text('HOW HIGH NOW?',540,1302,86,ROPE,cl((u-1.2)*5),scale=.8+.2*back((u-1.2)/.35))
    options(['1 m','10 m','121 m'],t,T_PULL+1.5,T_REV2,2); counter('?',t,1)
def fmt(h): return f'{h*100:.0f} cm' if h<1 else (f'{h:.1f} m' if h<10 else f'{int(h)} m')
def hcl(t): u=cl((t-T_REV2-.1)/4.0); return .16*(HM/.16)**(1-(1-u)**1.7)
def tree(x,y,h):
    line([(x,y),(x,y-h*.4)],'#7A4A2E',max(1,h*.09)); circ(x,y-h*.66,h*.34,'#2F9457'); circ(x-h*.16,y-h*.5,h*.22,'#3FAE6A')
def house(x,y,h):
    w=h*1.3; c.rectangle(x-w/2,y-h*.6,w,h*.6); col('#FFF1D8'); c.fill(); c.move_to(x-w*.62,y-h*.6); c.line_to(x,y-h); c.line_to(x+w*.62,y-h*.6); col('#D9583B'); c.fill(); c.rectangle(x-w*.08,y-h*.34,w*.18,h*.34); col(NAVY); c.fill()
def person(x,y,h):
    circ(x,y-h*.88,h*.12,'#F2B48C'); rr(x-h*.14,y-h*.75,h*.28,h*.4,h*.08); col('#7C5CFF'); c.fill()
    for s in(-1,1): line([(x+s*h*.07,y-h*.37),(x+s*h*.07,y)],NAVY,max(1,h*.1),1,0)
def tower(x,y,h):
    w=h*.24; c.rectangle(x-w/2,y-h,w,h); col('#5B6EA8'); c.fill()
    for i in range(30):
        for j in range(5): c.rectangle(x-w/2+w*(.08+.18*j),y-h+h*(.02+i*.0325),w*.11,h*.018)
    col('#FFE7A0',.9); c.fill()
def sc_climb(t):
    u=t-T_REV2; h=hcl(t); bg('#9CCBFA','#EAF5FF'); gy_=1330; s=640/max(h*1.0,2.2); d=math.sqrt(2*R*h)
    for i,(cx,cm) in enumerate(((150,60),(900,95),(230,118),(860,30),(120,20))):
        yy=gy_-cm*s
        if -100<yy<gy_-60:
            for dx,r in ((-50,34),(0,50),(52,36)): circ(cx+dx,yy,r,WHITE,.75)
    ground(gy_)
    tower(740+16*s,gy_,100*s)
    house(255-7.5*s,gy_,8*s); tree(390-5*s,gy_,12*s); person(485-.45*s,gy_,1.75*s)
    pts=[]
    for x in range(-560,561,7):
        q=abs(x)/450*D; pts.append((540+x,gy_-8-(max(0,d-q)**2/(2*R))*s))
    ropeline(pts,16); top=gy_-8-h*s; hook(540,top+4,y0=450)
    if h>30:
        a=cl((h-30)/20); text('HOUSE',235,gy_+80,30,WHITE,a); text('30 FLOORS',815,gy_+80,30,WHITE,a)
    if h>100:
        a=cl((h-100)/15)
        for sg in (-1,1): line([(540+sg*30,gy_+120),(540+sg*445,gy_+120)],WHITE,5,a); line([(540+sg*420,gy_+105),(540+sg*445,gy_+120),(540+sg*420,gy_+135)],WHITE,5,a)
        text('39 km',320,gy_+178,46,WHITE,a); text('39 km',760,gy_+178,46,WHITE,a); text('(width squeezed to fit)',540,gy_+232,32,'#FFE3C9',a,w='Inter')
    pop=t-(T_REV2+3.9)
    if pop<0: text(fmt(h),540,330,150,NAVY,out=WHITE,ow=24)
    else:
        text('121 METERS!',540,330,150,ROPE,out=WHITE,ow=24,scale=.75+.25*back(pop/.35)); 
        if pop>.5: text('FROM 1 EXTRA METER OF ROPE',540,425,56,NAVY,cl((pop-.5)*5),out=WHITE,ow=14)
    counter(fmt(h),t,1)
def sc_end(t):
    bg(); u=t-T_END; b=46*(1-ss((u-1.6)/.25)) ; j=0 if u<1.85 else 9*math.exp(-5*(u-1.85))*math.cos(40*(u-1.85))
    earth(540,930,330,-20+t*9); ring(540,930,339+j,14,bump=b,seg=1 if u>1.85 else 0)
    text('1 EXTRA METER =',540,240,74,NAVY); text('16 CM ALL AROUND',540,345,82,ROPE,cl((u-.1)*6)); text('OR 121 M AT ONE SPOT',540,445,74,ROPE,cl((u-.6)*6),out=SKY,ow=16)
    text('WHAT DID YOU GUESS?',540,1400,70,NAVY,cl((u-1.1)*5)); counter('16 cm / 121 m',t,1)
def frame(t):
    c.identity_matrix(); c.new_path()
    (sc_earth1 if t<T_REV else sc_gap if t<T_CMP else sc_cmp if t<T_PULL else sc_pull if t<T_REV2 else sc_climb if t<T_END else sc_end)(t)
    for tc in (T_REV,T_CMP,T_PULL,T_END):
        if tc-.0<=t<tc+.2: col(WHITE,.6*(1-(t-tc)/.2)); c.paint()
    if t>TEND-.8: col('#000000',cl((t-TEND+.8)/.65)); c.paint()
# --- sonido: calipso de steelpan en Fa mayor, 116 ppm
rg=np.random.default_rng(4)
def tt(d): return np.arange(int(d*SR))/SR
def f0(m): return 440*2**((m-69)/12)
def pan(m,d=.9):
    x=tt(d); f=f0(m); y=sum(a*np.sin(2*np.pi*f*k*x+1.2*np.exp(-x*30)*(k==1))*np.exp(-x*q) for k,a,q in ((1,1,4.5),(2.003,.6,6),(3.01,.28,10),(4.2,.12,18))); return y*np.minimum(1,x/.004)
def bass(m,d=.35): x=tt(d); return np.sin(2*np.pi*f0(m)*x+.8*np.sin(2*np.pi*f0(m)*x))*np.exp(-x*6)*np.minimum(1,x/.006)
def noise(d,q,hp=1): x=tt(d); n=rg.normal(0,1,len(x)); n=np.diff(n,prepend=0) if hp else np.convolve(n,np.ones(30)/8,'same'); return n*np.exp(-x*q)
def conga(f): x=tt(.3); return np.sin(2*np.pi*(f*x-18*np.exp(-x*40)/40*f/100))*np.exp(-x*13)
def twang(f,d=1.2): x=tt(d); return sum(np.sin(2*np.pi*f*k*x*(1+.004*np.exp(-x*8)))/k*np.exp(-x*(2+k)) for k in range(1,9))*.6
def audio(path):
    M=Mix(TEND); e=60/116/2; ch=[(53,57,60),(58,62,65),(60,64,67),(53,57,60)]; mel=[72,0,69,72,0,74,72,69,70,0,74,77,0,74,70,0,76,0,79,76,0,74,72,0,77,76,72,0,69,72,65,0]; i=0; t=0
    while t<TEND-1.2:
        q1=T_REV-3<t<T_REV-.05; q2=T_REV2-3<t<T_REV2-.05; cl_=T_REV2<=t<T_REV2+3.9; k=ch[(i//8)%4]
        M.add(noise(.07,60),t,.07 if i%2 else .13,.4)
        if not(q1 or q2 or cl_):
            if i%8 in(0,3,6): M.add(bass(k[0]-12),t,.5)
            if i%8 in(2,5): [M.add(pan(n+0,.4),t,.09,-.3) for n in k]
            if mel[i%32]: M.add(pan(mel[i%32]),t,.3,.15)
            if i%8 in(3,6,7): M.add(conga(210 if i%8==6 else 160),t,.4,-.3)
        elif cl_: M.add(conga(120+i%4*40),t,.35); M.add(bass(41+(i%2)*12),t,.4)
        i+=1; t=i*e
    for a in (T_REV,T_REV2):
        for j in range(3): M.add(conga(110),a-3+j,1.); M.add(pan(65+j*2,.5),a-3+j,.4)
        for j in range(16): M.add(noise(.06,40),a-1+j/16,.05+.02*j)
    M.add(twang(174.6),1.5,.6); M.add(noise(.2,20,0),1.5,.5)
    for a in (T_REV+.1,T_CMP+.45,T_CMP+1.65,T_CMP+2.65): M.add(twang(130.8*(1+.12*(a-T_REV)/4)),a,.6); 
    M.add(noise(.15,25,0),T_REV+1.3,.7)
    n=tt(4); u=n/4; ph=2*np.pi*np.cumsum(90*(2+6*u**.7))/SR; M.add((np.sin(ph)+.4*np.sin(2*ph)+.2*np.sin(3.01*ph))*(.5+.5*np.sin(2*np.pi*(7+9*u)*n))*.3*np.minimum(1,(4-n)*8),T_REV2,.55)
    tw=T_REV2+3.9
    for j,m in enumerate((65,69,72,77,81,84)): M.add(pan(m,2),tw+.05*j,.35,-.5+.2*j)
    M.add(conga(70),tw,1.3); M.add(noise(1.2,3.5),tw,.14)
    M.add(twang(110,1.5),T_END+1.7,1.); M.add(noise(.25,16,0),T_END+1.7,.8)
    M.save(path)
if __name__=='__main__': main(frame,audio,TEND)
