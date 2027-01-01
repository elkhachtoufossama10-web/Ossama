# Shots A (hero), B (exploded head), C (gliding over stubble), E (closing). Units: mm. Shaver axis = Z, shaving face at z=0 looking down.
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from common import *
R=np.load(os.environ['RELIEF']); rng=np.random.default_rng(4)
brass=mat('brass',(.5,.4,.24),.30,1); vcol(brass); noise(brass,2.2,.10,.05,(.35,.35,16)); gold=mat('gold',(.95,.62,.17),.07,1); steel=mat('steel',(.60,.60,.62),.24,1); noise(steel,9,.05,.02); blade=mat('blade',(.74,.75,.78),.16,1); dark=mat('dark',(.02,.02,.022),.45); dsteel=mat('dsteel',(.22,.21,.21),.35,1); disc=mat('disc',(.62,.60,.58),.42,1); shiny=mat('shiny',(.92,.92,.93),.10,1); cage=mat('cage',(.05,.05,.055),.38)
B=[];H=[]                                                       # body parts, head (cap + ring)
# engraved body
th,z,h,cav=R['th'],R['z'],R['h'],R['cav'][...,None]; rr=15+h; V=np.stack([-rr*np.sin(th),-rr*np.cos(th),np.repeat(z[:,None],len(th),1)],-1).reshape(-1,3); col=(np.array([.50,.355,.165])*(1-cav)+np.array([.055,.034,.015])*cav).reshape(-1,3); B.append(mesh('body',V,gridf(len(z),len(th),True),brass,True,col))
B.append(lathe('inner',[(14.9,9.62),(13.2,9.62),(13.2,6.2),(0,6.2)],dark)); B.append(lathe('post',[(2.1,6.2),(2.1,3.6),(1.7,3.2),(0,3.2)],dsteel,64))
a=np.linspace(0,np.pi/2,26); ring=[(13.3,9.3),(14.7,9.3),(14.95,9.0)]+[(12.3+2.7*np.cos(q)**.75,3.6-3.05*np.sin(q)) for q in a[1:]]+[(11.9,.62),(11.72,.9),(11.7,3)]; H.append(lathe('ring',ring,gold,384))
# slotted cap: real openings, slanted bars
def prof(r): return .95*np.clip(np.abs((r-10.25)/1.35),0,1)**4*(r>8.9)+(.55*(np.exp(-((r-8.55)/.42)**4)))*(r<=8.97)*(r>8.13)+.55*np.clip(np.abs((r-6.55)/1.6),0,1)**5*(r<=8.13)
def ringmesh(n,rs,N,frac,r0,r1,sl,m):
    f=np.array([0,frac/2,frac,(1+frac)/2]); t=((np.arange(N)[:,None]+f).ravel())/N*2*np.pi; rs=np.array(rs); T=t[None]+sl*(rs[:,None]-r0); Z=np.repeat(prof(rs)[:,None],len(t),1); V=np.stack([rs[:,None]*np.cos(T),rs[:,None]*np.sin(T),Z],-1).reshape(-1,3); F=gridf(len(rs),len(t),True).reshape(len(rs)-1,len(t),4); mid=(rs[1:]+rs[:-1])/2; keep=~(((mid>r0)&(mid<r1))[:,None]&(np.arange(len(t))%4<2)[None]); o=mesh(n,V,F[keep],m,True); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.2; s.offset=-1 if Z is None else 1; s.use_even_offset=False; b=o.modifiers.new('b','BEVEL'); b.width=.045; b.segments=2; b.limit_method='ANGLE'; o.modifiers.new('w','WEIGHTED_NORMAL'); return o
