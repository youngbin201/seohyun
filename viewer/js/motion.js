// Plays the body clips and lays the live parts on top: gaze, breathing, talking gestures, soft tissue, hair and draw-cords.
import * as THREE from '../vendor/three.module.js';
import { U } from './shading.js';
import { Chains, SdfGrid, Torso, Ellipsoid, Capsule, Behind, Heavy } from './physics.js';

const LOOK = { idle: .9, talk: .85, sit: .85, act: .6, move: .45, dance: .4, check: 0 };
const v1 = new THREE.Vector3(), v2 = new THREE.Vector3(), v3 = new THREE.Vector3(), q1 = new THREE.Quaternion(), q2 = new THREE.Quaternion(), q3 = new THREE.Quaternion(), m1 = new THREE.Matrix4();
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), rad = Math.PI / 180;
/** spring that eases a number towards its goal without overshoot */
class Ease { constructor(x = 0, t = .18) { this.x = x; this.v = 0; this.t = t; } to(g, dt) { const w = 2 / this.t, k = w * dt, e = 1 / (1 + k + .48 * k * k + .235 * k * k * k), c = this.x - g, m = (this.v + w * c) * dt; this.v = (this.v - w * m) * e; this.x = g + (c + m) * e; return this.x; } }

/** the opening of the left cuff seen from the wrist, measured on the mesh (metres): middle, way out, long and short axis, and the half sizes that leave room for a thumb; and the clip whose thumb has to stand free */
const CUFF = { c: [.0189, -.0348, .0100], n: [.3595, -.7570, -.5456], u: [.3496, -.4329, .8309], v: [.8652, .4895, -.1091], a: .056, b: .025 }, FREE = { thumb: 'L' };

/** how a front lock would hang if there were no chest below it: same length, same sideways curl, straight down in profile; the chest then holds it up wherever it touches */
const freely = r => { const o = Float32Array.from(r); for (let j = 3; j < r.length; j += 3) { const x = r[j] - r[j - 3], y = r[j + 1] - r[j - 2]; let z = r[j + 2] - r[j - 1]; const l = Math.hypot(x, y, z), t = clamp((1.33 - r[j + 1]) / .05, 0, 1); z *= 1 - .95 * t; o[j] = o[j - 3] + x; o[j + 1] = o[j - 2] + Math.sign(y || -1) * Math.sqrt(Math.max(l * l - x * x - z * z, 1e-8)); o[j + 2] = o[j - 1] + z; } return o; };

export class Motion {
  constructor(her) {
    this.her = her; this.list = her.rig.motions; this.info = Object.fromEntries(this.list.map(m => [m.id, m])); this.mixer = new THREE.AnimationMixer(her.scene); this.actions = {};
    for (const c of her.clips) { const a = this.mixer.clipAction(c), i = this.info[c.name]; if (!i.loop) { a.setLoop(THREE.LoopOnce, 1); a.clampWhenFinished = true; } this.actions[c.name] = a; }
    this.speed = 1; this.gaze = true; this.bareW = new Ease(0, .25); this.lookW = new Ease(0, .5); this.eyeW = new Ease(0, .5); this.yaw = new Ease(0, .32); this.pitch = new Ease(0, .32); this.time = 0; this.saved = new Map(); this.bust = 1; this.bustSize = 1; this.hairOn = true; this.windOn = false; this.travel = 0; this.floorV = 0; this.talkW = new Ease(0, .3); this.breath = new Ease(1, .5); this.tuckW = new Ease(1, .4);
    this.mixer.addEventListener('finished', e => { if (e.action === this.now) this.onEnd?.(this.id); });
    this.setupPhysics();
  }
  play(id, fade = .38, restart = true) {
    const a = this.actions[id]; if (!a) return; const old = this.now; if (old === a && !restart) return; this.id = id; if (old === a) { a.reset().play(); this.now = a; return; }
    a.reset(); a.enabled = true; a.setEffectiveWeight(1).setEffectiveTimeScale(1); a.play(); if (old && fade > 0) a.crossFadeFrom(old, fade, false); else if (old) old.stop(); this.now = a; this.floorT = null;
  }
  get group() { return this.info[this.id]?.group; }
  /** remember what the clip wrote, so that the extra layers never pile up on themselves */
  layer(name) { const b = this.her.bones[name]; if (!this.saved.has(b)) this.saved.set(b, { q: b.quaternion.clone(), p: b.position.clone() }); return b; }
  /** turn a bone by a rotation given in model space */
  turn(name, q) { const b = this.layer(name); b.parent.getWorldQuaternion(q2); b.quaternion.premultiply(q3.copy(q2).invert().multiply(q).multiply(q2)); b.updateMatrixWorld(true); }

