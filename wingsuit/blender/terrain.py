# python terrain.py assets : 4 x 8 km canyon -> height.png (16 bit in R,G) + mask.jpg (R forest, G baked sun shadow, B ambient light) + world.json
import numpy as np, sys, json
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
out=sys.argv[1]; NX,NZ,S=1024,2048,4.0; rng=np.random.default_rng(11)
X,Z=np.meshgrid((np.arange(NX)-NX/2)*S,np.arange(NZ)*S)
def noise(x,z,f,seed):
    r=np.random.default_rng(seed); a=r.random((256,256))*2*np.pi; gx,gz=np.cos(a),np.sin(a); x=x*f+37.3; z=z*f+11.7; i=np.floor(x).astype(int); j=np.floor(z).astype(int); u=x-i; v=z-j
    g=lambda di,dj: gx[(j+dj)%256,(i+di)%256]*(u-di)+gz[(j+dj)%256,(i+di)%256]*(v-dj)
    s=u*u*u*(u*(u*6-15)+10); t=v*v*v*(v*(v*6-15)+10); return ((g(0,0)*(1-s)+g(1,0)*s)*(1-t)+(g(0,1)*(1-s)+g(1,1)*s)*t)*1.5
def fbm(x,z,f,o,seed): return sum(noise(x,z,f*2.03**k,seed+k)*.5**k for k in range(o))
def ridged(x,z,f,o,seed):
    s=0;w=1;a=1;t=0
    for k in range(o): n=(1-np.abs(noise(x,z,f*2.05**k,seed+k)))**2; s=s+n*a*w; t+=a; w=np.clip(n*1.5,0,1); a*=.5
    return s/t
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
z=np.arange(NZ)*S
xr=330*np.sin(z/760+.4)+85*np.sin(z/345+1)+18*np.sin(z/171); xr*=ss(-200,900,z)*(1-.6*ss(6700,7600,z))
falls=[(1050,130),(2150,120),(3300,150),(4500,110),(5650,120)]                 # (z, drop) of the river's waterfalls
lv=30+(8192-z)*.022+sum(h*(1-ss(a-10,a+14,z)) for a,h in falls)
lake=ss(6650,7150,z); lv=lv*(1-lake)+lv[int(7150/S)]*lake; lv=np.minimum.accumulate(lv)
wx=X+45*fbm(X,Z,1/420,3,5)+12*fbm(X,Z,1/90,3,9); XR=xr[:,None]; LV=lv[:,None]; d=np.abs(wx-XR)*np.where(1,1,1); d0=np.abs(X-XR+7*noise(X,Z,1/60,77))
LVs=gaussian_filter(lv,45)[:,None]                                              # broad valley follows a smoothed river so side walls don't step with the falls
W=(84+46*noise(X,Z,1/500,21)+30*noise(X*0,Z,1/300,3))*(1-0)+ss(6300,7100,Z)*430; W=np.maximum(W,56)
cliff=(330+170*fbm(X,Z,1/900,2,31))*(1-.75*ss(6300,7300,Z)); e=d-W; steep=235+130*noise(X,Z,1/600,41)
wall=cliff*ss(0,1,e/steep)*(.80+.34*ridged(X,Z,1/420,3,51))
m=ss(60,1500,e); mount=m*(260+1050*ridged(X,Z,1/1500,8,61))*(1-.35*ss(6300,7600,Z))
g=np.clip(e/420,0,1)*(1-.0*m); gull=g*120*(ridged(wx,Z,1/430,5,71)-.55)
H=LV*(1-ss(0,240,e))+LVs*ss(0,240,e)+np.clip(d,0,W)*.05+wall+mount+gull+fbm(X,Z,1/70,5,81)*(3+7*np.clip(e/60,0,1))

for q,k,sd in ((74,.80,91),(27,.62,97)):
    t=H/q+.55*fbm(X,Z,1/340,3,sd); st=np.floor(t)+ss(.30,.72,t-np.floor(t)); H=H+(st-t)*q*k*ss(8,60,e)*(1-.7*ss(450,1300,e))   # rock bands on the cliffs
rw=(15+5*np.sin(z/140))[:,None]+lake[:,None]*np.clip(330+90*np.sin(z/210)[:,None]-0,0,500)*(1-ss(7750,8000,Z))
H=np.maximum(H,LV+1.2+np.clip(d0-rw,0,60)*.06); H=H*ss(0,26,d0-rw)+(LV-3.5-5*lake[:,None])*(1-ss(0,26,d0-rw))
H=np.where(d0<rw+26,H,np.maximum(H,LV+1.5)).astype(np.float32)
edge=np.maximum(ss(1750,2048,np.abs(X)),ss(7850,8192,Z)*ss(200,900,d)); H+=edge*180
a=np.radians(43); az=np.radians(145); sun=np.array([np.sin(az)*np.cos(a),np.sin(a),np.cos(az)*np.cos(a)])   # sun behind and to the side: the flyer's shadow runs ahead of them
gz,gx=np.gradient(H,S); n=1/np.sqrt(1+gx**2+gz**2)
jj,ii=np.mgrid[0:NZ,0:NX].astype(np.float32); sh=np.ones_like(H); h2=np.hypot(sun[0],sun[2])
t=6.
while t<3200: hh=map_coordinates(H,[jj+sun[2]/h2*t/S,ii+sun[0]/h2*t/S],order=1,mode='nearest'); sh=np.minimum(sh,np.clip(.5+(H+1+t*sun[1]/h2-hh)/(2+t*.035),0,1)); t*=1.045; t+=2
ao=np.ones_like(H)
for r,k in ((3,.012),(12,.006),(40,.0022)): ao-=np.clip((gaussian_filter(H,r)-H)*k,-.05,.33)
ao=np.clip(ao,.25,1)
slope=1-n; alt=H-LVs
f=ss(-.12,.22,fbm(X,Z,1/240,4,101)+.20)*(1-ss(.27,.42,slope))*(1-ss(620,860,alt))*ss(4,16,H-LV)*(1-.93*ss(6500,6900,Z)*(1-ss(0,120,d-W+40)))
v=np.clip((H+50)/2600*65535,0,65535).astype(np.uint16); Image.fromarray(np.dstack([v>>8,v&255,v*0]).astype(np.uint8)).save(out+'/height.png',optimize=True)
Image.fromarray((np.dstack([f,sh,ao])*255).astype(np.uint8)).save(out+'/mask.jpg',quality=88,subsampling=0)
json.dump(dict(river=[round(float(q),1) for q in xr[::4]],level=[round(float(q),2) for q in lv],width=[round(float(q),1) for q in rw[::4,0]] if rw.shape[1]==1 else [round(float(q),1) for q in rw[::4].mean(1)],sun=[round(float(q),4) for q in sun],falls=falls),open(out+'/world.json','w'))
c=np.array([.30,.36,.17])*f[...,None]+np.array([.45,.42,.38])*(1-f[...,None]); L=np.clip((-gx*sun[0]-gz*sun[2]+sun[1])*n,0,1)*sh; c=c*(L[...,None]*1.7+.35*ao[...,None]); c[H<LV]=[.1,.3,.4]; Image.fromarray((np.clip(c,0,1)**.45*255).astype(np.uint8)).save(sys.argv[2])
print(H.min(),H.max(),'lv',lv[0],lv[-1],'forest',f.mean(),'sunlit',sh.mean())
