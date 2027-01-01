# Height map of the engraved body, drawn in the same pixel frame as the reference photo (20 px = 1 mm), then unwrapped round the cylinder.
import sys,numpy as np; from PIL import Image,ImageDraw,ImageOps; from scipy import ndimage as nd
ph,out=sys.argv[1:]; S=3; W,H=2000,720
def canvas(): i=Image.new('L',(W*S,H*S)); return i,ImageDraw.Draw(i)
def stroke(d,P,w0,w1=None):
    P=np.array(P,float); w1=w0 if w1 is None else w1; n=60; t=np.linspace(0,len(P)-1,n*(len(P)-1)); x=np.interp(t,range(len(P)),P[:,0]); y=np.interp(t,range(len(P)),P[:,1])
    x,y=[nd.gaussian_filter1d(q,n*.25,mode='nearest') for q in (x,y)]
    for a,b,w in zip(x,y,np.linspace(w0,w1,len(x))): d.ellipse([(a-w/2)*S,(b-w/2)*S,(a+w/2)*S,(b+w/2)*S],fill=255)
def ring(d,c,r,rot,w):
    a=np.linspace(0,2*np.pi,90); x,y=r[0]*np.cos(a),r[1]*np.sin(a); q=np.radians(rot); stroke(d,np.c_[c[0]+x*np.cos(q)-y*np.sin(q),c[1]+x*np.sin(q)+y*np.cos(q)],w)
I,d=canvas()                       # open scissors
ring(d,(468,405),(44,31),5,11); ring(d,(497,498),(38,30),-30,11); stroke(d,[(508,412),(560,392),(612,382),(660,350)],14,22); stroke(d,[(528,478),(570,450),(600,405),(640,365)],14,20); stroke(d,[(468,518),(450,535),(434,554)],10,4)
d.polygon([(x*S,y*S) for x,y in [(640,345),(662,366),(700,338),(858,208),(760,268),(690,312)]],fill=255); A=np.array(I,float)/255
I,d=canvas()                       # thinning scissors on top
ring(d,(468,286),(40,44),-25,12); ring(d,(570,222),(37,46),10,12); stroke(d,[(503,308),(545,338),(600,368)],16,24); stroke(d,[(592,264),(603,310),(614,362)],13,22); stroke(d,[(440,250),(425,232),(398,217)],11,4)
ax=np.array([258,170.])/np.hypot(258,170); nr=np.array([-ax[1],ax[0]]); o=np.array([600.,366]); L=309; q=lambda s,w: tuple((o+ax*s*L+nr*w)*S)
d.polygon([q(0,-16),q(.5,-15),q(1,-4),q(1,10),q(.4,24),q(0,14)],fill=255)
for s in np.linspace(.42,.97,24): d.line([q(s,-2),q(s,24)],fill=0,width=int(3.2*S))
B=np.array(I,float)/255; I,d=canvas(); [d.ellipse([(x-11)*S,(y-11)*S,(x+11)*S,(y+11)*S],fill=255) for x,y in((672,408),(672,345))]; P=np.array(I,float)/255
p=np.array(ImageOps.exif_transpose(Image.open(ph)).convert('L').crop((0,620,2000,1340)),float); k=nd.gaussian_filter(p,(0,1.5))   # scrolls traced from the photo
bg=nd.gaussian_filter(np.median(np.c_[p[:,1385:1455],p[:,1625:1650]],1),14)[:,None]; M=(nd.gaussian_filter(p,1.6)/bg<.80); M[:,:1462]=M[:,1622:]=0; M[:72]=M[664:]=0; l,n=nd.label(M); z=nd.sum(M,l,range(1,n+1)); M=np.isin(l,1+np.where(z>260)[0]); M=nd.binary_closing(M,iterations=2)
M[386:]=0; u=np.arange(386,700); M[u]=M[772-u]; M=nd.gaussian_filter(M.astype(float),1.7)>.5     # cleaner half, mirrored like the real band
G=nd.zoom(M.astype(float),S,order=1)
b=lambda x,s: nd.gaussian_filter(x,s*S)
sc=np.maximum(b(A,1.6)*.26,b(B,1.6)*.40)+b(P,1.5)*.12
NT,NZ=2000,1240; th=np.linspace(-np.pi,np.pi,NT,endpoint=False); zz=np.linspace(9.6,101,NZ); T=(th+np.pi/2)%np.pi-np.pi/2; X,Y=np.meshgrid(1875-20*zz,362+302*np.sin(T),indexing='ij')
smp=lambda g: nd.map_coordinates(g,[(Y*S).ravel(),(X*S).ravel()],order=1,mode='constant').reshape(X.shape)
TT=np.repeat(T[None],NZ,0); arc=np.abs(TT)*15; ss=lambda x: np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
ph_=(X+20*1.02*(np.sqrt(arc**2+1.6**2)-1.6)*-1)/35.; rib=np.sqrt(np.abs(np.sin(np.pi*ph_)))*.42-.42
ov=np.hypot((X-607)/437,(TT*15+.3)/14.6); oval=ss((1-ov)*40+.5); body=ss((1346-X)/5); edge=ss((np.abs(TT)*15-22.0)/.25)
h=rib*(1-oval)*(1-edge)+(-.12)*oval+smp(sc)*oval-.06*edge; h=np.where(X<1346,h*body,0)-.5*smp(b(G,1.0))-.35*np.exp(-((X-1347)/3.5)**2)
cav=np.clip(nd.gaussian_filter(h,(5,8),mode=('nearest','wrap'))-h,0,.3)/.3; cav=np.clip(cav*1.5+np.clip(-h-.1,0,.4)*1.3*(1-oval),0,1)
np.savez(out,h=h.astype(np.float32),cav=cav.astype(np.float32),th=th,z=zz)
Image.fromarray(np.uint8(np.clip((h[:,NT//4:3*NT//4]+.6)/1.0,0,1)*255)).rotate(90,expand=True).save(out+'.png')
