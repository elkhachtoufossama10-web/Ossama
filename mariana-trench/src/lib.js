// Core toolkit: noise, SDF sculpting (surface nets), geometry helpers, underwater material system.
import * as THREE from 'three';
export { THREE };

/* ---------- maths ---------- */
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const ss = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const rng = (s) => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const h3 = (x, y, z) => { let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(z, 1274126177) | 0; n = Math.imul(n ^ n >>> 13, 1274126177); return ((n ^ n >>> 16) >>> 0) / 4294967296; };
export function noise(x, y, z = 0) {
  const X = Math.floor(x), Y = Math.floor(y), Z = Math.floor(z); let u = x - X, v = y - Y, w = z - Z;
  u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); w = w * w * (3 - 2 * w);
  const L = lerp;
  return L(L(L(h3(X, Y, Z), h3(X + 1, Y, Z), u), L(h3(X, Y + 1, Z), h3(X + 1, Y + 1, Z), u), v),
    L(L(h3(X, Y, Z + 1), h3(X + 1, Y, Z + 1), u), L(h3(X, Y + 1, Z + 1), h3(X + 1, Y + 1, Z + 1), u), v), w);
}
export const fbm = (x, y, z = 0, o = 4) => { let a = .5, s = 0; for (let i = 0; i < o; i++) { s += a * noise(x, y, z); x = x * 2.03 + 11.3; y = y * 2.03 + 5.7; z = z * 2.03 + 3.1; a *= .5; } return s; };
export const ridge = (x, y, z = 0, o = 4) => { let a = .5, s = 0; for (let i = 0; i < o; i++) { const n = 1 - Math.abs(2 * noise(x, y, z) - 1); s += a * n * n; x = x * 2.1 + 7.3; y = y * 2.1 + 1.7; z = z * 2.1; a *= .5; } return s; };
/** Catmull-Rom through [[t, v...], ...]; clamps at the ends. */
export function spline(keys, t) {
  const n = keys.length; if (t <= keys[0][0]) return keys[0].slice(1); if (t >= keys[n - 1][0]) return keys[n - 1].slice(1);
  let i = 0; while (t > keys[i + 1][0]) i++;
  const k1 = keys[i], k2 = keys[i + 1], k0 = keys[Math.max(0, i - 1)], k3 = keys[Math.min(n - 1, i + 2)];
  const dt = k2[0] - k1[0], u = (t - k1[0]) / dt, out = [];
  for (let j = 1; j < k1.length; j++) {
    const m1 = i === 0 ? 0 : (k2[j] - k0[j]) / (k2[0] - k0[0]) * dt, m2 = i + 2 >= n ? 0 : (k3[j] - k1[j]) / (k3[0] - k1[0]) * dt;
    const u2 = u * u, u3 = u2 * u;
    out.push((2 * u3 - 3 * u2 + 1) * k1[j] + (u3 - 2 * u2 + u) * m1 + (-2 * u3 + 3 * u2) * k2[j] + (u3 - u2) * m2);
  } return out;
}

