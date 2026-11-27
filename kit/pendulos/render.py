import numpy as np, cairo, colorsys, subprocess, sys, wave
from sim import simulate
W,H,FPS,T=1080,1920,30,32
N=128; STEP=0.000001; SPEED=0.8
th=simulate(N,135,STEP,T,FPS,SPEED)
F=len(th)
PX,PY,L=540,930,290
x1=PX+L*np.sin(th[:,0]); y1=PY+L*np.cos(th[:,0])
x2=x1+L*np.sin(th[:,1]); y2=y1+L*np.cos(th[:,1])
cols=[colorsys.hsv_to_rgb(i/N*0.92,0.85,1.0) for i in range(N)]
spread=np.hypot(x2.std(1),y2.std(1))
split=int(np.argmax(spread>8)); print("split at",split/FPS,"s")
np.save("events.npy",np.array([split]))

def text(ctx,s,y,size,alpha,weight=cairo.FONT_WEIGHT_BOLD):
    ctx.select_font_face("Inter",cairo.FONT_SLANT_NORMAL,weight); ctx.set_font_size(size)
    e=ctx.text_extents(s); ctx.move_to(W/2-e.width/2-e.x_bearing,y)
    ctx.set_source_rgba(1,1,1,alpha); ctx.show_text(s)

trail=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H); tc=cairo.Context(trail)
tc.set_source_rgb(0.02,0.02,0.04); tc.paint()
frame=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H); fc=cairo.Context(frame)
def draw(f):
    tc.set_operator(cairo.OPERATOR_OVER); tc.set_source_rgba(0.02,0.02,0.04,0.085); tc.paint()
    if f>0:
        tc.set_operator(cairo.OPERATOR_ADD); tc.set_line_width(3); tc.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(N):
            r,g,b=cols[i]; tc.set_source_rgba(r,g,b,0.55)
            tc.move_to(x2[f-1,i],y2[f-1,i]); tc.line_to(x2[f,i],y2[f,i]); tc.stroke()
    fc.set_operator(cairo.OPERATOR_SOURCE); fc.set_source_surface(trail); fc.paint()
    fc.set_operator(cairo.OPERATOR_ADD); fc.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(N):
        r,g,b=cols[i]
        fc.set_source_rgba(r,g,b,0.22); fc.set_line_width(3)
        fc.move_to(PX,PY); fc.line_to(x1[f,i],y1[f,i]); fc.line_to(x2[f,i],y2[f,i]); fc.stroke()
        fc.set_source_rgba(r,g,b,0.6); fc.arc(x2[f,i],y2[f,i],7,0,6.2832); fc.fill()
    fc.set_operator(cairo.OPERATOR_OVER)
    fc.set_source_rgb(1,1,1); fc.arc(PX,PY,9,0,6.2832); fc.fill()
    text(fc,"128 pendulums",190,92,0.95)
    text(fc,"0.000001° apart",285,62,0.7,cairo.FONT_WEIGHT_NORMAL)
    t=f/FPS
    if t<split/FPS:
        a=min(1,t/0.5)*(0.55+0.35*np.sin(t*5)) 
        text(fc,"wait for it…",1720,54,a,cairo.FONT_WEIGHT_NORMAL)
    elif t<split/FPS+2.5:
        a=min(1,(t-split/FPS)*3)*max(0,1-(t-split/FPS-1.5))
        text(fc,"chaos.",1720,70,a)

if sys.argv[1:]==["preview"]:
    want={int(split*0.5),split+10,split+90,F-1}
    for f in range(F):
        draw(f)
        if f in want: frame.write_to_png(f"prev_{f}.png")
    sys.exit()

p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgr0","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
  "-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","video_tmp.mp4"],stdin=subprocess.PIPE)
for f in range(F):
    draw(f); frame.flush(); p.stdin.write(bytes(frame.get_data()))
p.stdin.close(); print("ffmpeg exit",p.wait())

# ---- sound ----
SR=44100; n=int(T*SR); buf=np.zeros(n+SR*2)
scale=[0,3,5,7,10]; notes=[220*2**((12*(k//5)+scale[k%5])/12) for k in range(15)]
cross=np.diff(np.sign(x2-PX),axis=0)!=0
tt=np.arange(int(SR*1.2))/SR; env=np.exp(-tt*4.5)*(1-np.exp(-tt*400))
pl={k:(np.sin(2*np.pi*fq*tt)+0.3*np.sin(4*np.pi*fq*tt)+0.1*np.sin(6*np.pi*fq*tt))*env for k,fq in enumerate(notes)}
for f in range(F-1):
    idx=np.nonzero(cross[f])[0]
    if len(idx)==0: continue
    amp=0.28/np.sqrt(len(idx)); s0=int((f+1)/FPS*SR)
    for i in idx:
        k=i*15//N; buf[s0:s0+len(tt)]+=amp*pl[k]
ta=np.arange(n)/SR
pad=(np.sin(2*np.pi*110*ta)+0.6*np.sin(2*np.pi*164.81*ta)+0.4*np.sin(2*np.pi*220.5*ta))*0.05*(0.8+0.2*np.sin(ta*0.7))
pad*=np.minimum(1,ta/2)*np.minimum(1,(T-ta)/1.5)
buf=buf[:n]*np.minimum(1,(T-ta)/1.5)+pad
buf=np.tanh(buf*1.4); buf/=np.abs(buf).max()/0.89
st=np.stack([buf,buf],1); st=(st*32767).astype(np.int16)
with wave.open("audio.wav","wb") as w: w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes(st.tobytes())
