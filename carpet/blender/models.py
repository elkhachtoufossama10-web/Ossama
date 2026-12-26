# numpy: rider (MakeHuman CC0 base mesh, posed + dressed), sea stacks, boulders -> models.bin/json ; rug texture
import numpy as np, json, sys
from PIL import Image, ImageDraw, ImageFilter
mh,out=sys.argv[1:3]; B=bytearray(); J={}
def add(n,p,f,c,extra=None):
    p=np.asarray(p,float); lo=p.min(0); hi=p.max(0); q=((p-lo)/(hi-lo)*65535).astype('<u2'); f=np.asarray(f,'<u2').ravel(); c=np.clip(np.asarray(c)*255,0,255).astype('u1')
    J[n]=dict(o=len(B),nv=len(p),ni=len(f),lo=lo.round(4).tolist(),hi=hi.round(4).tolist())
    for b in (q.tobytes(),f.tobytes(),np.c_[c,np.full(len(c),255,'u1')].tobytes()): B.extend(b); B.extend(b'\0'*(-len(B)%4))
def norms(p,f): n=np.zeros_like(p); t=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]); [np.add.at(n,f[:,i],t) for i in range(3)]; return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-9)
V=[];F=[];g=''
for l in open(mh+'/base.obj'):
    if l[:2]=='v ': V.append([float(x) for x in l.split()[1:4]])
    elif l[:2]=='g ': g=l[2:].strip()
    elif l[:2]=='f ' and g=='body': F.append([int(x.split('/')[0])-1 for x in l.split()[1:]])
V=np.array(V)
for t in ('caucasian-male-young.target','universal-male-young-averagemuscle-averageweight.target'):
    for l in open(mh+'/'+t):
        if l[0]!='#' and l.strip(): i,x,y,z=l.split(); V[int(i)]+=[float(x),float(y),float(z)]
rig=json.load(open(mh+'/default.mhskel')); W=json.load(open(mh+'/default_weights.mhw'))['weights']; jt={k:V[v].mean(0) for k,v in rig['joints'].items()}; bn=rig['bones']; hd={k:jt[b['head']] for k,b in bn.items()}; tl={k:jt[b['tail']] for k,b in bn.items()}
def rot(a,b): a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); v=np.cross(a,b); c=a@b; K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c)
D={'spine05':(0,1,.02),'spine03':(0,1,.10),'spine01':(0,1,.16),'neck01':(0,1,.22),'head':(0,1,.12)}
for s,m in (('L',1),('R',-1)): D.update({f'upperleg01.{s}':(m*.80,-.10,.60),f'lowerleg01.{s}':(-m*.90,-.20,.06 if m>0 else .20),f'foot.{s}':(-m*.75,-.10,.62),f'upperarm01.{s}':(m*.34,-.90,.20),f'lowerarm01.{s}':(m*.22,-.36,.90),f'wrist.{s}':(m*.02,-.45,.9)})
G={}
def fk(k):
    if k in G: return G[k]
    par=bn[k]['parent']; R0,p0,h0=(np.eye(3),hd[k],hd[k]) if par is None else fk(par); p=p0+R0@(hd[k]-h0); R=R0
    if k in D:
        kk={'upperleg01':'lowerleg01','lowerleg01':'foot','upperarm01':'lowerarm01','lowerarm01':'wrist'}.get(k[:-2]); e=hd[kk+k[-2:]] if kk else tl[k]; r=rot(R0@(e-hd[k]),np.array(D[k],float)); R=r@R0
    G[k]=(R,p,hd[k]); return G[k]
P=np.zeros_like(V); ws=np.zeros(len(V)); dom=np.zeros(len(V)); dn=np.full(len(V),'',object); reg={}
def region(k):
    for a,b in (('upperleg','leg'),('lowerleg01','leg'),('lowerleg02','shin'),('pelvis','leg'),('root','leg'),('foot','foot'),('toe','foot'),('spine05','leg'),('spine','torso'),('breast','torso'),('clavicle','torso'),('shoulder','torso'),('upperarm','sleeve'),('lowerarm01','sleeve'),('lowerarm02','fore'),('wrist','hand'),('finger','hand'),('metacarpal','hand')):
        if a in k: return b
    return 'head'
rw={r:np.zeros(len(V)) for r in ('leg','shin','foot','torso','sleeve','fore','hand','head')}
for k,l in W.items():
    if k not in bn or not l: continue
    R,p,h=fk(k); i=np.array([a for a,_ in l],int); w=np.array([b for _,b in l],float); P[i]+=w[:,None]*((V[i]-h)@R.T+p); ws[i]+=w; rw[region(k)][i]+=w
