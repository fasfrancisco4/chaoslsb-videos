import numpy as np, cairo, subprocess, sys, math
from sim import *
S=simulate()
TDONE=float(S['ta'].max())+0.05
TREV=TDONE+0.15; THOLD=TREV+5.2; TEND=THOLD+1.0; NF=int(round(TEND*FPS))
DR=SP*0.46
surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H); c=cairo.Context(surf)
can=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H); cc=cairo.Context(can)
landed=np.zeros(N,bool)
ordA=np.argsort(S['ta']); taS=S['ta'][ordA]
def ease(u): u=min(max(u,0),1); return u*u*(3-2*u)
def text(s,x,y,size,rgba,weight=1,outline=True,maxw=W-110):
    c.select_font_face("Inter",0,weight); c.set_font_size(size); e=c.text_extents(s)
    if e.width>maxw: size*=maxw/e.width; c.set_font_size(size); e=c.text_extents(s)
    c.move_to(x-e.width/2-e.x_bearing,y); c.text_path(s)
    if outline:
        c.set_source_rgba(0,0,0,0.55*rgba[3]); c.set_line_width(8); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgba); c.fill()
def dot(ctx,x,y,col,r=DR,a=1):
    ctx.arc(x,y,r,0,6.283); ctx.set_source_rgba(*col,a); ctx.fill()
    ctx.arc(x-r*0.3,y-r*0.3,r*0.35,0,6.283); ctx.set_source_rgba(1,1,1,0.18*a); ctx.fill()
bg=cairo.LinearGradient(0,0,0,H); bg.add_color_stop_rgb(0,0.09,0.07,0.11); bg.add_color_stop_rgb(1,0.05,0.04,0.07)
def popup(T,t0,t1,msg,y,size,col):
    if T<t0 or T>t1: return
    a=ease((T-t0)/0.25)*ease((t1-T)/0.3); sc=1+0.22*(1-ease((T-t0)/0.2))
    text(msg,W/2,y,int(size*sc),(*col,a))
SUN=(GX0+0.62*NC*SP-SP/2, GY0+0.52*NR*SP-SP/2)
def draw(f):
    T=f/FPS
    c.set_source(bg); c.paint()
    # canvas frame + empty slots
    x0=GX0-SP/2-10; y0=GY0-SP/2-10; gw=NC*SP+20; gh=NR*SP+20
    c.rectangle(x0,y0,gw,gh); c.set_source_rgb(0.93,0.90,0.84); c.fill_preserve()
    c.set_source_rgba(0.9,0.85,1,0.18); c.set_line_width(3); c.stroke()
    if T<TREV:
        for r in range(0,NR):
            for k in range(NC):
                pass
    # landed dots into canvas layer with splash
    new=np.where((~landed)&(S['ta']<=T))[0]
    for i in new: dot(cc,S['tx'][i],S['ty'][i],S['col'][i])
    landed[new]=True
    if T<TREV:
        c.set_source_surface(can,0,0); c.paint()
        lo=np.searchsorted(taS,T-0.2); hi=np.searchsorted(taS,T)
        for i in ordA[lo:hi]:
            u=(T-S['ta'][i])/0.2
            c.arc(S['tx'][i],S['ty'][i],DR*(1+1.6*u),0,6.283); c.set_source_rgba(*S['col'][i],0.5*(1-u)); c.set_line_width(3); c.stroke()
            dot(c,S['tx'][i],S['ty'][i],S['col'][i],DR*(1+0.5*(1-u)))
    else:
        # reveal ripple from the sun
        tt=T-TREV
        d=np.hypot(S['tx']-SUN[0],S['ty']-SUN[1]); wave=np.exp(-((d-900*tt)/90)**2)
        for i in range(N):
            w=wave[i]; col=S['col'][i]
            if w>0.02: col=tuple(min(1,x+0.35*w) for x in col)
            dot(c,S['tx'][i],S['ty'][i],col,DR*(1+0.45*w))
    # flying drops
    m=(S['tl']<=T)&(S['ta']>T)
    for i in np.where(m)[0]:
        x,y=fpos(S,i,T); col=S['col'][i]
        c.arc(x,y,DR*0.9,0,6.283); c.set_source_rgba(*col,0.35); c.set_line_width(6); c.stroke()
        dot(c,x,y,col,DR*0.82)
    # cannon aimed at newest drop
    idx=np.where(S['tl']<=T)[0]
    if len(idx) and T<TREV:
        j=idx[-1]; ang=math.atan2(-S['vy'][j],S['vx'][j]); col=S['col'][j]
    else: ang=-math.pi/2; col=(1,0.65,0.3)
    c.save(); c.translate(*NOZ); c.rotate(ang)
    c.rectangle(-4,-15,56,30); c.set_source_rgb(0.86,0.84,0.92); c.fill()
    c.rectangle(46,-17,12,34); c.set_source_rgb(*col); c.fill()
    c.restore()
    c.arc(NOZ[0],NOZ[1]+6,30,math.pi,2*math.pi); c.close_path(); c.set_source_rgb(0.3,0.27,0.38); c.fill()
    # texts
    if T<TREV:
        text("2,016 PAINT DROPS · 1 CANNON",W/2,118,62,(1,1,1,1))
        text("every drop knows exactly where to land",W/2,178,36,(0.85,0.8,0.95,1),0,outline=False)
        popup(T,1.0,6.0,"WHAT WILL IT PAINT?",280,72,(1.0,0.75,0.35))
        popup(T,10.5,14.5,"GUESSED IT YET?",280,72,(1.0,0.45,0.6))
        popup(T,17.0,TDONE,"FINAL STROKES…",280,72,(0.6,0.8,1.0))
    else:
        tt=T-TREV; a=ease(tt/0.35); sc=1+0.3*(1-ease(tt/0.25))
        text("SUNSET BALLOON RIDE",W/2,150,int(92*sc),(1,0.82,0.45,a))
        a2=ease((tt-0.9)/0.4)
        text("2,016 drops · 0 misses",W/2,240,48,(1,1,1,a2),0)
    done=int((S['ta']<=T).sum())
    text(f"PAINTED  {done:,} / {N:,}",W/2,1900,40,(1,1,1,0.92),1,outline=False)
    if T>THOLD: c.set_source_rgba(0,0,0,ease((T-THOLD)/1.0)); c.paint()
if __name__=='__main__':
    if sys.argv[1]=='png':
        for fs in sys.argv[3:]:
            ff=int(float(fs)*FPS)
            for g in range(0,ff+1): 
                T=g/FPS
                if g==ff: draw(g)
                else:
                    new=np.where((~landed)&(S['ta']<=T))[0]
                    for i in new: dot(cc,S['tx'][i],S['ty'][i],S['col'][i])
                    landed[new]=True
            surf.write_to_png(f'{sys.argv[2]}/k_{fs}.png')
    else:
        p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgra','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
            '-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',sys.argv[1]],stdin=subprocess.PIPE)
        for f in range(NF):
            draw(f); p.stdin.write(bytes(surf.get_data()))
        p.stdin.close(); p.wait(); print('frames',NF,TEND)
