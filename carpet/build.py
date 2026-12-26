# python3 build.py esbuild three_dir assets out.html : one self-contained page
import base64, json, os, subprocess, sys
es,three,a,out=sys.argv[1:5]; here=os.path.dirname(os.path.abspath(__file__)); m={'png':'image/png','jpg':'image/jpeg','webp':'image/webp','json':'application/json','bin':'application/octet-stream'}
js=subprocess.run([es,here+'/game.js','--bundle','--format=esm','--minify','--target=safari15',f'--alias:three={three}/build/three.module.js'],capture_output=True,text=True,check=True).stdout.replace('</script','<\\/script')
D={f:f"data:{m[f.split('.')[-1]]};base64,"+base64.b64encode(open(a+'/'+f,'rb').read()).decode() for f in sorted(os.listdir(a))}
s=open(here+'/index.html').read().replace('<script type="module" src="game.js"></script>','<script>window.ASSETS='+json.dumps(D)+'</script>\n<script type="module">'+js.replace('\\','\\')+'</script>'); open(out,'w').write(s); print(len(s)>>10,'KB')
