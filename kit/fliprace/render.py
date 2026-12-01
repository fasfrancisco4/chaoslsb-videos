# Flip race: 4 double pendulums 0.01 deg apart, most flips in 26 s wins.
import numpy as np, cairo, subprocess, sys, math, wave
from sim import simulate
W,H,FPS=1080,1920,30
RACE=26; T=30
BASE,STEP=170,0.01
th=simulate(4,BASE,STEP,T,FPS,1.0,sub=12)
F=len(th)
k2=np.floor((th[:,1]+np.pi)/(2*np.pi)); k1=np.floor((th[:,0]+np.pi)/(2*np.pi))
inc=np.vstack([np.zeros((1,4)),np.abs(np.diff(k2,axis=0))+np.abs(np.diff(k1,axis=0))])
inc[RACE*FPS+1:]=0
flips=inc.cumsum(0)
fin=flips[-1]; WIN=int(np.argmax(fin))
print("final",fin,"winner",WIN)

BG=(0.913,0.933,0.910); INK=(0.11,0.14,0.13)
COLS=[(0.91,0.33,0.24),(0.18,0.36,0.83),(0.89,0.66,0.17),(0.12,0.62,0.47)]
NAMES=["RED","BLUE","GOLD","JADE"]
CELLS=[(272,790),(808,790),(272,1318),(808,1318)]
HALF=254; L=116
FONT="Inter"

x1=np.zeros((F,4));y1=np.zeros((F,4));x2=np.zeros((F,4));y2=np.zeros((F,4))
for i,(cx,cy) in enumerate(CELLS):
    x1[:,i]=cx+L*np.sin(th[:,0,i]); y1[:,i]=cy+L*np.cos(th[:,0,i])
    x2[:,i]=x1[:,i]+L*np.sin(th[:,1,i]); y2[:,i]=y1[:,i]+L*np.cos(th[:,1,i])

def rrect(c,x,y,w,h,r):
    c.new_sub_path(); c.arc(x+w-r,y+r,r,-math.pi/2,0); c.arc(x+w-r,y+h-r,r,0,math.pi/2)
    c.arc(x+r,y+h-r,r,math.pi/2,math.pi); c.arc(x+r,y+r,r,math.pi,1.5*math.pi); c.close_path()

def text(c,s,x,y,size,col,alpha=1,weight=cairo.FONT_WEIGHT_BOLD,anchor="c"):
    c.select_font_face(FONT,cairo.FONT_SLANT_NORMAL,weight); c.set_font_size(size)
    e=c.text_extents(s)
    if anchor=="c": px=x-e.width/2-e.x_bearing
    elif anchor=="l": px=x-e.x_bearing
    else: px=x-e.width-e.x_bearing
    c.move_to(px,y); c.set_source_rgba(*col,alpha); c.show_text(s)

def ease(a): a=min(1,max(0,a)); return a*a*(3-2*a)
def win(t,a,b,fade=0.25):
    return ease((t-a)/fade)*ease((b-t)/fade)

# leader per frame
lead=[-1]*F
for f in range(F):
    m=flips[f].max()
    if m>0 and (flips[f]==m).sum()==1: lead[f]=int(np.argmax(flips[f]))
changes=sum(1 for f in range(1,RACE*FPS) if lead[f]!=lead[f-1] and lead[f]!=-1)
print("lead changes",changes)
rng=np.random.default_rng(7)
conf=[(rng.uniform(-1,1)*700,rng.uniform(-1.6,-0.4)*900,rng.uniform(0,6.28),rng.uniform(-8,8),rng.integers(0,2)) for _ in range(160)]

