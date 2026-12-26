# numpy/scipy: tropical island world -> height (RG 16 bit), light map (sun shadow, AO, canopy, shore distance), trees, preview
import numpy as np, json, sys
from scipy import ndimage as nd
from PIL import Image
out=sys.argv[1]; N=1024; W=2560.; c=W/N; rng=np.random.default_rng(11)
X,Z=np.meshgrid((np.arange(N)+.5)*c-W/2,(np.arange(N)+.5)*c-W/2)
def noise(f,seed,o=5,g=.5):
    r=np.random.default_rng(seed); s=0;a=1;t=0
    for i in range(o):
        n=int(W*f*2**i)+4; G=r.standard_normal((n,n)); u=(X/W+.5)*(n-4)+1; v=(Z/W+.5)*(n-4)+1; s=s+a*nd.map_coordinates(G,[v,u],order=3); t+=a*a; a*=g
        if W/n<c*2: break
    return s/np.sqrt(t)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
wx=X+55*noise(1/260,1)+12*noise(1/60,2); wz=Z+55*noise(1/260,3)+12*noise(1/60,4)
# coast: crescent around a lagoon open to the south (z>0) + islets
def ball(x,z,rx,rz,rot=0): a=np.cos(rot)*(wx-x)+np.sin(rot)*(wz-z); b=-np.sin(rot)*(wx-x)+np.cos(rot)*(wz-z); return (1-np.sqrt((a/rx)**2+(b/rz)**2))*min(rx,rz)
def smax(a,b,k=40): h=np.clip(.5+.5*(a-b)/k,0,1); return b*(1-h)+a*h+k*h*(1-h)
f=ball(-40,-420,430,210); f=smax(f,ball(-430,-160,190,330,.25)); f=smax(f,ball(370,-230,180,300,-.35)); f=smax(f,ball(-450,190,90,170,-.35)); f=smax(f,ball(470,70,75,170,.3))
for x,z,a,b,r in [(-820,520,95,60,.4),(760,560,110,60,-.5),(120,830,120,45,.1),(-960,-640,90,120,.2),(930,-560,130,80,.3),(-250,620,60,28,.2)]: f=np.maximum(f,ball(x,z,a,b,r))
land=f>0; d=(nd.distance_transform_edt(land)-nd.distance_transform_edt(~land))*c; d=nd.gaussian_filter(d,1.2)
n1=noise(1/170,5,6); n2=noise(1/45,6,4); rg=1-np.abs(noise(1/120,7,5))
# land base
beach=.085*np.clip(d,0,34); hill=ss(24,190,d)*(38+20*n1+16*rg)+ss(20,60,d)*(4+3*n2)
H=np.where(d>0,beach+hill,0)
# seabed: shallow lagoon, sandbars, reef rim, then deep
lag=np.exp(-(((X-10)/430)**2+((Z-60)/330)**2)**2); o=np.clip(-d,0,None); shelf=95+45*noise(1/330,8,3)
bed=-(.055*np.minimum(o,40)+.028*np.clip(o-40,0,shelf-40)+.30*np.clip(o-shelf,0,130)); bed-=1.1*np.clip(noise(1/70,9,4),-.6,2)*ss(8,40,o)
bed=np.where(lag>.02,bed*(1-lag)+lag*np.maximum(bed,-(1.2+.028*o)-1.3*np.clip(noise(1/90,10,4),0,2)),bed)
bar=ss(.62,1.5,noise(1/150,12,4)-.55*np.abs((np.hypot(X-10,Z-60)-430)/70))*ss(0,60,Z+40); bed=bed*(1-bar)+bar*.9
H=np.where(d>0,H,np.minimum(bed,1.1))
# granite domes and spires: profile with fluted sides
def peak(x,z,R,h,n,fl,seed,sq=1.,rot=0,lean=0):
    r=np.random.default_rng(seed); dx=X-x; dz=Z-z; a=np.cos(rot)*dx+np.sin(rot)*dz; b=(-np.sin(rot)*dx+np.cos(rot)*dz)/sq; th=np.arctan2(b,a); q=np.hypot(a+lean*R*.2,b)/R
    fr=0
    for k,am in ((5,.07),(11,.075),(19,.055),(33,.03)): p=r.uniform(0,6.3); fr=fr-am*fl*np.abs(np.sin(th*k/2+p+.5*n2*.5+1.2*np.sin(q*3+p)*.3))**.6*1.6
    q=q*(1-fr)*(1+.05*n1); return h*np.clip(1-q**n,0,None)**.62*(1+.05*n2*ss(0,.5,1-q))
