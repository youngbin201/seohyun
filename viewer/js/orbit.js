// Free inspection camera: turns without any stop (also over the head and under the feet), zooms towards the spot under the pointer, slides anywhere.
import * as THREE from '../vendor/three.module.js';

const TAU = Math.PI * 2, NEAREST = .045, FARTHEST = 14, wrap = a => a - TAU * Math.round(a / TAU), X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3(), E = new THREE.Euler(0, 0, 0, 'YXZ');
const pose = () => ({ t: new THREE.Vector3(), yaw: 0, el: 0, r: 4.5 }), copy = (a, b) => { a.t.copy(b.t); a.yaw = b.yaw; a.el = b.el; a.r = b.r; };

export class Orbit extends THREE.EventDispatcher {
  /** pick(x, y) -> the point of her that is drawn at this place of the window, or null */
  constructor(cam, el, pick) {
    super(); this.cam = cam; this.el = el; this.pick = pick; this.now = pose(); this.goal = pose(); this.spin = 0; this.fly = null; this.p = new Map(); this.wheel = { t: -1e9, x: 0, y: 0, at: null }; this.tap = null;
    el.addEventListener('pointerdown', e => this.down(e)); el.addEventListener('pointermove', e => this.move(e)); for (const n of ['pointerup', 'pointercancel', 'lostpointercapture']) el.addEventListener(n, e => this.up(e, n));
    el.addEventListener('contextmenu', e => e.preventDefault()); el.addEventListener('wheel', e => this.roll(e), { passive: false }); el.addEventListener('mousedown', e => { if (e.button === 1) e.preventDefault(); });
  }
  get target() { return this.now.t; }
  /** metres per pixel at a depth */
  unit(d) { return 2 * d * Math.tan(this.cam.fov * Math.PI / 360) / (this.cam.zoom * innerHeight); }
  /** jump to a pose */
  set(t, yaw, el, r) { const g = this.goal; g.t.copy(t); g.yaw = yaw; g.el = el; g.r = r; copy(this.now, g); this.fly = null; this.place(); }
  /** travel to a pose on the shortest way */
  go(t, yaw, el, r, time) { const a = pose(); copy(a, this.now); a.el = wrap(a.el); a.yaw = wrap(a.yaw); const b = { t: t.clone(), yaw: a.yaw + wrap(yaw - a.yaw), el, r }; if (!(time > 0)) return this.set(b.t, b.yaw, b.el, b.r); this.fly = { u: 0, time, a, b }; }
  /** the hand takes over: any running flight stops where it is */
  take() { if (this.fly) { this.fly = null; copy(this.goal, this.now); } this.dispatchEvent({ type: 'start' }); }

  turn(dx, dy) { const k = TAU / innerHeight * .85; this.goal.yaw -= dx * k * (this.flip ? -1 : 1); this.goal.el += dy * k; }
  slide(dx, dy, d = this.now.r) { this.loose = true; const u = this.unit(d), q = this.cam.quaternion; this.goal.t.addScaledVector(X.set(1, 0, 0).applyQuaternion(q), -dx * u).addScaledVector(Y.set(0, 1, 0).applyQuaternion(q), dy * u); if (this.goal.t.length() > 8) this.goal.t.setLength(8); }
  /** scale the whole view about a point, so that the point keeps its place on the screen */
  zoom(s, at) {
    this.loose = true; const g = this.goal, eye = this.eye(g, X), d = at ? eye.distanceTo(at) : g.r; s = Math.max(s, Math.min(1, NEAREST / d), Math.min(1, NEAREST / g.r)); s = Math.min(s, Math.max(1, FARTHEST / g.r)); if (at) g.t.sub(at).multiplyScalar(s).add(at); g.r *= s;
  }
  eye(g, out) { const c = Math.cos(g.el); return out.set(Math.sin(g.yaw) * c, Math.sin(g.el), Math.cos(g.yaw) * c).multiplyScalar(g.r).add(g.t); }
  /** after sliding or zooming the pivot can hang in the air: bring it to the surface in the middle of the picture; the picture itself does not change */
  settle() {
    if (!this.loose || this.now.r > 1.5) return; this.loose = false; const v = this.cam.view, x = v ? innerWidth / 2 - v.offsetX : innerWidth / 2, y = v ? innerHeight / 2 - v.offsetY : innerHeight / 2, at = this.pick(x, y); if (!at) return; const g = this.now, d = at.distanceTo(this.cam.position); if (d > g.r - .22 && d < g.r + .03) return;
    const r = d + Math.min(.05, d * .2); Z.set(0, 0, -1).applyQuaternion(this.cam.quaternion); g.t.copy(this.cam.position).addScaledVector(Z, r); g.r = r; copy(this.goal, g);
  }

