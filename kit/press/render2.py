import numpy as np, cairo, subprocess, sys, json, time
from engine import *
from scenes import VIDEOS
try:
    from scenes import THEMES
except ImportError: THEMES={}
VID=int(sys.argv[1]); preview="preview" in sys.argv
RT=8.0; RF=int(RT*FPS)
TH=THEMES.get(VID,{})
BURST={"MYSTERY ROCK":70,"MYSTERY BOX":70,"TREASURE CHEST":60,"JAR OF MARBLES":20,"SNOW GLOBE":15,"PIGGY BANK":60}
IND=("DIAMOND","TUNGSTEN CUBE"); PIN=("SPAGHETTI","SNOW GLOBE"); BG={"JAR OF MARBLES":2,"SNOW GLOBE":2}
MAXT={"BAR OF SOAP":1.4,"ICE CUBE":3.8,"MYSTERY ROCK":27.5,"GIANT DONUT":2.1,"WATER BALLOON":0.7,"JAR OF MARBLES":5.3,"LAYER CAKE":3.2,"LIGHT BULB":1.6,"TREASURE CHEST":12.4,"WATERMELON":6.8,"PIÑATA":2.4,"MYSTERY BOX":11.5,"RUBIK'S CUBE":9.7,"EGG":0.9,"DIAMOND":99.9,"SPAGHETTI":1.3,"SNOW GLOBE":2.2,"TUNGSTEN CUBE":99.9,"CHOCOLATE BAR":1.1,"COCONUT":4.6,"PIGGY BANK":3.4}
SND={"BAR OF SOAP":"wet","ICE CUBE":"glass","MYSTERY ROCK":"rock","GIANT DONUT":"wet","WATER BALLOON":"wet","JAR OF MARBLES":"glass","LAYER CAKE":"wet","LIGHT BULB":"glass","TREASURE CHEST":"wood","WATERMELON":"wet","PIÑATA":"paper","MYSTERY BOX":"paper","RUBIK'S CUBE":"plastic","EGG":"egg","DIAMOND":"diamond","SPAGHETTI":"plastic","SNOW GLOBE":"glass","TUNGSTEN CUBE":"diamond","CHOCOLATE BAR":"plastic","COCONUT":"wood","PIGGY BANK":"glass"}
def plate_y(t,top,depth=40):
    y0=top-TH.get("gap",70); ymin=FLOOR-depth
    if t<0.3: return y0
    if t<5.0: return y0+(ymin-y0)*((t-0.3)/4.7)**1.1
    if t<5.6: return ymin
    if t<7.2: return ymin+(y0-260-ymin)*((t-5.6)/1.6)**1.5
    return y0-260
def text(c,s,y,size,rgba,bold=True,mono=False):
    c.select_font_face("DejaVu Sans Mono" if mono else "Inter",0,cairo.FONT_WEIGHT_BOLD if bold else 0); c.set_font_size(size)
    e=c.text_extents(s)
    if e.width>W-80: size*= (W-80)/e.width; c.set_font_size(size); e=c.text_extents(s)
    c.move_to(W/2-e.width/2-e.x_bearing,y); c.set_source_rgba(*rgba); c.show_text(s)
surf=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H); c=cairo.Context(surf)
bg=cairo.LinearGradient(0,0,0,H); _b=TH.get("bg",((0.10,0.11,0.13),(0.03,0.03,0.04))); bg.add_color_stop_rgb(0,*_b[0]); bg.add_color_stop_rgb(1,*_b[1])
def steel(x0,x1,dk=1.0):
    g=cairo.LinearGradient(x0,0,x1,0)
    for s,v in ((0,.35),(.25,.75),(.5,.55),(.8,.85),(1,.3)): g.add_color_stop_rgb(s,v*dk,v*dk,v*dk*1.05)
    return g