  update(dt, cam, face) {
    dt = this.dt = Math.min(dt, .05); const her = this.her, B = her.bones; this.time += dt; for (const [b, s] of this.saved) { b.quaternion.copy(s.q); b.position.copy(s.p); } this.saved.clear();
    this.mixer.update(dt * this.speed); her.scene.updateMatrixWorld(true); const T = this.time, g = this.group;
    // ---- breathing and speaking
    const br = this.breath.to(g === 'check' ? 0 : 1, dt), s = Math.sin(T * 1.55) * br, X = v1.set(1, 0, 0); this.turn('chest', q1.setFromAxisAngle(X, -.010 * s)); this.turn('upperChest', q1.setFromAxisAngle(X, -.010 * s)); this.turn('neck', q1.setFromAxisAngle(X, .016 * s));
    for (const S of ['L', 'R']) this.turn('shoulder' + S, q1.setFromAxisAngle(v1.set(0, 0, 1), (S === 'L' ? 1 : -1) * .016 * (s + 1) * br));
    const talk = this.talkW.to(face?.talk ? 1 : 0, dt); if (talk > .01) { const n = a => Math.sin(T * a) * Math.sin(T * a * .37 + 1.3); q1.setFromEuler(new THREE.Euler((.045 * n(3.1) + .05 * (face.jaw || 0) * .6) * talk, .06 * n(1.7) * talk, .05 * n(1.23) * talk)); this.turn('head', q1); }
    this.lean(); this.tuck(dt); this.look(dt, cam, face, g); this.sleeves(); this.hem(); this.softBody(dt); her.scene.updateMatrixWorld(true); this.floor(dt); this.simulate(dt); this.write();
  }

  /** a person before the camera (follow.js) leads the upper body: it leans to where they sit, comes closer with them and takes a share of every turn of the head */
  lean() {
    const L = this.live, k = L?.k ?? 0; if (k < .001) return; const side = clamp(L.x * .010, -.20, .20) * k + L.roll * .12 * k, front = clamp(L.z * .009, -.09, .15) * k, yaw = L.yaw * .20 * k;
    for (const [n, w] of [['spine', .40], ['chest', .35], ['upperChest', .25]]) { this.turn(n, q1.setFromAxisAngle(v1.set(0, 0, 1), -side * w)); this.turn(n, q1.setFromAxisAngle(v1.set(1, 0, 0), front * w)); this.turn(n, q1.setFromAxisAngle(v1.set(0, 1, 0), yaw * w)); }
  }

  /** the clips hold the arms a little away from the body; hanging arms come closer, as in a relaxed stance. Arms that are raised or bent stay as they are */
  tuck(dt) {
    const k = this.tuckW.to(this.group !== 'check' ? 1 : 0, dt), bare = this.bareW.to(this.her.wear.hoodie ? 0 : 1, dt); if (k < .01) return; const B = this.her.bones, st = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
    const c = B.upperChest.getWorldQuaternion(new THREE.Quaternion()), front = new THREE.Vector3(0, 0, 1).applyQuaternion(c), side = new THREE.Vector3(1, 0, 0).applyQuaternion(c), at = n => new THREE.Vector3().setFromMatrixPosition(B[n].matrixWorld);
    for (const [S, sg] of [['L', 1], ['R', -1]]) {
      const e = at('lowerArm' + S), u = e.clone().sub(at('upperArm' + S)).normalize(), f = at('hand' + S).sub(e).normalize(), w0 = st(.70, .90, -u.y) * st(.78, .94, -f.y), w = k * (w0 + (1 - w0) * bare); if (w < .01) continue;
      const T = this.info[this.id]?.tuck?.[S], a = this.now, p = T ? clamp((a?.time ?? 0) / (a?.getClip().duration || 1), 0, 1) * (T.length - 1) : 0, i = Math.floor(p), free = T ? T[i] + ((T[i + 1] ?? T[i]) - T[i]) * (p - i) : 0;
      const top = 9 + bare * (Math.min(free, 22) - 9), aim = 16 - 4 * bare, d = clamp(Math.atan2(u.dot(side) * sg, -u.y) - aim * rad, 0, top * rad) * w; this.turn('upperArm' + S, q1.setFromAxisAngle(front, -sg * d)); this.turn('lowerArm' + S, q1.setFromAxisAngle(front, sg * d * .85));
    }
  }