/* ---------- SDF primitives ---------- */
export const smin = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * .25; };
export const smax = (a, b, k) => -smin(-a, -b, k);
export const sdSph = (x, y, z, r) => Math.hypot(x, y, z) - r;
export const sdEll = (x, y, z, a, b, c) => { const k0 = Math.hypot(x / a, y / b, z / c), k1 = Math.hypot(x / a / a, y / b / b, z / c / c); return k1 < 1e-6 ? -Math.min(a, b, c) : k0 * (k0 - 1) / k1; };
export const sdCap = (x, y, z, a, b, r1, r2 = r1) => { const dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2], px = x - a[0], py = y - a[1], pz = z - a[2]; const h = clamp((px * dx + py * dy + pz * dz) / (dx * dx + dy * dy + dz * dz)); return Math.hypot(px - dx * h, py - dy * h, pz - dz * h) - lerp(r1, r2, h); };
/** Body lofted along x. keys: [x, centreY, halfHeight, halfWidth]; e = superellipse exponent. */
export function loftSDF(keys, e = 2) {
  const N = 256, x0 = keys[0][0], x1 = keys[keys.length - 1][0], tab = [];
  for (let i = 0; i <= N; i++) tab.push(spline(keys, lerp(x0, x1, i / N)));
  return (x, y, z) => {
    const cx = clamp(x, x0, x1), f = (cx - x0) / (x1 - x0) * N, i = Math.min(N - 1, f | 0), u = f - i, a = tab[i], b = tab[i + 1];
    const cy = lerp(a[0], b[0], u), h = Math.max(.004, lerp(a[1], b[1], u)), w = Math.max(.004, lerp(a[2], b[2], u));
    const k = Math.pow(Math.pow(Math.abs(y - cy) / h, e) + Math.pow(Math.abs(z) / w, e), 1 / e);
    const d = (k - 1) * Math.min(h, w) ; const ox = Math.abs(x - cx);
    return ox > 0 ? Math.hypot(Math.max(d, 0), ox) + Math.min(d, 0) * .0 : d;
  };
}

