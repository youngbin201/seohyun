// Secondary motion: hair and draw-cord chains (position based, inextensible) and the soft-tissue spring.
// Pure number crunching on typed arrays, no rendering code, so it also runs head-less in tests.

const clamp = (x, a, b) => x < a ? a : x > b ? b : x;

/** signed distance grid living in the space of one bone; values in metres, positive outside */
export class SdfGrid {
  constructor(meta, data, offset) { this.nx = meta.dim[0]; this.ny = meta.dim[1]; this.nz = meta.dim[2]; this.lo = meta.lo.map(v => v * .01); this.h = meta.h * .01; this.s = .01 / meta.scale; this.d = data; this.o = offset; this.g = new Float32Array(3); }
  /** p in bone space; returns the distance and leaves the gradient in this.g */
  sample(x, y, z) {
    const { nx, ny, nz, d, o, h } = this; let fx = (x - this.lo[0]) / h, fy = (y - this.lo[1]) / h, fz = (z - this.lo[2]) / h; if (fx < 0 || fy < 0 || fz < 0 || fx > nx - 1.001 || fy > ny - 1.001 || fz > nz - 1.001) return 1;
    const i = fx | 0, j = fy | 0, k = fz | 0; fx -= i; fy -= j; fz -= k; const a = o + i + nx * (j + ny * k), sy = nx, sz = nx * ny;
    const c000 = d[a], c100 = d[a + 1], c010 = d[a + sy], c110 = d[a + sy + 1], c001 = d[a + sz], c101 = d[a + sz + 1], c011 = d[a + sz + sy], c111 = d[a + sz + sy + 1];
    const c00 = c000 + (c100 - c000) * fx, c10 = c010 + (c110 - c010) * fx, c01 = c001 + (c101 - c001) * fx, c11 = c011 + (c111 - c011) * fx, c0 = c00 + (c10 - c00) * fy, c1 = c01 + (c11 - c01) * fy;
    const gx = ((c100 - c000) * (1 - fy) + (c110 - c010) * fy) * (1 - fz) + ((c101 - c001) * (1 - fy) + (c111 - c011) * fy) * fz, gy = (c10 - c00) * (1 - fz) + (c11 - c01) * fz, gz = c1 - c0; const l = Math.hypot(gx, gy, gz) || 1; this.g[0] = gx / l; this.g[1] = gy / l; this.g[2] = gz / l; return (c0 + (c1 - c0) * fz) * this.s;
  }
}

const mulP = (m, x, y, z, o) => { o[0] = m[0] * x + m[4] * y + m[8] * z + m[12]; o[1] = m[1] * x + m[5] * y + m[9] * z + m[13]; o[2] = m[2] * x + m[6] * y + m[10] * z + m[14]; };
const mulD = (m, x, y, z, o) => { o[0] = m[0] * x + m[4] * y + m[8] * z; o[1] = m[1] * x + m[5] * y + m[9] * z; o[2] = m[2] * x + m[6] * y + m[10] * z; };
const invP = (m, x, y, z, o) => { const a = x - m[12], b = y - m[13], c = z - m[14]; o[0] = m[0] * a + m[1] * b + m[2] * c; o[1] = m[4] * a + m[5] * b + m[6] * c; o[2] = m[8] * a + m[9] * b + m[10] * c; };   // rigid

/** tuning per hair family: k0/k1 = pull towards the styled shape at root/tip, g = gravity share, drag = air, carry = share of the head's travel the lock simply rides along with (tames the bounce of running and jumping) */
export const FAMILY = {
  back: { k0: .30, k1: .012, g: 1.0, drag: 1.9, carry: .35, r: .010 }, sideL: { k0: .22, k1: .012, g: .9, drag: 2.4, carry: .66, r: .009, bend: 13 }, sideR: { k0: .22, k1: .012, g: .9, drag: 2.4, carry: .66, r: .009, bend: 13 },
  cheekL: { k0: .30, k1: .10, g: .25, drag: 3, carry: .4, r: .003 }, cheekR: { k0: .30, k1: .10, g: .25, drag: 3, carry: .4, r: .003 }, bang: { k0: .34, k1: .13, g: .12, drag: 3, carry: .4, r: .003 }, fly: { k0: .22, k1: .06, g: .05, drag: 4, carry: .75, r: .011 }, string: { k0: .16, k1: .05, g: 1.0, hang: 1, drag: 2.6, carry: .6, r: .0025 },
};

