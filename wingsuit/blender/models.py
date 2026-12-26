# blender -b --factory-startup -P models.py -- assets part : skydiver + parachute, tree + rocks, tree picture, ground textures
import bpy, bmesh, sys, math, random, numpy as np
from mathutils import Vector as V, Matrix
out,part=sys.argv[-2:]; random.seed(4); rng=np.random.default_rng(4)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; col=sc.collection
def mat(n,c,r=.7,m=0.,tex=None,alpha=False):
    M=bpy.data.materials.new(n); M.use_nodes=True; b=M.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; b.inputs['Metallic'].default_value=m
    if tex:
        t=M.node_tree.nodes.new('ShaderNodeTexImage'); t.image=tex; M.node_tree.links.new(t.outputs[0],b.inputs['Base Color'])
        if alpha: M.node_tree.links.new(t.outputs[1],b.inputs['Alpha'])
    return M
def obj(n,vs,fs,m=None,smooth=True,uv=None):
    me=bpy.data.meshes.new(n); me.from_pydata([tuple(v) for v in vs],[],fs); me.validate(); o=bpy.data.objects.new(n,me); col.objects.link(o)
    if uv: l=me.uv_layers.new(); [setattr(l.data[i],'uv',uv[me.loops[i].vertex_index]) for i in range(len(me.loops))]
    if m: me.materials.append(m)
    for p in me.polygons: p.use_smooth=smooth
    return o
def tube(ps,rs,k=12,cap=True):
    vs=[];fs=[];ps=[V(p) for p in ps]; up=None
    for i,p in enumerate(ps):
        t=(ps[min(i+1,len(ps)-1)]-ps[max(i-1,0)]).normalized(); a=t.orthogonal().normalized() if up is None else (up-t*up.dot(t)).normalized(); up=a; b=t.cross(a); r=rs[i]; r=r if isinstance(r,tuple) else (r,r)
        vs+=[p+a*math.cos(2*math.pi*j/k)*r[0]+b*math.sin(2*math.pi*j/k)*r[1] for j in range(k)]
    for i in range(len(ps)-1): fs+=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for j in range(k)]
    if cap: fs+=[tuple(range(k))[::-1],tuple((len(ps)-1)*k+j for j in range(k))]
    return vs,fs
def join(os,n):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in os]; bpy.context.view_layer.objects.active=os[0]; bpy.ops.object.join(); os[0].name=n; return os[0]
def ell(c,r,m,rot=None,sub=3,n='e'):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1); me=bpy.data.meshes.new(n); bm.to_mesh(me); o=bpy.data.objects.new(n,me); col.objects.link(o); me.transform(Matrix.Translation(c)@(rot or Matrix())@Matrix.Diagonal((*r,1))); me.materials.append(m); [setattr(p,'use_smooth',True) for p in me.polygons]; return o
def remesh(o,vox,sm,ratio):
    bpy.context.view_layer.objects.active=o; m=o.modifiers.new('r','REMESH'); m.mode='VOXEL'; m.voxel_size=vox; m.use_smooth_shade=True; s=o.modifiers.new('s','SMOOTH'); s.iterations=sm; s.factor=.5; d=o.modifiers.new('d','DECIMATE'); d.ratio=ratio
    for q in ('r','s','d'): bpy.ops.object.modifier_apply(modifier=q)
