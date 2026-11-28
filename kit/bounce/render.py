import numpy as np, cairo, subprocess, sys, math, colorsys
from sim import *
S=simulate()
TD=S['done']; HOLD=5.0; TEND=TD+HOLD; NF=int(TEND*FPS)
B=S['bounces']; NB=len(B)
BG0=(0.035,0.07,0.13); BG1=(0.01,0.02,0.045)
stops=[(0.0,(0.35,1.0,0.80)),(0.35,(0.25,0.80,1.0)),(0.7,(1.0,0.80,0.30)),(1.0,(1.0,0.45,0.45))]
def grad(x):
    for (a,ca),(b,cb) in zip(stops,stops[1:]):
        if x<=b:
            u=(x-a)/(b-a); return tuple(ca[i]+(cb[i]-ca[i])*u for i in range(3))
    return stops[-1][1]
surf=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H); c=cairo.Context(surf)
web=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H); cw=cairo.Context(web); cw.set_line_cap(1)
bg=cairo.LinearGradient(0,0,0,H); bg.add_color_stop_rgb(0,*BG0); bg.add_color_stop_rgb(1,*BG1)
glow=cairo.RadialGradient(CX,CY,100,CX,CY,800); glow.add_color_stop_rgba(0,0.1,0.35,0.45,0.25); glow.add_color_stop_rgba(1,0.1,0.35,0.45,0)
rng=np.random.default_rng(11)
stars=[(rng.uniform(0,W),rng.uniform(0,H),rng.uniform(0.6,2.0),rng.uniform(0.1,0.4),rng.uniform(0,6.28)) for _ in range(140)]
burst=[(rng.uniform(0,6.283),rng.uniform(150,900),rng.uniform(0.6,1.6),grad(rng.uniform(0,1))) for _ in range(160)]
def text(s,y,size,rgba,weight=1):
    c.select_font_face("Inter",0,weight); c.set_font_size(size); e=c.text_extents(s)
    if e.width>W-100: size*=(W-100)/e.width; c.set_font_size(size); e=c.text_extents(s)
    c.move_to(W/2-e.width/2-e.x_bearing,y)
    c.text_path(s); c.set_source_rgba(0,0,0,0.5*rgba[3]); c.set_line_width(10); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgba); c.fill()
