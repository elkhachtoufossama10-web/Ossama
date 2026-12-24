import stage as S, fox, numpy as np, look, sys
from PIL import Image
t=__import__('time').time(); sc=S.reset(960,540,24); F=S.Fox(170000); print('built',time:=__import__('time').time()-t,len(F.g['v']))
v=np.array([[-30,-30,0],[30,-30,0],[30,30,0],[-30,30,0.]]); S.mesh('g',v,np.array([[0,1,2,3]]),S.mat('s',S.m_plain((.85,.88,.92),.6)))
h=np.linspace(-1,1,256)[:,None,None]; sky=np.where(h>0,np.array([.35,.5,.8])*(1-.6*h)+np.array([.5,.3,.15])*np.exp(-h*7),np.array([.5,.5,.55]))*np.ones((1,512,1)); S.world(sc,sky,.9); S.sun(sc,(-.6,-.55,.45),(1,.72,.45),3.5)
views={'side':((0.0,-5.2,1.25),(-.3,0,.98),46),'q':((3.6,-2.6,1.5),(0.1,0,1.02),50),'face':((3.3,-1.5,1.75),(0.98,0,1.50),85)}
for i,(n,ph,a,sit) in enumerate([('side',.12,1,0),('q',.35,1,0),('face',0,0,0),('face',.6,1,0)]):
    X,_=fox.gait(ph,a,sit=sit); F.pose(X,np.eye(4)); e,g,l=views[n]; S.camera(sc,e,g,l,4 if n=='face' else 11); (i==3 and S.camera(sc,(4.2,.25,1.5),(1,0,1.35),85,4)); fn=f'/tmp/claude-0/s/086959425754/scratchpad/f{i}.exr'; print(n,S.render(sc,fn),flush=True)
ims=[look.tone(look.load(f'/tmp/claude-0/s/086959425754/scratchpad/f{i}.exr')[0],1.1) for i in range(4)]; Image.fromarray((np.vstack([np.hstack(ims[:2]),np.hstack(ims[2:])])*255).astype('u1')).save('/tmp/claude-0/s/086959425754/scratchpad/fox.png')
