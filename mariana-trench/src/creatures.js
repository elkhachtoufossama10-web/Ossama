// Every animal, plant, rock and machine in the film, built procedurally. Animals face +x.
import { THREE, sculpt, loftSDF, smin, smax, sdEll, sdCap, sdSph, grid, tube, merge, fin, xf, mat, raw, U, clamp, lerp, ss, spline, noise, fbm, rng } from './lib.js';
const DS = THREE.DoubleSide, PI = Math.PI;
const swimZ = (amp, k, w, x0, len) => `float a_=clamp((${x0}-p.x)/${len},0.,1.);float ph_=a_*${k}-uT*${w}+vI.w*6.283;float A_=${amp}*(.15+a_*a_);p.z+=A_*sin(ph_);float sl_=-(A_*cos(ph_)*${k}+${amp}*2.*a_*sin(ph_))/${len};n.x-=sl_*n.z;`;
/** Fin surface between a base polyline and a tip polyline; uv.y = 0 at the base. */
const finSheet = (base, tip, nu = 24, nv = 6, dat = [1, 0, 0, 0]) => grid(nu, nv, (u, v) => { const a = spline(base.map((p, i) => [i / (base.length - 1), ...p]), u), b = spline(tip.map((p, i) => [i / (tip.length - 1), ...p]), u); return a.map((q, i) => lerp(q, b[i], v)); }, dat);

/* ---------- reef fish (instanced) ---------- */
export function fishGeo(deep = .32, wid = .13) {
  const prof = [[0, .02], [.06, .38], [.2, .8], [.38, 1], [.6, .78], [.8, .38], [.92, .2], [1, .2]];
  const body = grid(14, 22, (u, v) => { const a = -u * PI * 2, k = spline(prof, v)[0], w = v > .85 ? k * (1 - (v - .85) * 5) : k; return [1 - v * 1.75, Math.sin(a) * k * deep, Math.cos(a) * w * wid]; }, (u, v) => [0, v, Math.sin(-u * PI * 2), 0]);
  const tail = finSheet([[-.72, -.05, 0], [-.72, .05, 0]], [[-1.15, -deep * 1.05, 0], [-.98, 0, 0], [-1.15, deep * 1.05, 0]], 12, 4);
  const dor = finSheet([[.35, deep * .93, 0], [-.05, deep * .85, 0], [-.45, deep * .35, 0]], [[.2, deep * 1.35, 0], [-.2, deep * 1.3, 0], [-.6, deep * .7, 0]], 12, 3);
  const an = finSheet([[-.05, -deep * .85, 0], [-.45, -deep * .35, 0]], [[-.2, -deep * 1.3, 0], [-.6, -deep * .7, 0]], 8, 3);
  const pec = s => finSheet([[.38, -.02, s * wid * .95], [.36, -.1, s * wid * .9]], [[.1, .05, s * wid * 2.1], [.12, -.2, s * wid * 1.9]], 6, 3);
  return merge([body, tail, dor, an, pec(1), pec(-1)]);
}
/** iDat = [r,g,b,seed]; stripes>0 adds bars. Path motion is done on the GPU: ellipse around the school centre. */
export const fishMat = (o = {}) => mat({
  side: DS, uniforms: { uOff: { value: new THREE.Vector3() }, uSpin: { value: 0 } }, decl: 'uniform vec3 uOff;uniform float uSpin;',
  vert: swimZ('.2', '4.2', (o.w || 9).toFixed(1), '1.', '2.1'),
  world: o.world || '',
  frag: `float eye=smoothstep(.05,.035,length(vec2(vO.x-.72,vO.y-.05)))*step(vD.x,.5);float ring=smoothstep(.075,.06,length(vec2(vO.x-.72,vO.y-.05)))*step(vD.x,.5);
alb=vI.rgb;float back=smoothstep(-.5,.9,vD.z);
if(vD.x<.5){alb=mix(mix(alb,vec3(.95),${(o.belly ?? .6).toFixed(2)}),alb*.55,back);${o.bars ? `float b=smoothstep(.45,.55,abs(fract(vO.x*1.55+.32)*2.-1.));alb=mix(alb,vec3(${o.bars}),b);` : ''}
vec2 sc=vec2(vO.x*26.,vO.y*30.);sc.y+=.5*mod(floor(sc.x),2.);float s=length(fract(sc)-.5);alb*=.86+.28*smoothstep(.55,.2,s);rough=${(o.rough ?? .35).toFixed(2)};}
else{alb=vI.rgb*1.1*(.65+.35*smoothstep(.2,.8,abs(fract(vU.x*14.)*2.-1.)));sss=.8;rough=.7;}
alb=mix(alb,vec3(.85,.8,.55),ring*.8);alb=mix(alb,vec3(.01),eye);if(eye>.5)rough=.1;`,
});