const BEND = 28 * Math.PI / 180;

export class Chains {
  /** list: [{fam, rest: Float32Array(xyz of n+1 nodes, metres, model space)}] ; all roots ride on `anchor(chain)` matrices */
  constructor(list) {
    let n = 0; this.c = list.map(q => { const m = q.rest.length / 3, c = { goal: q.rest, ...q, o: n, n: m, f: FAMILY[q.fam] || FAMILY[q.fam.replace(/\d+$/, '')] }; n += m; return c; }); this.n = n; this.ride = [0, 0, 0]; this.p = new Float64Array(n * 3); this.q = new Float64Array(n * 3); this.L = new Float32Array(n); this.k = new Float32Array(n); this.rad = new Float32Array(n); this.fr = new Float32Array(n); this.sv = new Float32Array(n * 3); this.frame2 = null; this.bed = null; this.lain = new Uint8Array(n); this.stiff = 1; this.wind = [0, 0, 0]; this.gravity = 9.8;
    for (const c of this.c) for (let i = 0; i < c.n; i++) { const a = c.o + i, r = c.rest; if (i) this.L[a] = Math.hypot(r[i * 3] - r[i * 3 - 3], r[i * 3 + 1] - r[i * 3 - 2], r[i * 3 + 2] - r[i * 3 - 1]); const u = i / (c.n - 1); this.k[a] = c.f.k0 * Math.pow(c.f.k1 / c.f.k0, u); this.rad[a] = c.f.r; }
    // how far each joint may bend: its styled curl plus a little; a lock of hair never folds like a hinge
    this.max = new Float32Array(n); for (const c of this.c) for (let i = 1; i + 1 < c.n; i++) { const r = c.rest, j = i * 3, u = [r[j] - r[j - 3], r[j + 1] - r[j - 2], r[j + 2] - r[j - 1]], w = [r[j + 3] - r[j], r[j + 4] - r[j + 1], r[j + 5] - r[j + 2]]; this.max[c.o + i] = Math.acos(clamp((u[0] * w[0] + u[1] * w[1] + u[2] * w[2]) / (Math.hypot(...u) * Math.hypot(...w) || 1), -1, 1)); }
    for (const c of this.c) { const b = c.f.bend ? c.f.bend * Math.PI / 180 : BEND, o = c.o, w = Array.from(this.max.subarray(o, o + c.n)); for (let i = 1; i + 1 < c.n; i++) this.max[o + i] = Math.max(w[i], w[i - 1], w[i + 1]) + b; }
    this.view = new Float64Array(n * 3);
    this.pairs = []; this.ties = []; this.M = null; this.cols = [];
  }
  /** keep neighbouring chains of a curtain together */
  link(names, soft = .10) { for (let a = 0; a + 1 < names.length; a++) { const A = this.c.find(c => c.name === names[a]), B = this.c.find(c => c.name === names[a + 1]); for (let i = 2; i < Math.min(A.n, B.n); i++) { const x = A.rest, y = B.rest, d = Math.hypot(x[i * 3] - y[i * 3], x[i * 3 + 1] - y[i * 3 + 1], x[i * 3 + 2] - y[i * 3 + 2]); this.pairs.push([A.o + i, B.o + i, d, soft]); } } }
  /** two chains that carry one lock always stay side by side */
  bind(a, b) { const A = this.c.find(c => c.name === a), B = this.c.find(c => c.name === b); if (A && B) this.ties.push([A, B]); }
  tie(w) {
    const { p, q } = this; for (const [A, B] of this.ties) for (let i = 2, n = Math.min(A.n, B.n); i < n; i++) {
      const a = (A.o + i) * 3, b = (B.o + i) * 3, u = A.goal, v = B.goal, j = i * 3, d = Math.hypot(u[j] - v[j], u[j + 1] - v[j + 1], u[j + 2] - v[j + 2]); let x = p[b] - p[a], y = p[b + 1] - p[a + 1], z = p[b + 2] - p[a + 2]; const l = Math.hypot(x, y, z) || 1e-6, e = l > d * 1.1 ? 1 - d * 1.1 / l : l < d * .6 ? 1 - d * .6 / l : 0; if (!e) continue;
      x *= e * w; y *= e * w; z *= e * w; p[a] += x; p[a + 1] += y; p[a + 2] += z; p[b] -= x; p[b + 1] -= y; p[b + 2] -= z; q[a] += x * .8; q[a + 1] += y * .8; q[a + 2] += z * .8; q[b] -= x * .8; q[b + 1] -= y * .8; q[b + 2] -= z * .8;
    }
  }
  reset(M) { const t = [0, 0, 0]; for (const c of this.c) for (let i = 0; i < c.n; i++) { const r = c.start || c.goal; mulP(M(c), r[i * 3], r[i * 3 + 1], r[i * 3 + 2], t); const a = (c.o + i) * 3; for (let k = 0; k < 3; k++) this.p[a + k] = this.q[a + k] = t[k]; } }
  /** joints bent too far give way on both sides, so that the bend spreads along the lock */
  unkink(c) {
    const { p, q } = this; for (let i = 1; i + 1 < c.n; i++) {
      const b = (c.o + i) * 3, a = b - 3, d = b + 3; let ux = p[b] - p[a], uy = p[b + 1] - p[a + 1], uz = p[b + 2] - p[a + 2], wx = p[d] - p[b], wy = p[d + 1] - p[b + 1], wz = p[d + 2] - p[b + 2]; const lu = Math.hypot(ux, uy, uz) || 1e-6, lw = Math.hypot(wx, wy, wz) || 1e-6; ux /= lu; uy /= lu; uz /= lu; wx /= lw; wy /= lw; wz /= lw;
      const an = Math.acos(clamp(ux * wx + uy * wy + uz * wz, -1, 1)), mx = this.max[c.o + i]; if (an <= mx) continue; const k = (1 - mx / an) * .5, s = i > 1 ? k : 0; let x = ux + (wx - ux) * s, y = uy + (wy - uy) * s, z = uz + (wz - uz) * s, l = lu / (Math.hypot(x, y, z) || 1); const bx = p[a] + x * l, by = p[a + 1] + y * l, bz = p[a + 2] + z * l; x = wx + (ux - wx) * k; y = wy + (uy - wy) * k; z = wz + (uz - wz) * k; l = lw / (Math.hypot(x, y, z) || 1);
      const sx = bx - p[b], sy = by - p[b + 1], sz = bz - p[b + 2], tx = bx + x * l - p[d], ty = by + y * l - p[d + 1], tz = bz + z * l - p[d + 2]; p[b] += sx; p[b + 1] += sy; p[b + 2] += sz; q[b] += sx * .7; q[b + 1] += sy * .7; q[b + 2] += sz * .7; for (let j = d, e = (c.o + c.n) * 3; j < e; j += 3) { p[j] += tx; p[j + 1] += ty; p[j + 2] += tz; q[j] += tx * .7; q[j + 1] += ty * .7; q[j + 2] += tz * .7; }
    }
  }
  /** one fixed step; M(chain) = head matrix the chain grows from, frame2 = chest matrix the lower part of long hair follows */
  step(dt, M, colliders) {
    const { p, q, L } = this, t = [0, 0, 0], b = [0, 0, 0], h2 = dt * dt, dn = [0, 0, 0], d2 = [0, 0, 0], gd = [0, 0, 0];
    for (const c of this.c) {
      const m = M(c), m2 = c.fam === 'back' ? this.frame2 : null, f = c.f, damp = Math.exp(-f.drag * dt), r = c.goal; let a = c.o * 3; mulP(m, r[0], r[1], r[2], t); const ride = this.ride; for (let k = 0; k < 3; k++) { ride[k] = (t[k] - p[a + k]) * (f.carry || 0); q[a + k] = p[a + k]; p[a + k] = t[k]; }
      // the styled shape already hangs in its own weight: what pulls across a styled direction is balanced there by the hair's own firmness, what pulls along the lock stays, so it swings like a pendulum
      mulD(m, 0, -1, 0, dn); if (m2) mulD(m2, 0, -1, 0, d2);
      for (let i = 1; i < c.n; i++) {
        a = (c.o + i) * 3; const u = i / (c.n - 1), fr = this.fr[c.o + i], sv = this.sv; if (f.carry) for (let k = 0; k < 3; k++) { p[a + k] += ride[k]; q[a + k] += ride[k]; } gd[0] = gd[2] = 0; gd[1] = -1;
        if (!f.hang) { const x = r[i * 3] - r[i * 3 - 3], y = r[i * 3 + 1] - r[i * 3 - 2], z = r[i * 3 + 2] - r[i * 3 - 1]; mulD(m, x, y, z, t); for (let k = 0; k < 3; k++) b[k] = dn[k]; if (m2) { const e = [0, 0, 0]; mulD(m2, x, y, z, e); for (let k = 0; k < 3; k++) { t[k] += (e[k] - t[k]) * u; b[k] += (d2[k] - b[k]) * u; } } const l = t[0] * t[0] + t[1] * t[1] + t[2] * t[2] || 1, w = (b[0] * t[0] + b[1] * t[1] + b[2] * t[2]) / l; for (let k = 0; k < 3; k++) gd[k] -= b[k] - w * t[k]; }
        for (let k = 0; k < 3; k++) { let v = (p[a + k] - q[a + k]) * damp; if (fr) v = sv[a + k] + (v - sv[a + k]) * (1 - fr); v = clamp(v, -.06, .06); q[a + k] = p[a + k]; p[a + k] += v + gd[k] * this.gravity * f.g * h2 + this.wind[k] * h2 * u; } this.fr[c.o + i] = 0;
        // hair lying on the chest keeps its place on the cloth: it creeps back to where it was laid, slower the further it was swept away
        if (this.lain[c.o + i]) { this.lain[c.o + i] = 0; const s = c.start || r; mulP(this.frame2, s[i * 3], s[i * 3 + 1], s[i * 3 + 2], t); const x = t[0] - p[a], y = t[1] - p[a + 1], z = t[2] - p[a + 2], w = .16 / (1 + Math.pow(Math.hypot(x, y, z) / .04, 2)); p[a] += x * w; p[a + 1] += y * w; p[a + 2] += z * w; q[a] += x * w * .6; q[a + 1] += y * w * .6; q[a + 2] += z * w * .6; }
      }
      // styled shape: every segment is drawn towards its rest direction in the frame of the segment before it
      let ux, uy, uz; for (let i = 1; i < c.n; i++) {
        a = (c.o + i) * 3; const g = c.o + i; mulD(m, r[i * 3] - r[i * 3 - 3], r[i * 3 + 1] - r[i * 3 - 2], r[i * 3 + 2] - r[i * 3 - 1], t); let x = t[0], y = t[1], z = t[2];
        if (m2) { const u = i / (c.n - 1); mulD(m2, r[i * 3] - r[i * 3 - 3], r[i * 3 + 1] - r[i * 3 - 2], r[i * 3 + 2] - r[i * 3 - 1], t); x += (t[0] - x) * u; y += (t[1] - y) * u; z += (t[2] - z) * u; }
        else if (i > 1) { // carry the bend of the previous segment on (partly), so that a swinging lock keeps its curl
          mulD(m, r[i * 3 - 3] - r[i * 3 - 6], r[i * 3 - 2] - r[i * 3 - 5], r[i * 3 - 1] - r[i * 3 - 4], b); const lb = Math.hypot(b[0], b[1], b[2]) || 1; b[0] /= lb; b[1] /= lb; b[2] /= lb; const cx = b[1] * uz - b[2] * uy, cy = b[2] * ux - b[0] * uz, cz = b[0] * uy - b[1] * ux, w = 1 + b[0] * ux + b[1] * uy + b[2] * uz; if (w > .02) { const d1 = cy * z - cz * y + w * x, d2 = cz * x - cx * z + w * y, d3 = cx * y - cy * x + w * z, e = 2 / (cx * cx + cy * cy + cz * cz + w * w); const nx = x + e * (cy * d3 - cz * d2), ny = y + e * (cz * d1 - cx * d3), nz = z + e * (cx * d2 - cy * d1); const rx = nx, ry = ny, rz = nz; const ln = Math.hypot(rx, ry, rz) || 1, l0 = L[g]; x = x * .45 + rx / ln * l0 * .55; y = y * .45 + ry / ln * l0 * .55; z = z * .45 + rz / ln * l0 * .55; } }
        const kk = Math.min(1, this.k[g] * this.stiff * dt * 120); p[a] += (p[a - 3] + x - p[a]) * kk; p[a + 1] += (p[a - 2] + y - p[a + 1]) * kk; p[a + 2] += (p[a - 1] + z - p[a + 2]) * kk; ux = p[a] - p[a - 3]; uy = p[a + 1] - p[a - 2]; uz = p[a + 2] - p[a - 1]; const l = Math.hypot(ux, uy, uz) || 1; ux /= l; uy /= l; uz /= l; }
    }
    for (const [a, c, d, s] of this.pairs) { const A = a * 3, B = c * 3, x = p[B] - p[A], y = p[B + 1] - p[A + 1], z = p[B + 2] - p[A + 2], l = Math.hypot(x, y, z) || 1e-6; const over = l > d * 1.18 ? l - d * 1.18 : l < d * .72 ? l - d * .72 : 0; if (over) { const e = over / l * s; p[A] += x * e; p[A + 1] += y * e; p[A + 2] += z * e; p[B] -= x * e; p[B + 1] -= y * e; p[B + 2] -= z * e; } }
    for (let it = 0; it < 2; it++) { this.tie(.5); for (const c of this.c) {
      if (!c.free) this.unkink(c);
      for (let i = 1; i < c.n; i++) {
        const g = c.o + i, a = g * 3; let x = p[a] - p[a - 3], y = p[a + 1] - p[a - 2], z = p[a + 2] - p[a - 1]; const l = Math.hypot(x, y, z) || 1e-6, e = L[g] / l; const nx = p[a - 3] + x * e, ny = p[a - 2] + y * e, nz = p[a - 1] + z * e;
        // dynamic follow the leader: hand a share of the correction back so chains do not gain energy
        if (it === 0) { q[a] += (nx - p[a]) * .55; q[a + 1] += (ny - p[a + 1]) * .55; q[a + 2] += (nz - p[a + 2]) * .55; } p[a] = nx; p[a + 1] = ny; p[a + 2] = nz;
        if (c.free) continue; for (const col of colliders) { const rad = this.rad[g] + (c.off ? c.off[i] : 0); if (col.hit(p, a, rad, c, i)) { this.fr[g] = .22; if (col === this.bed && c.f.bend) this.lain[g] = 1; if (col.vel) col.vel(p, a, this.sv); else this.sv[a] = this.sv[a + 1] = this.sv[a + 2] = 0; } }
      }
      if (c.f.bend) this.span(c, colliders);
    } }
    this.tie(.5);
    // last word for the lengths, so that a lock pressed against the body does not look like rubber
    for (const c of this.c) for (let i = 1; i < c.n; i++) { const g = c.o + i, a = g * 3; const x = p[a] - p[a - 3], y = p[a + 1] - p[a - 2], z = p[a + 2] - p[a - 1], l = Math.hypot(x, y, z) || 1e-6, lo = L[g] * .97, hi = L[g] * 1.03; if (l > hi || l < lo) { const e = (l > hi ? hi : lo) / l; p[a] = p[a - 3] + x * e; p[a + 1] = p[a - 2] + y * e; p[a + 2] = p[a - 1] + z * e; } }
  }
  /** a lock must not cut through an edge between two of its joints either: the middle of every segment is held out as well */
  span(c, colliders) {
    const { p, q } = this, m = this.mid ??= new Float64Array(3); for (let i = 2; i < c.n; i++) { const a = (c.o + i) * 3, b = a - 3; for (let k = 0; k < 3; k++) m[k] = (p[a + k] + p[b + k]) / 2; const x = m[0], y = m[1], z = m[2]; let on = false; for (const col of colliders) if (col.hit(m, 0, this.rad[c.o + i], c, i)) on = true; if (!on) continue; const d = [m[0] - x, m[1] - y, m[2] - z], f = i > 2 ? 1 : 0; for (let k = 0; k < 3; k++) { p[a + k] += d[k]; q[a + k] += d[k] * .8; p[b + k] += d[k] * f; q[b + k] += d[k] * .8 * f; } }
  }
  /** what is shown: the simulated line without its little corners, bends beyond the styled ones are rounded off */
  rounded(c, m) {
    const { p, view: s } = this, r = c.rest, o = c.o * 3, n = c.n, t = [0, 0, 0]; for (let j = o; j < o + n * 3; j++) s[j] = p[j]; if (n < 5) return s; const w = this.tmp ??= new Float64Array(256);
    for (let it = 0; it < 3; it++) { for (let i = 1; i + 1 < n; i++) { const j = i * 3; mulD(m, (r[j - 3] + r[j + 3]) / 2 - r[j], (r[j - 2] + r[j + 4]) / 2 - r[j + 1], (r[j - 1] + r[j + 5]) / 2 - r[j + 2], t); for (let k = 0; k < 3; k++) w[j + k] = ((s[o + j + k - 3] + s[o + j + k + 3]) / 2 - s[o + j + k] - t[k]) * .5; } for (let i = 1; i + 1 < n; i++) for (let k = 0; k < 3; k++) s[o + i * 3 + k] += w[i * 3 + k]; }
    if (c.f.bend && this.cols) for (let i = 2; i < n; i++) for (const col of this.cols) col.hit(s, o + i * 3, this.rad[c.o + i], c, i);
    return s;
  }
  /** write column-major 4x4 world matrices of the segment bones */
  matrices(M, cb) {
    const t = [0, 0, 0]; for (const c of this.c) { const m = M(c), r = c.rest, P = this.rounded(c, m); for (let i = 0; i + 1 < c.n; i++) {
      const a = (c.o + i) * 3; mulD(m, r[i * 3 + 3] - r[i * 3], r[i * 3 + 4] - r[i * 3 + 1], r[i * 3 + 5] - r[i * 3 + 2], t); const l0 = Math.hypot(t[0], t[1], t[2]) || 1, ax = t[0] / l0, ay = t[1] / l0, az = t[2] / l0; let bx = P[a + 3] - P[a], by = P[a + 4] - P[a + 1], bz = P[a + 5] - P[a + 2]; const l = Math.hypot(bx, by, bz) || 1; bx /= l; by /= l; bz /= l;
      cb(c, i, arc(ax, ay, az, bx, by, bz, m), P[a], P[a + 1], P[a + 2]); } }
  }
}
const R = new Float64Array(9);
/** shortest rotation a->b applied after the rotation part of m; result column-major 3x3 */
function arc(ax, ay, az, bx, by, bz, m) {
  const cx = ay * bz - az * by, cy = az * bx - ax * bz, cz = ax * by - ay * bx, d = clamp(ax * bx + ay * by + az * bz, -.9999, 1), k = 1 / (1 + d); const r00 = d + k * cx * cx, r01 = k * cx * cy - cz, r02 = k * cx * cz + cy, r10 = k * cx * cy + cz, r11 = d + k * cy * cy, r12 = k * cy * cz - cx, r20 = k * cx * cz - cy, r21 = k * cy * cz + cx, r22 = d + k * cz * cz;
  for (let c = 0; c < 3; c++) { const x = m[c * 4], y = m[c * 4 + 1], z = m[c * 4 + 2]; R[c * 3] = r00 * x + r01 * y + r02 * z; R[c * 3 + 1] = r10 * x + r11 * y + r12 * z; R[c * 3 + 2] = r20 * x + r21 * y + r22 * z; } return R;
}

