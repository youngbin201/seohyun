// Boots the viewer: renderer, camera, character, stage and the frame loop. The panel lives in ui.js.
import * as THREE from '../vendor/three.module.js';
import { Orbit } from './orbit.js';
import { U } from './shading.js';
import { Pipeline } from './pipeline.js';
import { Character } from './character.js';
import { Face } from './face.js';
import { Motion } from './motion.js';
import { Follow } from './follow.js';
import { Stage } from './stage.js';
import { Overlay } from './overlay.js';
import { mountUI, progress, failed } from './ui.js';

const still = new URLSearchParams(location.search).has('still'), canvas = document.getElementById('view');
const FOV = 24, rad = Math.PI / 180, clamp = THREE.MathUtils.clamp;
export const app = { THREE, U, paused: false, wake: 0, opt: { lightAz: 0, lightEl: 0, follow: false, bright: 1, shadow: true, bloom: 1, floor: true }, spin: false, free: { x: 0, y: 0, w: 1, h: 1 }, fps: 0 };
window.app = app;

/** views[name] = [what she is framed by, azimuth, elevation, visible height in metres] */
export const VIEWS = {
  full: { label: '전신', at: 'body', az: 0, el: 3, h: 1.86 }, bust: { label: '상반신', at: 'chest', az: 0, el: 2, h: .86 }, face: { label: '얼굴', at: 'face', az: 0, el: 0, h: .40 }, half: { label: '반측면', at: 'face', az: 38, el: 2, h: .42 },
  side: { label: '옆모습', at: 'face', az: 90, el: 0, h: .44 }, back: { label: '뒷모습', at: 'body', az: 180, el: 4, h: 1.86 }, live: { at: 'live', az: 0, el: 1, h: .68 }, low: { label: '아래에서', at: 'face', az: 18, el: -30, h: .44 }, high: { label: '위에서', at: 'face', az: -22, el: 36, h: .46 },
};

app.VIEWS = VIEWS;

function build() {
  const renderer = app.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance', stencil: false, depth: false });
  renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.toneMapping = THREE.NoToneMapping;
  app.scene = new THREE.Scene(); app.cam = new THREE.PerspectiveCamera(FOV, 1, .08, 40); app.pipe = new Pipeline(renderer); app.her = new Character(renderer);
  app.orbit = new Orbit(app.cam, canvas, (x, y) => app.pick(x, y)); canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); failed('그래픽 장치 연결이 끊겼어요. 새로고침하면 다시 열려요.'); });
}

// ------------------------------------------------------------------ size, free area beside the panel, adaptive resolution
const res = app.res = { k: 1, cap: 1, good: 0, t: 0, n: 0, wait: 40, hold: false };
app.size = () => {
  const w = innerWidth, h = innerHeight, k = Math.min(devicePixelRatio || 1, 2) * res.k; app.renderer.setPixelRatio(k); app.renderer.setSize(w, h, false); app.cam.aspect = w / h; app.pipe.size(Math.max(2, Math.round(w * k)), Math.max(2, Math.round(h * k))); app.layout?.(); lens();
};
/** the character is centred in the part of the window the panel leaves free */
function lens(f = app.free) { const w = innerWidth, h = innerHeight, c = app.cam; c.zoom = f.h; c.setViewOffset(w, h, w * (.5 - (f.x + f.w / 2)), h * (.5 - (f.y + f.h / 2)), w, h); }
function adapt(ms) {
  if (ms > 400 || res.hold) return; res.t += ms; if (++res.n < res.wait) return; const a = res.t / res.n; res.t = res.n = 0; app.fps = 1000 / a; const min = .55 / Math.min(devicePixelRatio || 1, 2) * 1.0;
  if (a > 25 && res.k > min) { res.cap = res.k; res.k = Math.max(min, res.k * (a > 42 ? .72 : .86)); res.good = 0; res.wait = 40; app.size(); } else if (a > 30 && !app.lite) { app.lite = true; } else if (a < 17.6 && res.k < 1) { if (++res.good > (res.k * 1.12 >= res.cap ? 24 : 5)) { res.k = Math.min(1, res.k * 1.12); res.good = 0; app.size(); } } else res.good = 0;
}

