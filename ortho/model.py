# numpy: individual teeth (BodyParts3D anatomy) -> local frames, arch layout per treatment parameter t, gum surface, brackets, wire
import json, struct, numpy as np
ID={'U1':(55681,55682),'U2':(55680,55683),'U3':(55798,55799),'U4':(55689,55690),'U5':(55688,55691),'U6':(55698,55699),'U7':(55697,55700),
    'L1':(57142,57143),'L2':(57140,57141),'L3':(55686,55687),'L4':(55694,55693),'L5':(55695,55692),'L6':(55705,55704),'L7':(55706,55703)}
MD=dict(U1=8.7,U2=6.7,U3=7.7,U4=7.0,U5=6.7,U6=10.2,U7=9.6,L1=5.3,L2=5.9,L3=6.8,L4=7.0,L5=7.1,L6=11.0,L7=10.4)
BL=dict(U1=7.0,U2=6.2,U3=8.0,U4=9.0,U5=9.0,U6=11.2,U7=11.0,L1=5.8,L2=6.1,L3=7.5,L4=7.7,L5=8.2,L6=10.4,L7=10.2)
CH=dict(U1=10.2,U2=8.7,U3=9.8,U4=8.0,U5=7.4,U6=6.8,U7=6.4,L1=8.4,L2=8.6,L3=10.2,L4=8.2,L5=7.5,L6=6.8,L7=6.4)
def stl(p):
    b=open(p,'rb').read(); n=struct.unpack('<I',b[80:84])[0]; a=np.frombuffer(b[84:84+50*n],np.dtype([('n','<3f4'),('v','<9f4'),('a','<u2')]))['v'].reshape(-1,3)
    v,i=np.unique(np.round(a,4),axis=0,return_inverse=True); return v.astype(float),i.reshape(-1,3)
