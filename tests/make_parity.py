"""Reference predictions from a second, independent tree walker, on random (never real) rows.
The Kaggle notebook separately checks the exported trees against LightGBM itself."""
import json, math, random
m = json.load(open("app/model.json")); r = random.Random(1); hi = [1, 120, 1, 1, 3, 2, 2, 2, 1, 500, 15, 1500]
def leaf(n, x): return leaf(n[2] if x[n[0]] <= n[1] else n[3], x) if isinstance(n, list) else n
X = [[r.randint(0, h) for h in hi] for _ in range(300)]
json.dump({"x": X, "p": [1 / (1 + math.exp(-sum(leaf(t, x) for t in m["trees"]))) for x in X]}, open("tests/parity.json", "w"))
