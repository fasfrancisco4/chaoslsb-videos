import numpy as np, cairo, subprocess, sys, math
from sim import *
REC=60
S=simulate(2,vs=0.7,grav=12,rmax=95,maxt=24.1,rec=REC,sub=2)
FR=S['frames']; EV=S['events']; SP=S['splits']
TLIM=24.0; SLOW0=22.5; SLOWK=2.0
TSLOW_END=SLOW0+(TLIM-SLOW0)*SLOWK      # 25.5
THOLD=TSLOW_END+3.1; TEND=THOLD+1.0; NF=int(round(TEND*FPS))
NAMES=['CORAL','GOLD','LILAC','AQUA']
COL=[(1.0,0.42,0.36),(1.0,0.78,0.27),(0.71,0.55,1.0),(0.25,0.82,0.88)]
def simt(T):
    if T<SLOW0: return T
    if T<TSLOW_END: return SLOW0+(T-SLOW0)/SLOWK
    return TLIM
def fidx(s): return min(int(round(s*REC)),len(FR)-1)
def shares_at(s):
    sh=shares(FR[fidx(s)]); return sh/sh.sum()
FINAL=shares_at(TLIM); WIN=int(FINAL.argmax())
surf=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H); c=cairo.Context(surf)
bg=cairo.LinearGradient(0,0,0,H); bg.add_color_stop_rgb(0,0.07,0.17,0.15); bg.add_color_stop_rgb(1,0.02,0.07,0.06)
def rrect(x,y,w,h,rad):
    c.new_sub_path(); c.arc(x+w-rad,y+rad,rad,-math.pi/2,0); c.arc(x+w-rad,y+h-rad,rad,0,math.pi/2)
    c.arc(x+rad,y+h-rad,rad,math.pi/2,math.pi); c.arc(x+rad,y+rad,rad,math.pi,1.5*math.pi); c.close_path()
def text(s,x,y,size,rgba,weight=1,anchor='c',outline=True,maxw=W-120):
    c.select_font_face("Inter",0,weight); c.set_font_size(size); e=c.text_extents(s)
    if e.width>maxw: size*=maxw/e.width; c.set_font_size(size); e=c.text_extents(s)
    ox={'c':e.width/2,'l':0,'r':e.width}[anchor]
    c.move_to(x-ox-e.x_bearing,y); c.text_path(s)
    if outline:
        c.set_source_rgba(0,0,0,0.45*rgba[3]); c.set_line_width(9); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgba); c.fill()
def ease(u): u=min(max(u,0),1); return u*u*(3-2*u)
def popin(T,t0,t1):
    if T<t0 or T>t1: return 0,1
    a=ease((T-t0)/0.25)*ease((t1-T)/0.3); sc=1+0.25*(1-ease((T-t0)/0.2)); return a,sc