  look(dt, cam, face, g) {
    const B = this.her.bones, H = B.head, C = B.upperChest; const see = this.gaze && cam ? LOOK[g] ?? .6 : 0, w = this.lookW.to(see && (this.info[this.id].look ?? see), dt), we = this.eyeW.to(see, dt);
    C.getWorldQuaternion(q2).invert(); H.getWorldPosition(v2); const hq = H.getWorldQuaternion(new THREE.Quaternion()); v2.add(v3.set(0, .062, .05).applyQuaternion(hq));
    const ang = v => [Math.atan2(v.x, v.z), Math.atan2(v.y, Math.hypot(v.x, v.z))]; const f = ang(v3.set(0, 0, 1).applyQuaternion(hq).applyQuaternion(q2)); let dy = 0, dp = 0;
    if (cam) { const t = ang(v1.copy(cam.position).sub(v2).applyQuaternion(q2)), back = 1 - clamp((Math.abs(t[0]) - 1.5) / .7, 0, 1); dy = (clamp(t[0], -1.0, 1.0) - f[0]) * w * back; dp = (clamp(t[1], -.55, .50) - f[1]) * w * back * .85; }
    dy = this.yaw.to(clamp(dy, -.95, .95), dt); dp = this.pitch.to(clamp(dp, -.6, .6), dt); const L = this.live, lead = L?.k ?? 0; if (lead) { const t = ang(v3.set(0, 0, 1).applyQuaternion(hq)); dy = dy * (1 - lead) + clamp(L.yaw - t[0], -1.1, 1.1) * lead; dp = dp * (1 - lead) + clamp(L.pitch - t[1], -.75, .75) * lead; } C.getWorldQuaternion(q3); const up = new THREE.Vector3(0, 1, 0).applyQuaternion(q3);
    for (const [n, k] of [['neck', .42], ['head', .58]]) { this.turn(n, q1.setFromAxisAngle(up, dy * k)); v3.set(1, 0, 0).applyQuaternion(H.getWorldQuaternion(new THREE.Quaternion())); this.turn(n, q1.setFromAxisAngle(v3, -dp * k)); }
    if (lead) { const x = v3.set(1, 0, 0).applyQuaternion(H.getWorldQuaternion(new THREE.Quaternion())).y, d = (L.roll + Math.asin(clamp(x, -1, 1))) * lead; for (const [n, k] of [['neck', .4], ['head', .6]]) { const z = new THREE.Vector3(0, 0, 1).applyQuaternion(H.getWorldQuaternion(new THREE.Quaternion())); this.turn(n, q1.setFromAxisAngle(z, -d * k)); } }
    if (face) { let e = [0, 0]; if (cam && we > .02) { H.getWorldQuaternion(q2).invert(); const t = ang(v1.copy(cam.position).sub(v2).applyQuaternion(q2)), in_ = 1 - clamp((Math.abs(t[0]) - .75) / .5, 0, 1); e = [clamp(t[0] / .52, -1, 1) * in_, clamp(t[1] / .42, -1, 1) * in_]; const k = Math.min(1, we * 1.6); e = [e[0] * k, e[1] * k]; } face.lookGoal = e; }
  }