/* ---------- surface nets mesher ---------- */
/** f(x,y,z)->distance; col(x,y,z,nx,ny,nz)->[a,b,c,d] stored as the `dat` attribute. AO is baked from the field. */
export function sculpt(f, min, max, h, col = null, aoScale = 6) {
  const nx = Math.ceil((max[0] - min[0]) / h) + 1, ny = Math.ceil((max[1] - min[1]) / h) + 1, nz = Math.ceil((max[2] - min[2]) / h) + 1;
  const V = new Float32Array(nx * ny * nz), B = 4, id = (i, j, k) => i + nx * (j + ny * k);
  for (let k = 0; k < nz; k += B) for (let j = 0; j < ny; j += B) for (let i = 0; i < nx; i += B) {
    const c = f(min[0] + (i + 1.5) * h, min[1] + (j + 1.5) * h, min[2] + (k + 1.5) * h), far = Math.abs(c) > h * B * 1.7;
    for (let c2 = k; c2 < Math.min(nz, k + B); c2++) for (let b = j; b < Math.min(ny, j + B); b++) for (let a = i; a < Math.min(nx, i + B); a++)
      V[id(a, b, c2)] = far ? c : f(min[0] + a * h, min[1] + b * h, min[2] + c2 * h);
  }
  const idx = new Int32Array(nx * ny * nz).fill(-1), P = [], N = [], A = [], D = [], I = [];
  for (let k = 0; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    let m = 0, sx = 0, sy = 0, sz = 0, c = 0; const v = [];
    for (let q = 0; q < 8; q++) { const d = V[id(i + (q & 1), j + (q >> 1 & 1), k + (q >> 2))]; v.push(d); if (d < 0) m |= 1 << q; }
    if (m === 0 || m === 255) continue;
    for (let q = 0; q < 8; q++) for (let ax = 1; ax < 8; ax <<= 1) { if (q & ax) continue; const r = q | ax, a = v[q], b = v[r]; if ((a < 0) === (b < 0)) continue; const t = a / (a - b); sx += (q & 1) + (ax === 1 ? t : 0); sy += (q >> 1 & 1) + (ax === 2 ? t : 0); sz += (q >> 2) + (ax === 4 ? t : 0); c++; }
    const x = min[0] + (i + sx / c) * h, y = min[1] + (j + sy / c) * h, z = min[2] + (k + sz / c) * h, e = h * .6;
    let gx = f(x + e, y, z) - f(x - e, y, z), gy = f(x, y + e, z) - f(x, y - e, z), gz = f(x, y, z + e) - f(x, y, z - e); const l = Math.hypot(gx, gy, gz) || 1; gx /= l; gy /= l; gz /= l;
    let ao = 0; for (let s = 1; s <= 4; s++) { const q = s * h * aoScale * .5; ao += (q - f(x + gx * q, y + gy * q, z + gz * q)) / q / (s + .5); }
    idx[id(i, j, k)] = P.length / 3; P.push(x, y, z); N.push(gx, gy, gz); A.push(clamp(1 - ao * .62, .08)); const cc = col ? col(x, y, z, gx, gy, gz) : [0, 0, 0, 0]; D.push(cc[0], cc[1] || 0, cc[2] || 0, cc[3] || 0);
  }
  const quad = (a, b, c, d, flip) => { if (a < 0 || b < 0 || c < 0 || d < 0) return; flip ? I.push(a, c, b, a, d, c) : I.push(a, b, c, a, c, d); };
  for (let k = 1; k < nz - 1; k++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) {
    const s = V[id(i, j, k)] < 0;
    if (s !== V[id(i + 1, j, k)] < 0) quad(idx[id(i, j - 1, k - 1)], idx[id(i, j, k - 1)], idx[id(i, j, k)], idx[id(i, j - 1, k)], !s);
    if (s !== V[id(i, j + 1, k)] < 0) quad(idx[id(i - 1, j, k - 1)], idx[id(i - 1, j, k)], idx[id(i, j, k)], idx[id(i, j, k - 1)], !s);
    if (s !== V[id(i, j, k + 1)] < 0) quad(idx[id(i - 1, j - 1, k)], idx[id(i, j - 1, k)], idx[id(i, j, k)], idx[id(i - 1, j, k)], !s);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
  g.setAttribute('ao', new THREE.Float32BufferAttribute(A, 1)); g.setAttribute('dat', new THREE.Float32BufferAttribute(D, 4)); g.setIndex(I);
  return fin(g);
}

/* ---------- geometry helpers ---------- */
/** Make every geometry carry the full attribute set the uber-shader expects. */
export function fin(g, dat = null) {
  const n = g.attributes.position.count;
  if (!g.attributes.normal) g.computeVertexNormals();
  if (!g.attributes.uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(n * 2), 2));
  if (!g.attributes.ao) g.setAttribute('ao', new THREE.BufferAttribute(new Float32Array(n).fill(1), 1));
  if (!g.attributes.dat || dat) { const a = new Float32Array(n * 4); if (dat) for (let i = 0; i < n; i++) a.set(dat, i * 4); g.setAttribute('dat', new THREE.BufferAttribute(a, 4)); }
  if (!g.index) g.setIndex([...Array(n).keys()]);
  return g;
}
export function merge(list) {
  const keys = { position: 3, normal: 3, uv: 2, ao: 1, dat: 4 }, out = new THREE.BufferGeometry(), I = []; let off = 0;
  for (const g of list) { fin(g); for (const i of g.index.array) I.push(i + off); off += g.attributes.position.count; }
  for (const k in keys) { const a = new Float32Array(off * keys[k]); let o = 0; for (const g of list) { a.set(g.attributes[k].array, o); o += g.attributes[k].array.length; } out.setAttribute(k, new THREE.BufferAttribute(a, keys[k])); }
  out.setIndex(I); return out;
}
/** Parametric grid: fn(u,v)->[x,y,z] ; optional ao/dat callbacks. */
export function grid(nu, nv, fn, dat = null) {
  const P = [], U = [], I = [], D = [];
  for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const u = i / nu, v = j / nv; P.push(...fn(u, v)); U.push(u, v); D.push(...(dat ? (typeof dat === 'function' ? dat(u, v) : dat) : [0, 0, 0, 0])); }
  for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * (nu + 1) + i, b = a + 1, c = a + nu + 1, d = c + 1; I.push(a, d, b, a, c, d); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('dat', new THREE.Float32BufferAttribute(D, 4)); g.setIndex(I); g.computeVertexNormals(); return fin(g);
}
/** Tapered tube through points. */
export function tube(pts, r0, r1, seg = 24, rad = 8, dat = null) {
  const c = new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p))), F = c.computeFrenetFrames(seg, false);
  const cs = Array.from({ length: seg + 1 }, (_, i) => c.getPointAt(i / seg));
  return grid(rad, seg, (u, v) => { const i = Math.round(v * seg), a = -u * Math.PI * 2, r = typeof r0 === 'function' ? r0(v) : lerp(r0, r1, v), n = F.normals[i], b = F.binormals[i], q = cs[i], ca = Math.cos(a) * r, sa = Math.sin(a) * r; return [q.x + n.x * ca + b.x * sa, q.y + n.y * ca + b.y * sa, q.z + n.z * ca + b.z * sa]; }, dat);
}
export const xf = (g, { p = [0, 0, 0], r = [0, 0, 0], s = 1 } = {}) => { const m = new THREE.Matrix4().compose(new THREE.Vector3(...p), new THREE.Quaternion().setFromEuler(new THREE.Euler(...r)), Array.isArray(s) ? new THREE.Vector3(...s) : new THREE.Vector3(s, s, s)); g.applyMatrix4(m); return g; };
export function instanced(geo, mat, items) { // items: {p,r,s,d:[4]}
  const g = geo.clone(), m = new THREE.InstancedMesh(g, mat, items.length), M = new THREE.Matrix4(), D = new Float32Array(items.length * 4);
  items.forEach((it, i) => { M.compose(new THREE.Vector3(...it.p), new THREE.Quaternion().setFromEuler(new THREE.Euler(...(it.r || [0, 0, 0]), 'YXZ')), Array.isArray(it.s) ? new THREE.Vector3(...it.s) : new THREE.Vector3(it.s || 1, it.s || 1, it.s || 1)); m.setMatrixAt(i, M); D.set(it.d || [0, 0, 0, 0], i * 4); });
  g.setAttribute('iDat', new THREE.InstancedBufferAttribute(D, 4)); m.frustumCulled = false; return m;
}
export function terrain(w, d, nx, nz, hf) {
  const g = grid(nx, nz, (u, v) => { const x = (u - .5) * w, z = (v - .5) * d; return [x, hf(x, z), z]; });
  const p = g.attributes.position, ao = g.attributes.ao; // cheap cavity AO from the laplacian of the height field
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), y = p.getY(i), e = w / nx * 3; const l = (hf(x + e, z) + hf(x - e, z) + hf(x, z + e) + hf(x, z - e)) / 4 - y; ao.setX(i, clamp(1 - l / e * 1.1, .25, 1.15)); }
  return g;
}

