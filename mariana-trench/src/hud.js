// Typography + diagram layer, drawn in 2D and composited by the grade pass.
import { clamp, lerp, ss, fbm, noise } from './lib.js';
export const DEPTH = [[0, 0], [2.5, 1], [10.5, 14], [14, 17], [24, 24], [25.5, 70], [28, 220], [33, 430], [40, 1000], [42.5, 1320], [54, 1600], [57.2, 3600], [60, 3870], [66.5, 3900], [69.5, 5300], [77, 6000], [90, 6200], [93.5, 6950], [102, 8020], [104.6, 10300], [107.9, 10935], [140, 10935]];
export function depthAt(t) { // monotone cubic
  const K = DEPTH, n = K.length; if (t <= 0) return 0; let i = 0; while (i < n - 2 && t > K[i + 1][0]) i++;
  const s = j => (K[j + 1][1] - K[j][1]) / (K[j + 1][0] - K[j][0]), m = j => { if (j <= 0 || j >= n - 1) return 0; const a = s(j - 1), b = s(j); return a * b <= 0 ? 0 : 2 * a * b / (a + b); };
  const h = K[i + 1][0] - K[i][0], u = clamp((t - K[i][0]) / h), u2 = u * u, u3 = u2 * u;
  return (2 * u3 - 3 * u2 + 1) * K[i][1] + (u3 - 2 * u2 + u) * h * m(i) + (3 * u2 - 2 * u3) * K[i + 1][1] + (u3 - u2) * h * m(i + 1);
}
const fmt = n => Math.round(n).toString().replace(/\B(?=(\d{3})+$)/g, ',');
const SANS = '"Inter Display"', MONO = '"JetBrains Mono"';
const CAP = [ // [start, end, headline, detail]
  [12.2, 17.6, 'Sunlight zone', 'Down to 200 m. Enough light for photosynthesis,\nand most of the life we know.'],
  [18.4, 23.8, 'The edge of the reef', 'Beyond the drop-off, the seabed falls away\ntoward the deepest place on Earth.'],
  [26.0, 31.4, 'Twilight zone', 'At 200 m, about 1% of the sunlight is left.\nAnimals begin to make their own.'],
  [33.2, 39.4, 'Sperm whale', 'It dives past 1,000 m on a single breath,\nhunting squid by sound.'],
  [41.4, 46.6, 'Midnight zone', 'No sunlight has ever reached this water.\nEvery light here is alive.'],
  [48.2, 54.4, 'Anglerfish', 'The lure glows because of bacteria living inside it.\nIts prey sees the light, and not the teeth.'],
  [57.0, 66.6, 'Black smokers', 'Vents near the trench release water hotter than 300 °C.\nThe pressure is so high that it cannot boil.'],
  [69.0, 76.4, 'Dumbo octopus', 'Among the deepest-living octopuses known. It flies on two\near-like fins over a plain of mud and metal nodules.'],
  [92.0, 95.6, 'Hadal zone', 'Below 6,000 m, only the trenches remain.'],
  [96.2, 102.4, 'Mariana snailfish', 'It hunts at 8,000 m, close to the limit for any fish.\nNo scales, soft bones, and no rivals.'],
  [106.4, 111.4, 'Challenger Deep', 'More than a tonne presses on every square centimetre.\nPeople first came here in 1960, in the Trieste.'],
  [112.2, 118.6, 'Even here, life', 'Amphipods, sea cucumbers and giant single-celled\nxenophyophores live on what sinks from above.'],
];
let c; const rgba = (r, g, b, a) => `rgba(${r},${g},${b},${a})`, ink = a => rgba(236, 246, 250, a);
function text(s, x, y, font, a, { align = 'left', track = 0, col = ink } = {}) { if (a <= .003) return; c.font = font; c.textAlign = align; c.letterSpacing = track + 'px'; c.fillStyle = col(a); c.fillText(s, x, y); c.letterSpacing = '0px'; }
/** Line that rises out of a mask. */
function rise(s, x, y, size, weight, k, out, o = {}) { if (k <= 0 || out >= 1) return; const e = 1 - Math.pow(1 - k, 4), h = size * 1.25; c.save(); c.beginPath(); c.rect(0, y - size * 1.02, 1920, h * 1.04); c.clip(); text(s, x, y + (1 - e) * h, `${weight} ${size}px ${SANS}`, (1 - out) * (o.a ?? 1), o); c.restore(); }
const inout = (t, a, b, i = .8, o = .7) => ss(a, a + i, t) * (1 - ss(b - o, b, t));