  /** a loose sleeve follows the direction of upper arm and forearm like a tube and never takes over their twist (C = inverse rotation of the chest); returns where the upper arm points, seen from the chest */
  tube(S, C) {
    const B = this.her.bones, R = this.her.rest, to = (a, b) => new THREE.Vector3().subVectors(R[b + S], R[a + S]).normalize(), k = (this.tubes ??= {})[S] ??= { u: to('upperArm', 'lowerArm'), f: to('lowerArm', 'hand'), h: to('hand', 'middle1'), c: new THREE.Quaternion(), d: new THREE.Vector3(), e: new THREE.Vector3(), a: new THREE.Quaternion(), s: new THREE.Quaternion() };
    const way = (o, a, b) => o.setFromMatrixPosition(B[b + S].matrixWorld).sub(v1.setFromMatrixPosition(B[a + S].matrixWorld)).applyQuaternion(C).normalize(); way(k.d, 'upperArm', 'lowerArm'); way(k.e, 'lowerArm', 'hand');
    k.a.setFromUnitVectors(k.u, k.d); B['shoulder' + S].getWorldQuaternion(k.s).premultiply(C).invert(); const up = B['sleeve' + S].quaternion.copy(k.s).multiply(k.a); B['sleeveHalf' + S].quaternion.identity().slerp(up, .5);
    const low = B['sleeveLower' + S].quaternion.setFromUnitVectors(k.f, k.e.applyQuaternion(k.a.invert())); B['sleeveElbow' + S].quaternion.identity().slerp(low, .5);
    // the cuff lies over the back of the hand and goes along with most of the bend of the wrist
    v1.copy(k.h).applyQuaternion(B['hand' + S].getWorldQuaternion(k.s)).applyQuaternion(C).applyQuaternion(k.a).applyQuaternion(k.c.copy(low).invert()); B['sleeveCuff' + S].quaternion.identity().slerp(k.c.setFromUnitVectors(k.h, v1.normalize()), .72); this.thumb(S, C, k); return k.d;
  }

  /** a thumb leaves the sleeve through the opening of the cuff: where a clip spreads it through the cloth, it is turned back to the rim */
  thumb(S, C, k) {
    const w = (this.thumbW ??= { L: new Ease(1, .25), R: new Ease(1, .25) })[S].to(this.her.wear.hoodie && FREE[this.id] !== S ? 1 : 0, this.dt); if (w < .01) return;
    const B = this.her.bones, R = this.her.rest, V = THREE.Vector3, off = (a, b) => new V().subVectors(R[b + S], R[a + S]), P = off('hand', 'thumb1'), T = off('thumb2', 'thumb3'); T.addScaledVector(T, .9).applyQuaternion(B['thumb2' + S].quaternion).add(off('thumb1', 'thumb2')).applyQuaternion(B['thumb1' + S].quaternion).normalize();
    // turn of the cuff against the hand
    const q = B['hand' + S].getWorldQuaternion(new THREE.Quaternion()).premultiply(C).invert().multiply(k.a.invert()).multiply(B['sleeveLower' + S].quaternion).multiply(B['sleeveCuff' + S].quaternion), at = c => new V(S === 'L' ? c[0] : -c[0], c[1], c[2]).applyQuaternion(q), c = at(CUFF.c), n = at(CUFF.n), u = at(CUFF.u), v = at(CUFF.v);
    const p = P.clone().sub(c), h = -p.dot(n), g = T.dot(n); if (h < .004) return; let x = T.dot(u), y = T.dot(v); if (g > .02) { x = p.dot(u) + x * h / g; y = p.dot(v) + y * h / g; } else { x *= 50 * h; y *= 50 * h; }
    const r = Math.hypot(x / CUFF.a, y / CUFF.b); if (r <= 1) return; const to = c.addScaledVector(u, x / r).addScaledVector(v, y / r).sub(P).normalize(); const b = this.layer('thumb1' + S); b.quaternion.premultiply(q3.identity().slerp(q1.setFromUnitVectors(T, to), w)); b.updateMatrixWorld(true);
  }
  sleeves() { this.her.bones.upperChest.getWorldQuaternion(q2).invert(); for (const S of ['L', 'R']) this.tube(S, q2); }

