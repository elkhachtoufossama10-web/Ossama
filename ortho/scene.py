import bpy, sys, os, math, json, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from model import *; from appliance import *
SRC=os.environ['STL']; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; F=setup(SRC)
def nodes(n): m=bpy.data.materials.new(n); m.use_nodes=True; t=m.node_tree; return m,t,t.nodes['Principled BSDF']
def N(t,k,**kw):
    n=t.nodes.new(k)
    for a,b in kw.items():
        if a[0]=='i' and a[1:].isdigit(): n.inputs[int(a[1:])].default_value=b
        else: setattr(n,a,b)
    return n
def ramp(t,src,pts):
    r=N(t,'ShaderNodeValToRGB'); e=r.color_ramp.elements
    while len(e)<len(pts): e.new(.5)
    for q,(p,c) in zip(e,pts): q.position=p; q.color=(*c,1)
    t.links.new(src,r.inputs[0]); return r.outputs[0]
def attr(t,n): return N(t,'ShaderNodeAttribute',attribute_name=n).outputs['Fac']
def bump(t,b,scale,st,dist,coord='Object'):
    c=N(t,'ShaderNodeTexCoord'); n=N(t,'ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=3; u=N(t,'ShaderNodeBump'); u.inputs['Strength'].default_value=st; u.inputs['Distance'].default_value=dist; t.links.new(c.outputs[coord],n.inputs['Vector']); t.links.new(n.outputs[0],u.inputs['Height']); t.links.new(u.outputs[0],b.inputs['Normal']); return n
def enamel(k,shade):
    m,t,b=nodes('enamel%s'%k); base=np.array(shade); g=attr(t,'g'); c=ramp(t,g,[(0,base*np.array([.93,.97,1.06])),(.14,base*np.array([1.03,1.04,1.07])),(.5,base),(.85,base*np.array([.96,.88,.74])),(1.,base*np.array([.88,.74,.54]))]); mx=N(t,'ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY'); mx.inputs['Factor'].default_value=1; t.links.new(c,mx.inputs['A']); t.links.new(ramp(t,attr(t,'cav'),[(0,(1,1,1)),(1,(.66,.52,.36))]),mx.inputs['B']); t.links.new(mx.outputs['Result'],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=.24; b.inputs['IOR'].default_value=1.62; b.inputs['Subsurface Weight'].default_value=.35; b.inputs['Subsurface Radius'].default_value=(1.,.75,.5); b.inputs['Subsurface Scale'].default_value=.9; b.inputs['Coat Weight'].default_value=.35; b.inputs['Coat Roughness'].default_value=.06; bump(t,b,1.3,.10,.12); return m
def gumm():
    m,t,b=nodes('gum'); d=attr(t,'dep'); c=ramp(t,d,[(0,(.66,.27,.25)),(.05,(.66,.25,.235)),(.18,(.60,.20,.19)),(.27,(.50,.11,.115)),(.45,(.46,.085,.095)),(.62,(.62,.24,.22)),(1.,(.60,.25,.225))]); o=N(t,'ShaderNodeTexCoord'); z=N(t,'ShaderNodeTexNoise'); z.inputs['Scale'].default_value=.28; t.links.new(o.outputs['Object'],z.inputs['Vector']); mx=N(t,'ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY'); mx.inputs['Factor'].default_value=1; t.links.new(c,mx.inputs['A']); t.links.new(ramp(t,z.outputs[0],[(.3,(.82,.78,.80)),(.7,(1.1,1.12,1.1))]),mx.inputs['B']); t.links.new(mx.outputs['Result'],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=.42; b.inputs['Subsurface Weight'].default_value=.45; b.inputs['Subsurface Radius'].default_value=(1.,.32,.22); b.inputs['Subsurface Scale'].default_value=1.5; b.inputs['Coat Weight'].default_value=.22; b.inputs['Coat Roughness'].default_value=.2; bump(t,b,1.7,.30,.22); return m
def steel(n,c,r): m,t,b=nodes(n); b.inputs['Base Color'].default_value=(*c,1); b.inputs['Metallic'].default_value=1; b.inputs['Roughness'].default_value=r; return m
def plain(n,c,r,s=0.): m,t,b=nodes(n); b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; b.inputs['Subsurface Weight'].default_value=s; b.inputs['Coat Weight'].default_value=.3; return m
SH={1:(.74,.61,.41),2:(.72,.585,.385),3:(.68,.50,.27),4:(.70,.55,.335),5:(.70,.555,.345),6:(.71,.565,.36),7:(.70,.56,.355)}; EN={k:enamel(k,c) for k,c in SH.items()}; GM=gumm(); ST=steel('steel',(.72,.73,.75),.23); WR=steel('wire',(.78,.78,.77),.16); EL=plain('tie',(.20,.36,.47),.38,.1); RS=plain('resin',(.86,.84,.78),.4)
def mesh(n,v,f,m,smooth=True):
    me=bpy.data.meshes.new(n); me.from_pydata([tuple(p) for p in v],[],[tuple(int(i) for i in q) for q in f]); o=bpy.data.objects.new(n,me); sc.collection.objects.link(o); me.materials.append(m); me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons)); return o
def att(o,n,x): a=o.data.attributes.new(n,'FLOAT','POINT'); a.data.foreach_set('value',np.asarray(x,np.float32))
GR={a:bpy.data.objects.new('arch'+a,None) for a in 'UL'}; [sc.collection.objects.link(o) for o in GR.values()]
def cavity(v,f):
    n=np.zeros_like(v); t=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); [np.add.at(n,f[:,i],t) for i in range(3)]; n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9; E=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); E=np.vstack([E,E[:,::-1]]); d=np.maximum(np.bincount(E[:,0],minlength=len(v)),1)[:,None]; q=v.copy()
    for _ in range(6): s=np.zeros_like(q); np.add.at(s,E[:,0],q[E[:,1]]); q=s/d
    return ((q-v)*n).sum(1)
