# gum surface (constant topology, follows the teeth), bracket seats, archwire path
import numpy as np
from model import *
def gfilt(a,s,ax):
    if s<=0: return a
    r=int(3*s+1); k=np.exp(-np.arange(-r,r+1)**2/(2*s*s)); k/=k.sum(); p=[(0,0)]*a.ndim; p[ax]=(r,r); return np.apply_along_axis(lambda m:np.convolve(m,k,'valid'),ax,np.pad(a,p,mode='edge'))
DS=.4; DH=.4; HL=np.arange(-26,2,DH)
def gum(a,T,Ms):
    c=CU[a]; up=1 if a=='L' else -1; S=np.arange(-c.s[-1]-4.2,c.s[-1]+4.21,DS); S=S[np.abs(S)<c.s[-1]+(2.9 if a=='L' else 4.3)]; ns=len(S); nh=len(HL); b=np.full((ns,nh),-99.); l=np.full((ns,nh),99.); hb=np.full(ns,99.); hl=np.full(ns,99.)
    for t,M in zip(T,Ms):
        w=app(M,t.lo); s,o=c.inv(w[:,:2]); i=np.clip(((s-S[0])/DS).round().astype(int),0,ns-1); j=np.clip(((w[:,2]*up-HL[0])/DH).round().astype(int),0,nh-1); np.maximum.at(b,(i,j),o); np.minimum.at(l,(i,j),o)
        nk=app(M,np.array([[0,t.v[:,1].max()*.8,-t.ch],[0,-t.v[:,1].max()*.8,-t.ch+(.6 if t.k<4 else 1.2)]])); sc,_=c.inv(nk[:,:2]); x=np.abs(S-sc[0])/(t.w*.5); pp=3.5 if t.k<4 else 2.4 if t.k<6 else 1.9
        hb=np.minimum(hb,nk[0,2]*up+pp*np.minimum(x,1.1)**2.5); x=np.abs(S-sc[1])/(t.w*.5); hl=np.minimum(hl,nk[1,2]*up+pp*.8*np.minimum(x,1.1)**2.5)
    def fill(g,bad,f):
        for ax in (0,1):
            for _ in range(2):
                q=np.roll(g,1,ax); r=np.roll(g,-1,ax); g=f(g,f(q,r)) if _==0 else g
        ok=np.abs(g)<90; A=np.where(ok,g,0); n=gfilt(gfilt(ok*1.,1.6,0),1.6,1); v=gfilt(gfilt(A,1.6,0),1.6,1)/np.maximum(n,1e-6); g=np.where(ok,g,np.where(n>1e-3,v,np.nan))
        for i in range(ns):
            z=np.isnan(g[i]); 
            if z.all(): continue
            if z.any(): g[i,z]=np.interp(HL[z],HL[~z],g[i,~z])
        z=np.isnan(g[:,0]); idx=np.arange(ns)
        if z.any(): g[z]=g[np.array([idx[~z][np.abs(idx[~z]-k).argmin()] for k in idx[z]])]
        return g
    b=fill(b,-99,np.maximum); l=fill(l,99,np.minimum); mx=lambda g,f:f(f(g,f(np.roll(g,1,1),np.roll(g,-1,1))),f(np.roll(g,1,0),np.roll(g,-1,0))); b1=gfilt(b,.8,0); l1=gfilt(l,.8,0); bd=gfilt(mx(b,np.maximum),.6,0); ld=gfilt(mx(l,np.minimum),.6,0); wd=lambda e:np.clip((e-.1)/.8,0,1); cl=lambda e:.28+.6*np.clip((e-3)/5,0,1); b2=gfilt(gfilt(b,6,0),3,1); l2=gfilt(gfilt(l,6,0),3,1)
    end=np.clip((np.abs(S)-c.s[-1]+.3)/4.2,0,1); hb=np.minimum(hb,6); hl=np.minimum(hl,6); hb=gfilt(hb,.9,0)-end**2*3.5; hl=gfilt(hl,.9,0)-end**2*3.5; P,Tn,N=c.at(S); ii=np.arange(ns)
    def look(g,h): x=np.clip((h-HL[0])/DH,0,nh-1.01); j=x.astype(int); f=x-j; return g[ii,j]*(1-f)+g[ii,j+1]*f
    zb=np.median(hb)-13.5; zl=np.median(hl)-13.5; fb=lambda h,e,z:(lambda q:(h-e)*(1-q)+(z+14.5-e)*q)(ss(np.clip((e-2.5)/9,0,1))); sq=np.sqrt(np.clip(1-end**2.4,.0004,1)); mid=(look(b2,hb-3)+look(l2,hl-3))/2; rows=[];dep=[]
    def add(o,h,e): o=mid+(o-mid)*sq; rows.append(np.c_[P+N*o[:,None],h*up]); dep.append(np.full(ns,float(e)))
    EB=[13,11.5,10,8.6,7.3,6.1,5,4,3.1,2.3,1.6,1.05,.6,.28,.08,0]; TH=lambda e:np.interp(e,[0,.08,.28,.6,1.05,1.6,3,6,13],[-.35,.08,.30,.46,.60,.72,.92,1.15,1.5])
    ww=lambda e:np.interp(e,[0,1.2,5],[0,.35,1.])
    if a=='L': add(mid,fb(hb,14.5,zb),14.5)
    else: add(look(b2,fb(hb,13,zb))+.2,fb(hb,14.5,zb),14.5)
    for e in EB: h=fb(hb,e,zb); add(np.maximum(look(b1,h)*(1-ww(e))+look(b2,h)*ww(e),look(b1,h)*(1-wd(e))+look(bd,h)*wd(e)-cl(e))+TH(e),h,e)
    ob=look(b1,hb)-.35; ol=look(l1,hl)+.35
    for f in (.2,.4,.6,.8): add(ob*(1-f)+ol*f,hb*(1-f)+hl*f-.9*np.sin(np.pi*f),0)
    EL=[e for e in EB[::-1] if e<=(5 if a=='U' else 11.5)]
    for e in EL: h=fb(hl,e,zl) if a=='L' else hl-e; add(np.minimum(look(l1,h)*(1-ww(e))+look(l2,h)*ww(e),look(l1,h)*(1-wd(e))+look(ld,h)*wd(e)+cl(e))-TH(e),h,e)
    if a=='U':
        w0=rows[-1]; d0=np.stack([gfilt((rows[-1]-rows[-3])[:,i],7,0) for i in range(3)],1); d0/=np.linalg.norm(d0,axis=1,keepdims=True)+1e-9; fr=np.clip((P[:,1]+46)/40,0,1); yc=P[:,1]*.80; tg=np.c_[0*yc,yc,(12.5+6.5*ss(fr))]; dist=np.linalg.norm(tg-w0,axis=1,keepdims=True)
        for f in np.linspace(0,1,17)[1:]: q=(2*f**3-3*f**2+1)*w0+(f**3-2*f**2+f)*d0*dist*.8+(3*f**2-2*f**3)*tg+(f**3-f**2)*(np.array([1,0,0])*-np.sign(w0[:,:1]))*dist*.9; rows.append(q); dep.append(np.full(ns,20+f*10))
    else: add(mid,fb(hl,14.5,zl),14.5)
    V=np.stack(rows,1); return V,np.stack(dep,1)
