// The set around the character: backdrop, floor with shadow and foot contact, hand props, stool and the lighting presets.
import * as THREE from '../vendor/three.module.js';
import { mergeGeometries } from '../vendor/BufferGeometryUtils.js';
import { U, surface, depthMaterial } from './shading.js';

const srgb = hex => new THREE.Color().setHex(hex, THREE.SRGBColorSpace);
const V = (x, y, z) => new THREE.Vector3(x, y, z);

/** sun(azimuth, elevation) in degrees; azimuth 0 = straight in front of her, positive = her left */
export function sun(az, el) {
  const a = THREE.MathUtils.degToRad(az), e = THREE.MathUtils.degToRad(el);
  return V(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e));
}

/**
 * Lighting presets. key/amb/rim/fill are linear light colours, sky the backdrop (above, at and below the horizon),
 * scene picks the painted scenery (0 none, 1 evening skyline, 2 city lights), ink is the colour for text lying on the backdrop.
 */
export const PRESETS = {
  studio: {
    label: '스튜디오', light: [-26, 52], key: [1, 1, 1], amb: [1, 1, 1], rim: [139, 20], rimCol: [.5, .5, .55], fill: [0, 0, 0],
    sky: [0x8fbcbb, 0xb5d4d0, 0x82aeae], glow: [0, 8, 180, 0, 0, 0], shade: 0x4c7478, scene: 0, bloom: .55, vig: .10, sat: 1, con: 0, tint: [1, 1, 1], ink: 'dark',
  },
  sunset: {
    label: '노을', light: [-52, 24], key: [1.16, .90, .70], amb: [.90, .72, .88], rim: [138, 12], rimCol: [1.25, .62, .38], fill: [.05, .02, .03],
    sky: [0x7a6aa6, 0xffa27a, 0x8a5a68], glow: [150, 4, 9, .55, .26, .10], shade: 0x6d4660, scene: 1, haze: .035, bloom: .60, vig: .16, sat: 1.04, con: .06, tint: [1, .985, .97], ink: 'light',
  },
  night: {
    label: '밤거리', light: [40, 40], key: [.74, .74, .98], amb: [.50, .46, .74], rim: [-128, 14], rimCol: [1.5, .38, 1.0], fill: [.010, .020, .055],
    sky: [0x0d0c1f, 0x2b2148, 0x16122a], glow: [-150, 6, 5, .16, .03, .14], shade: 0x07060f, scene: 2, haze: .05, bloom: 1.15, vig: .22, sat: 1.05, con: .08, tint: [1, 1, 1], ink: 'light',
  },
  back: {
    label: '역광', light: [24, 34], key: [.80, .77, .78], amb: [.92, .90, .98], rim: [172, 34], rimCol: [2.3, 2.1, 1.85], fill: [.03, .03, .03],
    sky: [0xf6ead9, 0xfff8ee, 0xd9c9bf], glow: [180, 16, 6, .26, .23, .19], shade: 0x9d8a86, scene: 0, bloom: 1.25, vig: .06, sat: 1, con: 0, tint: [1.02, 1, .985], ink: 'dark',
  },
  flat: {
    label: '플랫', light: [-6, 24], key: [.98, .98, .98], amb: [1.22, 1.24, 1.22], rim: [-139, 20], rimCol: [0, 0, 0], fill: [.10, .10, .10],
    sky: [0xffffff, 0xffffff, 0xf4f1f0], glow: [0, 0, 9, 0, 0, 0], shade: 0xc9bcb9, scene: 0, bloom: 0, vig: 0, sat: 1, con: 0, tint: [1, 1, 1], ink: 'dark', soft: true,
  },
};

