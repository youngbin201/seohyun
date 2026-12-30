// Runs in its own thread: finds the face in one camera picture after another and answers with numbers (pose, expression, a few outline points). Pictures never leave this thread.
import { FaceLandmarker } from '../vendor/mediapipe/vision_bundle.js';

const DIR = new URL('../vendor/mediapipe/', import.meta.url), WASM = new URL('vision.wasm', DIR).href, SIZE = [4365650, 5011854];
/** points drawn over the small picture: eyes, brows, lips, nose and the outline of the face */
const DOTS = [33, 160, 158, 133, 153, 144, 263, 387, 385, 362, 380, 373, 70, 105, 107, 300, 334, 336, 61, 39, 0, 269, 291, 405, 17, 181, 13, 14, 1, 168, 10, 338, 389, 454, 361, 397, 152, 172, 132, 234, 162, 109];
/** sizes read off the face itself, as parts of the distance between the eyes: how far the lids are open, how high the brows sit, how wide and how open the mouth is. Subject's left first */
function measure(p, ratio) {
  const P = i => [p[i].x * ratio, p[i].y, p[i].z * ratio], D = (a, b) => { const u = P(a), v = P(b); return Math.hypot(u[0] - v[0], u[1] - v[1], u[2] - v[2]); }, up = (a, c, d) => { const m = P(a), q = P(c), r = P(d), e = [0, 1, 2].map(i => r[i] - q[i]), l = Math.hypot(...e), w = [0, 1, 2].map(i => m[i] - q[i]), t = w.reduce((s, x, i) => s + x * e[i], 0) / l; return Math.sqrt(Math.max(0, w.reduce((s, x) => s + x * x, 0) - t * t)); };
  /** where the iris sits between the corners of its eye: across (to the subject's left) and up, in eye widths */
  const iris = (c, r, l) => { const a = P(r), b = P(l), m = P(c), w = Math.hypot(b[0] - a[0], b[1] - a[1]), x = (b[0] - a[0]) / w, y = (b[1] - a[1]) / w, u = m[0] - a[0], v = m[1] - a[1]; return [(u * x + v * y) / w - .5, (u * y - v * x) / w]; };
  const eye = D(33, 263), A = iris(473, 362, 263), B = iris(468, 33, 133); return { gaze: [(A[0] + B[0]) / 2, (A[1] + B[1]) / 2], lids: [(D(387, 373) + D(385, 380)) / 2 / D(263, 362), (D(160, 144) + D(158, 153)) / 2 / D(33, 133)], inner: [up(336, 362, 263) / eye, up(107, 133, 33) / eye], outer: [up(334, 362, 263) / eye, up(105, 133, 33) / eye], wide: D(61, 291) / eye, gap: D(13, 14) / eye };
}
let got = 0, model = null, last = 0;

/** binary data kept as JSON text, see src/lib/pack.py */
async function unpack(name) {
  for (let n = 0; ; n++) {
    let sum = 0; try {
      const res = await fetch(new URL(name, DIR)); if (!res.ok) throw new Error(name + ' ' + res.status); const rd = res.body.getReader(), td = new TextDecoder(); let text = '';
      for (;;) { const { done, value } = await rd.read(); if (done) break; text += td.decode(value, { stream: true }); sum += value.length; got += value.length; postMessage({ load: Math.min(1, got / (SIZE[0] + SIZE[1])) }); }
      const d = JSON.parse(text), rows = d.data.map(atob), raw = new Uint8Array(d.bytes); let o = 0; for (const r of rows) for (let i = 0; i < r.length; i++) raw[o++] = r.charCodeAt(i); if (o !== d.bytes) throw new Error(name + ' arrived incomplete');
      return d.gzip ? new Uint8Array(await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()) : raw;
    } catch (e) { got -= sum; if (n > 1) throw e; await new Promise(r => setTimeout(r, 700 * (n + 1))); }
  }
}

async function start() {
  const [wasm, task] = await Promise.all([unpack('wasm.json'), unpack('face_landmarker.json')]);
  /** from here on the library gets its own program and nothing else from the network */
  self.fetch = async url => { if (String(url?.url ?? url) !== WASM) throw new TypeError('blocked'); return new Response(wasm, { headers: { 'Content-Type': 'application/wasm' } }); };
  model = await FaceLandmarker.createFromOptions({ wasmLoaderPath: new URL('vision_wasm_module_internal.js', DIR).href, wasmBinaryPath: WASM }, { baseOptions: { modelAssetBuffer: task, delegate: 'CPU' }, runningMode: 'VIDEO', numFaces: 1, outputFaceBlendshapes: true, outputFacialTransformationMatrixes: true });
  postMessage({ ready: true });
}

onmessage = ({ data: { image, time } }) => {
  if (!model) { image.close(); return; } const t0 = performance.now(); last = Math.max(last + 1, time); let out = { time, face: false };
  try {
    const r = model.detectForVideo(image, last), m = r.facialTransformationMatrixes?.[0]?.data, b = r.faceBlendshapes?.[0]?.categories, p = r.faceLandmarks?.[0];
    if (m && b && p) out = { time, face: true, pose: Float32Array.from(m), shapes: Object.fromEntries(b.map(c => [c.categoryName, c.score])), size: measure(p, image.width / image.height), dots: Float32Array.from(DOTS.flatMap(i => [p[i].x, p[i].y])) };
  } catch (e) { out.error = String(e?.message ?? e); }
  image.close(); out.cost = performance.now() - t0; postMessage(out);
};
start().catch(e => postMessage({ failed: String(e?.message ?? e) }));
