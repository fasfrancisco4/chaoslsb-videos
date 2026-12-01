# Voice-leading visualizer: 5 glowing voices glide through an original chord progression.
# Audio is synthesized from the exact same pitch curves, so sound and picture match.
import numpy as np, cairo, subprocess, sys, math, itertools, wave
W,H,FPS=1080,1920,30
SPB=0.8            # seconds per beat (75 bpm)
INTRO=1.6          # all voices start on one high note and fan out
START_NOTE=84      # C6
NAMES=["C","C#","D","Eb","E","F","F#","G","Ab","A","Bb","B"]
P={n:i for i,n in enumerate(NAMES)}
# (name, root pc, upper pcs, beats) — original neo-soul progression in C
PROG=[
 ("Fmaj7","F",["F","A","C","E"],2),("G6","G",["G","B","D","E"],2),
 ("Em7","E",["E","G","B","D"],2),("A7","A",["A","C#","E","G"],2),
 ("Dm9","D",["F","A","C","E"],2),("G13","G",["F","A","B","E"],1),("G7b9","G",["F","Ab","B","D"],1),
 ("Cmaj7","C",["E","G","B","C"],2),("C7","C",["E","G","Bb","C"],2),
 ("Fmaj7","F",["F","A","C","E"],2),("Fm6","F",["F","Ab","C","D"],2),
 ("Em7","E",["E","G","B","D"],1),("A7alt","A",["C#","F","G","Bb"],1),
 ("Dm7","D",["F","A","C","D"],2),("G9sus","G",["C","D","F","A"],1),("G7","G",["F","G","B","D"],1),
 ("Cmaj9","C",["E","G","B","D"],4),
]
LO,HI=57,81
def voicings(pcs):
    opts=[[m for m in range(LO,HI+1) if m%12==P[p]] for p in pcs]
    for combo in itertools.product(*opts):
        s=sorted(combo)
        if len(set(s))==4 and s[-1]-s[0]<=19: yield s
prev=[67,71,74,76]; chords=[]; t=INTRO
for name,root,pcs,beats in PROG:
    best=min(voicings(pcs),key=lambda v:sum(abs(a-b) for a,b in zip(v,prev))+0.15*abs(sum(v)/4-70))
    bass=36+P[root] if P[root]>=4 else 48+P[root]   # E2..Eb3
    chords.append(dict(name=name,t=t,d=beats*SPB,notes=[bass]+best)); prev=best; t+=beats*SPB
END=t; T=END+3.2
# events: every chord, plus a "lift" on the last half-beat of 2-beat chords (all voices step up to the next chord tone)
events=[]
for i,ch in enumerate(chords):
    events.append((ch["t"],ch["notes"]))
    if ch["d"]>=2*SPB-1e-6 and i<len(chords)-1:
        pcs=sorted(set(n%12 for n in ch["notes"][1:]))
        up=[]
        for n in ch["notes"][1:]:
            k=1
            while (n+k)%12 not in pcs: k+=1
            up.append(n+k)
        b=ch["notes"][0]; b=b+12 if b<46 else b-12
        events.append((ch["t"]+ch["d"]-0.5*SPB,[b]+up))
print("end",END,"total",T)
for c in chords: print(round(c["t"],2),c["name"],c["notes"])

def sig(x): x=np.clip(x,0,1); return x*x*(3-2*x)
GL=0.13  # glide time
def pitch(v,tt):
    tt=np.asarray(tt,float); out=np.full(tt.shape,float(START_NOTE))
    first=chords[0]["notes"][v]
    out=START_NOTE+(first-START_NOTE)*sig(tt/INTRO)
    cur=first
    for (et,en) in events[1:]:
        n=en[v]
        out=out+(n-cur)*sig((tt-et+GL/2)/GL); cur=n
    return out

# ---------- visuals ----------
COLS=[(0.76,0.55,1.0),(0.43,0.73,1.0),(0.49,0.95,0.78),(1.0,0.60,0.38),(1.0,0.88,0.48)]  # bass..soprano
PH=250; PPS=330
def y_arr(m,v):
    if v==0: return 1640-(np.asarray(m)-34)*19.0
    return 1200-(np.asarray(m)-57)*30.0
FONT="Inter"
def text(c,s,x,y,size,col,a=1,w=cairo.FONT_WEIGHT_BOLD,anchor="c"):
    c.select_font_face(FONT,cairo.FONT_SLANT_NORMAL,w); c.set_font_size(size)
    e=c.text_extents(s)
    px={"c":x-e.width/2-e.x_bearing,"l":x-e.x_bearing,"r":x-e.width-e.x_bearing}[anchor]
    c.move_to(px,y); c.set_source_rgba(*col,a); c.show_text(s); return e.width
