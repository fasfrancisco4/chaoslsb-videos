import numpy as np, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.interpolate import PchipInterpolator
from sim import run, N
W,H,FPS,DUR=1080,1920,30,30.0
NF=int(DUR*FPS)
KT=[0,0.25,1.2,3,6,10,14,17,19,23.5,30]; KS=[0,1,8,30,400,3000,7500,9900,10350,12800,15500]
S=PchipInterpolator(KT,KS)
TOT=KS[-1]
pos,turns,flips=run(TOT)
BG=np.array([20,18,31]); 
stops=[(0,(255,196,92)),(0.3,(255,128,96)),(0.6,(236,72,153)),(0.85,(150,90,240)),(1.0,(110,120,255))]
HWY=(90,240,200)
def col(s):
    if s>=9977: 
        u=min(1,(s-9977)/5000); return tuple(int(a+(b-a)*u) for a,b in zip(HWY,(120,220,255)))
    u=s/9977
    for (u0,c0),(u1,c1) in zip(stops,stops[1:]):
        if u<=u1:
            f=(u-u0)/(u1-u0); return tuple(int(a+(b-a)*f) for a,b in zip(c0,c1))
VX0,VY0,VW,VH=0,340,1080,1220
F="/usr/share/fonts/opentype/inter/Inter-%s.otf"
def font(w,s): return ImageFont.truetype(F%w,s)
fB=font('Black',92); fH=font('ExtraBold',64); fM=font('Bold',40); fS=font('SemiBold',34); fN=font('Black',120)
LIME=(200,255,90); WHITE=(245,242,255)
# camera
cmin=np.minimum.accumulate(pos[:,:2],0); cmax=np.maximum.accumulate(pos[:,:2],0)
cams=[]; c=None
for f in range(NF):
    s=int(S(f/FPS)); 
    lo=cmin[s]-1; hi=cmax[s]+2
    cx,cy=(lo+hi)/2; w=max((hi-lo)[0]*1.18,(hi-lo)[1]*1.18*VW/VH,11)
    tgt=np.array([cx,cy,w],float)
    c=tgt if c is None else c+(tgt-c)*0.08
    cams.append(c.copy())
def banner(d,txt,fnt,color,y,alpha=1,box=True):
    tw=d.textlength(txt,font=fnt); x=(W-tw)/2
    if box: d.rounded_rectangle([x-36,y-22,x+tw+36,y+fnt.size+28],28,fill=(10,8,18,int(215*alpha)))
    d.text((x,y),txt,font=fnt,fill=color+(int(255*alpha),))