def export(os,f):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in os]; bpy.ops.export_scene.gltf(filepath=f'{out}/{f}.glb',use_selection=True,export_format='GLB',export_yup=True,export_image_format='AUTO')
# head points to -Y, back is +Z (becomes forward +Z / up +Y in the game)
if part=='man':
    SUIT=mat('suit',(.030,.034,.045),.62); RED=mat('red',(.80,.075,.03),.55); WHT=mat('white',(.78,.78,.76),.55); BLK=mat('black',(.012,.012,.014),.5); VIS=mat('visor',(.9,.42,.10),.06,1.); HEL=mat('helmet',(.80,.80,.80),.22); GRY=mat('grey',(.18,.19,.20),.5); WING=mat('wing',(.80,.075,.03),.6); WING2=mat('wing2',(.035,.04,.055),.6)
    def patch(f,nu,nv,m,n):                                                          # closed inflated panel: f(u,v,side)
        vs=[];fs=[];uv=[]
        for s in (1,-1):
            for i in range(nu+1):
                for j in range(nv+1): vs.append(f(i/nu,j/nv,s)); uv.append((i/nu,j/nv))
        o=(nu+1)*(nv+1)
        for i in range(nu):
            for j in range(nv): a=i*(nv+1)+j; q=(a,a+1,a+nv+2,a+nv+1); fs+=[q,tuple(o+x for x in q[::-1])]
        O=obj(n,vs,fs,m,uv=uv); bm=bmesh.new(); bm.from_mesh(O.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(O.data); return O
    def man(pose):
        fly=pose=='fly'; P={}
        for s in (-1,1):
            if fly: P[s]=dict(sh=V((.19*s,-.50,.02)),el=V((.44*s,-.36,.035)),wr=V((.67*s,-.17,.03)),hd=V((.74*s,-.10,.02)),hip=V((.10*s,.06,0)),kn=V((.215*s,.50,-.01)),an=V((.33*s,.92,.03)),toe=V((.375*s,1.12,.05)))
            else: P[s]=dict(sh=V((.19*s,-.50,.0)),el=V((.33*s,-.70,-.10)),wr=V((.25*s,-.96,-.06)),hd=V((.24*s,-1.05,-.05)),hip=V((.10*s,.06,0)),kn=V((.15*s,.44,-.20)),an=V((.15*s,.88,-.12)),toe=V((.17*s,.99,-.28)))
        parts=[]
        def T(ps,rs,k=14): v,f=tube(ps,rs,k); parts.append(obj('b',v,f,SUIT))
        T([(0,.13,0),(0,.02,0),(0,-.14,.0),(0,-.32,.0),(0,-.46,.0),(0,-.56,.0),(0,-.62,0)],[(.10,.10),(.17,.125),(.155,.115),(.19,.135),(.20,.13),(.14,.10),(.07,.07)],18)
        # tube cross axes are arbitrary, so flatten the torso explicitly
        t=parts[0]; [setattr(v,'co',V((v.co.x,v.co.y,v.co.z))) for v in t.data.vertices]
        for s in (-1,1):
            p=P[s]; T([p['sh']-V((.08*s,.0,0)),p['sh'],p['sh'].lerp(p['el'],.5),p['el'],p['el'].lerp(p['wr'],.4),p['wr']],[.075,.082,.068,.056,.055,.040]); T([p['hip']-V((0,.06,0)),p['hip'],p['hip'].lerp(p['kn'],.45),p['kn'],p['kn'].lerp(p['an'],.35),p['an']],[.09,.108,.093,.070,.072,.050])
        body=join(parts,'body'); remesh(body,.014,7,.22)
        body.data.materials.clear(); [body.data.materials.append(m) for m in (SUIT,RED,WHT)]
        for f in body.data.polygons:
            c=f.center; x=abs(c.x)
            if c.y<-.30 and x>.27 and fly: f.material_index=1 if x<.46 else 0
            if c.y>.30: f.material_index=1 if .56<c.y<.80 else 0
            f.use_smooth=True
        os=[body]
        neck=V((0,-.60,.01)); hc=V((0,-.755,.045)) if fly else V((0,-.77,-.01)); v,f=tube([neck+V((0,.05,0)),neck,hc],[.065,.058,.06]); os.append(obj('neck',v,f,BLK))
        R=Matrix.Rotation(math.radians(-28 if fly else -78),4,'X'); os.append(ell(hc,(.118,.142,.136),HEL,R,4)); q=R.to_3x3()
        for i in range(1): os.append(ell(hc+q@V((0,-.036,-.022)),(.108,.118,.092),VIS,R,4))
        for s in (-1,1): os.append(ell(hc+V((.113*s,.02,.0)),(.018,.05,.05),BLK,None,2))
        v,f=tube([hc+q@V((0,-.135,.075)),hc+q@V((0,.0,.142)),hc+q@V((0,.13,.06))],[(.008,.022)]*3,8); os.append(obj('st',v,f,RED))
        bx=ell(hc+q@V((0,-.03,.158)),(.026,.036,.022),BLK,R,2); os.append(bx)               # action camera
        # container (parachute backpack) with flaps and straps
        def box(c,h,m,b=.03,rot=None):
            bm=bmesh.new(); bmesh.ops.create_cube(bm,size=2); me=bpy.data.meshes.new('x'); bm.to_mesh(me); me.transform(Matrix.Diagonal((*h,1))); o=bpy.data.objects.new('x',me); col.objects.link(o); me.materials.append(m); mo=o.modifiers.new('b','BEVEL'); mo.width=b; mo.segments=4; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='b'); me.transform(Matrix.Translation(c)@(rot or Matrix())); [setattr(p,'use_smooth',True) for p in me.polygons]; return o
        os+=[box((0,-.26,.175),(.135,.235,.062),BLK,.045),box((0,-.40,.215),(.112,.085,.030),GRY,.022),box((0,-.17,.222),(.105,.105,.026),GRY,.022),box((0,-.285,.236),(.105,.012,.010),RED,.006),box((0,-.17,.250),(.045,.045,.006),WHT,.005)]
        for s in (-1,1):
            v,f=tube([(.10*s,-.47,.17),(.125*s,-.56,.09),(.125*s,-.53,-.09),(.115*s,-.36,-.155),(.12*s,-.12,-.13),(.17*s,.0,-.02)],[(.021,.007)]*6,8); os.append(obj('strap',v,f,GRY))
            p=P[s]; dr=(p['hd']-p['wr']).normalized(); rt=dr.to_track_quat('Y','Z').to_matrix().to_4x4(); os.append(ell(p['wr']+dr*.075,(.042,.078,.027),BLK,rt)); os.append(ell(p['wr']+dr*.055+V((-.032*s,-.02,-.012)),(.017,.045,.017),BLK,rt,2)); v,f=tube([p['wr']-dr*.02,p['wr']+dr*.02],[.047,.047]); os.append(obj('cuff',v,f,WHT))
            dr=(p['toe']-p['an']).normalized(); rt=dr.to_track_quat('Y','Z').to_matrix().to_4x4(); os.append(ell(p['an']+dr*.085,(.050,.135,.045),WHT,rt)); os.append(ell(p['an']+dr*.085+rt.to_3x3()@V((0,0,-.022)),(.053,.140,.032),RED,rt)); v,f=tube([p['kn'].lerp(p['an'],.78),p['an']+dr*.02],[.062,.060]); os.append(obj('boot',v,f,BLK))
            for q0 in ((.12,.17),(.70,.75)): v,f=tube([p['kn'].lerp(p['an'],q0[0]),p['kn'].lerp(p['an'],q0[1])],[.079-.02*q0[0]]*2,16); os.append(obj('ring',v,f,WHT))
            if fly:
                for q0 in (.30,.95): v,f=tube([p['sh'].lerp(p['el'],q0),p['sh'].lerp(p['el'],q0+.05)],[.073-.010*q0]*2,16); os.append(obj('ring',v,f,WHT))
                A,B=p['sh']+V((0,.02,0)),p['hd']-V((.03*s,-.01,0)); C,D=V((.14*s,.12,0)),V((.52*s,.42,.015))   # leading edge = arm, trailing edge = hip to wingtip
                def fw(u,vv,sd,A=A,B=B,C=C,D=D):
                    le=A.lerp(B,u); 
                    if u<.55: le=p['sh'].lerp(p['el'],u/.55)
                    else: le=p['el'].lerp(p['hd'],(u-.55)/.45)
                    tr=C.lerp(D,u)+V((0,-.05*math.sin(math.pi*u),0)); q=le.lerp(tr,vv); th=.062*(1-.55*u)*(max(0,math.sin(math.pi*min(1,vv**.62)))**.8)*(.80+.20*abs(math.sin(math.pi*u*5))); cam=.05*math.sin(math.pi*vv**.7)*(1-u*.4); return q+V((0,0,cam+sd*th))
                os.append(patch(fw,30,18,WING,'wing')); w=os[-1]; w.data.materials.append(WING2); w.data.materials.append(WHT); uvl=w.data.uv_layers[0].data
                for pl in w.data.polygons:
                    u=sum(uvl[i].uv.x for i in pl.loop_indices)/pl.loop_total; vv=sum(uvl[i].uv.y for i in pl.loop_indices)/pl.loop_total; pl.material_index=0 if vv<.42 else 2 if vv<.48 else 1
        if fly:
            def lw(u,vv,sd):
                x=(u-.5)*2; y0=.08+.05*abs(x); a=P[1]['hip'].lerp(P[1]['kn'],min(1,vv*1.9)) if vv<.526 else P[1]['kn'].lerp(P[1]['an'],(vv-.526)/.474); q=V((a.x*x,a.y+(-.10*(1-x*x)*vv),a.z)); th=.075*(max(0,1-abs(x)**3))*(max(0,math.sin(math.pi*min(1,.12+vv*.88)))**.7)*(.8+.2*abs(math.sin(math.pi*u*4))); return q+V((0,0,.03*vv+sd*th))
            os.append(patch(lw,28,20,WING2,'wing')); w=os[-1]; w.data.materials.append(RED); w.data.materials.append(WHT)
            for pl in w.data.polygons: vv=sum(w.data.uv_layers[0].data[i].uv.y for i in pl.loop_indices)/pl.loop_total; pl.material_index=1 if vv>.72 else 2 if vv>.66 else 0
        o=join(os,pose); return o
    f,h=man('fly'),man('hang')
    C=[mat('c1',(.86,.10,.03),.6),mat('c2',(.92,.90,.86),.6),mat('c3',(.035,.045,.075),.6)]; LN=mat('line',(.75,.75,.72),.6); N=9; pts=[]; cells=[]; sp=.70; R=7.6; ch=2.9; lines=[]
    prof=lambda t:.42*(1.5*math.sqrt(max(t,0))*(1-t)**.9+.02)
    for c in range(N):
        vs=[];fs=[];K,J=8,18
        for i in range(K+1):
            a=((c+i/K)/N-.5)*2*sp; bl=math.sin(math.pi*i/K)*.10; e=(1-abs(a/sp)**4*.35)
            for j in range(2*J):
                t=j/J if j<=J else 2-j/J; top=j<=J; z=(prof(t)*(1+bl*1.6) if top else -.05-.02*bl)*e; y=(t-.35)*ch*(.80+.2*e); r=R+z; vs.append((math.sin(a)*r,y,math.cos(a)*r-R))
        for i in range(K): fs+=[(i*2*J+j,i*2*J+(j+1)%(2*J),(i+1)*2*J+(j+1)%(2*J),(i+1)*2*J+j) for j in range(2*J)]
        fs+=[tuple(range(2*J))[::-1],tuple(K*2*J+j for j in range(2*J))]; o=obj('cell',vs,fs,C[[0,0,1,2,2,2,1,0,0][c]]); cells.append(o)
    for c in range(0,N+1,1):
        a=(c/N-.5)*2*sp; s=-1 if c<N/2 else 1
        for t in (.06,.36,.68): v,f_=tube([(math.sin(a)*(R-.05),(t-.35)*ch,math.cos(a)*(R-.05)-R),(.55*math.copysign(1,s)*abs(a)/sp,(t-.35)*.7,-3.4),(.20*s,(t-.35)*.10,-5.0)],[.006]*3,4,False); lines.append(obj('l',v,f_,LN))
        if c in (0,1,8,9): v,f_=tube([(math.sin(a)*(R-.02),.62*ch,math.cos(a)*(R-.02)-R),(.26*s,.2,-4.6)],[.005]*2,4,False); lines.append(obj('l',v,f_,LN))
    slider=obj('slider',[(-.3,-.25,-4.2),(.3,-.25,-4.2),(.3,.2,-4.2),(-.3,.2,-4.2)],[(0,1,2,3)],C[0]); can=join(cells+lines+[slider],'canopy'); [bpy.context.view_layer.objects.__class__]
    export([f],'fly'); export([h],'hang'); export([can],'canopy'); print('tris',[sum(len(p.vertices)-2 for p in o.data.polygons) for o in (f,h,can)])
    # preview
    f.location=(-1.5,0,0); h.rotation_euler=(math.radians(-90),0,0); h.location=(1.0,0,0); can.location=(4.6,0,4.2); can.scale=(.5,.5,.5)
    cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); col.objects.link(cam); cam.location=(.6,4.6,3.2); cam.rotation_euler=(V((.9,0,.4))-cam.location).to_track_quat('-Z','Y').to_euler(); sc.camera=cam; cam.data.lens=33
    L=bpy.data.lights.new('s','SUN'); L.energy=4; lo=bpy.data.objects.new('s',L); col.objects.link(lo); lo.rotation_euler=(.7,.3,.5); sc.world=bpy.data.worlds.new('w'); sc.world.use_nodes=True; sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.5,.65,.9,1); sc.render.engine='CYCLES'; sc.cycles.samples=16; sc.cycles.use_denoising=True; sc.render.resolution_x=1200; sc.render.resolution_y=620; pass
