import numpy as np, math
W,H,FPS=1080,1920,30
NC,NR,SP=36,56,25
GX0=(W-NC*SP)/2+SP/2; GY0=370+SP/2
N=NC*NR; G=4000.0; LIFT=55.0
NOZ=(W/2,1838)
TSTART,TFILL=-0.45,21.0
def lerp(a,b,t): return tuple(a[k]+(b[k]-a[k])*t for k in range(3))
def hexc(h): return tuple(int(h[i:i+2],16)/255 for i in (1,3,5))
def image():
    img=np.zeros((NR,NC,3)); HZ=0.64
    sky=[(0,hexc('#2a1650')),(0.25,hexc('#5b2a86')),(0.45,hexc('#b23a8a')),(0.56,hexc('#f0605d')),(0.64,hexc('#ffa64d'))]
    for r in range(NR):
        for c in range(NC):
            u=(c+0.5)/NC; v=(r+0.5)/NR
            col=sky[-1][1]
            for k in range(len(sky)-1):
                if sky[k][0]<=v<sky[k+1][0]:
                    col=lerp(sky[k][1],sky[k+1][1],(v-sky[k][0])/(sky[k+1][0]-sky[k][0])); break
            # stars
            if v<0.22 and ((c*7+r*13)%23==0): col=lerp(col,(1,1,0.9),0.8)
            # retro sun
            dx=(u-0.62)*NC; dy=(v-0.52)*NR
            if dx*dx+dy*dy<8.6**2 and v<HZ:
                col=lerp(hexc('#ffe36b'),hexc('#ff8a3d'),max(0,min(1,(dy+8)/14)))
                if dy>0.5 and (r%3==1): col=hexc('#c2407e')
            # mountains
            m1=HZ-0.10+0.06*math.sin(u*9+1)+0.03*math.sin(u*23)
            m2=HZ-0.03+0.04*math.sin(u*6+4)+0.02*math.sin(u*17+2)
            if v>m1: col=hexc('#5a2a6e')
            if v>m2: col=hexc('#3a1a4f')
            # lake with reflection
            if v>0.80:
                rv=0.80-(v-0.80)*0.9
                base=lerp(hexc('#2b1745'),hexc('#1b1036'),(v-0.8)/0.2)
                sdx=(u-0.62)*NC
                if abs(sdx)<7.5-(v-0.8)*25 and (r%2==0): base=lerp(base,hexc('#ffb257'),0.75)
                col=base
            # balloon
            bx,by=0.30,0.25; ex=(u-bx)*NC/6.2; ey=(v-by)*NR/8.0
            if ey>0: ey*=1.25
            if ex*ex+ey*ey<1:
                stripe=int(math.floor((ex*1.0+1)*3.5))%2
                col=hexc('#e8343f') if stripe==0 else hexc('#ffe9c9')
                if ey<-0.82: col=hexc('#ffd23f')
                shade=0.78+0.22*(1-max(0,ex))
                col=tuple(min(1,x*shade) for x in col)
            vb=(v-by)*NR; ub=(u-bx)*NC
            if 6.0<vb<10.0 and (abs(ub+1.25+0.12*(vb-6))<0.5 or abs(ub-1.25-0.12*(vb-6)+0.5)<0.5): col=hexc('#3a2030')
            if 10.0<=vb<12.6 and abs(ub)<1.9: col=hexc('#8a4a22') if r%2 else hexc('#b0652e')
            # birds
            img[r,c]=col
    return img
def simulate(seed=11):
    rng=np.random.default_rng(seed)
    img=image()
    order=rng.permutation(N)
    k=np.arange(N)/(N-1)
    tl=TSTART+(TFILL-1.0-TSTART)*k**0.55
    rr=order//NC; cc=order%NC
    tx=GX0+cc*SP; ty=GY0+rr*SP
    dy=NOZ[1]-ty+LIFT
    vy=np.sqrt(2*G*dy)
    T=vy/G+np.sqrt(2*LIFT/G)
    vx=(tx-NOZ[0])/T
    return dict(img=img,order=order,tl=tl,T=T,ta=tl+T,tx=tx,ty=ty,vx=vx,vy=vy,col=img[rr,cc],r=rr,c=cc)
def fpos(S,i,t):
    s=t-S['tl'][i]; return NOZ[0]+S['vx'][i]*s, NOZ[1]-S['vy'][i]*s+0.5*G*s*s