/* ---------- shared uniforms ---------- */
const V3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const U = {
  uT: { value: 0 }, uCam: { value: V3() }, uExt: { value: V3() }, uFogUp: { value: V3() }, uFogMid: { value: V3() }, uFogDn: { value: V3() },
  uSunDir: { value: V3(0, 1, 0) }, uSunC: { value: V3() }, uAmbUp: { value: V3() }, uAmbDn: { value: V3() }, uCaus: { value: 0 },
  uPL: { value: [0, 1, 2, 3].map(() => new THREE.Vector4()) }, uPLc: { value: [0, 1, 2, 3].map(() => V3()) },
  uSpP: { value: V3() }, uSpD: { value: V3(1, 0, 0) }, uSpC: { value: V3() }, uSpCos: { value: new THREE.Vector2(.9, .8) },
  uShMat: { value: new THREE.Matrix4() }, uShTex: { value: null }, uShMode: { value: 0 }, uShPass: { value: 0 }, uShPx: { value: 1 / 1536 },
};
export const GL_NOISE = /* glsl */`
float h31(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float vn(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fb(vec3 p){return .5*vn(p)+.27*vn(p*2.03+7.1)+.15*vn(p*4.1+3.3)+.08*vn(p*8.3+1.7);}
float fb2(vec3 p){return .64*vn(p)+.36*vn(p*2.03+7.1);}
float caustic(vec2 q,float t){vec2 p=mod(q,6.2831853)-250.;vec2 i=p;float c=1.;
 for(int n=0;n<4;n++){float s=t*(1.-3.5/float(n+1));i=p+vec2(cos(s-i.x)+sin(s+i.y),sin(s-i.y)+cos(s+i.x));c+=1./length(vec2(p.x/(sin(i.x+s)/.005),p.y/(cos(i.y+s)/.005)));}
 c/=4.;c=1.17-pow(c,1.4);return pow(abs(c),8.);}`;