H.append(ringmesh('outer',[8.55,8.75,8.95,9.15,9.5,9.9,10.3,10.7,11.1,11.35,11.5,11.62],90,.36,9.15,11.5,.075,steel)); H.append(ringmesh('innr',[4.4,4.7,4.95,5.3,5.8,6.4,7.0,7.5,7.9,8.12,8.35,8.56],46,.36,4.95,7.9,.09,steel))
H.append(lathe('skirt',[(11.6,.92),(11.6,4.5),(11.35,4.5),(11.35,1.0)],dsteel)); H.append(lathe('disc',[(0,-.02),(4.55,-.02),(4.68,.06),(4.68,.6),(4.4,.7)],disc)); H.append(lathe('dring',[(2.95,-.021),(2.95,-.035),(3.75,-.035),(3.75,-.021)],shiny))
for k in range(3):                                              # three curved vanes of the centre mark
    u=np.linspace(0,1,24); a0=k*2*np.pi/3; rO=1.0+.95*np.sin(np.pi*u*.5); w=.62*np.sin(np.pi*np.clip(u,0,1))**.8; t=a0+2.05*u; P=np.r_[np.c_[(rO)*np.cos(t),rO*np.sin(t)],np.c_[(rO-w)*np.cos(t),(rO-w)*np.sin(t)][::-1]]; n=24; H.append(mesh('v',np.c_[P,np.full(48,-.036)],[(i,i+1,46-i,47-i) for i in range(n-1)],shiny))
# spinning cutter: blades under each slot ring, carried by a hub
K=[]
def blades(n,r0,r1,N,lean):
    V=[];F=[]; rs=np.linspace(r0,r1,7)
    for k in range(N):
        t=k/N*2*np.pi
        for zz,sh,wd in((0,0,.10),(.5,.16,.34),(1.1,.42,.36),(2.1,.95,.38)):
            for s in(0,1):
                for q in rs: zt=max(prof(np.array([q]))[0]+.235,.235)+zz; y=-(sh*lean)-s*wd; V.append((q*np.cos(t)-y*np.sin(t),q*np.sin(t)+y*np.cos(t),zt))
        o=k*56; I=lambda l,s,q:o+l*14+s*7+q
        for l in range(3):
            for s in(0,1):
                for q in range(6): F.append((I(l,s,q),I(l,s,q+1),I(l+1,s,q+1),I(l+1,s,q))[::1 if s else -1])
            for q in(0,6): F.append((I(l,0,q),I(l,1,q),I(l+1,1,q),I(l+1,0,q))[::1 if q else -1])
        for l in(0,3):
            for q in range(6): F.append((I(l,0,q),I(l,1,q),I(l,1,q+1),I(l,0,q+1))[::1 if l else -1])
    return mesh(n,V,F,blade,False)
K+=[blades('bo',9.35,11.0,15,1),blades('bi',5.3,7.7,12,1)]
K.append(lathe('plate',[(4.9,2.3),(11.15,2.3),(11.15,2.75),(4.9,2.75),(4.9,2.3)],blade)); K.append(lathe('hub',[(0,1.3),(2.6,1.3),(3.0,1.6),(3.2,2.2),(4.95,2.3),(4.95,3.1),(0,3.1)],cage))
def par(L): 
    p=bpy.data.objects.new('p',None); sc.collection.objects.link(p)
    for o in L: o.parent=p
    return p
