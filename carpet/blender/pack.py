# atlases, sky and ground textures -> web sizes
import numpy as np, json, sys
from PIL import Image, ImageFilter
from scipy import ndimage as nd
w,out=sys.argv[1:3]; Image.MAX_IMAGE_PIXELS=None
K=['palm','island_tree_01','tree_small_02']; A=np.zeros((2304,2048,3),np.uint8); Nn=np.zeros_like(A); J=[]
gain=[(1.15,1.12,.8),(.62,1.05,.42),(.70,1.02,.45)]
for k,n in enumerate(K):
    j=json.load(open(f'{w}/im/{n}.json')); J.append(dict(c=[j['c'][0],j['c'][2],-j['c'][1]],R=j['R']))
    for e,el in enumerate((6,34,68)):
        for a in range(8):
            c=np.asarray(Image.open(f'{w}/im/{n}_0_{e}_{a}.png').convert('RGBA')).astype(float)/255; m=np.asarray(Image.open(f'{w}/im/{n}_1_{e}_{a}.png').convert('RGBA')).astype(float)/255; al=c[...,3]
            rgb=c[...,:3]; g=np.clip((rgb[...,1]-rgb[...,0])*14+.35,0,1)[...,None]; rgb=rgb*(1-g)+rgb*np.array(gain[k])*g*1.12
            q=np.radians(el); az=a*np.pi/4; d=np.array([np.cos(az)*np.cos(q),np.sin(az)*np.cos(q),np.sin(q)]); r=np.cross([0,0,1],d); r/=np.linalg.norm(r); u=np.cross(d,r); nv=m[...,:3]*2-1; vx=nv@r; vy=nv@u
            i=nd.distance_transform_edt(al<.5,return_distances=False,return_indices=True); rgb=rgb[i[0],i[1]]; vx=vx[i[0],i[1]]; vy=vy[i[0],i[1]]
            Y=(k*3+e)*256; X=a*256; A[Y:Y+256,X:X+256]=np.clip(rgb*255,0,255); Nn[Y:Y+256,X:X+256]=np.clip(np.dstack([vx*.5+.5,vy*.5+.5,al])*255,0,255)
Image.fromarray(A).save(out+'/tree_c.webp',quality=80); Image.fromarray(Nn).save(out+'/tree_n.webp',quality=82); json.dump(J,open(out+'/trees.json','w'))
s=Image.open(w+'/sky/kloofendal_48d_partly_cloudy_puresky.jpg').convert('RGB'); W,H=s.size; s=s.crop((0,0,W,H//2)); s.resize((4096,1024),Image.LANCZOS).save(out+'/sky.jpg',quality=86)
def T(n,o,z,q=82): Image.open(f'{w}/tx/{n}.jpg').convert('RGB').resize((z,z),Image.LANCZOS).save(f'{out}/{o}.jpg',quality=q)
T('aerial_beach_01_Diffuse','sand',512); T('aerial_beach_01_nor_gl','sandn',512); T('rock_face_03_Diffuse','rock',1024,80); T('rock_face_03_nor_gl','rockn',1024,80); T('aerial_grass_rock_Diffuse','grass',512)
# tileable sea: directional spectrum -> slope xy + crest
n=512; r=np.random.default_rng(4); f=np.fft.fftfreq(n)*n; fx,fy=np.meshgrid(f,f); k=np.hypot(fx,fy)+1e-6; c=np.abs(fx*.8+fy*.6)/k; P=k**-1.75*np.exp(-(3.2/k)**2)*(.12+c**2)*(k<150); h=np.fft.ifft2(np.fft.fft2(r.standard_normal((n,n)))*P).real; h/=h.std(); sx=np.roll(h,-1,1)-np.roll(h,1,1); sy=np.roll(h,-1,0)-np.roll(h,1,0); s=max(sx.std(),sy.std())
Image.fromarray(np.clip(np.dstack([sx/s*36+128,sy/s*36+128,h*42+128]),0,255).astype(np.uint8)).save(out+'/water.jpg',quality=88)
