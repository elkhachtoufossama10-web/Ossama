import sys; A=sys.argv[sys.argv.index('--')+1:]; exec(open('/home/user/Ossama/ortho/scene.py').read().split("if __name__")[0].replace("os.path.abspath(__file__)","'/home/user/Ossama/ortho/scene.py'"))
import timeline as TL; k,n,st=map(int,A[:3]); D=os.environ['OUT']; U=sorted(set(TL.SRC))
U=[i for i in U if i%st==0 and not os.path.exists(f'{D}/{i:04d}.png')][:n]      # next n missing frames, then exit (keeps memory bounded)
for i in U:
    p=f'{D}/{i:04d}.png'
    if os.path.exists(p): continue
    show(TL.S[i]); render(p+'.tmp.png'); os.replace(p+'.tmp.png',p)
print('LEFT',len(U))
