// Pure logic shared by the page and the tests.
// Price ranges in RM, [low, high]. Indicative only, from public price guides (see docs/costs.md); a partner clinic must confirm them.
const PRICES = { "Cat sterilisation": [80, 800], "Dog sterilisation": [150, 1500], "Vaccination (one dose)": [40, 100], "Deworming": [20, 150], "Skin treatment": [60, 500], "Dental work": [150, 900], "Surgery": [300, 5000] };
const CLINICS = ["Demo Clinic A", "Demo Clinic B"];
const LIMITS = { donorMatchPerDay: 200, giftsPerMinute: 5, openBillsPerRescuer: 3 };
const norm = s => String(s || '').toUpperCase().replace(/[^A-Z0-9]/g, '');
const Engine = {
  PRICES, LIMITS, CLINICS,
  // Reasons a bill must be checked by a person before sponsor money is reserved.
  billFlags(b, all) { const r = PRICES[b.need], f = [], inv = norm(b.invoice);
    if (!inv) f.push('no invoice number');
    else if (all.some(o => o !== b && norm(o.invoice) === inv && norm(o.clinic) === norm(b.clinic))) f.push('invoice already used');
    if (!r) f.push('unknown treatment'); else if (b.bill < r[0] || b.bill > r[1]) f.push(`price outside RM ${r[0]} to ${r[1]}`);
    if (!CLINICS.includes(b.clinic)) f.push('clinic not confirmed yet');
    if (b.photoReused) f.push(`photo looks the same as ${b.photoReused}'s`);
    if (b.rescuer && all.filter(o => o !== b && o.rescuer === b.rescuer && o.raised < o.bill).length >= LIMITS.openBillsPerRescuer) f.push('too many open bills');
    return f; },
  // log: [{t: ms, match}] for one donor. Returns whether a gift is allowed and how much can be matched.
  guard(log, now) { const day = log.filter(g => now - g.t < 864e5), min = log.filter(g => now - g.t < 6e4);
    return { ok: min.length < LIMITS.giftsPerMinute, cap: Math.max(0, LIMITS.donorMatchPerDay - day.reduce((s, g) => s + g.match, 0)) }; },
  // Funds per month under adjustable assumptions. Fees apply to donor gifts; the sponsor pays the pool by one transfer.
  forecast(o) { const gifts = o.users * o.rate / 100, donor = gifts * o.gift, match = Math.min(donor, o.pool), fees = gifts * o.feeFixed + donor * o.feePct / 100, cost = fees + o.server;
    return { gifts, donor, match, fees, cost, net: donor + match - cost }; },
  finishAmount(p, cap) { const gap = p.bill - p.raised; return Math.max(gap - Math.min(p.match, cap), Math.ceil(gap / 2)); },
  score(model, x) { let s = 0; for (let n of model.trees) { while (Array.isArray(n)) n = x[n[0]] <= n[1] ? n[2] : n[3]; s += n; } return 1 / (1 + Math.exp(-s)); },
  // Exact 0/1 knapsack in whole ringgit: completes the bills with the greatest total urgency.
  // Matching is 1:1, so finishing a bill costs the pool half of what is left.
  allocate(pets, pool) {
    pool = Math.max(0, Math.floor(pool)); const cost = pets.map(p => p.held ? 0 : Math.ceil((p.bill - p.raised) / 2));
    let best = new Float64Array(pool + 1); const take = [];
    pets.forEach((p, i) => { const nx = best.slice(), t = new Uint8Array(pool + 1);
      if (cost[i] > 0) for (let c = cost[i]; c <= pool; c++) { const v = best[c - cost[i]] + p.risk; if (v > nx[c] + 1e-12) { nx[c] = v; t[c] = 1; } }
      best = nx; take.push(t); });
    const out = new Array(pets.length).fill(0);
    for (let i = pets.length - 1, c = pool; i >= 0; i--) if (take[i][c]) { out[i] = cost[i]; c -= cost[i]; }
    return out; },
  // Card order: open bills first, then matched, then most urgency per ringgit still needed.
  order(a, b) { const v = p => p.risk / Math.max(1, p.bill - p.raised);
    return (a.raised >= a.bill) - (b.raised >= b.bill) || !!a.held - !!b.held || (b.match > 0) - (a.match > 0) || v(b) - v(a); },
  // Description text -> the features the notebook builds, kept identical to Python.
  textFeatures(t, m) { const c = [...t], n = {}; (t.toLowerCase().match(/[a-z]{2,}/g) || []).forEach(w => { if (Object.hasOwn(m.idx, w)) n[w] = (n[w] || 0) + 1; });
    let z = 0, dot = 0; for (const w in n) { const [idf, coef] = m.words[m.idx[w]].slice(1), v = (1 + Math.log(n[w])) * idf; z += v * v; dot += v * coef; }
    return { text: m.intercept + (z ? dot / Math.sqrt(z) : 0), desc: Math.min(c.length, 1500), words: t.trim() ? t.trim().split(/\s+/).length : 0,
      excl: Math.min((t.match(/!/g) || []).length, 20), digits: Math.min((t.match(/[0-9]/g) || []).length, 60), caps: (t.match(/[A-Z]/g) || []).length / (c.length + 1), lines: (t.match(/\n/g) || []).length }; },
  equalSplit(pets, pool) { const s = Math.floor(pool / pets.length); return pets.map(p => Math.min(s, Math.ceil((p.bill - p.raised) / 2))); },
  // A gift is matched 1:1 until the pet's reserved match or its bill runs out.
  gift(p, amt, cap = Infinity) { const gap = p.bill - p.raised; if (!Number.isInteger(amt) || amt < 1 || gap <= 0) return null;
    const own = Math.min(amt, gap), match = Math.min(own, p.match, gap - own, cap);
    return { own, match, raised: p.raised + own + match, left: p.match - match }; }
};
if (typeof module !== 'undefined') module.exports = Engine;
