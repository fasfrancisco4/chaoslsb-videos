"""Utilidades comunes: texto, easing, mezcla de audio y render por tubería (pycairo + ffmpeg)."""
import cairo, math, numpy as np, subprocess, sys, os, wave
W,H,FPS,SR=1080,1920,30,44100
surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H); c=cairo.Context(surf)
def hx(h,a=1): return (int(h[1:3],16)/255,int(h[3:5],16)/255,int(h[5:7],16)/255,a)
def col(h,a=1): c.set_source_rgba(*hx(h,a))
def cl(x,a=0,b=1): return max(a,min(b,x))
def ss(x): x=cl(x); return x*x*(3-2*x)
def back(x): x=cl(x); return 1+2.7*(x-1)**3+1.7*(x-1)**2
def lerp(a,b,u): return a+(b-a)*u
def font(sz,w='Inter Black'):
    c.select_font_face(w,0,1 if 'Black' not in w else 0); c.set_font_size(sz)
def text(s,x,y,sz,color,a=1,align=.5,w='Inter Black',maxw=980,out=None,ow=10,scale=1):
    if a<=0 or scale<=0.01: return 0
    font(sz,w); e=c.text_extents(s)
    if e.width>maxw: sz*=maxw/e.width
    sz*=scale; font(sz,w); e=c.text_extents(s)
    c.move_to(x-e.width*align-e.x_bearing,y)
    if out:
        c.text_path(s); col(out,a); c.set_line_width(ow); c.set_line_join(1); c.stroke_preserve(); col(color,a); c.fill()
    else: col(color,a); c.show_text(s)
    return e.width
def rr(x,y,w,h,r):
    c.new_sub_path(); c.arc(x+w-r,y+r,r,-math.pi/2,0); c.arc(x+w-r,y+h-r,r,0,math.pi/2)
    c.arc(x+r,y+h-r,r,math.pi/2,math.pi); c.arc(x+r,y+r,r,math.pi,1.5*math.pi); c.close_path()
def circ(x,y,r,color,a=1): c.new_path(); c.arc(x,y,max(r,0),0,7); col(color,a); c.fill()
def line(pts,color,w,a=1,cap=1):
    c.new_path(); c.set_line_cap(cap); c.set_line_join(1)
    for p in pts: c.line_to(*p)
    col(color,a); c.set_line_width(w); c.stroke()
class Mix:
    def __init__(s,T): s.b=np.zeros((int((T+1)*SR),2)); s.T=T
    def add(s,x,t,g=1,pan=0):
        i=int(t*SR)
        if i<0 or i>=len(s.b): return
        x=x[:len(s.b)-i]; s.b[i:i+len(x),0]+=x*g*min(1,1-pan); s.b[i:i+len(x),1]+=x*g*min(1,1+pan)
    def save(s,p,drive=1.3):
        b=s.b[:int(s.T*SR)]; b=b/np.percentile(np.abs(b),99.7)*.8; b=np.tanh(b*drive)
        n=int(.8*SR); b[-n:]*=np.linspace(1,0,n)[:,None]; b*=.9/np.abs(b).max()
        w=wave.open(p,'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((b*32767).astype('<i2').tobytes()); w.close()
def main(frame,audio,TEND):
    if sys.argv[1]=='keys':
        os.makedirs(sys.argv[2],exist_ok=True); ims=[]
        from PIL import Image
        for t in sys.argv[3:]:
            frame(float(t)); surf.flush(); a=np.ndarray((H,W,4),np.uint8,surf.get_data())[:,:,2::-1]; ims.append(Image.fromarray(a.copy()).resize((432,768)))
        n=5; R=(len(ims)+n-1)//n; s=Image.new('RGB',(432*n,768*R))
        for i,m in enumerate(ims): s.paste(m,(432*(i%n),768*(i//n)))
        s.save(sys.argv[2]+'/sheet.png'); return
    out=sys.argv[2]; wav=out+'.wav'; audio(wav)
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgra','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',wav,'-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
    for f in range(int(TEND*FPS)): frame(f/FPS); surf.flush(); p.stdin.write(surf.get_data())
    p.stdin.close(); p.wait(); os.remove(wav)