export class Capsule { constructor(r, skip) { this.r = r; this.a = [0, 0, 0]; this.b = [0, 0, 0]; this.skip = skip; }
  hit(p, i, rad, c) { if (this.skip && this.skip(c)) return false; const { a, b } = this; const x = p[i] - a[0], y = p[i + 1] - a[1], z = p[i + 2] - a[2], dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2]; const t = clamp((x * dx + y * dy + z * dz) / (dx * dx + dy * dy + dz * dz + 1e-9), 0, 1), ex = x - dx * t, ey = y - dy * t, ez = z - dz * t, l = Math.hypot(ex, ey, ez), R_ = this.r + rad; if (l >= R_ || l < 1e-6) return false; const k = (R_ - l) / l; p[i] += ex * k; p[i + 1] += ey * k; p[i + 2] += ez * k; return true; } }
/** ellipsoid riding on a rigid matrix */
export class Ellipsoid { constructor(m, c, r) { this.m = m; this.c = c; this.r = r; this.t = [0, 0, 0]; }
  hit(p, i, rad) { const t = this.t, m = this.m.elements || this.m; invP(m, p[i], p[i + 1], p[i + 2], t); const { c, r } = this; const x = t[0] - c[0], y = t[1] - c[1], z = t[2] - c[2], q = Math.hypot(x / (r[0] + rad), y / (r[1] + rad), z / (r[2] + rad)); if (q >= 1 || q < 1e-6) return false; const k = 1 / q; mulP(m, c[0] + x * k, c[1] + y * k, c[2] + z * k, t); p[i] = t[0]; p[i + 1] = t[1]; p[i + 2] = t[2]; return true; } }
