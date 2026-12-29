// Loads the character file, gives every part its material and exposes the switches the UI needs.
import * as THREE from '../vendor/three.module.js';
import { GLTFLoader } from '../vendor/GLTFLoader.js';
import { U, surface, depthMaterial } from './shading.js';

const RENAME = { _ao: 'aAO', _soft: 'aSoft', _line: 'aLine', _hide: 'aHide', _part: 'aPart', _hair: 'aHair', color: 'aCol', joints_1: 'aSk1', weights_1: 'aWt1' };
const lin = (r, g, b) => new THREE.Color(Math.pow(r / 255, 2.2), Math.pow(g / 255, 2.2), Math.pow(b / 255, 2.2)), raw = (r, g, b) => new THREE.Color(r / 255, g / 255, b / 255);

/** points are stored as 16 bit numbers inside a box; put them back into metres */
function unpack(mesh) {
  const g = mesh.geometry, { scale, offset } = mesh.userData, metres = (a, o) => { const n = a.count, f = new Float32Array(n * 3); for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) f[i * 3 + k] = a.getComponent(i, k) * scale + o[k]; return new THREE.BufferAttribute(f, 3); };
  g.setAttribute('position', metres(g.attributes.position, offset)); const m = g.morphAttributes.position; if (m) g.morphAttributes.position = m.map(a => metres(a, [0, 0, 0])); g.boundingBox = g.boundingSphere = null; mesh.skeleton.calculateInverses();
}

/** one download, tried again twice when the connection drops; got(n) reports bytes and is taken back on a failure */
async function download(url, read, got) {
  for (let n = 0; ; n++) {
    let sum = 0; try { const res = await fetch(url); if (!res.ok) throw new Error(url + ' ' + res.status); return await read(res, b => { sum += b; got?.(b); }); }
    catch (e) { if (n > 1) throw e; got?.(-sum); await new Promise(r => setTimeout(r, 700 * (n + 1))); }
  }
}
const fetchJson = url => download(url, r => r.json());

/** binary data kept as JSON text (build/pack.py): a head line, then one base64 row per line, decoded while it arrives */
const fetchPacked = (url, onBytes) => download(url, async (res, got) => {
  let text = '', head = null, out = null, o = 0; const td = new TextDecoder();
  const line = s => {
    if (!head) { head = JSON.parse(s + ']}'); out = new Uint8Array(head.bytes); return; }
    const a = s.indexOf('"'), b = s.lastIndexOf('"'); if (b > a) { const r = atob(s.slice(a + 1, b)); for (let i = 0; i < r.length; i++) out[o++] = r.charCodeAt(i); }
  };
  const take = more => { text += more; let i = 0, j; while ((j = text.indexOf('\n', i)) >= 0) { line(text.slice(i, j)); i = j + 1; } text = text.slice(i); };
  if (res.body) { const rd = res.body.getReader(); for (;;) { const { done, value } = await rd.read(); if (done) break; got(value.length); take(td.decode(value, { stream: true })); } } else take(await res.text());
  if (!head || o !== head.bytes) throw new Error(url + ' arrived incomplete'); delete head.data; return { ...head, buffer: out.buffer };
}, onBytes);

/** pictures travel as plain downloads too, so that WebGL accepts them inside a sandboxed frame */
async function fetchImage(url) {
  const blob = await download(url, r => r.blob());
  try { return await createImageBitmap(blob, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); }
  catch { const im = new Image(); im.src = URL.createObjectURL(blob); await im.decode(); URL.revokeObjectURL(im.src); return im; }
}