/** paper rolls for the studio preset: colours above, at and below the horizon, shadow tint, text colour */
export const PAPERS = {
  mint: { label: '민트', sky: [0x8fbcbb, 0xb5d4d0, 0x82aeae], shade: 0x4c7478, ink: 'dark' }, coral: { label: '코랄', sky: [0xf0a898, 0xf7c1b2, 0xe99c8c], shade: 0xa8606a, ink: 'dark' }, lilac: { label: '라벤더', sky: [0xb6a9c6, 0xcdc2d8, 0xa99bbb], shade: 0x6f5f88, ink: 'dark' },
  white: { label: '화이트', sky: [0xe3dfe0, 0xf6f3f2, 0xdcd6d6], shade: 0xa99c9e, ink: 'dark' }, plum: { label: '플럼', sky: [0x5a4e63, 0x857690, 0x4b4054], shade: 0x2a2233, ink: 'light' },
};

const BACKDROP = /* glsl */`
uniform vec3 uTop, uMid, uLow, uGlowD, uGlowC, uFlat; uniform float uGlowK, uSunset, uNight, uPlain, uHaze;
float h1(vec2 p){ return fract(sin(dot(p, vec2(41.31, 289.17))) * 43758.5453); }
float nz(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h1(i), h1(i + vec2(1., 0.)), f.x), mix(h1(i + vec2(0., 1.)), h1(i + 1.), f.x), f.y); }
float fbm(vec2 p){ return nz(p) * .55 + nz(p * 2.1 + 5.3) * .30 + nz(p * 4.3 + 1.7) * .15; }
/** flat skyline: height of the roofs seen in this direction */
float roofs(float a, float cells, float seed, float lo, float hi){ float x = a * cells, i = floor(x); float h = lo + (hi - lo) * h1(vec2(mod(i, cells), seed)); float f = fract(x); return h * step(.04, f) + lo * .6 * step(f, .04); }
vec3 backdrop(vec3 d){
  if (uPlain > .5) return uFlat;
  float y = d.y; vec3 c = mix(uMid, uTop, smoothstep(.0, .62, y)); c = mix(c, uLow, smoothstep(.0, -uHaze, y)); c += uGlowC * pow(max(dot(d, uGlowD), 0.), uGlowK);
  float a = atan(d.x, d.z) / 6.2831853 + .5;
  if (uSunset > .01) {
    if (y < 0.) c = mix(c, mix(mix(uMid, uLow, .72) * .62, uLow, smoothstep(0., -.11, y)), uSunset);
    float cl = fbm(vec2(a * 40., y * 34.)); c = mix(c, uMid * 1.22, smoothstep(.50, .78, cl) * smoothstep(.02, .10, y) * smoothstep(.55, .22, y) * .42 * uSunset); c = mix(c, uTop * .92, smoothstep(.55, .85, fbm(vec2(a * 34. + 9., y * 46. + 3.))) * smoothstep(.05, .16, y) * .30 * uSunset);
    float up = step(0., y), far = step(y, roofs(a, 170., 3., .012, .058)), near = step(y, roofs(a, 104., 8., .004, .036)), px = fwidth(y);
    c = mix(c, mix(uMid, uTop * .86, .50), far * up * .80 * uSunset); c = mix(c, mix(uMid * .60, uTop * .50, .62), near * up * .94 * uSunset);
    vec2 w = vec2(a * 104. * 7., y * 420.), wi = floor(w), wf = fract(w); float on = step(.80, h1(wi)) * step(.28, wf.x) * step(wf.x, .72) * step(.30, wf.y) * step(wf.y, .78) * smoothstep(.0016, .0008, px); c += vec3(1., .62, .30) * on * near * up * step(.004, y) * .50 * uSunset;
  }
  if (uNight > .01) {
    vec3 s = vec3(0.); for (int l = 0; l < 4; l++) { float fl = float(l), n = l == 0 ? 52. : l == 1 ? 84. : l == 2 ? 126. : 200.; vec2 g = vec2(a * n, asin(clamp(y, -1., 1.)) * n / 6.2831853 + fl * .37), i = floor(g), f = fract(g) - .5; i.x = mod(i.x, n); float r1 = h1(i + fl * 17.), r2 = h1(i * 1.7 + 3.1 + fl), r3 = h1(i + 9.7 * fl + 5.);
      float r = .19 + .20 * r2, e = length(f - (vec2(r2, r3) - .5) * (1. - 2. * r)); float disc = smoothstep(r, r - .035, e) * (.55 + .45 * smoothstep(r - .14, r - .02, e)); float band = smoothstep(-.012, .03, y) * smoothstep(l == 0 ? .50 : .34 - .06 * fl, .05, y); vec3 k = r3 < .34 ? vec3(1., .30, .62) : r3 < .62 ? vec3(.28, .66, 1.) : r3 < .86 ? vec3(1., .68, .34) : vec3(.62, .42, 1.); s += k * disc * step(l == 0 ? .66 : .50, r1) * band * (l == 0 ? .20 : l == 1 ? .22 : l == 2 ? .22 : .26); }
    c += s * uNight;
  }
  return c;
}`;