surf=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H); c=cairo.Context(surf)
def draw(f):
    t=f/FPS
    c.set_source_rgb(*BG); c.paint()
    # subtle dot grid
    c.set_source_rgba(*INK,0.06)
    for gx in range(30,W,60):
        for gy in range(30,H,60): c.arc(gx,gy,2,0,6.2832); c.fill()
    end=t>=RACE
    endk=ease((t-RACE)/0.6)
    # header
    hy=200
    a=win(t,-1,3.0);
    if a>0:
        text(c,"SAME START…",W/2,hy,104,INK,a)
        text(c,"4 double pendulums, only 0.01° apart",W/2,hy+80,42,INK,0.7*a,cairo.FONT_WEIGHT_NORMAL)
    a=win(t,3.0,9.0)
    if a>0:
        sc=1+0.05*math.sin(t*6)
        c.save(); c.translate(W/2,hy-30); c.scale(sc,sc)
        text(c,"PICK YOUR COLOR",0,30,100,INK,a); c.restore()
        for i in range(4):
            r=26; px=W/2+(i-1.5)*90
            c.set_source_rgba(*COLS[i],a); c.arc(px,hy+70,r,0,6.2832); c.fill()
    a=win(t,9.0,17.0)
    if a>0:
        text(c,"MOST FLIPS WINS",W/2,hy,100,INK,a)
        text(c,"1 flip = an arm swings over the top",W/2,hy+80,42,INK,0.7*a,cairo.FONT_WEIGHT_NORMAL)
    a=win(t,17.0,21.0)
    if a>0:
        text(c,"THE LEAD KEEPS",W/2,hy-10,92,INK,a)
        text(c,"CHANGING…",W/2,hy+85,92,INK,a)
    a=win(t,21.0,RACE,0.15)
    if a>0:
        n=max(1,math.ceil(RACE-t))
        text(c,"WHO WILL WIN?",W/2,hy-20,92,INK,a)
        pulse=1+0.25*(1-((RACE-t)%1))
        c.save(); c.translate(W/2,hy+70); c.scale(pulse,pulse)
        text(c,str(n),0,30,92,(0.85,0.2,0.15),a); c.restore()
    if end:
        wc=COLS[WIN]
        text(c,f"{NAMES[WIN]} WINS!",W/2,hy+10,124,wc,endk)
        margin=int(fin[WIN]-np.sort(fin)[-2])
        text(c,f"{int(fin[WIN])} flips · won by {margin}",W/2,hy+90,46,INK,0.75*endk,cairo.FONT_WEIGHT_NORMAL)
    # timer bar under header
    prog=min(1,t/RACE)
    c.set_source_rgba(*INK,0.12); rrect(c,90,360,W-180,14,7); c.fill()
    c.set_source_rgba(*INK,0.8); rrect(c,90,360,max(14,(W-180)*prog),14,7); c.fill()
    text(c,f"{max(0,RACE-t):.1f}s",W-90,345,34,INK,0.8,anchor="r")
    text(c,"TIME LEFT",90,345,30,INK,0.55,anchor="l")
    # panels
    for i,(cx,cy) in enumerate(CELLS):
        col=COLS[i]
        dim=1-0.6*endk if (end and i!=WIN) else 1
        # flip flash
        recent=0
        for back in range(0,8):
            if f-back>=0 and inc[f-back,i]>0: recent=max(recent,1-back/8)
        c.set_source_rgba(1,1,1,0.75); rrect(c,cx-HALF,cy-HALF,2*HALF,2*HALF,34); c.fill()
        bw=4+10*recent+(10*endk if (end and i==WIN) else 0)
        c.set_source_rgba(*col,(0.35+0.65*max(recent,endk if (end and i==WIN) else 0))*dim)
        c.set_line_width(bw); rrect(c,cx-HALF,cy-HALF,2*HALF,2*HALF,34); c.stroke()
        # trail
        n=46
        for j in range(max(1,f-n),f+1):
            al=(1-(f-j)/n)
            c.set_source_rgba(*col,0.55*al*dim); c.set_line_width(2+7*al)
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.move_to(x2[j-1,i],y2[j-1,i]); c.line_to(x2[j,i],y2[j,i]); c.stroke()
        # arms
        c.set_source_rgba(*INK,0.85*dim); c.set_line_width(9)
        c.move_to(cx,cy); c.line_to(x1[f,i],y1[f,i]); c.line_to(x2[f,i],y2[f,i]); c.stroke()
        c.set_source_rgba(*INK,dim); c.arc(cx,cy,10,0,6.2832); c.fill()
        c.set_source_rgba(*col,dim); c.arc(x1[f,i],y1[f,i],15,0,6.2832); c.fill()
        c.arc(x2[f,i],y2[f,i],24,0,6.2832); c.fill()
        c.set_source_rgba(1,1,1,0.5*dim); c.arc(x2[f,i]-7,y2[f,i]-7,7,0,6.2832); c.fill()
        # name + count in corner
        text(c,NAMES[i],cx-HALF+26,cy-HALF+50,32,col,dim,anchor="l")
        sc=1+0.35*recent
        c.save(); c.translate(cx+HALF-28,cy-HALF+62); c.scale(sc,sc)
        text(c,str(int(flips[f,i])),0,0,56,INK,dim,anchor="r"); c.restore()
        if lead[f]==i and not end:
            # crown
            px,py=cx-HALF+26,cy+HALF-30
            c.set_source_rgba(0.95,0.72,0.1,1)
            c.move_to(px,py); c.line_to(px+56,py); c.line_to(px+60,py-34); c.line_to(px+43,py-16)
            c.line_to(px+28,py-40); c.line_to(px+13,py-16); c.line_to(px-4,py-34); c.close_path(); c.fill()
            text(c,"LEADING",px+70,py-4,28,INK,0.7,anchor="l")
    # bottom scoreboard
    by=1640
    text(c,"FLIPS",W/2,by,30,INK,0.55)
    tot=max(1,flips[f].max())
    for i in range(4):
        y=by+30+i*54
        col=COLS[i]
        dim=1-0.6*endk if (end and i!=WIN) else 1
        w=(W-300)*flips[f,i]/max(tot,1)
        c.set_source_rgba(*INK,0.08); rrect(c,150,y,W-300,38,19); c.fill()
        c.set_source_rgba(*col,dim); rrect(c,150,y,max(38,w),38,19); c.fill()
        text(c,NAMES[i],138,y+29,26,col,dim,anchor="r")
        text(c,str(int(flips[f,i])),W-138,y+29,28,INK,dim,anchor="l")
    # confetti
    if end:
        tt=t-RACE
        for (vx,vy,ph,sp,shape) in conf:
            cx,cy=CELLS[WIN]
            px=cx+vx*tt*0.6; py=cy+vy*tt+900*tt*tt
            if 0<px<W and 0<py<H:
                c.save(); c.translate(px,py); c.rotate(ph+sp*tt)
                c.set_source_rgba(*(COLS[WIN] if shape else (0.95,0.72,0.1)),0.9)
                c.rectangle(-9,-5,18,10); c.fill(); c.restore()
    # fade
    fo=ease((t-(T-0.9))/0.9)
    if fo>0: c.set_source_rgba(0,0,0,fo); c.paint()

if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="keys":
        for s in [0.5,5,12,19,23.5,27.5]:
            draw(int(s*FPS)); surf.write_to_png(f"key_{s}.png")
        sys.exit()
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgra","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
        "-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","video.mp4"],stdin=subprocess.PIPE)
    for f in range(F):
        draw(f); p.stdin.write(bytes(surf.get_data()))
    p.stdin.close(); p.wait()
    np.save("inc.npy",inc); np.save("meta.npy",np.array([WIN,F]))