// ------------------------------------------------------------------ camera
const bone = n => new THREE.Vector3().setFromMatrixPosition(app.her.bones[n].matrixWorld);
function focus(at) { const seated = app.motion.info[app.motion.id]?.seat; if (at === 'face') { const m = app.her.bones.head.matrixWorld; return new THREE.Vector3(0, .062, .022).applyMatrix4(m); } if (at === 'live') { const c = bone('upperChest'); return c.set(c.x * .3, c.y + .135, c.z * .3); } if (at === 'chest') return bone('upperChest').setX(bone('upperChest').x * .5).add(new THREE.Vector3(0, .045, 0)); const top = bone('head').y + .19; return new THREE.Vector3(0, top / 2 + .005, seated ? .12 : 0); }
app.view = (name, time = .9, at = null) => {
  const v = VIEWS[name]; if (!v) return; app.viewName = name; const f = app.goal ?? app.free, seated = app.motion.info[app.motion.id]?.seat, H = v.at === 'body' && seated ? 1.45 : v.h, W = v.at === 'body' ? .98 : H * .92, k = Math.tan(FOV / 2 * rad), a = innerWidth * f.w / (innerHeight * f.h); app.flyTo(at || focus(v.at), v.az, v.el, Math.max(H / 2 / k, W / 2 / (k * a)), time);
};
app.flyTo = (target, az, el, dist, time) => app.orbit.go(target, az * rad, el * rad, dist, matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : time);
/** closer to one spot of her, seen from the same side */
app.near = at => { const o = app.orbit.now; app.flyTo(at, o.yaw / rad, o.el / rad, clamp(o.r * .38, .22, .9), .6); };
/** what is drawn at this place of the window: a point in the world or null */
const pc = new THREE.PerspectiveCamera(), ray = new THREE.Vector3();
app.pick = (x, y) => { const w = innerWidth, h = innerHeight, c = app.cam, v = c.view; if (!v) return null; const d = app.pipe.depthAt(app.scene, app.her.casters, c, pc, x, y); if (!(d > 0)) return null; ray.set(x / w * 2 - 1, 1 - y / h * 2, .5).unproject(c).sub(c.position); const f = ray.dot(new THREE.Vector3(0, 0, -1).applyQuaternion(c.quaternion)); return ray.multiplyScalar(d / f).add(c.position).clone(); };
/** a chosen view stays on her when she sits down or gets up: waits until she has settled, so hops and dance steps do not shake the camera */
const aim = new THREE.Vector3(), was = new THREE.Vector3(); let aimAt = '', settled = 0;
function follow(dt) {
  const v = VIEWS[app.viewName]; if (!v || !(dt > 0)) return; const f = focus(v.at); if (aimAt !== v.at) { aimAt = v.at; aim.copy(f); } was.copy(aim); aim.lerp(f, 1 - Math.exp(-dt / .22));
  settled = !app.orbit.fly && was.distanceTo(aim) < .06 * dt && aim.distanceTo(app.orbit.target) > .05 ? settled + dt : 0; if (settled > .12) { settled = 0; app.view(app.viewName, .7, aim.clone()); }
}
function camera(dt) { follow(dt); app.orbit.spin = app.spin ? .168 : 0; app.orbit.update(dt); }
/** fixed camera for test renders */
app.shot = (tx, ty, tz, az, el, dist, fov = FOV) => { app.cam.fov = fov; lens(); app.orbit.set(new THREE.Vector3(tx, ty, tz), az * rad, el * rad, dist); lens(); };