def nname(m): m=int(round(m)); return f"{NAMES[m%12]}{m//12-1}"
def chord_at(t):
    cur=None
    for c in chords:
        if c["t"]<=t+1e-6: cur=c
    return cur

surf=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H); c=cairo.Context(surf)
def background(t):
    g=cairo.LinearGradient(0,0,0,H); g.add_color_stop_rgb(0,0.03,0.04,0.09); g.add_color_stop_rgb(1,0.02,0.07,0.08)
    c.set_source(g); c.paint()
    for (bx,by,r,col,sp) in [(250,900,700,(0.05,0.30,0.32),0.21),(850,1250,650,(0.30,0.10,0.28),0.17),(560,1650,600,(0.08,0.12,0.35),0.13)]:
        x=bx+120*math.sin(t*sp*2); y=by+90*math.cos(t*sp*1.6)
        rg=cairo.RadialGradient(x,y,0,x,y,r); rg.add_color_stop_rgba(0,*col,0.55); rg.add_color_stop_rgba(1,*col,0)
        c.set_source(rg); c.paint()

def draw(f):
    t=f/FPS
    background(t)
    t0=t-PH/PPS; t1=t+(W-PH)/PPS+0.1
    # chord markers
    for ch in chords:
        x=PH+(ch["t"]-t)*PPS
        if -150<x<W+50:
            c.set_source_rgba(1,1,1,0.10); c.set_line_width(2); c.move_to(x,455); c.line_to(x,1680); c.stroke()
            text(c,ch["name"],x+10,445,30,(1,1,1),0.55,cairo.FONT_WEIGHT_NORMAL,anchor="l")
    # playhead
    c.set_source_rgba(1,1,1,0.35); c.set_line_width(3); c.move_to(PH,420); c.line_to(PH,1690); c.stroke()
    ts=np.linspace(t0,t1,520)
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    dots=[]
    for v in range(5):
        ys=y_arr(pitch(v,ts),v); xs=PH+(ts-t)*PPS
        col=COLS[v]
        c.set_operator(cairo.OPERATOR_ADD)
        for lw,a in [(36,0.07),(19,0.15),(10,0.42)]:
            c.set_source_rgba(*col,a); c.set_line_width(lw)
            c.move_to(xs[0],ys[0])
            for x,y in zip(xs[1:],ys[1:]): c.line_to(x,y)
            c.stroke()
        c.set_operator(cairo.OPERATOR_OVER)
        c.set_source_rgba(*[min(1,k*0.4+0.6) for k in col],1); c.set_line_width(5)
        c.move_to(xs[0],ys[0])
        for x,y in zip(xs[1:],ys[1:]): c.line_to(x,y)
        c.stroke()
        m=float(pitch(v,t)); y=float(y_arr(m,v))
        dots.append((y,v,m))
    # playhead dots + de-collided labels
    alpha_lab=sig((t-INTRO+0.3)/0.5)
    for y,v,m in dots:
        c.set_source_rgba(*COLS[v],0.35); c.arc(PH,y,20,0,6.2832); c.fill()
        c.set_source_rgba(1,1,1,1); c.arc(PH,y,8,0,6.2832); c.fill()
        c.set_source_rgba(*COLS[v],1); c.arc(PH,y,6,0,6.2832); c.fill()
    labs=sorted(dots); ly=[]
    for y,v,m in labs:
        yy=y if not ly or y-ly[-1]>=38 else ly[-1]+38
        ly.append(yy)
    # shift block up so it stays centered
    for (y,v,m),yy in zip(labs,ly):
        c.set_source_rgba(0.02,0.03,0.07,0.75*alpha_lab); c.rectangle(PH+30,yy-20,74,38); c.fill()
        text(c,nname(m),PH+36,yy+12,32,COLS[v],alpha_lab,anchor="l")
    # big chord name
    ch=chord_at(t)
    if t<INTRO:
        a=sig(t/0.3)*sig((INTRO-t)/0.3)
        text(c,"5 NOTES.",W/2,230,96,(1,1,1),a)
        text(c,"watch every one move",W/2,310,44,(1,1,1),0.7*a,cairo.FONT_WEIGHT_NORMAL)
    elif ch:
        k=min(1,(t-ch["t"])/0.12); sc=1.12-0.12*sig(k)
        c.save(); c.translate(W/2,250); c.scale(sc,sc)
        text(c,ch["name"],0,40,132,(1,1,1),1); c.restore()
        if t>=END:
            a=sig((t-END-0.4)/0.4)
            text(c,"home.",W/2,360,52,(1,0.88,0.48),a,cairo.FONT_WEIGHT_NORMAL)
        else:
            # progress dots
            i=chords.index(ch); n=len(chords)
            for j in range(n):
                x=W/2+(j-(n-1)/2)*34
                c.set_source_rgba(1,1,1,0.85 if j<=i else 0.18); c.arc(x,370,7 if j==i else 5,0,6.2832); c.fill()
    if 0.55*END<t<0.55*END+3.0:
        a=sig((t-0.55*END)/0.3)*sig((0.55*END+3.0-t)/0.3)
        text(c,"which chord hits hardest?",W/2,1760,46,(1,1,1),0.85*a,cairo.FONT_WEIGHT_NORMAL)
    # bottom counter
    k=sum(1 for cc in chords if cc["t"]<=t)
    if k: text(c,f"chord {k} / {len(chords)}",W/2,1840,34,(1,1,1),0.45,cairo.FONT_WEIGHT_NORMAL)
    fo=sig((t-(T-1.0))/1.0)
    if fo>0: c.set_source_rgba(0,0,0,fo); c.paint()

