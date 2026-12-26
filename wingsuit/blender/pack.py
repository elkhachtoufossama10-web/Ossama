# python pack.py assets : all .glb models -> one models.json (base64), so every host serves them
import sys, json, base64, glob, os
json.dump({os.path.basename(f): base64.b64encode(open(f,'rb').read()).decode() for f in sorted(glob.glob(sys.argv[1]+'/*.glb'))}, open(sys.argv[1]+'/models.json','w'))
