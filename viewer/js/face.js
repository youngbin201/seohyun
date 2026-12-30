// Facial animation: named expression presets, blinking, gaze and lip sync, blended into the morph targets of all head meshes.
const both = (n, v) => ({ [n + '_L']: v, [n + '_R']: v });
/** the sculpted face itself is the neutral look: sleepy lids, small closed mouth */
export const NEUTRAL = {};
export const EXPRESSIONS = {
  neutral: { label: '기본', w: {} },
  smile: { label: '미소', w: { m_smile: 1, ...both('b_up', .22) }, blush: .15 },
  happy: { label: '활짝', w: { m_laugh: .95, ...both('e_happy', 1), ...both('b_up', .5) }, blush: .35 },
  grin: { label: '씨익', w: { m_grin: 1, ...both('e_squint', .55), ...both('b_angry', .25) } },
  angry: { label: '화남', w: { m_frown: .9, ...both('e_angry', 1), ...both('b_angry', 1) } },
  sad: { label: '시무룩', w: { m_frown: .6, ...both('e_sad', 1), ...both('b_sad', 1) } },
  surprise: { label: '깜짝', w: { m_oh: .85, look_S: .8, ...both('e_wide', 1), ...both('b_up', 1) } },
  shy: { label: '부끄', w: { m_wavy: 1, ...both('e_sad', .5), ...both('b_sad', .75) }, blush: 1, look: [.35, -.30] },
  pout: { label: '삐짐', w: { m_pout: 1, ...both('e_jito', .75), ...both('b_angry', .45) }, blush: .3, look: [-.6, .05] },
  cat: { label: '냥', w: { m_cat: 1, ...both('b_up', .35), ...both('e_wide', .15) }, blush: .2 },
  wink: { label: '윙크', w: { m_smile: 1, e_happy_L: 1, b_up_R: .4, e_wide_R: .12 }, blush: .2 },
  bored: { label: '무표정', w: { ...both('e_jito', .9), ...both('b_flat', .8) } },
};
export const VISEMES = ['m_A', 'm_I', 'm_U', 'm_E', 'm_O'];

const V = { ㅏ: ['A'], ㅑ: ['I', 'A'], ㅓ: ['EO'], ㅕ: ['I', 'EO'], ㅗ: ['O'], ㅛ: ['I', 'O'], ㅜ: ['U'], ㅠ: ['I', 'U'], ㅡ: ['EU'], ㅣ: ['I'], ㅐ: ['E'], ㅒ: ['I', 'E'], ㅔ: ['E'], ㅖ: ['I', 'E'], ㅘ: ['O', 'A'], ㅙ: ['O', 'E'], ㅚ: ['O', 'E'], ㅝ: ['U', 'EO'], ㅞ: ['U', 'E'], ㅟ: ['U', 'I'], ㅢ: ['EU', 'I'] };
const JUNG = [...'ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ'], CHO = [...'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'], JONG = ['', ...'ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ'];
const POSE = { A: { m_A: .95 }, I: { m_I: .85 }, U: { m_U: .95 }, E: { m_E: .85 }, O: { m_O: .95 }, EO: { m_O: .45, m_A: .42 }, EU: { m_I: .45, m_U: .22 }, M: {}, N: { m_E: .18 }, X: {} };
const LATIN = { a: 'A', e: 'E', i: 'I', o: 'O', u: 'U', y: 'I', w: 'U', m: 'M', b: 'M', p: 'M', f: 'N', v: 'N' };

/** text -> list of {t, d, pose, i} keys; t in seconds, i = index of the character being spoken */
export function speechKeys(text, rate = 1) {
  const K = []; let t = .05, syl = .155 / rate; const beat = syl, add = (pose, d, i, open = 1) => { K.push({ t, d, pose, open, i }); t += d; };
  [...text].forEach((ch, i) => {
    const c = ch.codePointAt(0) - 0xac00, next = [...text.slice(i + ch.length)][0]; syl = beat * (!next || /[.!?。…~]/.test(next) ? 1.45 : /[,、]/.test(next) ? 1.25 : next === ' ' ? 1.08 : 1);   // the end of a phrase is held a little
    if (c >= 0 && c < 11172) {
      const cho = CHO[Math.floor(c / 588)], jung = JUNG[Math.floor((c % 588) / 28)], jong = JONG[c % 28]; const lips = 'ㅁㅂㅃㅍ'.includes(cho); const v = V[jung];
      add(lips ? 'M' : 'N', syl * (lips ? .30 : .20), i, lips ? 1 : .8); const body = syl * (jong ? .62 : .80); v.forEach(p => add(p, body / v.length, i)); if (jong) add('ㅁㅂㅍㄼㄿㅄㄻ'.includes(jong) ? 'M' : 'N', syl * .32, i);
    } else if (/[a-z]/i.test(ch)) add(LATIN[ch.toLowerCase()] || 'N', syl * (/[aeiou]/i.test(ch) ? .62 : .34), i);
    else if (/[0-9]/.test(ch)) add(['O', 'I', 'I', 'A', 'A', 'O', 'U', 'I', 'A', 'U'][+ch], syl, i);
    else if (/[.!?。…~]/.test(ch)) add('X', .30 / rate, i); else if (/[,、]/.test(ch)) add('X', .20 / rate, i); else add('X', .06 / rate, i);
  });
  add('X', .15, text.length); return { keys: K, length: t };
}

