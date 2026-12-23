"""Long-wait model (AdoptionSpeed == 4, i.e. not adopted within 100 days).
Interim data: TensorFlow's public petfinder-mini sample. It has no RescuerID, so
scores may be optimistic; rerun with GroupKFold(RescuerID) on the Kaggle data.
Usage: python ml/train_wait.py path/to/petfinder-mini.csv"""
import sys, json, numpy as np, pandas as pd, lightgbm as lgb
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import roc_auc_score, brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
M = {"No": 0, "Not Sure": 1, "Yes": 2}
def features(d):
    return pd.DataFrame({
        "dog": (d.Type == "Dog").astype(int), "age": d.Age.clip(0, 120),
        "mixed": d.Breed1.fillna("").str.contains("Mixed|Domestic").astype(int),
        "male": (d.Gender == "Male").astype(int),
        "size": d.MaturitySize.map({"Small": 0, "Medium": 1, "Large": 2, "Extra Large": 3}).fillna(1),
        "fur": d.FurLength.map({"Short": 0, "Medium": 1, "Long": 2}).fillna(0),
        "vacc": d.Vaccinated.map(M).fillna(1), "ster": d.Sterilized.map(M).fillna(1),
        "ill": (d.Health != "Healthy").astype(int), "fee": d.Fee.clip(0, 500),
        "photos": d.PhotoAmt.clip(0, 15), "desc": d.Description.fillna("").str.len().clip(0, 1500)}).astype(float)
P = dict(objective="binary", learning_rate=.04, num_leaves=12, min_child_samples=60, feature_fraction=.8, bagging_fraction=.8, bagging_freq=1, lambda_l2=5, verbose=-1, seed=7, num_threads=4)
d = pd.read_csv(sys.argv[1]); X = features(d); y = (d.AdoptionSpeed == 4).astype(int)
o = np.zeros(len(y)); b = np.zeros(len(y))
for tr, te in StratifiedKFold(5, shuffle=True, random_state=7).split(X, y):
    o[te] = lgb.train(P, lgb.Dataset(X.iloc[tr], y.iloc[tr]), 220).predict(X.iloc[te])
    b[te] = make_pipeline(StandardScaler(), LogisticRegression()).fit(X.iloc[tr], y.iloc[tr]).predict_proba(X.iloc[te])[:, 1]
met = {"n": len(y), "base_rate": round(float(y.mean()), 3), "auc_gbm": round(roc_auc_score(y, o), 3), "auc_logit": round(roc_auc_score(y, b), 3),
       "brier_gbm": round(brier_score_loss(y, o), 3), "brier_base": round(float(y.mean() * (1 - y.mean())), 3),
       "top_decile_rate": round(float(y[o >= np.quantile(o, .9)].mean()), 3)}
m = lgb.train(P, lgb.Dataset(X, y), 220)
def t(n):
    if "leaf_value" in n: return round(n["leaf_value"], 6)
    return [n["split_feature"], n["threshold"], t(n["left_child"]), t(n["right_child"])]
trees = [t(x["tree_structure"]) for x in m.dump_model()["tree_info"]]
json.dump({"features": list(X), "metrics": met, "trees": trees}, open("app/model.json", "w"), separators=(",", ":"))
# Parity rows are random, never real listings: the repo is public.
r = np.random.default_rng(1); hi = [2, 121, 2, 2, 4, 3, 3, 3, 2, 501, 16, 1501]
R = np.column_stack([r.integers(0, h, 300) for h in hi]).astype(float)
json.dump({"x": R.tolist(), "p": m.predict(R).tolist()}, open("tests/parity.json", "w"))
print(met)
