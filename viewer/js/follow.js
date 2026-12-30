// She follows the person before the webcam. The camera picture goes to tracker.js, numbers come back, and here they turn into her head, body, eyes, brows and mouth.
const rad = Math.PI / 180, clamp = (x, a, b) => Math.min(b, Math.max(a, x)), part = (x, a, b) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }, ramp = (x, a, b) => clamp((x - a) / (b - a), 0, 1), mid = a => { const s = [...a].sort((x, y) => x - y); return s[s.length >> 1]; };

/** quiet when little moves, quick when much moves (1 euro filter) */
class Calm { constructor(cut, quick) { this.cut = cut; this.quick = quick; this.x = null; this.d = 0; } to(x, dt) { if (this.x === null) { this.x = x; return x; } const a = f => 1 / (1 + 1 / (2 * Math.PI * f * dt)); this.d += ((x - this.x) / dt - this.d) * a(1); this.x += (x - this.x) * a(this.cut + this.quick * Math.abs(this.d)); return this.x; } }

/** how the head is turned, in radians: yaw to the subject's left, pitch up, roll towards the left shoulder; where it is, in centimetres */
function posture(m) { const l = Math.hypot(m[8], m[9], m[10]), fx = m[8] / l, fy = m[9] / l, fz = m[10] / l; return { yaw: Math.atan2(fx, fz), pitch: Math.asin(clamp(fy, -1, 1)), roll: -Math.atan2(m[1], Math.hypot(m[0], m[2])), x: m[12], y: m[13], z: m[14] }; }

const MOVE = { yaw: [1.3, 1.6], pitch: [1.1, 1.6], roll: [1.1, 1.6], x: [1.1, .10], y: [1.1, .10], z: [.8, .08] }, TELL = { off: '', ask: '브라우저가 카메라를 써도 되는지 물으면 허용해 주세요', load: '얼굴 인식을 준비하는 중이에요', find: '얼굴을 찾는 중이에요. 화면에 얼굴이 다 나오게 앉아 주세요', hold: '앞을 보고 편한 표정으로 잠깐만 있어 주세요', on: '따라 하는 중이에요', lost: '얼굴이 안 보여요. 화면 안으로 들어와 주세요' };

export class Follow {
  constructor() { this.state = 'off'; this.note = ''; this.set = { mirror: true, head: 1, mouth: 1, lids: 1 }; this.onchange = null; this.live = { k: 0, yaw: 0, pitch: 0, roll: 0, x: 0, z: 0, eyes: [0, 0], lid: { _L: 0, _R: 0 }, open: 0, w: {} }; this.job = 0; this.fps = 0; }
  get on() { return this.state !== 'off' && this.state !== 'failed'; }
  tell(state, note = TELL[state] ?? '') { if (state === this.state && note === this.note) return; this.state = state; this.note = note; this.onchange?.(); }

