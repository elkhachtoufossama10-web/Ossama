import bpy, os, sys, math, json, numpy as np
from mathutils import Vector, Matrix
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; FPS=24
RX,RY,SPP=int(os.environ.get('RX',1080)),int(os.environ.get('RY',1920)),int(os.environ.get('SPP',8))
def e(x): x=min(1,max(0,x)); return x*x*x*(x*(6*x-15)+10)
def key(t,K):
    """smooth interpolation through (time, value or tuple) keys"""
    if t<=K[0][0]: return np.array(K[0][1],float)
    for (a,p),(b,q) in zip(K,K[1:]):
        if t<=b: return np.array(p,float)+(np.array(q,float)-np.array(p,float))*e((t-a)/(b-a))
    return np.array(K[-1][1],float)
def mat(n,c,r=.4,metal=0,sss=0,rad=(1,.3,.2),sc_=1,coat=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; b.inputs['Metallic'].default_value=metal; b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Radius'].default_value=rad; b.inputs['Subsurface Scale'].default_value=sc_; b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.1; return m
def noise(m,scale,st,dist,vec=(1,1,1),detail=3,prev=None):
    t=m.node_tree; N=t.nodes.new; c=N('ShaderNodeTexCoord'); p=N('ShaderNodeMapping'); p.inputs['Scale'].default_value=vec; n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail; u=N('ShaderNodeBump'); u.inputs['Strength'].default_value=st; u.inputs['Distance'].default_value=dist
    L=t.links.new; L(c.outputs['Object'],p.inputs[0]); L(p.outputs[0],n.inputs['Vector']); L(n.outputs[0],u.inputs['Height'])
    b=t.nodes['Principled BSDF']; k=b.inputs['Normal'].links
    if k: L(k[0].from_socket,u.inputs['Normal'])
    L(u.outputs[0],b.inputs['Normal']); return n
def vcol(m):
    t=m.node_tree; a=t.nodes.new('ShaderNodeAttribute'); a.attribute_name='col'; t.links.new(a.outputs['Color'],t.nodes['Principled BSDF'].inputs['Base Color'])
def mesh(n,V,F,m,smooth=True,col=None):
    V=np.asarray(V,np.float32); me=bpy.data.meshes.new(n)
    if isinstance(F,np.ndarray):
        k=F.shape[1]; me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,k,dtype=np.int32)); me.update(calc_edges=True)
    else: me.from_pydata(V.tolist(),[],F)
    me.polygons.foreach_set('use_smooth',np.full(len(me.polygons),smooth)); o=bpy.data.objects.new(n,me); sc.collection.objects.link(o)
    for x in (m if isinstance(m,list) else [m]): me.materials.append(x)
    if col is not None: a=me.attributes.new('col','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.c_[col,np.ones(len(V))].astype(np.float32).ravel())
    return o
def setv(o,V): o.data.vertices.foreach_set('co',np.asarray(V,np.float32).ravel()); o.data.update()
def gridf(a,b,wrap=False):
    i,j=np.meshgrid(np.arange(a-1),np.arange(b if wrap else b-1),indexing='ij'); k=(j+1)%b; return np.stack([i*b+j,i*b+k,(i+1)*b+k,(i+1)*b+j],-1).reshape(-1,4)
def lathe(n,P,m,k=256):
    P=np.array(P,float); a=np.arange(k)/k*2*np.pi; V=np.stack([P[:,0,None]*np.cos(a),P[:,0,None]*np.sin(a),np.repeat(P[:,1,None],k,1)],-1).reshape(-1,3); return mesh(n,V,gridf(len(P),k,True),m)
cd=bpy.data.cameras.new('cam'); cam=bpy.data.objects.new('cam',cd); sc.collection.objects.link(cam); sc.camera=cam; cd.sensor_fit='VERTICAL'; cd.sensor_height=36; cd.clip_start=.1; cd.clip_end=3000
def look(p,tg,lens,up=(0,0,1),f=None):
    p,tg,up=Vector(p),Vector(tg),Vector(up); z=(p-tg).normalized(); x=up.cross(z).normalized(); y=z.cross(x); cam.matrix_world=Matrix.Translation(p)@Matrix((x,y,z)).transposed().to_4x4(); cd.lens=lens
    cd.dof.use_dof=f is not None
    if f: cd.dof.focus_distance=(p-tg).length; cd.dof.aperture_fstop=f
LG=[]
def area(loc,size,en,c=(1,1,1),tg=(0,0,0)):
    """softbox placed in camera space around the target: x right, y up, z towards the camera"""
    l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size,l.size_y=size; l.energy=en; l.color=c; o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); LG.append((o,Vector(loc),Vector(tg))); return o
def lights(tg):
    R=cam.matrix_world.to_3x3(); T=Vector(tg)
    for o,p,q in LG: z=(p-q).normalized(); o.matrix_world=Matrix.Translation(T+R@p)@(R@z.to_track_quat('Z','Y').to_matrix()).to_4x4()
def world(c,s): w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=(*c,1); b.inputs[1].default_value=s
def studio(s):
    """soft blotchy surround so polished metal has something to reflect"""
    t=sc.world.node_tree; N=t.nodes.new; c=N('ShaderNodeTexCoord'); n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.7; n.inputs['Detail'].default_value=0; q=N('ShaderNodeValToRGB'); E=q.color_ramp.elements; E[0].position=.40; E[0].color=(.05,.055,.065,1); E[1].position=.62; E[1].color=(1,.96,.9,1); t.links.new(c.outputs['Generated'],n.inputs['Vector']); t.links.new(n.outputs[0],q.inputs[0]); t.links.new(q.outputs[0],t.nodes['Background'].inputs[0]); t.nodes['Background'].inputs[1].default_value=s
r=sc.render; r.engine='CYCLES'; r.resolution_x,r.resolution_y=RX,RY; r.resolution_percentage=100; r.film_transparent=True; r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGBA'; r.use_persistent_data=True; r.fps=FPS
c=sc.cycles; c.device='CPU'; c.samples=SPP; c.use_adaptive_sampling=False; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.max_bounces=5; c.diffuse_bounces=2; c.glossy_bounces=4; c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=4; c.sample_clamp_direct=12
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
def proj(p):
    from bpy_extras.object_utils import world_to_camera_view as w
    bpy.context.view_layer.update(); q=w(sc,cam,Vector(p)); return [round(q.x,4),round(1-q.y,4)]
def run(show):
    """args: stills t1 t2 ... | frames offset first last count"""
    a=sys.argv[sys.argv.index('--')+1:]; D=os.environ['OUT']
    if a[0]=='stills':
        for t in a[1:]: show(float(t)); r.filepath=f'{D}/{float(t):05.2f}.png'; bpy.ops.render.render(write_still=True)
        return
    off,i0,i1,n=map(int,a[1:5]); todo=[i for i in range(i0,i1) if not os.path.exists(f'{D}/{i:04d}.png')]; todo.sort(key=lambda i:(i%24!=0,i%6!=0,i))   # coarse pass first
    for i in todo[:n]:
        L=show((i-off)/FPS) or {}; p=f'{D}/{i:04d}'; r.filepath=p+'.tmp.png'; bpy.ops.render.render(write_still=True); json.dump(L,open(p+'.json','w')); os.replace(p+'.tmp.png',p+'.png')
    print('LEFT',len(todo[n:]))