P=[(-70,-430,120,265,3.2,1.2,1,.7,.3),(60,-470,95,205,3.,1.1,2,.8,-.4),(-210,-400,100,170,3.4,1.2,3,.75,.8),(-420,-190,95,190,3.2,1.3,4,.7,1.3),(-460,-60,75,130,3.6,1.1,5,.8,1.),(-350,-310,70,120,3.,1.,6,.9,.2),(200,-400,85,135,3.2,1.2,7,.7,-.2),(360,-260,100,180,3.3,1.3,8,.7,-1.),(420,-120,70,115,3.6,1.1,9,.8,-1.2),(-440,130,48,75,3.4,1.,10,.8,1.4),(460,60,42,68,3.4,1.,11,.8,-1.3),(-960,-650,60,120,3.4,1.1,12,.8,.4),(930,-560,75,150,3.2,1.2,13,.7,.2),(760,560,45,70,3.5,1.,14,.75,-.5),(-820,520,42,80,3.6,1.,15,.8,.4)]
pk=np.zeros_like(H)
for p in P: pk=np.maximum(pk,peak(*p[:7],sq=p[7],rot=p[8]))
H=np.where(pk>1,np.maximum(H,0)+pk*(1-.12*ss(0,60,H)),H)
S0=np.hypot(*np.gradient(H,c)); H+=ss(.8,1.6,S0)*(1.6*n2+1.2*noise(1/14,14,3)); H=nd.gaussian_filter(H,.55)
# sea stacks (meshes in the game; here only their shadow, shore ring and trees)  x z radius height
ST=[(-300,520,19,82),(-365,560,15,58),(-255,590,13,47),(-330,640,17,66),(330,560,18,76),(385,600,14,52),(300,640,16,62),(620,-20,17,70),(665,40,13,48),(-690,-330,18,74),(-730,-270,14,50),(60,760,15,60),(-640,250,14,55),(150,-760,20,85),(210,-800,14,54)]
HS=H.copy(); q=np.ones_like(H)
for x,z,r,h in ST: k=np.hypot(X-x,Z-z)<r*1.05; HS[k]=h; b=np.exp(-(np.hypot(X-x,Z-z)/(r*3.2))**2); H=np.maximum(H,-14*(1-b)-3.2*b-6*(1-b)*(np.hypot(X-x,Z-z)/(r*3))) if False else H
gz,gx=np.gradient(H,c); sl=np.hypot(gx,gz); ny=1/np.sqrt(1+sl*sl)
sun=np.array(json.load(open(out+'/../sun.json'))) if len(sys.argv)<3 else np.array(eval(sys.argv[2])); sun=sun/np.linalg.norm(sun)
# trees (x,z,scale,kind,yaw): poisson-ish jitter grid
TT=[]; g=4.9; m=int(W/g); jx=(np.arange(m*m)%m+rng.random(m*m))*g; jz=(np.arange(m*m)//m+rng.random(m*m))*g; ix=np.clip((jx/c).astype(int),0,N-1); iz=np.clip((jz/c).astype(int),0,N-1)
h=H[iz,ix]; s=sl[iz,ix]; dd=nd.gaussian_filter(d,2)[iz,ix]; cl=noise(1/60,20,3)[iz,ix]; u=rng.random(m*m); L=np.maximum(dd,0)
jung=(h>3.3)&(s<1.3+.25*cl)&(L>26)&(u<.93-.28*(cl<-.9)); palm=(h>1.5)&(h<9)&(s<.5)&(L>14)&(L<62)&(u<.30+.12*cl); top=(h>30)&(s<1.35)&(u<.55)
k=np.where(palm&~(jung&(rng.random(m*m)<.6)),0,np.where(jung|top,1+(rng.random(m*m)<.38),-1)); q=k>=0
sc=np.where(k==0,rng.uniform(.8,1.45,m*m),rng.uniform(.75,1.35,m*m)*(1+.25*np.clip(cl,-1,1.5)))
for x,z,r,hh in ST:
    for _ in range(int(r*1.7)): a=rng.random()*6.283; t=r*.92*rng.random()**.5; TT.append((x+t*np.cos(a),z+t*np.sin(a),hh-1.6-2.5*(t/r)**2,rng.uniform(.55,1.05),1+(rng.random()<.4),rng.random()))
T=np.stack([jx-W/2,jz-W/2,h,sc,k,rng.random(m*m)],1)[q]; nl=len(T); T=np.vstack([T,np.array(TT)]); print('trees',len(T),[(T[:,4]==i).sum() for i in range(3)],'Hmax',H.max())
# canopy height for shadows, then sun march + AO
C=np.zeros_like(H); D=np.zeros_like(H); TA=T; T=T[:nl]; ci=((T[:,0]+W/2)/c).astype(int),((T[:,1]+W/2)/c).astype(int); th=np.where(T[:,4]==0,11,9)*T[:,3]; o=np.argsort(th); C[ci[1][o],ci[0][o]]=th[o]; D[ci[1],ci[0]]=np.where(T[:,4]==0,.45,1); C=nd.grey_dilation(C,footprint=np.hypot(*np.mgrid[-1:2,-1:2])<1.3); D=np.clip(nd.gaussian_filter(D,1.1)*5,0,1)
def march(B,sunv,soft):
    sh=np.ones_like(H); hor=np.hypot(sunv[0],sunv[2]); ta=sunv[1]/hor; dx,dz=sunv[0]/hor,sunv[2]/hor; t=c*1.3
    yy,xx=np.mgrid[0:N,0:N].astype(float)
    while t<900: q=nd.map_coordinates(B,[yy+dz*t/c,xx+dx*t/c],order=1,mode='nearest'); sh=np.minimum(sh,np.clip(.5+(H+.6+ta*t-q)/(t*soft+1.5),0,1)); t*=1.09; t+=.6
    return sh
S=march(HS,sun,.05); SC=march(np.maximum(H+C*.92,HS),sun,.09)
ao=np.zeros_like(H); K=12
for i in range(K):
    a=i*2*np.pi/K; mx=np.zeros_like(H); yy,xx=np.mgrid[0:N,0:N].astype(float)
    for t in (4,9,18,36,70,130,240): mx=np.maximum(mx,(nd.map_coordinates(H,[yy+np.sin(a)*t/c,xx+np.cos(a)*t/c],order=1,mode='nearest')-H)/t)
    ao+=1-mx/np.sqrt(1+mx*mx)
ao/=K
lo,hi=-45.,300.; q=np.clip((H-lo)/(hi-lo)*65535,0,65535).astype(np.uint16); u8=lambda a:np.clip(a*255+.5,0,255).astype(np.uint8)
# shore distance measured from the water line (+land)
wl=HS>0; sd=nd.gaussian_filter((nd.distance_transform_edt(wl)-nd.distance_transform_edt(~wl))*c,1.); 
Image.fromarray(np.dstack([q>>8,q&255,u8(.5+sd/160)]).astype(np.uint8)).save(out+'/height.png',optimize=True)
Image.fromarray(np.dstack([u8(S),u8(ao),u8(SC)])).save(out+'/light.png',optimize=True)
Image.fromarray(np.dstack([u8(D),u8(.5+n1/6),u8(.5+n2/6)])).save(out+'/mask.jpg',quality=88)
T=TA; b=np.zeros((len(T),4),np.uint16); b[:,0]=(T[:,0]/W+.5)*65535; b[:,1]=(T[:,1]/W+.5)*65535; b[:,2]=(T[:,2]-lo)/(hi-lo)*65535; b[:,3]=(T[:,4].astype(int)<<14)|(np.clip((T[:,3]-.4)/1.8*127,0,127).astype(int)<<7)|(T[:,5]*127).astype(int); b.tofile(out+'/trees.bin')
json.dump(dict(W=W,N=N,lo=lo,hi=hi,stacks=ST,sun=[round(float(v),4) for v in sun]),open(out+'/world.json','w'))
sh=np.clip((-gx*sun[0]+sun[1]-gz*sun[2])*ny,0,1)*S*.9+.35*ao; col=np.where((H>0)[...,None],np.where((ny<.7)[...,None],(.85,.72,.52),np.where((H<3.2)[...,None],(.95,.9,.75),(.35,.5,.2))),np.array([.55,.9,.85])*np.exp(np.minimum(H,0)[...,None]*np.array([.35,.07,.05]))); col=col*(1-.65*D[...,None]*(H>0)[...,None])*np.where((H>0),sh,1)[...,None]
Image.fromarray(u8(col)).save(out+'/../preview.png')