  /** call it from a click. The first yes to the camera can reload the page */
  async start(device) {
    if (this.on) this.stop(); const job = ++this.job; if (!navigator.mediaDevices?.getUserMedia) return this.fail('이 브라우저에서는 카메라를 쓸 수 없어요. 크롬 같은 브라우저로 열어 주세요.');
    this.tell('ask'); let s; try { s = await navigator.mediaDevices.getUserMedia({ audio: false, video: { width: { ideal: 640 }, height: { ideal: 480 }, frameRate: { ideal: 30 }, ...(device ? { deviceId: { exact: device } } : { facingMode: 'user' }) } }); }
    catch (e) { if (job !== this.job) return; const n = e?.name; if (device && /Overconstrained|NotFound/.test(n)) return this.start(); return this.fail(n === 'NotFoundError' ? '연결된 카메라가 없어요. 웹캠을 꽂고 다시 눌러 주세요.' : n === 'NotReadableError' || n === 'AbortError' ? '다른 프로그램이 카메라를 쓰고 있어요. 그걸 끄고 다시 눌러 주세요.' : '카메라 허용이 안 됐어요. 방금 허용했다면 한 번 더 눌러 주세요. 물어보지도 않았다면 주소창 옆 카메라 권한을 켜거나, Claude 앱이 아니라 크롬에서 이 페이지를 열어 주세요.', n); }
    if (job !== this.job) { s.getTracks().forEach(t => t.stop()); return; }
    this.stream = s; const track = s.getVideoTracks()[0]; this.device = track.getSettings?.().deviceId ?? ''; track.onended = () => { if (this.stream === s) this.fail('카메라 연결이 끊겼어요. 다시 켜 주세요.'); };
    const v = this.video = document.createElement('video'); v.muted = v.playsInline = v.autoplay = true; v.srcObject = s; v.play().catch(() => {}); this.busy = false; this.seen = -1; this.reset(); this.tell(this.ready ? 'find' : 'load'); this.work();
    try { this.cameras = (await navigator.mediaDevices.enumerateDevices()).filter(d => d.kind === 'videoinput').map((d, i) => [d.deviceId, d.label || `카메라 ${i + 1}`]); } catch { this.cameras = []; } if (job === this.job) this.onchange?.();
  }
  work() {
    if (this.worker) return; let w; try { w = this.worker = new Worker(new URL('./tracker.js', import.meta.url), { type: 'module' }); } catch (e) { return this.fail('얼굴 인식을 시작하지 못했어요. 새로고침하고 다시 눌러 주세요.', e); } const lost = e => { if (this.worker !== w) return; w.terminate(); this.worker = null; this.ready = false; if (this.on) this.fail('얼굴 인식을 불러오지 못했어요. 연결을 확인하고 다시 눌러 주세요.', e); };
    w.onerror = e => lost(e.message); w.onmessage = ({ data: d }) => { if (d.failed) return lost(d.failed); if (d.ready) { this.ready = true; if (this.state === 'load') this.tell('find'); return; } if (d.load !== undefined) { if (this.state === 'load') this.tell('load', `${TELL.load} ${Math.round(d.load * 100)}%`); return; } this.busy = false; if (this.on) this.take(d); };
  }
  stop() { this.job++; const s = this.stream; this.stream = null; s?.getTracks().forEach(t => t.stop()); if (this.video) { this.video.srcObject = null; this.video = null; } this.dots = null; this.tell('off'); }
  fail(note, why) { if (why) console.warn('follow:', why); this.stop(); this.tell('failed', note); }
  /** the way the person sits and looks now becomes her looking straight ahead; wait = seconds until it is measured */
  center(wait = 1.2) { if (!this.on || !this.ready) return; this.wait = wait; this.still = []; this.tell('hold'); }
  reset() { this.zero = null; this.still = []; this.wait = 1.2; this.last = 0; this.calm = {}; for (const k in MOVE) this.calm[k] = new Calm(...MOVE[k]); this.aim = null; this.gone = 0; }

  /** one answer of the tracker */
  take(d) {
    this.dots = d.face ? d.dots : null; const real = this.last ? clamp((d.time - this.last) / 1000, .005, 1) : .033, dt = Math.min(real, .2); this.fps += (1 / real - this.fps) * .1; this.last = d.time; if (d.error) console.warn('tracker:', d.error); if (!d.face) return; this.gone = 0;
    const p = posture(d.pose), z = d.size, s = d.shapes; for (const k in p) p[k] = this.calm[k].to(p[k], dt); if (this.state === 'find') this.center(); else if (this.state === 'lost') this.tell('on');
    if (this.state === 'hold') {
      if ((this.wait -= real) > 0) return; this.still.push([p.yaw, p.pitch, p.roll, p.x, p.y, p.z, ...z.gaze, ...z.lids, ...z.inner, ...z.outer, z.wide, z.gap, s.jawOpen, s.mouthPucker, s.mouthFunnel, (s.mouthSmileLeft + s.mouthSmileRight) / 2, (s.browDownLeft + s.browDownRight) / 2, (s.mouthFrownLeft + s.mouthFrownRight) / 2, s.mouthShrugLower, s.eyeLookUpLeft - s.eyeLookDownLeft, (s.eyeLookOutLeft + s.eyeLookInRight - s.eyeLookInLeft - s.eyeLookOutRight) / 2]); this.wait = 0; if ((this.held = (this.still.length > 1 ? this.held : 0) + real) < .7 || this.still.length < 6) return;
      const m = this.still[0].map((_, i) => mid(this.still.map(r => r[i]))); this.zero = { yaw: m[0], pitch: m[1], roll: m[2], x: m[3], y: m[4], z: m[5], gaze: [m[6], m[7]], lids: [m[8], m[9]], inner: [m[10], m[11]], outer: [m[12], m[13]], wide: m[14], gap: m[15], jaw: m[16], puc: m[17], fun: m[18], smile: m[19], down: m[20], frown: m[21], shrug: m[22], up: m[23], side: m[24] }; this.tell('on');
    }
    if (this.zero) this.aim = this.read(p, z, s, this.zero);
  }