def ss(x): return x*x*(3-2*x)
def quads(ns,nr): i,j=np.meshgrid(np.arange(ns-1),np.arange(nr-1),indexing='ij'); q=(i*nr+j).ravel(); return np.c_[q,q+1,q+nr+1,q+nr]
def seat(t):
    # bracket seat in tooth space: centre of the facial surface, slot frame
    zb=-t.ch*((.47 if t.k<=3 else .50) if t.a=='U' else .57); x0=-t.sg*(.7 if t.k==3 else 0); v=t.v-np.array([x0,0,0]); m=(np.abs(v[:,0])<1.6)&(np.abs(v[:,2]-zb)<1.5)&(v[:,1]>0)
    A=np.c_[v[m,0],v[m,2]-zb,np.ones(m.sum())]; k=np.linalg.lstsq(A,v[m,1],rcond=None)[0]; n=unit(np.array([-k[0]*.4,1,-k[1]])); x=unit(np.array([1,0,0])-n*n[0]); z=np.cross(x,n); q=np.eye(4); q[:3,:3]=np.c_[x,n,z if t.a=='U' else z]; q[:3,3]=[x0,k[2]+.05,zb]; return q
def wire(a,T,Ms,n=420):
    P=[]
    for t,M in sorted(zip(T,Ms),key=lambda q:q[0].s):
        K=M@t.seat; o=t.so; P+=[(K@np.array([x,o,0,1]))[:3] for x in (-1.25,1.25)]
    P=np.array(P); P=np.vstack([P[0]+(P[0]-P[1])*.9,P,P[-1]+(P[-1]-P[-2])*.9]); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1)**.5)]
    Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); D=np.r_[-1,d,d[-1]+1]; m=(Q[2:]-Q[:-2])/(D[2:]-D[:-2])[:,None]; u=np.linspace(0,d[-1],n*3); i=np.clip(np.searchsorted(d,u,'right')-1,0,len(d)-2); h=d[i+1]-d[i]; f=((u-d[i])/h)[:,None]; h=h[:,None]
    C=(2*f**3-3*f**2+1)*P[i]+(f**3-2*f**2+f)*h*m[i]+(3*f**2-2*f**3)*P[i+1]+(f**3-f**2)*h*m[i+1]; L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; q=np.linspace(0,L[-1],n); return np.stack([np.interp(q,L,C[:,k]) for k in range(3)],1)
def tube(C,r,k=10):
    T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); A=np.cross(T,[0,0,1.]); A/=np.linalg.norm(A,axis=1,keepdims=True); B=np.cross(T,A); a=np.arange(k)/k*2*np.pi; return (C[:,None]+r*(A[:,None]*np.cos(a)[None,:,None]+B[:,None]*np.sin(a)[None,:,None])).reshape(-1,3)
def setup(d,sol=True):
    import model,os
    p=os.path.join(d,'solve.npz'); model.SOL=dict(np.load(p)) if sol else None; T=load(d)
    for t in T:
        keep=t.v[:,2]>-t.ch-8.5; ix=-np.ones(len(t.v),int); ix[keep]=np.arange(keep.sum()); t.f=t.f[keep[t.f].all(1)]; t.f=ix[t.f]; t.v=t.v[keep]; q=np.clip((-t.v[:,2]-t.ch-.2)/2.6,0,1)[:,None]; t.v[:,:2]*=1-.33*q; t.lo=t.v; t.seat=seat(t)
    F={a:[t for t in T if t.a==a] for a in 'UL'}
    for a in 'UL':                                    # bracket prescription: base thickness puts every slot on one smooth curve in the final pose
        c=CU[a]; o=[]
        for t in F[a]: K=pose(t,1.)@t.seat; o.append(c.inv(K[None,:2,3])[1][0])
        tg=np.median(sorted(o)[-6:])+1.0 
        for t,q in zip(F[a],o): t.so=float(np.clip(tg-q,1.05,1.75))
    return F