// ------------------------------------------------------------------ one frame
const hc = new THREE.Vector3(), fw = new THREE.Vector3(), up = new THREE.Vector3(), mid = new THREE.Vector3(0, .83, 0);
app.step = (t, dt = 1 / 60) => { for (let i = 0; i < Math.round(t / dt); i++) move(dt); app.fresh = true; };
function move(dt) { app.motion.update(dt, app.cam, app.face); app.face.update(dt); }
app.simulate = dt => {
  const m = app.motion; if (app.paused) { if (app.wake <= 0) return; app.wake--; const s = m.speed; m.speed = 0; move(dt); m.speed = s; } else move(dt);
};
/** depth picture: white to black spans just the part of her that is in the frame, so that small forms show */
const dp = new THREE.Vector3(), dn = new THREE.Vector3(), PARTS = ['head', 'neck', 'upperChest', 'spine', 'hips', ...['upperArm', 'lowerArm', 'hand', 'thigh', 'calf', 'foot'].flatMap(n => [n + 'L', n + 'R'])];
function depth(d) {
  if (U.uMode.value !== 5) return; let a = 1e9, b = 0;
  for (const n of PARTS) { const o = app.her.bones[n]; if (!o) continue; dp.setFromMatrixPosition(o.matrixWorld); if (n === 'head') dp.y += .06; const l = dp.distanceTo(app.cam.position); dn.copy(dp).project(app.cam); if (Math.abs(dn.x) > 1 || Math.abs(dn.y) > 1 || dn.z > 1) continue; a = Math.min(a, l); b = Math.max(b, l); }
  if (!b) a = b = d; U.uDepthR.value.set(Math.max(.05, a - .15), b + .13);
}
/** how far an arm is raised against the line of the chest: 0 hanging, 1 well above the shoulder */
const va = new THREE.Vector3(), vb = new THREE.Vector3(), vc = new THREE.Vector3();
const raised = (B, side) => THREE.MathUtils.smoothstep(va.setFromMatrixPosition(B['lowerArm' + side].matrixWorld).sub(vb.setFromMatrixPosition(B['upperArm' + side].matrixWorld)).normalize().dot(vc.setFromMatrixColumn(B.upperChest.matrixWorld, 1).normalize()), -.62, .02);

app.frame = (dt = 0) => {
  const { cam, pipe, scene, orbit, stage, her, motion, overlay } = app, m = her.bones.head.matrixWorld; cam.updateMatrixWorld(); const d = cam.position.distanceTo(orbit.target); depth(d); app.opt.yaw = orbit.now.yaw; stage.update(dt, cam, motion, pipe, app.opt); overlay.update(d);
  U.uHeadM.value.copy(m); U.uArm.value.set(raised(her.bones, 'L'), raised(her.bones, 'R')); fw.setFromMatrixColumn(m, 2).normalize(); hc.setFromMatrixPosition(m).addScaledVector(up.setFromMatrixColumn(m, 1), .08).addScaledVector(fw, .05);
  /** shadows are drawn once even when switched off: a map that was never drawn stops every material that reads it */
  if (!app.lit || (U.uShadowOn.value > .5 && !(app.lite && (app.odd = !app.odd)))) { pipe.shadows(scene, her.casters, mid, hc, fw); app.lit = true; }
  pipe.render(scene, cam);
};

async function start(saved) {
  try { build(); } catch (e) { console.error(e); return failed('이 브라우저에서 3D 화면(WebGL2)을 켤 수 없어요. 최신 크롬이나 사파리로 열어 주세요.'); }
  try { await app.her.load('assets/', progress); } catch (e) { console.error(e); return failed('캐릭터 파일을 불러오지 못했어요. 연결을 확인하고 새로고침해 주세요.'); }
  const { her, scene } = app; her.attach(scene); app.face = new Face(her); app.motion = new Motion(her); app.stage = new Stage(scene, her); app.overlay = new Overlay(scene, her, app.motion); app.follow = new Follow(); app.face.live = app.motion.live = app.follow.live; app.motion.play('idle', 0); app.size(); addEventListener('resize', () => { app.size(); app.refit?.(); });
  if (still) { app.face.autoBlink = false; app.shot(0, 1.2, 0, 0, 0, 2.6); app.face.update(1); app.step(.1); document.body.classList.add('still'); app.ready = true; return; }
  app.orbit.set(new THREE.Vector3(0, .84, 0), 0, .02, 5); app.step(.1); mountUI(app, saved || {}); app.lens = lens; let last = performance.now(); app.ready = true; canvas.dispatchEvent(new Event('ready'));
  (function loop(now) { requestAnimationFrame(loop); const ms = now - last; last = now; const dt = clamp(ms / 1000, 0, .05); app.tick?.(dt); app.follow.update(dt); camera(dt); lens(); app.simulate(dt); app.frame(dt); if (!document.hidden) adapt(ms); })(last);
}
start({});