const BG_V = /* glsl */`uniform mat4 uInv; varying vec3 vRay; varying vec2 vQ; void main(){ vec4 p = uInv * vec4(position.xy, 1., 1.); vRay = p.xyz / p.w - cameraPosition; vQ = position.xy; gl_Position = vec4(position.xy, 1., 1.); }`;
const BG_F = /* glsl */`precision highp float; varying vec3 vRay; varying vec2 vQ; ${BACKDROP}
void main(){ gl_FragColor = vec4(backdrop(normalize(vRay)), 1.); }`;

const FLOOR_V = /* glsl */`varying vec3 vP; void main(){ vP = (modelMatrix * vec4(position, 1.)).xyz; gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.); }`;
const FLOOR_F = /* glsl */`
precision highp float; precision highp sampler2DShadow; varying vec3 vP; ${BACKDROP}
uniform sampler2DShadow uShadow; uniform mat4 uShadowM; uniform vec3 uL, uShade, uCenter; uniform vec4 uFootA, uFootB, uStool; uniform vec2 uFootH; uniform float uShadowOn, uTravel, uLines;
float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
float shadow(){
  if (uShadowOn < .5) return 1.;
  vec2 dir = -normalize(uL.xz + 1e-4); float far = clamp(dot(vP.xz - uCenter.xz, dir) / 1.5, 0., 1.), r = mix(.0022, .0150, far); vec3 c = (uShadowM * vec4(vP, 1.)).xyz; if (any(lessThan(c.xy, vec2(0.))) || any(greaterThan(c.xy, vec2(1.)))) return 1.; c.z = min(c.z, .9995);
  float s = 0., a = ign(gl_FragCoord.xy) * 6.2831853; for (int i = 0; i < 20; i++) { float k = sqrt((float(i) + .5) / 20.), g = float(i) * 2.39996323 + a; s += texture(uShadow, vec3(c.xy + vec2(cos(g), sin(g)) * k * r, c.z)); } return mix(s / 20., 1., .45 * far);
}
float contact(vec4 f, float h){ vec2 p = vP.xz, a = f.xy, ab = f.zw - f.xy; float t = clamp(dot(p - a, ab) / max(dot(ab, ab), 1e-5), 0., 1.), d = length(p - a - ab * t); float k = exp(-max(h, 0.) * 26.); return 1. - (.52 * exp(-d * d / .0011) + .26 * exp(-d * d / .0095)) * k; }
float grid(vec2 p, float w){ vec2 q = abs(fract(p - .5) - .5), f = fwidth(p); vec2 l = 1. - smoothstep(vec2(w) - f * .5, vec2(w) + f * 1.2, q); l *= clamp(w * 3. / max(f, vec2(1e-5)), 0., 1.); return max(l.x, l.y); }
void main(){
  vec3 ray = normalize(vP - cameraPosition), bg = backdrop(ray); float r = length(vP.xz); vec3 c = mix(uLow, bg, .35); c *= 1. + .10 * exp(-r * r / 1.4);
  c *= 1. - uLines * grid(vec2(vP.x, vP.z + uTravel) / .60, .0045) * smoothstep(3.4, .6, r);
  float ao = contact(uFootA, uFootH.x) * contact(uFootB, uFootH.y); if (uStool.w > .5) { vec2 q = vP.xz - uStool.xy; ao *= 1. - .30 * exp(-dot(q, q) / .05); for (int i = 0; i < 4; i++) { float g = .7853982 + float(i) * 1.5707963; vec2 e = q - vec2(cos(g), sin(g)) * .165; ao *= 1. - .5 * exp(-dot(e, e) / .0009); } }
  float s = shadow(); c = mix(c * uShade, c, mix(1., s, smoothstep(4.2, 1.2, r))); c *= mix(uShade * .55, vec3(1.), ao);
  gl_FragColor = vec4(mix(c, bg, smoothstep(1.6, 6.5, r)), 1.);
}`;

