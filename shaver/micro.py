# Shot D: cross-section of skin, one slot of the cap and a cutter blade. Unit = 0.1 mm (hair about 0.11 mm thick). Local clock 0..15.5 s.
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from common import *
rng=np.random.default_rng(11); P,SL=7.,4.; ZB,ZC=.12,1.22; RH=.56; FR=[-7,0,7]; TOP=36
steel=mat('steel',(.50,.55,.62),.30,1); noise(steel,3,.05,.05,(1,.1,1)); blm=mat('blade',(.86,.87,.90),.20,1); noise(blm,1.2,.06,.05,(.3,6,.3)); sec=mat('sec',(.42,.47,.54),.42,.75); noise(sec,2.2,.22,.06,(.25,1,7))
skin=mat('skin',(.7,.4,.3),.5,0,.25,(1,.35,.22),.9,.12); vcol(skin); noise(skin,1.1,.35,.10); noise(skin,4,.25,.05); hair=mat('hair',(.085,.034,.014),.36,0,0,coat=.3); noise(hair,2.2,.28,.05,(1,1,3.2)); cutm=mat('cut',(.50,.27,.13),.55); med=mat('med',(.10,.05,.03),.6)
# blade clock: position of the leading edge along x at each time
TK=np.linspace(0,16,1601); KX=[(3.0,-30),(4.6,-9.6),(5.6,-2.6),(8.2,1.85),(8.7,2.5),(9.8,7.2),(11.0,112)]
def pch(K):
    from numpy import interp
    K=np.array(K,float); h=np.diff(K[:,0]); d=np.diff(K[:,1])/h; m=np.zeros(len(K)); m[1:-1]=2*d[:-1]*d[1:]/(d[:-1]+d[1:]); m[0]=d[0]*.3+6; m[-1]=d[-1]
    i=np.clip(np.searchsorted(K[:,0],TK,'right')-1,0,len(h)-1); s=(TK-K[i,0])/h[i]; o=(2*s**3-3*s**2+1)*K[i,1]+(s**3-2*s**2+s)*h[i]*m[i]+(3*s**2-2*s**3)*K[i+1,1]+(s**3-s**2)*h[i]*m[i+1]; return np.where(TK<K[0,0],K[0,1],np.where(TK>K[-1,0],K[-1,1],o))
EDGE=pch(KX); edge=lambda t: float(np.interp(t,TK,EDGE))
def bar(n,y0,y1,x,m):
    a=np.linspace(0,np.pi/2,6); r=.42; w=(P-SL)/2; Q=[(-w,ZC),(w,ZC)]+[(w-r+r*np.cos(q),ZB+r-r*np.sin(q)) for q in a]+[(-w+r-r*np.sin(q),ZB+r-r*np.cos(q)) for q in a]; k=len(Q); V=[(x+p,y,q) for y in(y0,y1) for p,q in Q]; F=[tuple(range(k)),tuple(range(2*k-1,k-1,-1))]+[(i,k+i,k+(i+1)%k,(i+1)%k) for i in range(k)]
    o=mesh(n,V,F,[m,sec],False); o.data.polygons[0].material_index=1; b=o.modifiers.new('b','BEVEL'); b.width=.035; b.segments=2; b.limit_method='ANGLE'; b.angle_limit=.8; return o
CAP=bpy.data.objects.new('cap',None); sc.collection.objects.link(CAP)
for i in range(-4,4): bar('bar',-1.0,26,P*(i+.5),steel).parent=CAP
RK=.34
def bladeo():
    Q=[(0,0),(-.10,.30),(-.02-RK*1.2,1.5)]; Q=[(0,0),(-RK*34,34),(-RK*34-4.6,34),(-2.6,1.3),(-1.0,.22)]; k=5; V=[(p,y,ZC+.03+q) for y in(-1.0,26) for p,q in Q]; o=mesh('blade',V,[tuple(range(k))[::-1],tuple(range(k,2*k))]+[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)],[blm,sec],False); o.data.polygons[0].material_index=1; b=o.modifiers.new('b','BEVEL'); b.width=.03; b.segments=2; return o
BL=[bladeo() for _ in range(4)]
# hairs: (x, y, length, rooted)
HS=[(x,0.,l,True) for x,l in zip(FR,(10.5,12.,9.5))]
for i in range(-3,4):
    for y in (3.4,6.6,10.2,14.2,18.5,23): HS.append((P*i+rng.uniform(-.7,.7),y+rng.uniform(-.8,.8),rng.uniform(8,13),False))
NS=14; A=np.arange(NS)/NS*2*np.pi
def tube(C,rad):
    d=np.gradient(C,axis=0); d/=np.linalg.norm(d,axis=1,keepdims=True); a=np.cross(d,[0,1,0]); a/=np.linalg.norm(a,axis=1,keepdims=True); b=np.cross(d,a); return (C[:,None]+rad[:,None,None]*(a[:,None]*np.cos(A)[:,None]+b[:,None]*np.sin(A)[:,None])).reshape(-1,3)
