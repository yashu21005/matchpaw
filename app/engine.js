// Pure logic shared by the page and the tests.
const Engine = {
  score(model, x) { let s = 0; for (let n of model.trees) { while (Array.isArray(n)) n = x[n[0]] <= n[1] ? n[2] : n[3]; s += n; } return 1 / (1 + Math.exp(-s)); },
  // Exact 0/1 knapsack in whole ringgit: completes the bills with the greatest total urgency.
  // Matching is 1:1, so finishing a bill costs the pool half of what is left.
  allocate(pets, pool) {
    pool = Math.max(0, Math.floor(pool)); const cost = pets.map(p => Math.ceil((p.bill - p.raised) / 2));
    let best = new Float64Array(pool + 1); const take = [];
    pets.forEach((p, i) => { const nx = best.slice(), t = new Uint8Array(pool + 1);
      if (cost[i] > 0) for (let c = cost[i]; c <= pool; c++) { const v = best[c - cost[i]] + p.risk; if (v > nx[c] + 1e-12) { nx[c] = v; t[c] = 1; } }
      best = nx; take.push(t); });
    const out = new Array(pets.length).fill(0);
    for (let i = pets.length - 1, c = pool; i >= 0; i--) if (take[i][c]) { out[i] = cost[i]; c -= cost[i]; }
    return out; },
  equalSplit(pets, pool) { const s = Math.floor(pool / pets.length); return pets.map(p => Math.min(s, Math.ceil((p.bill - p.raised) / 2))); },
  // A gift is matched 1:1 until the pet's reserved match or its bill runs out.
  gift(p, amt) { const gap = p.bill - p.raised; if (!Number.isInteger(amt) || amt < 1 || gap <= 0) return null;
    const own = Math.min(amt, gap), match = Math.min(own, p.match, gap - own);
    return { own, match, raised: p.raised + own + match, left: p.match - match }; }
};
if (typeof module !== 'undefined') module.exports = Engine;
