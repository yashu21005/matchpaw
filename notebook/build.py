r"""Build notebook/matchpaw.ipynb from the cells below. Usage: python notebook/build.py"""
import json, os
C = []
md = lambda s: C.append(("markdown", s.strip())); py = lambda s: C.append(("code", s.strip()))
md("""# MatchPaw: which vet bills should a sponsor's match pool finish?
A local business funds a pool. Each donor gift to a pet's vet bill is doubled from it. This notebook builds the two pieces of evidence behind the app:
1. **Who waits longest?** A model of the chance that a listing is not adopted within 100 days, checked on rescuers it has never seen.
2. **What should the match offer be?** A re-analysis of a real randomised experiment with 50,083 past donors.

Add the hackathon data as input and turn Internet on (for the experiment's public CC0 file).""")
py(r"""
import warnings; warnings.filterwarnings("ignore")
import glob, json, os, numpy as np, pandas as pd, lightgbm as lgb
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from sklearn.model_selection import GroupKFold, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
IN, OUT = os.environ.get("PF_INPUT", "/kaggle/input"), os.environ.get("PF_OUT", "/kaggle/working")
need = {"RescuerID", "AdoptionSpeed", "PhotoAmt", "Description"}
hits = [f for f in glob.glob(IN + "/**/train.csv", recursive=True) if need <= set(pd.read_csv(f, nrows=0).columns)]
assert hits, "Adoption Prediction train.csv not found: add the hackathon data as an input"
raw = pd.read_csv(hits[0])
d = raw[raw.Quantity == 1].reset_index(drop=True)   # group listings have no single outcome per pet
print(f"{len(raw):,} listings, {len(d):,} for a single pet, {d.RescuerID.nunique():,} rescuers")
""")
md("""## 1. Who waits longest?
Features are only what a rescuer can type into the app. The same rescuer often lists many pets, so a random split lets a model recognise the rescuer's habits. We report both splits and trust the grouped one.""")
py(r"""
yn = {1: 2, 2: 0, 3: 1}   # source codes: 1 yes, 2 no, 3 not sure -> app codes: 2 yes, 0 no, 1 not sure
D = d.Description.fillna("").str.replace("\r\n", "\n", regex=False)
base = pd.DataFrame({
    "dog": (d.Type == 1).astype(int), "age": d.Age.clip(0, 120),
    "mixed": d.Breed1.isin([307, 264, 265, 266]).astype(int), "male": (d.Gender == 1).astype(int),
    "size": (d.MaturitySize - 1).clip(0, 3), "fur": (d.FurLength - 1).clip(0, 2),
    "vacc": d.Vaccinated.map(yn), "ster": d.Sterilized.map(yn), "ill": (d.Health != 1).astype(int),
    "fee": d.Fee.clip(0, 500), "photos": d.PhotoAmt.clip(0, 15), "desc": D.str.len().clip(0, 1500)}).astype(float)
extra = pd.DataFrame({"deworm": d.Dewormed.map(yn), "words": D.str.split().str.len(), "excl": D.str.count("!").clip(0, 20),
    "digits": D.str.count("[0-9]").clip(0, 60), "caps": D.str.count("[A-Z]") / (D.str.len() + 1), "lines": D.str.count("\n")}).astype(float)
for i, n in enumerate(["black", "brown", "golden", "yellow", "cream", "gray", "white"], 1): extra["col_" + n] = (d.Color1 == i) * 1.0
rich = pd.concat([base, extra], axis=1)
y, g = (d.AdoptionSpeed == 4).astype(int), d.RescuerID
P = dict(objective="binary", learning_rate=.04, num_leaves=12, min_child_samples=60, feature_fraction=.8,
         bagging_fraction=.8, bagging_freq=1, lambda_l2=5, verbose=-1, seed=7)
P2 = {**P, "learning_rate": .03, "num_leaves": 16, "feature_fraction": .4}
MINR = int(os.environ.get("PF_MINR", 10))
def text_model(i):
    '''Word model. A word is kept only if at least MINR different rescuers use it: this blocks learning one
    rescuer's name or habits, and keeps personal details out of the exported file.'''
    low = D.iloc[i].str.lower(); v = TfidfVectorizer(token_pattern=r"[a-z]{2,}", binary=True).fit(low)
    pr = low.groupby(g.iloc[i].values).agg(" ".join)
    n = np.asarray((v.transform(pr) > 0).sum(0)).ravel(); names = v.get_feature_names_out()
    top = np.argsort(-n, kind="stable")[:2500]; vocab = sorted(names[j] for j in top if n[j] >= MINR)
    v = TfidfVectorizer(token_pattern=r"[a-z]{2,}", vocabulary=vocab, sublinear_tf=True); A = v.fit_transform(low)
    return v, LogisticRegression(C=.6, max_iter=500).fit(A, y.iloc[i])
def text_score(m, i): return m[1].decision_function(m[0].transform(D.iloc[i].str.lower()))
def stacked(tr):
    '''Text scores for training rows come from models that never saw that rescuer.'''
    s = np.zeros(len(tr))
    for a, b in GroupKFold(4).split(tr, groups=g.iloc[tr]): s[b] = text_score(text_model(tr[a]), tr[b])
    return s
def fit(name, tr, te=None):
    if name == "logistic baseline":
        return make_pipeline(StandardScaler(), LogisticRegression()).fit(base.iloc[tr], y.iloc[tr]).predict_proba(base.iloc[te])[:, 1]
    X, p, n = (base, P, 220) if name == "12 inputs" else (rich, P2, 450)
    A = X.iloc[tr]
    if name == "text + 26 inputs": A = A.assign(text=stacked(tr)); tm = text_model(tr)
    m = lgb.train(p, lgb.Dataset(A, y.iloc[tr]), n)
    if te is None: return m, tm, list(A)
    B = X.iloc[te]
    return m.predict(B.assign(text=text_score(tm, te)) if name == "text + 26 inputs" else B)
def oof(split, name):
    p = np.zeros(len(y))
    for tr, te in split: p[te] = fit(name, tr, te)
    return p
FINAL = "text + 26 inputs"
grouped = list(GroupKFold(5).split(base, y, g)); rand = list(StratifiedKFold(5, shuffle=True, random_state=7).split(base, y))
pred = {("grouped", n): oof(grouped, n) for n in ["logistic baseline", "12 inputs", "26 inputs", FINAL]}; pred["random", FINAL] = oof(rand, FINAL)
tab = pd.DataFrame([{"split": s, "model": m, "AUC": roc_auc_score(y, p), "avg precision": average_precision_score(y, p), "Brier": brier_score_loss(y, p)} for (s, m), p in pred.items()]).round(3)
print("Base rate", round(y.mean(), 3), "| Brier of always guessing it", round(y.mean() * (1 - y.mean()), 3)); tab
""")
py(r"""
# 95% interval for the grouped AUC, resampling whole rescuers rather than single listings
p, p0 = pred["grouped", FINAL], pred["grouped", "12 inputs"]; rng = np.random.default_rng(0); idx = list(d.groupby("RescuerID").indices.values()); boot, gain = [], []
for _ in range(300):
    i = np.concatenate([idx[k] for k in rng.integers(0, len(idx), len(idx))]); q = roc_auc_score(y.iloc[i], p[i]); boot.append(q); gain.append(q - roc_auc_score(y.iloc[i], p0[i]))
ci = np.percentile(boot, [2.5, 97.5]).round(3); print("Grouped AUC 95% interval", ci, "| gain over 12 inputs", np.percentile(gain, [2.5, 97.5]).round(3))
b = pd.qcut(p, 10, duplicates="drop"); cal = pd.DataFrame({"predicted": p, "actual": y}).groupby(b, observed=True).mean().round(3); cal
""")
md("""### Where it goes wrong
A sponsor should know which pets the model reads badly.""")
py(r"""
X = base
seg = {"dogs": X.dog == 1, "cats": X.dog == 0, "under 6 months": X.age < 6, "over 2 years": X.age > 24, "no photo": X.photos == 0, "ill or injured": X.ill == 1}
pd.DataFrame([{"group": k, "n": int(m.sum()), "actual": y[m].mean(), "predicted": p[m].mean(), "AUC": roc_auc_score(y[m], p[m]) if y[m].nunique() == 2 else np.nan} for k, m in seg.items() if m.sum()]).round(3)
""")
md("""### Does the score change who gets help?
If a sponsor can back only 1 listing in 10, how many of those picked really waited over 100 days?""")
py(r"""
k10 = len(y) // 10; pick = lambda s: y.values[np.argsort(-s, kind="stable")[:k10]].mean()
pd.DataFrame([{"rule": "pick at random", "truly long-stay": y.mean()}, {"rule": "oldest pets first", "truly long-stay": pick(base.age.values)},
  {"rule": "fewest photos first", "truly long-stay": pick(-base.photos.values)}] + [{"rule": "model: " + n, "truly long-stay": pick(q)} for (s, n), q in pred.items() if s == "grouped"]).round(3)
""")
md("""## 2. What should the match offer be?
Karlan and List (2007) randomly mailed 50,083 past donors a plain letter or one offering a 1:1, 2:1 or 3:1 match. The amount is what the donor gave, without the match.""")
py(r"""
URL = "https://raw.githubusercontent.com/yashu21005/matchpaw/main/data/karlan_list_2007.dta"
k = pd.read_stata(os.environ.get("KL_PATH", URL)); k["gave"] = k.gave.astype(float); k["amount"] = k.amount.astype(float)
arms = {n: k[k.ratio.astype(str) == n] for n in ["Control", "1", "2", "3"]}; rng = np.random.default_rng(0)
def bs(a): 
    v = a[["gave", "amount"]].values; return np.array([v[rng.integers(0, len(v), len(v))].mean(0) for _ in range(1000)])
B = {n: bs(a) for n, a in arms.items()}
rows = []
for n, a in arms.items():
    r = 0 if n == "Control" else int(n)
    rows.append({"offer": n, "letters": len(a), "share who gave %": a.gave.mean() * 100, "donor $ per letter": a.amount.mean(), "sponsor $ per letter": r * a.amount.mean()})
print(pd.DataFrame(rows).round(3).to_string(index=False))
for hi in "23":
    q = np.percentile(B[hi][:, 1] - B["1"][:, 1], [2.5, 97.5]).round(2); print(f"{hi}:1 minus 1:1, donor $ per letter: 95% interval {q}")
""")
md("""**Reading:** a match offer brought in more donors, but we find no clear extra donor money from 2:1 or 3:1 over 1:1, while the sponsor pays two or three times as much per donor dollar. MatchPaw therefore uses 1:1.

**Limits:** these were US donors to a political-leaning nonprofit, by post, in 2005. The size of the effect in Malaysia is unknown and should be A/B tested. The intervals are wide enough that a modest benefit from larger matches cannot be ruled out.""")
md("""## 3. Who should be asked first?
Using the same 50,083 letters, we predict who gives from how often, how long and how recently they gave before, plus household type. We leave out their largest past gift: it equals the new gift for 21% of givers, so it may already include it. Every score is for donors the model did not train on.""")
py("""
from sklearn.ensemble import HistGradientBoostingClassifier
KX = k[["freq", "years", "mrm2", "female", "couple"]].astype(float); gy, tr_ = k.gave.astype(int).values, k.treatment.astype(float).astype(int).values
mk = lambda: HistGradientBoostingClassifier(max_depth=3, learning_rate=.05, max_iter=120, random_state=0)
pg, up = np.zeros(len(k)), np.zeros(len(k))
for a_, b_ in StratifiedKFold(5, shuffle=True, random_state=0).split(KX, gy * 2 + tr_):
    pg[b_] = mk().fit(KX.iloc[a_], gy[a_]).predict_proba(KX.iloc[b_])[:, 1]
    q = [mk().fit(KX.iloc[a_[tr_[a_] == v]], gy[a_[tr_[a_] == v]]).predict_proba(KX.iloc[b_])[:, 1] for v in (0, 1)]; up[b_] = q[1] - q[0]
print("AUC for giving", round(roc_auc_score(gy, pg), 3)); o = np.argsort(-pg); amt = k.amount.values
print(pd.DataFrame([{"ask": f"{f:.0%} of donors", "givers reached": gy[o[:int(f * len(o))]].sum() / gy.sum(), "money reached": amt[o[:int(f * len(o))]].sum() / amt.sum()} for f in (.1, .2, .3, .5)]).round(3).to_string(index=False))
eff = lambda i: (gy[i][tr_[i] == 1].mean() - gy[i][tr_[i] == 0].mean()) * 100
hi, lo = np.where(up > np.median(up))[0], np.where(up <= np.median(up))[0]; rng = np.random.default_rng(0)
bd = [eff(rng.choice(hi, len(hi))) - eff(rng.choice(lo, len(lo))) for _ in range(300)]
print(f"Match effect, points: predicted strong responders {eff(hi):.2f}, the rest {eff(lo):.2f}; difference 95% interval {np.percentile(bd, [2.5, 97.5]).round(2)}")
""")
md("""**Reading:** asking the likeliest 20% first reaches about half of all givers, so a small sponsor pool can be announced to them before anyone else. We also tried to predict who responds to the *match itself*. That failed on held-out donors, so MatchPaw offers the same match to everyone.""")
md("## 4. Export the model the app runs")
py(r"""
allrows = np.arange(len(y)); m, tm, feats = fit(FINAL, allrows)
def t(n): return round(n["leaf_value"], 6) if "leaf_value" in n else [n["split_feature"], n["threshold"], t(n["left_child"]), t(n["right_child"])]
trees = [t(z["tree_structure"]) for z in m.dump_model()["tree_info"]]
text = {"intercept": float(tm[1].intercept_[0]), "words": [[w, round(float(i), 5), round(float(c), 5)] for w, i, c in zip(tm[0].get_feature_names_out(), tm[0].idf_, tm[1].coef_[0])]}
def walk(x):
    s = 0
    for n in trees:
        while isinstance(n, list): n = n[2] if x[n[0]] <= n[1] else n[3]
        s += n
    return 1 / (1 + np.exp(-s))
full = rich.assign(text=text_score(tm, allrows)); chk = full.sample(min(200, len(full)), random_state=1)
gap = np.abs([walk(r) for r in chk.values] - m.predict(chk)).max(); assert gap < 1e-4 and list(full) == feats
def demo(q):   # made-up descriptions with reference scores, so the browser code can be tested without real listings
    return {"d": q, "text": float(tm[1].decision_function(tm[0].transform([q.lower()]))[0])}
demos = [demo(q) for q in ["", "Friendly puppy looking for a loving home! Please call me.", "Rescued cat, vaccinated and dewormed. Adoption fee RM100.\nVery playful, VERY sweet!!", "cute cute cute kitten kitten"]]
a = lambda s, k: round(float(roc_auc_score(y, pred[s, k])), 3)
met = {"n": len(y), "base_rate": round(float(y.mean()), 3), "auc_gbm": a("grouped", FINAL), "auc_logit": a("grouped", "logistic baseline"), "auc_12": a("grouped", "12 inputs"), "auc_26": a("grouped", "26 inputs"),
       "auc_random_split": a("random", FINAL), "auc_ci": ci.tolist(), "top10": round(float(pick(p)), 3), "split": "grouped by rescuer"}
json.dump({"features": feats, "metrics": met, "trees": trees, "text": text, "demos": demos}, open(OUT + "/model.json", "w"), separators=(",", ":")); print(met, "max export error", f"{gap:.1e}", "| words kept", len(text["words"]))
""")
cells = [{"cell_type": k, "id": f"c{i}", "metadata": {}, "source": s.splitlines(True), **({"outputs": [], "execution_count": None} if k == "code" else {})} for i, (k, s) in enumerate(C)]
json.dump({"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}, open(os.path.join(os.path.dirname(__file__), "matchpaw.ipynb"), "w"), indent=1)