def caps(C,i,V): n=len(C)*NS; c=C[i]; E_=V[(i%len(C))*NS:(i%len(C))*NS+NS]; return np.r_[E_,c+(E_-c)*.42,c[None]]
def hairmesh(n,N,end):
    F=gridf(N,NS,True).tolist(); o=N*NS; c=o+2*NS; j=np.arange(NS); k=(j+1)%NS; s=1 if end else -1; F2=[(o+a,o+b,o+NS+b,o+NS+a)[::s] for a,b in zip(j,k)]; F3=[(o+NS+a,o+NS+b,c)[::s] for a,b in zip(j,k)]; ob=mesh(n,np.zeros((c+1,3)),[tuple(f) for f in F]+F2+F3,[hair,cutm,med]); mi=np.r_[np.zeros(len(F)),np.ones(NS),np.full(NS,2)].astype(np.int32); ob.data.polygons.foreach_set('material_index',mi); return ob
NL,NU=40,26
OB=[(hairmesh('lo',NL,True),hairmesh('up',NU,False)) for _ in HS]
ROOT=-19.
def drag(z): return np.clip((z+2.6)/(ZC+2.6),0,None)**2.4
def state(h,t):
    x,y,L,_=h; w=round(x/P)*P+SL/2; E=max(edge(t)-24*k if False else edge(t),-99); dm=w-RH-x; d=min(max(E-(x-RH),0),dm); tau=E-w
    if tau<0: return d,d/dm,None
    return dm*math.exp(-tau/1.6)*math.cos(tau*1.5),1,tau
def lean(h,z):                                                   # natural curve of the free hair
    x,y,L,_=h; s=math.sin(x*3.1+y*1.7); return .012*s*np.clip(z-ZC,0,None)**1.7
def puthair(i,t,cz):
    h=HS[i]; x,y,L,rt=h; d,f,tau=state(h,t); lo,up=OB[i]; lag=e((t-2.2)*2)*0
    z=np.linspace(ROOT if rt else -1.2,ZC,NL); rad=np.full(NL,RH)
    if rt: q=np.clip((z-ROOT)/3.4,0,1); rad=RH*(1+1.15*np.exp(-((z-ROOT-1.3)/1.15)**2))*np.clip((z-ROOT)/.5+.35,0,1)**.5
    C=np.c_[x+d*drag(z),np.full(NL,y),z]; V=tube(C,rad); setv(lo,np.r_[V,caps(C,-1,V)])
    z=np.linspace(ZC,ZC+L,NU); s=z-ZC; rad=RH*(1-.10*s/L); rad[-1]*=.75
    w=round(x/P)*P+SL/2; push=min(2*RH,max(0,edge(t)-(w-2*RH)))
    if tau is None: C=np.c_[x+d+push*np.clip(s/1.6,0,1)**1.3-RK*f*s*np.clip(s/2,0,1)+lean(h,z)*(1-f),np.full(NU,y),z]
    else:
        a=.03*tau; m=math.exp(-tau/.8); X=w-RH+2*RH*(m*np.clip(s/1.6,0,1)**1.3+1-m)-RK*s*(m*np.clip(s/2,0,1)+1-m); C=np.c_[X,np.full(NU,y),z]; o=np.array([X[0],y,ZC]); q=C-o; c,sn=math.cos(-a),math.sin(-a); q=np.c_[q[:,0]*c-q[:,2]*sn,q[:,1]-.05*tau*q[:,2]*.1,q[:,0]*sn+q[:,2]*c]; C=q+o+np.array([tau+.02*tau,-.0*tau,.9*tau])
    V=tube(C,rad); setv(up,np.r_[V,caps(C,0,V)]); up.hide_render=tau is not None and tau>40
# skin block: cut face with follicles + top surface
xg=np.linspace(-20,20,481); zg=np.linspace(0,-TOP,420); yg=np.linspace(0,26,110)[1:]; Xf,Sf=np.meshgrid(xg,zg); nx=len(xg)
def wid(z): return (.66+.20*np.clip(-z/10,0,1)+.95*np.exp(-((z-ROOT-1.2)/1.7)**2))*np.sqrt(1-np.clip((ROOT+1.0-z)/2.1,0,1)**2)
def top(x,y,pr): 
    u=(x/P-np.round(x/P))*P; b=.30*pr*np.cos(np.pi*np.clip(u/(SL+1.2),-.5,.5))**2-.10*pr; w=.10*np.sin(x*1.9+.8*np.sin(y*.7))*np.sin(y*1.3+x*.4)*(1-.7*pr); p=0
    for h in HS: p=p+.42*np.exp(-((x-h[0])**2+(y-h[1])**2)/.85)
    return b+w-p
