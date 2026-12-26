# blender -b --factory-startup -P trees.py -- models_dir out species : photoscanned Poly Haven tree (or the palm built here) -> view atlas (8 directions x 3 heights, colour + normal), leaf cluster cards, light near mesh
import bpy, sys, math, random, numpy as np, mathutils
from mathutils import Vector as V
src,out,name=sys.argv[-3:]; random.seed(5); bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def mat(n,c): M=bpy.data.materials.new(n); M.use_nodes=True; b=M.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=.7; return M
def obj(n,vs,fs,m=None,uv=None):
    me=bpy.data.meshes.new(n); me.from_pydata([tuple(v) for v in vs],[],fs); o=bpy.data.objects.new(n,me); sc.collection.objects.link(o)
    if uv: l=me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',[c for lp in me.loops for c in uv[lp.vertex_index]])
    if m: me.materials.append(m)
    for p in me.polygons: p.use_smooth=True
    return o
def tube(ps,rs,k=8):
    vs=[];fs=[];uv=[];ps=[V(p) for p in ps]
    for i,p in enumerate(ps):
        t=(ps[min(i+1,len(ps)-1)]-ps[max(i-1,0)]).normalized(); a=t.cross(V((0,1,0.01))).normalized(); b=t.cross(a)
        for j in range(k+1): q=2*math.pi*j/k; vs.append(p+(a*math.cos(q)+b*math.sin(q))*rs[i]); uv.append((j/k,i))
    for i in range(len(ps)-1): fs+=[(i*(k+1)+j,i*(k+1)+j+1,(i+1)*(k+1)+j+1,(i+1)*(k+1)+j) for j in range(k)]
    return vs,fs,uv
palm=name=='palm'
if not palm:
    bpy.ops.import_scene.gltf(filepath=f'{src}/{name}/{name}.gltf')
    ob=[o for o in sc.objects if o.type=='MESH']; print('PARTS',[(o.name,len(o.data.polygons),[m.name for m in o.data.materials]) for o in ob][:8])
else:
    TR=mat('trunk',(.30,.235,.17)); LF=[mat('l%d'%i,c) for i,c in enumerate([(.115,.20,.035),(.15,.25,.05),(.23,.27,.075)])]; H=9.; bend=lambda t:V((1.7*t*t,0,H*t)); n=46
    vs,fs,uv=tube([bend(i/n)-V((0,0,.3)) for i in range(n+1)],[.21*(1-.55*i/n)+(.10 if i<3 else 0)+.018*(i%2) for i in range(n+1)],12); ob=[obj('trunk',vs,fs,TR)]; top=bend(1)-V((0,0,.3)); fronds=[]
    def frond(L,droop,flat=False):                                              # midrib along x, leaflets both sides
        V_=[[],[],[]];F_=[[],[],[]]; ribs=[]
        for i in range(72):
            t=.10+.90*i/71; c=V((L*t*(1-.16*droop*t),0,-droop*L*.50*t*t+.12*L*t)); w=L*.30*math.sin(math.pi*min(1,.16+t*.86))**.7+.05
            for s in (-1,1):
                d=V((.55+.3*t,s*1.,-.45*droop-.25*random.random()-(0 if flat else .15))).normalized()*w*random.uniform(.85,1.1); e=V((1,-s*.3,0)).normalized()*.028; k=random.choices((0,1,2),(5,4,.6))[0]; o=len(V_[k]); V_[k]+=[c-e*.6,c+e*.6,c+d*.55+e+V((0,0,.02)),c+d+V((0,0,-.10*w)),c+d*.55-e+V((0,0,.02))]; F_[k].append((o,o+1,o+2,o+3,o+4))
        r=[V((L*t*(1-.16*droop*t),0,-droop*L*.50*t*t+.12*L*t)) for t in [q/14 for q in range(15)]]; v,f,_=tube(r,[.045*(1-.85*q/14) for q in range(15)],5); os=[obj('rib',v,f,LF[2])]+[obj('lf',V_[k],F_[k],LF[k]) for k in range(3)]
        bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in os]; bpy.context.view_layer.objects.active=os[0]; bpy.ops.object.join(); return os[0]
    pr=[]
    for i in range(26): ph=i*2.4; up=1-i/25; dr=.35+1.05*(1-up)+random.uniform(-.1,.1); L=random.uniform(3.4,4.2); o=frond(L,dr); o.location=top; o.rotation_euler=(random.uniform(-.2,.2),-.95*up+.18,ph); ob.append(o); pr.append((ph,-.95*up+.18,dr,L))
    for i in range(7): bpy.ops.mesh.primitive_uv_sphere_add(radius=.13,segments=10,ring_count=8,location=top+V((math.cos(i)*.24,math.sin(i)*.24,-.16))); bpy.context.object.data.materials.append(TR); ob.append(bpy.context.object)
