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
console.log('PASS parity max diff', worst.toExponential(1), '| allocator optimal in 400/400 random cases | urgency-weighted bills fully matchable, synthetic: allocator', k.toFixed(0), 'vs equal split', q.toFixed(0));