function caption(t) {
  for (const [a, b, h, d] of CAP) { if (t < a || t > b) continue; const out = ss(b - .6, b, t), k = inout(t, a, b), g = c.createLinearGradient(0, 700, 0, 1080); g.addColorStop(0, rgba(0, 5, 12, 0)); g.addColorStop(1, rgba(0, 5, 12, .62 * k)); c.fillStyle = g; c.fillRect(0, 700, 1920, 380);
    rise(h, 110, 892, 72, 500, clamp((t - a) / 1.1), out, { track: -1.2 }); d.split('\n').forEach((l, i) => rise(l, 112, 948 + i * 42, 30, 400, clamp((t - a - .3 - i * .12) / 1.1), out, { a: .86 })); }
}
function gauge(t, A) {
  if (A <= 0) return; const d = depthAt(t), x = 1812, cy = 500, H = 330, v = Math.abs(depthAt(t + .05) - depthAt(t - .05)) * 10, ppm = lerp(6, .62, ss(20, 600, d)), step = [5, 10, 50, 100, 200, 500].find(s => s * ppm >= 26) || 500;
  c.lineWidth = 2; const rush = clamp(1 - (v * ppm - 500) / 900, .25, 1);
  for (let k = Math.ceil((d - H / ppm) / step); k * step <= d + H / ppm; k++) { const m = k * step; if (m < 0 || m > 10935) continue; const y = cy + (m - d) * ppm, f = Math.pow(1 - Math.abs(y - cy) / H, .8) * A, big = k % 5 === 0; c.strokeStyle = ink(f * (big ? .85 : .38) * rush); c.beginPath(); c.moveTo(x, y); c.lineTo(x + (big ? 34 : 18), y); c.stroke(); if (big && (y < cy ? cy - y > 52 : y - cy > 88)) text(fmt(m), x - 14, y + 6, `500 18px ${MONO}`, f * .6 * rush, { align: 'right' }); }
  for (const [m, y0] of [[0, 0], [10935, 1]]) { const y = cy + (m - d) * ppm; if (Math.abs(y - cy) < H) { c.strokeStyle = ink(A * .5); c.beginPath(); c.moveTo(x - 6, y); c.lineTo(x + 60, y); c.stroke(); } }
  c.fillStyle = rgba(255, 146, 60, A); c.beginPath(); c.moveTo(x - 4, cy); c.lineTo(x - 18, cy - 8); c.lineTo(x - 18, cy + 8); c.fill(); c.fillRect(x, cy - 1.5, 46, 3);
  c.shadowColor = rgba(0, 10, 20, .55); c.shadowBlur = 18; text(fmt(d) + ' m', x - 32, cy + 19, `500 56px ${SANS}`, A, { align: 'right', track: -.5 });
  const bar = 1 + .1005 * d * (1 + 2.3e-6 * d), T = d < 200 ? lerp(28.5, 21, ss(30, 200, d)) : d < 1000 ? lerp(21, 4.6, 1 - Math.pow(1 - (d - 200) / 800, 1.9)) : d < 4500 ? lerp(4.6, 1.5, 1 - Math.pow(1 - (d - 1000) / 3500, 2.4)) : lerp(1.5, 2.5, (d - 4500) / 6435);
  text(`${fmt(bar)} bar   ${T.toFixed(1)} °C`, x - 32, cy + 58, `500 21px ${MONO}`, A * .8, { align: 'right' }); c.shadowBlur = 0;
}