/* ---------- manta ray ---------- */
export function manta() {
  const wing = side => grid(56, 40, (u, v) => {
    const s = side * u, a = u, w = v < .5 ? v * 2 : (1 - v) * 2, c = w, top = v < .5 ? 1 : -1;
    const lead = 1.05 - 1.15 * Math.pow(a, 1.55) - .12 * Math.exp(-a * a * 60), trail = -1.0 + .1 * a - .42 * Math.sin(a * PI) * -.95 - .2 * Math.pow(a, 3);
    const x = lerp(lead, trail, c), th = (.30 * Math.exp(-a * a * 9) + .10 * (1 - a)) * Math.pow(Math.sin(Math.pow(c, .7) * PI), .8);
    return [x, top * th * (top > 0 ? 1 : .8), s * 2.5];
  }, (u, v) => [v < .5 ? 0 : 1, u, 0, 0]);
  const parts = [wing(1), wing(-1)];
  for (const s of [1, -1]) parts.push(tube([[.85, -.02, s * .34], [1.15, -.06, s * .42], [1.45, -.12, s * .36], [1.6, -.16, s * .26]], .1, .03, 12, 8, [0, 0, 0, 0]));
  parts.push(tube([[-.95, .02, 0], [-1.7, .05, 0], [-2.9, .0, 0]], .05, .006, 16, 6, [0, 0, 0, 0]));
  return new THREE.Mesh(merge(parts), mat({
    side: DS, vert: `float s_=abs(p.z)/2.5;float f_=.75*pow(s_,1.7);float ph=uT*1.7-s_*1.5+p.x*.35;p.y+=f_*sin(ph)+.12*s_;float g_=(1.275*pow(s_,.7)*sin(ph)-f_*1.5*cos(ph))/2.5*sign(p.z);n.z-=g_*n.y;p.z*=1.-.12*s_*abs(sin(ph));`,
    frag: `float m=fb(vO*3.);if(vD.x<.5){alb=mix(vec3(.022,.03,.042),vec3(.05,.06,.075),m);float sh=smoothstep(.12,.0,abs(vO.x-.45-abs(vO.z)*.35))*smoothstep(1.3,.4,abs(vO.z));alb=mix(alb,vec3(.5),sh*.6);}
else{alb=vec3(.78,.8,.8)*(.85+.2*m);float sp=smoothstep(.6,.66,vn(vO*vec3(7.,1.,7.)+3.));alb=mix(alb,vec3(.06),sp*smoothstep(1.4,.3,abs(vO.z)));alb=mix(alb,vec3(.1),smoothstep(.75,1.,vD.y));
for(int i=0;i<5;i++){float q=.35-float(i)*.13;alb*=1.-.8*smoothstep(.018,.006,abs(vO.x-q-abs(vO.z)*.25))*step(abs(abs(vO.z)-.27),.13);}}rough=.5;sss=.2;` }));
}

/* ---------- jellyfish ---------- */
export function jelly({ tint = [.35, .6, 1], glow = 1, tent = 26, len = 5, seed = 1 } = {}) {
  const g = new THREE.Group(), r = rng(seed), un = { uTint: { value: new THREE.Vector3(...tint) }, uGl: { value: glow }, uSd: { value: seed * 1.7 } };
  const pulse = `uniform float uSd;float pls(float y){float t=uT*2.1+uSd;return sin(t+y*.9)*.5+.5*sin(t*1.+y*.9-.6);}`;
  const bell = (sc, inner) => grid(72, 30, (u, v) => { const a = u * PI * 2, th = v * PI * .56, sl = 1 + (v > .8 ? .05 * (v - .8) / .2 * Math.cos(a * 16) : 0); return [Math.sin(th) * Math.cos(a) * sc * sl, Math.cos(th) * sc * .82 - (inner ? .06 : 0), Math.sin(th) * Math.sin(a) * sc * sl]; }, [inner, 0, 0, 0]);
  const bm = raw(`attribute vec4 dat;uniform float uT;${pulse}varying vec3 vN,vP;varying vec2 vU;varying float vI;void main(){vec3 p=position;float k=smoothstep(.8,-.2,p.y);float s=pls(0.)*k;p.xz*=1.-.2*s;p.y-=.1*s-.08*s*k;p.y+=.05*sin(uv.x*50.)*smoothstep(.85,1.,uv.y);vU=uv;vI=dat.x;vN=mat3(modelMatrix)*normal;vec4 w=modelMatrix*vec4(p,1.);vP=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`,
    `uniform vec3 uTint;uniform float uGl;varying vec3 vN,vP;varying vec2 vU;varying float vI;void main(){if(uShPass>.5)discard;vec3 V=normalize(uCam-vP);float f=1.-abs(dot(normalize(vN),V));float rad=pow(abs(cos(vU.x*50.265)),18.)*smoothstep(.15,.95,vU.y);
float rim=smoothstep(.93,.99,vU.y);vec3 c=uTint*(pow(f,2.4)*1.1+.06+rad*.28+rim*.9)*uGl;c+=uAmbUp*(.16+pow(f,2.)*.7);
float spots=smoothstep(.62,.8,vn(vec3(cos(vU.x*6.283)*5.,vU.y*11.,sin(vU.x*6.283)*5.)));c+=uTint*spots*.3*uGl;
if(vI>.5){float pet=smoothstep(.35,.0,abs(abs(sin(vU.x*12.566))*.55-vU.y+.1));c=mix(uTint.zxy*vec3(1.3,.6,1.),vec3(1.,.7,.8),.4)*pet*.7*uGl;}
gl_FragColor=vec4(c*exp(-uExt*length(vP-uCam)),1.);}`, { uniforms: un });
  g.add(new THREE.Mesh(merge([bell(1, 0), bell(.72, 1)]), bm));
  const strips = []; // dat = [angle, radius, phase, type]
  for (let i = 0; i < tent; i++) { const a = i / tent * PI * 2 + r() * .1, L = len * (.6 + r() * .6); strips.push(grid(1, 60, (u, v) => [(u - .5) * .022, -v * L, 0], [a, .96, r() * 6, 0])); }
  for (let i = 0; i < 5; i++) { const a = i / 5 * PI * 2, L = len * (.5 + r() * .2); strips.push(grid(6, 70, (u, v) => { const w = .3 * (1 - v * .75) * Math.sin(Math.min(1, v * 6 + .25) * PI / 2); return [(u - .5) * w, -v * L + .3, .07 * Math.sin(v * 60 + i) * (u - .5) * 2 * (1 - v)]; }, [a, .17, r() * 6, 1])); }
  const tm = raw(`attribute vec4 dat;uniform float uT;${pulse}varying vec3 vP;varying vec2 vU;varying float vK;void main(){vec3 p=position;vU=uv;vK=dat.w;float y=-p.y;float s=pls(-y*1.2);float R=dat.y*(1.-(1.-dat.w)*.2*s*exp(-y*.8))+(1.-dat.w)*.15*sin(y*.9-uT*1.4);
vec2 d=vec2(cos(dat.x),sin(dat.x)),e=vec2(-d.y,d.x);float am=min(y,3.)*.12;vec2 q=d*R+e*p.x+d*p.z+vec2(sin(y*1.3-uT*1.5+dat.z),cos(y*1.1-uT*1.25+dat.z*2.))*am;vec4 w=modelMatrix*vec4(q.x,p.y-.05,q.y,1.);vP=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`,
    `uniform vec3 uTint;uniform float uGl;varying vec3 vP;varying vec2 vU;varying float vK;void main(){if(uShPass>.5)discard;float f=1.-vU.y;vec3 c=mix(uTint*(.55+1.6*pow(abs(sin(vU.y*70.-uT*3.)),30.)),vec3(1.,.62,.72)*(.12+.35*pow(abs(vU.x*2.-1.),3.)+.1*sin(vU.y*150.)),vK)*f*uGl+uAmbUp*.3*f;gl_FragColor=vec4(c*.75*exp(-uExt*length(vP-uCam)),1.);}`, { uniforms: un });
  g.add(new THREE.Mesh(merge(strips), tm));
  g.traverse(o => { o.frustumCulled = false; o.layers.set(1); o.renderOrder = 20; }); return g;
}

