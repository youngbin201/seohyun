// Her voice: the device's own Korean voice when there is one, otherwise a small formant synthesiser that follows the mouth shapes exactly.
import { speechKeys } from './face.js';

/** first three formants (Hz) of a light female voice per mouth pose, and how loud the pose is */
const TONE = { A: [920, 1450, 2950, 1], EO: [640, 1120, 2900, .95], O: [440, 860, 2800, .9], U: [380, 860, 2700, .8], EU: [410, 1620, 2850, .8], I: [330, 2650, 3350, .85], E: [560, 2150, 3000, .95], N: [420, 1700, 2800, .20], M: [280, 1100, 2500, .14], X: [450, 1500, 2700, 0] };

/** schedules one sentence on any audio context (also an offline one); returns a function that stops it */
export function synth(ctx, out, { keys, length }, t0, pitch = 1, question = false) {
  const amp = ctx.createGain(), src = ctx.createOscillator(), body = ctx.createBiquadFilter(), wob = ctx.createOscillator(), wobK = ctx.createGain(), breath = ctx.createBufferSource(), hiss = ctx.createBiquadFilter(), hissK = ctx.createGain(); const nodes = [src, wob, breath];
  amp.gain.value = 0; hissK.gain.value = 0; src.type = 'sawtooth'; body.type = 'lowpass'; body.frequency.value = 4200; wob.frequency.value = 5.4; wobK.gain.value = 3.2; wob.connect(wobK).connect(src.frequency); src.connect(body);
  const noise = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate), d = noise.getChannelData(0); let seed = 7; for (let i = 0; i < d.length; i++) { seed = (seed * 16807) % 2147483647; d[i] = seed / 1073741823.5 - 1; } breath.buffer = noise; breath.loop = true; hiss.type = 'highpass'; hiss.frequency.value = 3600; breath.connect(hiss).connect(hissK).connect(out);
  const F = [0, 1, 2].map(i => { const f = ctx.createBiquadFilter(), g = ctx.createGain(); f.type = 'bandpass'; f.Q.value = [7, 11, 13][i]; f.frequency.value = [500, 1500, 2800][i]; g.gain.value = [1.5, 1.1, .7][i]; body.connect(f).connect(g).connect(amp); return f; }); amp.connect(out);
  for (const k of keys) { const v = TONE[k.pose], t = t0 + k.t; F.forEach((f, i) => f.frequency.setTargetAtTime(v[i], t, .020)); amp.gain.setTargetAtTime(v[3] * k.open, t, v[3] > .5 ? .020 : .012); if (k.pose === 'N') { hissK.gain.setTargetAtTime(.030, t, .004); hissK.gain.setTargetAtTime(0, t + Math.min(.030, k.d * .7), .010); } }
  // melody: starts a little higher, sinks along the sentence, small lift per syllable, the end goes up for questions
  const base = 268 * pitch, f = src.frequency; f.setValueAtTime(base, t0); let last = -1, n = 0; for (const k of keys) { if (k.i === last || 'NMX'.includes(k.pose)) continue; last = k.i; n++; const u = k.t / length; f.setTargetAtTime(base * (1.10 - .20 * u) * (n % 3 === 1 ? .95 : n % 3 === 2 ? 1.05 : 1), t0 + k.t, .035); } const voiced = keys.filter(k => k.pose !== 'X'), z = voiced[voiced.length - 1]; if (z) { const a = voiced.find(k => k.i === z.i).t, b = z.t + z.d; f.setTargetAtTime(base * (question ? 1.55 : .78), t0 + a + (b - a) * .38, question ? .055 : .08); }
  amp.gain.setTargetAtTime(0, t0 + length - .16, .03); for (const x of nodes) { x.start(t0); x.stop(t0 + length + .2); } return () => { try { amp.gain.cancelScheduledValues(0); amp.gain.setTargetAtTime(0, ctx.currentTime, .02); hissK.gain.cancelScheduledValues(0); hissK.gain.value = 0; for (const x of nodes) x.stop(ctx.currentTime + .12); } catch { /* already stopped */ } };
}

