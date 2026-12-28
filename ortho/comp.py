# titles, stage labels, before/after card -> mp4
import sys,os,subprocess,numpy as np; from PIL import Image,ImageDraw,ImageFont
import timeline as TL
W,H=1920,1080; FR=sys.argv[1]; OUT=sys.argv[2]; ONLY=[float(x) for x in sys.argv[3:]]
F=lambda n,s:ImageFont.truetype(f'/usr/share/fonts/opentype/inter/{n}.otf',s)
fT,fS,fB,fM,fH=F('InterDisplay-SemiBold',44),F('Inter-Regular',26),F('Inter-Medium',25),F('Inter-Medium',28),F('InterDisplay-SemiBold',58)
yy,xx=np.mgrid[0:H,0:W]; r=np.hypot((xx-W/2)/W,(yy-H*.47)/H*.8); g=np.clip(1-r*1.35,0,1)[...,None]**1.3; BG=np.array([17,24,30])*(1-g)+np.array([58,78,90])*g; BG=Image.fromarray(np.clip(BG+np.random.default_rng(1).normal(0,.7,BG.shape),0,255).astype(np.uint8))
SC=[(0,15,'Initial condition','Approximate reconstruction from the supplied photographs'),(15,21.9,'Braces installation','Brackets, then archwire, then ligatures'),(21.9,33.9,'Tooth alignment','Hypothetical movement'),(33.9,36,'Braces removal','Hypothetical'),(36,44.5,'Possible final alignment','Hypothetical result, same teeth and same shapes')]
VW=[(.6,3.9,'Frontal view'),(4.8,6.9,'Right lateral view'),(8.2,10.1,'Left lateral view'),(11.3,14.7,'OCC'),(16.4,21.6,'Close view, jaws slightly open'),(23.2,27.4,'OCC'),(28.7,33.6,'Close view, jaws slightly open'),(36,37.7,'Frontal view'),(38.6,40.2,'Right lateral view'),(41.2,42.4,'Left lateral view'),(43.3,44.5,'OCC')]
ST=[(23.3,'Stage 1: levelling starts'),(26.0,'Stage 2: front teeth unravel'),(28.6,'Stage 3: rotations and spacing'),(31.0,'Stage 4: torque and finishing')]
def al(t,a,b,d=.35): return max(0,min(1,(t-a)/d,(b-t)/d))
def txt(d,p,s,f,a,c=(240,244,246),an='la'): 
    if a>0: d.text(p,s,font=f,fill=(*c,int(255*a)),anchor=an)
def plate(d,x0,y0,x1,y1,a):
    if a>0: d.rounded_rectangle((x0,y0,x1,y1),14,fill=(12,18,23,int(205*a)))
def notice(d): d.rectangle((0,H-62,W,H),fill=(10,15,19,215)); d.text((W/2,H-31),'Hypothetical simulation. Not a diagnosis, a treatment plan or a prediction of results.',font=fB,fill=(236,214,160,255),anchor='mm')
TOP=np.zeros((H,W,4),np.uint8); TOP[...,:3]=(12,18,23); TOP[:230,:,3]=(225*(1-np.linspace(0,1,230))**1.1)[:,None].astype(np.uint8); TOP=Image.fromarray(TOP,'RGBA')
C={}
def pic(i,size=(W,H)):
    if (i,size) not in C:
        if len(C)>6: C.clear()
        C[i,size]=Image.open(f'{FR}/{TL.SRC[i]:04d}.png').convert('RGBA').resize(size,Image.LANCZOS)
    return C[i,size]
END=TL.END+8.5
def frame(t):
    o=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(o); im=BG.copy()
    if t<TL.END:
        i=int(round(t*TL.FPS)); m=pic(i); im.paste(m,(0,0),m); im.paste(TOP,(0,0),TOP)
        for a,b,h,s in SC: q=al(t,a,b); plate(d,48,40,96+max(fT.getlength(h),fS.getlength(s)),156,q); txt(d,(72,54),h,fT,q); txt(d,(72,112),s,fS,q,(205,217,224))
        plate(d,W-576,46,W-48,176,al(t,22.8,34.0))
        for a,b,h in VW:
            q=al(t,a,b,.25)
            if h=='OCC': txt(d,(W*.262,H-100),'Upper arch, occlusal view',fM,q,an='mm'); txt(d,(W*.738,H-100),'Lower arch, occlusal view',fM,q,an='mm')
            else:
                if not 22.6<t<34.2: plate(d,W-96-fM.getlength(h),46,W-48,112,q)
                txt(d,(W-72,62),h,fM,q,(205,217,224),'ra')
        if 22.6<t<34.2:
            q=al(t,22.8,34.0); u=TL.S[i]['u']; x0,x1,y=W-552,W-72,152; d.rounded_rectangle((x0,y,x1,y+6),3,fill=(255,255,255,int(50*q))); d.rounded_rectangle((x0,y,x0+max(6,(x1-x0)*u),y+6),3,fill=(126,190,214,int(255*q))); s=[n for a,n in ST if t>=a] or [ST[0][1]]; txt(d,(x1,112),s[-1],fS,q,(205,217,224),'ra')
        if t<1.0: im=Image.blend(Image.new('RGB',(W,H),(17,24,30)),im,TL.e(t/1.0))
    else:
        s=t-TL.END; q=min(1,s/.6); 
        if s<4.6:
            q*=min(1,(4.6-s)/.4)
            for k,(i,h,c) in enumerate(((86,'Initial condition','Approximate reconstruction from photographs'),(int(36.9*TL.FPS),'Possible alignment','Hypothetical simulation'))):
                m=pic(i,(1240,698)).copy(); bb=m.getchannel('A').point(lambda v:255*(v>40)).getbbox(); m=m.crop(bb); m.putalpha(m.getchannel('A').point(lambda v:int(v*q))); cx=W*(.255 if k==0 else .745); im.paste(m,(int(cx-m.width/2),780-m.height),m); txt(d,(cx,840),h,fT,q,an='mm'); txt(d,(cx,892),c,fS,q,(178,194,203),'mm')
        else:
            q=min(1,(s-4.6)/.5)*min(1,max(0,(8.4-s)/.4)); txt(d,(W/2,300),'About this simulation',fH,q,an='mm')
            for k,l in enumerate(('Tooth positions were estimated by eye from phone photographs, not measured from a scan.','Areas the photographs do not show, including roots and back teeth, use standard anatomy.','Tooth movement, order and final alignment are hypothetical.','A real plan needs an orthodontist’s examination, X-rays and a digital scan.')): txt(d,(W/2,420+k*62),l,fM,q,(214,224,230),'mm')
            txt(d,(W/2,760),'Tooth base shapes adapted from BodyParts3D, (c) The Database Center for Life Science',fS,q,(150,168,178),'mm'); txt(d,(W/2,800),'licensed under CC Attribution-Share Alike 2.1 Japan',fS,q,(150,168,178),'mm')
    notice(d); im=im.convert('RGBA'); im.alpha_composite(o); return im.convert('RGB')
if ONLY:
    I=[frame(t).resize((960,540),Image.LANCZOS) for t in ONLY]; O=Image.new('RGB',(1920,540*-(-len(I)//2)))
    for k,m in enumerate(I): O.paste(m,(k%2*960,k//2*540))
    O.save(OUT,quality=90); sys.exit()
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(TL.FPS),'-i','-','-vf','hqdn3d=0:0:2.5:2.5','-c:v','libx264','-preset','slow','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
for n in range(int(END*TL.FPS)): p.stdin.write(frame(n/TL.FPS).tobytes())
p.stdin.close(); print(p.wait())
