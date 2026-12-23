// The ten sets of the descent. Units are metres (creatures smaller than a metre are filmed in macro scale).
import { THREE, U, mat, raw, sculpt, terrain, grid, instanced, snow, glows, fin, merge, tube, xf, sdCap, smin, clamp, lerp, ss, spline, noise, fbm, ridge, rng, GL_NOISE } from './lib.js';
import * as C from './creatures.js';
const V = (a) => new THREE.Vector3(...a);

/* ---------- lighting state ---------- */
export const VOL = { shaft: 0, spot: 0, point: 0, dust: 1 };          // read by the volumetric pass
export const LOOK = { exposure: 1, focus: 10, dof: 0, bloom: 1, sat: 1 }; // read by the final grade
export const shadowCam = { cam: null };
const ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, .1, 200), persp = new THREE.PerspectiveCamera(60, 1, .4, 90);
export function env(o) {
  const s = (k, v) => U[k].value.set(...v), z = [0, 0, 0];
  s('uExt', o.ext); s('uFogUp', o.up); s('uFogMid', o.mid); s('uFogDn', o.dn); s('uAmbUp', o.ambUp || o.up); s('uAmbDn', o.ambDn || o.dn);
  U.uSunDir.value.set(...(o.sun || [.3, 1, .1])).normalize(); s('uSunC', o.sunC || z); U.uCaus.value = o.caus || 0;
  for (let i = 0; i < 4; i++) { U.uPL.value[i].set(0, 0, 0, 0); U.uPLc.value[i].set(0, 0, 0); }
  s('uSpC', z); U.uShMode.value = 0; shadowCam.cam = null; Object.assign(VOL, { shaft: 0, spot: 0, point: 0, dust: 1 }, o.vol || {}); Object.assign(LOOK, { exposure: 1, focus: 10, dof: 0, bloom: 1, sat: 1 }, o.look || {});
}
const point = (i, p, r, c) => { U.uPL.value[i].set(p.x, p.y, p.z, r); U.uPLc.value[i].set(...c); };
function spot(p, d, c, a = .95, b = .86, shadow = true) {
  U.uSpP.value.copy(p); U.uSpD.value.copy(d).normalize(); U.uSpC.value.set(...c); U.uSpCos.value.set(a, b);
  if (shadow) { persp.fov = 2 * Math.acos(b) * 180 / Math.PI + 4; persp.updateProjectionMatrix(); persp.position.copy(p); persp.up.set(0, 1, .01); persp.lookAt(p.clone().add(U.uSpD.value)); persp.updateMatrixWorld(); shadowCam.cam = persp; U.uShMode.value = 2; }
}
function sunShadow(c, size) { const d = U.uSunDir.value; ortho.left = ortho.bottom = -size; ortho.right = ortho.top = size; ortho.near = 1; ortho.far = 120; ortho.updateProjectionMatrix(); ortho.position.copy(c).addScaledVector(d, 60); ortho.up.set(0, 0, 1); ortho.lookAt(c); ortho.updateMatrixWorld(); shadowCam.cam = ortho; U.uShMode.value = 1; }
function shot(cam, keys, t, fov = 45, sway = .04) { // keys: [t, px,py,pz, tx,ty,tz]
  const k = spline(keys, t), n = (a, b) => (noise(t * a + b, b * 3.1) - .5) * 2 * sway; cam.up.set(n(.3, 4) * .4, 1, n(.23, 8) * .4);
  cam.position.set(k[0] + n(.35, 1), k[1] + n(.31, 2), k[2] + n(.27, 3)); cam.lookAt(k[3] + n(.4, 5) * 2, k[4] + n(.36, 6) * 2, k[5] + n(.33, 7) * 2); cam.fov = fov; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
}
const lamp = (s) => { s.updateMatrixWorld(); return { p: new THREE.Vector3(1.25, .35, 0).applyMatrix4(s.matrixWorld), d: new THREE.Vector3(1, -.12, 0).transformDirection(s.matrixWorld) }; };
/** Sky dome painted with the water colour so silhouettes always melt into the sea. */
const dome = () => { const m = new THREE.Mesh(new THREE.SphereGeometry(300, 48, 32), raw(`varying vec3 vP;uniform vec3 uCam;void main(){vP=position;gl_Position=projectionMatrix*viewMatrix*vec4(position+uCam,1.);}`, `varying vec3 vP;void main(){if(uShPass>.5)discard;gl_FragColor=vec4(waterCol(normalize(vP)),1.);}`, { p: { transparent: false, depthWrite: false, blending: THREE.NoBlending } })); m.frustumCulled = false; m.renderOrder = -10; m.layers.set(1); return m; };
const stage = () => { const s = new THREE.Scene(); s.add(dome()); return s; };
const rockMat = (o = {}) => mat({ frag: `float a=fb(vP*${(o.f || .8).toFixed(2)});float b=fb2(vP*vec3(5.,${(o.sy || 9).toFixed(1)},5.));float c=vn(vP*23.);h=${(o.h || .16).toFixed(3)}*b+.02*c+.2*a;alb=mix(vec3(${o.c0 || '.05,.052,.055'}),vec3(${o.c1 || '.20,.19,.175'}),a*.7+b*.4);float dust=smoothstep(.45,.95,N.y+b*.35-.12);alb=mix(alb,vec3(${o.dust || '.42,.38,.31'})*(.8+.3*c),dust*${(o.dk ?? .9).toFixed(2)});rough=.82;${o.extra || ''}` });
const sediment = (c = '.46,.40,.31', rip = '.0') => mat({ frag: `float a=fb(vP*.7),b=fb2(vP*6.),c=vn(vP*38.);float r=sin(vP.x*5.+sin(vP.z*1.3)*1.6+a*5.);h=${rip}*r*.05+.05*b+.012*c+.05*smoothstep(.62,.75,vn(vP*2.6));alb=vec3(${c})*(.62+.5*a+.22*c);float pb=smoothstep(.74,.8,vn(vP*vec3(9.,2.,9.)));alb=mix(alb,vec3(.12,.10,.085),pb*.7);h+=pb*.03;rough=.9;` });

