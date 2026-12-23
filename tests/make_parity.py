"""Reference predictions from a second, independent tree walker, on random (never real) rows.
The Kaggle notebook separately checks the exported trees against LightGBM itself."""
import json, math, random
m = json.load(open("app/model.json")); r = random.Random(1); hi = [1, 120, 1, 1, 3, 2, 2, 2, 1, 500, 15, 1500]
def leaf(n, x): return leaf(n[2] if x[n[0]] <= n[1] else n[3], x) if isinstance(n, list) else n
top = dict(zip(["dog","age","mixed","male","size","fur","vacc","ster","ill","fee","photos","desc"], hi)) | {"deworm": 2, "words": 300, "excl": 20, "digits": 60, "lines": 20}
X = [[r.uniform(-3, 2) if f == "text" else r.random() if f == "caps" else r.randint(0, top.get(f, 1)) for f in m["features"]] for _ in range(300)]
json.dump({"x": X, "p": [1 / (1 + math.exp(-sum(leaf(t, x) for t in m["trees"]))) for x in X]}, open("tests/parity.json", "w"))