/* ---------- sperm whale (16 units long) ---------- */
export function whale() {
  const body = loftSDF([[-7.6, .0, .1, .07], [-6.4, .0, .3, .17], [-4.6, .0, .72, .5], [-2, -.05, 1.2, 1.02], [1, 0, 1.45, 1.28], [3.4, .12, 1.42, 1.25], [5.6, .3, 1.24, 1.05], [7.2, .38, 1.08, .86], [7.85, .38, .8, .62], [8.05, .38, .3, .25]], 2.35);
  const f = (x, y, z) => {
    let d = body(x, y, z); const az = Math.abs(z);
    d = smin(d, sdEll(x + 3.1, y - 1.02, z, .85, .42, .16), .5);
    for (let i = 0; i < 4; i++) d = smin(d, sdEll(x + 4.3 + i * .7, y - .68 + i * .13, z, .28, .14, .1), .2);
    // flukes
    { const l = -6.75 - az * .42 - az * az * .06, t = -7.75 - az * .22 + .55 * Math.exp(-az * az * 9), th = .15 * clamp(1 - az / 2.6) + .02; d = smin(d, Math.max(Math.abs(y) - th * clamp(.25 + (l - x) * 2.2, .1, 1), x - l, t - x, az - 2.45) * .8, .25); }
    // flippers
    { const c = Math.cos(.55), s = Math.sin(.55), py = y + 1.0, pz = az - 1.05, a = pz * c - py * s, b = pz * s + py * c, X = x - 2.6 + a * .45; d = smin(d, sdEll(X, b, a - .5, .42, .1, .95), .2); }
    // jaw line + jaw
    d = smax(d, -sdCap(x, y, z, [2.4, -1.02, 0], [7.4, -.95, 0], .16, .3), .15);
    d = smin(d, sdCap(x, y, z, [1.8, -1.15, 0], [6.5, -1.5, 0], .34, .12), .12);
    return d;
  };
  const g = sculpt(f, [-8.6, -2.6, -2.8], [8.4, 2, 2.8], .085, null, 5);
  const m = new THREE.Mesh(g, mat({
    vert: `float a=clamp((3.-p.x)/11.,0.,1.);float ph=a*2.6-uT*1.25;float A=1.5*a*a;p.y+=A*sin(ph);n.x-=-(A*cos(ph)*2.6+3.*a*sin(ph))/11.*n.y;`,
    frag: `float az=abs(vO.z);float m=fb(vO*1.3);float wr=smoothstep(3.4,1.6,vO.x);
float w1=vn(vec3(vO.x*1.1+m*1.2,vO.y*5.5+m*3.,vO.z*2.));h=(abs(w1-.5)*.16)*wr+.02*fb2(vO*9.);
alb=mix(vec3(.10,.105,.115),vec3(.20,.205,.21),m);alb*=.8+.35*w1*wr;
float sc=smoothstep(.028,.0,abs(vn(vec3(vO.x*.8+vO.y*1.6,vO.y*.9-vO.x*.5,vO.z*.6))-.5))*smoothstep(.45,.65,vn(vO*.9+9.))*step(1.5,vO.x);alb=mix(alb,vec3(.42),sc*.6);
float jaw=smoothstep(-1.0,-1.2,vO.y)*smoothstep(2.4,3.6,vO.x);alb=mix(alb,vec3(.5,.49,.47),jaw*(.35+.4*m));alb=mix(alb,vec3(.35),smoothstep(-.6,-1.35,vO.y)*smoothstep(1.,-2.,vO.x)*smoothstep(.4,.7,m)*.6);
float e=length(vec2(vO.x-2.15,vO.y+.62));if(az>.7){alb*=1.-.85*smoothstep(.13,.07,e);h-=.05*smoothstep(.3,.1,e);rough=mix(rough,.15,smoothstep(.11,.08,e));}rough=min(rough,.58);`,
  })); m.frustumCulled = false; return m;
}