export class Character {
  constructor(renderer) { this.renderer = renderer; this.parts = {}; this.outlines = []; this.casters = []; this.wear = { hoodie: true, shorts: true, hair: true, under: true }; }
  async load(base, onBytes) {
    const an = this.renderer.capabilities.getMaxAnisotropy();
    const tex = async (f, wrap) => { const t = new THREE.Texture(await fetchImage(base + f)); t.flipY = false; t.colorSpace = THREE.NoColorSpace; t.anisotropy = Math.min(8, an); if (wrap) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.needsUpdate = true; return t; };
    const names = { fa: 'face_albedo.jpg', fn: 'face_normal.jpg', fo: 'face_orm.jpg', ba: 'body_albedo.jpg', bn: 'body_normal.jpg', bo: 'body_orm.jpg', ha: 'hoodie_albedo.jpg', hn: 'hoodie_normal.jpg', ho: 'hoodie_orm.jpg', ia: 'inner_albedo.jpg', in: 'inner_normal.jpg', io: 'inner_orm.jpg', hs: 'hair_strand.jpg', hl: 'hair_normal.jpg', hf: 'hair_front.jpg', ir: 'iris.jpg' };
    const [file, rig, col, ...tx] = await Promise.all([fetchPacked(base + 'seohyun.json', onBytes), fetchJson(base + 'rig.json'), fetchPacked(base + 'collider.json'), ...Object.entries(names).map(([k, f]) => tex(f))]);
    const t = {}; Object.keys(names).forEach((k, i) => { t[k] = tx[i]; }); this.tex = t; this.rig = rig; this.collider = { ...col, data: new Int8Array(col.buffer) };
    const g = await new Promise((ok, no) => new GLTFLoader().parse(file.buffer, base, ok, no)); this.gltf = g; this.scene = g.scene; this.clips = g.animations; this.bones = {}; this.scene.traverse(o => { if (o !== g.scene && !o.isMesh && !o.name.startsWith('mesh_')) this.bones[o.name] = o; });
    this.scene.updateMatrixWorld(true); this.rest = {}; for (const n in this.bones) this.rest[n] = new THREE.Vector3().setFromMatrixPosition(this.bones[n].matrixWorld);
    const meshes = []; this.scene.traverse(o => { if (o.isSkinnedMesh) meshes.push(o); });
    for (const m of meshes) unpack(m);
    const C3 = (r, g_, b) => ({ value: raw(r, g_, b) }); this.shared = { uBlush: { value: 0 }, uGlow: { value: .10 }, uPupil: { value: 1 }, uOuter: C3(66, 52, 49), uInner: C3(74, 66, 84), uGloss: C3(128, 112, 120), uRoot: C3(54, 42, 40), hoodieTint: C3(255, 255, 255), uAlpha: { value: .86 }, uPaint: { value: 1 } };
    const s = this.shared, cloth = (geo, a, n, o, shade, tint, def = {}) => surface('CLOTH', geo, { tAlb: t[a], tNrm: t[n], tOrm: t[o], uShade: { value: new THREE.Vector3(...shade) }, uTintA: tint }, def, { side: THREE.DoubleSide });
    const LINE = { face: lin(66, 26, 27), body: lin(96, 42, 38), hair: lin(28, 20, 20), hoodie: lin(26, 24, 26), shorts: lin(12, 11, 12), panty: lin(150, 128, 126), bra: lin(150, 128, 126) };
    for (const m of meshes) {
      const n = m.name.replace('mesh_', ''), geo = m.geometry; for (const k in RENAME) if (geo.attributes[k]) { geo.setAttribute(RENAME[k], geo.attributes[k]); geo.deleteAttribute(k); } m.frustumCulled = false; m.name = n; this.parts[n] = m; if (n === 'hoodie') geo.userData.hem = true; if (/shorts|panty|body/.test(n)) geo.userData.tuck = true; const one = { value: lin(255, 255, 255) };
      let mat; switch (n) {
        case 'face': mat = surface('SKIN', geo, { tAlb: t.fa, tNrm: t.fn, tOrm: t.fo, uBlush: s.uBlush, uRoot: s.uRoot }, { FACE: 1 }); break;
        case 'body': mat = surface('SKIN', geo, { tAlb: t.ba, tNrm: t.bn, tOrm: t.bo, uBlush: s.uBlush }, { PAINTED: 1 }); break;
        case 'hoodie': mat = cloth(geo, 'ha', 'hn', 'ho', [.50, .47, .53], s.hoodieTint, { HOODIE: 1 }); break;
        case 'shorts': mat = cloth(geo, 'ia', 'in', 'io', [.46, .44, .50], one, { PAINTED: 1, TRIM: 1 }); break;
        case 'panty': case 'bra': mat = cloth(geo, 'ia', 'in', 'io', [.68, .60, .63], one); break;
        case 'hair': mat = surface('HAIR', geo, { tStrand: t.hs, tNrm: t.hl, tFront: t.hf, uPaint: s.uPaint, uOuter: s.uOuter, uInner: s.uInner, uGloss: s.uGloss }, {}, { side: THREE.DoubleSide, stencilWrite: true, stencilRef: 1, stencilZPass: THREE.ReplaceStencilOp }); break;
        case 'eyes': mat = surface('EYE', geo, { tIris: t.ir, uGlow: s.uGlow, uPupil: s.uPupil }, { IRIS: 1 }); break;
        case 'lines': mat = surface('LINES', geo, {}, { LIFT: '.0009' }, { side: THREE.DoubleSide, transparent: true }); break;
        default: mat = surface('MOUTH', geo, {}, {}, { side: THREE.DoubleSide });
      }
      m.material = mat; m.renderOrder = { body: 0, shorts: 1, panty: 1, bra: 1, hoodie: 2, face: 3, mouth: 3, eyes: 4, hair: 5, lines: 6 }[n];
      if (!/eyes|lines|mouth/.test(n)) this.casters.push({ mesh: m, depth: depthMaterial(geo), head: n === 'hair' || n === 'hoodie', on: () => this.shown(n) });
      if (LINE[n]) { const o = new THREE.SkinnedMesh(geo, surface('OUTLINE', geo, { uLine: { value: LINE[n] }, uOutline: { value: { face: 1.15, hair: 1.25, body: 1.0, hoodie: 1.3, shorts: 1.3 }[n] || 1.1 } }, { OUTLINE: 1 }, { side: THREE.BackSide })); o.bind(m.skeleton, m.bindMatrix); o.morphTargetInfluences = m.morphTargetInfluences; o.morphTargetDictionary = m.morphTargetDictionary; o.frustumCulled = false; o.renderOrder = m.renderOrder; o.name = n + '_line'; o.userData.of = n; this.outlines.push(o); }
      if (n === 'lines') { const o = new THREE.SkinnedMesh(geo, surface('LINES', geo, { uAlpha: s.uAlpha }, { THROUGH: 1 }, { side: THREE.DoubleSide, transparent: true, depthTest: false, depthWrite: false, stencilWrite: true, stencilRef: 1, stencilFunc: THREE.EqualStencilFunc })); o.bind(m.skeleton, m.bindMatrix); o.morphTargetInfluences = m.morphTargetInfluences; o.morphTargetDictionary = m.morphTargetDictionary; o.frustumCulled = false; o.renderOrder = 8; o.name = 'lines_through'; o.userData.of = 'lines'; this.through = o; }
    }
    this.splitBody(); this.setWear({}); return this;
  }
  /** all meshes live directly under the scene root so the shadow pass can switch them one by one */
  attach(scene) { for (const n in this.parts) scene.add(this.parts[n]); for (const o of this.outlines) scene.add(o); scene.add(this.through); scene.add(this.scene); }
  /** order the body triangles so that skin under closed clothing is simply not drawn */
  splitBody() {
    const g = this.parts.body.geometry, I = g.index.array, h = g.attributes.aHide, A = [[], [], []], P = g.attributes.position, mid = (f, v) => (f.call(P, v[0]) + f.call(P, v[1]) + f.call(P, v[2])) / 3, neck = (...v) => Math.abs(mid(P.getX, v)) < (mid(P.getY, v) > 1.235 ? .18 : .13) && mid(P.getZ, v) > 0 && mid(P.getY, v) > 1.03 && mid(P.getY, v) < 1.36;   // the skin goes on for a hand's breadth below the tip of the neckline, which can be looked into from above
    for (let i = 0; i < I.length; i += 3) { const a = I[i], b = I[i + 1], c = I[i + 2]; const H = Math.min(h.getX(a), h.getX(b), h.getX(c)) > .5 && !neck(a, b, c), S = Math.min(h.getY(a), h.getY(b), h.getY(c)) > .5; A[H ? 1 : S ? 2 : 0].push(a, b, c); }
    g.setIndex(new THREE.BufferAttribute(new Uint16Array(A[0].concat(A[1], A[2])), 1)); this.bodySplit = A.map(a => a.length); const fix = m => { m.material = [m.material]; }; fix(this.parts.body); this.outlines.filter(o => o.userData.of === 'body').forEach(fix);
  }
  shown(n) { const w = this.wear; return n === 'hoodie' ? w.hoodie : n === 'shorts' ? w.shorts : n === 'bra' ? !w.hoodie : n === 'panty' ? !w.shorts : n === 'hair' ? w.hair : true; }
  setWear(w) {
    Object.assign(this.wear, w); for (const n in this.parts) this.parts[n].visible = this.shown(n); for (const o of this.outlines) o.visible = this.shown(o.userData.of) && !this.noLines; if (this.through) this.through.visible = this.wear.hair;
    const g = this.parts.body.geometry, [a, h, s] = this.bodySplit; g.clearGroups(); g.addGroup(0, a, 0); if (!this.wear.hoodie) g.addGroup(a, h, 0); if (!this.wear.shorts) g.addGroup(a + h, s, 0); U.uWear.value.set(+this.wear.hoodie, +this.wear.shorts, +this.wear.hair);
  }
}