unit=lambda v:v/np.linalg.norm(v)
def beta(W,D,n=4001):
    x=np.linspace(-W/2,W/2,n); y=-3.0314*D*np.clip(x/W+.5,0,1)**.8*np.clip(.5-x/W,0,1)**.8; p=np.c_[x,y]; s=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; return s-s[n//2],p
class Curve:
    def __init__(c,W,D): c.s,c.p=beta(W,D)
    def at(c,s):
        s=np.asarray(s,float); f=lambda q:np.stack([np.interp(q,c.s,c.p[:,0]),np.interp(q,c.s,c.p[:,1])],-1); P=f(s); L=c.s[-1]; e=np.clip(np.abs(s)-L,0,None)*1.; P=P+np.stack([0*e,e],-1)
        T=f(np.clip(s+1.5,-L,L))-f(np.clip(s-1.5,-L,L)); T/=np.linalg.norm(T,axis=-1,keepdims=True)+1e-9; return P,T,np.stack([T[...,1],-T[...,0]],-1)
    def inv(c,xy):
        q=c.p[::10]; k=((xy[:,None]-q[None])**2).sum(-1).argmin(1); s=c.s[::10][k]
        for _ in range(3): P,T,N=c.at(s); s=s+((xy-P)*T).sum(-1)*.9
        P,T,N=c.at(s); return s,((xy-P)*N).sum(-1)
CU={'U':Curve(61.,46.5),'L':Curve(57.,42.6)}
# initial pose per tooth, (right, left): ds(+ = distal), out(+ = lips/cheek), rot deg(+ = mesial corner outward), torque deg, up (occlusal, mm)
# case data stays outside the repository: <data dir>/initial_pose.json, read by load()
INI={}
FIN=dict(U1=(0,0,0,11,.15),U2=(0,-.15,0,8,-.35),U3=(0,.25,-19,2,.1),U4=(0,0,2,-4,0),U5=(0,0,1,-6,0),U6=(0,.1,2,-7,0),U7=(0,.1,0,-8,0),L1=(0,0,0,2,.0),L2=(0,0,0,1,0),L3=(0,.25,-18,0,.25),L4=(0,0,2,-6,0),L5=(0,0,1,-9,0),L6=(0,.1,1,-12,0),L7=(0,0,0,-14,0))
TIP=dict(U=(-1.25,-1.0,-1.35,-.75,-.5,-.4,-.3),L=(.95,.95,1.2,.55,.4,.35,.35))
CR=dict(U=10.,L=22.)
class Tooth: pass
def load(d):
    INI.update(json.load(open(d+'/initial_pose.json')))
    out=[]
    for a in 'UL':
        cen={}
        for k in range(1,8):
            for j in (0,1): v,f=stl(f'{d}/{ID[a+str(k)][j]}.stl'); cen[k,j]=(v,f)
        for j in (0,1):
            cc=[]
            for k in range(1,8): v=cen[k,j][0]; z=v[:,2]; m=(z<z.min()+7) if a=='U' else (z>z.max()-7); cc.append(v[m].mean(0))
            for k in range(1,8):
                n=a+str(k); v,f=cen[k,j]; sg=-1 if a=='U' else 1; t=Tooth(); t.ov=None; w,E=np.linalg.eigh(np.cov((v-v.mean(0)).T)); ax=E[:,2]
                if k>=6: ax=np.array([0,0,1.])*.75+ax*np.sign(ax[2])*.25
                ax=unit(ax*np.sign(ax[2])*sg)                                   # points to the biting edge
                tg=cc[min(k,6)]-cc[max(k-2,0)]; tg=tg if k>1 else cc[1]-cc[0]+np.array([(1 if j else -1)*4,0,0]); tg=tg if k<7 else cc[6]-cc[5]; h=v@ax
                if k<=2: q=v[h>h.max()-2.2]; tg0=tg; w,E=np.linalg.eigh(np.cov((q-q.mean(0)).T)); tg=E[:,2]*np.sign(E[:,2]@tg0)
                dx=unit(tg-ax*(tg@ax)); X=dx if j else -dx                       # local x runs right -> left like arch s
                Y=np.cross(ax,X); Y=Y if Y[1]<0 or (k>3 and Y[0]*(1 if j else -1)>0) else -Y
                L=np.c_[v@X,v@Y,h-h.max()]; cr=L[:,2]>-6; L[:,0]-=(L[cr,0].max()+L[cr,0].min())/2; L[:,1]-=(L[cr,1].max()+L[cr,1].min())/2
                if k==3:                                                     # canine: broad labial face looks outward
                    g=-np.radians(CR[a])*(1 if j else -1); c_,s_=np.cos(g),np.sin(g); X,Y=X*c_-Y*s_,X*s_+Y*c_; L[:,0],L[:,1]=L[:,0]*c_-L[:,1]*s_,L[:,0]*s_+L[:,1]*c_; L[:,0]-=(L[cr,0].max()+L[cr,0].min())/2; L[:,1]-=(L[cr,1].max()+L[cr,1].min())/2; t.rg=np.degrees(g)
                wd=np.ptp(L[cr,0]); bl=np.ptp(L[L[:,2]>-7,1]); L[:,0]*=MD[n]/wd; L[:,1]*=BL[n]/bl
                if np.linalg.det(np.c_[X,Y,ax])<0: f=f[:,::-1]
                t.det=np.linalg.det(np.c_[X,Y,ax]); t.name=n+('L' if j else 'R'); t.a=a; t.k=k; t.j=j; t.v=L; t.f=f; t.ch=CH[n]; t.w=MD[n]; t.sg=1 if j else -1; out.append(t)
        s0=[0,0]
        for t in [t for t in out if t.a==a]: s0[t.j]=s0[t.j]+t.w; t.s=t.sg*(s0[t.j]-t.w/2)
    return out
R=lambda a,i:(lambda c,s:np.array([[[1,0,0],[0,c,-s],[0,s,c]],[[c,0,s],[0,1,0],[-s,0,c]],[[c,-s,0],[s,c,0],[0,0,1]]][i]))(np.cos(np.radians(a)),np.sin(np.radians(a)))
def ease(x): x=np.clip(x,0,1); return x*x*x*(x*(x*6-15)+10)
SOL=None
def pose(t,u):
    # u 0..1 ; light alignment first (front teeth), then levelling, torque last
    n=t.a+str(t.k); I=np.array(INI[n][t.j],float); F=np.array(FIN[n],float); d=.05*(t.k-1); w=np.array([ease((u-.02-d*.4)/.72),ease((u-d*.5)/.70),ease((u-.03)/.55),ease((u-.38)/.62),ease((u-.18)/.62)]); q=I+(F-I)*w
    q=q.copy(); dy=dz=0.
    if SOL is not None: g=SOL['u']; q[0]=np.interp(u,g,SOL['ds'][:,'UL'.index(t.a),t.k-1,t.j]); dy=np.interp(u,g,SOL['dy'][:,'UL'.index(t.a)]); dz=np.interp(u,g,SOL['dz']) if t.a=='L' else 0.
    if t.ov is not None: q[0]=t.ov
    c=CU[t.a]; P,T,N=c.at(t.s+t.sg*q[0]); up=1 if t.a=='L' else -1; Z=np.array([0,0,up]); M=np.eye(4)
    B=np.c_[np.r_[T,0],np.r_[N,0],Z]                                               # columns: along arch, outward, to biting edge
    r=B@R(-q[2]*t.sg*1. ,2)@R(-q[3],0); pv=np.array([0,0,-t.ch*.45]); tip=TIP[t.a][t.k-1]*1.; tgt=np.r_[P+N*q[1],0]+Z*(tip*up*1.+q[4]-t.ch*.45)
    M[:3,:3]=r; M[:3,3]=tgt-r@pv+np.array([0,dy,dz]); return M
def app(M,v): return v@M[:3,:3].T+M[:3,3]
