const E = require('../app/engine.js'), m = require('../app/model.json'), c = require('./parity.json'), a = require('assert');
let worst = 0; c.x.forEach((x, i) => worst = Math.max(worst, Math.abs(E.score(m, x) - c.p[i]))); a(worst < 1e-4, 'parity ' + worst);
let s = 5; const R = () => (s = (s * 16807) % 2147483647) / 2147483647; let k = 0, q = 0;
for (let t = 0; t < 400; t++) {
  const pets = Array.from({ length: 9 }, () => { const bill = 60 + Math.floor(R() * 500); return { bill, raised: Math.floor(R() * bill * .6), risk: .05 + R() * .6 }; }), pool = Math.floor(R() * 900);
  const o = E.allocate(pets, pool), v = z => z.reduce((n, g, i) => n + (g > 0 && g >= Math.ceil((pets[i].bill - pets[i].raised) / 2) ? pets[i].risk : 0), 0);
  a(o.reduce((x, y) => x + y, 0) <= pool); let bf = 0;
  for (let b = 0; b < 512; b++) { let w = 0, u = 0; pets.forEach((p, i) => { if (b >> i & 1) { w += Math.ceil((p.bill - p.raised) / 2); u += p.risk; } }); if (w <= pool) bf = Math.max(bf, u); }
  a(Math.abs(v(o) - bf) < 1e-9, 'not optimal'); k += v(o); q += v(E.equalSplit(pets, pool));
}
a.equal(E.gift({ bill: 100, raised: 0, match: 50 }, 0), null); a.equal(E.gift({ bill: 100, raised: 100, match: 0 }, 5), null);
a.deepEqual(E.gift({ bill: 100, raised: 0, match: 50 }, 50), { own: 50, match: 50, raised: 100, left: 0 });
a.deepEqual(E.gift({ bill: 101, raised: 0, match: 51 }, 500), { own: 101, match: 0, raised: 101, left: 51 });
if (m.text) { m.text.idx = Object.fromEntries(m.text.words.map((w, i) => [w[0], i])); m.demos.forEach(q => a(Math.abs(E.textFeatures(q.d, m.text).text - q.text) < 1e-3, 'text parity')); a(m.text.words.length <= 2500); console.log('PASS text model matches Python on', m.demos.length, 'texts'); }
// guards
const L = E.LIMITS, b = o => ({ need: 'Cat sterilisation', bill: 200, raised: 0, invoice: 'A-1', clinic: 'Demo Clinic A', rescuer: 'r', ...o }), x1 = b({});
a.deepEqual(E.billFlags(x1, [x1]), []);
a.deepEqual(E.billFlags(b({ invoice: ' a 1 ', rescuer: 'z' }), [x1]), ['invoice already used']);
a.equal(E.billFlags(b({ invoice: '', bill: 9000 }), []).length, 2); a.deepEqual(E.billFlags(b({ invoice: 'q' }), [x1, x1, x1]), ['too many open bills']);
a.deepEqual(E.billFlags(b({ clinic: 'Fake Vet', invoice: 'n' }), []), ['clinic not confirmed yet']); a.equal(E.billFlags(b({ invoice: 'n', photoReused: 'Kopi' }), []).length, 1);
const f = E.forecast({ users: 1000, rate: 1, gift: 20, pool: 150, feeFixed: 0, feePct: 1.5, server: 40 }); a.equal(f.donor, 200); a.equal(f.match, 150); a(Math.abs(f.net - 307) < 1e-9);
a.deepEqual(E.allocate([{ bill: 100, raised: 0, risk: .9, held: true }, { bill: 100, raised: 0, risk: .1 }], 500), [0, 50]);
a.deepEqual(E.gift({ bill: 900, raised: 0, match: 450 }, 450, 200), { own: 450, match: 200, raised: 650, left: 250 });
for (let gap = 1; gap < 300; gap++) for (const cap of [0, 7, 200]) { const p = { bill: gap, raised: 0, match: Math.ceil(gap / 2) }, f = E.finishAmount(p, cap); a.equal(E.gift(p, f, cap).raised, gap); if (f > 1) a(E.gift(p, f - 1, cap).raised < gap); }
// one account trying to drain a RM 5,000 pool in a day, one gift every 2 seconds
let log = [], drained = 0; for (let t = 0; t < 864e5; t += 2000) { const u = E.guard(log.slice(-400), t); if (!u.ok) continue; const r = E.gift({ bill: 5000, raised: 0, match: 2500 }, 100, u.cap); log.push({ t, match: r.match }); drained += r.match; if (!u.cap && log.length > 50) break; }
a.equal(drained, L.donorMatchPerDay);
console.log('PASS guards: one account can draw at most RM', drained, 'of match a day');
console.log('PASS parity max diff', worst.toExponential(1), '| allocator optimal in 400/400 random cases | urgency-weighted bills fully matchable, synthetic: allocator', k.toFixed(0), 'vs equal split', q.toFixed(0));
