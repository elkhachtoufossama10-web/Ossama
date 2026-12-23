// Usage: node render.mjs [--w 1920] [--fps 30] [--jobs 3] [--still 12.5,30] [--from 0 --to 132] [--out dir]
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { spawn } from 'node:child_process'; import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i < 0 ? d : process.argv[i + 1]; };
const root = import.meta.dirname, W = +arg('w', 1920), H = Math.round(W * 9 / 16), FPS = +arg('fps', 30), JOBS = +arg('jobs', 3), OUT = path.resolve(arg('out', path.join(root, 'build'))), CHUNK = 60;
fs.mkdirSync(OUT, { recursive: true }); const sinks = {};
const srv = http.createServer(async (q, r) => {
  if (q.method === 'POST') { const b = []; for await (const c of q) b.push(c); const s = sinks[q.url.slice(1)]; if (!s.write(Buffer.concat(b))) await new Promise(k => s.once('drain', k)); return r.end(); }
  const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(root) || !fs.existsSync(f)) { r.statusCode = 404; return r.end(); }
  r.setHeader('content-type', { '.html': 'text/html', '.js': 'text/javascript' }[path.extname(f)] || 'application/octet-stream'); r.end(fs.readFileSync(f));
}).listen(0); await new Promise(r => srv.once('listening', r)); const base = `http://localhost:${srv.address().port}`;
const open = async () => { const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: W, height: H } }); p.setDefaultTimeout(0); p.on('console', m => ['error', 'warning'].includes(m.type()) && !/GPU stall|swiftshader/i.test(m.text()) && console.log(m.text().slice(0, 1500))); p.on('pageerror', e => console.log('PAGE', e.stack)); await p.goto(`${base}/src/index.html?w=${W}`); await p.waitForFunction('window.ready'); return { b, p }; };
const ff = (a) => { const x = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${W}x${H}`, '-r', String(FPS), '-i', '-', '-vf', 'vflip', ...a], { stdio: ['pipe', 'inherit', 'inherit'] }); x.done = new Promise((r, j) => x.on('close', c => c ? j(Error('ffmpeg ' + c)) : r())); return x; };
if (arg('still')) {
  const { b, p } = await open(); for (const t of arg('still').split(',')) { const x = ff(['-frames:v', '1', `${OUT}/still_${t}.png`]); sinks['s' + t] = x.stdin; const t0 = Date.now(); await p.evaluate(([t, u]) => window.grab(t, u), [+t, `${base}/s${t}`]); x.stdin.end(); await x.done; console.log(t, Date.now() - t0, 'ms'); } await b.close();
} else {
  const D = 132, n0 = Math.round(+arg('from', 0) * FPS), n1 = Math.round(+arg('to', D) * FPS), Q = []; for (let i = n0; i < n1; i += CHUNK) Q.push([i, Math.min(i + CHUNK, n1)]);
  const name = i => `${OUT}/c_${String(i).padStart(5, '0')}.mkv`; const list = Q.map(q => `file '${name(q[0])}'`).join('\n'); fs.writeFileSync(`${OUT}/list.txt`, list); let done = 0; const T0 = Date.now(), todo = Q.filter(q => !fs.existsSync(name(q[0])));
  await Promise.all(Array.from({ length: JOBS }, async (_, j) => { let pg = await open(), q; while ((q = todo.shift())) { const tmp = `${OUT}/tmp${j}.mkv`, x = ff(['-c:v', 'libx264', '-preset', 'veryfast', '-qp', '8', '-pix_fmt', 'yuv444p', tmp]); sinks['j' + j] = x.stdin; for (let i = q[0]; i < q[1]; i++) { await pg.p.evaluate(([t, u]) => window.grab(t, u), [i / FPS, `${base}/j${j}`]); done++; } x.stdin.end(); await x.done; fs.renameSync(tmp, name(q[0])); console.log(`${q[0]}-${q[1]} done, ${(done / (Date.now() - T0) * 1000).toFixed(2)} fps, ${todo.length} chunks left`); } await pg.b.close(); }));
}
srv.close();
