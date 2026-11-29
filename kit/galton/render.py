import numpy as np, cairo, subprocess, sys, math
from math import comb
from sim import *
S=simulate(7)
TCURVE=22.0; TCURVE_END=24.6; TMSG=25.0; THOLD=28.6; TEND=29.6; NF=int(round(TEND*FPS))
STOPS=[(0.45,0.82,1.0),(0.62,0.48,1.0),(1.0,0.42,0.72),(1.0,0.62,0.28),(1.0,0.90,0.38)]
def grad(u):
    u=min(max(u,0),0.9999)*(len(STOPS)-1); k=int(u); f=u-k
    a,b=STOPS[k],STOPS[k+1]; return tuple(a[j]+(b[j]-a[j])*f for j in range(3))
order=np.argsort(S['t0']); COLS=[None]*N
for r,i in enumerate(order): COLS[i]=grad(r/N)
pegs=[(k,j) for k in range(ROWS) for j in range(k+1)]
pid={p:n for n,p in enumerate(pegs)}
glow=np.zeros((NF+2,len(pegs)))
for i in range(N):
    for k in range(ROWS):
        f=int(S['tc'][i][k]*FPS)
        if 0<=f<NF: glow[f,pid[(k,int(round(S['c'][i][k]+k/2)))]]+=1
surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H); c=cairo.Context(surf)
pile=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H); pc=cairo.Context(pile)
landed=np.zeros(N,bool)
def text(s,x,y,size,rgba,weight=1,anchor='c',outline=True,maxw=W-120,ctx=None):
    cc=ctx or c
    cc.select_font_face("Inter",0,weight); cc.set_font_size(size); e=cc.text_extents(s)
    if e.width>maxw: size*=maxw/e.width; cc.set_font_size(size); e=cc.text_extents(s)
    ox={'c':e.width/2,'l':0,'r':e.width}[anchor]
    cc.move_to(x-ox-e.x_bearing,y); cc.text_path(s)
    if outline:
        cc.set_source_rgba(0,0,0,0.5*rgba[3]); cc.set_line_width(9); cc.set_line_join(1); cc.stroke_preserve()
    cc.set_source_rgba(*rgba); cc.fill()
def ease(u): u=min(max(u,0),1); return u*u*(3-2*u)
def ball(ctx,x,y,col,r=BR):
    g=cairo.RadialGradient(x-r*0.35,y-r*0.4,r*0.1,x,y,r)
    g.add_color_stop_rgb(0,min(1,col[0]*1.15+0.15),min(1,col[1]*1.15+0.15),min(1,col[2]*1.15+0.15))
    g.add_color_stop_rgb(1,col[0]*0.7,col[1]*0.7,col[2]*0.7)
    ctx.arc(x,y,r,0,6.283); ctx.set_source(g); ctx.fill()
bg=cairo.LinearGradient(0,0,0,H); bg.add_color_stop_rgb(0,0.11,0.11,0.13); bg.add_color_stop_rgb(1,0.04,0.04,0.05)
def curve_y(xc):
    sd=math.sqrt(ROWS)/2; v=N/(sd*math.sqrt(2*math.pi))*math.exp(-xc*xc/(2*sd*sd))
    return BIN_BOT-v/PER*LAYER-8
def popup(T,t0,t1,msg,y,size,col):
    if T<t0 or T>t1: return
    a=ease((T-t0)/0.25)*ease((t1-T)/0.3); sc=1+0.22*(1-ease((T-t0)/0.2))
    text(msg,W/2,y,int(size*sc),(*col,a),1,maxw=W-90)
