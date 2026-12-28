# contact solver: along the arch no two crowns intersect at any stage; molars stay put, lower arch rests on the upper
import sys,numpy as np; from scipy.spatial import cKDTree; import model; from model import *; from appliance import setup
d=sys.argv[1]; F=setup(d,False)
for a in 'UL':
    for t in F[a]:
        v,f=t.v,t.f; n=np.zeros_like(v); c=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); [np.add.at(n,f[:,i],c) for i in range(3)]; n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
        if ((v-v.mean(0))*n).sum(1).mean()<0: n=-n
        m=v[:,2]>-t.ch; t.cv=v[m]; t.cn=n[m]
def pen(A,Ma,B,Mb):                      # min signed distance (negative = intersecting)
    a=app(Ma,A.cv); b=app(Mb,B.cv); nb=B.cn@Mb[:3,:3].T; D,i=cKDTree(b).query(a); m=D<2.5
    return ((a-b[i])*nb[i]).sum(1)[m].min() if m.any() else 2.5
G=np.linspace(0,1,17); DS=np.zeros((17,2,7,2)); DY=np.zeros((17,2)); DZ=np.zeros(17); OV=[]
for iu,u in enumerate(G):
    for ia,a in enumerate('UL'):
        g={(t.k,t.j):t for t in F[a]}
        def gap(t,p,x): t.ov=x; Mt=pose(t,u); Mp=pose(p,u); return min(pen(t,Mt,p,Mp),pen(p,Mp,t,Mt))
        def fit(fn,lo,hi,lim=.12):
            for _ in range(9):
                m=(lo+hi)/2; lo,hi=(lo,m) if fn(m)>-lim else (m,hi)
            return hi
        def mid(x): g[1,0].ov=x; return gap(g[1,1],g[1,0],x)
        x=fit(mid,-2,2,.25); g[1,0].ov=g[1,1].ov=x
        for j in (0,1):
            for k in range(2,8): t=g[k,j]; p=g[k-1,j]; t.ov=fit(lambda x:gap(t,p,x),p.ov-3.5,p.ov+2.5)
        for t in F[a]: DS[iu,ia,t.k-1,t.j]=t.ov
        DY[iu,ia]=np.mean([pose(g[6,j],u)[1,3] for j in (0,1)])
DY=DY[-1]-DY
def poses(iu):
    for ia,a in enumerate('UL'):
        for t in F[a]: t.ov=DS[iu,ia,t.k-1,t.j]
    Mu=[pose(t,G[iu]) for t in F['U']]; Ml=[pose(t,G[iu]) for t in F['L']]
    for M in Mu: M[1,3]+=DY[iu,0]
    for M in Ml: M[1,3]+=DY[iu,1]
    return Mu,Ml
def gapv(Mu,Ml,y,z,back):
    r=9
    for A,Ma in zip(F['L'],Ml):
        if (A.k>=4)!=back: continue
        N=Ma.copy(); N[1,3]+=y; N[2,3]+=z
        for B,Mb in zip(F['U'],Mu):
            if A.j==B.j and abs(A.k-B.k)<2: r=min(r,pen(A,N,B,Mb))
    return r
def rest(Mu,Ml,y):
    lo,hi=-5.,3.
    for _ in range(8): m=(lo+hi)/2; lo,hi=(m,hi) if gapv(Mu,Ml,y,m,True)>-.35 else (lo,m)
    return lo
PS=[poses(i) for i in range(17)]; Y=0
for y in np.arange(0,5.1,.4):
    r=[(rest(*PS[i],y),) for i in (0,6,16)]; g=[gapv(*PS[i],y,z[0],False) for i,z in zip((0,6,16),r)]; print('jaw',round(y,1),np.round(r,2).T,np.round(g,2)); Y=y
    if min(g)>-.15: break
DY[:,1]+=Y; DZ=np.array([rest(*P,Y) for P in PS]); DZ=np.convolve(np.pad(DZ,2,mode='edge'),np.ones(5)/5,'valid')
np.savez(d+'/solve.npz',u=G,ds=DS,dy=DY,dz=DZ); np.set_printoptions(precision=2,suppress=True,linewidth=170)
for i in (0,8,16): print('u',G[i],'U',DS[i,0].T,'L',DS[i,1].T,'dy',DY[i],'dz',DZ[i])
model.SOL=dict(np.load(d+'/solve.npz'))
for a in 'UL':
    P=[]
    for t in F[a]: t.ov=None; P.append([app(pose(t,u),np.array([[0,0,-3.]]))[0] for u in G])
    P=np.array(P); print(a,'travel mm',np.linalg.norm(P[:,-1]-P[:,0],axis=1),'max step',np.linalg.norm(np.diff(P,axis=1),axis=2).max())
