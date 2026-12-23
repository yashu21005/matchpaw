// Synthetic stress test: which way of using a match pool finishes the most urgent bills when donors are unpredictable?
// Donors arrive one at a time and give RM 5 to 50. A visible match makes a gift 1.23x as likely (2.20% / 1.79%,
// Karlan & List 2007). `steer` is the share of visitors who pick from the top 3 cards; the rest pick any open bill.
// Every policy sees the same visitors and gets the same steering. All numbers are invented scenarios, not forecasts.
const E = require('../app/engine.js'); let s = 11; const R = () => (s = (s * 16807) % 2147483647) / 2147483647;
const POL = ['no match', 'equal split', 'first come, oldest on top', 'first come, urgent on top', 'MatchPaw without the model', 'MatchPaw'];
function run(k, pets, pool, order, base, steer) {
  const p = pets.map(x => ({ ...x, match: 0, risk: k === 4 ? .4 : x.risk, truth: x.risk })), fc = k === 2 || k === 3; let left = k ? pool : 0, used = 0;
  const plan = () => { if (k < 4) return; E.allocate(p, left).forEach((a, i) => p[i].match = a); }; plan();
  if (k === 1) E.equalSplit(p, pool).forEach((a, i) => p[i].match = a);
  for (const u of order) { const open = p.filter(x => x.raised < x.bill); if (!open.length) break; let set = open;
    if (u[3] < steer) { set = [...open]; if (k >= 3) set.sort(E.order); set = set.slice(0, 3); }
    const x = set[Math.floor(u[0] * set.length)], m = fc ? left : x.match;
    if (u[1] > base * (m > 0 ? 2.20 / 1.79 : 1)) continue;
    const g = E.gift({ ...x, match: m }, [5, 10, 20, 50][Math.floor(u[2] * 4)]); x.raised = g.raised; if (!fc) x.match = g.left; left -= g.match; used += g.match; if (x.raised >= x.bill) plan(); }
  const d = p.filter(x => x.raised >= x.bill); return [d.length, d.reduce((a, x) => a + x.truth, 0), used]; }
const N = 200;
for (const steer of [0, .5]) for (const visits of [2000, 6000, 14000]) { const T = POL.map(() => [0, 0, 0]), diff = [];
  for (let n = 0; n < N; n++) { const pets = Array.from({ length: 20 }, () => ({ bill: 80 + Math.floor(R() * R() * 900), raised: 0, risk: .05 + .7 * R() })), order = Array.from({ length: visits }, () => [R(), R(), R(), R()]);
    const r = POL.map((_, k) => run(k, pets, 1000, order, .01, steer)); r.forEach((x, i) => x.forEach((v, j) => T[i][j] += v / N)); diff.push([r[5][1] - r[2][1], r[5][1] - r[3][1], r[5][1] - r[4][1]]); }
  console.log(`\n${steer * 100}% steered, ${visits} visits`); POL.forEach((q, i) => console.log(' ', q.padEnd(27), 'finished', T[i][0].toFixed(2).padStart(5), ' urgency', T[i][1].toFixed(2), ' match used RM', T[i][2].toFixed(0)));
  ['first come, oldest on top', 'first come, urgent on top', 'itself without the model'].forEach((q, j) => { const v = diff.map(d => d[j]), m = v.reduce((a, b) => a + b) / N, e = 1.96 * Math.sqrt(v.reduce((a, b) => a + (b - m) ** 2, 0) / (N - 1) / N);
    console.log(`  MatchPaw minus ${q}: ${m.toFixed(2)} (95% interval ${(m - e).toFixed(2)} to ${(m + e).toFixed(2)})`); }); }