def draw(f):
    T=f/FPS
    c.set_source(bg); c.paint()
    c.move_to(CX-150,380); c.line_to(CX-16,452); c.line_to(CX-16,470)
    c.move_to(CX+150,380); c.line_to(CX+16,452); c.line_to(CX+16,470)
    c.set_source_rgba(0.85,0.87,0.95,0.8); c.set_line_width(6); c.set_line_cap(1); c.stroke()
    rem=int((S['t0']>T).sum())
    fill=min(1,rem/300)
    if fill>0:
        hy=452-72*fill
        c.move_to(CX-16,452); c.line_to(CX-16-134*fill,hy); c.line_to(CX+16+134*fill,hy); c.line_to(CX+16,452); c.close_path()
        nxt=COLS[order[min(N-1,N-rem)]]
        c.set_source_rgba(*nxt,0.55); c.fill()
    for b in range(ROWS+2):
        x=CX+(b-ROWS/2-0.5)*DX
        c.move_to(x,BIN_TOP); c.line_to(x,BIN_BOT)
    c.move_to(CX-(ROWS/2+0.5)*DX,BIN_BOT); c.line_to(CX+(ROWS/2+0.5)*DX,BIN_BOT)
    c.set_source_rgba(0.75,0.78,0.88,0.35); c.set_line_width(3); c.stroke()
    new=np.where((~landed)&(S['tland']<=T))[0]
    for i in new: ball(pc,S['bx'][i],S['by'][i],COLS[i])
    landed[new]=True
    c.set_source_surface(pile,0,0); c.paint()
    gl=glow[max(0,f-2):f+1].sum(0)
    for n,(k,j) in enumerate(pegs):
        x=CX+(j-k/2)*DX; y=PY0+k*ROWH; a=min(1,gl[n]/4)
        if a>0:
            c.arc(x,y,PEGR+7,0,6.283); c.set_source_rgba(1,0.95,0.8,0.18*a); c.fill()
        c.arc(x,y,PEGR,0,6.283); c.set_source_rgb(0.62+0.38*a,0.64+0.34*a,0.72+0.2*a); c.fill()
    lo=np.searchsorted(S['t0'][order],T-3.0); hi=np.searchsorted(S['t0'][order],T)
    for i in order[lo:hi]:
        p=pos(S,i,T)
        if p: ball(c,p[0],p[1],COLS[i])
    text("1,300 BALLS · 14 ROWS OF PINS",W/2,200,64,(1,1,1,1),1)
    text("every bounce is a coin flip: left or right",W/2,262,38,(0.78,0.8,0.92,1),0,outline=False)
    popup(T,1.6,5.4,"WHAT SHAPE WILL THEY MAKE?",335,56,(1.0,0.9,0.4))
    popup(T,10.5,14.5,"NOBODY AIMS A SINGLE BALL…",335,54,(1.0,0.62,0.8))
    popup(T,17.0,21.2,"…SO WHY THIS SHAPE?",335,56,(0.6,0.85,1.0))
    dropped=int((S['t0']<=T).sum())
    text(f"DROPPED  {dropped:,} / {N:,}",W/2,1870,46,(1,1,1,0.95),1,outline=False)
    if T>=TCURVE:
        u=ease((T-TCURVE)/(TCURVE_END-TCURVE-0.4))
        xs=np.linspace(-(ROWS/2+0.5),(ROWS/2+0.5),240); xs=xs[:max(2,int(len(xs)*u))]
        c.move_to(CX+xs[0]*DX,curve_y(xs[0]))
        for xv in xs[1:]: c.line_to(CX+xv*DX,curve_y(xv))
        c.set_source_rgba(1,1,1,0.25); c.set_line_width(16); c.set_line_join(1); c.stroke_preserve()
        c.set_source_rgba(1,1,1,0.95); c.set_line_width(6); c.stroke()
        if u<1:
            xv=xs[-1]; c.arc(CX+xv*DX,curve_y(xv),11,0,6.283); c.set_source_rgb(1,1,1); c.fill()
    if T>=TCURVE_END-0.3:
        ab=ease((T-TCURVE_END+0.3)/0.4)
        x0,y0,w,h,r=120,600,W-240,290,40
        c.new_sub_path(); c.arc(x0+w-r,y0+r,r,-math.pi/2,0); c.arc(x0+w-r,y0+h-r,r,0,math.pi/2)
        c.arc(x0+r,y0+h-r,r,math.pi/2,math.pi); c.arc(x0+r,y0+r,r,math.pi,1.5*math.pi); c.close_path()
        c.set_source_rgba(0.03,0.03,0.04,0.82*ab); c.fill()
        a=ease((T-TCURVE_END+0.3)/0.35); sc=1+0.3*(1-ease((T-TCURVE_END+0.3)/0.25))
        text("THE BELL CURVE",W/2,700,int(104*sc),(1,0.9,0.4,a),1)
    if T>=TMSG:
        a=ease((T-TMSG)/0.4)
        text("1,300 random bounces →",W/2,790,46,(1,1,1,a),0)
        text("the same shape, every time",W/2,850,46,(1,1,1,a),0)
    if T>THOLD:
        c.set_source_rgba(0,0,0,ease((T-THOLD)/1.0)); c.paint()
if __name__=='__main__':
    if sys.argv[1]=='png':
        for fs in sys.argv[3:]:
            ff=int(float(fs)*FPS)
            for g in range(0,ff+1,3): draw(g)
            surf.write_to_png(f'{sys.argv[2]}/k_{fs}.png')
    else:
        p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgra','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
            '-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',sys.argv[1]],stdin=subprocess.PIPE)
        for f in range(NF):
            draw(f); p.stdin.write(bytes(surf.get_data()))
        p.stdin.close(); p.wait(); print('frames',NF)
