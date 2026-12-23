// Quick check on generated images, so no photo needs to be stored here.
const P = require('../app/photo.js'), a = require('assert'); let s = 5; const R = () => (s = (s * 16807) % 2147483647) / 2147483647;
const make = () => { const w = 400, h = 300, g = new Uint8Array(w * h).fill(120); for (let n = 0; n < 160; n++) { const x0 = R() * w | 0, y0 = R() * h | 0, a = 6 + R() * 40 | 0, b = 6 + R() * 40 | 0, v = R() * 255; for (let y = y0; y < Math.min(h, y0 + b); y++) for (let x = x0; x < Math.min(w, x0 + a); x++) g[y * w + x] = v; } return [g, w, h]; };
const cropMirror = ([g, w, h]) => { const W = 280, H = 210, o = new Uint8Array(W * H); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) o[y * W + x] = Math.min(255, g[(y + 40) * w + 60 + W - 1 - x] * .8 + 20); return [o, W, H]; };
const A = make(), B = make(), C = make(), idx = [P.describe(...A), P.describe(...B)];
const r = P.search(...cropMirror(B), idx); a(r.reused && r.at === 1); a(!P.search(...C, idx).reused); a(!P.search(new Uint8Array(100).fill(9), 10, 10, idx).reused); a(!P.search(...A, []).reused);
console.log('PASS photo check: cropped mirror copy found with score', r.score);
