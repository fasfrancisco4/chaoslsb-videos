import numpy as np, cairo, subprocess, sys, math
from sim import *
S=simulate()
N=S['N']; FR=S['frames']; RH=S['rh']; EATS=S['eats']
TL=float(S['eat_t'].max()); FL=len(FR)-1
TR=TL+0.9; DR=3.6; THOLD=TR+DR; TEND=THOLD+2.2; NF=int(TEND*FPS)
stops=[(0.62,1.0,0.42),(0.22,0.95,0.80),(0.30,0.58,1.0),(0.66,0.42,1.0),(1.0,0.38,0.74)]
def grad(u):
    u=u*(len(stops)-1); i=min(int(u),len(stops)-2); f=u-i
    return tuple(stops[i][k]*(1-f)+stops[i+1][k]*f for k in range(3))
COL=[grad(u) for u in S['row']]
# group dots by quantized color for faster drawing
Q=24; qi=np.minimum((S['row']*Q).astype(int),Q-1); QCOL=[grad((q+0.5)/Q) for q in range(Q)]
surf=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H); c=cairo.Context(surf)
out=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H); o=cairo.Context(out)
bg=cairo.LinearGradient(0,0,0,H); bg.add_color_stop_rgb(0,0.05,0.03,0.12); bg.add_color_stop_rgb(1,0.01,0.01,0.04)
eatcum=np.cumsum(EATS)
c.set_source(bg); c.paint()
def text(s,y,size,rgba,weight=1):
    o.select_font_face("Inter",0,weight); o.set_font_size(size); e=o.text_extents(s)
    if e.width>W-110: size*=(W-110)/e.width; o.set_font_size(size); e=o.text_extents(s)
    o.move_to(W/2-e.width/2-e.x_bearing,y); o.text_path(s)
    o.set_source_rgba(0,0,0,0.5*rgba[3]); o.set_line_width(10); o.set_line_join(1); o.stroke_preserve()
    o.set_source_rgba(*rgba); o.fill()
def state(t):
    """returns sim frame index (float), phase"""
    if t<=TL: return min(t*FPS,FL),'eat'
    if t<TR: return FL,'pause'
    if t<THOLD:
        u=(t-TR)/DR; e=u*u*(3-2*u); return FL*(1-e),'rewind'
    return 0,'hold'
def frame(f):
    t=f/FPS; fi,ph=state(t); i0=int(round(fi))
    P=FR[i0]
    if ph in('rewind','hold'):
        dead=S['eat_t']<fi/FPS-1e-6
    else:
        dead=S['eat_t']<t-1e-6
    left=N-int(dead.sum())
    # trails
    c.set_source(bg); c.paint_with_alpha(0.42 if ph!='hold' else 0.6)
    for q in range(Q):
        m=(qi==q)&~dead
        if not m.any(): continue
        c.set_source_rgb(*QCOL[q])
        for x,y in P[m]:
            c.arc(x,y,4.3,0,6.2832); c.new_sub_path()
        c.fill()
    o.set_source_surface(surf); o.paint()
    # black hole
    rh=RH[min(i0,FL)]
    if ph=='pause':
        u=(t-TL)/(TR-TL); rh=rh*(1+0.25*math.sin(u*math.pi*3)*(1-u))
    if ph=='hold': rh=0
    if ph=='rewind': rh*= min(1,(1-(t-TR)/DR)*6)
    if rh>1:
        k0=max(0,i0-6); rate=EATS[k0:i0+1].sum()/7 if ph=='eat' else 0
        gl=min(1,0.25+rate/12)
        g=cairo.RadialGradient(CX,CY,rh*0.8,CX,CY,rh*4.2)
        g.add_color_stop_rgba(0,1.0,0.80,0.55,0.55*gl); g.add_color_stop_rgba(0.35,0.85,0.45,0.95,0.22*gl); g.add_color_stop_rgba(1,0.5,0.3,0.9,0)
        o.set_source(g); o.arc(CX,CY,rh*4.2,0,6.2832); o.fill()
        o.set_source_rgb(0,0,0); o.arc(CX,CY,rh,0,6.2832); o.fill()
        o.set_source_rgba(1,0.93,0.82,0.9); o.set_line_width(3); o.arc(CX,CY,rh+1.5,0,6.2832); o.stroke()
    if ph=='pause':
        u=(t-TL)/(TR-TL)
        if u>0.7:
            a=(u-0.7)/0.3; o.set_source_rgba(1,1,1,0.85*a); o.paint()
    if ph=='rewind' and t-TR<0.25:
        o.set_source_rgba(1,1,1,0.85*(1-(t-TR)/0.25)); o.paint()
    # texts
    if t<3.0:
        a=min(1,t*5+0.6,(3.0-t)*3)
        text("2,268 DOTS",195,120,(1,1,1,a)); text("vs one hungry black hole",285,52,(0.85,0.8,1,a*0.95),0)
    if ph=='eat' and left<=70:
        tt=t-(eatcum<=N-71).sum()/FPS; a=min(1,tt*4); sc=1+0.05*math.sin(tt*7)
        text("WHAT HAPPENS",200,int(92*sc),(1,0.86,0.45,a)); text("AFTER THE LAST ONE?",295,int(78*sc),(1,0.86,0.45,a))
    if ph=='rewind':
        a=min(1,(t-TR)*5)
        o.set_source_rgba(1,1,1,a)
        for dx in (0,70):   # rewind icon
            x0=W/2+20-dx; o.move_to(x0,200); o.line_to(x0-62,240); o.line_to(x0,280); o.close_path(); o.fill()
        text("REWIND",390,96,(1,1,1,a))
    if ph=='hold':
        a=min(1,(t-THOLD)*4)
        text("NOTHING LOST.",195,110,(1,0.95,0.7,a)); text("every single dot is back",285,52,(0.85,0.8,1,a*0.95),0)
    # counter
    text("DOTS LEFT",1640,40,(0.85,0.8,1,0.75),0)
    recent=EATS[max(0,i0-3):i0+1].sum() if ph=='eat' else 0
    col=(1,1,1,1) if left>70 else (1,0.86,0.45,1)
    text(f"{left:,}",1770,int(116*(1+min(0.2,recent*0.01))),col)
    fo=max(0,(t-(TEND-1.0))/1.0)
    if fo>0: o.set_source_rgba(0,0,0,min(1,fo)); o.paint()
    return out.get_data()
if __name__=="__main__":
    if sys.argv[1]=="keys":
        for tk in map(float,sys.argv[3:]):
            f=int(tk*FPS)
            for ff in range(max(0,f-12),f+1): frame(ff)
            out.write_to_png(f"{sys.argv[2]}/key_{tk}.png")
    else:
        dst=sys.argv[2]
        pr=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgra","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
            "-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",dst],stdin=subprocess.PIPE)
        for f in range(NF): pr.stdin.write(bytes(frame(f)))
        pr.stdin.close(); pr.wait(); print("frames",NF,TEND,TL)