/* ---------- bubbles ---------- */
function bubbles(n, seed) {
  const r = rng(seed), P = [], S = []; for (let i = 0; i < n; i++) { P.push((r() - .5) * 2.4, r(), (r() - .5) * 2.4); S.push(.3 + Math.pow(r(), 3) * 1.5, r()); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('s', new THREE.Float32BufferAttribute(S, 2));
  const m = raw(`attribute vec2 s;uniform float uT,uAmt;uniform vec3 uO;varying vec3 vP;varying float vA;void main(){float a=fract(position.y+uT*(.16+.12*s.y));vec3 p=uO+position*vec3(.4+a*1.1,0.,.4+a*1.1)+vec3(.22*sin(uT*5.+s.y*50.),a*13.,.22*cos(uT*4.3+s.y*31.));p.y=min(p.y,-.05);vP=p;vec4 v=viewMatrix*vec4(p,1.);gl_Position=projectionMatrix*v;gl_PointSize=clamp(s.x*(.4+a)*95./-v.z,1.5,80.);vA=uAmt*smoothstep(0.,.05,a)*step(p.y,-.06);}`,
    `varying vec3 vP;varying float vA;void main(){vec2 q=gl_PointCoord*2.-1.;float r=length(q);if(r>1.||uShPass>.5)discard;float rim=smoothstep(.55,.95,r)*smoothstep(1.,.93,r);float hi=smoothstep(.3,.0,length(q-vec2(-.3,-.4)));gl_FragColor=vec4((uFogUp*rim*1.1+vec3(1.,1.1,1.1)*hi*.9+uFogUp*.12)*vA*exp(-uExt*length(vP-uCam)),1.);}`, { uniforms: { uO: { value: V([0, 0, 0]) }, uAmt: { value: 1 } } });
  const p = new THREE.Points(g, m); p.frustumCulled = false; p.layers.set(1); p.renderOrder = 40; return p;
}

/* ================= 1. surface ================= */
function surface() {
  const s = stage();
  const wm = raw(`varying vec3 vP;void main(){vec4 w=modelMatrix*vec4(position,1.);vP=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`, `varying vec3 vP;
float wv(vec2 p){float t=uT;float h=0.;h+=.55*sin(dot(p,vec2(.22,.10))+t*.9);h+=.35*sin(dot(p,vec2(-.17,.31))+t*1.1);vec2 q=p*.55;float a=.42;mat2 R=mat2(.8,.6,-.6,.8);for(int i=0;i<5;i++){h+=a*(1.-abs(2.*vn(vec3(q+t*.35*vec2(1.,.4),t*.45+float(i)*7.))-1.));q=R*q*1.9;a*=.47;}return h;}
void main(){if(uShPass>.5)discard;vec3 rd=normalize(vP-uCam);float d=length(vP-uCam);float e=.03+d*.0022;vec2 p=vP.xz;float h0=wv(p);vec2 g=vec2(wv(p+vec2(e,0.))-h0,wv(p+vec2(0.,e))-h0)/e;g*=.34;
vec3 n=normalize(vec3(g.x,-1.,g.y));vec3 rf=refract(rd,n,1.333);float ct=max(dot(-rd,n),0.);vec3 below=waterCol(reflect(rd,n))*.75+uFogMid*.12;vec3 c=below;
if(dot(rf,rf)>.01){float F=.02+.98*pow(1.-ct,5.);F=mix(F,1.,smoothstep(.72,.655,ct));vec3 S=normalize(vec3(.45,1.05,-.12));float sd=max(dot(rf,S),0.);vec3 sky=mix(vec3(.75,.95,1.05),vec3(.18,.48,.92),pow(max(rf.y,0.),.6));float cl=fb(vec3(rf.xz/(rf.y+.25)*2.2,3.));sky=mix(sky,vec3(1.25),smoothstep(.45,.75,cl)*.7);sky+=vec3(1.,.93,.8)*(pow(sd,900.)*70.+pow(sd,60.)*2.2+pow(sd,9.)*.45);c=mix(sky*.9,below,F);}
gl_FragColor=vec4(fogIt(c,vP),1.);}`, { p: { transparent: false, depthWrite: true, blending: THREE.NoBlending } });
  const w = new THREE.Mesh(new THREE.PlaneGeometry(700, 700).rotateX(Math.PI / 2), wm); w.layers.set(1); s.add(w);
  const sb = C.sub(); s.add(sb); const bb = bubbles(420, 3); s.add(bb); s.add(snow(2600, 26, .016, { vel: [.05, -.04, .02], gain: .8 }));
  const r = rng(8), sc = instanced(C.fishGeo(.2, .1), C.fishMat({ rough: .3, world: 'w.y+=.5*sin(uT*.6+w.x*.25+vI.w*2.);w.z+=.4*sin(uT*.5+w.x*.3);' }), Array.from({ length: 240 }, () => { const a = r() * 6.28, q = Math.sqrt(r()); return { p: [Math.cos(a) * q * 11, (r() - .5) * 3.4, Math.sin(a) * q * 5], s: .26 + r() * .1, r: [0, (r() - .5) * .25, 0], d: [.35, .45, .5, r()] }; })); s.add(sc);
  return (t, cam) => {
    env({ ext: [.085, .034, .026], up: [.035, .27, .42], mid: [.006, .105, .22], dn: [.001, .020, .065], ambUp: [.10, .34, .46], ambDn: [.01, .05, .10], sun: [.36, 1, -.10], sunC: [1.25, 1.25, 1.05], vol: { shaft: .42 }, look: { exposure: .92 } });
    shot(cam, [[0, 0, -2.6, 2, 5, 3.5, .6], [4, .5, -4.2, 1.6, 8, 1, .3], [8, 1, -8, 1, 11, -4.5, 0], [12, 2, -15, 0, 12, -17.5, 0]], t, 58, .07);
    const y = lerp(.9, -16.5, ss(1.2, 13.5, t)); sb.position.set(10.5, y, -.4); sb.rotation.set(Math.sin(t * .9) * .05, 2.5 + t * .05, Math.sin(t * .7) * .05 - .06);
    bb.material.uniforms.uO.value.copy(sb.position); bb.material.uniforms.uAmt.value = ss(1.6, 3, t);
    sc.position.set(-16 + t * 2.3, -5.4, -13); sunShadow(sb.position, 13);
    return s;
  };
}

/* ================= 2. reef ================= */
const reefH = (x, z) => { const ch = ss(1.5, 7, Math.abs(z + 1.2 * Math.sin(x * .13))); const edge = ss(39, 60, x + 4 * noise(z * .12, 3)); return -17.5 + ch * (3.6 * fbm(x * .12 + 4, z * .12, 1, 3) + 1.6 * ridge(x * .22, z * .22, 5, 4)) + .35 * fbm(x * .6, z * .6, 2, 3) - edge * 55 * (.8 + .4 * ridge(x * .08, z * .1)); };
function reef() {
  const s = stage(), r = rng(21);
  const T = new THREE.Mesh(terrain(110, 84, 380, 290, (x, z) => reefH(x + 30, z)), mat({ frag: `float a=fb(vP*.9),b=fb2(vP*5.5);float sand=smoothstep(.80,.95,N.y+a*.12-.03)*smoothstep(-15.6,-16.9,vP.y);float rp=sin(vP.x*6.+sin(vP.z*1.4)*1.5+a*6.);h=mix(.16*b+.03*vn(vP*24.),.028*rp+.008*vn(vP*40.),sand);
vec3 rk=mix(vec3(.10,.085,.07),vec3(.34,.27,.21),a*.6+b*.5);rk=mix(rk,vec3(.42,.16,.27),smoothstep(.56,.68,vn(vP*2.3+4.))*.75);rk=mix(rk,vec3(.14,.24,.08),smoothstep(.55,.7,vn(vP*1.7+14.))*.7);rk=mix(rk,vec3(.62,.36,.12),smoothstep(.68,.75,vn(vP*3.7+34.))*.7);alb=mix(rk,vec3(.80,.72,.56)*(.85+.2*a),sand);rough=.9;` })); T.position.x = 30; T.updateMatrixWorld(); s.add(T);
  const PAL = [[.85, .30, .42], [.95, .55, .15], [.50, .28, .75], [.80, .66, .25], [.30, .55, .30], [.75, .22, .20], [.35, .45, .80], [.90, .48, .55]];
  const scatter = (n, sc, y0, pal, tilt = .15, minZ = 1.9, maxZ = 15) => { const out = []; let g = 0; while (out.length < n && g++ < n * 30) { const x = -4 + r() * 50, z = (r() < .5 ? -1 : 1) * (minZ + Math.pow(r(), 1.7) * (maxZ - minZ)), cz = z - 1.2 * Math.sin(x * .13); if (fbm(x * .25 + 9, z * .25, 7, 2) < .3) continue; const c = PAL[pal[r() * pal.length | 0]], k = .75 + r() * .4; out.push({ p: [x, reefH(x, cz) + y0, cz], s: sc[0] + Math.pow(r(), 1.6) * (sc[1] - sc[0]), r: [(r() - .5) * tilt, r() * 6.28, (r() - .5) * tilt], d: [c[0] * k, c[1] * k, c[2] * k, r()] }); } return out; };
  const m = C.coralMats, st = m.stag(), br = m.brain();
  for (let i = 0; i < 3; i++) s.add(instanced(C.staghorn(40 + i), st, scatter(62, [.8, 2.1], 0, [[1, 3], [6, 2], [0, 7, 3]][i], .3)));
  s.add(instanced(C.brain(3), br, scatter(75, [.35, 1.5], -.1, [4, 3, 1])));
  s.add(instanced(C.table(2), m.table(), scatter(42, [.9, 2.5], 0, [3, 6, 4], .2, 2.6)));
  s.add(instanced(C.seaFan(5), m.fan(), scatter(42, [.7, 1.6], 0, [0, 5, 2, 1], .2).map(o => (o.r[1] = Math.PI / 2 + (r() - .5) * 1.2, o))));
  s.add(instanced(C.sponge(6), m.sponge(), scatter(46, [.6, 1.5], 0, [2, 1, 7, 3], .2)));
  s.add(instanced(C.anemone(7), m.anem(), scatter(60, [.6, 1.2], 0, [2, 4, 7], .3)));
  // anthias clouds hovering over coral heads
  const W = 'w.xyz+=vec3(.35*sin(uT*.8+vI.w*40.),.28*sin(uT*1.1+vI.w*63.),.3*cos(uT*.7+vI.w*27.));', cloud = [];
  for (let c = 0; c < 17; c++) { const x = 3 + c * 2.7 + r() * 1.5, z = (c % 2 ? 1 : -1) * (3 + r() * 4), y = reefH(x, z) + 1.9; for (let i = 0; i < 30; i++) cloud.push({ p: [x + (r() - .5) * 3.6, y + (r() - .35) * 2, z + (r() - .5) * 3], s: .11 + r() * .09, r: [0, Math.PI + (r() - .5) * .9, 0], d: r() < .75 ? [1, .36, .10, r()] : [.85, .2, .6, r()] }); }
  s.add(instanced(C.fishGeo(.34, .15), C.fishMat({ belly: .15, world: W, w: 13 }), cloud));
  const bars = []; for (let i = 0; i < 26; i++) { const x = 4 + r() * 38, z = (r() < .5 ? -1 : 1) * (1.6 + r() * 4); bars.push({ p: [x, reefH(x, z) + .9 + r() * 1.3, z], s: .24 + r() * .14, r: [0, r() * 6.28, 0], d: [.98, .82, .12, r()] }); }
  s.add(instanced(C.fishGeo(.5, .12), C.fishMat({ bars: '.05,.05,.07', belly: .1, world: 'w.xyz+=.4*vec3(sin(uT*.4+vI.w*40.),.4*sin(uT*.6+vI.w*20.),cos(uT*.35+vI.w*31.));', w: 6 }), bars));
  const school = instanced(C.fishGeo(.2, .11), C.fishMat({ rough: .22, belly: .35, world: 'w.y+=.55*sin(uT*.9+w.x*.35)+.1*sin(uT*2.+vI.w*30.);w.z+=.6*sin(uT*.6+w.x*.28);' }), Array.from({ length: 420 }, () => { const u = r() * 2 - 1, a = r() * 6.28, q = Math.sqrt(r()) * Math.sqrt(1 - u * u); return { p: [u * 9, Math.cos(a) * q * 1.5, Math.sin(a) * q * 2.6], s: .22 + r() * .08, r: [0, (r() - .5) * .16, 0], d: [.12, .42, .85, r()] }; })); s.add(school);
  const mt = C.manta(); mt.scale.setScalar(1.25); mt.frustumCulled = false; s.add(mt);
  s.add(snow(2600, 22, .013, { vel: [.06, -.03, .05], gain: .7 }));
  return (t, cam) => {
    env({ ext: [.075, .030, .024], up: [.03, .25, .40], mid: [.007, .125, .25], dn: [.002, .035, .10], ambUp: [.15, .31, .38], ambDn: [.05, .085, .11], sun: [.34, 1, .22], sunC: [1.55, 1.42, 1.15], caus: 1, vol: { shaft: .26 }, look: { exposure: .95, focus: 8, dof: .5 } });
    shot(cam, [[0, -2, -13.4, .4, 8, -15.6, -.6], [4, 8, -14.6, -.6, 17, -15.6, .4], [8, 18.5, -14.3, -1.0, 28, -14.2, .3], [12, 31, -13.2, .2, 42, -15.2, 0], [16, 45, -12.6, .2, 53, -24, 0]], t, 52, .06);
    school.position.set(8 + t * 3.0, -12.0, 4.6 - t * .25); school.rotation.y = .03;
    const k = t - 4.2; mt.position.set(33 - k * 3.1, -11.3 + .25 * Math.sin(t), -3.6 + k * .62); mt.rotation.set(.18, Math.PI + .2, .04);
    sunShadow(cam.position.clone().add(new THREE.Vector3(10, -3, 0)), 17); return s;
  };
}

/* ================= 3. twilight ================= */
function twilight() {
  const s = stage(), J = [];
  const add = (o, p, k, tilt) => { const j = C.jelly(o); j.position.set(...p); j.scale.setScalar(k); j.rotation.set(...tilt); s.add(j); J.push({ j, p, o }); };
  add({ tint: [.42, .55, 1.1], seed: 1, len: 6.5, glow: .85 }, [6.4, -1.6, -1.3], 1.05, [.22, 0, -.2]);
  add({ tint: [.9, .42, .85], seed: 2, len: 5, glow: .7 }, [10.5, 1.0, 3.6], .95, [-.1, 0, .25]);
  add({ tint: [.3, .8, 1.0], seed: 3, len: 5.5, glow: .6 }, [15, -5, -5.5], 1.3, [.1, 0, .2]);
  add({ tint: [.55, .5, 1.1], seed: 5, len: 5, glow: .5 }, [19, -.5, 6.5], 1.1, [-.2, 0, -.1]);
  add({ tint: [.4, .7, 1.], seed: 6, len: 5, glow: .5 }, [21, 3.5, -3], 1.2, [.15, 0, .1]);
  const w = C.whale(); s.add(w); const sb = C.sub(); s.add(sb);
  s.add(snow(4200, 26, .017, { vel: [.05, -.10, .02], gain: 1.5 }));
  return (t, cam) => {
    const d = ss(0, 17, t), b = lerp(1, .5, d);
    env({ ext: [.055, .027, .019], up: [.010 * b, .135 * b, .36 * b], mid: [.002 * b, .034 * b, .115 * b], dn: [.0004, .005 * b, .024 * b], ambUp: [.04 * b, .22 * b, .48 * b], ambDn: [.004, .02 * b, .05 * b], sun: [.25, 1, -.12], sunC: [.05 * b, .30 * b, .58 * b], vol: { shaft: .8 * b, spot: .42 }, look: { exposure: 1.25, focus: 9, dof: .6 } });
    shot(cam, [[0, 0, .6, 0, 9, -.9, .2], [4, 1.2, -.7, .2, 10, -2, .2], [7.5, 2, -7, .5, 13, -10, 1], [11, 1, -14, 1, 13, -15.5, .5], [17, 0, -20, 1.5, 13, -22.5, -1]], t, 50, .05);
    J.forEach(({ j, p, o }, i) => { const f = t * 2.1 + o.seed * 1.7; j.position.set(p[0] + Math.sin(t * .2 + i) * .25, p[1] + t * .22 + .10 * Math.sin(f - .9), p[2]); });
    const q = t - 11.5; w.position.set(14.0 + q * .15, -15.8 - q * 1.05, -2.2 + q * 1.75); w.rotation.set(0, -Math.PI / 2 - .30, -.40, 'YXZ');
    sb.position.set(21.5, -9.8 - (t - 8) * 1.1, 7.0); sb.rotation.set(0, 2.55, -.12); const L = lamp(sb); const on = ss(6.5, 8, t); if (on > 0) spot(L.p, L.d, [6 * on, 6.6 * on, 7 * on], .97, .9, false);
    return s;
  };
}

/* ================= 4. midnight ================= */
function midnight() {
  const s = stage(), a = C.angler(); s.add(a); const r = rng(33);
  const items = Array.from({ length: 90 }, () => ({ p: [(r() - .75) * 26, (r() - .5) * 13, (r() - .5) * 24], s: .05 + r() * .09, c: r() < .75 ? [.15, .8, 1.3] : r() < .5 ? [.2, 1.2, .6] : [.5, .4, 1.4] }));
  const G = glows(items), col = G.geometry.attributes.col, base = col.array.slice(), ph = items.map(() => [r() * 20, 1.4 + r() * 3]); s.add(G);
  // siphonophore: a chain of cold light drifting far behind
  const sip = Array.from({ length: 150 }, (_, i) => ({ p: [0, 0, 0], s: .10 + .06 * (i % 5 === 0), c: i % 5 === 0 ? [.4, 1.0, 1.3] : [.08, .35, .7] })), Sg = glows(sip); s.add(Sg);
  const lure = glows([{ p: [0, 0, 0], s: 1.5, c: [.10, .55, .72] }]); s.add(lure);
  s.add(snow(3800, 14, .010, { vel: [.03, -.09, .02], gain: 1.7 }));
  return (t, cam) => {
    const flick = .9 + .1 * Math.sin(t * 9) * Math.sin(t * 5.3), on = flick * lerp(.55, 1, ss(2, 7, t)) * (1 - ss(14.5, 14.62, t));
    env({ ext: [.09, .05, .042], up: [.0002, .0012, .0035], mid: [.0002, .0008, .0025], dn: [.0001, .0003, .001], ambUp: [.001, .004, .009], ambDn: [.0004, .001, .003], vol: { point: .42 }, look: { exposure: 1.3, focus: Math.max(3, lerp(13, 4.0, ss(1, 10, t))), dof: 1, bloom: 1.2 } });
    shot(cam, [[0, 13.5, .9, 5.2, 0, 1.3, .3], [3, 11, .8, 4.2, .3, 1.0, .2], [8, 6.6, .55, 3.0, .7, .55, .1], [13, 5.0, .35, 2.5, .8, .32, 0], [16, 4.5, .28, 2.0, .85, .25, 0]], t, 42, .035);
    a.position.set(0, .12 * Math.sin(t * .8), 0); a.rotation.set(.04 * Math.sin(t * .6), .34 + .06 * Math.sin(t * .4), .03 * Math.sin(t * .7)); const L = a.userData.lure(t);
    point(0, L, 1.35, [.42 * on, 1.9 * on, 2.3 * on]); point(1, V([-3.2, 3.2, -2.6]), 3.4, [.10, .34, .75]); point(2, V([1.5, -3, 3.4]), 2.6, [.03, .08, .15]);
    lure.position.copy(L); lure.material.uniforms.uK.value = on;
    a.children[1].material.uniforms.uSw && (a.children[1].visible = true);
    for (let i = 0; i < items.length; i++) { const f = (t + ph[i][0]) % (ph[i][1] * 2.2), k = ss(0, .12, f) * Math.exp(-f * 1.5); for (let j = 0; j < 3; j++) col.array[i * 3 + j] = base[i * 3 + j] * k; } col.needsUpdate = true;
    const p = Sg.geometry.attributes.position; for (let i = 0; i < 150; i++) { const u = i / 150; p.setXYZ(i, -9 + 2 * Math.sin(u * 5 + t * .3), 3.4 - u * 6.4 + Math.sin(u * 7 + t * .4) * .6, -9 + u * 9 + Math.sin(u * 9 - t * .5) * .8 + t * .1); } p.needsUpdate = true; Sg.material.uniforms.uK.value = .9 + .3 * Math.sin(t * 2);
    return s;
  };
}

/* ================= 5. hydrothermal vents ================= */
function vents() {
  const s = stage(), H = [[0, 6.6, 0, .62], [1.5, 4.7, .9, .5], [-1.4, 4.0, .8, .48], [.4, 3.0, 2.0, .4], [-.7, 5.3, -1.3, .5]];
  const f = (x, y, z) => { let d = y + .1; const n1 = fbm(x * 1.6, y * 1.1, z * 1.6, 4), n2 = ridge(x * 1.1 + 5, y * 2.4, z * 1.1, 3); for (const [cx, h, cz, r] of H) { const q = Math.min(y / h, 1); d = smin(d, sdCap(x, y, z, [cx * 1.25, -.5, cz * 1.25], [cx + .22 * Math.sin(h), h, cz], r * 2.1, r * .5), .55); } d -= (n1 - .45) * .75 + (n2 - .35) * .42; for (const [cx, h, cz, r] of H) d = Math.max(d, -sdCap(x, y, z, [cx + .22 * Math.sin(h), h - .4, cz], [cx + .22 * Math.sin(h), h + 1.4, cz], r * .3, r * .42)); return d * .8; };
  const ch = new THREE.Mesh(sculpt(f, [-4.2, -.6, -3.8], [4.4, 7.9, 4.4], .062, null, 6), mat({ frag: `float a=fb(vP*1.5),b=fb2(vP*vec3(6.,9.,6.));h=.12*b+.03*vn(vP*26.);alb=mix(vec3(.045,.04,.04),vec3(.20,.17,.15),a*.6+b*.5);alb=mix(alb,vec3(.52,.20,.05),smoothstep(.50,.66,vn(vP*1.9+3.))*.85);alb=mix(alb,vec3(.72,.56,.16),smoothstep(.60,.70,vn(vP*3.1+17.))*.8);alb=mix(alb,vec3(.78,.78,.72),smoothstep(.60,.72,vn(vP*2.5+31.))*.65);rough=.62;emis=vec3(1.6,.38,.05)*smoothstep(.35,.0,ao)*0.;` })); s.add(ch);
  const hf = (x, z) => -.35 + .9 * fbm(x * .3, z * .3, 3) + .9 * ridge(x * .35, z * .35, 1, 5) + ss(7, 24, Math.hypot(x, z)) * 5 * fbm(x * .09, z * .09, 8) - .5 * Math.exp(-(x * x + z * z) / 30);
  s.add(new THREE.Mesh(terrain(70, 70, 300, 300, hf), rockMat({ c0: '.035,.034,.036', c1: '.17,.15,.14', dust: '.34,.24,.13', dk: .55, h: .2 })));
  const r = rng(5), tip = H.map(([x, h, z]) => V([x + .22 * Math.sin(h), h + .15, z])), N = 620, D = [];
  const quad = new THREE.PlaneGeometry(2, 2), items = Array.from({ length: N }, (_, i) => ({ p: [0, 0, 0], d: [r(), r(), i % 5, r()] })); items.sort((a, b) => b.d[0] - a.d[0]);
  const smoke = instanced(quad, raw(`attribute vec4 iDat;uniform float uT;uniform vec3 uTip[5];varying vec2 vQ;varying vec3 vP;varying float vA,vS,vG;void main(){vQ=position.xy;int k=int(iDat.z+.5);vec3 b=k==0?uTip[0]:k==1?uTip[1]:k==2?uTip[2]:k==3?uTip[3]:uTip[4];
float a=fract(iDat.x+uT*.135);vG=a;vS=iDat.y;float y=pow(a,.72)*13.;float tb=.10+a*1.7;vec3 c=b+vec3(0,y,0)+vec3(vn(vec3(y*.45-uT*.9,iDat.z*7.,1.))-.5,0.,vn(vec3(y*.45-uT*.9,iDat.z*7.,9.))-.5)*tb*2.2+vec3(iDat.y-.5,(iDat.w-.5)*.6,fract(iDat.y*7.)-.5)*tb*1.1+vec3(1.5,0.,-.6)*a*a*1.8;
float sz=.24+a*2.1;float an=iDat.w*6.28+uT*(iDat.y-.5)*.9;vec2 q=mat2(cos(an),sin(an),-sin(an),cos(an))*position.xy*sz;vec4 v=viewMatrix*vec4(c,1.);v.xy+=q;vP=c+(transpose(mat3(viewMatrix))*vec3(q,sz*.4));vA=smoothstep(0.,.015,a)*pow(1.-a,1.25);gl_Position=projectionMatrix*v;}`,
    `varying vec2 vQ;varying vec3 vP;varying float vA,vS,vG;void main(){if(uShPass>.5)discard;float r=length(vQ);if(r>1.)discard;float n=fb(vec3(vQ*1.9+vS*30.,vS*9.+uT*.25));float a=smoothstep(1.,.15,r+(n-.5)*1.1)*vA;vec3 V=normalize(uCam-vP);vec3 nn=normalize(V+(vec3(vn(vP*2.2),vn(vP*2.2+9.),vn(vP*2.2+19.))-.5)*2.6);vec3 c=lit(vP,nn,V,mix(vec3(.20,.18,.17),vec3(.46,.45,.44),vG),1.,.55,.5+.6*n);c+=vec3(1.5,.42,.08)*exp(-vG*42.)*.9;gl_FragColor=vec4(fogIt(c,vP),clamp(a*1.15,0.,1.));}`,
    { uniforms: { uTip: { value: tip } }, p: { blending: THREE.NormalBlending } }), items); smoke.layers.set(1); smoke.renderOrder = 30; s.add(smoke);
  // white shrimp on the chimneys + squat life on the rocks
  const shr = []; for (let i = 0; i < 120; i++) { const a = r() * 6.28, q = 2.0 + r() * 3.4, x = Math.cos(a) * q, z = Math.sin(a) * q; shr.push({ p: [x, hf(x, z) + .09, z], s: .10 + r() * .1, r: [0, r() * 6.28, 0], d: [.12, .1, .3 + r() * .6, r()] }); } s.add(instanced(C.amphipod(), C.amphMat(), shr));
  s.add(snow(3600, 18, .013, { vel: [.10, .10, -.04], gain: 1.0 })); const sb = C.sub(); s.add(sb);
  return (t, cam) => {
    env({ ext: [.07, .042, .038], up: [.0006, .004, .009], mid: [.001, .005, .011], dn: [.0005, .002, .004], ambUp: [.012, .03, .045], ambDn: [.012, .010, .009], vol: { spot: .5, point: .7 }, look: { exposure: 1.3, focus: 10.5, dof: .5 } });
    const a = lerp(.95, .15, ss(-2, 15, t)), R = lerp(13.5, 10.2, ss(0, 13, t)); shot(cam, [0, 4, 8, 13].map(q => { const A = lerp(1.05, .28, q / 13), RR = lerp(14, 11, q / 13); return [q, Math.cos(A) * RR, lerp(1.7, 4.4, q / 13), Math.sin(A) * RR, 0, lerp(4.0, 6.0, q / 13), 0]; }), t, 48, .05);
    sb.position.set(-7.6 + t * .16, 6.6 - t * .06, 7.2 - t * .22); sb.rotation.set(0, .72, -.26, 'YXZ'); const L = lamp(sb); spot(L.p, L.d, [8.2, 9.4, 9.8], .93, .82);
    const fl = .85 + .15 * noise(t * 5, 1); point(0, V([.1, 7.0, 0]), 1.1, [3.2 * fl, .95 * fl, .18 * fl]); point(1, V([1.4, 5.0, 1.0]), .9, [2.6 * fl, .75 * fl, .14]); point(2, V([-4, 12.5, -5]), 8, [.75, 1.25, 1.55]); point(3, V([9, 6, 9]), 8, [.30, .42, .50]);
    return s;
  };
}

/* ================= 6. abyssal plain ================= */
function abyss() {
  const s = stage(), r = rng(77), hf = (x, z) => .55 * fbm(x * .11, z * .11, 3, 3) + .10 * fbm(x * .8, z * .8, 1, 3);
  s.add(new THREE.Mesh(terrain(64, 64, 260, 260, hf), sediment('.50,.44,.35', '.5')));
  const nod = C.brain(9); s.add(instanced(nod, mat({ frag: `float b=fb2(vP*22.);h=.02*b;alb=mix(vec3(.03,.027,.026),vec3(.13,.11,.10),b);rough=.55;` }), Array.from({ length: 520 }, () => { const x = (r() - .5) * 44, z = (r() - .5) * 44; return { p: [x, hf(x, z) - .01, z], s: .04 + Math.pow(r(), 3) * .2, r: [0, r() * 6.3, 0] }; })));
  s.add(instanced(C.holothurian(), C.holoMat(), [[1.6, 3.6, .5], [-3.4, 1.2, 2.1], [3.9, -2.6, 4], [-1.4, -5, 1]].map(([x, z, a]) => ({ p: [x, hf(x, z) + .2, z], s: .42, r: [0, a, 0], d: [0, 0, 0, r()] }))));
  // glass sponges on stalks
  const gl = merge([tube([[0, -.1, 0], [.03, .6, 0], [0, 1.3, 0]], .025, .02, 12, 6), grid(28, 16, (u, v) => { const a = -u * 6.283, q = .07 + .26 * Math.sin(Math.min(v * 1.15, 1) * 1.9); return [Math.cos(a) * q, 1.28 + v * .62, Math.sin(a) * q]; })]);
  s.add(instanced(gl, mat({ side: THREE.DoubleSide, vert: `p.x+=.05*p.y*p.y*sin(uT*.8+vI.w*9.);`, frag: `float g=max(smoothstep(.7,.95,abs(fract(vU.x*24.)*2.-1.)),smoothstep(.7,.95,abs(fract(vU.y*13.)*2.-1.)));alb=vec3(.72,.78,.8)*(.35+.8*g);sss=.9;` }), [[-2.6, -3.4], [3.0, -5.4], [-6, -1], [5.4, .8], [-4.4, -7.5], [1, -9]].map(([x, z]) => ({ p: [x, hf(x, z), z], s: .8 + r() * .6, r: [0, r() * 6, 0], d: [0, 0, 0, r()] }))));
  const o = C.dumbo(); s.add(o); s.add(snow(4600, 15, .013, { vel: [.05, -.14, .02], gain: 1.3 }));
  return (t, cam) => {
    env({ ext: [.075, .05, .044], up: [.0008, .005, .012], mid: [.0012, .006, .013], dn: [.0008, .003, .006], ambUp: [.012, .032, .055], ambDn: [.012, .014, .016], vol: { spot: .16 }, look: { exposure: 1.1, focus: 6, dof: .7 } });
    shot(cam, [[0, 5.8, 1.7, 5.6, -.9, 1.75, .9], [6, 6.0, 2.0, 3.9, -.5, 1.75, 1.0], [12, 6.6, 2.2, 2.4, -.3, 1.9, .75]], t, 46, .04);
    o.position.set(-1.1 + t * .16, 1.9 + t * .06 + .16 * Math.sin(t * 2.6 - .8), 1.0 - t * .10); o.rotation.set(.12 * Math.sin(t * .5), -.35 + t * .03, -.22 + .05 * Math.sin(t * 2.6)); o.scale.setScalar(1.02);
    const p = V([3.4, 7.2, 4.6]); spot(p, o.position.clone().add(V([-.3, -.8, -.3])).sub(p), [2.3, 2.45, 2.45], .90, .72); point(0, V([-4.5, 3.6, -3.5]), 3.2, [.25, .7, 1.1]); point(1, cam.position.clone().add(V([0, -1, 0])), 4, [.20, .20, .20]);
    return s;
  };
}

/* ================= 7. diagram backdrop ================= */
function diagram() { const s = stage(); s.add(snow(2600, 20, .012, { vel: [.02, -.08, .02], gain: 1 })); return (t, cam) => { env({ ext: [.07, .045, .04], up: [.001, .008, .018], mid: [.0012, .007, .016], dn: [.0006, .003, .007], ambUp: [.03, .08, .12], ambDn: [.01, .03, .05], look: { exposure: 1 } }); shot(cam, [[0, 0, 0, 0, 8, 0, 0], [14, 0, -2, 0, 8, -2, 0]], t, 50, .03); return s; }; }

/* ================= 8. trench walls + snailfish ================= */
function hadal() {
  const s = stage(), wall = (sd) => { const g = grid(300, 380, (u, v) => { const x = -14 + u * 62, y = 12 - v * 74; const n = 5.2 * ridge(x * .07 + sd * 9, y * .05, 2, 5) + 2.2 * ridge(x * .22, y * .16 + sd * 3, 5, 4) + .5 * fbm(x * 1.1, y * 2.6, 7, 3), st = .5 * Math.abs(((y * .45 + n * .5) % 1 + 1) % 1 - .5); return [x, y, sd * (12.2 - n * 1.05 - st + (y + 60) * .03)]; }); if (sd > 0) { const i = g.index.array; for (let k = 0; k < i.length; k += 3) { const q = i[k]; i[k] = i[k + 1]; i[k + 1] = q; } g.computeVertexNormals(); } return new THREE.Mesh(g, rockMat({ f: .55, sy: 11, h: .22, c0: '.055,.055,.06', c1: '.26,.24,.22', dust: '.46,.42,.35', dk: 1 })); };
  for (const q of [1, -1]) { const w = wall(q); w.material.side = THREE.DoubleSide; s.add(w); }
  const sb = C.sub(); s.add(sb); const F = [0, 1, 2].map(() => { const f = C.snailfish(); s.add(f); return f; }); s.add(snow(4600, 18, .013, { vel: [.02, .15, .02], gain: 1.2 }));
  return (t, cam) => {
    env({ ext: [.062, .044, .04], up: [.0004, .003, .008], mid: [.0008, .0035, .008], dn: [.0002, .0008, .002], ambUp: [.03, .075, .12], ambDn: [.014, .028, .045], vol: { spot: .42 }, look: { exposure: 1.3, focus: lerp(11, 5, ss(4.2, 6, t)), dof: .45 } });
    const y = -4 - t * 2.6 + ss(6, 12, t) * 5; shot(cam, [[0, -3, 0, 1.4, 12, -4.5, -2.0], [5, -1, 0, .8, 12, -3.2, -1.2], [14, 1, 0, 0, 12, -2.0, -.4]], t, 50, .05); cam.position.y += y; cam.updateMatrixWorld();
    sb.position.set(9.5 + t * .3, y - 2.0 - t * .12, -1.6 + .3 * Math.sin(t * .4)); sb.rotation.set(0, .75 - .5 * ss(0, 14, t), -.2, 'YXZ'); const L = lamp(sb); spot(L.p, L.d, [13, 13.8, 14], .89, .70);
    F.forEach((f, i) => { const q = t - 4.4 - i * 1.0, x = [4.6, 6.6, 7.8][i], z0 = [-4.4, -5.6, -7.2][i], v = [.86, .92, 1.05][i]; f.position.set(x - q * .05, y + [-.25, -1.5, 1.15][i] + .1 * Math.sin(t * .9 + i), z0 + q * v); f.rotation.set(0, -Math.PI / 2 + .3 + .06 * Math.sin(t * .8 + i), .05 * Math.sin(t + i), 'YXZ'); f.scale.setScalar(.82); f.visible = q > -1; });
    const c = cam.position; point(0, c.clone().add(V([1.2, 1.8, 1.4])), 3.6, [.95, .95, .9]); point(1, c.clone().add(V([15, 5, 3])), 7, [.35, .85, 1.25]); point(2, c.clone().add(V([10, -7, -2])), 6, [.55, .7, .75]);
    return s;
  };
}

/* ================= 9. Challenger Deep ================= */
function deep() {
  const s = stage(), r = rng(99), hf = (x, z) => .5 * fbm(x * .10, z * .10, 6, 3) + .07 * fbm(x * 1.0, z * 1.0, 2, 3) + ss(13, 40, Math.abs(z + 3)) * 12 * (.4 + ridge(x * .06, z * .06, 1, 4));
  s.add(new THREE.Mesh(terrain(84, 84, 340, 340, hf), sediment('.56,.48,.36', '.25')));
  const sb = C.sub(); s.add(sb);
  const xen = merge([0, 1, 2, 3, 4].map(k => xf(grid(20, 10, (u, v) => { const a = (u - .5) * 2.6, R = .15 + v * .55 * (1 + .25 * Math.sin(u * 17 + k)); return [Math.sin(a) * R, Math.cos(a) * R * .8, .10 * Math.sin(u * 9 + v * 6 + k * 2)]; }), { r: [0, k * .63, 0] })));
  s.add(instanced(xen, mat({ side: THREE.DoubleSide, frag: `float b=fb2(vP*24.);h=.03*b;alb=vec3(.62,.55,.42)*(.5+.7*b);sss=.35;` }), Array.from({ length: 70 }, () => { const x = (r() - .5) * 26, z = (r() - .5) * 20; return { p: [x, hf(x, z) - .03, z], s: .10 + r() * .22, r: [0, r() * 6.3, 0] }; })));
  s.add(instanced(C.holothurian(), C.holoMat(), [[3.5, 2.1, 2.2, .24], [-1.2, 3.1, .6, .2], [5.4, -.4, 3.4, .26], [1.0, -4.0, 1, .25]].map(([x, z, a, k]) => ({ p: [x, hf(x, z) + k * .42, z], s: k, r: [0, a, 0], d: [0, 0, 0, r()] }))));
  const am = Array.from({ length: 95 }, (_, i) => { const near = i < 15, x = near ? 4.4 + (r() - .5) * 3.2 : 1.8 + (r() - .5) * 9, z = near ? 3.0 + (r() - .5) * 2.4 : (r() - .5) * 8; return { p: [x, hf(x, z) + .10 + (r() < .5 ? 0 : r() * 1.1), z], s: .13 + r() * .08, r: [0, r() * 6.3, (r() - .5) * .6], d: [.12 + r() * .5, r() * .4, .25 + r() * .8, r()] }; }); s.add(instanced(C.amphipod(), C.amphMat(), am));
  // landing dust
  const dust = instanced(new THREE.PlaneGeometry(2, 2), raw(`attribute vec4 iDat;uniform float uT,uA;varying vec2 vQ;varying vec3 vP;varying float vS,vK;void main(){vQ=position.xy;vS=iDat.w;float a=iDat.x*6.283,q=(1.-exp(-uA*.55))*(1.2+iDat.y*3.2);vec3 c=vec3(cos(a)*q*1.2,.12+iDat.z*(1.-exp(-uA*.4))*1.0,sin(a)*q);float sz=.35+q*.42;vec4 v=viewMatrix*vec4(c,1.);v.xy+=position.xy*sz;vP=c+transpose(mat3(viewMatrix))*vec3(position.xy*sz,0.);vK=smoothstep(0.,.7,uA)*exp(-uA*.16);gl_Position=projectionMatrix*v;}`,
    `varying vec2 vQ;varying vec3 vP;varying float vS,vK;void main(){if(uShPass>.5)discard;float r=length(vQ);if(r>1.)discard;float n=fb(vec3(vQ*1.6+vS*40.,uT*.12+vS*9.));float a=smoothstep(1.,.1,r+(n-.45)*1.2)*vK*.17*smoothstep(.0,.35,vP.y+.05);vec3 V=normalize(uCam-vP);gl_FragColor=vec4(fogIt(lit(vP,normalize(V+vec3(0,.8,0)),V,vec3(.55,.47,.36),1.,1.,1.),vP),a);}`, { uniforms: { uA: { value: 0 } }, p: { blending: THREE.NormalBlending } }), Array.from({ length: 150 }, () => ({ p: [0, 0, 0], d: [r(), r(), r(), r()] }))); dust.layers.set(1); dust.renderOrder = 30; s.add(dust);
  s.add(snow(5200, 16, .012, { vel: [.02, -.06, .02], gain: 1.2 }));
  return (t, cam) => {
    env({ ext: [.055, .042, .038], up: [.0003, .002, .005], mid: [.0008, .003, .0065], dn: [.0004, .0012, .002], ambUp: [.022, .045, .07], ambDn: [.016, .018, .02], vol: { spot: .17 }, look: { exposure: 1.25, focus: lerp(3.4, 8, ss(3, 9, t)), dof: .8 } });
    shot(cam, [[0, 6.8, .95, 4.9, 3.0, 1.3, 1.6], [5, 6.5, .95, 5.0, 2.2, 1.15, 1.0], [10, 7.4, 1.5, 6.2, 1.6, 1.2, .4], [18, 12.5, 5.0, 11.5, .6, 1.6, -.6]], t, 46, .035);
    const g = hf(0, 0), y = g + 1.0 + 4.6 * Math.pow(1 - clamp(t / 5.2), 2.0); sb.position.set(-.2, y, 0); sb.rotation.set(0, -.62 + .15 * ss(0, 6, t), -.05 * (1 - ss(4, 6, t)), 'YXZ'); const L = lamp(sb); L.d.y -= .22; const q = lerp(.5, 1, ss(2.5, 8, t)); spot(L.p, L.d, [3.5 * q, 3.75 * q, 3.75 * q], .90, .74);
    dust.material.uniforms.uA.value = Math.max(0, t - 4.0); point(0, V([1.0, y + 1.5, 0]), 1.6, [.5, .42, .3]); point(1, V([6.0, 3.0, 5.6]), 2.8, [.30, .33, .34]); point(2, V([-4.5, y + 2.5, -3.5]), 4.5, [.22, .62, .95]);
    return s;
  };
}

/* ================= 10. ending backdrop ================= */
function ending() { const s = stage(); s.add(snow(3000, 20, .012, { vel: [.02, -.16, .02], gain: 1.1 })); return (t, cam) => { const k = ss(3, 9, t); env({ ext: [.06, .04, .035], up: [lerp(.0006, .012, k), lerp(.004, .17, k), lerp(.011, .34, k)], mid: [.0006, lerp(.003, .022, k), lerp(.008, .065, k)], dn: [.0003, .001, .003], ambUp: [.05, .12, .18], ambDn: [.01, .03, .05] }); shot(cam, [[0, 0, 0, 0, 8, 0, 0], [13, 0, 3, 0, 8, 3, 0]], t, 62, .02); return s; }; }

export const TIMELINE = [ // name, start, end (neighbours overlap by 1 s and dissolve)
  ['surface', 0, 11.5, surface], ['reef', 10.5, 25.5, reef], ['twilight', 24.5, 41, twilight], ['midnight', 40, 56, midnight], ['vents', 55, 68, vents], ['abyss', 67, 78, abyss], ['diagram', 77, 91, diagram], ['hadal', 90, 103.5, hadal], ['deep', 102.5, 120, deep], ['ending', 119, 132, ending],
];
export const DURATION = 132;