// ------------------------------------------------------------------ props
/** one coloured piece of a prop: rough 0..1, kind 0 plain / 2 metal / 4 glowing */
function piece(geo, hex, rough = .6, kind = 0, move) {
  let g = geo.index ? geo.toNonIndexed() : geo; if (move) g.applyMatrix4(move); const n = g.attributes.position.count, c = new THREE.Color(hex), fill = (a, b, d, e) => { const f = new Float32Array(n * 4); for (let i = 0; i < n; i++) f.set([a, b, d, e], i * 4); return new THREE.BufferAttribute(f, 4); };
  const v = new THREE.Color().setHex(hex, THREE.LinearSRGBColorSpace); g.setAttribute('aCol', fill(v.r, v.g, v.b, 1)); g.setAttribute('aPart', fill(rough + kind, 0, 0, 0)); g.setAttribute('aAO', fill(1, 1, 1, 1)); for (const k of Object.keys(g.attributes)) if (!/^(position|normal|uv|aCol|aPart|aAO)$/.test(k)) g.deleteAttribute(k); g.morphAttributes = {}; return g;
}
const at = (x, y, z, rx = 0, ry = 0, rz = 0) => new THREE.Matrix4().compose(V(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz)), V(1, 1, 1));
function slab(w, h, d, r, bevel) {
  const s = new THREE.Shape(), a = w / 2 - bevel, b = h / 2 - bevel, q = r - bevel; s.moveTo(-a + q, -b); s.lineTo(a - q, -b); s.absarc(a - q, -b + q, q, -Math.PI / 2, 0); s.lineTo(a, b - q); s.absarc(a - q, b - q, q, 0, Math.PI / 2); s.lineTo(-a + q, b); s.absarc(-a + q, b - q, q, Math.PI / 2, Math.PI); s.lineTo(-a, -b + q); s.absarc(-a + q, -b + q, q, Math.PI, Math.PI * 1.5);
  const g = new THREE.ExtrudeGeometry(s, { depth: d - 2 * bevel, bevelEnabled: true, bevelSize: bevel, bevelThickness: bevel, bevelSegments: 4, curveSegments: 10 }); g.translate(0, 0, -(d - 2 * bevel) / 2); return g;
}
const lathe = (pts, seg = 40) => new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(p[0], p[1])), seg);

