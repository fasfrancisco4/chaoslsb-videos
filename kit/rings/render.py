import numpy as np, cairo, subprocess, sys, math
from sim import *
SEED,GAP=67,1.1
ESC_HOLD=4.2
S=simulate(SEED,gap=GAP,T=40)
TEND=S['escaped']+ESC_HOLD
NF=int(TEND*FPS)
R=S['R']; nr=S['nr']; br=S['br']
pal=[(1.00,0.42,0.38),(1.00,0.55,0.30),(1.00,0.70,0.25),(1.00,0.82,0.30),(0.98,0.60,0.45),(0.97,0.40,0.55),
     (0.93,0.30,0.65),(0.82,0.28,0.75),(0.68,0.32,0.85),(0.55,0.38,0.95),(0.45,0.50,1.00),(0.40,0.70,1.00)]
breaks={e[2]:e[0] for e in S['events'] if e[1]=='break'}
bounces=[e for e in S['events'] if e[1]=='bounce']
rng=np.random.default_rng(5)
# shards per ring
shards={}
for i,tb in breaks.items():
    gc=S['ph0'][i]+S['w'][i]*tb; L=[]
    n=30; span=2*np.pi-GAP
    for k in range(n):
        a0=gc+GAP/2+span*k/n; a1=a0+span/n*0.85; am=(a0+a1)/2
        sp=rng.uniform(150,420)
        L.append(dict(a0=a0,a1=a1,am=am,vx=math.cos(am)*sp+rng.normal(0,40),vy=math.sin(am)*sp-rng.uniform(50,250),om=rng.normal(0,6)))
    shards[i]=L
sparks=[]
for i,tb in breaks.items():
    for k in range(40):
        a=rng.uniform(0,2*np.pi); sp=rng.uniform(200,700)
        sparks.append((tb,i,CX+math.cos(a)*R[i],CY+math.sin(a)*R[i],math.cos(a)*sp,math.sin(a)*sp,rng.uniform(0.5,1.1)))
conf=[]
te=S['escaped']
for k in range(220):
    conf.append((rng.uniform(0,W),rng.uniform(-400,-20),rng.normal(0,60),rng.uniform(250,520),rng.uniform(0,6.28),rng.normal(0,8),pal[k%12],rng.uniform(10,22)))
surf=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H); c=cairo.Context(surf)
bg=cairo.LinearGradient(0,0,0,H); bg.add_color_stop_rgb(0,0.14,0.05,0.17); bg.add_color_stop_rgb(1,0.04,0.015,0.06)
glow=cairo.RadialGradient(CX,CY,50,CX,CY,700); glow.add_color_stop_rgba(0,0.55,0.20,0.45,0.30); glow.add_color_stop_rgba(1,0.55,0.20,0.45,0)
def text(s,y,size,rgba,weight=1):
    c.select_font_face("Inter",0,weight); c.set_font_size(size); e=c.text_extents(s)
    if e.width>W-100: size*=(W-100)/e.width; c.set_font_size(size); e=c.text_extents(s)
    c.move_to(W/2-e.width/2-e.x_bearing,y)
    c.text_path(s); c.set_source_rgba(0,0,0,0.45*rgba[3]); c.set_line_width(10); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgba); c.fill()