/* ---------- humpback anglerfish ---------- */
export function angler() {
  const g = new THREE.Group();
  const body = loftSDF([[-1.75, .08, .13, .05], [-1.35, .06, .2, .13], [-.8, .06, .5, .36], [-.2, .06, .9, .68], [.35, .08, 1.06, .84], [.8, .06, .98, .82], [1.15, 0, .74, .68], [1.4, -.05, .45, .45]], 2.1);
  const arc = (cx, cy, R, rz, tilt) => (x, y, z, th) => { const a = clamp(Math.atan2(z / rz, x - cx), -1.45, 1.45), px = cx + Math.cos(a) * R, pz = Math.sin(a) * R * rz, py = cy + tilt * Math.cos(a) * R; return Math.hypot(x - px, y - py, z - pz) - th; };
  const lo = arc(.72, -.42, .98, .78, .12), up = arc(.72, .42, .66, 1.02, -.02);
  const f = (x, y, z) => {
    let d = body(x, y, z);
    d = smin(d, sdEll(x - .98, y + .56, z, .74, .42, .68), .25);
    d = smax(d, -sdEll(x - 1.22, y + .02, z, .92, .42, .62), .12);
    d = smin(d, lo(x, y, z, .085), .1); d = smin(d, up(x, y, z, .085), .12);
    d = smin(d, sdEll(x - .78, y - .72, Math.abs(z) - .52, .2, .17, .14), .16);
    d = smin(d, sdCap(x, y, z, [.35, 1.0, 0], [.62, 1.2, 0], .12, .06), .2);
    d += .05 * (fbm(x * 3.5, y * 3.5, z * 3.5, 3) - .45) + .035 * Math.max(0, noise(x * 9, y * 9, z * 9) - .68) * -3;
    return d;
  };
  const M = mat({
    side: DS, vert: `float bx=clamp((.2-p.x)/2.,0.,1.);p.z+=.28*bx*bx*sin(uT*2.2-bx*2.);if(dat.x>.5&&dat.x<1.5)p.z+=.1*uv.y*sin(uT*3.+uv.x*5.);`,
    frag: `float m=fb(vO*4.);
if(vD.x<.5){alb=mix(vec3(.085,.052,.04),vec3(.26,.17,.125),m);float wt=smoothstep(.62,.75,vn(vO*9.));alb=mix(alb,vec3(.24,.17,.13),wt*.6);h=.05*m+.02*wt+.012*vn(vO*32.);
float mo=smoothstep(1.,.8,length((vO-vec3(1.22,-.02,0.))/vec3(.97,.5,.69)));alb=mix(alb,vec3(.10,.018,.016),mo);rough=.42;
vec3 e=vec3(vO.x-.86,vO.y-.76,abs(vO.z)-.63);float r=length(e);alb=mix(alb,vec3(.42,.5,.46),smoothstep(.115,.1,r));alb=mix(alb,vec3(.0),smoothstep(.06,.05,r));if(r<.115){rough=.08;h=0.;}}
else if(vD.x<1.5){float ry=smoothstep(.25,.75,abs(fract(vU.x*vD.y)*2.-1.));alb=mix(vec3(.05,.035,.03),vec3(.2,.13,.1),ry);h=ry*.02;sss=.7;}
else if(vD.x<2.5){alb=mix(vec3(.62,.58,.46),vec3(.92,.94,.88),vU.y);sss=.75;rough=.18;}
else {alb=vec3(.12,.08,.06);sss=.4;}`,
  });
  const parts = [sculpt(f, [-1.95, -1.35, -1.15], [2, 1.55, 1.15], .03, null, 4)], r = rng(4);
  const tooth = (p, q, w) => parts.push(tube([p, [(p[0] + q[0]) / 2 + .05, (p[1] + q[1]) / 2, (p[2] + q[2]) / 2 * 1.05], q], w, .003, 8, 6, [2, 0, 0, 0]));
  for (let i = 0; i < 13; i++) { const a = lerp(-1.3, 1.3, i / 12) + (r() - .5) * .12, L = (i % 4 === 1 ? .58 : i % 2 ? .3 : .15) * (.75 + r() * .5), x = .72 + Math.cos(a) * .98, z = Math.sin(a) * .98 * .78, y = -.42 + .12 * Math.cos(a) * .98 + .04; tooth([x, y, z], [x - .16 * L * Math.cos(a) * 1.5, y + L, z * (1 - .25 * L)], .018 + L * .034); }
  for (let i = 0; i < 11; i++) { const a = lerp(-1.25, 1.25, i / 10) + (r() - .5) * .14, L = (i % 3 === 0 ? .38 : .15) * (.75 + r() * .5), x = .72 + Math.cos(a) * .66, z = Math.sin(a) * .66 * 1.02, y = .38; tooth([x, y, z], [x + .03, y - L, z * (1 - .12 * L)], .016 + L * .034); }
  parts.push(finSheet([[-1.65, -.04, 0], [-1.7, .2, 0]], [[-2.45, -.55, 0], [-2.75, .1, 0], [-2.4, .75, 0]], 28, 8, [1, 8, 0, 0]));
  parts.push(finSheet([[-.75, .55, 0], [-1.35, .25, 0]], [[-1.05, 1.0, 0], [-1.75, .7, 0]], 20, 6, [1, 6, 0, 0]));
  parts.push(finSheet([[-.85, -.42, 0], [-1.35, -.12, 0]], [[-1.1, -.85, 0], [-1.7, -.5, 0]], 16, 6, [1, 5, 0, 0]));
  for (const s of [1, -1]) parts.push(finSheet([[-.1, -.1, s * .7], [-.15, -.4, s * .62]], [[-.65, .1, s * 1.15], [-.8, -.25, s * 1.2], [-.6, -.6, s * 1.0]], 20, 6, [1, 9, 0, 0]));
  const B = new THREE.Mesh(merge(parts), M); B.frustumCulled = false; g.add(B);
  // fishing rod + lure
  const uSw = { value: new THREE.Vector3() }, rod = tube([[.6, 1.12, 0], [.95, 1.75, 0], [1.6, 1.98, 0], [2.15, 1.62, 0], [2.3, 1.3, 0]], .04, .016, 40, 8, [3, 0, 0, 0]);
  const Lm = mat({ uniforms: { uSw }, decl: 'uniform vec3 uSw;', vert: `float k=dat.x>3.5?1.:uv.y*uv.y;p+=uSw*k;`, frag: `if(vD.x>3.5){alb=vec3(.6,.9,.95);emis=mix(vec3(.25,1.6,2.),vec3(3.,5.,5.),pow(max(dot(N,V),0.),2.))*(vD.y>.5?.25:1.);}else{alb=vec3(.16,.1,.08);sss=.4;}` });
  const bulb = xf(fin(new THREE.SphereGeometry(.11, 24, 16), [4, 0, 0, 0]), { p: [2.31, 1.2, 0], s: [1, 1.25, 1] }), fil = [];
  for (let i = 0; i < 7; i++) { const a = i / 7 * PI * 2; fil.push(tube([[2.31, 1.12, 0], [2.31 + Math.cos(a) * .12, 1.0, Math.sin(a) * .12], [2.31 + Math.cos(a) * .2, .82, Math.sin(a) * .2]], .012, .003, 10, 5, [4, 1, 0, 0])); }
  const R = new THREE.Mesh(merge([rod, bulb, ...fil]), Lm); R.frustumCulled = false; g.add(R);
  g.userData.lure = t => { uSw.value.set(.12 * Math.sin(t * 1.1), .1 * Math.sin(t * 1.7 + 1), .22 * Math.sin(t * .9)); g.updateMatrixWorld(); return new THREE.Vector3(2.31, 1.2, 0).add(uSw.value).applyMatrix4(g.matrixWorld); };
  return g;
}