used=np.unique(np.concatenate([np.array(f) for f in F])); P[ws>0]/=ws[ws>0,None]; mp=-np.ones(len(V),int); mp[used]=np.arange(len(used)); rest=V[used]*.1; P=P[used]*.1; rw={k:v[used] for k,v in rw.items()}; q=np.array([mp[f] for f in F if len(f)==4]); f=np.vstack([q[:,[0,1,2]],q[:,[0,2,3]]]); n=norms(P,f)
E=np.vstack([q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]]); E=np.vstack([E,E[:,::-1]]); deg=np.bincount(E[:,0],minlength=len(P)).astype(float)[:,None]
def smooth(a,k,m=1.):
    a=np.array(a,float); a=a[:,None] if a.ndim==1 else a
    for _ in range(k): s=np.zeros_like(a); np.add.at(s,E[:,0],a[E[:,1]]); a=a+(s/np.maximum(deg,1)-a)*m
    return a
R_=np.array(list(rw)); lab=R_[np.argmax(np.stack([rw[k] for k in R_]),0)]; is_=lambda *k:np.isin(lab,k)
waist=rest[:,1]; cloth_leg=smooth(is_('leg','shin')*1.,4)[:,0]; cloth_top=smooth(is_('torso','sleeve')*1.,3)[:,0]
Ps=smooth(P,14); kl=np.clip(cloth_leg*1.6-.3,0,1)[:,None]; kt=np.clip(cloth_top*1.6-.3,0,1)[:,None]; P=P*(1-kl)+Ps*kl; P=P*(1-kt*.8)+smooth(P,8)*kt*.8; n=smooth(norms(P,f),6); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
fold=lambda a,b,s:np.sin(P@np.array(a)*b+s+1.7*np.sin(P@np.array([31,17,23.])*.45))
leg=.034+.012*fold([.5,1.,.4],62,0)+.007*fold([1,.2,-.8],105,1); top=.016+.007*fold([.6,1,.2],70,2)+.004*fold([-.5,.6,1],120,1)
P=P+n*(kl[:,0]*leg+kt[:,0]*top*(1-kl[:,0]))[:,None]; vest=is_('torso')&(np.abs(rest[:,0])<.185); n2=norms(P,f)
col=np.zeros((len(P),3)); SK=(.50,.29,.18); col[:]=SK; fr=lambda c,k:np.array(c)*(1+k*(fold([.7,1,.3],58,.4))[:,None]*.5+0)
L=is_('leg','shin'); col[L]=fr((.62,.57,.47),.12)[L]; T=is_('torso','sleeve'); col[T]=fr((.84,.80,.72),.08)[T]; vf=smooth(vest*1.,1)[:,0]; op=(n2[:,2]>.45)&(np.abs(P[:,0])<.045); v=vest&~op; col[v]=fr((.028,.045,.17),.25)[v]; vv=smooth(v*1.,3)[:,0]; tk=np.exp(-((vv-.5)/.20)**2)*np.isin(lab,('torso','sleeve')); col=np.where(np.isin(lab,('torso','sleeve'))[:,None],np.array((.62,.58,.50))*(1-vv[:,None])+np.array((.028,.045,.17))*vv[:,None],col); col=col*(1-.8*tk[:,None])+np.array((.40,.24,.06))*.8*tk[:,None]; sash=(np.abs(rest[:,1]-np.median(rest[L&(rest[:,1]>np.percentile(rest[:,1],52)),1])-.03)<.055)&(np.abs(rest[:,0])<.24); col[sash]=(.55,.07,.05); P[sash]+=n2[sash]*.012; hd_=is_('head'); hy=P[hd_,1]; hair=hd_&(P[:,1]>np.percentile(hy,40))&(n2[:,2]<.35); col[hair]=(.035,.022,.016)
c0=P[hd_]; hc=np.array([0,(c0[:,1].max()*.45+c0[:,1].min()*.55),(c0[:,2].max()+c0[:,2].min())/2-.004]); topy=c0[:,1].max(); print('rider h',topy-P[:,1].min(),'verts',len(P),{k:int((lab==k).sum()) for k in R_})
base=P[:,1].min(); off=np.array([0,-base,-np.mean(P[is_('leg'),2])*.6]); add('rider',P+off,f,col)
# turban: wound cloth rolls around the skull
Q=[];FF=[];C=[]; ry=topy-.055
for r in range(9):
    a=np.linspace(0,2*np.pi,49); k=16; o=len(Q); t=r/8; rad=.094*(1-.62*t**2.2); tilt=.30*np.sin(r*2.4)*(1-t*.3); az=r*1.9
    for i,A in enumerate(a):
        cx=np.array([np.cos(A)*rad*.94,ry-.012+.017*r+np.sin(A-az)*rad*tilt*.55,np.sin(A)*rad*1.12]); d=np.array([np.cos(A),0,np.sin(A)]); thk=.026*(1-.25*t)
        for j in range(k+1): b=j/k*2*np.pi; w=thk*(1+.10*np.sin(b*5+A*2+r)); Q.append(cx+[0,0,hc[2]-.012]+d*np.cos(b)*w+np.array([0,1,0])*np.sin(b)*w*1.05); C.append(np.array((.03,.07,.24))*(1+.35*np.sin(b*5+A*2+r)*.6))
    for i in range(48):
        for j in range(k): u=o+i*(k+1)+j; FF+=[(u,u+1,u+k+1),(u+1,u+k+2,u+k+1)]