  /** how far the front hem of the hoodie has to ride up so that it lies on a lifted thigh: measured on the skinned thigh for every angle from hanging to pulled up */
  hem() {
    const B = this.her.bones, R = this.her.rest, u = U.uHem.value; B.hips.getWorldQuaternion(q2).invert();
    for (const [i, S] of [[0, 'L'], [1, 'R']]) { const j = R['thigh' + S], d = v1.setFromMatrixPosition(B['calf' + S].matrixWorld).sub(v2.setFromMatrixPosition(B['thigh' + S].matrixWorld)).applyQuaternion(q2).normalize(); const lift = Math.max(0, Math.atan2(d.z, -d.y)) / rad, on = clamp((lift - 8) / 14, 0, 1), up = Math.min(.125, (.9 + .052 * lift + .00055 * lift * lift) * .01) * on * on * (3 - 2 * on), x = j.x + (d.x + (i ? -.07 : .07)) * .10; u.setComponent(i, up); u.setComponent(i + 2, clamp(x, -.16, .16)); }
  }

  softBody(dt) {
    const B = this.her.bones, R = this.her.rest; m1.copy(B.chest.matrixWorld).multiply(new THREE.Matrix4().makeTranslation(-R.chest.x, -R.chest.y, -R.chest.z));
    const hold = this.her.shown('hoodie') ? .44 : .48;   // cotton and cloth hold it a little
    for (const S of ['L', 'R']) {
      const j = this.jig[S], [o, e] = j.update(m1.elements, dt, this.bust * hold), b = this.layer('breast' + S), z = this.bustSize; v1.copy(j.arm); v2.set(v1.x + o[0] + e[0] * .8, v1.y + o[1] + e[1] * .8, v1.z + o[2] + e[2] * .8);
      b.quaternion.setFromUnitVectors(v1.normalize(), v2.normalize()); b.position.x += o[0] * .24; b.position.y += o[1] * .30; b.position.z += o[2] * .34;
      const long = clamp(-(o[1] * .55 + e[1]) / .085, -.16, .20), wide = 1 / Math.sqrt(1 + long); b.scale.set(z * wide, z * (1 + long), z * wide);   // it grows longer when it drops and rounder when it is pushed up; the volume stays
    }
  }

  /** distance the ground has moved under her, for walking on the spot */
  floor(dt) {
    const f = this.info[this.id]?.floor; let v = 0; if (f && this.now) { const n = f.length - 1, D = this.now.getClip().duration, t = (this.now.time / D) * n, i = Math.min(n - 1, t | 0); v = -(f[i + 1] - f[i]) * n / D * this.speed; } this.floorV += (v - this.floorV) * (1 - Math.exp(-dt * 14)); if (Math.abs(this.floorV) < 1e-4) this.floorV = 0; this.travel += this.floorV * dt;
  }

