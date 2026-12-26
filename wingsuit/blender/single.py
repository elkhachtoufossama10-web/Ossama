# python single.py wingsuit_dir out.html : the whole game in one HTML file
import sys, re, base64, os
D, out = sys.argv[1:]; h = open(D+'/index.html').read(); g = open(D+'/game.js').read(); a = open(D+'/audio.js').read()
names = re.findall(r'^export (?:const|function) (\w+)', a, re.M); a = 'const snd = (() => {\n' + re.sub(r'^export ', '', a, flags=re.M) + '\nreturn { ' + ', '.join(names) + ' };\n})();\n'
imp = "import * as snd from './audio.js';\n"; assert imp in g; g = g.replace(imp, a); tag = '<script type="module" src="game.js"></script>'; assert tag in h
F = [f for f in sorted(os.listdir(D+'/assets')) if f.endswith(('.png', '.jpg', '.json'))]; T = sum(os.path.getsize(f'{D}/assets/{f}') for f in F); n = 0; parts = []
for f in F: b = open(f'{D}/assets/{f}', 'rb').read(); n += len(b); parts.append(f'<script type="text/plain" id="a-{f}">{base64.b64encode(b).decode()}</script><script>document.getElementById("go").textContent="Loading {n*95//T}%"</script>')
assert '</script' not in g; open(out, 'w').write(h.replace(tag, '\n'.join(parts) + '\n<script type="module">\n' + g + '</script>'))