export class Torso { constructor(m, grids) { this.m = m; this.g = grids; this.on = 0; this.t = [0, 0, 0]; this.u = [0, 0, 0]; this.prev = null; }
  /** how far the surface under the contact has moved in this step */
  vel(p, i, out) { if (!this.prev) { out[i] = out[i + 1] = out[i + 2] = 0; return; } mulP(this.prev, this.t[0], this.t[1], this.t[2], this.u); out[i] = p[i] - this.u[0]; out[i + 1] = p[i + 1] - this.u[1]; out[i + 2] = p[i + 2] - this.u[2]; }
  hit(p, i, rad) { const g = this.g[this.on], t = this.t, m = this.m.elements; invP(m, p[i], p[i + 1], p[i + 2], t); let d = g.sample(t[0], t[1], t[2]) - rad; if (d >= 0) return false; for (let k = 0; k < 2 && d < 0; k++) { const s = Math.min(-d, .02); t[0] += g.g[0] * s; t[1] += g.g[1] * s; t[2] += g.g[2] * s; d = g.sample(t[0], t[1], t[2]) - rad; } mulP(m, t[0], t[1], t[2], this.u); p[i] = this.u[0]; p[i + 1] = this.u[1]; p[i + 2] = this.u[2]; return true; } }

/** keeps the long back hair behind the shoulders: a soft wall in chest space, x / y / z in metres from the joint */
export class Behind { constructor(m, z = -.035, top = .02) { this.m = m; this.z = z; this.top = top; this.t = [0, 0, 0]; }
  hit(p, i, rad, c, n) { if (c.fam !== 'back' || n < 2) return false; const t = this.t, m = this.m.elements; invP(m, p[i], p[i + 1], p[i + 2], t); if (t[1] > this.top + .05 || t[2] < this.z) return false; const k = clamp((this.top + .05 - t[1]) / .05, 0, 1) * .35; t[2] += (this.z - t[2]) * k; mulP(m, t[0], t[1], t[2], t); p[i] = t[0]; p[i + 1] = t[1]; p[i + 2] = t[2]; return false; } }