/* ---------- subduction + Everest ---------- */
const Y0 = 150, PX = .0655, dy = m => Y0 + m * PX;
const floorD = x => { const P = [[-40, 3700], [150, 3500], [235, 2300], [300, 350], [325, -250], [352, 300], [430, 2700], [560, 3300], [680, 4300], [790, 6300], [880, 8900], [948, 10800], [968, 10935], [990, 10780], [1060, 8900], [1150, 7100], [1270, 5950], [1400, 5650], [1600, 5850], [1960, 5950]]; let i = 0; while (i < P.length - 2 && x > P[i + 1][0]) i++; const u = clamp((x - P[i][0]) / (P[i + 1][0] - P[i][0])), e = lerp(u, u * u * (3 - 2 * u), .45), near = Math.min(1, Math.abs(x - 968) / 60); return lerp(P[i][1], P[i + 1][1], e) + ((fbm(x * .035, 2) - .47) * 620 + (noise(x * .2, 5) - .5) * 130) * near; };
let prof; const profile = () => prof ||= Array.from({ length: 641 }, (_, i) => [i * 3, dy(floorD(i * 3))]);
const slabTop = x => x >= 968 ? dy(floorD(x)) : dy(10935) + Math.pow((968 - x) / 100, 1.32) * 60; // dives under the Mariana plate
function diagram(t, A) {
  const p = profile(), draw = ss(.2, 2.6, t), ev = ss(7.2, 9.4, t), x1 = 1920 * draw, pl = 1 - .62 * ss(6.8, 8, t); c.globalAlpha = A;
  c.save(); c.beginPath(); c.rect(0, 0, x1, 1080); c.clip();
  let g = c.createLinearGradient(0, Y0, 0, dy(10935)); g.addColorStop(0, 'rgba(46,170,206,.95)'); g.addColorStop(.05, 'rgba(20,112,164,.92)'); g.addColorStop(.2, 'rgba(8,52,96,.9)'); g.addColorStop(.55, 'rgba(4,22,46,.9)'); g.addColorStop(1, 'rgba(2,8,20,.92)');
  c.fillStyle = g; c.beginPath(); c.moveTo(0, Y0); for (let x = 0; x <= 1920; x += 12) c.lineTo(x, Y0 + Math.sin(x * .03 + t * 2) * 2); for (let i = p.length - 1; i >= 0; i--) c.lineTo(...p[i]); c.fill();
  // overriding plate
  g = c.createLinearGradient(0, 250, 0, 1080); g.addColorStop(0, '#7c6a55'); g.addColorStop(.35, '#4a3d34'); g.addColorStop(1, '#1b1516'); c.save(); c.globalAlpha = A * pl; c.fillStyle = g; c.beginPath(); c.moveTo(0, 1080); for (const [x, y] of p) if (x <= 968) c.lineTo(x, y); for (let x = 966; x >= 300; x -= 6) { const y = slabTop(x); c.lineTo(x, Math.min(y, 1090)); if (y > 1085) break; } c.closePath(); c.fill(); c.clip();
  c.lineWidth = 1.5; for (let k = 1; k < 15; k++) { c.strokeStyle = rgba(255, 225, 190, .11 + .05 * (k % 3 === 0)); c.beginPath(); for (let x = 0; x <= 968; x += 8) { const y = dy(floorD(x)) * Math.pow(.93, k) + 1080 * (1 - Math.pow(.93, k)) + (fbm(x * .012, k * 3) - .47) * 26; x ? c.lineTo(x, y) : c.moveTo(x, y); } c.stroke(); }
  // magma feeding the island arc
  for (let i = 0; i < 26; i++) { const u = (i / 26 + t * .12) % 1, y = lerp(1060, dy(500), u), x = lerp(500, 327, Math.pow(u, .7)) + Math.sin(u * 14 + i) * 9, r = 11 * (1 - u * .6), q = c.createRadialGradient(x, y, 0, x, y, r * 2.4); q.addColorStop(0, rgba(255, 170, 70, .75 * Math.sin(u * 3.14))); q.addColorStop(1, 'rgba(255,70,10,0)'); c.fillStyle = q; c.fillRect(x - 30, y - 30, 60, 60); } c.restore();
  // Pacific plate: parallel strata sliding along the slab
  c.save(); c.globalAlpha = A * pl; const path = o => { const q = []; for (let x = 1930; x > 420; x -= 6) { const y = slabTop(x), s = (slabTop(x + 72) - slabTop(x - 72)) / 144, l = Math.hypot(1, s); q.push([x - s / l * o, y + o / l]); if (y > 1250) break; } return q; };
  const tr = q => { c.beginPath(); q.forEach((v, i) => i ? c.lineTo(...v) : c.moveTo(...v)); };
  const T = 118, a = path(0), b = path(T); tr(a); [...b].reverse().forEach(v => c.lineTo(...v)); c.closePath(); g = c.createLinearGradient(0, 480, 0, 1080); g.addColorStop(0, '#5d7483'); g.addColorStop(.6, '#2c3c4a'); g.addColorStop(1, '#241d22'); c.fillStyle = g; c.fill();
  c.lineWidth = 2; for (let k = 1; k < 7; k++) { tr(path(k * T / 7)); c.setLineDash([46 + k * 13, 16 + k * 3]); c.lineDashOffset = -t * 34 + k * 37; c.strokeStyle = rgba(200, 228, 240, .34 - k * .03); c.stroke(); } c.setLineDash([]);
  tr(b); g = c.createLinearGradient(0, 600, 0, 1080); c.lineTo(420, 1300); c.lineTo(1930, 1300); c.closePath(); g.addColorStop(0, '#2a1c1c'); g.addColorStop(1, '#4a1f16'); c.fillStyle = g; c.fill();
  // quakes along the contact
  for (let i = 0; i < 9; i++) { const f = (t * .8 + i * .37) % 1.6, x = 940 - ((i * 73) % 300), y = slabTop(x); if (f < 1 && y < 1070) { c.strokeStyle = rgba(255, 190, 90, (1 - f) * .9); c.lineWidth = 2.5; c.beginPath(); c.arc(x, y, 3 + f * 22, 0, 7); c.stroke(); } } c.restore();
  c.strokeStyle = rgba(255, 240, 215, .8); c.lineWidth = 2.5; c.beginPath(); p.forEach((v, i) => i ? c.lineTo(...v) : c.moveTo(...v)); c.stroke(); c.strokeStyle = 'rgba(190,240,255,.9)'; c.lineWidth = 2; c.beginPath(); for (let x = 0; x <= 1920; x += 12) c.lineTo(x, Y0 + Math.sin(x * .03 + t * 2) * 2); c.stroke(); c.restore();
  const l1 = inout(t, 2.0, 7.4), f = `500 28px ${SANS}`;
  text('Mariana plate', 548, 560, f, l1 * A, { align: 'center' }); text('Pacific plate', 1590, 604, f, l1 * A, { align: 'center' }); if (l1 > 0) { c.strokeStyle = ink(l1); c.lineWidth = 3; const o = (t * 26) % 26; c.beginPath(); c.moveTo(1500 - o, 640); c.lineTo(1420 - o, 640); c.moveTo(1436 - o, 630); c.lineTo(1420 - o, 640); c.lineTo(1436 - o, 650); c.stroke(); }
  text('Mariana Islands', 326, 116, `500 22px ${SANS}`, l1 * A * .9, { align: 'center' });
  // Everest, same vertical scale, base on the trench floor
  if (ev > 0) { const base = dy(10935), top = dy(10935 - 8849), M = []; for (let i = 0; i <= 160; i++) { const u = i / 160 * 2 - 1, a = 1 - Math.abs(u), h = Math.pow(a, 1.12) + (fbm(u * 5 + 20, 1, 0, 5) - .47) * .30 * a * (1 - a) * 2.2 + .07 * Math.max(0, 1 - Math.abs(u + .3) * 7) + .09 * Math.max(0, 1 - Math.abs(u - .36) * 6); M.push([968 + u * 430, base - clamp(h) * (base - top)]); }
    const off = (1 - ev) * 640; c.save(); c.beginPath(); c.rect(0, 0, 1920, base + 2); c.clip(); c.translate(0, off); g = c.createLinearGradient(0, top, 0, base); g.addColorStop(0, 'rgba(250,253,255,.97)'); g.addColorStop(.26, 'rgba(205,222,232,.95)'); g.addColorStop(.42, 'rgba(118,132,142,.94)'); g.addColorStop(1, 'rgba(48,56,64,.93)'); c.fillStyle = g; c.beginPath(); M.forEach((v, i) => i ? c.lineTo(...v) : c.moveTo(...v)); c.closePath(); c.fill(); c.clip();
    for (let i = 0; i < 46; i++) { const u = noise(i * 3.7, 2) * 2 - 1, x = 968 + u * 470, s = noise(i * 1.3, 9); c.fillStyle = `rgba(14,24,34,${.10 + s * .13})`; c.beginPath(); let X = 968 + u * 60, Y = top + 6 + s * 110; c.moveTo(X, Y); for (let k = 0; k < 9; k++) { X = lerp(X, x, .3) + (noise(i, k * 2.3) - .5) * 44; Y += 66; c.lineTo(X, Y); } c.lineTo(X + 50 + s * 60, Y); for (let k = 7; k >= 0; k--) { Y -= 66; c.lineTo(lerp(X, 968 + u * 60, 1 - k / 8) + 12 + 24 * noise(i + 50, k * 1.9), Y); } c.fill(); } c.restore();
    const e2 = ss(9.2, 10, t); c.strokeStyle = rgba(255, 146, 60, e2); c.lineWidth = 3; c.beginPath(); c.moveTo(968, Y0 + 5); c.lineTo(968, lerp(Y0 + 5, top - 6, e2)); c.moveTo(954, Y0 + 5); c.lineTo(982, Y0 + 5); if (e2 >= 1) { c.moveTo(954, top - 6); c.lineTo(982, top - 6); } c.stroke();
    text('2,086 m of water', 1000, (Y0 + top) / 2 + 12, `500 38px ${SANS}`, e2 * A); text('Mount Everest, 8,849 m', 968, base - 60, `500 30px ${SANS}`, ss(8.6, 9.4, t) * A, { align: 'center' }); }
  const k = inout(t, 2.6, 7.2); g = c.createLinearGradient(0, 860, 0, 1080); g.addColorStop(0, 'rgba(0,5,12,0)'); g.addColorStop(.5, 'rgba(0,5,12,.72)'); g.addColorStop(1, 'rgba(0,5,12,.86)'); c.fillStyle = g; c.fillRect(0, 860, 1920, 220);
  c.globalAlpha = A; for (const [s, a, b] of [['One plate dives beneath another, and the seabed folds into a trench.', 2.4, 7.2], ['Stand Everest on the bottom and the summit is still far underwater.', 8.2, 13.6]]) if (t > a && t < b) rise(s, 960, 1012, 46, 500, clamp((t - a) / 1.1), ss(b - .6, b, t), { align: 'center', track: -.6 });
  c.globalAlpha = 1;
}
/* ---------- closing column ---------- */
const STOPS = [[17, 'Coral reef'], [1000, 'Sperm whale'], [1600, 'Anglerfish'], [3900, 'Black smokers'], [6000, 'Dumbo octopus'], [8000, 'Mariana snailfish'], [10935, 'Challenger Deep']];
function column(t, A) {
  const x = 420, y = m => 110 + m / 10935 * 850, k = ss(.4, 5.6, t), top = lerp(10935, 0, k), g = c.createLinearGradient(0, y(0), 0, y(10935)); g.addColorStop(0, '#9af0ff'); g.addColorStop(.03, '#4ed0ef'); g.addColorStop(.12, '#1f7fc0'); g.addColorStop(.4, '#1c4a80'); g.addColorStop(1, '#23344f');
  c.globalAlpha = A; c.strokeStyle = g; c.lineWidth = 6; c.lineCap = 'round'; c.beginPath(); c.moveTo(x, y(10935)); c.lineTo(x, y(top)); c.stroke(); c.lineCap = 'butt';
  c.fillStyle = 'rgb(255,146,60)'; c.beginPath(); c.arc(x, y(top), 9, 0, 7); c.fill(); if (k > .001 && k < .999) text(fmt(top) + ' m', x - 28, y(top) + 8, `500 24px ${MONO}`, 1, { align: 'right' });
  for (const [m, n] of STOPS) { const a = ss(m + 40, m - 380, top) * 1 || (top <= m ? .001 : 0), q = m > 10900 ? ss(.2, .8, t) : ss(0, 420, m - top + (m < 100 ? 430 * ss(5.3, 5.8, t) : 0)); if (q <= 0) continue; const yy = y(m); c.strokeStyle = ink(.7 * q); c.lineWidth = 2; c.beginPath(); c.moveTo(x + 10, yy); c.lineTo(x + 10 + 34 * q, yy); c.stroke(); text(n, x + 60, yy + 9, `500 28px ${SANS}`, q); text(fmt(m) + ' m', x + 340, yy + 8, `500 22px ${MONO}`, q * .7); }
  if (t > 6.2) { rise('The deepest place on Earth', 960, 500, 66, 500, clamp((t - 6.2) / 1.2), 0, { track: -1.4 }); rise('is not empty.', 960, 580, 66, 500, clamp((t - 6.7) / 1.2), 0, { track: -1.4 }); }
  c.globalAlpha = 1;
}
export function drawHUD(ctx, t) {
  c = ctx; c.clearRect(0, 0, 1920, 1080); c.textBaseline = 'alphabetic';
  const fadeEnd = 1 - ss(130.4, 131.7, t);
  if (t > 1.6 && t < 8.6) { const out = ss(7.7, 8.5, t); c.shadowColor = `rgba(0,30,60,${.55 * (1 - out)})`; c.shadowBlur = 40; rise('Mariana Trench', 106, 560, 150, 500, clamp((t - 1.8) / 1.5), out, { track: -4 }); rise('A descent from sunlight to 10,935 metres', 114, 632, 38, 400, clamp((t - 2.5) / 1.4), out, { a: .95 }); c.shadowBlur = 0; }
  gauge(t, ss(8.8, 10, t) * (1 - ss(76.6, 77.4, t)) + ss(90.4, 91.2, t) * (1 - ss(118.6, 119.4, t))); caption(t);
  if (t > 77 && t < 91) diagram(t - 77, ss(77, 78, t) * (1 - ss(90, 91, t))); if (t > 119) column(t - 119.4, ss(119.2, 120.2, t) * fadeEnd);
  return 1;
}