# ---------- audio ----------
def audio():
    SR=44100; N=int(T*SR); tt=np.arange(N)/SR; out=np.zeros(N)
    # retrigger envelope at each chord (and intro)
    starts=[0.0]+[e[0] for e in events[1:]]
    env=np.zeros(N)
    for i,s in enumerate(starts):
        e=starts[i+1] if i+1<len(starts) else T
        a=(tt-s); m=(tt>=s)&(tt<(e if i+1<len(starts) else T))
        hold=np.exp(-a*1.1)*0.75+0.25 if i+1<len(starts) else np.exp(-a*0.45)
        env[m]=(1-np.exp(-a[m]*90))*hold[m]
    for v in range(5):
        mid=pitch(v,tt); fr=440*2**((mid-69)/12)
        ph=2*np.pi*np.cumsum(fr)/SR
        if v==0:
            sig_=np.sin(ph)+0.3*np.sin(2*ph)+0.12*np.tanh(3*np.sin(ph)); amp=0.30
        else:
            det=2*np.pi*np.cumsum(fr*1.004)/SR
            sig_=0.6*np.sin(ph)+0.4*np.sin(det)+0.22*np.sin(2*ph)*env+0.07*np.sin(3*ph)*env; amp=0.13
        out+=amp*sig_*env
    # soft drums: kick on beats 1&3, shaker on 8ths
    rng=np.random.default_rng(5)
    def add(x,s):
        i=int(s*SR); j=min(N,i+len(x)); out[i:j]+=x[:j-i]
    kt=np.arange(int(0.3*SR))/SR; kick=0.5*np.sin(2*np.pi*(50+90*np.exp(-kt*30))*kt)*np.exp(-kt*12)
    sh=rng.normal(0,1,int(0.06*SR)); sh=np.diff(np.r_[0,sh])*np.exp(-np.arange(len(sh))/SR*60)*0.05
    b=INTRO; k=0
    while b<END-0.01:
        if k%2==0: add(kick,b)
        add(sh*(1.0 if k%2 else 0.6),b); add(sh*0.5,b+SPB/2)
        b+=SPB; k+=1
    add(kick*1.2,END)
    # riser in intro
    n=int(INTRO*SR); add(rng.normal(0,1,n)*np.linspace(0,1,n)**2*0.05,0)
    # simple reverb: multi-tap feedback delays
    rev=np.zeros(N)
    for d,g in [(0.031,0.5),(0.047,0.45),(0.071,0.4),(0.113,0.35),(0.173,0.3)]:
        di=int(d*SR); y=out.copy()
        for _ in range(4):
            y=np.r_[np.zeros(di),y[:-di]]*g; rev+=y
    out=out+0.35*rev
    out*=np.clip((T-tt)/1.0,0,1)
    out=np.tanh(out*1.2); out=out/np.abs(out).max()*0.9
    st=(np.stack([out,out],1)*32767).astype(np.int16)
    with wave.open("audio.wav","wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())

if __name__=="__main__":
    F=int(T*FPS)
    if sys.argv[1:]==["keys"]:
        for s in [0.6,2.5,9,15.5,24,28]:
            draw(int(s*FPS)); surf.write_to_png(f"key_{s}.png")
        sys.exit()
    audio()
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgra","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
        "-i","audio.wav","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-shortest","out.mp4"],stdin=subprocess.PIPE)
    for f in range(F):
        draw(f); p.stdin.write(bytes(surf.get_data()))
    p.stdin.close(); p.wait()
