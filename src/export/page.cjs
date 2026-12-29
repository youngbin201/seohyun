// export, step 2: reads finished poses and painted hair out of the viewer itself.  node page.cjs anim id,id,…  |  node page.cjs rest  |  node page.cjs hair
const { chromium } = require('playwright'); const http = require('http'), fs = require('fs'), path = require('path');
const root = path.join(__dirname, '../../viewer'), out = path.join(__dirname, 'build'), mime = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.css': 'text/css' };
const srv = http.createServer((q, r) => { const u = decodeURIComponent(q.url.split('?')[0]), f = u.startsWith('/_x/') ? path.join(out, 'bake', path.basename(u)) : path.join(root, u.replace(/\/$/, '/index.html')); fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, { 'content-type': mime[path.extname(f)] || 'application/octet-stream' }); r.end(d); } }); });
const setup = () => {
  const b64 = a => { const u = new Uint8Array(a.buffer, a.byteOffset, a.byteLength); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode.apply(null, u.subarray(i, i + 32768)); return btoa(s); };
  const M = app.motion, her = app.her, chainNodes = new Set(); for (const [ch] of [[M.hair], [M.cord]]) for (const c of ch.c) { for (let i = 1; i < c.n; i++) chainNodes.add(`${c.name}_${i}`); chainNodes.add(c.name + '_end'); }
  const names = Object.keys(her.bones).filter(n => !chainNodes.has(n) && her.bones[n].parent && n !== 'HanSeohyun'); M.gaze = false; app.face.autoBlink = false; M.windOn = false; M.bust = 1;
  const uHem = Object.values(her.parts)[0].material.uniforms.uHem.value;
  const chains = [...M.hair.c.map(c => [M.hair, c, () => M.Mh.elements]), ...M.cord.c.map(c => [M.cord, c, k => M.Ms[M.cord.c.indexOf(k)].elements])], cb = chains.map(([, c]) => [c.name, c.n - 1]);
  const width = names.length * 4 + 3 + 12 + cb.reduce((a, c) => a + c[1], 0) * 12 + 4;
  const grab = (o, k) => {
    for (const n of names) { const q = her.bones[n].quaternion; o[k++] = q.x; o[k++] = q.y; o[k++] = q.z; o[k++] = q.w; } const p = her.bones.hips.position; o[k++] = p.x; o[k++] = p.y; o[k++] = p.z;
    for (const S of ['L', 'R']) { const b = her.bones['breast' + S]; o[k++] = b.position.x; o[k++] = b.position.y; o[k++] = b.position.z; o[k++] = b.scale.x; o[k++] = b.scale.y; o[k++] = b.scale.z; }
    for (const [ch, get] of [[M.hair, () => M.Mh.elements], [M.cord, c => M.Ms[M.cord.c.indexOf(c)].elements]]) ch.matrices(get, (c, i, r, x, y, z) => { for (let j = 0; j < 9; j++) o[k++] = r[j]; o[k++] = x; o[k++] = y; o[k++] = z; });
    o[k++] = uHem.x; o[k++] = uHem.y; o[k++] = uHem.z; o[k++] = uHem.w; return k;
  };
  window.X = {
    layout: { names, parents: Object.fromEntries(names.map(n => [n, her.bones[n].parent.name])), chains: cb, width, rest: Object.fromEntries(Object.entries(her.rest).map(([n, v]) => [n, v.toArray()])) },
    wear(h) { her.setWear({ hoodie: h, shorts: true, hair: true }); },
    sample(id) {
      const i = M.info[id], a = M.actions[id], D = a.getClip().duration, still = D < .1, F = still ? 0 : Math.round(D * 30), sub = 2, dt = still ? 1 / 60 : D / F / sub, w = 1.55, turns = i.loop && D > 2.6 ? Math.max(1, Math.round(w * D / 6.283185)) : 0;
      M.play(id, 0); M.first = true; for (const S of ['L', 'R']) M.jig[S].reset();
      const at = (t, hold) => { const u = i.loop ? ((t % D) + D) % D : Math.min(Math.max(t, 0), D); a.paused = false; a.enabled = true; a.time = hold ? 0 : i.loop ? (u - dt + D) % D : u - dt; if (hold) M.speed = 0; else M.speed = 1; M.time = (i.loop ? (turns ? 6.283185 * turns * u / D / w : 0) : Math.max(t, 0)) - dt; M.update(dt, null, null); };
      const o = new Float32Array((F + 1) * width); let k = 0;
      if (still) { for (let j = 0; j < 240; j++) at(0, true); k = grab(o, k); return { F, D, still, dt, data: b64(o) }; }
      if (i.loop) { const n = Math.max(2, Math.ceil(5 / D)); for (let j = -n * F * sub; j < 0; j++) at(j * dt); } else for (let j = 0; j < 240; j++) at(0, true);
      for (let f = 0; f <= F; f++) { if (f === 0) { if (i.loop) at(0); } else for (let s = 1; s <= sub; s++) at((f - 1) / 30 * (D * 30 / F) + s * dt); k = grab(o, k); }
      return { F, D, still, dt, turns, data: b64(o) };
    },
    async hair(size) { app.frame(); app.frame();
      const THREE = await import('/vendor/three.module.js'), J = await (await fetch('/_x/hair.json')).json(), buf = await (await fetch('/_x/hair.bin')).arrayBuffer(); const src = new Uint32Array(buf, J.src, J.n), uv = new Float32Array(buf, J.uv, J.n * 2), tan = new Float32Array(buf, J.tan, J.n * 4), idx = new Uint32Array(buf, J.idx, J.t * 3);
      const mesh0 = her.parts.hair, g0 = mesh0.geometry, m0 = mesh0.material, g = new THREE.BufferGeometry(); if (g0.attributes.position.count !== J.points) throw new Error('hair points ' + g0.attributes.position.count + ' ' + J.points);
      for (const n in g0.attributes) { if (/skin/.test(n)) continue; const A = g0.attributes[n], s = A.itemSize, d = new Float32Array(J.n * s), get = [A.getX, A.getY, A.getZ, A.getW]; for (let i = 0; i < J.n; i++) for (let c = 0; c < s; c++) d[i * s + c] = get[c].call(A, src[i]); g.setAttribute(n, new THREE.BufferAttribute(d, s)); }
      g.setAttribute('uvB', new THREE.BufferAttribute(uv, 2)); g.setAttribute('tanB', new THREE.BufferAttribute(tan, 4)); g.setIndex(new THREE.BufferAttribute(idx, 1));
      const cut = (s, a, b) => { if (!s.includes(a)) throw new Error('not found: ' + a.slice(0, 60)); return s.replace(a, b); };
      let vs = m0.vertexShader, fs_ = m0.fragmentShader; vs = cut(vs, 'void main(){', 'attribute vec2 uvB; attribute vec4 tanB; centroid varying vec4 vTB;\nvoid main(){ vTB = tanB;'); { const e = vs.lastIndexOf('}'); vs = vs.slice(0, e) + 'gl_Position = vec4(uvB * 2. - 1., 0., 1.); }'; }
      fs_ = cut(fs_, 'uniform sampler2D tStrand', 'uniform int uPass; centroid varying vec4 vTB; uniform sampler2D tStrand'); fs_ = cut(fs_, 'gl_FrontFacing ? 1. : -1.', '1.'); fs_ = cut(fs_, 'V = normalize(cameraPosition - vP), T', 'V = normalize(vec3(vR.x, 0., vR.z + .012)), T');
      fs_ = cut(fs_, 'float fv = smoothstep(.86, .98, vh.z)', 'float fv = .25'.replace('float fv', 'float fv')) ; fs_ = cut(fs_, 'mix(smoothstep(157.4, 153.6, h), 1., fv)', 'mix(smoothstep(157.4, 153.6, h), 1., smoothstep(.35, .75, rn.z))');
      { const k = fs_.lastIndexOf('gl_FragColor'), e = fs_.indexOf(';', k); fs_ = fs_.slice(0, k) + `
        if (uPass == 0) { vec3 q = s2l(max(c, 0.)) * mix(vec3(1.), mix(vec3(.52, .47, .52), vec3(1.), smoothstep(.04, .62, occ)), .5); q = mix(q * 12.92, 1.055 * pow(max(q, 1e-6), vec3(1. / 2.4)) - .055, step(.0031308, q)); gl_FragColor = vec4(q, 1.); }
        else if (uPass == 1) { vec3 t = normalize(vTB.xyz - S * dot(S, vTB.xyz)), b = cross(S, t) * sign(vTB.w); gl_FragColor = vec4(vec3(dot(N, t), dot(N, b), dot(N, S)) * .5 + .5, 1.); }
        else gl_FragColor = vec4(occ, clamp(.60 - .16 * (st.g - .5) + .12 * line, 0., 1.), 0., 1.)` + fs_.slice(e); }
      const uP = { value: 0 }, mat = new THREE.ShaderMaterial({ uniforms: { ...m0.uniforms, uPass: uP }, defines: { ...m0.defines }, vertexShader: vs, fragmentShader: fs_, side: THREE.DoubleSide, depthTest: false, depthWrite: false }), me = new THREE.Mesh(g, mat); me.frustumCulled = false; const sc = new THREE.Scene(); sc.add(me);
      const r = app.renderer, rt = new THREE.WebGLRenderTarget(size, size, { type: THREE.UnsignedByteType, depthBuffer: false }), res = []; const old = r.getRenderTarget(), cc = r.getClearColor(new THREE.Color()), ca = r.getClearAlpha(); r.setClearColor(0, 0);
      for (let p = 0; p < 3; p++) { uP.value = p; r.setRenderTarget(rt); r.clear(); r.render(sc, app.cam); const px = new Uint8Array(size * size * 4); r.readRenderTargetPixels(rt, 0, 0, size, size, px); X['px' + p] = px; } r.setRenderTarget(old); r.setClearColor(cc, ca); return size;
    },
    chunk(p, a, b) { return b64(X['px' + p].subarray(a, b)); },
  };
};
(async () => {
  const [, , what, arg] = process.argv; await new Promise(o => srv.listen(0, o)); const port = srv.address().port, t0 = Date.now();
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); const p = await b.newPage({ viewport: { width: 320, height: 320 } });
  p.on('console', m => { const t = m.text(); if (m.type() === 'error' || (m.type() === 'warning' && !/GPU stall|swiftshader/i.test(t))) console.log(m.type() + ':', t.slice(0, 2500)); }); p.on('pageerror', e => console.log('pageerror:', String(e.stack).slice(0, 900)));
  await p.goto(`http://localhost:${port}/index.html?still`); await p.waitForFunction(() => window.app && window.app.ready, null, { timeout: 90000 }); await p.evaluate(setup); const put = (f, s) => fs.writeFileSync(path.join(out, f), Buffer.from(s, 'base64'));
  if (what === 'rest') { const l = await p.evaluate(() => X.layout); fs.writeFileSync(path.join(out, 'layout.json'), JSON.stringify(l)); for (const [n, h] of [['worn', true], ['bare', false]]) { const r = await p.evaluate(h => { X.wear(h); return X.sample('apose'); }, h); put(`anim/_${n}.bin`, r.data); } console.log('rest done', l.names.length, l.width); }
  if (what === 'anim') for (const id of arg.split(',')) { const t = Date.now(), r = await p.evaluate(i => { X.wear(true); return X.sample(i); }, id); put(`anim/${id}.bin`, r.data); delete r.data; fs.writeFileSync(path.join(out, `anim/${id}.json`), JSON.stringify(r)); console.log(id, JSON.stringify(r), Date.now() - t, 'ms'); }
  if (what === 'hair') { const s = await p.evaluate(s => X.hair(s), +arg); for (let k = 0; k < 3; k++) { const f = fs.openSync(path.join(out, `bake/hair${k}.raw`), 'w'), n = s * s * 4, c = 12e6; for (let a = 0; a < n; a += c) fs.writeSync(f, Buffer.from(await p.evaluate(([k, a, b]) => X.chunk(k, a, b), [k, a, Math.min(n, a + c)]), 'base64')); fs.closeSync(f); } console.log('hair baked', s); }
  console.log('total', Date.now() - t0, 'ms'); await b.close(); srv.close();
})().catch(e => { console.log('FAIL', String(e).slice(0, 900)); process.exit(1); });