# dot grid for arena
grid=[(x,y) for x in range(X0+30,X1,58) for y in range(Y0+30,Y1,58)]
def draw(f):
    T=f/FPS; s=simt(T); F=FR[fidx(s)]; x,y,r,col,al,last=F
    c.set_source(bg); c.paint()
    # arena
    rrect(X0-14,Y0-14,2*HS+28,2*HS+28,46); c.set_source_rgb(0.09,0.24,0.21); c.fill_preserve()
    c.set_source_rgba(0.55,0.9,0.78,0.35); c.set_line_width(5); c.stroke()
    c.set_source_rgba(0.6,1,0.85,0.07)
    for gx,gy in grid: c.arc(gx,gy,3,0,6.283); c.new_sub_path()
    c.fill()
    ended=T>=TSLOW_END
    # split rings
    for (ts,sx,sy,sr,sc) in SP:
        u=(s-ts)/0.45
        if 0<=u<1:
            c.arc(sx,sy,sr*(0.6+1.1*ease(u)),0,6.283); c.set_source_rgba(*COL[sc],0.8*(1-u)); c.set_line_width(10*(1-u)+1); c.stroke()
    idx=np.where(al)[0]; idx=idx[np.argsort(r[idx])]
    for i in idx:
        cc=COL[col[i]]; ri=r[i]
        dim=1.0
        if ended and col[i]!=WIN: dim=1-0.65*ease((T-TSLOW_END-0.4)/0.6)
        g=cairo.RadialGradient(x[i]-ri*0.35,y[i]-ri*0.4,ri*0.1,x[i],y[i],ri)
        k=[v*dim+0.10*(1-dim) for v in cc]
        g.add_color_stop_rgb(0,min(1,k[0]*1.18+0.08),min(1,k[1]*1.18+0.08),min(1,k[2]*1.18+0.08)); g.add_color_stop_rgb(1,k[0]*0.78,k[1]*0.78,k[2]*0.78)
        c.arc(x[i],y[i],ri,0,6.283); c.set_source(g); c.fill()
        age=s-last[i]
        if 0<=age<0.3 and not ended:
            c.arc(x[i],y[i],ri+3+6*age/0.3,0,6.283); c.set_source_rgba(1,1,1,0.55*(1-age/0.3)); c.set_line_width(3); c.stroke()
        if ended and col[i]==WIN:
            p=0.5+0.5*math.sin((T-TSLOW_END)*7)
            c.arc(x[i],y[i],ri+4+3*p,0,6.283); c.set_source_rgba(1,0.95,0.85,0.55*ease((T-TSLOW_END-0.3)/0.4)); c.set_line_width(4); c.stroke()
    # title
    text("BIGGER EATS SMALLER",W/2,215,84,(1,1,1,1),1)
    text("4 colors  ·  24 seconds  ·  most area wins",W/2,285,40,(0.75,0.95,0.88,1),0,outline=False)
    # timer pill
    rem=max(0.0,TLIM-s)
    ts=f"{rem:0.1f}" if rem<5 else f"{int(math.ceil(rem-1e-9))}"
    urgent=rem<5 and not ended
    pw=230; rrect(W/2-pw/2,395,pw,92,46)
    c.set_source_rgb(*( (0.85,0.2,0.2) if urgent else (0.05,0.12,0.11))); c.fill_preserve()
    c.set_source_rgba(1,1,1,0.5); c.set_line_width(3); c.stroke()
    text(ts+" s",W/2,462,58,(1,1,1,1),1,outline=False)
    # popups (left/right of timer would crowd: put them just under subtitle)
    for (t0,t1,msg,clr) in ((3.4,6.6,"TOO BIG?  IT BURSTS!",(1,0.88,0.5,1)),
                            (15.2,19.2,"WHO LEADS WHEN THE CLOCK HITS 0?",(1,1,1,1)),
                            (SLOW0,TSLOW_END,"FINAL SECONDS  ·  SLOW MOTION",(1,0.75,0.7,1))):
        a,sc=popin(T,t0,t1)
        if a>0:
            text(msg,W/2,360,int(46*sc),(clr[0],clr[1],clr[2],a),1,maxw=W-90)
    # share bar
    sh=shares_at(s) if not ended else FINAL
    bx,by,bw,bh=X0-14,1488,2*HS+28,30
    rrect(bx,by,bw,bh,15); c.save(); c.clip()
    cx0=bx
    for k in range(4):
        wk=bw*sh[k]; c.rectangle(cx0,by,wk,bh); c.set_source_rgb(*COL[k]); c.fill(); cx0+=wk
    c.restore()
    lead=int(sh.argmax())
    for k in range(4):
        lx=bx+bw*(k+0.5)/4; ly=1590
        if k==lead and sh[k]>0:
            rrect(lx-112,1534,224,82,20); c.set_source_rgba(*COL[k],0.22); c.fill()
        c.arc(lx-80,ly-16,13,0,6.283); c.set_source_rgb(*COL[k]); c.fill()
        text(f"{sh[k]*100:0.0f}%",lx+12,ly,46,(1,1,1,1 if sh[k]>0 else 0.35),1,outline=False)
    # finale
    if ended:
        u=T-TSLOW_END
        if u<0.35: c.set_source_rgba(1,1,1,0.7*(1-u/0.35)); c.paint()
        a=ease((u-0.3)/0.35); sc=1+0.3*(1-ease((u-0.3)/0.25))
        if a>0:
            rrect(110,CY-150,W-220,250,40); c.set_source_rgba(0.02,0.06,0.05,0.72*a); c.fill()
            text(f"{NAMES[WIN]} WINS!",W/2,CY-30,int(118*sc),(*COL[WIN],a),1)
            text(f"{FINAL[WIN]*100:0.0f}% of the box  ·  lead stolen in the last 0.2 s",W/2,CY+50,38,(1,1,1,a),0,outline=False,maxw=W-280)
    if T>THOLD:
        c.set_source_rgba(0,0,0,ease((T-THOLD)/1.0)); c.paint()
if __name__=='__main__':
    if sys.argv[1]=='png':
        for fs in sys.argv[2:]:
            draw(int(float(fs)*FPS)); surf.write_to_png(f'/tmp/claude-0/-home-claude-chaoslsb-videos/a6ba875d-93f0-5960-850b-4abc8a7bd030/scratchpad/k_{fs}.png')
    else:
        p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgra','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
            '-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',sys.argv[1]],stdin=subprocess.PIPE)
        for f in range(NF):
            draw(f); p.stdin.write(bytes(surf.get_data()))
        p.stdin.close(); p.wait(); print('frames',NF)
