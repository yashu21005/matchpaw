"""Build notebook/matchpaw.ipynb from the cells below. Usage: python notebook/build.py"""
import json, os
C = []
md = lambda s: C.append(("markdown", s.strip())); py = lambda s: C.append(("code", s.strip()))
md("""# MatchPaw: which vet bills should a sponsor's match pool finish?
A local business funds a pool. Each donor gift to a pet's vet bill is doubled from it. This notebook builds the two pieces of evidence behind the app:
1. **Who waits longest?** A model of the chance that a listing is not adopted within 100 days, checked on rescuers it has never seen.
2. **What should the match offer be?** A re-analysis of a real randomised experiment with 50,083 past donors.

Add the hackathon data as input and turn Internet on (for the experiment's public CC0 file).""")
py("""
import glob, json, os, numpy as np, pandas as pd, lightgbm as lgb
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
py("""
yn = {1: 2, 2: 0, 3: 1}   # source codes: 1 yes, 2 no, 3 not sure -> app codes: 2 yes, 0 no, 1 not sure
X = pd.DataFrame({
    "dog": (d.Type == 1).astype(int), "age": d.Age.clip(0, 120),
    "mixed": d.Breed1.isin([307, 264, 265, 266]).astype(int), "male": (d.Gender == 1).astype(int),
    "size": (d.MaturitySize - 1).clip(0, 3), "fur": (d.FurLength - 1).clip(0, 2),
    "vacc": d.Vaccinated.map(yn), "ster": d.Sterilized.map(yn), "ill": (d.Health != 1).astype(int),
    "fee": d.Fee.clip(0, 500), "photos": d.PhotoAmt.clip(0, 15), "desc": d.Description.fillna("").str.len().clip(0, 1500)}).astype(float)
y, g = (d.AdoptionSpeed == 4).astype(int), d.RescuerID
P = dict(objective="binary", learning_rate=.04, num_leaves=12, min_child_samples=60, feature_fraction=.8,
         bagging_fraction=.8, bagging_freq=1, lambda_l2=5, verbose=-1, seed=7)
def oof(split, kind):
    p = np.zeros(len(y))
    for tr, te in split:
        if kind == "gbm": p[te] = lgb.train(P, lgb.Dataset(X.iloc[tr], y.iloc[tr]), 220).predict(X.iloc[te])
        else: p[te] = make_pipeline(StandardScaler(), LogisticRegression()).fit(X.iloc[tr], y.iloc[tr]).predict_proba(X.iloc[te])[:, 1]
    return p
grouped = list(GroupKFold(5).split(X, y, g)); rand = list(StratifiedKFold(5, shuffle=True, random_state=7).split(X, y))
pred = {("grouped", "gbm"): oof(grouped, "gbm"), ("grouped", "logit"): oof(grouped, "logit"), ("random", "gbm"): oof(rand, "gbm")}
tab = pd.DataFrame([{"split": s, "model": m, "AUC": roc_auc_score(y, p), "avg precision": average_precision_score(y, p), "Brier": brier_score_loss(y, p)} for (s, m), p in pred.items()]).round(3)
print("Base rate", round(y.mean(), 3), "| Brier of always guessing it", round(y.mean() * (1 - y.mean()), 3)); tab
""")
py("""
# 95% interval for the grouped AUC, resampling whole rescuers rather than single listings
p = pred["grouped", "gbm"]; rng = np.random.default_rng(0); idx = list(d.groupby("RescuerID").indices.values()); boot = []
for _ in range(300):
    i = np.concatenate([idx[k] for k in rng.integers(0, len(idx), len(idx))]); boot.append(roc_auc_score(y.iloc[i], p[i]))
ci = np.percentile(boot, [2.5, 97.5]).round(3); print("Grouped AUC 95% interval", ci)
b = pd.qcut(p, 10, duplicates="drop"); cal = pd.DataFrame({"predicted": p, "actual": y}).groupby(b, observed=True).mean().round(3); cal
""")
md("""### Where it goes wrong
A sponsor should know which pets the model reads badly.""")
py("""
seg = {"dogs": X.dog == 1, "cats": X.dog == 0, "under 6 months": X.age < 6, "over 2 years": X.age > 24, "no photo": X.photos == 0, "ill or injured": X.ill == 1}
pd.DataFrame([{"group": k, "n": int(m.sum()), "actual": y[m].mean(), "predicted": p[m].mean(), "AUC": roc_auc_score(y[m], p[m]) if y[m].nunique() == 2 else np.nan} for k, m in seg.items() if m.sum()]).round(3)
""")
md("""## 2. What should the match offer be?
Karlan and List (2007) randomly mailed 50,083 past donors a plain letter or one offering a 1:1, 2:1 or 3:1 match. The amount is what the donor gave, without the match.""")
py("""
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
md("## 3. Export the model the app runs")
py("""
m = lgb.train(P, lgb.Dataset(X, y), 220)
def t(n): return round(n["leaf_value"], 6) if "leaf_value" in n else [n["split_feature"], n["threshold"], t(n["left_child"]), t(n["right_child"])]
trees = [t(z["tree_structure"]) for z in m.dump_model()["tree_info"]]
def walk(x):
    s = 0
    for n in trees:
        while isinstance(n, list): n = n[2] if x[n[0]] <= n[1] else n[3]
        s += n
    return 1 / (1 + np.exp(-s))
chk = X.sample(min(200, len(X)), random_state=1); gap = np.abs([walk(r) for r in chk.values] - m.predict(chk)).max(); assert gap < 1e-4
a = lambda s, k: round(float(roc_auc_score(y, pred[s, k])), 3)
met = {"n": len(y), "base_rate": round(float(y.mean()), 3), "auc_gbm": a("grouped", "gbm"), "auc_logit": a("grouped", "logit"), "auc_random_split": a("random", "gbm"), "auc_ci": ci.tolist(), "split": "grouped by rescuer"}
json.dump({"features": list(X), "metrics": met, "trees": trees}, open(OUT + "/model.json", "w"), separators=(",", ":")); print(met, "max export error", f"{gap:.1e}")
""")
cells = [{"cell_type": k, "id": f"c{i}", "metadata": {}, "source": s.splitlines(True), **({"outputs": [], "execution_count": None} if k == "code" else {})} for i, (k, s) in enumerate(C)]
json.dump({"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}, open(os.path.join(os.path.dirname(__file__), "matchpaw.ipynb"), "w"), indent=1)
