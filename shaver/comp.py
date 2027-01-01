# captions, pointers, transitions and synthesised sound -> mp4.  comp.py FRAMES FONT OUT.mp4 | comp.py FRAMES FONT OUT.jpg t1 t2 ...
import sys,os,json,glob,subprocess,wave,numpy as np; from PIL import Image,ImageDraw,ImageFont,ImageFilter
FR,FONT,OUT=sys.argv[1:4]; ONLY=[float(x) for x in sys.argv[4:]]; W,H,FPS,N=1080,1920,24,826; CUT=[96,240,348,720]; D0=14.5
F={s:ImageFont.truetype(FONT,s,layout_engine=ImageFont.Layout.RAQM) for s in (34,42,62,84)}; HAVE=sorted(int(os.path.basename(f)[:4]) for f in glob.glob(FR+'/????.png'))
yy,xx=np.mgrid[0:H,0:W]; g=np.clip(1-np.hypot((xx-W/2)/W*.9,(yy-H*.42)/H)*1.35,0,1)[...,None]**1.2; BG=Image.fromarray(np.clip(np.array([14,19,25])*(1-g)+np.array([66,80,92])*g+np.random.default_rng(1).normal(0,.8,(H,W,3)),0,255).astype(np.uint8))
LUT=[int(255*min(1,max(0,(lambda v:v+.16*(v-v*v)*(2*v-.35))(i/255)))) for i in range(256)]*3
def e(x): x=min(1,max(0,x)); return x*x*(3-2*x)
def near(i): return i if i in S else min(HAVE,key=lambda j:(abs(j-i)+1000*(sum(j>=c for c in CUT)!=sum(i>=c for c in CUT))))
S=set(HAVE)
def pic(i):
    m=Image.open(f'{FR}/{near(i):04d}.png').convert('RGBA').resize((W,H),Image.LANCZOS); b=BG.copy(); b.paste(m,(0,0),m); b=b.point(LUT); return Image.blend(b.convert('L').convert('RGB'),b,1.12)
HOLD={}
def base(i):
    im=pic(i)
    for k,c in enumerate(CUT):
        if c<=i<c+9:
            u=e((i-c+1)/10)
            if c not in HOLD: HOLD[c]=pic(c-1)
            z=1+(.9 if k==2 else .12)*u; a=HOLD[c]; w,h=W/z,H/z; cx,cy=(W*.52,H*.58) if k==2 else (W/2,H/2); x0=min(max(cx-w/2,0),W-w); y0=min(max(cy-h/2,0),H-h); a=a.resize((W,H),Image.BICUBIC,box=(x0,y0,x0+w,y0+h)); im=Image.blend(a,im,u)
    return im
CAP=[(.5,3.9,84,['كيفاش هاد الماكينة','كتحيد الزغب؟']),(4.9,9.6,62,['الراس فيه جوج قطع مهمين']),(10.5,14.1,62,['الراس كيدوز فوق الجلد']),
(D0+.5,D0+2.9,62,['الزغبة كتدخل','من شقوق الشبكة']),(D0+3.2,D0+5.3,62,['الشفرة كتدور','وكتقرب للزغبة']),(D0+5.6,D0+7.5,62,['كتدفعها على حافة الشق']),(D0+7.8,D0+10.5,62,['وكتقطعها بحال المقص']),(D0+11.2,D0+15.2,62,['الزغبة تقطعات قريب للجلد','والجذر باقي لداخل']),(30.5,34.1,62,['الشبكة كتحمي الجلد','والشفرة كتقطع الزغبة'])]
LAB=[(6.3,8.7,'cap','شبكة ثابتة فيها شقوق',(.27,.045)),(6.7,8.7,'cut','شفرات كيدورو',(.19,.405)),
(D0+1.0,D0+2.9,'hair','الزغبة',(.27,.335)),(D0+2.0,D0+3.0,'bar','الشبكة',(.80,.47)),(D0+.8,D0+3.0,'root','الجذر',(.27,.93)),
(D0+5.9,D0+7.6,'face','الشفرة',(.17,.27)),(D0+5.9,D0+7.6,'bar','حافة الشق',(.79,.75)),(D0+9.1,D0+10.5,'stub','بلاصة القطع',(.24,.66)),
(D0+12.6,D0+15.2,'root','الجذر باقي، داكشي علاش كتعاود تنبت',(.5,.945)),(D0+12.0,D0+15.2,'skin','سطح الجلد',(.78,.30))]
def al(t,a,b): return e((t-a)/.3)*e((b-t)/.3)
def frame(i):
    t=i/FPS; im=base(i); o=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(o)
    try: A=json.load(open(f'{FR}/{near(i):04d}.json'))
    except Exception: A={}
    for a,b,k,s,(x,y) in LAB:
        q=al(t,a,b)
        if q<=0 or k not in A: continue
        ox,oy={'cap':(-.50,-.06),'cut':(-.45,0)}.get(k,(0,0)); px,py=(A[k][0]+ox)*W,(A[k][1]+oy)*H; x*=W; y*=H; f=F[42]; w=f.getlength(s,direction='rtl')/2+26; c=(255,214,140,int(255*q)); x=min(max(x,w+24),W-w-24)
        ex=x+(w if px>x+w else -w if px<x-w else 0); ey=y if ex!=x else y+(38 if py>y else -38); d.line([(ex,ey),(px,py)],fill=(10,14,18,int(150*q)),width=9); d.line([(ex,ey),(px,py)],fill=c,width=4); d.ellipse((px-11,py-11,px+11,py+11),fill=c,outline=(20,24,28,int(255*q)),width=3)
        d.rounded_rectangle((x-w,y-38,x+w,y+38),18,fill=(14,19,24,int(225*q)),outline=c,width=2); d.text((x,y+2),s,font=f,fill=(255,255,255,int(255*q)),anchor='mm',direction='rtl')
    for a,b,z,L in CAP:
        q=al(t,a,b)
        if q<=0: continue
        f=F[z]; lh=int(z*1.3); w=max(f.getlength(s,direction='rtl') for s in L)/2+44; y0=(H-470 if t<4 else H-400 if (t>30 or 4<t<10) else 120)+int(14*(1-q)); h=lh*len(L)+44
        d.rounded_rectangle((W/2-w,y0,W/2+w,y0+h),30,fill=(12,17,22,int(205*q)))
        for k,s in enumerate(L): d.text((W/2,y0+22+lh*(k+.5)),s,font=f,fill=(255,255,255,int(255*q)),anchor='mm',direction='rtl')
    if D0+.3<t<D0+15.4:
        q=al(t,D0+.3,D0+15.4); d.text((W/2,70),'مقطع مكبر بزاف، رسم توضيحي',font=F[34],fill=(225,234,240,int(240*q)),anchor='mm',direction='rtl',stroke_width=3,stroke_fill=(12,17,22,int(200*q)))
    im=im.convert('RGBA'); im.alpha_composite(o); im=im.convert('RGB'); k=min(1,(i+1)/10,(N-i)/12); return im if k>=1 else Image.blend(Image.new('RGB',(W,H),(12,16,20)),im,e(k))