CXB=540
rng=np.random.default_rng(0)
def draw(b,st,py,t,ri):
    c.set_source(bg); c.paint()
    c.set_source(steel(90,990,TH.get("floor",0.8))); c.rectangle(90,FLOOR,900,200); c.fill()
    c.set_source_rgba(1,1,1,0.25); c.rectangle(90,FLOOR,900,3); c.fill()
    P=b.p
    if st["name"]=="LIGHT BULB" and st["glow"]>0:
        gm=P[b.grp==0].mean(0); gl=st["glow"]*(0.85+0.15*np.sin(t*37)*(st["cy"] is not None))
        rg=cairo.RadialGradient(gm[0],gm[1]-20,10,gm[0],gm[1]-20,420); rg.add_color_stop_rgba(0,1,0.85,0.45,0.75*gl); rg.add_color_stop_rgba(0.35,1,0.7,0.25,0.25*gl); rg.add_color_stop_rgba(1,1,0.6,0.2,0)
        c.set_source(rg); c.paint()
    hide=not st["revealed"] and st["hid"] is not None
    if hide and st["name"]=="MYSTERY ROCK":
        from scipy.spatial import ConvexHull
        hv_=P[ConvexHull(P).vertices]; c.move_to(*hv_[0])
        for q in hv_[1:]: c.line_to(*q)
        c.close_path(); c.set_source_rgba(0.40,0.36,0.32,1); c.fill()
    for i in np.nonzero(b.free)[0]:
        if hide: c.set_source_rgba(*st["hid"][i]); c.arc(P[i,0],P[i,1],b.dr[i]*0.92 if st["name"] in BG else b.sp*0.78,0,6.29)
        else: c.set_source_rgba(*b.col[i]); c.arc(P[i,0],P[i,1],b.dr[i],0,6.29)
        c.fill()
    alive=b.alive[b.tri_e].all(1) if len(b.tri) else np.zeros(0,bool)
    for k in np.nonzero(alive)[0]:
        a,bb,cc=b.tri[k]; col=st["hid"][a] if hide else b.col[a]
        c.move_to(*P[a]); c.line_to(*P[bb]); c.line_to(*P[cc]); c.close_path()
        c.set_source_rgba(*col); c.fill_preserve(); c.set_line_width(0.9); c.stroke()
    if st["name"]=="LIGHT BULB" and st["glow"]>0:
        bt=P[b.grp==1][:,1].min(); gm=P[b.grp==0].mean(0)
        c.set_line_width(5); c.set_source_rgba(0.35,0.35,0.38,1); c.move_to(CXB-28,bt); c.line_to(CXB-34,gm[1]-10); c.move_to(CXB+28,bt); c.line_to(CXB+34,gm[1]-10); c.stroke()
        c.set_line_width(4); c.set_source_rgba(1,0.95,0.7,st["glow"]); c.move_to(CXB-34,gm[1]-10)
        for k in range(1,9): c.line_to(CXB-34+68*k/8,gm[1]-10+(-14 if k%2 else 0))
        c.stroke()
    used=np.zeros(b.n,bool)
    if len(b.tri): used[b.tri[alive].ravel()]=True
    for i in np.nonzero(~used&~b.free)[0]:
        c.set_source_rgba(*b.col[i]); c.arc(P[i,0],P[i,1],b.sp*0.42,0,6.29); c.fill()
    if st["name"]=="MYSTERY BOX" and not st["revealed"]:
        sh=b.grp==0; m=P[sh].mean(0); a=alive.mean()**6
        c.select_font_face("Inter",0,1); c.set_font_size(230); e=c.text_extents("?")
        c.move_to(m[0]-e.width/2-e.x_bearing,m[1]+e.height/2); c.set_source_rgba(0.25,0.15,0.07,0.85*a); c.show_text("?")
    if st["name"]=="TUNGSTEN CUBE":
        m=P.mean(0); c.select_font_face("Inter",0,1); c.set_font_size(120); e=c.text_extents("W")
        c.move_to(m[0]-e.width/2-e.x_bearing,m[1]+e.height/2-10); c.set_source_rgba(0.25,0.26,0.3,0.9); c.show_text("W")
        c.set_font_size(34); e=c.text_extents("74"); c.move_to(m[0]+62-e.width/2,m[1]-48); c.show_text("74")
    sx=st["shake"]*rng.uniform(-1,1)
    c.set_source(steel(470+sx,610+sx)); c.rectangle(470+sx,0,140,py-130); c.fill()
    c.set_source(steel(150+sx,930+sx)); c.rectangle(150+sx,py-130,780,130); c.fill()
    c.save(); c.rectangle(150+sx,py-130,780,30); c.clip()
    for x in range(100,960,60):
        c.set_source_rgb(0.95,0.75,0.05); x+=sx; c.move_to(x,py-130); c.line_to(x+30,py-130); c.line_to(x,py-100); c.line_to(x-30,py-100); c.close_path(); c.fill()
    c.restore()
    if st["crack"]>0:
        c.set_source_rgba(0.05,0.05,0.05,0.9); c.set_line_width(4)
        for path in st["crackpaths"]:
            n=max(2,int(len(path)*min(1,st["crack"]))); c.move_to(path[0][0]+sx,py-130+path[0][1])
            for x,y in path[1:n]: c.line_to(x+sx,py-130+y)
            c.stroke()
    for q in st.get("debris",[]):
        c.save(); c.translate(q[0],q[1]); c.rotate(q[6]); c.set_source(steel(-q[4]/2,q[4]/2,0.9)); c.rectangle(-q[4]/2,-q[5]/2,q[4],q[5]); c.fill()
        c.set_source_rgb(0.95,0.75,0.05); c.rectangle(-q[4]/2,-q[5]/2,q[4],min(q[5],8)); c.fill(); c.restore()
    for q in st.get("sparks",[]):
        a=max(0,min(1,q[4]*2)); c.set_line_width(3); c.set_source_rgba(1,0.75+0.25*a,0.3*a,a)
        c.move_to(q[0],q[1]); c.line_to(q[0]-q[2]*1.5,q[1]-q[3]*1.5); c.stroke()
    for q in st.get("smoke",[]):
        a=max(0,q[3]); c.set_source_rgba(0.75,0.78,0.8,0.22*a); c.arc(q[0],q[1],q[2],0,6.29); c.fill()
    for bx,by,br,_,_,lf in st.get("bub",[]):
        a=min(1,lf*2)
        c.set_source_rgba(0.85,0.9,1,0.10*a); c.arc(bx,by,br,0,6.29); c.fill()
        c.set_line_width(2.2); c.set_source_rgba(1,1,1,0.75*a); c.arc(bx,by,br,0,6.29); c.stroke()
        c.set_source_rgba(1,1,1,0.9*a); c.arc(bx-br*0.35,by-br*0.35,max(1.5,br*0.18),0,6.29); c.fill()
        c.set_line_width(1.5); c.set_source_rgba(1,0.6,0.95,0.45*a); c.arc(bx,by,br*0.82,3.6,4.6); c.stroke()
    c.set_source_rgba(0,0,0,0.55); c.rectangle(0,0,W,330); c.fill()
    text(c,TH.get("header","HYDRAULIC PRESS vs").format(r=ri+1),160,52,(1,1,1,0.75),False)
    text(c,st["label"],268,100,(1,1,1,min(1,t/0.3)))
    if (st["cy"] is None or (not st["msg"] and t<4.6)) and t>0.15:
        q=TH.get("q",{}).get(st["name"]) or ("WHAT'S INSIDE?" if st["name"]=="MYSTERY BOX" else "WILL IT SURVIVE?")
        text(c,q,1775,52,(*TH.get("qcol",(1,0.85,0.2)),0.6+0.4*np.sin(t*8)))
    if st["msg"]: text(c,st["msg"][0],1775,60,st["msg"][1])
    red=st["name"] in IND and st["tons"]>=99.8
    tl="MAX TONS" if red else f"{st['tons']:5.1f} TONS"
    text(c,tl,1858,60,(1,0.2,0.2,0.6+0.4*np.sin(t*14)) if red else (1,1,1,0.9),True,True)
    for k in range(3):
        c.set_source_rgba(1,1,1,0.9 if k==ri else 0.25); c.arc(W/2-40+k*40,1898,8,0,6.29); c.fill()
    if t>RT-0.4: c.set_source_rgba(0,0,0,(t-(RT-0.4))/0.4); c.paint()
    if t<0.25 and ri>0: c.set_source_rgba(0,0,0,1-t/0.25); c.paint()

