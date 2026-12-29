// Inspection aids drawn over the character: wireframe and the skeleton.
import * as THREE from '../vendor/three.module.js';
import { surface } from './shading.js';

/** the edges as they were modelled: the line that only cuts a quad in two for the graphics card is left out. Every edge becomes a triangle without area, which the wireframe mode draws as one line */
function edges(geo, from, count) {
  const I = geo.index.array, P = geo.attributes.position.array, n = count / 3, at = (t, k) => I[from + t * 3 + k], key = (a, b) => a < b ? a * 65536 + b : b * 65536 + a, skip = new Set(), out = [], seen = new Set();
  const common = (s, t) => { const c = []; for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) if (at(s, i) === at(t, j)) c.push(at(s, i)); return c; }, far = (a, b) => (P[a * 3] - P[b * 3]) ** 2 + (P[a * 3 + 1] - P[b * 3 + 1]) ** 2 + (P[a * 3 + 2] - P[b * 3 + 2]) ** 2;
  let near = 0; for (let t = 0; t + 1 < n; t += 2) if (common(t, t + 1).length === 2) near++;
  if (near > n * .3) for (let t = 0; t + 1 < n; t++) { const c = common(t, t + 1); if (c.length === 2) { skip.add(key(...c)); t++; } }   // the two halves of a quad follow each other in the file
  else { const best = new Map(); for (let t = 0; t < n; t++) { let l = -1, e = 0; for (let k = 0; k < 3; k++) { const a = at(t, k), b = at(t, (k + 1) % 3), d = far(a, b); if (d > l) { l = d; e = key(a, b); } } if (best.has(e)) skip.add(e); best.set(e, t); } }   // else: the longest side of both neighbours
  for (let t = 0; t < n; t++) for (let k = 0; k < 3; k++) { const a = at(t, k), b = at(t, (k + 1) % 3), e = key(a, b); if (a === b || skip.has(e) || seen.has(e)) continue; seen.add(e); out.push(a, b, b); }
  return out;
}
/** the same points with those edges; the skin keeps its three parts (always seen, under the hoodie, under the shorts) */
function wire(m, split) {
  const g = new THREE.BufferGeometry(), s = m.geometry; for (const k in s.attributes) g.setAttribute(k, s.attributes[k]); if (s.morphAttributes.position) { g.morphAttributes.position = s.morphAttributes.position; g.morphTargetsRelative = s.morphTargetsRelative; }
  let o = 0; const parts = (split ?? [s.index.count]).map(n => { const e = edges(s, o, n); o += n; return e; }); g.setIndex(new THREE.BufferAttribute(new Uint16Array(parts.flat()), 1)); Object.assign(g.userData, s.userData, { split: parts.map(p => p.length) }); return g;
}

export class Overlay {
  constructor(scene, her, motion) { this.scene = scene; this.her = her; this.motion = motion; this.wires = []; this.wire = false; this.bones = false; this.ink = new THREE.Vector4(.10, .05, .07, .34); }
  buildWire() {
    for (const n in this.her.parts) { const m = this.her.parts[n], g = wire(m, n === 'body' ? this.her.bodySplit : null), o = new THREE.SkinnedMesh(g, surface('WIRE', g, { uWire: { value: this.ink } }, { WIRE: 1 }, { wireframe: true, transparent: true, depthWrite: false })); if (Array.isArray(m.material)) o.material = [o.material]; o.bind(m.skeleton, m.bindMatrix); o.morphTargetInfluences = m.morphTargetInfluences; o.morphTargetDictionary = m.morphTargetDictionary; o.frustumCulled = false; o.renderOrder = 9; o.userData.of = n; this.wires.push(o); this.scene.add(o); }
  }
  buildBones() {
    // long octahedron from the joint (0) to the next joint (y = 1)
    const g = new THREE.BufferGeometry(), r = .5, P = [[0, 0, 0], [r, .14, 0], [0, .14, r], [-r, .14, 0], [0, .14, -r], [0, 1, 0]], T = [[0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1], [5, 2, 1], [5, 3, 2], [5, 4, 3], [5, 1, 4]]; g.setAttribute('position', new THREE.Float32BufferAttribute(T.flat().flatMap(i => P[i]), 3)); g.computeVertexNormals();
    const B = this.her.bones, ids = new Set(this.her.rig.bones.filter(n => !/Half|Twist/.test(n))); this.pairs = []; for (const n of ids) { let p = B[n].parent; while (p && p.isBone && !ids.has(p.name)) p = p.parent; if (p && ids.has(p.name)) this.pairs.push([B[p.name], B[n]]); }
    const n = this.pairs.length + this.motion.hair.c.reduce((a, c) => a + c.n - 1, 0) + this.motion.cord.c.reduce((a, c) => a + c.n - 1, 0);
    const mat = new THREE.ShaderMaterial({ transparent: true, depthTest: false, depthWrite: false, vertexShader: 'varying vec3 vC; varying float vH; void main(){ vec4 p = modelViewMatrix * instanceMatrix * vec4(position, 1.); vec3 n = normalize(mat3(modelViewMatrix) * mat3(instanceMatrix) * normal); vC = instanceColor; vH = n.z * .5 + .5; gl_Position = projectionMatrix * p; }', fragmentShader: 'varying vec3 vC; varying float vH; void main(){ gl_FragColor = vec4(vC * mix(.35, 1.1, vH), .88); }' });
    const m = this.inst = new THREE.InstancedMesh(g, mat, n); m.frustumCulled = false; m.renderOrder = 20; const c = new THREE.Color(); for (let i = 0; i < n; i++) m.setColorAt(i, i < this.pairs.length ? c.setRGB(.92, .28, .22) : c.setRGB(.36, .30, .78)); this.scene.add(m);
  }
  /** dist: camera to character; lines crowd together from far away, so they fade */
  update(dist = 1) {
    this.ink.w = .34 * Math.min(1, .75 / dist); if (this.wire && !this.wires.length) this.buildWire(); for (const o of this.wires) { o.visible = this.wire && this.her.shown(o.userData.of); if (o.visible && o.userData.of === 'body') { const g = o.geometry, [a, h, s] = g.userData.split, w = this.her.wear; g.clearGroups(); g.addGroup(0, a, 0); if (!w.hoodie) g.addGroup(a, h, 0); if (!w.shorts) g.addGroup(a + h, s, 0); } }
    if (this.bones && !this.inst) this.buildBones(); if (!this.inst) return; this.inst.visible = this.bones; if (!this.bones) return;
    const a = new THREE.Vector3(), b = new THREE.Vector3(), d = new THREE.Vector3(), q = new THREE.Quaternion(), y = new THREE.Vector3(0, 1, 0), s = new THREE.Vector3(), M = new THREE.Matrix4(); let i = 0;
    const put = thick => { d.subVectors(b, a); const l = d.length(); q.setFromUnitVectors(y, d.divideScalar(l || 1)); const w = Math.min(l * .22, thick); this.inst.setMatrixAt(i++, M.compose(a, q, s.set(w, l || 1e-5, w))); };
    for (const [p, c] of this.pairs) { a.setFromMatrixPosition(p.matrixWorld); b.setFromMatrixPosition(c.matrixWorld); put(.030); } for (const ch of [this.motion.hair, this.motion.cord]) for (const c of ch.c) for (let k = 0; k < c.n - 1; k++) { const o = (c.o + k) * 3; a.fromArray(ch.p, o); b.fromArray(ch.p, o + 3); put(.007); } this.inst.instanceMatrix.needsUpdate = true;
  }
}