def world(c,s=1.): sc.world=bpy.data.worlds.new('w'); sc.world.use_nodes=True; b=sc.world.node_tree.nodes['Background']; b.inputs[0].default_value=(*c,1); b.inputs[1].default_value=s
def shot(path,w,h,loc,tgt,size,transp=True,spp=32,up='Y'):
    cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); col.objects.link(cam); cam.data.type='ORTHO'; cam.data.ortho_scale=size; cam.location=loc; cam.rotation_euler=(V(tgt)-V(loc)).to_track_quat('-Z',up).to_euler(); sc.camera=cam; r=sc.render; r.engine='CYCLES'; sc.cycles.samples=spp; sc.cycles.use_denoising=True; r.film_transparent=transp; r.resolution_x=w; r.resolution_y=h; r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGBA' if transp else 'RGB'; sc.view_settings.view_transform='Standard'; r.filepath=path; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(cam)
if part=='tree':
    # 1) one fir branch made of real needles, rendered to a cut-out picture
    BK=mat('bark',(.10,.062,.036),.9); ND=[mat('n%d'%i,c,.6) for i,c in enumerate([(.045,.115,.030),(.065,.15,.040),(.035,.09,.028)])]; vs=[[],[],[]];fs=[[],[],[]]
    def needles(a,b,n,L):
        a,b=V(a),V(b); d=(b-a).normalized(); s=V((-d.y,d.x,0))
        for i in range(n):
            p=a.lerp(b,random.random()); g=random.choice((-1,1)); q=(d*random.uniform(.35,.9)+s*g*random.uniform(.4,1)+V((0,0,random.uniform(-.5,.5)))).normalized()*L*random.uniform(.7,1.2); w=q.cross(V((0,0,1))).normalized()*.0032; k=random.randrange(3); o=len(vs[k]); vs[k]+=[p-w,p+w,p+q*.8+w*.7,p+q,p+q*.8-w*.7]; fs[k].append((o,o+1,o+2,o+3,o+4))
    tw=[]
    def twig(a,b,r): v,f=tube([a,b],[r,r*.4],6); tw.append(obj('t',v,f,BK))
    twig((0,0,0),(0,1,0),.012); needles((0,.05,0),(0,1.0,0),1100,.055)
    for i in range(15):
        y=.06+i*.06; L=.42*(1-y)**.75+.05
        for g in (-1,1):
            e=(g*L*.86,y+L*.55,random.uniform(-.03,.0)); twig((0,y,0),e,.006); needles((0,y,0),e,int(1500*L)+60,.05)
            for q in (.35,.6,.8): c=V((0,y,0)).lerp(V(e),q); l2=L*.33*(1.1-q*.6); e2=(c.x+g*l2*.35,c.y+l2*.95,-.01); needles(c,e2,int(1100*l2)+20,.045); e3=(c.x+g*l2*.95,c.y-l2*.05,-.01); needles(c,e3,int(1100*l2)+20,.045)
    os=tw+[obj('n%d'%k,vs[k],fs[k],ND[k],False) for k in range(3)]; world((1,1,1),1.25); L=bpy.data.lights.new('s','SUN'); L.energy=1.6; L.angle=.3; lo=bpy.data.objects.new('s',L); col.objects.link(lo); lo.rotation_euler=(.5,.3,0)
    shot(out+'/branch.png',512,512,(0,.53,3),(0,.53,0),1.12)
    for o in os: bpy.data.objects.remove(o)
    im=bpy.data.images.load(out+'/branch.png'); CARD=mat('needles',(1,1,1),.9,0,im,True)
    def tree(seed,H,sp,wh,dens):
        random.seed(seed); v,f=tube([(0,0,-.6),(0,0,H*.3),(random.uniform(-.1,.1),0,H*.7),(0,0,H*.98)],[.26,.19,.09,.015],7); o=[obj('trunk',v,f,BK,uv=[(0,0)]*len(v))]; vs=[];fs=[];uv=[]
        for i in range(wh):
            q=i/(wh-1); z=H*(.10+.88*q); L=sp*(1-q)**.82*random.uniform(.85,1.12)+.30; n=max(3,int(dens*(1-q*.45))); a0=random.random()*6.28; dr=.62-.70*q
            for k in range(n):
                zb=z; a=a0+k*2*math.pi/n+random.uniform(-.35,.35); z=zb+random.uniform(-.38,.38); d=V((math.cos(a),math.sin(a),0)); s=V((-d.y,d.x,0)); l=L*random.uniform(.8,1.15); w=l*.56; z1=z-l*dr; m=z-l*dr*.32+l*.05; c=len(vs); tl=random.uniform(-.25,.25)
                for t,zz in ((0,z),(.5,m),(1,z1)):
                    for g in (-1,0,1): vs.append(d*l*t+s*g*w+V((0,0,zz-abs(g)*w*.55+g*w*tl*.5))); uv.append((.5+g*.48,.03+t*.94))
                z=zb
                for r in range(2): fs+=[(c+r*3,c+r*3+1,c+r*3+4,c+r*3+3),(c+r*3+1,c+r*3+2,c+r*3+5,c+r*3+4)]
        for g in range(3): a=g*2.09; s=V((math.cos(a),math.sin(a),0)); c=len(vs); vs+=[V((0,0,H*.90))-s*.35,V((0,0,H*.90))+s*.35,V((0,0,H*1.04))+s*.35,V((0,0,H*1.04))-s*.35]; uv+=[(.1,.2),(.9,.2),(.9,1),(.1,1)]; fs.append((c,c+1,c+2,c+3))
        o.append(obj('leaf',vs,fs,CARD,True,uv)); return o
    sc.cycles.transparent_max_bounces=64; sc.cycles.max_bounces=6; a=tree(3,13,2.75,25,8); join(a,'tree0'); shot(out+'/treecard.png',256,512,(0,-40,6.6),(0,0,6.6),14.0,True,48)
    # rounded normals, so the crown is lit like a solid cone and not like loose cards
    me=a[0].data; N=[]
    for v in me.vertices: r=V((v.co.x,v.co.y,0)); N.append(((r.normalized()*.8+V((0,0,.55+.3*(v.co.z/13)))).normalized()) if r.length>.3 else V((0,0,1)))
    me.normals_split_custom_set_from_vertices(N); export([a[0]],'tree'); print('tree tris',sum(len(p.vertices)-2 for p in me.polygons))
    bpy.data.objects.remove(a[0])
    from mathutils import noise as nz
    RK=mat('rock',(.42,.39,.35),.95); rs=[]
    for i in range(2):
        o=ell((0,0,0),(1,.82,.66),RK,None,4,'rock%d'%i)
        for v in o.data.vertices: p=v.co*1.1+V((i*9,0,3)); c=nz.cell(p*2.1); v.co*=1+.32*nz.noise(p)+.12*nz.noise(p*3)+.10*(round(nz.noise(p*1.7)*4)/4); v.co.z=max(v.co.z,-.45)
        d=o.modifiers.new('d','DECIMATE'); d.ratio=.8; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='d'); [setattr(p,'use_smooth',True) for p in o.data.polygons]; rs.append(o)
    export(rs,'rocks')