  /** the person's face, compared with the same face at rest, as weights of her own shapes */
  read(p, z, s, o) {
    const { mirror, head, mouth, lids } = this.set, sg = mirror ? -1 : 1, yaw = p.yaw - o.yaw, pitch = p.pitch - o.pitch, roll = p.roll - o.roll, turned = Math.abs(yaw) / rad, off = .0035 * Math.max(0, Math.abs(pitch) / rad - 8) + .003 * Math.max(0, turned - 12), W = {};
    // ---- lids: how far each one is closed; one eye alone only when they clearly differ, and never when the head is turned far away
    const shut = i => 1 - ramp(z.lids[i] / o.lids[i], .34 + .10 * (lids - 1), .80 + .12 * (lids - 1)), a = shut(0), b = shut(1), both = (a + b) / 2, own = part(Math.abs(a - b), .34, .60) * (1 - part(turned, 22, 34)); let lid = [both + (a - both) * own, both + (b - both) * own].map(x => part(x, .06, .92));
    const wide = part((z.lids[0] / o.lids[0] + z.lids[1] / o.lids[1]) / 2, 1.13, 1.32);
    // ---- brows: height above the eyes, less what closing the eyes and tipping the head do to it
    const lift = (n, i, k) => z[n][i] / o[n][i] - 1 - k * both, dead = .025 + off, up = [0, 1].map(i => part(lift('outer', i, .075), dead, dead + .10)), inn = [0, 1].map(i => part(lift('inner', i, .03), dead, dead + .085)), low = [0, 1].map(i => Math.max(part(-lift('outer', i, .075), dead, dead + .055), part((s.browDownLeft + s.browDownRight) / 2 - o.down, .12, .5)));
    // ---- mouth: opening and width come from the lips themselves, their form from the expression scores
    const gap = z.gap - o.gap, open = ramp(gap * mouth, .010, .21) ** .85, shutM = 1 - ramp(gap, .010, .045), wr = z.wide / o.wide - (1 - .45 * Math.max(0, gap)), sl = s.mouthSmileLeft, sr = s.mouthSmileRight, smile = part((Math.min(sl, sr) + (sl + sr) / 2) / 2 - o.smile, .14, .74);
    const round = Math.max(part(-wr, .04, .15), part(s.mouthFunnel - o.fun + (s.mouthPucker - o.puc) * .6, .30, .75)) * (1 - smile), flat = part(wr, .07, .22) * (1 - smile) * (1 - round), rest = Math.max(0, 1 - round - flat), some = (1 - open) * (1 - shutM);
    W.m_laugh = open * smile; W.m_O = open * round * (1 - smile); W.m_E = (open * flat + some * flat * .35) * (1 - smile); W.m_A = open * rest * (1 - smile); W.m_U = some * round; W.m_I = some * flat * .75; W.m_smile = (1 - open) * smile; W.m_pout = shutM * round * part(s.mouthPucker - o.puc, .30, .65);
    W.m_frown = (1 - open) * (1 - smile) * (1 - round) * Math.max(part((s.mouthFrownLeft + s.mouthFrownRight) / 2 - o.frown, .10, .40), part(s.mouthShrugLower - o.shrug, .35, .85) * .7);
    // ---- eyes: smiling eyes close upwards; both measures of the gaze are weak alone and good together
    const sad = i => inn[i] * (1 - up[i]) * (1 - smile), joy = part(smile, .30, .70); lid = lid.map(x => clamp(x, 0, 1)); const gx = ((s.eyeLookOutLeft + s.eyeLookInRight - s.eyeLookInLeft - s.eyeLookOutRight) / 2 - o.side - .28 * yaw) / .55 * .5 + (z.gaze[0] - o.gaze[0] - .26 * yaw) / .11 * .5, gy = (z.gaze[1] - o.gaze[1]) / .075 * .5 + (s.eyeLookUpLeft - s.eyeLookDownLeft - o.up) / .42 * .5, see = (1 - part(both, .35, .75)) * (1 - .5 * part(smile, .3, .7));
    for (const [i, S] of [[0, mirror ? '_R' : '_L'], [1, mirror ? '_L' : '_R']]) { W['e_happy' + S] = lid[i] * joy; W['e_wide' + S] = wide * (1 - joy); W['e_squint' + S] = .35 * joy * (1 - lid[i]); W['b_up' + S] = up[i]; W['b_sad' + S] = sad(i); W['b_angry' + S] = low[i] * (1 - inn[i]); W['e_angry' + S] = low[i] * .55 * (1 - inn[i]); W['e_sad' + S] = sad(i) * .4; }
    const L = mirror ? [1, 0] : [0, 1]; return { yaw: clamp(sg * yaw * head, -.9, .9), pitch: clamp(pitch * head, -.55, .5), roll: clamp(sg * roll * head, -.5, .5), x: clamp(sg * (p.x - o.x) * head, -26, 26), z: clamp((p.z - o.z) * head, -20, 20), eyes: [clamp(sg * gx, -1, 1) * see, clamp(gy, -1, 1) * see], lid: { _L: lid[L[0]] * (1 - joy), _R: lid[L[1]] * (1 - joy) }, open: Math.max(open, some * .6), w: W };
  }