/* ---------- dumbo octopus ---------- */
export function dumbo() {
  const R = [[-1.45, 1.42], [-1.2, 1.36], [-.8, 1.08], [-.4, .78], [0, .6], [.4, .5]];
  const f = (x, y, z) => {
    let d = sdEll(x + .05, y - .55, z, .62, .78, .6); const rho = Math.hypot(x, z), a = Math.atan2(z, x);
    const k = ss(.1, -1.3, y), rr = spline(R, clamp(y, -1.45, .4))[0] * (1 + .13 * k * Math.cos(a * 8)), rib = .05 + .075 * Math.pow(.5 + .5 * Math.cos(a * 8), 3) * k;
    d = smin(d, Math.max((Math.abs(rho - rr) - rib) * .75, y - .3, -1.32 - .07 * Math.cos(a * 8) - y), .22);
    const az = Math.abs(z), c = Math.cos(.5), s = Math.sin(.5), Y = y - .95, Z = az - .55, A = Z * c + Y * s, B = -Z * s + Y * c; d = smin(d, sdEll(x + .12, B, A - .28, .3, .055, .52), .16);
    d = smin(d, sdSph(x - .4, y - .3, az - .42, .17), .08); return d;
  };
  const m = new THREE.Mesh(sculpt(f, [-1.8, -1.6, -1.8], [1.8, 1.45, 1.8], .036, null, 4), mat({
    side: DS, vert: `float az=abs(p.z);float e=smoothstep(.55,1.2,az)*smoothstep(.55,.95,p.y);p.y+=e*(.42*sin(uT*2.6)+.1)+e*.12*sin(uT*2.6-p.x*5.);p.z*=1.-.08*e*(1.+sin(uT*2.6));
float k=smoothstep(.1,-1.3,p.y);float s=sin(uT*1.6+p.y*1.4);p.xz*=1.+.17*k*s;p.y-=.14*k*s;p.x-=.12*k*sin(uT*.8+p.y);`,
    frag: `float m=fb(vO*3.);alb=mix(vec3(.80,.27,.20),vec3(.90,.46,.34),m);alb=mix(alb,vec3(.72,.26,.24),smoothstep(-.6,-1.4,vO.y)*.6);if(!gl_FrontFacing)alb*=vec3(.75,.45,.45);
vec3 q=vec3(vO.x-.44,vO.y-.3,abs(vO.z)-.46);float r=length(q);alb=mix(alb,vec3(.015,.01,.02),smoothstep(.155,.14,r));if(r<.15)rough=.06;else{rough=.5;h=.02*fb2(vO*11.);}sss=.65;` }));
  m.frustumCulled = false; return m;
}