drawn=0
def frame(f):
    global drawn
    t=f/FPS
    fi=min(f,len(S['frames'])-1)
    x,y,mult,nb=S['frames'][fi]
    # add new chords to web
    while drawn<nb:
        k=drawn
        if k>0:
            col=grad(k/(NB-1)); x0,y0=B[k-1][1],B[k-1][2]; x1,y1=B[k][1],B[k][2]
            cw.set_source_rgba(*col,0.16); cw.set_line_width(9); cw.move_to(x0,y0); cw.line_to(x1,y1); cw.stroke()
            cw.set_source_rgba(*col,0.85); cw.set_line_width(2.6); cw.move_to(x0,y0); cw.line_to(x1,y1); cw.stroke()
        drawn+=1
    c.set_source(bg); c.paint(); c.set_source(glow); c.paint()
    for (sx,sy,sr,sa,ph) in stars:
        c.set_source_rgba(0.8,0.95,1,sa*(0.6+0.4*math.sin(t*1.3+ph))); c.arc(sx,sy,sr,0,6.29); c.fill()
    end=t>TD; de=t-TD
    # web (glows brighter at end)
    if end:
        c.save(); c.translate(CX,CY); c.rotate(0.05*de*de); c.translate(-CX,-CY)
        c.set_source_surface(web,0,0); c.paint_with_alpha(1.0)
        a2=min(1,de*1.5)*0.5*(0.8+0.2*math.sin(de*4))
        c.set_operator(cairo.OPERATOR_ADD); c.set_source_surface(web,0,0); c.paint_with_alpha(a2); c.set_operator(cairo.OPERATOR_OVER)
        c.restore()
    else:
        c.set_source_surface(web,0,0); c.paint()
    # rim
    hit=max([0]+[1-(t-b[0])/0.2 for b in B[max(0,nb-6):nb] if 0<=t-b[0]<0.2])
    rc=grad(nb/(NB-1)) if nb>0 else stops[0][1]
    c.set_source_rgba(*rc,0.15+0.35*hit); c.set_line_width(26+18*hit); c.arc(CX,CY,RC+8,0,6.29); c.stroke()
    c.set_source_rgba(0.9,0.98,1,0.9); c.set_line_width(6); c.arc(CX,CY,RC+8,0,6.29); c.stroke()
    for b in B[max(0,nb-6):nb]:
        dt=t-b[0]
        if 0<=dt<0.35:
            a=1-dt/0.35; c.set_source_rgba(1,1,1,0.8*a); c.set_line_width(4); c.arc(b[1],b[2],10+70*dt/0.35,0,6.29); c.stroke()
    if not end:
        # live string from last bounce to ball
        if nb>0:
            col=grad(nb/(NB-1)); c.set_source_rgba(*col,0.45); c.set_line_width(2); c.move_to(B[nb-1][1],B[nb-1][2]); c.line_to(x,y); c.stroke()
        col=grad(nb/(NB-1))
        pts=[q for L in S['subs'][max(0,fi-2):fi+1] for q in L]
        c.set_line_cap(1); c.set_line_join(1)
        if len(pts)>1:
            for k in range(1,len(pts)):
                a=k/len(pts); c.set_source_rgba(*col,0.5*a); c.set_line_width(2*BR*(0.3+0.7*a))
                c.move_to(*pts[k-1]); c.line_to(*pts[k]); c.stroke()
        g=cairo.RadialGradient(x,y,0,x,y,BR*3.4); g.add_color_stop_rgba(0,*col,0.6); g.add_color_stop_rgba(1,*col,0)
        c.set_source(g); c.arc(x,y,BR*3.4,0,6.29); c.fill()
        c.set_source_rgb(1,0.98,0.94); c.arc(x,y,BR,0,6.29); c.fill()
    else:
        bx,by=B[-1][1],B[-1][2]
        if de<0.25:
            c.set_source_rgba(1,1,1,0.6*(1-de/0.25)); c.paint()
        for (a,sp,life,col) in burst:
            if de<life:
                r=sp*de*(1-0.35*de/life); al=1-de/life
                c.set_source_rgba(*col,al); c.arc(bx+math.cos(a)*r,by+math.sin(a)*r+120*de*de,4*al+1.5,0,6.29); c.fill()
    # texts
    if t<3.4:
        a=min(1,t*5,(3.4-t)*3); text("EVERY BOUNCE: +3% SPEED",260,70,(0.92,1,0.97,a))
        text("each hit draws a line",350,46,(0.6,0.95,0.9,a*0.9),0)
    tq=B[45][0]
    if tq<t<TD:
        u=t-tq; sc=1+0.05*math.sin(u*8)
        text("WHAT WILL 100 BOUNCES DRAW?",280,int(84*sc),(1,0.85,0.35,min(1,u*4)))
    if end:
        sc=min(1,de*4)
        text("100 BOUNCES",270,int(120*(0.6+0.4*sc)),(1,0.95,0.75,sc))
        text(f"now {B[-1][3]:.1f}× faster than the start",360,46,(1,0.85,0.7,min(1,de*2)),0)
    # counter
    text("BOUNCES",1590,38,(0.7,0.95,0.9,0.8),0)
    pulse=hit
    text(str(nb),1715,int(110*(1+0.12*pulse)),(1,1,1,1) if nb<NB else (1,0.85,0.35,1))
    text(f"speed ×{mult:.2f}",1790,44,(0.6,0.9,1,0.85),0)
    fo=max(0,(t-(TEND-1.0))/1.0)
    if fo>0: c.set_source_rgba(0,0,0,min(1,fo)); c.paint()
    return surf.get_data()
if __name__=="__main__":
    if sys.argv[1]=="keys":
        keys=[int(float(x)*FPS) for x in sys.argv[2:]]
        for f in range(max(keys)+1):
            frame(f)
            if f in keys: surf.write_to_png(f"/tmp/claude-0/bk_{f}.png")
    else:
        out=sys.argv[2]
        pr=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgra","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
            "-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
        for f in range(NF): pr.stdin.write(bytes(frame(f)))
        pr.stdin.close(); pr.wait(); print("frames",NF,TEND)