  /** every drawn frame: send the next picture if there is one, and glide towards the last answer */
  update(dt) {
    const v = this.video, L = this.live, now = performance.now(); if (v && this.ready && !this.busy && v.readyState >= 2 && v.videoWidth && v.currentTime !== this.seen) {
      this.seen = v.currentTime; this.busy = true; const job = this.job, k = Math.min(1, 640 / Math.max(v.videoWidth, v.videoHeight)); createImageBitmap(v, k < 1 ? { resizeWidth: Math.round(v.videoWidth * k), resizeHeight: Math.round(v.videoHeight * k) } : {}).then(image => { if (job !== this.job || !this.worker) { image.close(); this.busy = false; return; } this.worker.postMessage({ image, time: now }, [image]); }, () => { this.busy = false; });
    }
    if ((this.gone += dt) > Math.max(.45, 3 / Math.max(this.fps, .5)) && this.state === 'on') this.tell('lost');
    const A = this.aim, lead = this.state === 'on' && A ? 1 : 0; L.k += (lead - L.k) * (1 - Math.exp(-dt * (lead ? 6 : 3.5))); if (L.k < 1e-3 && !lead) { L.k = 0; return; } if (!A) return;
    const e = r => 1 - Math.exp(-dt * r), kp = e(22), kf = e(30), kl = e(48), kb = e(13); for (const n of ['yaw', 'pitch', 'roll', 'x', 'z']) L[n] += (A[n] - L[n]) * kp; for (const i of [0, 1]) L.eyes[i] += (A.eyes[i] - L.eyes[i]) * kf; for (const S in L.lid) L.lid[S] += (A.lid[S] - L.lid[S]) * kl; L.open += (A.open - L.open) * kf; for (const n in A.w) L.w[n] = (L.w[n] ?? 0) + (A.w[n] - (L.w[n] ?? 0)) * (n.startsWith('b_') ? kb : n.startsWith('e_happy') ? kl : kf);
  }

  /** the small picture of the camera with the points it found, for the panel */
  paint(c) {
    const v = this.video, g = c.getContext('2d'); if (!v?.videoWidth) { g.clearRect(0, 0, c.width, c.height); return; } const w = c.width, h = Math.round(w * v.videoHeight / v.videoWidth); if (c.height !== h) c.height = h; g.save(); if (this.set.mirror) { g.translate(w, 0); g.scale(-1, 1); } g.drawImage(v, 0, 0, w, h);
    if (this.dots) { g.fillStyle = '#fff'; g.strokeStyle = 'rgba(30,20,24,.55)'; g.lineWidth = 1.5; for (let i = 0; i < this.dots.length; i += 2) { g.beginPath(); g.arc(this.dots[i] * w, this.dots[i + 1] * h, 2.6, 0, 7); g.fill(); g.stroke(); } } g.restore();
  }
}