export const GL_LIGHT = /* glsl */`
uniform float uT,uCaus,uShPass,uShPx;uniform int uShMode;
uniform vec3 uCam,uExt,uFogUp,uFogMid,uFogDn,uSunDir,uSunC,uAmbUp,uAmbDn,uSpP,uSpD,uSpC;uniform vec2 uSpCos;
uniform vec4 uPL[4];uniform vec3 uPLc[4];uniform mat4 uShMat;uniform highp sampler2D uShTex;
vec3 waterCol(vec3 rd){float y=rd.y;vec3 c=y>0.?mix(uFogMid,uFogUp,pow(y,.75)):mix(uFogMid,uFogDn,pow(-y,.55));
 float s=max(dot(rd,uSunDir),0.);return c+uSunC*(pow(s,6.)*.10+pow(s,40.)*.16);}
float shadowAt(vec3 P,float bias){if(uShMode==0)return 1.;vec4 q=uShMat*vec4(P,1.);if(q.w<=0.)return 1.;vec3 s=q.xyz/q.w*.5+.5;
 if(any(lessThan(s.xy,vec2(0)))||any(greaterThan(s.xy,vec2(1)))||s.z>1.)return 1.;return step(s.z-bias,texture2D(uShTex,s.xy).r);}
float shadowSoft(vec3 P){if(uShMode==0)return 1.;vec4 q=uShMat*vec4(P,1.);if(q.w<=0.)return 1.;vec3 s=q.xyz/q.w*.5+.5;
 if(any(lessThan(s.xy,vec2(0)))||any(greaterThan(s.xy,vec2(1)))||s.z>1.)return 1.;float b=uShMode==2?.0004:.0016,a=0.;
 for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)a+=step(s.z-b,texture2D(uShTex,s.xy+vec2(i,j)*uShPx*1.4).r);return a/9.;}
float spotCone(vec3 P,out float d,out vec3 L){L=uSpP-P;d=length(L);L/=d;return smoothstep(uSpCos.y,uSpCos.x,dot(-L,uSpD));}
vec3 lit(vec3 P,vec3 N,vec3 V,vec3 alb,float rough,float sss,float ao){
 vec3 c=alb*mix(uAmbDn,uAmbUp,.5+.5*N.y)*ao;float gl=exp2(9.*(1.-rough)+1.);float fr=pow(1.-max(dot(N,V),0.),4.);
 float sh=uShMode==2?1.:shadowSoft(P);
 float w=dot(N,uSunDir),nl=mix(max(w,0.),(w+.7)/1.7,sss);nl=max(nl,0.);
 if(uSunC.g>.001){float ca=1.;if(uCaus>0.)ca=mix(1.,.55+3.2*caustic((P.xz-uSunDir.xz/uSunDir.y*P.y)*.55,uT*.8),uCaus*smoothstep(-.1,.5,N.y));
  c+=alb*uSunC*nl*sh*ca*mix(ao,1.,.5);c+=uSunC*sh*pow(max(dot(N,normalize(uSunDir+V)),0.),gl)*(1.-rough)*.5;}
 for(int i=0;i<4;i++){if(uPL[i].w<=0.)continue;vec3 L=uPL[i].xyz-P;float d=length(L);L/=d;float at=1./(1.+d*d/(uPL[i].w*uPL[i].w));at*=at*.5+.5;
  float n2=dot(N,L),m=max(mix(max(n2,0.),(n2+.8)/1.8,sss),0.);vec3 e=uPLc[i]*at*exp(-uExt*d);c+=alb*e*m*mix(ao,1.,.3)+e*pow(max(dot(N,normalize(L+V)),0.),gl)*(1.-rough)*.6;}
 if(uSpC.r+uSpC.b>.001){float d;vec3 L;float k=spotCone(P,d,L);if(k>0.){float n2=dot(N,L),m=max(mix(max(n2,0.),(n2+.6)/1.6,sss),0.);
  vec3 e=uSpC*k*exp(-uExt*d)/(1.+d*d*.012);if(uShMode==2)e*=shadowSoft(P);c+=alb*e*m*mix(ao,1.,.3)+e*pow(max(dot(N,normalize(L+V)),0.),gl)*(1.-rough)*.5;}}
 return c+waterCol(reflect(-V,N))*fr*(1.-rough)*.6*ao;}
vec3 fogIt(vec3 c,vec3 P){vec3 r=P-uCam;float d=length(r);vec3 T=exp(-uExt*d);return c*T+waterCol(r/d)*(1.-T);}`;