/** phone: long side = y, screen looks to +z, origin in the middle */
function phone() {
  const parts = [piece(slab(.0745, .1500, .0100, .0125, .0028), 0x86a6ea, .45), piece(slab(.0695, .1450, .0030, .0100, .0008), 0x15131a, .18, 0, at(0, 0, .0042)), piece(slab(.0650, .1405, .0012, .0085, .0003), 0x8fb6d8, .3, 4, at(0, 0, .0056)), piece(slab(.0270, .0270, .0032, .0075, .0010), 0x7393dc, .4, 0, at(-.0195, .0555, -.0058))];
  for (const [x, y] of [[-.0255, .0615], [-.0135, .0495]]) parts.push(piece(new THREE.CylinderGeometry(.0046, .0046, .0022, 24), 0x17151c, .15, 0, at(x, y, -.0078, Math.PI / 2))); return mergeGeometries(parts);
}
/** microphone: axis = y, origin where the fist holds it, ball upwards */
function mic() {
  const body = lathe([[0, -.088], [.0088, -.088], [.0104, -.085], [.0112, -.070], [.0128, .010], [.0150, .050], [.0172, .066], [.0180, .070], [.0180, .074], [0, .074]]), band = lathe([[.0175, .072], [.0232, .078], [.0238, .083], [.0232, .087], [0, .087]]), parts = [piece(body, 0x2a262c, .42), piece(lathe([[.0120, -.050], [.0127, -.049], [.0129, -.041], [.0125, -.040]]), 0xe98f86, .5), piece(band, 0xb9b4bb, .28, 2)];
  const ball = new THREE.SphereGeometry(.0248, 40, 28), P = ball.attributes.position; parts.push(piece(ball, 0xa9a5ad, .40, 2, at(0, .1005, 0))); const wires = []; for (let i = 0; i < 9; i++) { const y = -.0205 + i * .0051, r = Math.sqrt(Math.max(.0252 ** 2 - y * y, 1e-6)); wires.push(piece(new THREE.TorusGeometry(r, .00055, 5, 40), 0x6e6972, .4, 2, at(0, .1005 + y, 0, Math.PI / 2))); } for (let i = 0; i < 9; i++) wires.push(piece(new THREE.TorusGeometry(.0252, .00055, 5, 48), 0x6e6972, .4, 2, at(0, .1005, 0, 0, i * Math.PI / 9))); return mergeGeometries([...parts, ...wires]);
}
/** stool: seat surface at y = 0 of the prop, feet at -h */
function stool(h) {
  const parts = [piece(lathe([[0, .000], [.120, -.001], [.158, -.006], [.172, -.018], [.174, -.032], [.166, -.046], [.150, -.052], [0, -.052]], 56), 0xdf8d83, .72), piece(lathe([[0, -.052], [.160, -.052], [.164, -.056], [.164, -.070], [.158, -.074], [0, -.074]], 56), 0xd8b48c, .55)];
  const top = -.070, L = h + top + .0; for (let i = 0; i < 4; i++) { const a = Math.PI / 4 + i * Math.PI / 2, x0 = Math.cos(a) * .118, z0 = Math.sin(a) * .118, x1 = Math.cos(a) * .165, z1 = Math.sin(a) * .165, A = V(x0, top, z0), B = V(x1, -h, z1), d = B.clone().sub(A), len = d.length(); const q = new THREE.Quaternion().setFromUnitVectors(V(0, -1, 0), d.clone().normalize()); parts.push(piece(new THREE.CylinderGeometry(.0165, .0115, len, 20), 0xd8b48c, .55, 0, new THREE.Matrix4().compose(A.clone().add(B).multiplyScalar(.5), q, V(1, 1, 1)))); }
  parts.push(piece(new THREE.TorusGeometry(.1395, .0068, 10, 56), 0xcfa67d, .5, 0, at(0, -h * .62, 0, Math.PI / 2))); return mergeGeometries(parts);
}

