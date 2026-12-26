# python tiles.py assets : seamless rock colour/bump, water ripples, brighter grass; PNG -> small JPG
import numpy as np, sys
from PIL import Image
A=sys.argv[1]; N=512; r=np.random.default_rng(5); k=np.fft.fftfreq(N)*N; KX,KY=np.meshgrid(k,k); K=np.hypot(KX,KY); K[0,0]=1
def spec(b,lo=1,hi=256,sx=1.,sy=1.): q=np.hypot(KX*sx,KY*sy); q[0,0]=1; f=np.fft.ifft2(np.fft.fft2(r.standard_normal((N,N)))*q**-b*(K>=lo)*(K<=hi)).real; return f/f.std()
def nrm(h,s): gx=(np.roll(h,-1,1)-np.roll(h,1,1))*s; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*s; n=1/np.sqrt(1+gx**2+gy**2); return np.dstack([-gx*n,gy*n,n])*.5+.5
a=spec(1.9,2); b=spec(1.6,3,200,.35,1.3); c=spec(1.5,3,200,1.4,.5); cr=np.exp(-np.abs(b)*7)+.7*np.exp(-np.abs(c)*9); st=np.floor(a*2.2+b*1.2)/2.4; h=a*.35+st*.8-cr*1.1+spec(1.1,20)*.18
l=np.clip(.55+(h-a*1.05)*.13,0,1); col=np.dstack([.50*l+.20,.47*l+.185,.43*l+.17])*(1-.38*np.clip(cr,0,1))[...,None]*(1+.05*spec(2,1))[...,None]
sv=lambda x,n,q=86: Image.fromarray((np.clip(x,0,1)*255).astype(np.uint8)).save(f'{A}/{n}.jpg',quality=q)
g0=col.mean(2); g0=np.fft.ifft2(np.fft.fft2(g0)*((K<5)&(K>0))).real; g0-=g0.mean(); col=np.clip(col-g0[...,None]*.9,0,1).transpose(1,0,2); h=h.T; sv(col,'rock'); sv(nrm(h,.6),'rockn',90); w=spec(1.7,3,60)+.5*spec(1.3,12,120); sv(nrm(w,.9),'watern',90)
import os
if not os.path.exists(A+"/grass.png"): sys.exit()
g=np.asarray(Image.open(A+'/grass.png').convert('RGB'))/255.; g=g/g.mean()*.36; sv(g*np.array([1.02,1,.75]),'grass'); sv(np.asarray(Image.open(A+'/gravel.png').convert('RGB'))/255.,'gravel')