/** Uber material. o.vert mutates p,n (object space); o.frag sets alb,rough,sss,emis,h(bump),ao,alpha. */
export function mat(o = {}) {
  const m = new THREE.ShaderMaterial({
    uniforms: { ...U, ...(o.uniforms || {}) }, side: o.side ?? THREE.FrontSide, transparent: !!o.transparent, depthWrite: o.depthWrite ?? !o.transparent, blending: o.blending ?? THREE.NormalBlending,
    vertexShader: `attribute float ao;attribute vec4 dat;
#ifdef USE_INSTANCING
attribute vec4 iDat;
#endif
uniform float uT;varying vec3 vP,vN,vO;varying vec2 vU;varying float vA;varying vec4 vD,vI;${GL_NOISE}${o.decl || ''}
void main(){vec3 p=position,n=normal;vD=dat;vA=ao;vU=uv;vO=position;vI=vec4(0);
#ifdef USE_INSTANCING
vI=iDat;mat4 M=modelMatrix*instanceMatrix;
#else
mat4 M=modelMatrix;
#endif
${o.vert || ''}
vec4 w=M*vec4(p,1.);vN=mat3(M)*n;${o.world || ''}vP=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`,
    fragmentShader: `precision highp float;varying vec3 vP,vN,vO;varying vec2 vU;varying float vA;varying vec4 vD,vI;${GL_NOISE}${GL_LIGHT}${o.decl || ''}
void main(){vec3 N=normalize(vN);if(!gl_FrontFacing)N=-N;vec3 V=normalize(uCam-vP);vec3 alb=vec3(.5),emis=vec3(0);float rough=.75,sss=0.,h=0.,ao=vA,alpha=1.,bump=1.;
${o.cut || ''}
if(uShPass>.5){gl_FragColor=vec4(1);return;}
${o.frag || ''}
#ifndef NOBUMP
{vec3 dx=dFdx(vP),dy=dFdy(vP);vec3 r1=cross(dy,N),r2=cross(N,dx);float det=dot(dx,r1);vec2 dh=clamp(vec2(dFdx(h),dFdy(h)),-.5,.5);vec3 g=sign(det)*(dh.x*r1+dh.y*r2);N=normalize(max(abs(det),1e-9)*N-g*bump);}
#endif
vec3 C_=lit(vP,N,V,alb,rough,sss,ao)+emis;gl_FragColor=vec4(fogIt(C_,vP),alpha);}`,
  });
  if (!('h' in o) && !/\bh\s*[+=]/.test(o.frag || '')) m.defines = { NOBUMP: 1 };
  return m;
}
/** Fully custom material that still gets the shared uniforms + lighting library. */
export const raw = (vs, fs, o = {}) => new THREE.ShaderMaterial({ uniforms: { ...U, ...(o.uniforms || {}) }, vertexShader: GL_NOISE + vs, fragmentShader: 'precision highp float;' + GL_NOISE + GL_LIGHT + fs, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, ...o.p });