pB,pH,pK=par(B),par(H),par(K)
# skin patch with stubble
x=np.linspace(-260,260,500); y=np.linspace(-75,520,500); X,Y=np.meshgrid(x,y,indexing='ij'); Z=.35*np.sin(Y/23)*np.cos(X/19)*np.clip(np.abs(X)/30,0,1)
skin=mat('skin',(.68,.34,.20),.46,0,.3,(1,.35,.2),1.2); noise(skin,1.6,.35,.10); noise(skin,5,.3,.05); SK=mesh('skin',np.stack([X,Y,Z],-1).reshape(-1,3),gridf(500,500),skin)
hm=mat('hair',(.035,.02,.013),.42); n=21000; hy=rng.uniform(-62,260,n); hx=rng.uniform(-1,1,n)*(60+.25*(hy+62)); ln=rng.uniform(1.2,2.4,n); az=rng.normal(0,.6,n); tl=rng.uniform(.15,.6,n); hz=.35*np.sin(hy/23)*np.cos(hx/19)*np.clip(np.abs(hx)/30,0,1); s=np.linspace(0,1,5); q=np.arange(5)/5*2*np.pi
def hairs(L,flat):
    b=tl[:,None]*(1+flat[:,None])*s**1.4*L[:,None]; C=np.stack([hx[:,None]+b*np.cos(az)[:,None],hy[:,None]+b*np.sin(az)[:,None],hz[:,None]-.05+s*L[:,None]],-1); rad=.075*(1-.35*s*(L[:,None]>.5)); return (C[:,:,None]+np.stack([rad[...,None]*np.cos(q),rad[...,None]*np.sin(q),0*rad[...,None]*q],-1)).reshape(-1,3)
f0=gridf(5,5,True); f0=np.r_[f0]; HF=(f0[None]+np.arange(n)[:,None,None]*25).reshape(-1,4); tip=np.array([[20,21,22,23],[20,22,23,24]]); HF=np.r_[HF,(tip[None]+np.arange(n)[:,None,None]*25).reshape(-1,4)]; HR=mesh('hair',hairs(ln,0*ln),HF,hm)
area((-38,26,40),(26,70),42000,(1,.96,.9)); area((46,10,18),(10,90),30000,(.86,.93,1)); area((0,62,6),(80,26),30000); area((8,-50,46),(50,16),6000,(1,.9,.8)); world((.30,.32,.35),.35); studio(.95)
def show(t):
    """t runs on the film clock: A 0-4, B 4-10, C 10-14.5, E 30-34"""
    L={}; hs=10<=t<14.6; SK.hide_render=HR.hide_render=not hs; pB.location=pH.location=pK.location=(0,0,0); pK.rotation_euler[2]=0
    if t<4:
        u=e(t/4.2); a=-.5+.8*u; look((105*math.sin(a),-105*math.cos(a)*(1-.38*u),12-100*u),(1.5*u,0,50-36*u),62+2*u,(.25-.15*u,0,-1),5); pK.rotation_euler[2]=0; tg=(0,0,25)
    elif t<10:
        s=t-4; k=e((s-.3)/1.7)*(1-e((s-4.7)/1.2)); pH.location=(0,0,-37*k); pK.location=(0,0,-14*k); pK.rotation_euler[2]=-(max(0,s-1.9)*1.5 if s<4.5 else 3.9+(s-4.5)*5); g=s/6; c=-14*k; look((36+12*g,-92+6*g,c-66),(0,0,c+8),57+15*(1-k),(.12,0,-1)); tg=(0,0,c); 
        if 1.9<s<4.9: L={'cap':proj((-12,-6,-32)),'cut':proj((-9,-6,-12)),'body':proj((-14.5,-3,15))}
    elif hs:
        s=t-10; x=-34+14.5*s; p=e((s-3.1)/1.5); pB.location=pH.location=pK.location=(0,x,0); pK.rotation_euler[2]=-s*22
        f=np.hypot(hx,hy-x)<11.6; cut=(np.abs(hx)<10.9)&(hy<x)&(hy>-46); 
        gone=cut|f; setv(HR,hairs(np.where(gone,.13,ln),0*ln)); look((34-4*p,x*.35-118+70*p,74-58*p),(1+10*p,x*.55+(x*.45)*p,6-5*p),54+10*p,(0,0,1),8); tg=(0,x*.6,8)
    else:
        u=e((t-30)/4.4); a=.55-.5*u; look((112*math.sin(a),-88*math.cos(a),-58+14*u),(0,0,27),60,(-.22,0,-1),6); pK.rotation_euler[2]=-(t-30)*9; tg=(0,0,25)
    lights(tg); return L
run(show)