/* ---------- Mariana snailfish ---------- */
export function snailfish() {
  const body = loftSDF([[-1.9, .12, .03, .012], [-1.25, .1, .10, .05], [-.55, .06, .22, .14], [.1, .01, .40, .30], [.7, -.03, .47, .42], [1.12, -.05, .38, .38], [1.36, -.06, .17, .22], [1.44, -.07, .06, .1]], 2.1);
  const f = (x, y, z) => { let d = body(x, y, z); d = smax(d, -sdEll(x - 1.42, y + .13, z, .26, .022, .24), .03); d = smin(d, sdEll(x - .5, y + .24, z, .5, .2, .27), .2); return d; };
  const parts = [sculpt(f, [-2.45, -.6, -.5], [1.6, .55, .5], .024, null, 4)];
  const ribbon = s => finSheet([[.1, s * .33, 0], [-.6, .06 + s * .17, 0], [-1.3, .1 + s * .07, 0], [-1.9, .12, 0]], [[-.1, s * .42, 0], [-.75, .06 + s * .40, 0], [-1.45, .1 + s * .24, 0], [-2.2, .12 + s * .03, 0]], 70, 5, [1, 46, 0, 0]);
  parts.push(ribbon(1), ribbon(-1)); for (const s of [1, -1]) parts.push(finSheet([[.75, -.0, s * .32], [.7, -.25, s * .3]], [[.15, .12, s * .75], [.0, -.2, s * .85], [.25, -.5, s * .62]], 26, 7, [1, 15, 1, 0]));
  const m = new THREE.Mesh(merge(parts), mat({
    side: DS, vert: swimZ('.34', '5.', '4.2', '.9', '3.4') + `if(dat.z>.5)p.y+=uv.y*.14*sin(uT*3.+uv.x*3.);`,
    frag: `float m=fb(vO*4.);if(vD.x<.5){alb=mix(vec3(.93,.70,.68),vec3(.98,.86,.84),m);float org=smoothstep(.55,.1,length((vO-vec3(.45,-.16,0.))/vec3(1.1,.8,1.)));alb=mix(alb,vec3(.86,.34,.34),org*.6);
float seg=smoothstep(.3,.7,abs(fract(vO.x*9.+abs(vO.y)*3.)*2.-1.))*smoothstep(.0,-.6,vO.x);alb*=1.-.05*seg;vec3 e=vec3(vO.x-1.08,vO.y-.12,abs(vO.z)-.355);float r=length(e);alb=mix(alb,vec3(.01),smoothstep(.082,.068,r));rough=r<.07?.05:.3;sss=.9;h=.006*m;}
else{float ry=smoothstep(.2,.8,abs(fract(vU.x*vD.y)*2.-1.));alb=mix(vec3(.82,.60,.60),vec3(.95,.78,.78),.35+.5*ry)*(1.-.35*vU.y);sss=1.;rough=.5;}` }));
  m.frustumCulled = false; return m;
}

/* ---------- amphipods, sea cucumbers, small seabed life ---------- */
export function amphipod() {
  const P = []; for (let i = 0; i < 11; i++) { const a = lerp(-.5, 2.5, i / 10), r = .17 + .09 * Math.sin((i + 1) / 12 * PI); P.push(xf(fin(new THREE.SphereGeometry(1, 14, 10), [i / 10, 0, 0, 0]), { p: [Math.sin(a) * -.62 + .2 + (i > 7 ? -(i - 7) * .05 : 0), Math.cos(a) * .42, 0], r: [0, 0, a], s: [.15, r, r * .6] })); }
  for (const s of [1, -1]) {
    for (let i = 0; i < 7; i++) { const x = .38 - i * .15; P.push(tube([[x, .02, s * .08], [x + .1 - i * .05, -.26, s * .2], [x + .02 - i * .09, -.55 + (i % 2) * .08, s * .14]], .028, .008, 8, 5, [2, i, 0, 0])); }
    P.push(tube([[.5, .32, s * .05], [.85, .5, s * .16], [1.35, .42, s * .3]], .02, .004, 10, 5, [2, 9, 0, 0])); P.push(xf(fin(new THREE.SphereGeometry(.035, 8, 6), [3, 0, 0, 0]), { p: [.5, .24, s * .11] }));
  } return merge(P);
}
export const amphMat = () => mat({ uniforms: { uDt: { value: 0 } }, decl: 'uniform float uDt;', vert: `if(dat.x>1.5&&dat.x<2.5)p.x+=.06*uv.y*sin(uT*16.+dat.y*1.3+iDat.w*20.);p.y+=.03*sin(uT*8.+iDat.w*30.);`, world: `float th=uT*iDat.z+iDat.w*6.283;w.xyz+=vec3(sin(th)*iDat.x,abs(sin(th*1.7+1.))*iDat.y,cos(th*1.3)*iDat.x);`, frag: `alb=mix(vec3(.95,.66,.48),vec3(.92,.42,.26),smoothstep(.2,1.,vD.x)*.7);if(vD.x>2.5)alb=vec3(.02);sss=.8;rough=.3;` });
export function holothurian() {
  const b = loftSDF([[-1, .0, .1, .12], [-.8, 0, .24, .28], [0, 0, .32, .36], [.8, 0, .26, .3], [1.02, -.03, .1, .14]], 2.2), P = [sculpt((x, y, z) => b(x, y, z) + .02 * Math.sin(x * 14), [-1.2, -.45, -.5], [1.2, .45, .5], .035)];
  for (let i = 0; i < 9; i++) for (const s of [1, -1]) P.push(tube([[-.8 + i * .2, -.15, s * .22], [-.8 + i * .2, -.34, s * .3], [-.78 + i * .2, -.45, s * .3]], .055, .03, 6, 6));
  for (let i = 0; i < 4; i++) P.push(tube([[.4 - i * .3, .25, 0], [.35 - i * .32, .6, .03], [.2 - i * .36, .9, 0]], .05, .012, 10, 6)); return merge(P);
}
export const holoMat = () => mat({ vert: `p.y*=1.+.05*sin(uT*1.5+p.x*4.+vI.w*9.);`, frag: `float m=fb(vO*5.);alb=mix(vec3(.62,.38,.58),vec3(.9,.72,.84),m);sss=.9;rough=.3;` });