/** Marine snow: an infinite wrapped box of motes lit by every light in the scene. */
export function snow(n, box, size, o = {}) {
  const r = rng(o.seed || 7), P = new Float32Array(n * 3), S = new Float32Array(n * 2); for (let i = 0; i < n; i++) { P.set([r() * box, r() * box, r() * box], i * 3); S.set([.35 + Math.pow(r(), 5) * 2.2, r()], i * 2); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('s', new THREE.BufferAttribute(S, 2));
  const m = raw(`attribute vec2 s;uniform vec3 uCam,uVel;uniform float uT,uBox,uSize;varying vec3 vP;varying float vA,vS;
void main(){vec3 q=position+uVel*uT*(.6+.8*s.y)+.25*vec3(sin(uT*.5+s.y*40.),sin(uT*.37+s.y*70.),cos(uT*.43+s.y*55.));q=mod(q-uCam,uBox)-uBox*.5+uCam;vP=q;vec4 v=viewMatrix*vec4(q,1.);gl_Position=projectionMatrix*v;
float d=length(v.xyz);float px=uSize*s.x*1080./max(d,.05);vS=s.y;gl_PointSize=clamp(px,1.6,64.);vA=min(1.,px*px/2.6)*smoothstep(uBox*.5,uBox*.3,d)*smoothstep(.25,1.1,d)/(1.+max(px-10.,0.)*.16);}`,
    `uniform float uGain;varying vec3 vP;varying float vA,vS;void main(){vec2 q=gl_PointCoord*2.-1.;float r=length(q);if(r>1.||uShPass>.5)discard;float a=smoothstep(1.,.35,r)*vA;
vec3 V=normalize(uCam-vP);vec3 c=lit(vP,V,V,vec3(.75,.85,.9),1.,1.,1.)*uGain;float d=length(vP-uCam);gl_FragColor=vec4(c*exp(-uExt*d)*a,1.);}`,
    { uniforms: { uVel: { value: V3(...(o.vel || [.04, -.12, .02])) }, uBox: { value: box }, uSize: { value: size }, uGain: { value: o.gain || 1 } } });
  const p = new THREE.Points(g, m); p.frustumCulled = false; p.renderOrder = 50; p.layers.set(1); return p;
}
/** Soft glowing sprites (light sources, bioluminescence). items: {p,s,c} */
export function glows(items) {
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(items.flatMap(i => i.p), 3)); g.setAttribute('col', new THREE.Float32BufferAttribute(items.flatMap(i => i.c), 3)); g.setAttribute('s', new THREE.Float32BufferAttribute(items.map(i => i.s), 1));
  const m = raw(`attribute vec3 col;attribute float s;varying vec3 vC,vP;void main(){vC=col;vec4 w=modelMatrix*vec4(position,1.);vP=w.xyz;vec4 v=viewMatrix*w;gl_Position=projectionMatrix*v;gl_PointSize=clamp(s*1080./-v.z,1.5,900.);}`,
    `uniform float uK;varying vec3 vC,vP;void main(){float r=length(gl_PointCoord*2.-1.);if(r>1.)discard;float a=pow(1.-r,3.)+.9*smoothstep(.22,.05,r);gl_FragColor=vec4(vC*a*uK*exp(-uExt*length(vP-uCam)*.7),1.);}`, { uniforms: { uK: { value: 1 } } });
  const p = new THREE.Points(g, m); p.frustumCulled = false; p.layers.set(1); p.renderOrder = 60; return p;
}