events=[]
if not preview:
    ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgr0","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
      "-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",f"v{VID}_tmp.mp4"],stdin=subprocess.PIPE)
rounds=[int(a) for a in sys.argv[3:]] if preview else range(3)
for ri in rounds:
    out=VIDEOS[VID][ri](); P,col,grp,groups,bonds,sp,iters,name=out[:8]; hid=np.array(out[8]) if len(out)>8 else None
    b=Body(P,col,grp,groups,bonds,sp,iters)
    for _ in range(40 if name not in('DIAMOND','LIGHT BULB','GIANT DONUT','JAR OF MARBLES','SNOW GLOBE','TUNGSTEN CUBE','SPAGHETTI','PIGGY BANK') else 0): b.step(-1e9)
    b.reset_rest(); top=b.p[:,1].min(); P0=b.p.copy()
    nballs=int((b.grp==BG.get(name,1)).sum()) if name in BURST else 0
    st=dict(glow=1.0 if name=="LIGHT BULB" else 0,hid=hid,name=name,label=name,revealed=hid is None,cy=None,tons=0.0,msg=None,shake=0,crack=0,crackpaths=[],ct=None,stall=0)
    if name in IND:
        r2=np.random.default_rng(4 if name=="DIAMOND" else 12)
        for sx in ((380,620,520) if name=="DIAMOND" else (330,560,700,450)):
            x,y=sx,130; path=[(x,y)]
            for _ in range(9): x+=r2.uniform(-45,45); y-=r2.uniform(8,18); path.append((x,y))
            st["crackpaths"].append(path)
    tb=0; t0=time.time()
    for f in range(RF):
        t=f/FPS; broke=0; b.hits=0
        for s in range(SUB):
            ts=t+s/(FPS*SUB); py=plate_y(ts,top)
            if name in IND and st["cy"] is not None and ts<5.6: py=min(py,st["cy"]+5)
            if name=="LIGHT BULB" and st["cy"] is None and (b.p[:,1]<py+3).sum()==0: continue
            if name not in IND: broke+=b.step(py)
            if name in PIN and st["cy"] is None: b.p[~b.free]=P0[~b.free]; b.prev[~b.free]=P0[~b.free]
        contact=int((b.p[:,1]<py+3).sum())
        if contact and st["cy"] is None: st["cy"]=py; st["ct"]=t
        if st["cy"] is not None and py-st["cy"]>{**BURST,"PIÑATA":35}.get(name,0): b.allow=True
        tb+=broke
        if st["cy"] is not None and t<5.6:
            if name in IND: st["tons"]=min(99.9,(t-st["ct"])*38)
            else: st["tons"]=MAXT[name]*max(0,(py-st["cy"])/max(1,FLOOR-40-st["cy"]))**2
        if not st["revealed"] and tb>(40 if name not in("EGG","MYSTERY ROCK") else 6):
            st["revealed"]=True
        if name in BURST and st["revealed"] and st["label"]==name:
            st["label"]={"MYSTERY ROCK":f"{nballs:,} AMETHYST CRYSTALS","MYSTERY BOX":f"{nballs:,} BOUNCY BALLS","JAR OF MARBLES":f"{nballs:,} MARBLES!","SNOW GLOBE":f"{nballs:,} SNOWFLAKES FREE","PIGGY BANK":f"{nballs:,} COINS INSIDE!"}.get(name,f"{nballs:,} COINS & GEMS")
            if name in TH.get("msg",{}): st["msg"]=TH["msg"][name][1:]
            m=b.grp==BG.get(name,1); ctr=b.p[m].mean(0); d=b.p[m]-ctr; d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9
            gq=BG.get(name,1); b.alive[(b.grp[b.ij[:,0]]==gq)|(b.grp[b.ij[:,1]]==gq)]=False
            sp_=np.random.default_rng(1).uniform(1.5,4.5,m.sum())[:,None]; kick=d*sp_; kick[:,1]-=np.abs(kick[:,1])*0.6+2
            b.prev[m]=b.p[m]-kick
        bang=0
        if name=="TUNGSTEN CUBE" and st["ct"] is not None:
            dt=t-st["ct"]; st["shake"]=(3+6*min(1,dt/3)) if 0.4<dt and t<5.6 else 0
            st["stall"]=1 if t<5.6 and dt<2.6 else 0
            if dt>1.6: st["crack"]=min(1,(dt-1.6)/0.9)
            if dt>0.8 and dt<2.6: st["msg"]=("NOT EVEN A DENT…",(0.75,0.85,1,1))
            r3=np.random.default_rng(f)
            if dt>=2.6 and "debris" not in st:
                bang=1; st["msg"]=TH["msg"][name][1:]; st["label"]="TUNGSTEN 1 · PRESS 0"
                st["debris"]=[[x,py-60,r3.uniform(-9,9),r3.uniform(-14,-4),r3.uniform(30,80),r3.uniform(20,45),0,r3.uniform(-0.3,0.3)] for x in r3.uniform(200,880,9)]
                st["sparks"]=[[x,py-20,r3.uniform(-22,22),r3.uniform(-26,6),r3.uniform(0.5,1.2)] for x in r3.uniform(250,830,110)]
                st["smoke"]=[]
            for q in st.get("debris",[]):
                q[0]+=q[2]; q[1]+=q[3]; q[3]+=1.6; q[6]+=q[7]
                if q[1]>FLOOR-q[5]/2: q[1]=FLOOR-q[5]/2; q[3]*=-0.3; q[2]*=0.7; q[7]*=0.6
            for q in st.get("sparks",[]): q[0]+=q[2]; q[1]+=q[3]; q[3]+=1.2; q[4]-=1/FPS
            if "sparks" in st: st["sparks"]=[q for q in st["sparks"] if q[4]>0]
            if "smoke" in st:
                if t<6.8:
                    for _ in range(3): st["smoke"].append([r3.uniform(470,610),r3.uniform(py-400,py-140),r3.uniform(20,40),1.0])
                for q in st["smoke"]: q[1]-=2.5; q[2]+=1.2; q[3]-=0.02
                st["smoke"]=[q for q in st["smoke"] if q[3]>0]
        if name=="DIAMOND" and st["ct"] is not None:
            dt=t-st["ct"]; st["shake"]=4 if 0.6<dt and t<5.6 else 0
            st["stall"]=1 if t<5.6 else 0
            if dt>2.6: st["crack"]=min(1,(dt-2.6)/0.5)
            if dt>1.2: st["msg"]=("IT WON'T BREAK!",(0.4,1,1,1))
        if name=="LIGHT BULB" and tb>15 and st["glow"]>0:
            st["glow"]=max(0,st["glow"]-0.34)
            if st["glow"]==0 and "msg" in TH: st["msg"]=TH["msg"][name][1:]
        if name=="LAYER CAKE" and "msg" in TH and st["ct"] is not None and t-st["ct"]>TH["msg"][name][0] and t<6.5: st["msg"]=TH["msg"][name][1:]
        if name=="LAYER CAKE" and t>=6.5: st["msg"]=None
        if name=="GIANT DONUT" and st["ct"] is not None and t-st["ct"]>TH["msg"][name][0] and t<6.8: st["msg"]=TH["msg"][name][1:]
        if name=="GIANT DONUT" and t>=6.8: st["msg"]=None
        if name=="WATER BALLOON" and np.ptp(b.p[b.grp==1][:,0])>560 and not st["msg"]: st["msg"]=TH["msg"][name][1:]
        pops=0
        if name=="BAR OF SOAP":
            B=st.setdefault("bub",[]); br_=np.random.default_rng(f)
            if st["ct"] is not None and t<5.7:
                prs=max(0,(py-st["cy"])/max(1,FLOOR-40-st["cy"]))
                xs=b.p[:,0]; 
                for _ in range(int(1+prs*7)):
                    side=br_.choice([-1,1]); i=np.argmax(xs*side); 
                    B.append([b.p[i,0]+side*br_.uniform(0,20),b.p[i,1]-br_.uniform(0,120),br_.uniform(8,34),side*br_.uniform(1,7),-br_.uniform(2,6),br_.uniform(1.2,3.2)])
            nb=[]
            for q in B:
                q[0]+=q[3]+np.sin(t*5+q[2])*0.8; q[1]+=q[4]; q[3]*=0.96; q[4]-=0.04; q[5]-=1/FPS
                if q[5]>0 and q[1]>340: nb.append(q)
                else: pops+=1
            st["bub"]=nb
            if st["ct"] is not None and t-st["ct"]>TH["msg"][name][0] and t<6.8: st["msg"]=TH["msg"][name][1:]
            if t>=6.8: st["msg"]=None
        if name=="ICE CUBE" and tb>60 and not st["msg"]: st["msg"]=TH["msg"][name][1:]
        if name in("CHOCOLATE BAR","COCONUT") and tb>40 and st["tons"]>(0.9 if name=="COCONUT" else 0) and not st["msg"]: st["msg"]=TH["msg"][name][1:]
        if name=="SPAGHETTI" and tb>40 and not st["msg"]: st["msg"]=TH["msg"][name][1:]
        events.append(dict(bang=bang,pops=pops,r=ri,snd=SND[name],broke=broke,contact=contact,mov=abs(plate_y(t+1/FPS,top)-plate_y(t,top)),hits=b.hits,stall=st["stall"],crack=st["crack"]))
        draw(b,st,py,t,ri)
        if preview and f in (20,60,110,160,215): surf.write_to_png(f"p{VID}_{ri}_{f}.png")
        if not preview: surf.flush(); ff.stdin.write(bytes(surf.get_data()))
    print(name,"done",round(time.time()-t0,1),"contact",st["ct"],flush=True)
if not preview:
    ff.stdin.close(); print("ffmpeg",ff.wait()); json.dump(events,open(f"events{VID}.json","w"))
