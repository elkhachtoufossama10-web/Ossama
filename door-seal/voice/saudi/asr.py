import sys,re,glob,subprocess,numpy as np
from faster_whisper import WhisperModel
from lines import L
norm=lambda s:re.sub('[أإآ]','ا',re.sub('[^ء-ي ]','',s)).replace('ة','ه').replace('ى','ي').replace(' ','')
def cer(a,b):
    d=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        p,d[0]=d[0],i
        for j,y in enumerate(b,1): p,d[j]=d[j],min(d[j]+1,d[j-1]+1,p+(x!=y))
    return d[-1]/max(1,len(a))
m=WhisperModel('large-v3-turbo',compute_type='int8',cpu_threads=4)
for f in sorted(sys.argv[1:]):
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout,'<f4')
    t=' '.join(s.text for s in m.transcribe(x,language='ar')[0]); k=f.split('/')[-1].split('_')[0]; print(f.split('/')[-1],'%.2f'%cer(norm(L[k]),norm(t)),t,flush=True)