export class Face {
  constructor(her) {
    this.her = her; this.meshes = [her.parts.face, her.parts.lines, her.parts.mouth, her.parts.eyes]; this.cur = {}; this.goal = {}; this.manual = {}; this.blush = 0; this.blushGoal = 0; this.pupil = 1; this.pupilGoal = 1; this.talk = null; this.blinkT = 1.5; this.blinkP = -1; this.look = [0, 0]; this.lookGoal = [0, 0]; this.lookBias = [0, 0]; this.sacc = [0, 0]; this.saccT = 1; this.vis = {}; this.autoBlink = true; this.names = new Set(); this.jaw = 0; this.live = null;
    for (const m of this.meshes) for (const k in m.morphTargetDictionary) this.names.add(k); this.set('neutral'); this.cur = { ...this.goal };
  }
  set(name) { const e = EXPRESSIONS[name]; this.name = name; this.goal = { ...NEUTRAL, ...e.w }; this.blushGoal = e.blush || 0; this.pupilGoal = e.pupil || 1; this.lookBias = e.look || [0, 0]; }
  say(text, rate = 1) { this.talk = { ...speechKeys(text, rate), t: 0, text }; return this.talk.length; }
  hush() { this.talk = null; }
  /** live (follow.js) = the face of a person before the camera, k = how much it leads */
  update(dt) {
    const N = this.live, lead = N?.k ?? 0, mouth = this.talk ? 0 : lead;
    const k = 1 - Math.exp(-dt * 11), all = new Set([...Object.keys(this.cur), ...Object.keys(this.goal)]); for (const n of all) { const g = this.goal[n] || 0, c = this.cur[n] || 0; this.cur[n] = c + (g - c) * k; if (!g && this.cur[n] < 1e-3) delete this.cur[n]; }
    this.blush += (this.blushGoal - this.blush) * (1 - Math.exp(-dt * 4)); this.pupil += (this.pupilGoal - this.pupil) * k;
    // ---- lip sync: springs towards the current mouth pose, the emotion's mouth shape steps back while vowels are formed
    let pose = {}; if (this.talk) { const T = this.talk; T.t = T.clock ? T.clock() : T.t + dt; const now = T.t + .035; let q = null; for (const x of T.keys) { if (x.t > now) break; q = x; } if (q) for (const p in POSE[q.pose]) pose[p] = POSE[q.pose][p] * q.open; if (T.t > T.length) this.talk = null; T.i = q?.i; }
    const kv = 1 - Math.exp(-dt * 24); let open = 0; for (const v of VISEMES) { const c = this.vis[v] || 0; this.vis[v] = c + ((pose[v] || 0) - c) * kv; open += this.vis[v]; } this.jaw = Math.min(open, 1);
    // ---- blink
    let bl = 0; if (this.autoBlink && lead < .5) { if (this.blinkP < 0) { this.blinkT -= dt; if (this.blinkT < 0) { this.blinkP = 0; this.blinkT = Math.random() < .16 ? .12 : 1.6 + Math.random() * 3.6; } } else { this.blinkP += dt; const p = this.blinkP; bl = p < .07 ? p / .07 : p < .10 ? 1 : p < .24 ? 1 - (p - .10) / .14 : 0; bl = bl * bl * (3 - 2 * bl); if (p > .24) this.blinkP = -1; } }
    // ---- small eye movements
    this.saccT -= dt; if (this.saccT < 0) { this.saccT = .5 + Math.random() * 1.9; this.sacc = [(Math.random() - .5) * .16, (Math.random() - .5) * .08]; } if (lead) { this.lookGoal = [0, 1].map(a => this.lookGoal[a] * (1 - lead) + N.eyes[a] * lead); this.sacc = this.sacc.map(x => x * (1 - lead)); }
    for (const a of [0, 1]) { const g = Math.max(-1, Math.min(1, this.lookGoal[a] + this.lookBias[a] + this.sacc[a])); this.look[a] += (g - this.look[a]) * (1 - Math.exp(-dt * 22)); }
    const w = { ...this.cur }; for (const n in this.manual) w[n] = this.manual[n]; const small = w.look_S || 0;
    const mk = (1 - .88 * this.jaw) * (1 - .88 * mouth * (N?.open ?? 0)); for (const n in w) if (n.startsWith('m_')) w[n] *= mk; if (lead) for (const n in N.w) { const x = N.w[n] * (n.startsWith('m_') ? mouth : lead); if (x > .002) w[n] = Math.max(w[n] || 0, x); } for (const v of VISEMES) w[v] = Math.min(1, (w[v] || 0) + this.vis[v]);
    const L = this.look; w.look_L = Math.max(0, L[0]); w.look_R = Math.max(0, -L[0]); w.look_U = Math.max(0, L[1]); w.look_D = Math.max(0, -L[1]);
    for (const s of ['_L', '_R']) { const h = w['e_happy' + s] || 0; let b = Math.max(Math.max(bl, lead ? N.lid[s] * lead : 0) * (1 - h), w['e_blink' + s] || 0); b = Math.min(1, b + .22 * w.look_D * (1 - h)); const open_ = 1 - Math.max(b, h); for (const e of ['e_wide', 'e_jito', 'e_angry', 'e_sad', 'e_squint']) if (w[e + s]) w[e + s] *= open_; w['e_blink' + s] = b; w['e_happy' + s] = h; } w.look_S = small;
    for (const m of this.meshes) { const D = m.morphTargetDictionary, I = m.morphTargetInfluences; for (const n in D) I[D[n]] = w[n] || 0; }
    const S = this.her.shared; S.uBlush.value = this.blush; S.uPupil.value = this.pupil; 
  }
}
