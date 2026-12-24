import sys,torch,torchaudio
from transformers import AutoFeatureExtractor as F,AutoModelForAudioClassification as M
n='badrex/mms-300m-arabic-dialect-identifier'; f=F.from_pretrained(n); m=M.from_pretrained(n).eval(); torch.set_num_threads(2)
for p in sys.argv[1:]:
    w,s=torchaudio.load(p); w=torchaudio.functional.resample(w.mean(0),s,16000)
    with torch.no_grad(): q=m(**f(w.numpy(),sampling_rate=16000,return_tensors='pt')).logits.softmax(-1)[0]
    print(p.split('/')[-1],' '.join(f'{m.config.id2label[i]}={q[i]:.2f}' for i in q.argsort(descending=True)[:3].tolist()),flush=True)