export class Stage {
  constructor(scene, her) {
    this.scene = scene; this.her = her; const u = this.u = { uTop: { value: new THREE.Color() }, uMid: { value: new THREE.Color() }, uLow: { value: new THREE.Color() }, uGlowD: { value: V(0, 0, -1) }, uGlowC: { value: new THREE.Color() }, uGlowK: { value: 9 }, uSunset: { value: 0 }, uNight: { value: 0 }, uPlain: { value: 0 }, uHaze: { value: .16 }, uFlat: { value: new THREE.Color(.16, .16, .17) }, uShade: { value: new THREE.Color() } };
    this.inv = { value: new THREE.Matrix4() };
    this.bg = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: { ...u, uInv: this.inv }, vertexShader: BG_V, fragmentShader: BG_F, depthTest: false, depthWrite: false })); this.bg.frustumCulled = false; this.bg.renderOrder = -10;
    this.f = { uFootA: { value: new THREE.Vector4() }, uFootB: { value: new THREE.Vector4() }, uFootH: { value: new THREE.Vector2() }, uStool: { value: new THREE.Vector4() }, uCenter: { value: V(0, 0, 0) }, uTravel: { value: 0 }, uLines: { value: .10 } };
    this.floor = new THREE.Mesh(new THREE.CircleGeometry(9, 64).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ uniforms: { ...u, ...this.f, uShadow: U.uShadow, uShadowM: U.uShadowM, uL: U.uL, uShadowOn: U.uShadowOn }, vertexShader: FLOOR_V, fragmentShader: FLOOR_F })); this.floor.position.y = -.0015; this.floor.frustumCulled = false; this.floor.renderOrder = -5; scene.add(this.bg, this.floor);
    this.props = {}; const seat = her.rig.motions.find(m => m.seat)?.seat ?? .49; this.seat = seat - .004; for (const [k, g] of [['phone', phone()], ['mic', mic()], ['stool', stool(this.seat)]]) this.addProp(k, g); this.want = null; this.cur = null; this.preset('studio', 0);
  }
  addProp(name, geo) {
    const m = new THREE.Mesh(geo, surface('PROP', geo, {}, {}, { side: THREE.DoubleSide })), o = new THREE.Mesh(geo, surface('OUTLINE', geo, { uLine: { value: srgb(0x3a2b2c) }, uOutline: { value: 1.2 } }, { OUTLINE: 1 }, { side: THREE.BackSide })); for (const x of [m, o]) { x.matrixAutoUpdate = false; x.frustumCulled = false; x.visible = false; x.renderOrder = 1; this.scene.add(x); }
    const p = this.props[name] = { mesh: m, line: o, on: false }; this.her.casters.push({ mesh: m, depth: depthMaterial(geo), head: false, on: () => p.on });
  }
  /** ease towards a lighting preset; time 0 jumps */
  preset(name, time = .7, paper = this.paper || 'mint') { const q = PRESETS[name]; if (!q) return; this.name = name; this.paper = paper; const p = name === 'studio' ? { ...q, ...PAPERS[paper] } : q; this.ink = p.ink; const c = h => srgb(h).toArray(); this.goal = { light: p.light, key: p.key, amb: p.amb, rim: sun(...p.rim).toArray(), rimCol: p.rimCol, fill: p.fill, top: c(p.sky[0]), mid: c(p.sky[1]), low: c(p.sky[2]), glowD: sun(p.glow[0] , p.glow[1]).toArray(), glowK: [p.glow[2]], glowC: p.glow.slice(3), shade: c(p.shade), scene: [+(p.scene === 1), +(p.scene === 2)], haze: [p.haze ?? .16], bloom: [p.bloom], grade: [p.vig, p.sat, p.con], tint: p.tint }; this.soft = !!p.soft; this.from = this.val && time ? JSON.parse(JSON.stringify(this.val)) : null; this.t = 0; this.time = time; if (!this.from) this.val = JSON.parse(JSON.stringify(this.goal)); this.turn = 0; this.lift = 0; }
  update(dt, cam, motion, pipe, opt) {
    if (this.from) { this.t = Math.min(1, this.t + dt / this.time); const k = this.t * this.t * (3 - 2 * this.t); for (const n in this.goal) this.val[n] = this.goal[n].map((g, i) => this.from[n][i] + (g - this.from[n][i]) * k); if (this.t >= 1) this.from = null; }
    const v = this.val, u = this.u, S = (a, b) => a.value.setRGB(...b); let az = v.light[0] + (opt.lightAz || 0), el = THREE.MathUtils.clamp(v.light[1] + (opt.lightEl || 0), 4, 86); const cx = THREE.MathUtils.radToDeg(opt.yaw || 0); if (opt.follow) az += cx; const b = opt.bright ?? 1;
    U.uL.value.copy(sun(az, el)); U.uKey.value.setRGB(v.key[0] * b, v.key[1] * b, v.key[2] * b); const ab = .45 + .55 * b; U.uAmb.value.setRGB(v.amb[0] * ab, v.amb[1] * ab, v.amb[2] * ab); U.uRimDir.value.set(...v.rim).normalize(); if (opt.follow) U.uRimDir.value.applyAxisAngle(V(0, 1, 0), THREE.MathUtils.degToRad(cx)); S(U.uRimCol, v.rimCol); S(U.uFill, v.fill); U.uShadowOn.value = opt.shadow === false || this.soft ? 0 : 1;
    S(u.uTop, v.top); S(u.uMid, v.mid); S(u.uLow, v.low); u.uGlowD.value.set(...v.glowD).normalize(); S(u.uGlowC, v.glowC); u.uGlowK.value = v.glowK[0]; S(u.uShade, v.shade); u.uSunset.value = v.scene[0]; u.uNight.value = v.scene[1]; u.uHaze.value = v.haze[0]; const deb = U.uMode.value > 0 && U.uMode.value < 6; u.uPlain.value = +deb; U.uMode.value === 5 ? u.uFlat.value.setRGB(.006, .006, .007) : u.uFlat.value.setRGB(.16, .16, .17); this.floor.visible = !deb && opt.floor !== false;
    const g = pipe.grade.uniforms; g.vig.value = deb ? 0 : v.grade[0]; g.sat_.value = deb ? 1 : v.grade[1]; g.con.value = deb ? 0 : v.grade[2]; g.tint.value.set(...(deb ? [1, 1, 1] : v.tint)); pipe.bloomOn = deb ? 0 : v.bloom[0] * (opt.bloom ?? 1);
    this.see(cam); this.ground(motion); this.hold(motion);
  }
  /** the backdrop is painted by the direction each pixel looks in */
  see(cam) { this.inv.value.copy(cam.projectionMatrix).multiply(cam.matrixWorldInverse).invert(); }
  ground(motion) {
    const B = this.her.bones, R = this.her.rest, p = V(0, 0, 0), q = V(0, 0, 0), c = this.f.uCenter.value.set(0, 0, 0); ['L', 'R'].forEach((s, i) => { p.setFromMatrixPosition(B['foot' + s].matrixWorld); q.setFromMatrixPosition(B['toes' + s].matrixWorld); const d = q.clone().sub(p).setY(0); d.normalize(); const h = Math.min(p.y - R['foot' + s].y, q.y - R['toes' + s].y); this.f[i ? 'uFootB' : 'uFootA'].value.set(p.x - d.x * .025, p.z - d.z * .025, q.x + d.x * .035, q.z + d.z * .035); this.f.uFootH.value.setComponent(i, h); c.addScaledVector(p, .5); });
    this.f.uTravel.value = -(motion.travel % .6);
  }
  /** put the prop of the running clip into the hand or under her */
  hold(motion) {
    const want = motion.info[motion.id]?.prop, B = this.her.bones, m = new THREE.Matrix4(); for (const k in this.props) { const p = this.props[k]; p.on = k === want && !this.hideProps; p.mesh.visible = p.on; p.line.visible = p.on && U.uMode.value !== 1 && (U.uMode.value === 0 || U.uMode.value === 6); }
    const P = this.props[want]; this.f.uStool.value.w = 0; if (!P || !P.on) return;
    if (want === 'stool') { m.makeTranslation(0, this.seat, .035); this.f.uStool.value.set(0, .035, 0, 1); }
    else m.copy(B.handR.matrixWorld).multiply(new THREE.Matrix4().fromArray(motion.info[motion.id].hold));
    P.mesh.matrix.copy(m); P.line.matrix.copy(m); P.mesh.matrixWorldNeedsUpdate = P.line.matrixWorldNeedsUpdate = true;
  }
}