/** a heavy, soft volume on the chest wall. Its middle hangs on a damped spring; the lower end hangs on the middle with a slower one, so a push runs through it from top to bottom and swings out again.
 *  All in world space, so every move of the body is felt; when she leans over, the volume sinks towards the ground instead of keeping its standing shape. Offsets come back in bone space (metres) */
export class Heavy {
  constructor(mid, end, o = {}) { this.p = [mid, end]; this.f = [(o.f0 || 3.2) * 6.2832, (o.f1 || 3.3) * 6.2832]; this.z = [o.z0 || .18, o.z1 || .16]; this.lim = [o.l0 || .018, o.l1 || .012]; this.sink = o.sink || .012; this.side = mid[0] > 0 ? 1 : -1;
    this.x = null; this.v = [[0, 0, 0], [0, 0, 0]]; this.last = [[0, 0, 0], [0, 0, 0]]; this.o = [[0, 0, 0], [0, 0, 0]]; this.t = [0, 0, 0]; }
  reset() { this.x = null; }
  update(m, dt, k = 1) {
    const { t, p, v, last, o } = this; let first = false; if (!this.x) { this.x = [[0, 0, 0], [0, 0, 0]]; first = true; }
    const sag = [m[4] * this.sink, (m[5] - 1) * this.sink, m[6] * this.sink], n = Math.max(1, Math.ceil(dt / .004)), h = dt / n; let carry = [0, 0, 0];
    for (let b = 0; b < 2; b++) {
      mulP(m, p[b][0], p[b][1], p[b][2], t); const x = this.x[b], w = this.f[b], z = this.z[b], goal = [0, 1, 2].map(a => t[a] + (b ? carry[a] + sag[a] * .5 : sag[a]));
      if (first) { for (let a = 0; a < 3; a++) { x[a] = goal[a]; v[b][a] = 0; last[b][a] = goal[a]; } }
      const jump = Math.hypot(goal[0] - last[b][0], goal[1] - last[b][1], goal[2] - last[b][2]) > .25; if (jump) for (let a = 0; a < 3; a++) { x[a] += goal[a] - last[b][a]; last[b][a] = goal[a]; }   // a new motion starts somewhere else: no whip
      for (let s = 0; s < n; s++) for (let a = 0; a < 3; a++) { const g = last[b][a] + (goal[a] - last[b][a]) * (s + 1) / n, gv = dt > 1e-6 ? (goal[a] - last[b][a]) / dt : 0; v[b][a] += (-w * w * (x[a] - g) - 2 * z * w * (v[b][a] - gv * .55)) * h; x[a] += v[b][a] * h; }
      const d = [x[0] - goal[0] + sag[0] * (b ? .5 : 1), x[1] - goal[1] + sag[1] * (b ? .5 : 1), x[2] - goal[2] + sag[2] * (b ? .5 : 1)], l = Math.hypot(...d), lim = this.lim[b], c = l > 1e-7 ? lim * Math.tanh(l * k / lim) / l : 0; if (l > lim * 2.5) for (let a = 0; a < 3; a++) { x[a] -= d[a] * (1 - lim * 2.5 / l); v[b][a] *= .7; }
      carry = d.map(q => q * c); last[b] = goal; const [X, Y, Z] = carry, e = o[b]; e[0] = m[0] * X + m[1] * Y + m[2] * Z; e[1] = m[4] * X + m[5] * Y + m[6] * Z; e[2] = m[8] * X + m[9] * Y + m[10] * Z;
    }
    for (const q of o) { if (q[1] > 0) q[1] *= .75; q[0] *= .7; }   // the skin below holds it back on the way up, the ribs to the sides
    const e = o[0]; for (const q of o) { const inw = -q[0] * this.side; if (inw > 0) q[0] = -this.side * .006 * Math.tanh(inw / .006); } if (e[2] < 0) e[2] = -.012 * Math.tanh(-e[2] / .012);   // the other side and the ribs are in the way
    return o;
  }
}