/* ---------- submersible ---------- */
export function sub() {
  const P = [], g = new THREE.Group(), lathe = (pts, dat, seg = 48) => xf(fin(new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(p[0], p[1])), seg), dat), { r: [0, 0, -PI / 2] });
  const hull = []; for (let i = 0; i <= 30; i++) { const u = i / 30, x = lerp(-1.75, 1.05, u); hull.push([spline([[0, .05], [.06, .28], [.3, .62], [.65, .72], [1, .62]], u)[0], x]); }
  P.push(lathe(hull, [0, 0, 0, 0])); P.push(xf(fin(new THREE.TorusGeometry(.63, .075, 12, 48), [2, 0, 0, 0]), { p: [1.05, 0, 0], r: [0, PI / 2, 0] }));
  P.push(xf(fin(new THREE.SphereGeometry(.6, 40, 24), [3, 0, 0, 0]), { p: [1.05, 0, 0] }));
  const box = (p, s, d, r) => P.push(xf(fin(new THREE.BoxGeometry(1, 1, 1), d), { p, s, r }));
  P.push(xf(fin(new THREE.CapsuleGeometry(.26, 1.2, 8, 20), [1, 0, 0, 0]), { p: [-.25, .72, 0], r: [0, 0, PI / 2], s: [.8, 1, 1.3] }));
  for (const s of [1, -1]) {
    P.push(xf(fin(new THREE.CapsuleGeometry(.13, 2.1, 8, 16), [2, 0, 0, 0]), { p: [-.1, -.82, s * .52], r: [0, 0, PI / 2] }));
    for (const x of [-.8, .5]) box([x, -.62, s * .47], [.09, .42, .07], [2, 0, 0, 0]);
    P.push(xf(fin(new THREE.TorusGeometry(.27, .055, 12, 32), [1, 0, 0, 0]), { p: [-1.05, .1, s * .92], r: [0, PI / 2, 0] })); P.push(xf(fin(new THREE.CylinderGeometry(.07, .05, .42, 12), [2, 0, 0, 0]), { p: [-1.05, .1, s * .92], r: [0, 0, PI / 2] })); box([-1.0, .1, s * .7], [.16, .06, .3], [2, 0, 0, 0]); box([-1.1, .1, s * .92], [.03, .46, .07], [2, 0, 0, 0]); box([-1.1, .1, s * .92], [.03, .07, .46], [2, 0, 0, 0]);
    for (const [x, y, z] of [[.95, .74, .3], [.95, -.68, .5]]) { P.push(xf(fin(new THREE.CylinderGeometry(.1, .08, .18, 16), [2, 0, 0, 0]), { p: [x, y, s * z], r: [0, 0, -PI / 2] })); P.push(xf(fin(new THREE.CircleGeometry(.082, 16), [4, 0, 0, 0]), { p: [x + .095, y, s * z], r: [0, PI / 2, 0] })); }
    P.push(tube([[.85, -.6, s * .3], [1.25, -.85, s * .36], [1.6, -.62, s * .3], [1.82, -.7, s * .28]], .045, .035, 20, 8, [2, 0, 0, 0]));
  }
  box([.95, .68, 0], [.07, .07, .85], [2, 0, 0, 0]); box([-1.45, .5, 0], [.45, .5, .05], [1, 0, 0, 0], [0, 0, .3]);
  // seat + pilot visible through the dome
  P.push(xf(fin(new THREE.SphereGeometry(.13, 16, 12), [5, 0, 0, 0]), { p: [1.12, .1, 0] })); P.push(xf(fin(new THREE.CapsuleGeometry(.16, .2, 6, 12), [6, 0, 0, 0]), { p: [1.06, -.2, 0] }));
  const geo = merge(P), M = mat({ side: DS, cut: `if(vD.x>2.5&&vD.x<3.5){if(uShPass>.5)discard;}`, frag: `
float gr=fb2(vO*5.);if(vD.x<.5){alb=vec3(.80,.82,.83)*(.9+.12*gr);float a=atan(vO.z,vO.y);h=-.012*(smoothstep(.02,.0,abs(fract(vO.x*1.4)-.5)*.7));alb*=1.-.35*smoothstep(.018,.0,abs(fract(vO.x*1.4)-.5)*.7);if(abs(vO.y+.05)<.085&&vO.x<.75)alb=vec3(.95,.42,.05);rough=.35;}
else if(vD.x<1.5){alb=vec3(.95,.45,.05)*(.9+.15*gr);rough=.35;}else if(vD.x<2.5){alb=vec3(.07,.075,.085);rough=.4;}
else if(vD.x<3.5){float f=pow(1.-abs(dot(N,V)),3.);if(vO.x<1.06)discard;alb=vec3(.02,.03,.04);rough=.05;emis=vec3(1.,.72,.38)*.22;alpha=.22+.6*f;}else if(vD.x<4.5){emis=vec3(7.,7.6,8.)*uLamp;}else if(vD.x<5.5){alb=vec3(.7,.5,.4);emis=vec3(.25,.16,.09);}else {alb=vec3(.1,.2,.4);emis=vec3(.03,.06,.12);}`, decl: 'uniform float uLamp;', uniforms: { uLamp: { value: 1 } }, transparent: true, depthWrite: true });
  const m = new THREE.Mesh(geo, M); m.renderOrder = 5; g.add(m); g.userData.mat = M; return g;
}