lx=np.sin(Xf*.9)*.35+np.sin(Xf*2.3+1)*.22; fx=np.zeros_like(Xf); dst=np.full_like(Xf,9.)
def paint():
    z=Sf; L=[(0,(.86,.60,.42)),(-.35,(.84,.48,.32)),(-.6,(.70,.24,.15)),(-1.9,(.62,.18,.12)),(-2.3,(.84,.37,.28)),(-9,(.80,.33,.26)),(-20.5,(.74,.27,.22)),(-22,(.92,.62,.20)),(-60,(.95,.66,.20))]; zz=z+lx*np.clip(-z/1.5,0,1)*np.where(z<-15,2.5,1); c=np.stack([np.interp(-zz,[-a for a,_ in L],[q[k] for _,q in L]) for k in range(3)],-1)
    fib=.05*np.sin(z*2.1+np.sin(Xf*.8)*2+Xf*.6)*(z<-2.3)*(z>-21); c*=(1+fib)[...,None]
    for c0 in FR:
        g=np.where(z<ROOT-1.1,np.hypot(Xf-c0,z-ROOT+1.1),np.abs(Xf-c0)); w=wid(z); k=g-w; s=np.exp(-(np.clip(k,0,None)/.45)**2)[...,None]; c=c*(1-s*.75)+np.array([.90,.55,.42])*s*.75; i=(k<0)[...,None]; q=np.clip(k/.12+.5,0,1)[...,None]; c=np.array([.50,.17,.12])*(1-q)+c*q
    return c
cf=paint(); Xt,Yt=np.meshgrid(xg,yg); ct=np.ones(Xt.shape+(3,))*np.array([.80,.44,.29])
for h in HS: ct*=(1-.35*np.exp(-((Xt-h[0])**2+(Yt-h[1])**2)/.9))[...,None]
dep=np.zeros_like(Xf)
for c0 in FR:
    w=wid(Sf); dep=np.maximum(dep,np.sqrt(np.clip(w**2-(Xf-c0)**2,0,None))*1.1)
ids_f=np.arange(len(zg)*nx).reshape(len(zg),nx); ids_t=np.arange(len(yg)*nx).reshape(len(yg),nx)+ids_f.size; G=np.r_[ids_t[::-1],ids_f]; Fs=np.stack([G[:-1,:-1],G[1:,:-1],G[1:,1:],G[:-1,1:]],-1).reshape(-1,4); SK=mesh('skin',np.zeros((G.size,3)),Fs,skin,True,np.r_[cf.reshape(-1,3),ct.reshape(-1,3)])
def putskin(t,pr):
    Zf=Sf+top(xg,0,pr)[None]*np.exp(Sf/2.5); Zt=top(Xt,Yt,pr); df=np.zeros_like(Xf); dt=np.zeros_like(Xt)
    for h in HS:
        d=state(h,t)[0]
        if abs(d)>1e-3: df+=d*np.exp(-((Xf-h[0])**2+h[1]**2)/3.)*drag(Sf); dt+=d*drag(0.)*np.exp(-((Xt-h[0])**2+(Yt-h[1])**2)/3.)
    setv(SK,np.r_[np.stack([Xf+df,dep,Zf],-1).reshape(-1,3),np.stack([Xt+dt,Yt,Zt],-1).reshape(-1,3)])
area((-26,22,34),(18,40),24000,(1,.95,.88)); area((30,14,10),(10,46),17000,(.84,.92,1)); area((0,40,4),(50,20),11000); area((0,-20,40),(40,24),5200,(1,.92,.86)); world((.30,.33,.37),.45)
def show(t):
    ld=17*(1-e(t/1.9))+20*e((t-11.1)/1.7); CAP.location.z=ld; pr=(1-min(1,ld/1.2)); putskin(t,pr)
    for i in range(len(HS)): puthair(i,t,ld)
    E=edge(t)
    for k,b in enumerate(BL): b.location=(E-26*k,0,ld); b.hide_render=t<2.9 or abs(E-26*k)>45 or t>11.2
    K=[(0,(0,-3.6,62,13)),(1.9,(0,-3.6,58,13)),(4.6,(.6,1.8,40,11)),(5.8,(.9,2.3,25,6.5)),(8.9,(1.2,2.5,23,6)),(10.6,(.4,1.0,46,14)),(11.3,(0,-2,52,15)),(13.2,(0,-7.5,55,12)),(16,(0,-7.5,51,11))]
    x,z,D,H=key(t,K); look((x-.10*D,-D,z+H),(x,0,z),58,(0,0,1),None if D>50 else 9); lights((x,0,z))
    d=state(HS[1],t)[0]; w=SL/2
    return {'bar':proj((P/2,-1,ld+.6)),'slot':proj((0,-.6,ZC)),'edge':proj((E,-1,ZC+.1)),'face':proj((E-2.4,-1,ZC+4)),'hair':proj((FR[1]+d,0,ZC+5)),'stub':proj((0,0,.9)),'root':proj((0,-.5,ROOT+1.5)),'skin':proj((-3.5,0,-.2)),'mid':proj((0,-.5,-9))}
run(show)
