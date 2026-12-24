import subprocess,wave,numpy as np,sys
def rd(p):
    return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar','48000','-f','f32le','-'],capture_output=True).stdout,'<f4').copy()
out='../ds/voice';import os;os.makedirs(out,exist_ok=True)
for ad,L,ls,cuts in(('ad1_gap',9.25,['a1','a2','a3'],[0,2.5,6.0]),('ad2_noglue',7.8333,['b1','b2','b3'],[0,2.83,5.08])):
    v=[rd(f+'.t.wav') for f in ls]; d=[len(x)/48000 for x in v]
    k=max(1,(sum(d)+.5)/L); print(ad,[round(x,2) for x in d],'tempo %.3f'%k)
    if k>1:
        for i,f in enumerate(ls):
            subprocess.run(['ffmpeg','-y','-v','error','-i',f+'.t.wav','-af',f'atempo={k}',f+'.k.wav']);v[i]=rd(f+'.k.wav')
        d=[len(x)/48000 for x in v]
    # start near its cut, but never overlap and always finish before the end
    st=[0]*3; e=L-.12
    for i in(2,1,0): st[i]=min(cuts[i]+.1,e-d[i]); e=st[i]-.1
    for i in(1,2): st[i]=max(st[i],st[i-1]+d[i-1]+.08)
    print('  starts',[round(x,2) for x in st],'end %.2f'%(st[2]+d[2]))
    base=rd(f'../ds/out/{ad}.mp4'); n=len(base); y=np.zeros(n)
    for s,x in zip(st,v):
        a=max(0,int(s*48000)); x=x[:n-a]; y[a:a+len(x)]+=x/np.abs(x).max()*.8
    env=np.convolve(np.abs(y)>.01,np.ones(9600)/9600,'same')
    m=y+base*(1-.6*np.clip(env,0,1)); m=np.clip(m/max(1,np.abs(m).max()/.89),-1,1)
    with wave.open(ad+'.wav','wb') as h: h.setnchannels(1);h.setsampwidth(2);h.setframerate(48000);h.writeframes((m*32767).astype('<i2').tobytes())
    for s in('','_clean'):
        o=f'{out}/{ad}{s}_voice.mp4'
        subprocess.run(['ffmpeg','-y','-v','error','-i',f'../ds/out/{ad}{s}.mp4','-i',ad+'.wav','-map','0:v','-map','1:a','-c:v','copy','-af','loudnorm=I=-15:TP=-1.5','-ar','48000','-c:a','aac','-b:a','192k','-movflags','+faststart',o],check=True)
