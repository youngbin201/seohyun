// Frame pipeline: shadow maps -> multisampled HDR scene -> bloom -> grade.
import * as THREE from '../vendor/three.module.js';
import { U, depthMaterial } from './shading.js';

const FS = /* glsl */`varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }`;
const quad = (frag, uniforms) => new THREE.ShaderMaterial({ uniforms, vertexShader: FS, fragmentShader: frag, depthTest: false, depthWrite: false, toneMapped: false });

export class ShadowPass {
  constructor(size, half) {
    this.cam = new THREE.OrthographicCamera(-half, half, half, -half, 0.05, 6);
    this.rt = new THREE.WebGLRenderTarget(size, size, { depthBuffer: true, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false });
    const d = new THREE.DepthTexture(size, size, THREE.UnsignedIntType); d.compareFunction = THREE.LessEqualCompare; d.minFilter = d.magFilter = THREE.LinearFilter; this.rt.depthTexture = d;
    this.half = half; this.size = size; this.bias = new THREE.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1);
  }
  aim(center, dir, target) {
    // snap the frustum to whole texels so that shadow edges do not swim
    const c = this.cam; c.up.set(0, 1, 0); if (Math.abs(dir.y) > .98) c.up.set(0, 0, 1);
    c.position.copy(center).addScaledVector(dir, 3); c.lookAt(center); c.updateMatrixWorld(true);
    const t = 2 * this.half / this.size, p = c.position.clone().applyMatrix4(c.matrixWorldInverse.clone().setPosition(0, 0, 0)); const q = p.clone(); q.x = Math.round(p.x / t) * t; q.y = Math.round(p.y / t) * t;
    c.position.add(q.sub(p).applyMatrix4(new THREE.Matrix4().extractRotation(c.matrixWorld))); c.updateMatrixWorld(true);
    target.value.copy(this.bias).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse);
  }
}