if part=='ground':
    # seamless ground pictures: everything is repeated over the borders
    def wrap(p,m=.12): return [V((p[0]+i,p[1]+j,p[2])) for i in (-1,0,1) for j in (-1,0,1) if -m<p[0]+i<1+m and -m<p[1]+j<1+m]
    world((1,1,1),.9); L=bpy.data.lights.new('s','SUN'); L.energy=2.2; L.angle=.2; lo=bpy.data.objects.new('s',L); col.objects.link(lo); lo.rotation_euler=(.6,.4,0)
    base=obj('p',[(-1,-1,0),(2,-1,0),(2,2,0),(-1,2,0)],[(0,1,2,3)],mat('soil',(.075,.060,.032),.95)); cs=[(.10,.17,.030),(.16,.21,.045),(.22,.23,.075),(.07,.13,.028),(.30,.26,.12)]; vs=[[] for _ in cs]; fs=[[] for _ in cs]
    for i in range(26000):
        p=(random.random(),random.random(),0); k=random.choices(range(5),(5,5,3,5,1))[0]; a=random.random()*6.28; l=random.uniform(.02,.055); d=V((math.cos(a),math.sin(a),0)); s=V((-d.y,d.x,0))*random.uniform(.0011,.0022); h=random.uniform(.015,.05)
        for q in wrap(p,.06): o=len(vs[k]); vs[k]+=[q-s,q+s,q+d*l*.5+s*.8+V((0,0,h)),q+d*l+V((0,0,h*.8)),q+d*l*.5-s*.8+V((0,0,h))]; fs[k].append((o,o+1,o+2,o+3,o+4))
    os=[obj('g',vs[k],fs[k],mat('g%d'%k,cs[k],.8),False) for k in range(5)]; shot(out+'/grass.png',512,512,(.5,.5,3),(.5,.5,0),1.,False,48); [bpy.data.objects.remove(o) for o in os]
    from mathutils import noise as nz
    gm=[mat('s%d'%k,c,.85) for k,c in enumerate([(.30,.28,.25),(.21,.20,.19),(.38,.34,.29),(.16,.15,.145)])]; rs=[]
    for k in range(8):
        o=ell((0,0,0),(1,.8,.55),gm[k%4],None,3,'r')
        for v in o.data.vertices: v.co*=1+.25*nz.noise(v.co*1.3+V((k*7,0,0)))
        rs.append(o.data); bpy.data.objects.remove(o)
    base.data.materials[0]=mat('sand',(.23,.20,.16),.95)
    for i in range(1500):
        r=.008+.040*random.random()**3.2; m=random.choice(rs); e=(random.uniform(-.3,.3),random.uniform(-.3,.3),random.random()*6.28)
        for q in wrap((random.random(),random.random(),r*.12)): o=bpy.data.objects.new('r',m); col.objects.link(o); o.location=q; o.scale=(r,r,r); o.rotation_euler=e
    shot(out+'/gravel.png',512,512,(.5,.5,3),(.5,.5,0),1.,False,48)