if ONLY:
    I=[frame(int(t*FPS)).resize((540,960),Image.LANCZOS) for t in ONLY]; c=min(5,len(I)); O=Image.new('RGB',(540*c,960*-(-len(I)//c))); [O.paste(m,(k%c*540,k//c*960)) for k,m in enumerate(I)]; O.save(OUT,quality=90); sys.exit()
def sound(p):
    R=48000; n=int(N/FPS*R); t=np.arange(n)/R; rg=np.random.default_rng(2); nz=rg.normal(0,1,n); X=np.fft.rfft(nz); fq=np.fft.rfftfreq(n,1/R); bp=lambda a,b: np.fft.irfft(X*np.exp(-np.clip(a-fq,0,None)/a*6)*np.exp(-np.clip(fq-b,0,None)/b*4),n); hiss=bp(1800,5200); hiss/=hiss.std(); low=bp(60,240); low/=low.std()
    I=lambda P: np.interp(t,[a for a,_ in P],[b for _,b in P]); f0=I([(0,118),(9,118),(9.9,118),(10.2,124),(14.3,120),(15.2,46),(24,46),(25.3,96),(26,40),(30,110),(34.4,118)])
    am=I([(0,0),(.3,.15),(4,.15),(4.5,0),(5.7,0),(6.2,.35),(8.6,.35),(9.2,.2),(10,.3),(10.3,1),(14,1),(15,.28),(24,.3),(25,.75),(25.7,.1),(26.3,0),(30,0),(30.6,.35),(33.6,.3),(34.3,0)]); ph=2*np.pi*np.cumsum(f0)/R; m=sum(np.sin(k*ph+.4*k*k)/k**1.1 for k in (1,2,3,4,6,8,12)); o=.055*am*m*(1+.12*np.sin(ph/7))+.011*am*hiss+.02*am*low
    def put(at,x): a=int(at*R); b=min(n,a+len(x)); o[a:b]+=x[:b-a]
    def snip(v): u=np.arange(int(.22*R))/R; z=rg.normal(0,1,len(u)); z=np.diff(z,prepend=0); return v*(z*np.exp(-u/.012)*.5+.5*np.sin(2*np.pi*3100*u)*np.exp(-u/.03)+.35*np.sin(2*np.pi*5230*u)*np.exp(-u/.02)+.8*np.sin(2*np.pi*150*u)*np.exp(-u/.03))
    def whoosh(v,L=.7): u=np.linspace(0,1,int(L*R)); z=rg.normal(0,1,len(u)); z=np.convolve(z,np.ones(24)/24,'same'); return v*z*np.sin(np.pi*u)**2
    for a,v in ((D0+5.15,.12),(D0+8.25,.36),(D0+9.85,.14)): put(a,snip(v))
    for c in (4.3,8.8,14.25,D0+11.1,29.8): put(c,whoosh(.22))
    for a in (6.3,6.7): u=np.arange(int(.15*R))/R; put(a,.06*np.sin(2*np.pi*880*u)*np.exp(-u/.03))
    pad=sum(np.sin(2*np.pi*f*t+p_)*(1+.3*np.sin(2*np.pi*.11*t+p_)) for f,p_ in ((110,0),(164.8,1),(220,2),(277.2,3),(329.6,4)))*.011*np.clip(t/1.5,0,1)*np.clip((N/FPS-t)/1.5,0,1); o=np.tanh((o+pad)*2.4)*.8; L_=o; Rr=np.roll(o,11); w=wave.open(p,'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes((np.c_[L_,Rr]*32767).astype('<i2').tobytes()); w.close()
sound(OUT+'.wav')
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',OUT+'.wav','-vf','hqdn3d=0:0:2:2','-c:v','libx264','-preset','medium','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
for i in range(N): p.stdin.write(frame(i).tobytes())
p.stdin.close(); print('exit',p.wait())