bpy.context.view_layer.update(); lo=V((1e9,)*3);hi=V((-1e9,)*3)
for o in ob:
    for c in o.bound_box: p=o.matrix_world@V(c); lo=V(map(min,lo,p)); hi=V(map(max,hi,p))
C=(lo+hi)/2; C.x=C.x if palm else C.x; Rr=max((hi-lo).length*.5*.86,(hi.z-lo.z)*.52); print('BOX',name,lo,hi,'R',Rr)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1)
r=sc.render; r.engine='CYCLES'; sc.cycles.samples=20; sc.cycles.use_denoising=False; r.film_transparent=True; r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGBA'; sc.view_settings.view_transform='Standard'; sc.cycles.max_bounces=3; r.use_persistent_data=True
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); cam.data.type='ORTHO'; sc.camera=cam; cam.data.clip_end=500
NM=bpy.data.materials.new('nm'); NM.use_nodes=True; nt=NM.node_tree; nt.nodes.clear(); g=nt.nodes.new('ShaderNodeNewGeometry'); m1=nt.nodes.new('ShaderNodeVectorMath'); m1.operation='MULTIPLY_ADD'; m1.inputs[1].default_value=(.5,)*3; m1.inputs[2].default_value=(.5,)*3; em=nt.nodes.new('ShaderNodeEmission'); ou=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(g.outputs['Normal'],m1.inputs[0]); nt.links.new(m1.outputs[0],em.inputs[0]); nt.links.new(em.outputs[0],ou.inputs[0])
vl=sc.view_layers[0]
def shoot(p,c,d,size,px,normal):
    cam.location=c+d*60; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); cam.data.ortho_scale=size; r.resolution_x=r.resolution_y=px; vl.material_override=NM if normal else None; sc.view_settings.view_transform='Raw' if normal else 'Standard'; sc.cycles.samples=12 if normal else 24; r.filepath=p; bpy.ops.render.render(write_still=True)
import json
for k in (0,1):
    for e,el in enumerate((6,34,68)):
        for a in range(8): az=a*math.pi/4; q=math.radians(el); shoot(f'{out}/{name}_{k}_{e}_{a}.png',C,V((math.cos(az)*math.cos(q),math.sin(az)*math.cos(q),math.sin(q))),2*Rr,256,k)
J=dict(c=list(C),R=Rr,lo=list(lo),hi=list(hi))
if not palm:
    # clusters: real leaves of this tree around a few points, seen from the outside
    pts=[]; L=[o for o in ob]; big=max(ob,key=lambda o:len(o.data.polygons)); me=big.data; mw=np.array(big.matrix_world); mi=np.zeros(len(me.polygons),int); me.polygons.foreach_get('material_index',mi); leaf=[i for i,m in enumerate(me.materials) if 'leav' in m.name.lower()]; cen=np.zeros(len(me.polygons)*3); me.polygons.foreach_get('center',cen); cen=cen.reshape(-1,3)@mw[:3,:3].T+mw[:3,3]
    lm=np.isin(mi,leaf) if leaf and len(me.materials)>1 else np.ones(len(mi),bool); LC=cen[lm]; print('leaf faces',lm.sum()); rng=np.random.default_rng(2)
    # farthest-point sample of leaf volume = card positions
    S=LC[rng.choice(len(LC),6000)]; P=[S[0]]; D=np.linalg.norm(S-P[0],axis=1)
    for _ in range(169): i=D.argmax(); P.append(S[i]); D=np.minimum(D,np.linalg.norm(S-S[i],axis=1))
    J['cards']=np.round(np.array(P),3).tolist(); J['rad']=float(D.max()); cc=np.array(C); far=sorted(P,key=lambda p:-np.linalg.norm(p-cc)); keep=me
    ALL=[o for o in ob]
    for q in range(4):
        p=np.array(far[q*7]); d=V(p-cc).normalized(); rad=J['rad']*1.25; sel=np.linalg.norm(cen-p,axis=1)<rad; bpy.ops.object.select_all(action='DESELECT'); c2=big.copy(); c2.data=me.copy(); sc.collection.objects.link(c2); import bmesh; bm=bmesh.new(); bm.from_mesh(c2.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[f for f in bm.faces if not sel[f.index]],context='FACES'); bm.to_mesh(c2.data); bm.free()
        for o in ALL: o.hide_render=True
        shoot(f'{out}/{name}_cl_{q}.png',V(p),d,rad*2,256,False); bpy.data.objects.remove(c2)
        for o in ALL: o.hide_render=False
else:
    for o in ob: o.hide_render=True
    f=frond(4.,.0,True); shoot(f'{out}/palm_cl_0.png',V((2.,0,.2)),V((0,0,1)),4.2,512,False); J['fronds']=pr; J['top']=list(top)
json.dump(J,open(f'{out}/{name}.json','w'))
