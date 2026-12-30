// The control panel. Every control writes into the plain state object S and calls the matching function in `apply`.
import { EXPRESSIONS } from './face.js';
import { PRESETS, PAPERS } from './stage.js';
import { Voice } from './voice.js';
import { BYTES } from './size.js';

const $ = id => document.getElementById(id), root = document.documentElement, body = document.body;
const h = (tag, attrs = {}, ...kids) => { const e = document.createElement(tag); for (const k in attrs) { const v = attrs[k]; if (v == null || v === false) continue; if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? '' : v); } e.append(...kids.flat(Infinity).filter(x => x != null && x !== false)); return e; };
const icon = d => { const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true'); const p = document.createElementNS(s.namespaceURI, 'path'); p.setAttribute('d', d); s.append(p); return s; };
const lin = c => c.map(x => Math.pow(x / 255, 2.2)), hex = c => `rgb(${c.map(x => Math.min(255, Math.round(x))).join(',')})`;

// ------------------------------------------------------------------ loading screen
let got = 0;
export function progress(n) { got += n; const p = Math.min(1, got / BYTES), mb = x => (x / 1048576).toFixed(1); $('load-bar').firstElementChild.style.width = p * 100 + '%'; $('load-bar').setAttribute('aria-valuenow', Math.round(p * 100)); $('load-text').textContent = p < .995 ? `캐릭터를 불러오는 중이에요 ${mb(Math.min(got, BYTES))} / ${mb(BYTES)}MB` : '거의 다 됐어요, 옷이랑 머리카락을 정돈하고 있어요'; }
export function failed(text) { body.classList.remove('ready'); body.classList.add('failed'); $('load-text').textContent = text; }

// ------------------------------------------------------------------ choices
const TABS = [
  ['wear', '의상', 'M8.200 4 4 6.200 2.600 12l3 .9V20h12.800v-7.100l3-.9L20 6.200 15.800 4c-.7 1.900-2 2.900-3.800 2.900S8.900 5.900 8.200 4Z'], ['face', '표정', 'M12 3.500a8.500 8.500 0 1 0 0 17 8.500 8.500 0 0 0 0-17ZM9 10v.4M15 10v.4M8.400 14.300c1 1.400 2.200 2.100 3.600 2.100s2.600-.7 3.600-2.100'],
  ['talk', '말하기', 'M4 5h16v11h-8.500L7 19.800V16H4ZM8.500 10.500h.01M12 10.500h.01M15.500 10.500h.01'], ['move', '동작', 'M14 5.200a1.700 1.700 0 1 0-.01 0ZM12.300 9.200 8.800 12l2 3.300-1.300 5M10.800 15.300l3.700 1.200 1.200 4M12.300 9.200l2.300 3 3.700.4M12.300 9.200 8.200 8.500 6 11.800'],
  ['phys', '물리', 'M3 9.300h11.200a2.600 2.600 0 1 0-2.500-3.300M3 13.200h15a2.600 2.600 0 1 1-2.500 3.400M3 17.100h7a2 2 0 1 1-1.900 2.600'], ['light', '조명', 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM12 2.800v2M12 19.200v2M2.800 12h2M19.200 12h2M5.500 5.500l1.400 1.400M17.100 17.100l1.400 1.400M18.500 5.500l-1.400 1.400M6.900 17.100l-1.400 1.400'],
  ['look', '보기', 'M12 3.200 4.300 7.500v9l7.700 4.300 7.700-4.300v-9ZM4.300 7.500l7.700 4.300 7.700-4.300M12 11.800v9'],
];
/** light on the grey cotton: factors above 255 brighten it */
const CLOTH = { gray: ['그레이', [255, 255, 255], '#b7b1b2'], cream: ['크림', [322, 303, 270], '#ece0cc'], pink: ['핑크', [322, 226, 234], '#eeb2b9'], mint: ['민트', [212, 296, 280], '#a5d6cc'], navy: ['네이비', [92, 108, 164], '#465076'], black: ['블랙', [88, 83, 90], '#403d42'] };
/** outer strands, underside, gloss */
const HAIR = { brown: ['흑갈색', [66, 52, 49], [74, 66, 84], [128, 112, 120]], black: ['블랙', [46, 45, 51], [72, 74, 98], [118, 120, 138]], ash: ['애쉬', [126, 120, 127], [112, 104, 132], [178, 174, 186]], milk: ['밀크티', [168, 136, 112], [150, 118, 112], [214, 190, 170]], wine: ['와인', [102, 44, 53], [122, 70, 94], [178, 106, 116]], blue: ['블루', [45, 53, 80], [84, 92, 142], [108, 124, 168]] };
const LINES = [['안녕! 난 한서현이야. 만나서 반가워.', 'smile', 'hello'], ['오늘 강의 진짜 길었다… 집에 가서 좀 눕고 싶어.', 'bored'], ['어, 그거 진짜야? 나만 몰랐네!', 'surprise', 'puzzled'], ['에이, 그만 놀려. 부끄럽잖아.', 'shy', 'reject'], ['좋아, 이번 시험은 꼭 잘 볼 거야. 파이팅!', 'happy', 'fist'], ['아, 에, 이, 오, 우. 발음 연습 중이야.', 'neutral']];
/** what her face does by itself while a motion plays and no expression was picked */
const MOOD = { hello: 'smile', clap: 'happy', cheer: 'happy', thumb: 'wink', puzzled: 'surprise', reject: 'shy', fist: 'grin', jump: 'happy', walkhappy: 'smile', groove: 'smile', charleston: 'happy', pump: 'grin', sing: 'smile', sittalk: 'smile', talk: 'smile' };
/** silent mouth movement for motions that are about speaking or singing */
const MURMUR = { talk: '그래서 내가 어제 도서관에 갔는데, 자리가 하나도 없는 거야. 진짜 어이없지?', sittalk: '이번 과제는 같이 하자. 내가 자료 찾을게, 너는 발표 맡아 줘.', phone: '응, 나야. 지금? 학교 앞이야. … 아, 진짜? 알았어, 금방 갈게.', sing: '라라라 오늘도 걸어가 우리 둘이 노래해 라라라 바람 불어와도 괜찮아' };
const GROUPS = [['idle', '서 있기'], ['talk', '이야기와 앉기'], ['move', '걷고 뛰기'], ['act', '감정 표현'], ['dance', '노래와 춤'], ['check', '점검용']];
const MODES = [[0, '완성'], [1, '알베도'], [2, '노말'], [3, 'ORM'], [4, 'AO'], [5, '뎁스'], [6, '클레이']];
const MORPHS = [['입', [['m_smile', '미소'], ['m_laugh', '활짝 웃기'], ['m_grin', '씨익'], ['m_frown', '시무룩'], ['m_pout', '삐죽'], ['m_cat', '고양이 입'], ['m_oh', '놀란 입'], ['m_shout', '크게 외치기'], ['m_wavy', '울렁이는 입']]], ['발음', [['m_A', '아'], ['m_I', '이'], ['m_U', '우'], ['m_E', '에'], ['m_O', '오']]], ['눈', [['e_blink', '감기'], ['e_happy', '웃는 눈'], ['e_wide', '크게 뜨기'], ['e_jito', '졸린 눈'], ['e_angry', '화난 눈'], ['e_sad', '슬픈 눈'], ['e_squint', '찡그리기']]], ['눈썹', [['b_up', '올리기'], ['b_down', '내리기'], ['b_angry', '화난 눈썹'], ['b_sad', '슬픈 눈썹'], ['b_flat', '일자 눈썹']]]];
const START = { tab: 'wear', open: true, hoodie: true, shorts: true, hair: true, cloth: 'gray', dye: 'brown', expr: 'neutral', manual: {}, blink: true, gaze: true, line: LINES[0][0], voice: '', rate: 1, pitch: 1, motion: 'idle', base: 'idle', speed: 1, paused: false, hairPhys: true, wind: false, windK: 1, bust: 1, bustSize: 1, light: 'studio', paper: 'auto', az: 0, el: 0, bright: 1, bloom: 1, shadow: true, lines: true, follow: false, mode: 0, wire: false, bones: false, floor: true, spin: false, view: 'full', cam: null, mirror: true, headK: 1, mouthK: 1, lidsK: 1, camera: '' };

export function mountUI(app, saved) {
  const S = { ...START, ...saved }, { her, face, motion, stage, opt, THREE } = app, voice = new Voice(face), sync = [], calm = matchMedia('(prefers-reduced-motion: reduce)').matches, sheet = matchMedia('(max-width: 619px), (max-aspect-ratio: 4/5)'); const first = !saved.tab; if (first && calm) S.paused = true;
  const refresh = () => sync.forEach(f => f()), wake = (n = 45) => { app.wake = Math.max(app.wake, n); }, dark = () => root.dataset.theme ? root.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches; let speaking = false, hold = 0, started = false;

  // from the untouched full view the camera steps closer by itself when the face matters, and back again for the body
  let stepped = false; const look = v => { stepped = false; app.view(v); }, near = v => { if (app.viewName !== 'full' && !stepped) return; if (app.viewName !== v) app.view(v); stepped = true; }, far = () => { if (stepped) look('full'); };

  // ---------------------------------------------------------------- state -> character
  const line = (part, c) => her.outlines.filter(o => o.userData.of === part).forEach(o => { const m = Array.isArray(o.material) ? o.material[0] : o.material; m.uniforms.uLine.value.setRGB(...c); });
  const mood = extra => face.set(extra || (S.expr !== 'neutral' ? S.expr : MOOD[motion.id]) || 'neutral');
  const apply = {
    wear() { if (started) far(); her.setWear({ hoodie: S.hoodie, shorts: S.shorts, hair: S.hair }); wake(); },
    color() { const [, t] = CLOTH[S.cloth], [, o, i, g] = HAIR[S.dye]; her.shared.hoodieTint.value.setRGB(...lin(t)); line('hoodie', lin([56, 50, 54].map((x, k) => x * Math.min(1, .25 + .75 * t[k] / 255)))); const k = c => c.map(x => x / 255); her.shared.uOuter.value.setRGB(...k(o)); her.shared.uInner.value.setRGB(...k(i)); her.shared.uGloss.value.setRGB(...k(g)); her.shared.uRoot.value.setRGB(...k(o.map(x => x * .82))); her.shared.uPaint.value = S.dye === 'brown' ? 1 : 0; line('hair', lin(o.map(x => 8 + x * .30))); },
    face() { mood(); face.manual = {}; for (const k in S.manual) for (const s of k[0] === 'm' ? [''] : ['_L', '_R']) face.manual[k + s] = S.manual[k]; face.autoBlink = S.blink; motion.gaze = S.gaze; wake(); },
    motion(fade) { motion.play(S.motion, fade); if (!fade) motion.first = true; mood(); hold = .8; wake(20); if (motion.info[S.motion].group !== 'act') S.base = /idle|sit|talk/.test(motion.info[S.motion].group) ? S.motion : S.base; },
    phys() { motion.hairOn = S.hairPhys; motion.windOn = S.wind; motion.windK = S.windK; motion.bust = S.bust; motion.bustSize = S.bustSize; wake(); },
    light(time = .7) { stage.preset(S.light, time, S.paper === 'auto' ? dark() ? 'plum' : 'mint' : S.paper); root.dataset.ink = stage.ink; body.style.background = hex(new THREE.Color().setRGB(...stage.goal.mid).convertLinearToSRGB().toArray().map(x => x * 255)); },
    tune() { Object.assign(opt, { lightAz: S.az, lightEl: S.el, bright: S.bright, bloom: S.bloom, shadow: S.shadow, follow: S.follow, floor: S.floor }); her.noLines = !S.lines; her.setWear({}); app.spin = S.spin; motion.speed = S.speed; app.U.uMode.value = S.mode; app.overlay.wire = S.wire; app.overlay.bones = S.bones; root.dataset.ink = S.mode > 0 && S.mode < 6 ? 'light' : stage.ink; },
    follow() { Object.assign(app.follow.set, { mirror: S.mirror, head: S.headK, mouth: S.mouthK, lids: S.lidsK }); },
    pause() { app.paused = S.paused; body.classList.toggle('paused', S.paused); const t = S.paused ? '재생하기' : '멈추기'; $('q-pause').setAttribute('aria-label', t); $('q-pause').title = t; },
    all() { for (const k of ['wear', 'color', 'face', 'phys', 'tune', 'follow', 'pause']) apply[k](); apply.light(0); apply.motion(0); refresh(); },
  };
  const change = (key, fn) => v => { S[key] = v; apply[fn](); refresh(); };

  // ---------------------------------------------------------------- building blocks
  const radio = (id, key, v, label, on) => { const i = h('input', { type: 'radio', name: id, id: `${id}-${v}`, onclick: () => on(v) }); sync.push(() => { i.checked = S[key] === v; }); return h('label', {}, i, label); };
  const chips = (id, label, items, key, on, n = 3) => h('fieldset', {}, label && h('legend', {}, label), h('div', { class: 'chips', style: `--n:${n}` }, items.map(([v, t]) => radio(id, key, v, t, on))));
  const dots = (id, label, items, key, on) => h('fieldset', {}, h('legend', {}, label), h('div', { class: 'dots' }, items.map(([v, t, c]) => radio(id, key, v, [h('i', { style: `--c:${c}` }), t], on))));
  const flip = (id, label, note, key, fn) => { const i = h('input', { type: 'checkbox', role: 'switch', id, onchange: () => { S[key] = i.checked; apply[fn](); refresh(); } }); sync.push(() => { i.checked = !!S[key]; }); return h('label', { class: 'switch' }, h('span', {}, label, note && h('small', {}, note)), i); };
  const slide = (id, label, min, max, step, get, set, show) => { const o = h('output', { for: id }), i = h('input', { type: 'range', id, min, max, step, oninput: () => { set(+i.value); paint(); } }), paint = () => { i.style.setProperty('--p', (i.value - min) / (max - min) * 100 + '%'); o.textContent = show(+i.value); }; sync.push(() => { i.value = get(); paint(); }); return h('label', { class: 'range' }, h('span', {}, label), o, i); };
  const num = (id, label, min, max, step, key, fn, show) => slide(id, label, min, max, step, () => S[key], v => { S[key] = v; apply[fn](); }, show); const pct = v => Math.round(v * 100) + '%', deg = v => Math.round(v) + '°';
  const rows = (...k) => h('div', { class: 'rows' }, k);

  // ---------------------------------------------------------------- speaking
  const say = $('say'), said = $('said');
  function hush() { voice.stop(); speaking = false; say.hidden = true; $('t-go').textContent = '말하기'; }
  function talk(text, expr, act) {
    text = text.trim(); if (!text) { $('t-line').focus(); return; } if (S.paused) { S.paused = false; apply.pause(); } hush(); near('bust'); speaking = true; $('t-go').textContent = '그만'; said.textContent = ''; say.hidden = false; const seated = motion.info[S.base]?.group === 'sit', loop = seated ? 'sittalk' : 'talk';
    if (act && !seated) { motion.play(act, .3); motion.next = loop; } else if (/idle|talk|sit/.test(motion.group)) motion.play(loop, .4, false); mood(expr);
    voice.speak(text, { kind: S.voiceNow, rate: S.rate, pitch: S.pitch, done() { speaking = false; said.textContent = text; $('t-go').textContent = '말하기'; motion.next = null; if (motion.info[motion.id].loop) motion.play(S.motion, .5, false); mood(); setTimeout(() => { if (!speaking) say.hidden = true; }, 1600); } });
  }
  function subtitles(dt) {
    if (speaking && face.talk) { const n = (face.talk.i ?? -1) + 1; if (n > said.textContent.length) said.textContent = face.talk.text.slice(0, n); return; }
    const m = !speaking && !S.paused && !cam.on && MURMUR[motion.id]; if (m && !face.talk && (hold -= dt) < 0) { face.say(m, motion.id === 'sing' ? .62 : .95); hold = 1.6; }
  }
  motion.onEnd = id => { if (motion.next) { motion.play(motion.next, .45); motion.next = null; return; } if (!motion.info[id].loop) { S.motion = S.base; if (speaking) motion.play(motion.info[S.base].group === 'sit' ? 'sittalk' : 'talk', .45); else { motion.play(S.base, .5); mood(); } refresh(); } };
  const play = id => { far(); if (speaking) hush(); face.hush(); motion.next = null; const sat = motion.info[S.motion]?.seat, was = S.motion; S.motion = id; if (S.paused) { S.paused = false; apply.pause(); } apply.motion(.38); refresh(); if (app.viewName && app.viewName !== 'free' && !!sat !== !!motion.info[id].seat && was !== id) setTimeout(() => app.view(app.viewName), 260); };

  // ---------------------------------------------------------------- her face follows a person before the webcam
  const cam = app.follow, asked = 'seohyun-camera'; let shot = 0;
  function follow(on) {
    if (!on) { cam.stop(); return; } if (speaking) hush(); face.hush(); if (S.paused) { S.paused = false; apply.pause(); } if (!/idle|talk|sit/.test(motion.group)) { S.motion = S.base; motion.next = null; apply.motion(.4); } S.expr = 'neutral'; S.manual = {}; apply.face();
    try { sessionStorage.setItem(asked, Date.now()); } catch { /* only for the hint after a reload */ } cam.start(S.camera); near('live'); refresh();
  }
  function camera() {
    const go = h('button', { type: 'button', class: 'go', id: 'c-go', onclick: () => follow(!cam.on) }), note = h('p', { class: 'note', id: 'c-note', role: 'status' }), view = h('canvas', { id: 'c-view', width: 304, height: 228, 'aria-label': '카메라 화면. 흰 점은 찾아낸 얼굴이에요.' }), pick = h('select', { id: 'c-pick', 'aria-label': '쓸 카메라', onchange: () => { S.camera = pick.value; cam.start(S.camera); } });
    const live = h('div', { class: 'live', id: 'c-live' }, view, pick, h('button', { type: 'button', class: 'plain', id: 'c-mid', onclick: () => cam.center() }, '정면 다시 맞추기'), rows(flip('c-mirror', '거울처럼 움직이기', '끄면 왼쪽과 오른쪽이 바뀌어요', 'mirror', 'follow')), h('div', {}, num('c-head', '고개 크기', .4, 1.8, .05, 'headK', 'follow', pct), num('c-mouth', '입 크기', .5, 2, .05, 'mouthK', 'follow', pct), num('c-lids', '눈 감기 민감도', .4, 1.6, .05, 'lidsK', 'follow', pct)));
    cam.paintTo = view; const draw = () => { go.textContent = cam.on ? '카메라 끄기' : '카메라 켜기'; go.classList.toggle('off', cam.on); note.textContent = cam.note || '웹캠으로 고개, 눈, 눈썹, 입을 따라 해요. 카메라 영상은 이 브라우저 안에서만 읽고 어디로도 보내거나 저장하지 않아요.'; live.hidden = !cam.on || !cam.video; body.classList.toggle('filming', cam.on); const q = $('q-cam'), l = cam.on ? '카메라 끄기' : '내 얼굴로 움직이기'; q.setAttribute('aria-label', l); q.title = l; const list = cam.cameras ?? []; pick.hidden = list.length < 2; if (pick.childElementCount !== list.length) pick.replaceChildren(...list.map(([id, t]) => h('option', { value: id }, t))); if (list.some(([id]) => id === cam.device)) pick.value = cam.device; };
    let was = false; cam.onchange = () => { draw(); if (cam.video) try { sessionStorage.removeItem(asked); } catch { /* no storage */ } if (was && !cam.on) { far(); if (cam.state === 'failed') open('face', true); } was = cam.on; }; sync.push(draw); return h('div', { id: 'f-cam' }, h('span', { class: 'cap' }, '내 얼굴로 움직이기'), go, note, live);
  }

  // ---------------------------------------------------------------- pages
  let was = null;
  const by = g => motion.list.filter(m => m.group === g || (g === 'talk' && m.group === 'sit')).map(m => [m.id, m.label]), count = { tri: 0, vtx: 0 }; for (const n in her.parts) { const g = her.parts[n].geometry; count.tri += g.index.count / 3; count.vtx += g.attributes.position.count; }
  const time = h('input', { type: 'range', id: 'm-time', min: 0, max: 1, step: .001, 'aria-label': '동작 위치', oninput: () => { S.paused = true; apply.pause(); const a = motion.now; a.paused = false; a.enabled = true; a.time = +time.value * a.getClip().duration * .9999; time.style.setProperty('--p', time.value * 100 + '%'); wake(24); } }), clock = h('output', { for: 'm-time' }); let grab = false; for (const [e, v] of [['pointerdown', true], ['pointerup', false], ['pointercancel', false]]) time.addEventListener(e, () => { grab = v; });
  const voices = h('p', { class: 'note', id: 't-note' }), tell = () => { const k = !!voice.korean(), d = $('t-voice-device'); voices.textContent = k ? '기기 음성은 이 기기에 들어 있는 한국어 목소리예요.' : '이 기기에는 한국어 목소리가 없어서 합성 음성을 써요.'; if (d) d.disabled = !k; }; voice.onvoices = () => { tell(); refresh(); };
  const input = h('textarea', { id: 't-line', rows: 2, maxlength: 140, 'aria-label': '서현이가 할 말', oninput: () => { S.line = input.value; }, onkeydown: e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); talk(input.value); } } }); sync.push(() => { if (document.activeElement !== input) input.value = S.line; });
  const PAGES = {
    wear: () => [rows(flip('w-hoodie', '후드티', '끄면 면 브라 차림이 돼요', 'hoodie', 'wear'), flip('w-shorts', '반바지', '끄면 면 팬티 차림이 돼요', 'shorts', 'wear'), flip('w-hair', '머리카락', '끄면 마네킹 머리만 남아요', 'hair', 'wear')), dots('w-cloth', '후드티 색', Object.entries(CLOTH).map(([k, v]) => [k, v[0], v[2]]), 'cloth', change('cloth', 'color')), dots('w-dye', '머리 색', Object.entries(HAIR).map(([k, v]) => [k, v[0], hex(v[1])]), 'dye', change('dye', 'color'))],
    face: () => [camera(), chips('f-expr', '표정', Object.entries(EXPRESSIONS).map(([k, v]) => [k, v.label]), 'expr', v => { S.expr = v; S.manual = {}; near('face'); apply.face(); refresh(); }, 4), rows(flip('f-blink', '눈 깜빡임', null, 'blink', 'face'), flip('f-gaze', '나를 바라보기', '시점을 옮기면 눈과 고개가 따라와요', 'gaze', 'face')),
      h('details', {}, h('summary', {}, '세부 조절'), h('div', {}, h('button', { type: 'button', class: 'plain', id: 'f-reset', onclick: () => { S.manual = {}; apply.face(); refresh(); } }, '세부 조절 초기화'), MORPHS.map(([t, list]) => [h('h3', {}, t), list.map(([k, l]) => slide('f-' + k, l, 0, 1, .01, () => S.manual[k] ?? 0, v => { if (v) S.manual[k] = v; else delete S.manual[k]; apply.face(); }, pct))])))],
    talk: () => [h('div', {}, h('label', { class: 'cap', for: 't-line' }, '할 말'), input, h('div', { class: 'pair' }, h('button', { type: 'button', class: 'go', id: 't-go', onclick: () => speaking ? (hush(), motion.play(S.motion, .5, false), mood()) : talk(input.value) }, '말하기'), h('button', { type: 'button', class: 'plain', id: 't-clear', onclick: () => { S.line = ''; input.value = ''; input.focus(); } }, '지우기'))), h('div', {}, h('span', { class: 'cap' }, '예시 대사'), h('div', { class: 'lines' }, LINES.map(([t, e, m], i) => h('button', { type: 'button', id: 't-ex' + i, onclick: () => { S.line = t; refresh(); talk(t, e, m); } }, t)))),
      h('div', {}, chips('t-voice', '목소리', [['device', '기기 음성'], ['synth', '합성 음성'], ['mute', '입만 움직이기']], 'voiceNow', v => { S.voice = v; refresh(); }), voices), h('div', {}, num('t-rate', '빠르기', .6, 1.5, .05, 'rate', 'tune', v => v.toFixed(2) + '배'), num('t-pitch', '높이', .7, 1.4, .05, 'pitch', 'tune', pct))],
    move: () => [h('div', {}, h('label', { class: 'range' }, h('span', {}, '재생 위치'), clock, time), num('m-speed', '속도', .2, 1.6, .05, 'speed', 'tune', v => v.toFixed(2) + '배')), ...GROUPS.map(([g, t]) => chips('m-' + g, t, by(g), 'motion', play, 3))],
    phys: () => [rows(flip('p-hair', '머리카락 흔들림', '끄면 모양을 고정해요', 'hairPhys', 'phys'), flip('p-wind', '바람', null, 'wind', 'phys')), h('div', {}, num('p-windk', '바람 세기', .2, 2, .05, 'windK', 'phys', pct), num('p-bust', '가슴 흔들림', 0, 1.6, .05, 'bust', 'phys', pct), num('p-size', '가슴 크기', .90, 1.10, .01, 'bustSize', 'phys', pct)), h('div', {}, h('span', { class: 'cap' }, '움직여서 확인'), h('div', { class: 'chips', style: '--n:3' }, [['jump', '점프'], ['run', '달리기'], ['charleston', '찰스턴']].map(([m, t]) => h('button', { type: 'button', id: 'p-' + m, onclick: () => play(m) }, t))))],
    light: () => [chips('l-preset', '분위기', Object.entries(PRESETS).map(([k, v]) => [k, v.label]), 'light', v => { S.light = v; S.az = S.el = 0; apply.light(); apply.tune(); refresh(); }), dots('l-paper', '스튜디오 배경색', Object.entries(PAPERS).map(([k, v]) => [k, v.label, '#' + v.sky[1].toString(16)]), 'paperNow', v => { S.paper = v; S.light = 'studio'; apply.light(); refresh(); }), h('div', {}, num('l-az', '빛 방향', -180, 180, 1, 'az', 'tune', deg), num('l-el', '빛 높이', -40, 40, 1, 'el', 'tune', deg), num('l-bright', '밝기', .4, 1.4, .01, 'bright', 'tune', pct), num('l-bloom', '빛 번짐', 0, 2, .05, 'bloom', 'tune', pct)), rows(flip('l-shadow', '그림자', null, 'shadow', 'tune'), flip('l-lines', '외곽선', null, 'lines', 'tune'), flip('l-follow', '빛이 시점을 따라오기', '어느 각도에서도 얼굴이 밝아요', 'follow', 'tune'))],
    look: () => [h('div', {}, h('span', { class: 'cap' }, '시점'), h('div', { class: 'chips', style: '--n:4' }, Object.entries(app.VIEWS).filter(([, v]) => v.label).map(([k, v]) => h('button', { type: 'button', id: 'v-' + k, onclick: () => look(k) }, v.label))), h('p', { class: 'note', id: 'v-help' }, matchMedia('(pointer: coarse)').matches ? '한 손가락으로 돌리고, 두 손가락으로 옮기거나 확대해요. 두 번 두드리면 그곳으로 다가가요.' : '왼쪽 버튼으로 돌리고, 오른쪽 버튼으로 옮겨요. 휠은 커서가 가리킨 곳을 확대하고, 더블클릭하면 그곳으로 다가가요.')), chips('v-mode', '표시 방식', MODES, 'mode', change('mode', 'tune'), 4), rows(flip('v-wire', '와이어프레임', null, 'wire', 'tune'), flip('v-bones', '뼈대 보기', '빨강은 몸, 보라는 머리카락과 끈', 'bones', 'tune'), flip('v-floor', '바닥', null, 'floor', 'tune'), flip('v-spin', '천천히 돌리기', null, 'spin', 'tune')),
      h('div', {}, h('span', { class: 'cap' }, '모델 정보'), h('dl', { id: 'v-info' }, [['삼각형', Math.round(count.tri).toLocaleString('ko')], ['정점', count.vtx.toLocaleString('ko')], ['뼈', `몸 ${her.rig.bones.length}, 머리카락 ${motion.hair.c.reduce((a, c) => a + c.n - 1, 0)}, 후드티 ${motion.cord.c.reduce((a, c) => a + c.n - 1, 0) + Object.keys(her.bones).filter(n => n.startsWith('sleeve')).length}`], ['얼굴 모프', `${Object.keys(her.parts.face.morphTargetDictionary).length + Object.keys(her.parts.eyes.morphTargetDictionary).length}개`], ['동작', `${motion.list.filter(c => c.group !== 'check').length}개, 점검용 자세 ${motion.list.filter(c => c.group === 'check').length}개`], ['피부·옷 텍스처', '최대 2048px, 알베도·노말·ORM']].flatMap(([a, b]) => [h('dt', {}, a), h('dd', {}, b)])))],
  };
  Object.defineProperty(S, 'voiceNow', { enumerable: false, get: () => { const k = !!voice.korean(); return S.voice === 'device' || !S.voice ? k ? 'device' : 'synth' : S.voice; } });
  Object.defineProperty(S, 'paperNow', { enumerable: false, get: () => S.light !== 'studio' ? '' : S.paper === 'auto' ? dark() ? 'plum' : 'mint' : S.paper });
  const tabs = $('tabs'), pages = $('pages'); for (const [id, label, d] of TABS) { tabs.append(h('button', { type: 'button', role: 'tab', id: 'tab-' + id, 'aria-controls': 'page-' + id, onclick: () => open(id) }, icon(d), label)); pages.append(h('div', { role: 'tabpanel', id: 'page-' + id, 'aria-labelledby': 'tab-' + id }, PAGES[id]())); }
  tell(); const show = () => { for (const [id] of TABS) { const on = S.tab === id, t = $('tab-' + id); t.setAttribute('aria-selected', on); t.tabIndex = on ? 0 : -1; $('page-' + id).hidden = !on; } body.classList.toggle('closed', !S.open); const b = $('q-panel'), l = S.open ? '패널 접기' : '패널 펼치기'; b.setAttribute('aria-expanded', S.open); b.setAttribute('aria-label', l); b.title = l; app.layout(); if (was !== null && was !== S.open) app.refit(); was = S.open; };
  function open(id, stay) { if (!stay && sheet.matches && S.open && S.tab === id) S.open = false; else { if (S.tab !== id) pages.scrollTop = 0; S.tab = id; S.open = true; } show(); }
  tabs.addEventListener('keydown', e => { const i = TABS.findIndex(t => t[0] === S.tab), n = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: TABS.length - 1 }[e.key]; if (n === undefined) return; e.preventDefault(); S.tab = TABS[(n + TABS.length) % TABS.length][0]; S.open = true; show(); $('tab-' + S.tab).focus(); });

  // ---------------------------------------------------------------- the part of the window that is free for her
  const VIEW = n => !!app.VIEWS[n]; const goal = app.goal = { x: 0, y: 0, w: 1, h: 1 }; app.refit = () => { if (started && VIEW(app.viewName)) app.view(app.viewName, .4); }; app.layout = now => { const p = $('panel'), W = innerWidth, H = innerHeight; const top = (sheet.matches ? 46 : 40) / H; if (sheet.matches) Object.assign(goal, { w: 1, y: top, h: 1 - top - (S.open ? Math.min(H * .46, 372) : 59) / H }); else Object.assign(goal, { w: S.open ? 1 - (p.offsetWidth + 24) / W : 1, y: top, h: 1 - top }); /* the strip on top belongs to the before/after switch */ body.style.setProperty('--free', goal.w * 100 + '%'); if (now === true) Object.assign(app.free, goal); };
  let beat = 0; app.tick = dt => { const k = 1 - Math.exp(-dt * 11); for (const a in goal) app.free[a] += (goal[a] - app.free[a]) * k; subtitles(dt); if (cam.video && S.open && S.tab === 'face' && (shot += dt) > .06) { shot = 0; cam.paint(cam.paintTo); } if ((beat += dt) > .1 && S.open && S.tab === 'move' && !grab) { beat = 0; const a = motion.now, D = a.getClip().duration; time.value = a.time / D; time.style.setProperty('--p', a.time / D * 100 + '%'); clock.textContent = `${a.time.toFixed(1)} / ${D.toFixed(1)}초`; } };

  // ---------------------------------------------------------------- buttons on the stage, keys, theme
  $('q-cam').onclick = () => { if (!cam.on) open('face', true); follow(!cam.on); }; $('q-home').onclick = () => look('full'); $('q-pause').onclick = () => { S.paused = !S.paused; if (S.paused && speaking) hush(); apply.pause(); }; $('q-panel').onclick = () => { S.open = !S.open; show(); };
  const cv = $('view'); app.orbit.addEventListener('start', () => { app.viewName = 'free'; stepped = false; }); app.orbit.addEventListener('double', e => { if (!e.at) return look('full'); app.viewName = 'free'; stepped = false; app.near(e.at); });
  cv.addEventListener('keydown', e => {
    const o = app.orbit, m = e.shiftKey, P = 60, a = { ArrowLeft: () => m ? o.slide(P, 0) : o.turn(P, 0), ArrowRight: () => m ? o.slide(-P, 0) : o.turn(-P, 0), ArrowUp: () => m ? o.slide(0, P) : o.turn(0, P), ArrowDown: () => m ? o.slide(0, -P) : o.turn(0, -P), '+': () => o.zoom(.86), '=': () => o.zoom(.86), '-': () => o.zoom(1 / .86) }[e.key];
    if (e.key === ' ') { e.preventDefault(); return $('q-pause').click(); } if (!a || e.ctrlKey || e.metaKey) return; e.preventDefault(); o.take(); o.flip = Math.cos(o.now.el) < 0; a();
  });
  const theme = () => { if (S.paper === 'auto' && S.light === 'studio') { apply.light(); apply.tune(); refresh(); } }; new MutationObserver(theme).observe(root, { attributes: true, attributeFilter: ['data-theme'] }); matchMedia('(prefers-color-scheme: dark)').addEventListener('change', theme); sheet.addEventListener('change', () => { app.layout(); app.refit(); });

  // ---------------------------------------------------------------- start
  app.state = S; app.talk = talk; app.play = play; apply.all(); show(); app.layout(true); if (S.paused) wake(60);
  if (S.cam?.r) { app.orbit.set(new THREE.Vector3().fromArray(S.cam.t), S.cam.yaw, S.cam.el, S.cam.r); app.viewName = 'free'; } else { app.step(1 / 60); app.view(VIEW(S.view) ? S.view : 'full', 0); if (first && !calm) { S.motion = 'hello'; apply.motion(0); refresh(); } }
  try { const t = +sessionStorage.getItem(asked); sessionStorage.removeItem(asked); if (t && Date.now() - t < 120000) { open('face', true); cam.tell('off', '카메라를 허용했으면 한 번 더 눌러 주세요.'); } } catch { /* no storage, no hint */ }
  started = true;
  requestAnimationFrame(() => requestAnimationFrame(() => body.classList.add('ready')));
}