trail=[]
def frame(f):
    t=f/FPS
    fi=min(f,len(S['frames'])-1)
    p,v,alive,cur=S['frames'][fi]
    c.set_source(bg); c.paint(); c.set_source(glow); c.paint()
    # rings
    c.set_line_cap(1)
    for i in range(nr):
        if not alive[i]: continue
        gc=S['ph0'][i]+S['w'][i]*t
        hit=max([0]+[1-(t-e[0])/0.25 for e in bounces if e[2]==i and 0<=t-e[0]<0.25])
        col=pal[i]; lw=10
        a0=gc+GAP/2; a1=gc-GAP/2+2*np.pi
        c.set_source_rgba(*col,0.18+0.3*hit); c.set_line_width(lw+16+10*hit); c.arc(CX,CY,R[i],a0,a1); c.stroke()
        bri=0.35*hit
        c.set_source_rgb(*(min(1,x+bri) for x in col)); c.set_line_width(lw); c.arc(CX,CY,R[i],a0,a1); c.stroke()
    # shards
    for i,L in shards.items():
        dt=t-breaks[i]
        if dt<0 or dt>1.8: continue
        al=max(0,1-dt/1.8)
        for s in L:
            ox=s['vx']*dt; oy=s['vy']*dt+0.5*900*dt*dt
            c.save(); mx=CX+math.cos(s['am'])*R[i]+ox; my=CY+math.sin(s['am'])*R[i]+oy
            c.translate(mx,my); c.rotate(s['om']*dt); c.translate(-CX-math.cos(s['am'])*R[i],-CY-math.sin(s['am'])*R[i])
            c.set_source_rgba(*pal[i],al); c.set_line_width(10); c.arc(CX,CY,R[i],s['a0'],s['a1']); c.stroke(); c.restore()
    for (tb,i,x,y,vx,vy,life) in sparks:
        dt=t-tb
        if 0<=dt<life:
            al=1-dt/life; c.set_source_rgba(1,0.95,0.8,al); c.arc(x+vx*dt,y+vy*dt+300*dt*dt,3.5*al+1,0,6.29); c.fill()
    # ball + trail
    trail.append(p.copy()); del trail[:-16]
    bc=pal[min(cur,nr-1)]
    for k,q in enumerate(trail[:-1]):
        a=(k+1)/len(trail); c.set_source_rgba(*bc,0.35*a); c.arc(q[0],q[1],br*(0.4+0.6*a),0,6.29); c.fill()
    g=cairo.RadialGradient(p[0],p[1],0,p[0],p[1],br*3.2); g.add_color_stop_rgba(0,*bc,0.6); g.add_color_stop_rgba(1,*bc,0)
    c.set_source(g); c.arc(p[0],p[1],br*3.2,0,6.29); c.fill()
    c.set_source_rgb(1,0.97,0.92); c.arc(p[0],p[1],br,0,6.29); c.fill()
    # confetti
    if t>te:
        dt=t-te
        for (x,y,vx,vy,a,om,col,sz) in conf:
            yy=y+vy*dt; xx=x+vx*dt+30*math.sin(dt*3+a)
            if yy>H+30: continue
            c.save(); c.translate(xx,yy); c.rotate(a+om*dt); c.scale(1,abs(math.cos(dt*5+a))+0.15)
            c.set_source_rgb(*col); c.rectangle(-sz/2,-sz/4,sz,sz/2); c.fill(); c.restore()
    # text
    left=nr-cur
    if t<3.2:
        a=min(1,t*4,(3.2-t)*3); text("12 RINGS. ONE TINY BALL.",250,72,(1,0.96,0.9,a))
        text("can it break out?",340,48,(1,0.8,0.7,a*0.9),0)
    if left==1 and t<te:
        tt=t-breaks[nr-2]; sc=1+0.06*math.sin(tt*7)
        text("WILL IT ESCAPE?",270,int(96*sc),(1,0.88,0.35,min(1,tt*4)))
    if t>=te:
        dt=t-te; sc=min(1,dt*5)
        text("FREE!",300,int(170*(0.6+0.4*sc)),(1,0.95,0.6,sc))
        text("all 12 rings broken",400,52,(1,0.85,0.75,min(1,dt*2)),0)
    # counter
    c.select_font_face("Inter",0,1)
    text("RINGS LEFT",1600,40,(1,0.8,0.75,0.75),0)
    pulse=max([0]+[1-(t-tb)/0.3 for tb in breaks.values() if 0<=t-tb<0.3])
    text(str(left),1730,int(120*(1+0.25*pulse)),(1,1,1,1) if left>1 else (1,0.88,0.35,1))
    # fade
    fo=max(0,(t-(TEND-1.0))/1.0)
    if fo>0: c.set_source_rgba(0,0,0,min(1,fo)); c.paint()
    return surf.get_data()
if __name__=="__main__":
    if sys.argv[1]=="keys":
        for f in [int(x*FPS) for x in map(float,sys.argv[2:])]:
            for ff in range(max(0,f-16),f+1): frame(ff)
            surf.write_to_png(f"/tmp/claude-0/key_{f}.png")
    else:
        out=sys.argv[2]
        pr=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgra","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
            "-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
        for f in range(NF): pr.stdin.write(bytes(frame(f)))
        pr.stdin.close(); pr.wait(); print("frames",NF,TEND)