def box(x0,x1,y0,y1,z0,z1): return [(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
def joined(n,parts,m,bev):
    V=[];Q=[]
    for v,f in parts: o=len(V); V+=v; Q+=[tuple(i+o for i in q) for q in f]
    o=mesh(n,V,Q,m); b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=3; b.limit_method='ANGLE'; w=o.modifiers.new('w','WEIGHTED_NORMAL'); return o
def pill(x0,x1,y,r,k=20): a=np.arange(k)/k*2*np.pi; v=[(x,y+r*np.cos(q),r*np.sin(q)) for x in (x0,x1) for q in a]; return v,[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)]+[tuple(range(k))[::-1],tuple(range(k,2*k))]
def bracket(t):
    so=t.so; w=1.0 if t.k in(1,3) and t.a=='U' else .86; b=so-1.05; P=[box(-1.62*w,1.62*w,-.9,.30+b*.0,-1.65,1.65)]
    if t.k<6:
        P+=[box(-1.45*w,1.45*w,.2,so-.27,-1.0,1.0)]
        for s in(-1,1):
            xa,xb=sorted((s*.42*w,s*1.45*w))
            for z in(-1,1): P+=[box(xa,xb,so-.4,so+.42,*sorted((z*.29,z*.92))),box(xa,xb,so+.08,so+.42,*sorted((z*.5,z*1.52)))]
        if t.k==3: P+=[box(t.sg*1.05-.16,t.sg*1.05+.16,so+.0,so+.34,-2.5,-1.3),box(t.sg*1.05-.27,t.sg*1.05+.27,so-.02,so+.40,-2.8,-2.4)]
    else: P=[box(-2.4,2.4,-.9,.28,-1.6,1.6),box(-2.0,2.0,.1,so,-.85,.85),pill(-2.15,2.15,so,.68),box(t.sg*1.5-.2,t.sg*1.5+.2,so-.2,so+.3,-2.2,-.5)]
    return joined('br'+t.name,P,ST,.09)
def tie(t):
    so=t.so; w=1.0 if t.k in(1,3) and t.a=='U' else .86; n=64; a=np.arange(n)/n*2*np.pi; e=.62; c=np.sign(np.cos(a))*np.abs(np.cos(a))**e; s=np.sign(np.sin(a))*np.abs(np.sin(a))**e; C=np.c_[1.60*w*c,so-.10+.48*np.clip(1-np.abs(s)/.75,0,1)**.6,1.13*s]; Q=np.roll(C,-1,0)-np.roll(C,1,0); Q/=np.linalg.norm(Q,axis=1,keepdims=True); A=np.cross(Q,[0,1,0]); A/=np.linalg.norm(A,axis=1,keepdims=True); B=np.cross(Q,A); k=10; h=np.arange(k)/k*2*np.pi; V=(C[:,None]+.19*(A[:,None]*np.cos(h)[None,:,None]+B[:,None]*np.sin(h)[None,:,None])).reshape(-1,3); return mesh('tie'+t.name,V,[(i*k+j,i*k+(j+1)%k,((i+1)%n)*k+(j+1)%k,((i+1)%n)*k+j) for i in range(n) for j in range(k)],EL)
for a in 'UL':
    for t in F[a]:
        o=mesh(t.name,t.v,t.f,EN[t.k]); att(o,'g',np.clip(-t.v[:,2]/t.ch,0,1)); cv=cavity(t.v,t.f); att(o,'cav',np.clip(cv/.35-.25,0,1)*(t.k>=4)*(t.v[:,2]>-4.5)*.8); s=o.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=1; o.parent=GR[a]; t.o=o; t.b=bracket(t); t.b.parent=GR[a]; t.t=tie(t) if t.k<6 else None
        if t.t: t.t.parent=GR[a]
G={};WO={}; NW=420
def setv(o,v): o.data.vertices.foreach_set('co',np.asarray(v,np.float32).ravel()); o.data.update()
for a in 'UL':
    Ms=[pose(t,0) for t in F[a]]; V,dp=gum(a,F[a],Ms); ns,nr=V.shape[:2]; o=mesh('gum'+a,V.reshape(-1,3),(lambda q:list(map(tuple,q))+([tuple(range(nr)),tuple(range(ns*nr-nr,ns*nr))[::-1]] if a=='L' else []))(quads(ns,nr)),GM); att(o,'dep',np.clip(dp.ravel()/30,0,1)); s=o.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=1; o.parent=GR[a]; G[a]=o
    f=[(i*10+j,i*10+(j+1)%10,(i+1)*10+(j+1)%10,(i+1)*10+j) for i in range(NW-1) for j in range(10)]; WO[a]=mesh('wire'+a,tube(wire(a,F[a],Ms,NW),.25),f+[tuple(range(10)),tuple(range(NW*10-10,NW*10))],WR); WO[a].parent=GR[a]
# clinical studio
def area(n,loc,size,e,c=(1,1,1),tg=(0,-30,0)): l=bpy.data.lights.new(n,'AREA'); l.energy=e; l.size=size[0]; l.shape='RECTANGLE'; l.size_y=size[1]; l.color=c; o=bpy.data.objects.new(n,l); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(tg)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
LR=bpy.data.objects.new('rig',None); sc.collection.objects.link(LR)
for o in (area('key',(-95,-190,110),(90,60),2.3e5,(1,.97,.93)),area('fill',(130,-170,20),(80,120),9e4,(.9,.95,1)),area('rimL',(-120,60,90),(50,110),1.5e5,(.85,.93,1)),area('rimR',(120,60,90),(50,110),1.5e5,(.85,.93,1)),area('low',(0,-170,-100),(120,50),5e4)): o.parent=LR
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; t=wd.node_tree; bg=t.nodes['Background']; bg.inputs[0].default_value=(.35,.42,.48,1); bg.inputs[1].default_value=.7
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=85; cam.data.clip_end=2000
r=sc.render; r.engine='CYCLES'; r.film_transparent=True; r.use_persistent_data=True; c=sc.cycles; c.samples=int(os.environ.get('SPP','16')); c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=3; c.diffuse_bounces=1; c.glossy_bounces=2; c.transmission_bounces=0; c.use_adaptive_sampling=False; c.sample_clamp_indirect=4; c.caustics_reflective=False; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=float(os.environ.get('EXP','0')); r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGBA'; r.resolution_x=int(os.environ.get('RX','1280')); r.resolution_y=int(os.environ.get('RY','720'))
last={}
def show(S):
    u=S.get('u',0); br=S.get('br',0.); wr=S.get('wire',0.); ti=S.get('tie',0.)
    for a in 'UL':
        if last.get(a)!=u:
            Ms=[pose(t,u) for t in F[a]]; F[a+'M']=Ms; V,_=gum(a,F[a],Ms); setv(G[a],V.reshape(-1,3)); F[a+'W']=wire(a,F[a],Ms,NW)
            for t,M in zip(F[a],Ms): t.o.matrix_local=Matrix(M.tolist())
            last[a]=u
        for t,M in zip(F[a],F[a+'M']):
            i=(t.s/60+1)/2; p=ease((br-(i*.62+(.0 if a=='U' else .08)))/.30); K=M@t.seat; D=np.eye(4); D[1,3]=(1-p)*16; H=K@D; t.b.matrix_local=Matrix(H.tolist()); t.b.hide_render=bool(p<=.001); t.b.scale=t.b.scale*min(1,.3+p*2) if p<.35 else t.b.scale
            if t.t: q=ease((ti-i*.7)/.3); D[1,3]=(1-q)*5; t.t.matrix_local=Matrix((K@D).tolist()); t.t.hide_render=bool(q<=.001); t.t.scale=t.t.scale*(1.35-.35*q)
        o=WO[a]; o.hide_render=bool(wr<=.002)
        if wr>.002: W=F[a+'W']; q=np.clip(np.arange(NW)/(NW-1),0,ease(wr)); W=np.stack([np.interp(q,np.arange(NW)/(NW-1),W[:,k]) for k in range(3)],1) if wr<1 else W; W=W+(np.arange(NW)[:,None]*1e-7 if wr<1 else 0); setv(o,tube(W,.25) if wr>=1 else tube_safe(W))
    op=S.get('open',0.); bk=S.get('book',0.); 
    mu=Matrix.Translation((0,0,0)); hinge=Vector((0,45,18)); ml=Matrix.Translation(hinge)@Matrix.Rotation(math.radians(op),4,'X')@Matrix.Translation(-hinge)
    if bk>0:
        pv=Vector((0,-24,0)); A=math.radians(90*bk)
        mu=Matrix.Translation((-34*bk,0,13*math.sin(math.pi*bk)))@Matrix.Translation(pv)@Matrix.Rotation(-A,4,'X')@Matrix.Translation(-pv); ml=Matrix.Translation((34*bk,0,-13*math.sin(math.pi*bk)))@Matrix.Translation(pv)@Matrix.Rotation(A,4,'X')@Matrix.Translation(-pv)@ml
    GR['U'].matrix_world=mu; GR['L'].matrix_world=ml
    for a in 'UL':
        h=S.get('hide')==a
        if h:
            for o in GR[a].children: o.hide_render=True
        else:
            for t in F[a]: t.o.hide_render=False
            G[a].hide_render=False
    az,el,ds,tg=S['cam']; az=math.radians(az); el=math.radians(el); tg=Vector(tg); d=Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el))); cam.location=tg+d*ds; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); LR.rotation_euler=(0,0,az*.75)
def tube_safe(W):
    d=np.r_[True,np.linalg.norm(np.diff(W,axis=0),axis=1)>1e-3]; n=d.sum(); V=tube(W[:max(n,3)],.25); return np.vstack([V,np.repeat(V[-10:].mean(0)[None],NW*10-len(V),0)])
def render(p): r.filepath=p; bpy.ops.render.render(write_still=True)
if __name__=='__main__' and '--' in sys.argv and sys.argv[-2]=='stills':
    for i,S in enumerate(json.loads(sys.argv[-1])): show(S); render(os.environ['OUT']+f'{i}.png')