add('turban',np.array(Q)+off,FF,np.clip(C,0,1)); J['nape']=(np.array([0,ry-.03,hc[2]-.115])+off).round(3).tolist()
# sea stacks: undercut foot, strata ledges, wider brush-covered head
from scipy import ndimage as nd
def tileN(h,w,s,seed,o=4,g=.55):
    r=np.random.default_rng(seed); a=0;t=0
    for i in range(o): m=nd.zoom(r.standard_normal((h//(s>>i)+2 if (s>>i)>0 else h,max(3,w//max(1,s>>i)))),1,order=1); m=nd.map_coordinates(m,np.meshgrid(np.linspace(0,m.shape[0]-1.01,h),np.arange(w)/w*m.shape[1],indexing='ij'),order=3,mode='grid-wrap'); a=a+m*g**i; t+=g**(2*i)
    return a/np.sqrt(t)
for s in range(5):
    r=np.random.default_rng(40+s); h,w=84,72; y=np.linspace(0,1,h)[:,None]; A=np.arange(w)[None]/w*2*np.pi; prof=1.02-.20*np.exp(-((y-.045)/.035)**2)-.17*np.sin(np.pi*np.clip((y-.05)/.9,0,1))+.16*np.clip((y-.72)/.28,0,1)**1.4; prof=prof*(1-np.clip((y-.955)/.045,0,1)**2.2*.97)
    st=np.interp(y+.012*tileN(h,w,24,s+3,2),np.linspace(0,1,24),r.uniform(-1,1,24)); R=prof*(1+.055*st+.13*tileN(h,w,28,s+9,2)+.055*tileN(h,w,9,s+19,3)+.07*np.cos(2*A+s)-.05*np.abs(np.sin(A*4+s+2*tileN(h,w,30,s+7,1)))); lx=.10*np.sin(y*2.4+s)*r.choice([-1,1]); p=np.stack([np.cos(A)*R+lx,np.broadcast_to(y*1.05-.05,R.shape),np.sin(A)*R+lx*.6],-1).reshape(-1,3); I=[]
    for i in range(h-1):
        for j in range(w): a,b=i*w+j,i*w+(j+1)%w; I+=[(a,a+w,b),(b,a+w,b+w)]
    cav=R-nd.gaussian_filter(R,5,mode=('nearest','wrap')); add('stack%d'%s,p,I,np.repeat(np.clip(.72+cav*3.2,.2,1).reshape(-1,1),3,1))
for s in range(3):
    h,w=20,28; t=np.linspace(0,np.pi,h)[:,None]; A=np.arange(w)[None]/w*2*np.pi; R=1+.16*tileN(h,w,10,60+s,3); R=np.minimum(R,1.05+.1*np.cos(A*3+s)); p=np.stack([np.sin(t)*np.cos(A)*R*1.2,np.cos(t)*R*.72,np.sin(t)*np.sin(A)*R],-1).reshape(-1,3); I=[]
    for i in range(h-1):
        for j in range(w): a,b=i*w+j,i*w+(j+1)%w; I+=[(a,b,a+w),(b,b+w,a+w)]
    add('rock%d'%s,p,I,np.full((len(p),3),.75))
open(out+'/models.bin','wb').write(B); json.dump(J,open(out+'/models.json','w')); print('models',len(B))
# rug: hand-knotted look, original pattern
w,h=768,1088; S=2; im=Image.new('RGB',(w*S,h*S),(24,22,44)); d=ImageDraw.Draw(im); RED=(158,22,20); DR=(112,12,16); NV=(22,24,52); CR=(228,205,160); GO=(200,140,52); TE=(40,92,98)
def box(m,c): d.rectangle([m*S,m*S,(w-m)*S-1,(h-m)*S-1],fill=c)
def poly(cx,cy,r,k,c,ph=0,sx=1,sy=1,inner=None):
    p=[]; kk=k*2 if inner else k
    for i in range(kk): a=ph+2*np.pi*i/kk; q=r*(inner if inner and i%2 else 1); p.append(((cx+np.cos(a)*q*sx)*S,(cy+np.sin(a)*q*sy)*S))
    d.polygon(p,fill=c)
def flower(x,y,r,a=CR,b=RED,c=GO):
    for i in range(8): t=i*np.pi/4; poly(x+np.cos(t)*r*.62,y+np.sin(t)*r*.62,r*.36,10,a if i%2 else b)
    poly(x,y,r*.36,10,c)
box(0,NV); box(10,CR); box(16,NV); box(30,GO); box(35,RED)
for m,st,c1 in ((46,26,CR),):
    for x in np.arange(m,w-m+1,(w-2*m)/26): [poly(x,yy,8,4,c1) for yy in (m-1,h-m+1)]
    for y in np.arange(m,h-m+1,(h-2*m)/38): [poly(xx,y,8,4,c1) for xx in (m-1,w-m+1)]
box(58,GO); box(63,NV); nx,ny_=8,12
for i in range(nx+1):
    x=100+(w-200)*i/nx; [flower(x,yy,26,*((CR,RED,GO) if i%2 else (GO,TE,CR))) for yy in (100,h-100)]
    if i<nx: [poly(x+(w-200)/nx/2,yy,9,4,TE,0,1,1.8) for yy in (100,h-100)]
for i in range(1,ny_):
    y=100+(h-200)*i/ny_; [flower(xx,y,26,*((CR,RED,GO) if i%2 else (GO,TE,CR))) for xx in (100,w-100)]
box(137,GO); box(142,CR); box(148,DR); box(158,RED); cx,cy=w/2,h/2
for y in np.arange(180,h-175,44):
    for x in np.arange(180,w-175,44): k=int((x+y)//44)%2; poly(x,y,6,4,GO if k else DR); poly(x+22,y+22,10,8,DR,0,1,1,.4)
for sx in (-1,1):
    for sy in (-1,1):
        X0,Y0=cx+sx*(w/2-158),cy+sy*(h/2-158); d.polygon([(X0*S,Y0*S),((X0-sx*150)*S,Y0*S),((X0-sx*105)*S,(Y0-sy*55)*S),((X0-sx*60)*S,(Y0-sy*110)*S),(X0*S,(Y0-sy*190)*S)],fill=NV); flower(X0-sx*48,Y0-sy*55,34); flower(X0-sx*105,Y0-sy*22,15,GO,TE,CR); flower(X0-sx*20,Y0-sy*130,15,GO,TE,CR)
poly(cx,cy,236,16,GO,0,.80,1.22,.86); poly(cx,cy,228,16,NV,0,.80,1.22,.86); poly(cx,cy,186,16,CR,.2,.80,1.18,.88); poly(cx,cy,180,16,RED,.2,.80,1.18,.88)
for i in range(16): a=i*np.pi/8; flower(cx+np.cos(a)*204*.79,cy+np.sin(a)*204*1.2,17,CR if i%2 else GO,TE,RED)
for i in range(12): a=i*np.pi/6; flower(cx+np.cos(a)*118*.8,cy+np.sin(a)*118*1.15,22,CR if i%2 else GO,NV,GO)
poly(cx,cy,74,12,GO,0,.9,1.1,.8); poly(cx,cy,66,12,NV,0,.9,1.1,.8); flower(cx,cy,46,CR,RED,GO); flower(cx,cy,20,GO,NV,RED)
a=np.asarray(im.resize((w,h),Image.LANCZOS)).astype(float); r=np.random.default_rng(3); yy,xx=np.mgrid[0:h,0:w]; k=1+.10*r.standard_normal((h,w,1))+.07*(nd.gaussian_filter(r.standard_normal((h,w)),(1.2,30))*12)[...,None]*.6; k*=(.90+.10*np.sin(xx*np.pi/1.5)*np.sin(yy*np.pi/1.5))[...,None]; Image.fromarray(np.clip(a*k,0,255).astype(np.uint8)).save(out+'/rug.jpg',quality=88)
