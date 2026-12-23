// Reused-photo check: finds a pet photo that was cropped, mirrored, recoloured or captioned and posted again.
// Classic computer vision, no neural network and no download: corners at several sizes, a 256-bit description of
// each, then a check that enough of them moved together (same shift, turn and zoom). Runs on the visitor's device.
const Photo = (() => {
  const SIDE = 320, CUT = 14, MAXK = 420, LEVELS = 6, STEP = 1.3, R = 15;
  let seed = 9; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, gauss = () => Math.sqrt(-2 * Math.log(rnd() + 1e-9)) * Math.cos(6.2831853 * rnd());
  const pt = () => Math.max(-13, Math.min(13, gauss() * 6)), PAIRS = Array.from({ length: 256 }, () => [pt(), pt(), pt(), pt()]);
  const RING = [[0, -3], [1, -3], [2, -2], [3, -1], [3, 0], [3, 1], [2, 2], [1, 3], [0, 3], [-1, 3], [-2, 2], [-3, 1], [-3, 0], [-3, -1], [-2, -2], [-1, -3]];
  function resize(g, w, h, nw, nh) { const o = new Float32Array(nw * nh), sx = w / nw, sy = h / nh;
    for (let y = 0; y < nh; y++) { const fy = Math.min(h - 1, Math.max(0, (y + .5) * sy - .5)), y0 = fy | 0, y1 = Math.min(h - 1, y0 + 1), b = fy - y0;
      for (let x = 0; x < nw; x++) { const fx = Math.min(w - 1, Math.max(0, (x + .5) * sx - .5)), x0 = fx | 0, x1 = Math.min(w - 1, x0 + 1), a = fx - x0;
        o[y * nw + x] = (g[y0 * w + x0] * (1 - a) + g[y0 * w + x1] * a) * (1 - b) + (g[y1 * w + x0] * (1 - a) + g[y1 * w + x1] * a) * b; } } return o; }
  function blur(g, w, h) { let a = g; const k = [.0625, .25, .375, .25, .0625]; // two binomial passes
    for (let n = 0; n < 2; n++) { const t = new Float32Array(w * h), o = new Float32Array(w * h);
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let s = 0; for (let d = -2; d < 3; d++) s += k[d + 2] * a[y * w + Math.min(w - 1, Math.max(0, x + d))]; t[y * w + x] = s; }
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let s = 0; for (let d = -2; d < 3; d++) s += k[d + 2] * t[Math.min(h - 1, Math.max(0, y + d)) * w + x]; o[y * w + x] = s; } a = o; } return a; }
  function corners(g, w, h, keep) { const sc = new Float32Array(w * h), T = 8, B = R + 3, c = [];
    for (let y = B; y < h - B; y++) for (let x = B; x < w - B; x++) { const i = y * w + x, v = g[i]; let up = 0, dn = 0, mu = 0, md = 0;
      for (let k = 0; k < 24; k++) { const r = RING[k & 15], d = g[i + r[1] * w + r[0]] - v; if (d > T) { up++; dn = 0; if (up > mu) mu = up; } else if (d < -T) { dn++; up = 0; if (dn > md) md = dn; } else up = dn = 0; }
      if (mu < 9 && md < 9) continue; let xx = 0, yy = 0, xy = 0;
      for (let q = -3; q < 4; q++) for (let p = -3; p < 4; p++) { const j = i + q * w + p, a = g[j + 1] - g[j - 1], b = g[j + w] - g[j - w]; xx += a * a; yy += b * b; xy += a * b; }
      sc[i] = Math.max(0, xx * yy - xy * xy - .04 * (xx + yy) ** 2); }
    const cell = new Map(); for (let y = B; y < h - B; y++) for (let x = B; x < w - B; x++) { const i = y * w + x, v = sc[i]; if (!v) continue;
      if (v < sc[i - 1] || v < sc[i + 1] || v < sc[i - w] || v < sc[i + w] || v < sc[i - w - 1] || v < sc[i - w + 1] || v < sc[i + w - 1] || v < sc[i + w + 1]) continue;
      const k = ((y * 6 / h) | 0) * 6 + ((x * 6 / w) | 0); if (!cell.has(k)) cell.set(k, []); cell.get(k).push([v, x, y]); }
    const per = Math.ceil(keep / 18); for (const a of cell.values()) c.push(...a.sort((p, q) => q[0] - p[0]).slice(0, per)); return c.sort((p, q) => q[0] - p[0]).slice(0, keep); }
  // gray: Uint8/Float32 values 0-255. Returns a compact fingerprint; the photo cannot be rebuilt from it at normal quality.
  function describe(gray, w, h) { const X = [], Y = [], S = [], A = [], D = []; const s0 = SIDE / Math.max(w, h); let gw = Math.max(1, Math.round(w * s0)), gh = Math.max(1, Math.round(h * s0)), g = resize(gray, w, h, gw, gh);
    const W0 = gw; let share = MAXK * (1 - 1 / STEP) / (1 - STEP ** -LEVELS);
    for (let l = 0; l < LEVELS && Math.min(gw, gh) > 2 * R + 12; l++) { const b = blur(g, gw, gh), z = W0 / gw;
      for (const [, x, y] of corners(g, gw, gh, Math.round(share))) { let mx = 0, my = 0; for (let q = -R; q <= R; q++) for (let p = -R; p <= R; p++) if (p * p + q * q <= R * R) { const v = g[(y + q) * gw + x + p]; mx += p * v; my += q * v; }
        const t = Math.atan2(my, mx), c = Math.cos(t), s = Math.sin(t), at = (p, q) => b[Math.min(gh - 1, Math.max(0, Math.round(y + s * p + c * q))) * gw + Math.min(gw - 1, Math.max(0, Math.round(x + c * p - s * q)))];
        const d = new Int32Array(8); for (let k = 0; k < 256; k++) { const P = PAIRS[k]; if (at(P[0], P[1]) < at(P[2], P[3])) d[k >> 5] |= 1 << (k & 31); }
        X.push(x * z); Y.push(y * z); S.push(z); A.push(t); D.push(d); }
      const nw = Math.round(gw / STEP), nh = Math.round(gh / STEP); g = resize(blur(g, gw, gh), gw, gh, nw, nh); gw = nw; gh = nh; share /= STEP; }
    const d = new Int32Array(D.length * 8); D.forEach((v, i) => d.set(v, i * 8)); return { x: X, y: Y, s: S, a: A, d }; }
  const pop = v => { v -= v >>> 1 & 0x55555555; v = (v & 0x33333333) + (v >>> 2 & 0x33333333); return Math.imul(v + (v >>> 4) & 0x0f0f0f0f, 0x01010101) >>> 24; };
  function compare(q, r) { const m = [], n = r.x.length; for (let i = 0; i < q.x.length; i++) { let b1 = 999, b2 = 999, bj = -1; const o = i * 8;
      for (let j = 0; j < n; j++) { const e = j * 8; let c = pop(q.d[o] ^ r.d[e]) + pop(q.d[o + 1] ^ r.d[e + 1]) + pop(q.d[o + 2] ^ r.d[e + 2]); if (c >= b2) continue;
        c += pop(q.d[o + 3] ^ r.d[e + 3]) + pop(q.d[o + 4] ^ r.d[e + 4]) + pop(q.d[o + 5] ^ r.d[e + 5]) + pop(q.d[o + 6] ^ r.d[e + 6]) + pop(q.d[o + 7] ^ r.d[e + 7]);
        if (c < b1) { b2 = b1; b1 = c; bj = j; } else if (c < b2) b2 = c; }
      if (b1 < 72 && b1 < .85 * b2) m.push([i, bj]); }
    let best = 0; for (const [i, j] of m) { const z = r.s[j] / q.s[i], t = r.a[j] - q.a[i], c = z * Math.cos(t), s = z * Math.sin(t); const seen = new Set();
      for (const [k, l] of m) { const dx = q.x[k] - q.x[i], dy = q.y[k] - q.y[i], ex = r.x[l] - r.x[j] - (c * dx - s * dy), ey = r.y[l] - r.y[j] - (s * dx + c * dy); const tol = 6 + .12 * z * Math.hypot(dx, dy);
        let da = Math.abs(r.a[l] - q.a[k] - t) % 6.2831853; if (da > 3.14159265) da = 6.2831853 - da; if (ex * ex + ey * ey < tol * tol && da < .5) seen.add(l); }
      if (seen.size > best) best = seen.size; } return best; }
  const flip = (g, w, h) => { const o = new Float32Array(w * h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) o[y * w + x] = g[y * w + w - 1 - x]; return o; };
  // Best score against every enrolled fingerprint, trying the photo both ways round.
  function search(gray, w, h, index) { const a = describe(gray, w, h), b = describe(flip(gray, w, h), w, h); let score = 0, at = -1; index.forEach((r, i) => { const v = Math.max(compare(a, r), compare(b, r)); if (v > score) { score = v; at = i; } }); return { score, at, print: a, reused: score >= CUT }; }
  return { SIDE, CUT, describe, compare, search };
})();
if (typeof module !== 'undefined') module.exports = Photo;
