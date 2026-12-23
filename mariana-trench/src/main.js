// Frame renderer: shadow map -> HDR scene (4x MSAA) -> volumetric light -> bloom -> depth of field + grade -> typography.
import { THREE, U, GL_NOISE, GL_LIGHT, ss, clamp } from './lib.js';
import { TIMELINE, DURATION, VOL, LOOK, shadowCam } from './scenes.js';
import { drawHUD } from './hud.js';
const q = new URLSearchParams(location.search), W = +(q.get('w') || 1920), H = Math.round(W * 9 / 16);
const R = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' }); R.setSize(W, H); R.autoClear = true; R.outputColorSpace = THREE.LinearSRGBColorSpace; document.body.appendChild(R.domElement);
const HF = THREE.HalfFloatType, rt = (w, h, o = {}) => new THREE.WebGLRenderTarget(w, h, { type: HF, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false, ...o });
const main = rt(W, H, { samples: 4, depthBuffer: true, depthTexture: new THREE.DepthTexture(W, H, THREE.UnsignedIntType) });
const SM = 1536, sh = new THREE.WebGLRenderTarget(SM, SM, { depthTexture: new THREE.DepthTexture(SM, SM, THREE.UnsignedIntType) }); U.uShPx.value = 1 / SM;
const vw = W >> 1, vh = H >> 1, vol = rt(vw, vh), vol2 = rt(vw, vh), comp = [rt(W, H), rt(W, H)], B = [2, 4, 8, 16, 32, 64].map(k => [rt(Math.ceil(W / k), Math.ceil(H / k)), rt(Math.ceil(W / k), Math.ceil(H / k))]);
const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), qs = new THREE.Scene(), qc = new THREE.Camera(); quad.frustumCulled = false; qs.add(quad);
const pass = (fs, un = {}) => new THREE.ShaderMaterial({ uniforms: un, depthTest: false, depthWrite: false, blending: THREE.NoBlending, vertexShader: 'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: 'precision highp float;varying vec2 v;' + fs });
const run = (m, to) => { quad.material = m; R.setRenderTarget(to); R.render(qs, qc); };
const val = v => ({ value: v });

const volM = pass(GL_NOISE + GL_LIGHT + `uniform highp sampler2D tD;uniform mat4 uInv;uniform vec4 uV;uniform vec2 nf;
void main(){float z=texture2D(tD,v).r;vec4 w=uInv*vec4(vec3(v,z)*2.-1.,1.);vec3 P=w.xyz/w.w;vec3 rd=P-uCam;float D=length(rd);rd/=D;float far=min(D,uV.x>0.?44.:34.);
float j=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));vec3 sum=vec3(0);
if(uV.x>0.||uV.y>0.){const int N=30;float dt=far/float(N);for(int i=0;i<N;i++){float s=(float(i)+j)*dt;vec3 p=uCam+rd*s;vec3 T=exp(-uExt*s);
 if(uV.x>0.&&p.y<0.||uV.x>0.&&uShMode==0){vec2 g=p.xz-uSunDir.xz/uSunDir.y*p.y;float a=vn(vec3(g*.55,uT*.35)),b=vn(vec3(g*1.7+9.,uT*.6));float k=pow(a*.65+b*.35,5.)*7.;float sd=uShMode==1?shadowAt(p,.0016):1.;sum+=uSunC*T*k*sd*uV.x*dt*.028*(.35+1.4*pow(max(dot(rd,uSunDir)*.5+.5,0.),3.));}
 if(uV.y>0.){float d;vec3 L;float k=spotCone(p,d,L);if(k>0.){float sd=uShMode==2?shadowAt(p,.0004):1.;float du=.55+.9*vn(p*1.3+vec3(0.,uT*.2,0.));sum+=uSpC*T*exp(-uExt*d)*k*sd*du*uV.y*dt*.030/(1.+d*d*.06)*smoothstep(0.,.5,d);}}}}
if(uV.z>0.){for(int i=0;i<4;i++){if(uPL[i].w<=0.||uPL[i].w>3.)continue;vec3 o=uPL[i].xyz-uCam;float b=dot(o,rd),h=sqrt(max(dot(o,o)-b*b,.0025));float I=(atan((far-b)/h)+atan(b/h))/h;sum+=uPLc[i]*I*uV.z*.012*uPL[i].w*exp(-uExt*max(b,0.));}}
gl_FragColor=vec4(sum,nf.x*nf.y/(nf.y-z*(nf.y-nf.x)));}`, { ...U, tD: val(null), uInv: val(new THREE.Matrix4()), uV: val(new THREE.Vector4()), nf: val(new THREE.Vector2(.12, 420)) });
const blurV = pass(`uniform sampler2D t;uniform vec2 d;void main(){vec4 c=texture2D(t,v);vec3 s=c.rgb;float w=1.;for(int i=-3;i<=3;i++){if(i==0)continue;vec4 q=texture2D(t,v+d*float(i));float k=exp(-abs(q.a-c.a)*.6)*(1.-abs(float(i))*.18);s+=q.rgb*k;w+=k;}gl_FragColor=vec4(s/w,c.a);}`, { t: val(null), d: val(new THREE.Vector2()) });
const compM = pass(`uniform sampler2D t,tv;uniform highp sampler2D tD;uniform vec4 uF;uniform vec2 px,nf;uniform float ex;
float lin(float z){return nf.x*nf.y/(nf.y-z*(nf.y-nf.x));}float coc(float d){return clamp(abs(d-uF.x)/d*uF.y*6.5,0.,7.5);}
void main(){vec3 c=texture2D(t,v).rgb;if(uF.y>0.){float d0=lin(texture2D(tD,v).r),c0=coc(d0);float w=1.;for(int i=0;i<18;i++){float a=float(i)*2.39996,r=sqrt(float(i)+.5)/4.25;vec2 o=vec2(cos(a),sin(a))*r;vec2 u=v+o*px*max(c0,2.2);float d=lin(texture2D(tD,u).r),ci=coc(d);float R=r*max(c0,2.2);float k=smoothstep(R-1.,R+.5,d<d0?ci:min(ci,c0));c+=min(texture2D(t,u).rgb,vec3(6.))*k;w+=k;}c/=w;}
float D=lin(texture2D(tD,v).r);vec3 vs=vec3(0);float vw=1e-4;for(int i=0;i<4;i++){vec4 q=texture2D(tv,v+(vec2(mod(float(i),2.),i/2)*2.-1.)*px);float k=1./(.02+abs(q.a-D)/D);vs+=q.rgb*k;vw+=k;}
gl_FragColor=vec4((c+vs/vw)*ex,1.);}`, { t: val(null), tv: val(vol.texture), tD: val(main.depthTexture), uF: val(new THREE.Vector4()), px: val(new THREE.Vector2(1 / W, 1 / H).multiplyScalar(W / 1920)), nf: val(new THREE.Vector2()), ex: val(1) });
const mixM = pass(`uniform sampler2D a,b;uniform float k;void main(){vec3 x=texture2D(a,v).rgb,y=texture2D(b,v).rgb;gl_FragColor=vec4(mix(x,y,k),1.);}`, { a: val(null), b: val(null), k: val(0) });
const down = pass(`uniform sampler2D t;uniform vec2 px;uniform float th;void main(){vec3 s=vec3(0);for(int i=0;i<4;i++){vec2 o=vec2(i<2?-1.:1.,mod(float(i),2.)<.5?-1.:1.);s+=min(texture2D(t,v+o*px).rgb,vec3(14.));}s*=.25;if(th>0.){float l=max(s.r,max(s.g,s.b));s*=smoothstep(th*.4,th*1.6,l);}gl_FragColor=vec4(s,1.);}`, { t: val(null), px: val(new THREE.Vector2()), th: val(0) });
const up = pass(`uniform sampler2D t,lo;uniform vec2 px;void main(){vec3 s=vec3(0);for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)s+=texture2D(lo,v+vec2(i,j)*px).rgb*(i==0?2.:1.)*(j==0?2.:1.);gl_FragColor=vec4(texture2D(t,v).rgb+s/16.,1.);}`, { t: val(null), lo: val(null), px: val(new THREE.Vector2()) });
const cv = document.createElement('canvas'); cv.width = 1920; cv.height = 1080; const cx = cv.getContext('2d', { willReadFrequently: true }), hud = new THREE.CanvasTexture(cv); hud.generateMipmaps = false; hud.minFilter = THREE.LinearFilter; hud.premultiplyAlpha = true;
const grade = pass(`uniform sampler2D t,bl,hud;uniform float uT,bk,fade,dim;
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}float h(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
void main(){vec2 c=v-.5;float r2=dot(c,c);vec2 ca=c*r2*.0045;vec3 x=vec3(texture2D(t,v+ca).r,texture2D(t,v).g,texture2D(t,v-ca).b);x+=texture2D(bl,v).rgb*bk;x*=1.-r2*.75;x*=dim;x=aces(x*.92);x=pow(x,vec3(1./2.2));
x=mix(x,x*x*(3.-2.*x),.22);vec2 g=gl_FragCoord.xy;float n=h(g+fract(uT*7.13)*311.)+h(g+fract(uT*3.77)*173.)-1.;x+=n*.020*(1.-.5*x.g);x*=fade;vec4 o=texture2D(hud,v);x=x*(1.-o.a)+o.rgb;gl_FragColor=vec4(x+(h(g+9.)-.5)/255.,1.);}`, { t: val(null), bl: val(null), hud: val(hud), uT: val(0), bk: val(.1), fade: val(1), dim: val(1) });

const cam = new THREE.PerspectiveCamera(50, W / H, .12, 420); cam.layers.enable(1);
const built = {}, dummy = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); dummy.needsUpdate = true;
const get = i => built[i] ||= TIMELINE[i][3]();
function renderScene(i, t, out) {
  U.uT.value = t + 20; const s = get(i)(t - TIMELINE[i][1], cam); U.uCam.value.copy(cam.position); s.updateMatrixWorld();
  U.uShTex.value = dummy; if (shadowCam.cam) { const c = shadowCam.cam, m = U.uShMode.value; U.uShMode.value = 0; U.uShPass.value = 1; R.setRenderTarget(sh); R.render(s, c); U.uShPass.value = 0; U.uShMode.value = m; U.uShMat.value.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse); U.uShTex.value = sh.depthTexture; }
  R.setRenderTarget(main); R.render(s, cam);
  volM.uniforms.tD.value = main.depthTexture; volM.uniforms.uInv.value.multiplyMatrices(cam.matrixWorld, cam.projectionMatrixInverse); volM.uniforms.uV.value.set(VOL.shaft, VOL.spot, VOL.point, 0); run(volM, vol);
  for (const k of VOL.shaft || VOL.spot ? [1, 2] : []) { blurV.uniforms.t.value = vol.texture; blurV.uniforms.d.value.set(k / vw, 0); run(blurV, vol2); blurV.uniforms.t.value = vol2.texture; blurV.uniforms.d.value.set(0, k / vh); run(blurV, vol); }
  const u = compM.uniforms; u.t.value = main.texture; u.uF.value.set(LOOK.focus, LOOK.dof, 0, 0); u.nf.value.set(cam.near, cam.far); u.ex.value = LOOK.exposure; run(compM, out); return { bloom: LOOK.bloom };
}
window.DURATION = DURATION; window.R = R;
window.frame = async (t, skipHud) => {
  const act = TIMELINE.map((s, i) => i).filter(i => t >= TIMELINE[i][1] && t < TIMELINE[i][2]); if (!act.length) act.push(TIMELINE.length - 1);
  for (const k in built) if (+k < act[0]) delete built[k];
  const L = renderScene(act[0], t, comp[0]); let src = comp[0];
  if (act.length > 1) { renderScene(act[1], t, comp[1]); const a = TIMELINE[act[1]][1], b = TIMELINE[act[0]][2]; mixM.uniforms.a.value = comp[0].texture; mixM.uniforms.b.value = comp[1].texture; mixM.uniforms.k.value = ss(a, b, t); run(mixM, main2()); src = tmp; }
  let p = src; B.forEach(([d], i) => { down.uniforms.t.value = p.texture; down.uniforms.px.value.set(.5 / p.width, .5 / p.height); down.uniforms.th.value = i ? 0 : .55; run(down, d); p = d; });
  let lo = B[B.length - 1][0]; for (let i = B.length - 2; i >= 0; i--) { up.uniforms.t.value = B[i][0].texture; up.uniforms.lo.value = lo.texture; up.uniforms.px.value.set(1 / lo.width, 1 / lo.height); run(up, B[i][1]); lo = B[i][1]; }
  const dim = skipHud ? 1 : drawHUD(cx, t); if (skipHud) cx.clearRect(0, 0, 1920, 1080); hud.needsUpdate = true;
  const g = grade.uniforms; g.t.value = src.texture; g.bl.value = lo.texture; g.bk.value = .13 * L.bloom; g.uT.value = t; g.dim.value = dim; g.fade.value = ss(0, 1.4, t) * (1 - ss(DURATION - 1.6, DURATION - .2, t)); run(grade, null);
};
let tmp; const main2 = () => tmp ||= rt(W, H);
window.grab = async (t, url) => { await window.frame(t); const g = R.getContext(), a = new Uint8Array(W * H * 4); g.readPixels(0, 0, W, H, g.RGBA, g.UNSIGNED_BYTE, a); await fetch(url, { method: 'POST', body: a }); };
await Promise.all(['300 40px "Inter Display"', '500 40px "Inter Display"', '500 20px "JetBrains Mono"'].map(f => document.fonts.load(f))); window.ready = true;