  // ------------------------------------------------------------------ hair and cords
  setupPhysics() {
    const her = this.her, R = her.rest, B = her.bones, rig = her.rig, get = (n, k) => { const a = new Float32Array((k + 1) * 3); for (let i = 0; i <= k; i++) { const p = R[i < k ? `${n}_${i + 1}` : `${n}_end`]; a.set([p.x, p.y, p.z], i * 3); } return a; };
    this.hair = new Chains(rig.hairChains.map(c => ({ name: c.name, fam: c.fam, rest: get(c.name, c.n), rad: c.rad, shape: c.bare && { bare: Float32Array.from(c.bare), worn: Float32Array.from(c.worn) } }))); this.cord = new Chains(rig.strings.map(s => ({ name: 'string' + s.side, fam: 'string', rest: get('string' + s.side, s.n), anchor: s.anchor })));
    for (const c of this.hair.c) for (let i = 0; i < c.n; i++) this.hair.rad[c.o + i] = Math.min(this.hair.rad[c.o + i], c.rad + .002);
    const b = this.hair.c.filter(c => c.fam === 'back').map(c => c.name); this.hair.link(b, .16); for (const S of 'LR') this.hair.bind('hairSide1' + S, 'hairSide2' + S); this.Mh = new THREE.Matrix4(); this.Mc = new THREE.Matrix4(); this.Mg = new THREE.Matrix4(); this.hair.frame2 = this.Mg.elements; this.Ms = this.cord.c.map(() => new THREE.Matrix4());
    const C = her.collider, size = C.dim[0] * C.dim[1] * C.dim[2]; this.torso = new Torso(this.Mc, [0, 1].map(k => new SdfGrid(C, C.data, k * size))); this.skull = new Ellipsoid(this.Mh, [0, 1.476, -.010], [.093, .109, .103]);
    this.wall = new Behind(this.Mc); this.neck = new Capsule(.050); this.arms = ['L', 'R'].flatMap(S => [['upperArm' + S, 'lowerArm' + S, .052, .040], ['lowerArm' + S, 'hand' + S, .045, .032]].map(([a, b_, r, r2]) => { const c = new Capsule(r); c.from = B[a]; c.to = B[b_]; c.dressed = r; c.bare = r2; return c; }));
    this.jig = {}; for (const S of ['L', 'R']) { const g = S === 'L' ? 1 : -1, j = new Heavy([.062 * g, 1.173, .104], [.060 * g, 1.131, .120]); j.arm = new THREE.Vector3(.060 * g - R['breast' + S].x, 1.154 - R['breast' + S].y, .126 - R['breast' + S].z); this.jig[S] = j; }
    // the simulated bones are written straight into the skinning palettes, so take them out of the scene graph
    for (const c of rig.hairChains) B[c.name + '_1'].removeFromParent(); for (const s of rig.strings) B[`string${s.side}_1`].removeFromParent();
    this.skels = [...new Set(Object.values(her.parts).map(m => m.skeleton))]; for (const k of this.skels) { k.baseUpdate = THREE.Skeleton.prototype.update; k.update = () => {}; if (!k.boneTexture) k.computeBoneTexture(); }
    this.sHair = her.parts.hair.skeleton; this.sHood = her.parts.hoodie.skeleton; this.hairSlot = this.slots(this.sHair, this.hair); this.cordSlot = this.slots(this.sHood, this.cord); this.acc = 0; this.first = true; this.prev = null;
  }
  slots(sk, ch) { const ix = new Map(sk.bones.map((b, i) => [b.name, i])); return ch.c.map(c => Array.from({ length: c.n - 1 }, (_, i) => ix.get(`${c.name}_${i + 1}`))); }
  /** read everything the simulation hangs on or bumps into from the posed skeleton: one flat list per frame, so that substeps can be interpolated */
  anchors() {
    const B = this.her.bones, R = this.her.rest, d = this.her.wear.hoodie; const out = this.drv ??= []; let o = 0;
    const from = (e, r) => { for (let i = 0; i < 12; i++) out[o + i] = e[i]; for (let k = 0; k < 3; k++) out[o + 12 + k] = e[12 + k] - (r ? e[k] * r.x + e[4 + k] * r.y + e[8 + k] * r.z : 0); out[o + 15] = 1; o += 16; };
    from(B.head.matrixWorld.elements, R.head); from(B.upperChest.matrixWorld.elements, null); from(B.upperChest.matrixWorld.elements, R.upperChest);
    for (const c of this.cord.c) { const t = this.tmpM ??= new Float64Array(16); t.fill(0); let W = 0; for (const [n, w] of c.anchor) { const m = B[n].matrixWorld.elements, r = R[n]; W += w; for (let i = 0; i < 12; i++) t[i] += w * m[i]; for (let k = 0; k < 3; k++) t[12 + k] += w * (m[12 + k] - m[k] * r.x - m[4 + k] * r.y - m[8 + k] * r.z); } for (let i = 0; i < 16; i++) t[i] /= W; from(t, null); }
    const pt = b => { const e = b.matrixWorld.elements; out[o++] = e[12]; out[o++] = e[13]; out[o++] = e[14]; }; pt(B.neck); pt(B.head); for (const a of this.arms) { a.r = d ? a.dressed : a.bare; pt(a.from); pt(a.to); }
    this.torso.on = d ? 1 : 0; this.wall.z = d ? -.05 : -.035; out.length = o; return out;
  }
  /** hand the driver values (already interpolated) to matrices and colliders */
  drive(v) { let o = 0; const M = m => { for (let i = 0; i < 16; i++) m.elements[i] = v[o++]; }, P = p => { p[0] = v[o++]; p[1] = v[o++]; p[2] = v[o++]; }; M(this.Mh); (this.Mp ??= new Float64Array(16)).set(this.Mc.elements); M(this.Mc); this.torso.prev = this.Mp; M(this.Mg); for (const m of this.Ms) M(m); P(this.neck.a); P(this.neck.b); for (const a of this.arms) { P(a.a); P(a.b); } }
  dressHair() { const k = this.her.wear.hoodie ? 'worn' : 'bare'; if (this.shape === k) return; this.shape = k; for (const c of this.hair.c) if (c.shape) { c.start = c.shape[k]; c.goal = c.fam.startsWith('side') ? freely(c.start) : c.start; } this.first = true; }
  simulate(dt) {
    this.dressHair(); const now = Float64Array.from(this.anchors()), mh = () => this.Mh.elements, ms = c => this.Ms[this.cord.c.indexOf(c)].elements, H = 1 / 120; this.mh = mh; this.ms = ms; this.col ??= [this.torso, this.wall, this.skull, this.neck, ...this.arms]; this.ccol ??= [this.torso, ...this.arms]; this.hair.cols = this.col; this.hair.bed = this.torso;
    if (this.first || !this.prev) { this.first = false; this.drive(now); this.hair.reset(mh); this.cord.reset(ms); this.settle(now); return; }
    if (!this.hairOn) { this.drive(now); this.hair.reset(mh); this.cord.reset(ms); this.prev = now; return; }
    const w = this.wind(); this.hair.wind = w; this.cord.wind = [w[0] * .5, w[1] * .5, w[2] * .5]; this.acc = Math.min(this.acc + dt, .1); const n = Math.floor(this.acc / H); this.acc -= n * H; if (!n) return;
    const a = this.prev, v = this.lerp ??= new Float64Array(now.length); for (let i = 1; i <= n; i++) { const k = i / n; for (let j = 0; j < v.length; j++) v[j] = a[j] + (now[j] - a[j]) * k; this.drive(v); this.hair.step(H, mh, this.col); this.cord.step(H, ms, this.ccol); }
    this.prev = now;
  }
  wind() { const T = this.time, a = this.windOn ? this.windK ?? 1 : 0, g = a * (2.6 + 1.8 * Math.sin(T * .9) + 1.2 * Math.sin(T * 2.3 + 1)); return [g * .85 + a * .5 * Math.sin(T * 3.7), g * .10, -g * .35 - this.floorV * 1.7]; }
  /** let hair and cords come to rest after a jump cut (loading, outfit change) */
  settle(now, n = 150) { this.drive(now); this.drive(now); for (let i = 0; i < n; i++) { this.hair.step(1 / 120, this.mh, this.col); this.cord.step(1 / 120, this.ms, this.ccol); if (i < n * .8) for (const c of [this.hair, this.cord]) for (let k = 0; k < c.q.length; k++) c.q[k] += (c.p[k] - c.q[k]) * .08; } this.prev = now; this.acc = 0; }
  write() {
    for (const k of this.skels) k.baseUpdate.call(k);
    const put = (sk, chains, slot, M) => { const out = sk.boneMatrices; let ci = 0, last = null; chains.matrices(M, (c, i, r, x, y, z) => { if (c !== last) { ci = chains.c.indexOf(c); last = c; } const o = slot[ci][i] * 16, p = c.rest, a = p[i * 3], b = p[i * 3 + 1], d = p[i * 3 + 2]; out[o] = r[0]; out[o + 1] = r[1]; out[o + 2] = r[2]; out[o + 3] = 0; out[o + 4] = r[3]; out[o + 5] = r[4]; out[o + 6] = r[5]; out[o + 7] = 0; out[o + 8] = r[6]; out[o + 9] = r[7]; out[o + 10] = r[8]; out[o + 11] = 0; out[o + 12] = x - r[0] * a - r[3] * b - r[6] * d; out[o + 13] = y - r[1] * a - r[4] * b - r[7] * d; out[o + 14] = z - r[2] * a - r[5] * b - r[8] * d; out[o + 15] = 1; }); sk.boneTexture.needsUpdate = true; };
    put(this.sHair, this.hair, this.hairSlot, () => this.Mh.elements); put(this.sHood, this.cord, this.cordSlot, c => this.Ms[this.cord.c.indexOf(c)].elements);
  }
}