def fade(t,a,b,r=0.25): return max(0,min(1,(t-a)/r,(b-t)/r))
def main(frames=None,out=None):
    g=np.zeros((N,N),np.int8); C=np.tile(BG.astype(np.uint8),(N,N,1))
    done=0
    pipe=None
    if out: pipe=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
    yy,xx=np.mgrid[0:H,0:W]
    rng=range(NF) if frames is None else range(max(frames)+1)
    for f in rng:
        t=f/FPS; s=min(TOT,int(S(t)))
        while done<s:
            x,y=flips[done]; g[y,x]^=1
            cc=col(done)
            C[y,x]=cc if g[y,x] else (BG*0.75+np.array(cc)*0.25).astype(np.uint8)
            done+=1
        if frames is not None and f not in frames: continue
        cx,cy,cw=cams[f]; k=cw/VW
        cols=np.floor(cx-cw/2+(np.arange(VW)+0.5)*k); rows=np.floor(cy-VH*k/2+(np.arange(VH)+0.5)*k)
        ci=np.clip(cols,0,N-1).astype(int); ri=np.clip(rows,0,N-1).astype(int)
        view=C[ri[:,None],ci[None,:]].astype(np.float32)
        px=1/k
        if px>9:
            fx=((cx-cw/2+(np.arange(VW)+0.5)*k)%1)*px; fy=((cy-VH*k/2+(np.arange(VH)+0.5)*k)%1)*px
            m=(fx[None,:]<1.5)|(fy[:,None]<1.5)
            view[m]=view[m]*0.6+np.array([60,55,85])*0.4*min(1,(px-9)/6)+view[m]*0.4*(1-min(1,(px-9)/6))-view[m]*0.0
        frame=np.zeros((H,W,3),np.float32); frame[:]=BG
        frame[VY0:VY0+VH]=view
        img=Image.fromarray(frame.clip(0,255).astype(np.uint8))
        # ant glow
        ax,ay,ad=pos[s]
        sx=(ax+0.5-(cx-cw/2))*px; sy=VY0+(ay+0.5-(cy-VH*k/2))*px
        ov=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
        r=max(12,px*0.42)
        if VY0<sy<VY0+VH:
            for i,a in [(3.2,40),(2.2,70),(1.5,120)]:
                d.ellipse([sx-r*i,sy-r*i,sx+r*i,sy+r*i],fill=(255,250,220,a))
            d.ellipse([sx-r,sy-r,sx+r,sy+r],fill=(255,255,255,255))
            if px>20:
                dv=[(0,-1),(1,0),(0,1),(-1,0)][ad]; pr=(-dv[1],dv[0])
                tip=(sx+dv[0]*r*0.8,sy+dv[1]*r*0.8)
                d.polygon([tip,(sx-dv[0]*r*0.4+pr[0]*r*0.5,sy-dv[1]*r*0.4+pr[1]*r*0.5),(sx-dv[0]*r*0.4-pr[0]*r*0.5,sy-dv[1]*r*0.4-pr[1]*r*0.5)],fill=(40,30,60,255))
        ov=ov.filter(ImageFilter.GaussianBlur(1.2)); img.paste(ov,(0,0),ov); d=ImageDraw.Draw(img,'RGBA')
        # top header
        d.rectangle([0,0,W,VY0],fill=tuple(BG)+(255,)); d.rectangle([0,VY0+VH,W,H],fill=tuple(BG)+(255,))
        banner(d,"1 ANT · 2 RULES",fB,WHITE,70,box=False)
        # rules pills
        y0=200
        for i,(sw,txt) in enumerate([((48,44,70),"on DARK  →  turn RIGHT"),((255,140,100),"on COLOR  →  turn LEFT")]):
            yy0=y0+i*62; tw=d.textlength(txt,font=fM); x=(W-tw-60)/2
            d.rounded_rectangle([x,yy0+4,x+38,yy0+42],8,fill=sw+(255,),outline=(140,130,180,255),width=2)
            d.text((x+60,yy0),txt,font=fM,fill=(220,214,240,255))
        # bottom counter
        d.text(((W-d.textlength("STEPS",font=fS))/2,1600),"STEPS",font=fS,fill=(150,140,190,255))
        num=f"{s:,}"; d.text(((W-d.textlength(num,font=fN))/2,1645),num,font=fN,fill=WHITE+(255,))
        if t>=19.0:
            tag="HIGHWAY MODE"; d.text(((W-d.textlength(tag,font=fS))/2,1795),tag,font=fS,fill=HWY+(255,))
        # banners
        for a,b,txt,colr,y in [(0.4,3.2,"WATCH IT MOVE…",WHITE,420),(6.5,10.3,"PURE CHAOS…",WHITE,420),(12.3,16.9,"WILL IT EVER FIND ORDER?",LIME,420),(17.4,19.0,"WAIT…",LIME,420),(19.0,23.6,"IT'S BUILDING A HIGHWAY!",HWY,420)]:
            al=fade(t,a,b)
            if al>0: banner(d,txt,fH if len(txt)<20 else font('ExtraBold',56),colr,y,al)
        if t>=23.8:
            al=fade(t,23.8,99,0.5)
            d.rectangle([0,0,W,H],fill=(10,8,18,int(170*al)))
            banner(d,"LANGTON'S ANT",fB,WHITE,700,al,box=False)
            banner(d,"~10,000 STEPS OF CHAOS",fH,(255,170,110),860,al,box=False)
            banner(d,"THEN ORDER. FOREVER.",fH,HWY,960,al,box=False)
            banner(d,"same 2 rules, every time",fS,(180,170,210),1080,al,box=False)
        im=np.asarray(img).astype(np.float32)
        if t>DUR-1.2: im*=max(0,(DUR-t)/1.2)
        im=im.clip(0,255).astype(np.uint8)
        if pipe: pipe.stdin.write(im.tobytes())
        else: Image.fromarray(im).save(f'/tmp/claude-0/key_{f}.png')
    if pipe: pipe.stdin.close(); pipe.wait()
if __name__=='__main__':
    if sys.argv[1]=='keys': main(frames=[int(x) for x in sys.argv[2:]])
    else: main(out=sys.argv[2])