export class Pipeline {
  constructor(renderer) {
    this.r = renderer; this.main = new ShadowPass(2048, 1.05); this.hair = new ShadowPass(2048, .16); U.uShadow.value = this.main.rt.depthTexture; U.uHairSh.value = this.hair.rt.depthTexture;
    this.fsScene = new THREE.Scene(); this.fsCam = new THREE.Camera(); this.fsq = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.fsq.frustumCulled = false; this.fsScene.add(this.fsq); this.bloomOn = .55; this.levels = 5; this.clear = new THREE.Color(0, 0, 0);
    this.down = quad(`uniform sampler2D t; uniform vec2 px; uniform float first; varying vec2 vUv;
      vec3 S(vec2 o){ vec3 c = texture(t, vUv + o * px).rgb; if (first > .5) { float l = max(c.r, max(c.g, c.b)); c *= smoothstep(.86, 1.35, l); c = min(c, vec3(4.)); } return c; }
      void main(){ vec3 a = S(vec2(0.)) * .25 + (S(vec2(-1.,-1.)) + S(vec2(1.,-1.)) + S(vec2(-1.,1.)) + S(vec2(1.,1.))) * .1875; gl_FragColor = vec4(a, 1.); }`, { t: { value: null }, px: { value: new THREE.Vector2() }, first: { value: 0 } });
    this.up = quad(`uniform sampler2D t; uniform vec2 px; uniform float k; varying vec2 vUv;
      void main(){ vec3 a = vec3(0.); for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) { float w = (i == 0 ? 2. : 1.) * (j == 0 ? 2. : 1.) / 16.; a += texture(t, vUv + vec2(i, j) * px).rgb * w; } gl_FragColor = vec4(a * k, 1.); }`, { t: { value: null }, px: { value: new THREE.Vector2() }, k: { value: 1 } });
    this.up.blending = THREE.AdditiveBlending; this.up.transparent = true;
    this.grade = quad(`uniform sampler2D t, b; uniform float kb, vig, sat_, con; uniform vec3 tint; uniform vec2 res; varying vec2 vUv;
      vec3 curve(vec3 x){ const float a = .90, b = 1.10; float m = max(x.r, max(x.g, x.b)); if (m <= a) return x; float k = a + (b - a) * (1. - exp(-(m - a) / (b - a))); vec3 y = x * (k / m); return mix(y, vec3(k), smoothstep(1.2, 4., m)); }
      float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
      void main(){ vec3 c = texture(t, vUv).rgb + texture(b, vUv).rgb * kb; c *= tint; float l = dot(c, vec3(.2126, .7152, .0722)); c = max(mix(vec3(l), c, sat_), 0.); c = curve(c);
        vec2 q = (vUv - .5) * vec2(min(res.x / res.y, 1.4), 1.); c *= 1. - vig * smoothstep(.35, 1.0, length(q)); c = pow(clamp(c, 0., 1.), vec3(1. / 2.2)); c = mix(c, c * c * (3. - 2. * c), con); gl_FragColor = vec4(c + (ign(gl_FragCoord.xy) - .5) / 255., 1.); }`,
      { t: { value: null }, b: { value: null }, kb: { value: .5 }, vig: { value: .10 }, sat_: { value: 1.0 }, con: { value: .0 }, tint: { value: new THREE.Vector3(1, 1, 1) }, res: { value: new THREE.Vector2(1, 1) } });
  }
  size(w, h) {
    if (this.w === w && this.h === h) return; this.w = w; this.h = h; this.scene?.dispose(); this.mips?.forEach(m => m.dispose());
    this.scene = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: 4, depthBuffer: true, stencilBuffer: true, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
    this.mips = []; for (let i = 0, a = w >> 1, b = h >> 1; i < this.levels; i++, a >>= 1, b >>= 1) this.mips.push(new THREE.WebGLRenderTarget(Math.max(a, 1), Math.max(b, 1), { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }));
    U.uRes.value.set(w, h); this.grade.uniforms.res.value.set(w, h);
  }
  /** hair throws only a short, drawn-looking shadow on the face: its light is pulled towards the direction the face looks in */
  hairDir(L, fwd) { const f = this.hd ??= new THREE.Vector3(); f.copy(L); f.y *= .55; f.normalize(); const k = THREE.MathUtils.smoothstep(f.dot(fwd), -.2, .5); return f.lerp(fwd, .74 * k).normalize(); }
  full(mat, target) { this.fsq.material = mat; this.r.setRenderTarget(target); this.r.render(this.fsScene, this.fsCam); }
  /** meshes: list of {mesh, depth, head}; only visible ones cast */
  shadows(scene, casters, center, headCenter, headFwd) {
    const r = this.r, L = U.uL.value, keep = [];
    for (const o of scene.children) { keep.push([o, o.visible]); o.visible = false; }
    const pass = (p, list) => { for (const c of list) { c.mesh.visible = c.on(); c.keep = c.mesh.material; c.mesh.material = Array.isArray(c.keep) ? c.keep.map(() => c.depth) : c.depth; } r.setRenderTarget(p.rt); r.clear(); r.render(scene, p.cam); for (const c of list) { c.mesh.visible = false; c.mesh.material = c.keep; } };
    this.main.aim(center, L, U.uShadowM); this.hair.aim(headCenter, this.hairDir(L, headFwd), U.uHairShM); pass(this.main, casters); U.uFar.value = 1; pass(this.hair, casters.filter(c => c.head)); U.uFar.value = 0;
    for (const [o, v] of keep) o.visible = v;
  }
  /** distance along the view direction to what is drawn at one place of the window, 0 for nothing: her silhouette is drawn once more, only a few pixels wide */
  depthAt(scene, casters, cam, pc, x, y) {
    const N = 5, r = this.r, v = cam.view;
    if (!this.pk) { const d = new THREE.DepthTexture(N, N, THREE.UnsignedIntType); this.pk = new THREE.WebGLRenderTarget(N, N, { depthBuffer: true, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthTexture: d }); this.pq = new THREE.WebGLRenderTarget(N, N, { depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); this.pb = new Uint8Array(N * N * 4); this.pm = quad('precision highp float; uniform highp sampler2D t; varying vec2 vUv; void main(){ float d = min(texture(t, vUv).r, .99999994); vec3 e = fract(d * vec3(1., 255., 65025.)); e.xy -= e.yz / 255.; gl_FragColor = vec4(e, 1.); }', { t: { value: d } }); }
    pc.fov = cam.fov; pc.aspect = cam.aspect; pc.zoom = cam.zoom; pc.near = cam.near; pc.far = cam.far; pc.position.copy(cam.position); pc.quaternion.copy(cam.quaternion); pc.setViewOffset(v.fullWidth, v.fullHeight, v.offsetX + x - N / 2, v.offsetY + y - N / 2, N, N); pc.updateMatrixWorld(true);
    const keep = scene.children.map(o => [o, o.visible]); for (const [o] of keep) o.visible = false; for (const c of casters) { c.mesh.visible = c.on(); c.keep = c.mesh.material; c.mesh.material = Array.isArray(c.keep) ? c.keep.map(() => c.depth) : c.depth; }
    const res = U.uRes.value.clone(); r.setRenderTarget(this.pk); r.clear(); r.render(scene, pc); for (const c of casters) c.mesh.material = c.keep; for (const [o, on] of keep) o.visible = on; U.uRes.value.copy(res);
    this.full(this.pm, this.pq); r.readRenderTargetPixels(this.pq, 0, 0, N, N, this.pb); r.setRenderTarget(null); const b = this.pb, at = i => b[i * 4] / 255 + b[i * 4 + 1] / 65025 + b[i * 4 + 2] / 16581375; let d = at(N * N >> 1); if (d > .99999) for (let i = 0; i < N * N; i++) d = Math.min(d, at(i));
    return d > .99999 ? 0 : cam.near * cam.far / (cam.far - (cam.far - cam.near) * d);
  }
  /** strips: null for one picture, or [{ from, to, before }]: upright strips of the window (0..1), each drawn after its own preparation */
  render(scene, camera, strips = null) {
    const r = this.r, T = this.scene; for (const s of strips ?? [null]) { s?.before(); T.scissorTest = !!s; if (s) { const a = Math.round(s.from * this.w); T.scissor.set(a, 0, Math.round(s.to * this.w) - a, this.h); } r.setRenderTarget(T); r.clear(); r.render(scene, camera); } T.scissorTest = false; let src = this.scene.texture; const auto = r.autoClear; r.autoClear = false;
    if (this.bloomOn > 0) {
      const d = this.down.uniforms, u = this.up.uniforms; let w = this.w, h = this.h;
      this.mips.forEach((m, i) => { d.t.value = src; d.px.value.set(1 / w, 1 / h); d.first.value = i ? 0 : 1; this.full(this.down, m); src = m.texture; w = m.width; h = m.height; });
      for (let i = this.levels - 1; i > 0; i--) { u.t.value = this.mips[i].texture; u.px.value.set(1 / this.mips[i].width, 1 / this.mips[i].height); u.k.value = .9; this.full(this.up, this.mips[i - 1]); }
    }
    const g = this.grade.uniforms; g.t.value = this.scene.texture; g.b.value = this.mips[0].texture; g.kb.value = this.bloomOn * .22; this.full(this.grade, null); r.autoClear = auto;
  }
}