  down(e) {
    this.el.setPointerCapture?.(e.pointerId); this.p.set(e.pointerId, { x: e.clientX, y: e.clientY }); const n = this.p.size;
    if (n === 1) { this.pan = e.pointerType !== 'touch' && (e.button !== 0 || e.shiftKey || e.ctrlKey || e.metaKey); this.moved = 0; this.held = false; this.t0 = e.timeStamp; } else this.moved = 99; if (n === 2) { this.begin(); this.two(true); }
  }
  /** a drag really starts */
  begin() { if (this.held) return; this.held = true; this.take(); if (this.pan) { const P = this.pick(...this.first()); this.depth = P ? this.ahead(P) : this.now.r; } else if (this.p.size === 1) this.settle(); this.flip = Math.cos(this.now.el) < 0; }
  first() { const a = this.p.values().next().value; return [a.x, a.y]; }
  ahead(P) { return Math.max(.02, Y.subVectors(P, this.cam.position).dot(Z.set(0, 0, -1).applyQuaternion(this.cam.quaternion))); }
  two(start) {
    const [a, b] = [...this.p.values()], x = (a.x + b.x) / 2, y = (a.y + b.y) / 2, d = Math.max(12, Math.hypot(a.x - b.x, a.y - b.y)); if (start) { this.at = this.pick(x, y); this.depth = this.at ? this.ahead(this.at) : this.now.r; }
    else { this.slide(x - this.pin.x, y - this.pin.y, this.at ? this.ahead(this.at) : this.now.r); this.zoom(this.pin.d / d, this.at); } this.pin = { x, y, d };
  }
  move(e) {
    const a = this.p.get(e.pointerId); if (!a) return; const dx = e.clientX - a.x, dy = e.clientY - a.y; this.moved += Math.hypot(dx, dy); if (!this.held && this.moved < 4) return; if (!this.held) this.begin(); a.x = e.clientX; a.y = e.clientY;
    if (this.p.size === 1) this.pan ? this.slide(dx, dy, this.depth) : this.turn(dx, dy); else if (this.p.size === 2) this.two();
  }
  up(e, how) {
    if (!this.p.delete(e.pointerId)) return; if (this.p.size === 2) this.two(true); if (this.p.size === 1) { this.pan = false; this.flip = Math.cos(this.now.el) < 0; } if (this.p.size) return; this.held = false;
    if (how !== 'pointerup' || this.moved > 6 || e.button > 0 || e.timeStamp - this.t0 > 350) { this.tap = null; return; }
    const t = this.tap; if (t && e.timeStamp - t.t < 340 && Math.hypot(e.clientX - t.x, e.clientY - t.y) < 26) { this.tap = null; this.dispatchEvent({ type: 'double', at: this.pick(e.clientX, e.clientY) }); } else this.tap = { t: e.timeStamp, x: e.clientX, y: e.clientY };
  }
  roll(e) {
    e.preventDefault(); const w = this.wheel, near = e.timeStamp - w.t < 220 && Math.hypot(e.clientX - w.x, e.clientY - w.y) < 5; let d = e.deltaY * (e.deltaMode === 1 ? 18 : e.deltaMode === 2 ? 300 : 1) * (e.ctrlKey ? 6 : 1); d = Math.max(-240, Math.min(240, d)); this.take();
    if (!near) w.at = this.pick(e.clientX, e.clientY) || null; Object.assign(w, { t: e.timeStamp, x: e.clientX, y: e.clientY }); if (d < 0 && !w.at) { const v = this.cam.view; w.at = this.pick(innerWidth / 2 - (v?.offsetX || 0), innerHeight / 2 - (v?.offsetY || 0)); } this.zoom(Math.exp(d * .0016), d < 0 ? w.at : null);
  }

  update(dt) {
    const n = this.now, g = this.goal, f = this.fly;
    if (f) { f.u = Math.min(1, f.u + dt / f.time); const u = f.u, k = u * u * u * (u * (6 * u - 15) + 10), l = (a, b) => a + (b - a) * k; n.t.lerpVectors(f.a.t, f.b.t, k); n.yaw = l(f.a.yaw, f.b.yaw); n.el = l(f.a.el, f.b.el); n.r = l(f.a.r, f.b.r); copy(g, n); if (u >= 1) this.fly = null; }
    else { if (this.spin && !this.held) { g.yaw += this.spin * dt; n.yaw += this.spin * dt; } const k = 1 - Math.exp(-dt * 20); n.t.lerp(g.t, k); n.yaw += (g.yaw - n.yaw) * k; n.el += (g.el - n.el) * k; n.r += (g.r - n.r) * k; }
    this.place();
  }
  place() { const n = this.now, c = this.cam; this.eye(n, c.position); c.quaternion.setFromEuler(E.set(-n.el, n.yaw, 0)); c.near = Math.min(.08, Math.max(.004, n.r * .12)); c.updateMatrixWorld(); }
}
