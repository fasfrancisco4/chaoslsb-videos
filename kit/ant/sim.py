import numpy as np
N=400
def run(steps):
    g=np.zeros((N,N),np.int8); last=np.full((N,N),-1,np.int32)
    x=y=N//2; d=0  # 0 up,1 right,2 down,3 left
    dx=[0,1,0,-1]; dy=[-1,0,1,0]
    pos=np.zeros((steps+1,3),np.int32); turns=np.zeros(steps,np.int8)
    flips=np.zeros((steps,2),np.int32)
    pos[0]=(x,y,d)
    for i in range(steps):
        if g[y,x]==0: d=(d+1)%4; turns[i]=1
        else: d=(d-1)%4; turns[i]=0
        g[y,x]^=1; flips[i]=(x,y)
        x+=dx[d]; y+=dy[d]; pos[i+1]=(x,y,d)
    return pos,turns,flips
if __name__=='__main__':
    p,t,f=run(16000)
    # detect highway: period-104 check
    for i in range(9000,12000):
        if all(np.array_equal(t[i:i+104],t[i+104*k:i+104*(k+1)]) for k in range(1,10)): print('highway',i);break
    print(p[-1], p[:,0].min(),p[:,0].max(),p[:,1].min(),p[:,1].max())