/* ---------- reef builders ---------- */
export function staghorn(seed, levels = 4, spread = .65) {
  const r = rng(seed), P = []; const grow = (p, d, L, w, k) => { const q = [p[0] + d[0] * L, p[1] + d[1] * L, p[2] + d[2] * L]; P.push(tube([p, [(p[0] + q[0]) / 2 + (r() - .5) * L * .2, (p[1] + q[1]) / 2, (p[2] + q[2]) / 2 + (r() - .5) * L * .2], q], w, w * (k ? .75 : .35), 6, 7, [1 - k / levels, 0, 0, 0])); if (!k) return; const n = 2 + (r() * 2 | 0); for (let i = 0; i < n; i++) { const a = r() * 6.283, s = spread * (.6 + r() * .7); let e = [d[0] + Math.cos(a) * s, d[1] + .28, d[2] + Math.sin(a) * s]; const l = Math.hypot(...e); grow(q, e.map(v => v / l), L * (.68 + r() * .25), w * .74, k - 1); } };
  for (let i = 0; i < 5; i++) { const a = i / 5 * 6.283 + r(); let d = [Math.cos(a) * .7, .75, Math.sin(a) * .7]; const l = Math.hypot(...d); grow([Math.cos(a) * .08, -.05, Math.sin(a) * .08], d.map(v => v / l), .38, .075, levels - 1); } return merge(P);
}
export function seaFan(seed) { const r = rng(seed), P = []; const grow = (p, a, L, w, k) => { const q = [p[0] + Math.sin(a) * L, p[1] + Math.cos(a) * L, (r() - .5) * .08]; P.push(tube([p, [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + .01, (p[2] + q[2]) / 2], q], w, w * .72, 4, 5, [k / 7, 0, 0, 0])); if (!k) return; for (const s of [-1, 1]) if (r() < .93) grow(q, a + s * (.2 + r() * .35), L * (.78 + r() * .16), w * .72, k - 1); }; grow([0, 0, 0], 0, .3, .045, 7); return merge(P); }
export const brain = seed => { const g = grid(48, 24, (u, v) => { const a = -u * PI * 2, t = v * PI * .6, d = 1 + .16 * (fbm(Math.cos(a) * Math.sin(t) * 1.6 + seed, Math.cos(t) * 1.6, Math.sin(a) * Math.sin(t) * 1.6) - .5) * 2; return [Math.sin(t) * Math.cos(a) * d, Math.cos(t) * .75 * d, Math.sin(t) * Math.sin(a) * d]; }); return g; };
export const table = seed => merge([grid(48, 16, (u, v) => { const a = -u * PI * 2, R = Math.sin(Math.min(1, v * 1.02) * PI) ** .5, rr = v < .5 ? v * 2 : (1 - v) * 2, e = 1 + .18 * Math.sin(a * 5 + seed) + .1 * Math.sin(a * 11 + seed * 2); return [Math.cos(a) * rr * e, .5 + (v < .5 ? .05 : -.02) + rr * rr * .12, Math.sin(a) * rr * e]; }, (u, v) => [v < .5 ? 1 : 0, 0, 0, 0]), tube([[0, -.1, 0], [.03, .2, 0], [0, .5, 0]], .2, .32, 8, 12)]);
export function sponge(seed) { const r = rng(seed), P = []; for (let i = 0; i < 6; i++) { const a = i / 6 * 6.283 + r(), R = .12 + r() * .16, H = .6 + r() * .9, w = .1 + r() * .06, lean = .25; P.push(xf(grid(18, 20, (u, v) => { const an = -u * PI * 2, o = v < .72, y = o ? v / .72 * H : H - (v - .72) / .28 * H * .5, q = (o ? w * (.8 + .35 * v) : w * .72) * (1 + .06 * Math.sin(y * 18)); return [Math.cos(an) * q, y, Math.sin(an) * q]; }, (u, v) => [v > .73 ? 1 : 0, v, 0, 0]), { p: [Math.cos(a) * R, -.05, Math.sin(a) * R], r: [Math.sin(a) * lean, 0, -Math.cos(a) * lean] })); } return merge(P); }
export function anemone(seed) { const r = rng(seed), P = []; for (let i = 0; i < 46; i++) { const a = i * 2.4, q = Math.sqrt(i / 46) * .5, L = .4 + r() * .25, o = q * 1.1; P.push(tube([[Math.cos(a) * q, 0, Math.sin(a) * q], [Math.cos(a) * (q + o * .3), L * .6, Math.sin(a) * (q + o * .3)], [Math.cos(a) * (q + o * .7), L, Math.sin(a) * (q + o * .7)]], .035, .028, 8, 6)); } return merge(P); }
const col = 'vec3 k=vI.rgb;';
export const coralMats = {
  stag: () => mat({ frag: col + `alb=mix(k*.75,mix(k,vec3(1.),.65),smoothstep(.72,1.,vD.x+vU.y*.12));h=.012*vn(vO*70.);sss=.4;rough=.8;` }),
  fan: () => mat({ side: DS, vert: `p.z+=.12*p.y*p.y*sin(uT*1.3+vI.w*6.+p.x*.8);p.x+=.05*p.y*p.y*sin(uT*.9+vI.w*9.);`, frag: col + `alb=k*(.8+.4*vn(vO*30.));sss=.6;` }),
  brain: () => mat({ frag: col + `vec3 q=vO*7.;q+=1.6*vec3(vn(q*.9),vn(q*.9+5.),vn(q*.9+9.));float g=abs(sin(q.x*2.2+sin(q.y*2.+q.z*1.7)*1.5));h=.035*g;alb=mix(k*.45,k*1.15,smoothstep(.15,.7,g));sss=.2;rough=.7;` }),
  table: () => mat({ side: DS, frag: col + `float g=vn(vO*26.);alb=mix(k*.55,k*1.2,g);float e=smoothstep(.72,1.05,length(vO.xz));alb=mix(alb,vec3(.95,.92,.85),e*.5*vD.x);h=.05*g;` }),
  sponge: () => mat({ side: DS, frag: col + `float g=fb2(vO*vec3(22.,9.,22.));alb=k*(.55+.8*g);if(vD.x>.5)alb*=.25;h=.03*g;sss=.35;` }),
  anem: () => mat({ vert: `float q=uv.y*uv.y;p.x+=.16*q*sin(uT*1.6+p.z*4.+vI.w*9.);p.z+=.13*q*cos(uT*1.3+p.x*4.+vI.w*9.);`, frag: col + `alb=mix(k*.5,k,vU.y);alb=mix(alb,vec3(.95,.8,1.),smoothstep(.86,.95,vU.y));sss=.8;rough=.5;` }),
};
