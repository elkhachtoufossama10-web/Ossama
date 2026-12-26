// Every sound is made here with Web Audio: wind, river, birds placed in 3D around the flyer, music, effects.
let A, out, N = {}, on = true, mus;
const rnd = (a, b) => a + Math.random() * (b - a);
export function start() {
  if (A) { A.resume(); return; }
  A = new (window.AudioContext || window.webkitAudioContext)(); out = A.createGain(); const lim = A.createDynamicsCompressor(); out.gain.value = .9; out.connect(lim); lim.connect(A.destination);
  const buf = A.createBuffer(2, A.sampleRate * 4, A.sampleRate); for (let c = 0; c < 2; c++) { const d = buf.getChannelData(c); let b = 0; for (let i = 0; i < d.length; i++) { const w = Math.random() * 2 - 1; b = .97 * b + .03 * w; d[i] = w * .35 + b * 2.4; } const f = 4000; for (let i = 0; i < f; i++) d[i] = d[i] * i / f + d[d.length - f + i] * (1 - i / f); }
  N.buf = buf;
  const loop = (type, f, q, g, r = 1) => { const s = A.createBufferSource(), b = A.createBiquadFilter(), v = A.createGain(); s.buffer = buf; s.loop = true; s.loopEnd = 3.9; s.playbackRate.value = r; b.type = type; b.frequency.value = f; b.Q.value = q; v.gain.value = g; s.connect(b); b.connect(v); v.connect(out); s.start(0, Math.random() * 3); return { b, v }; };
  N.low = loop('lowpass', 300, .4, 0); N.wind = loop('bandpass', 700, .7, 0, .9); N.his = loop('highpass', 3500, .3, 0); N.flap = loop('bandpass', 160, 1.4, 0, 1.3); N.river = loop('bandpass', 900, .35, 0, .8);
  const l = A.createOscillator(), lg = A.createGain(); l.type = 'triangle'; l.frequency.value = 13; lg.gain.value = 0; l.connect(lg); lg.connect(N.flap.v.gain); l.start(); N.fl = lg;
  // short outdoor echo off the cliffs
  const ir = A.createBuffer(2, A.sampleRate * 2.4, A.sampleRate); for (let c = 0; c < 2; c++) { const d = ir.getChannelData(c); for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * Math.exp(-i / A.sampleRate * 2.6) * (i % 9000 < 500 ? 1 : .35); }
  N.rev = A.createConvolver(); N.rev.buffer = ir; const rg = A.createGain(); rg.gain.value = .5; N.rev.connect(rg); rg.connect(out);
  mus = A.createGain(); mus.gain.value = .16; mus.connect(out); mus.connect(N.rev); music(0); setTimeout(bird, 600); setTimeout(eagle, 5000);
}
function tone(f0, f1, t, d, g, dest, type = 'sine') { const o = A.createOscillator(), v = A.createGain(); o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + d); v.gain.setValueAtTime(0, t); v.gain.linearRampToValueAtTime(g, t + d * .15); v.gain.exponentialRampToValueAtTime(.0001, t + d); o.connect(v); v.connect(dest); o.start(t); o.stop(t + d + .02); return o; }
function place(x, y, z) { const p = A.createPanner(); p.panningModel = 'HRTF'; p.distanceModel = 'inverse'; p.refDistance = 8; p.positionX.value = x; p.positionY.value = y; p.positionZ.value = z; p.connect(out); p.connect(N.rev); return p; }
export const near = { ground: 0, birds: 1 };
// songbirds: a phrase of quick whistles, each bird from its own direction and passing by
function bird() {
  if (A.state === 'running' && on) {
    const a = rnd(0, 6.28), d = rnd(7, 22), p = place(Math.cos(a) * d, rnd(-3, 7), Math.sin(a) * d), t = A.currentTime + .05, g = .16 * near.birds, k = Math.random(), n = 3 + Math.random() * 7 | 0, f = rnd(2300, 4600); p.positionX.linearRampToValueAtTime(Math.cos(a + 1) * d, t + 2); let q = t;
    for (let i = 0; i < n; i++) {
      if (k < .4) { tone(f * rnd(.95, 1.25), f * rnd(.75, 1.45), q, rnd(.05, .11), g, p); q += rnd(.09, .17); }
      else if (k < .7) { const o = tone(f, f * .82, q, .22, g, p), m = A.createOscillator(), mg = A.createGain(); m.frequency.value = 38; mg.gain.value = f * .09; m.connect(mg); mg.connect(o.frequency); m.start(q); m.stop(q + .24); q += .3; }
      else { tone(f * .8, f * 1.3, q, .06, g, p); tone(f * 1.3, f * .9, q + .06, .10, g, p); q += .24; }
    }
  }
  setTimeout(bird, rnd(350, 2300));
}
function eagle() { if (A.state === 'running' && on) { const a = rnd(0, 6.28), p = place(Math.cos(a) * 30, 14, Math.sin(a) * 30), t = A.currentTime + .05; for (let i = 0; i < 3; i++) { const o = tone(2900 - i * 120, 1750, t + i * .42, .38, .22, p, 'sawtooth'); } } setTimeout(eagle, rnd(9000, 22000)); }
const CH = [[45, 57, 60, 64, 71], [41, 53, 60, 64, 69], [48, 55, 60, 64, 67], [43, 55, 59, 62, 69]], hz = m => 440 * 2 ** ((m - 69) / 12);
function music(i) {
  if (A.state === 'running') { const t = A.currentTime + .05, c = CH[i % 4]; i++; for (const m of c) for (const e of [-3, 3]) { const o = A.createOscillator(), v = A.createGain(), f = A.createBiquadFilter(); o.type = 'sawtooth'; o.frequency.value = hz(m); o.detune.value = e; f.type = 'lowpass'; f.frequency.setValueAtTime(260, t); f.frequency.linearRampToValueAtTime(900, t + 3); f.frequency.linearRampToValueAtTime(300, t + 6.4); v.gain.setValueAtTime(0, t); v.gain.linearRampToValueAtTime(.05, t + 1.6); v.gain.linearRampToValueAtTime(0, t + 6.9); o.connect(f); f.connect(v); v.connect(mus); o.start(t); o.stop(t + 7); } for (let k = 0; k < 8; k++) tone(hz(c[1 + (k * 3) % 4] + 12), hz(c[1 + (k * 3) % 4] + 12) * .999, t + k * .75, 1.1, .10, mus, 'triangle'); }
  setTimeout(() => music(i), 6000);
}
export function update(speed, alt, river, flying, chute) {
  if (!A) return; const t = A.currentTime, s = (p, v) => p.setTargetAtTime(v, t, .12), k = Math.min(1, speed / 75), f = flying ? 1 : .12;
  s(N.wind.v.gain, .75 * k * k * f + .012); s(N.wind.b.frequency, 380 + 1500 * k); s(N.low.v.gain, .55 * k * k * f + .02); s(N.his.v.gain, .16 * k ** 3 * f); const w = Math.max(0, 1 - alt / 260); s(N.river.v.gain, .34 * river * river + .01); near.birds = .35 + .65 * w; s(N.flap.v.gain, (flying && !chute ? .5 * k * k : 0) + (chute ? .06 : 0)); s(N.fl.gain, flying ? .3 * k * k : 0);
}
const noise = (f, q, d, g, f1) => { const s = A.createBufferSource(), b = A.createBiquadFilter(), v = A.createGain(), t = A.currentTime; s.buffer = N.buf; b.type = 'bandpass'; b.Q.value = q; b.frequency.setValueAtTime(f, t); b.frequency.exponentialRampToValueAtTime(f1 || f, t + d); v.gain.setValueAtTime(0, t); v.gain.linearRampToValueAtTime(g, t + d * .18); v.gain.exponentialRampToValueAtTime(.001, t + d); s.connect(b); b.connect(v); v.connect(out); s.start(t, Math.random() * 2, d); };
export const fx = { ring(n) { if (!A) return; const t = A.currentTime; [0, 4, 7, 12].forEach((k, i) => tone(hz(72 + k + Math.min(n, 9)), hz(72 + k + Math.min(n, 9)), t + i * .05, .7, .13, mus.context ? out : out)); noise(600, .8, .5, .5, 2600); }, open() { if (A) { noise(300, .6, .9, 1.6, 1400); setTimeout(() => noise(120, .8, .35, 2.4, 70), 420); } }, crash() { if (A) { noise(140, .5, .6, 3, 50); tone(110, 34, A.currentTime, .4, .8, out); } }, splash() { if (A) noise(1400, .4, 1.1, 1.6, 500); }, close() { if (A) noise(500, .9, .3, .5, 1500); }, land() { if (A) { noise(200, .6, .3, 1.2, 90); [0, 4, 7, 12, 16].forEach((k, i) => tone(hz(67 + k), hz(67 + k), A.currentTime + .2 + i * .11, 1, .16, out)); } } };
export function toggle() { on = !on; if (A) out.gain.setTargetAtTime(on ? .9 : 0, A.currentTime, .05); return on; }
export function pause(p) { if (A) p ? A.suspend() : A.resume(); }
