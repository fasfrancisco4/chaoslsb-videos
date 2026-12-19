"""Péndulo(s) invertido(s) con pivote vibrando verticalmente: y_p = a·sin(ωt). N varillas iguales con masas puntuales en las puntas (RK4 exacto)."""
import numpy as np
G=9.81
def run(N,L,a,f,th0,T,dt=1e-4,damp=0.6,kick=None,f_of_t=None,every=10):
    """f_of_t(t) -> factor 0..1 de amplitud. kick=(t,dv): empujón angular. Devuelve t, th[N], yp"""
    w=2*np.pi*f; th=np.array(th0,float)*np.ones(N); om=np.zeros(N); i=np.arange(N); m=N-np.maximum.outer(i,i); ms=N-i
    amp=f_of_t or (lambda t:1.)
    def acc(t,th,om):
        ge=G-a*amp(t)*w*w*np.sin(w*t)            # gravedad efectiva en el marco del pivote
        d=th[:,None]-th[None,:]
        return np.linalg.solve(m*np.cos(d),ms*ge/L*np.sin(th)-(m*np.sin(d))@(om**2))-damp*om if N>1 else ge/L*np.sin(th)-damp*om
    out=[]; n=int(T/dt)
    for k in range(n):
        t=k*dt
        if k%every==0: out.append((t,*th,a*amp(t)*np.sin(w*t)))
        if kick and kick[0]<=t<kick[0]+dt: om=om+kick[1]
        k1=acc(t,th,om); k2=acc(t+dt/2,th+dt/2*om,om+dt/2*k1); k3=acc(t+dt/2,th+dt/2*(om+dt/2*k1),om+dt/2*k2); k4=acc(t+dt,th+dt*(om+dt/2*k2),om+dt*k3)
        th,om=th+dt*(om+dt/6*(k1+k2+k3)),om+dt/6*(k1+2*k2+2*k3+k4)
    return np.array(out)
if __name__=='__main__':
    for f in (6,12,15,20,25,30):
        o=run(1,.2,.02,f,.12,1.2); th=o[:,1]; print(1,f,'max|th|deg',np.degrees(np.abs(th)).max().round(1),'fin',np.degrees(th[-1]).round(1), 't60', (o[np.argmax(np.abs(th)>1.05),0] if np.abs(th).max()>1.05 else None))
    o=run(1,.2,.02,25,.0,1.6,kick=(.2,7.)); print('kick',np.degrees(np.abs(o[:,1])).max())
    for f in (30,40,50,60,70,80): 
        o=run(3,.2,.01,f,[.06,.06,.06],1.0,dt=2e-4); print(3,f,np.degrees(np.abs(o[:,1:4]).max(0)).round(0))