export class Voice {
  constructor(face) { this.face = face; this.pace = 1; this.stopNow = null; this.job = 0; this.synthApi = window.speechSynthesis; this.onvoices = null; try { this.synthApi?.addEventListener?.('voiceschanged', () => this.onvoices?.()); this.synthApi?.getVoices(); } catch { this.synthApi = null; } }
  /** the nicest Korean voice of this device, or undefined */
  korean() { let v = []; try { v = this.synthApi?.getVoices() ?? []; } catch { return undefined; } const k = v.filter(x => /^ko/i.test(x.lang)); return k.find(x => /yuna|sunhi|sun-hi|heami|seoyeon|jimin|yujin|female|여/i.test(x.name)) ?? k[0]; }
  stop() { this.job++; this.stopNow?.(); this.stopNow = null; this.face.hush(); }
  /** kind: device | synth | mute. done() is called once when she has finished */
  speak(text, { kind = 'synth', rate = 1, pitch = 1, done } = {}) {
    this.stop(); const job = this.job, end = () => { if (job !== this.job) return; this.job++; this.stopNow = null; this.face.hush(); done?.(); }; if (kind === 'device' && this.korean()) return this.device(text, rate, pitch, job, end); if (kind === 'mute') { const L = this.face.say(text, rate); return this.after(L, job, end); } return this.formant(text, rate, pitch, job, end);
  }
  after(sec, job, end) { const t = setTimeout(end, sec * 1000 + 120); this.stopNow = () => clearTimeout(t); }
  formant(text, rate, pitch, job, end) {
    let ctx; try { ctx = this.ctx ??= new (window.AudioContext || window.webkitAudioContext)(); ctx.resume?.(); if (!this.out) { this.out = ctx.createGain(); this.out.gain.value = .50; const c = ctx.createDynamicsCompressor(); this.out.connect(c).connect(ctx.destination); } } catch { return this.after(this.face.say(text, rate), job, end); }
    const say = speechKeys(text, rate), t0 = ctx.currentTime + .08, halt = synth(ctx, this.out, say, t0, pitch, /[?？]\s*$/.test(text)); this.face.say(text, rate); const w0 = performance.now(); this.face.talk.clock = () => ctx.state === 'running' ? ctx.currentTime - t0 : (performance.now() - w0) / 1000 - .08; const t = setTimeout(end, say.length * 1000 + 260); this.stopNow = () => { clearTimeout(t); halt(); };
  }
  device(text, rate, pitch, job, end) {
    const api = this.synthApi, u = new SpeechSynthesisUtterance(text), v = this.korean(); u.voice = v; u.lang = v.lang; u.rate = rate; u.pitch = Math.min(2, 1.08 * pitch); let t0 = 0, shift = 0, len = 0, dead = false;
    const late = setTimeout(() => { if (!t0 && job === this.job) { dead = true; api.cancel(); this.formant(text, rate, pitch, job, end); } }, 1800);
    u.onstart = () => { if (dead || job !== this.job) return; t0 = performance.now(); len = this.face.say(text, rate * this.pace); this.face.talk.clock = () => (performance.now() - t0) / 1000 + shift; };
    u.onboundary = e => { const T = this.face.talk; if (dead || job !== this.job || !T || !(e.charIndex > 0)) return; const k = T.keys.find(x => x.i >= e.charIndex); if (k) { const now = (performance.now() - t0) / 1000; shift += (k.t - (now + shift)) * .8; } };
    u.onend = () => { if (dead) return; clearTimeout(late); if (t0 && len) { const real = (performance.now() - t0) / 1000; if (real > .4) this.pace = Math.min(1.8, Math.max(.55, this.pace * len / real)); } end(); }; u.onerror = () => { if (dead) return; clearTimeout(late); if (job === this.job && !t0) { dead = true; this.formant(text, rate, pitch, job, end); } else end(); };
    this.stopNow = () => { clearTimeout(late); api.cancel(); }; api.cancel(); api.speak(u);
  }
}
