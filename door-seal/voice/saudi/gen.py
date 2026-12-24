import sys,os,torch,torchaudio,time,json
from lines import L; from chatterbox.mtl_tts import ChatterboxMultilingualTTS as C
out,ref,seeds,keys=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4:] or list(L)
torch.set_num_threads(4); os.makedirs(out,exist_ok=True); m=C.from_local('ck','cpu')
if ref!='-': m.prepare_conditionals(ref,exaggeration=.55)
for sd in map(int,seeds.split(',')):
    for k in keys:
        p=f'{out}/{k}_{sd}.wav'
        if os.path.exists(p): continue
        t=time.time(); torch.manual_seed(sd*100+list(L).index(k)); w=m.generate(L[k],language_id='ar',exaggeration=.55,cfg_weight=.5,temperature=.75)
        torchaudio.save(p,w,m.sr); print(k,sd,round(w.shape[1]/m.sr,2),'s took',round(time.time()-t),flush=True)
