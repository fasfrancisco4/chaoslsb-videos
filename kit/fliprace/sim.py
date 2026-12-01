import numpy as np
g=9.81
def deriv(s):
    t1,t2,w1,w2=s
    d=t1-t2; den=3-np.cos(2*d)
    a1=(-3*g*np.sin(t1)-g*np.sin(t1-2*t2)-2*np.sin(d)*(w2**2+w1**2*np.cos(d)))/den
    a2=(2*np.sin(d)*(2*w1**2+2*g*np.cos(t1)+w2**2*np.cos(d)))/den
    return np.array([w1,w2,a1,a2])
def simulate(N,base_deg,step_deg,T,fps,speed,sub=16):
    off=np.arange(N)*np.radians(step_deg)
    s=np.array([np.radians(base_deg)+off,np.radians(base_deg)+off,np.zeros(N),np.zeros(N)])
    dt=speed/fps/sub; out=[]
    for f in range(int(T*fps)):
        out.append(s[:2].copy())
        for _ in range(sub):
            k1=deriv(s);k2=deriv(s+dt/2*k1);k3=deriv(s+dt/2*k2);k4=deriv(s+dt*k3)
            s=s+dt/6*(k1+2*k2+2*k3+k4)
    return np.array(out)
if __name__=="__main__":
    th=simulate(128,135,0.001,40,30,1.0)
    x2=np.sin(th[:,0])+np.sin(th[:,1]); y2=np.cos(th[:,0])+np.cos(th[:,1])
    spread=np.hypot(x2.std(1),y2.std(1))
    for t in range(0,40,2): print(t, round(spread[t*30],4))
