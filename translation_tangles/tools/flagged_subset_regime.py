"""E1 and E2 scored in the operating regime of the released judge (B2): only the test pairs flagged by the released
heuristic (B1) keep their answer; the others count as 'no bias'. Uses saved predictions only (no API calls)."""
import pandas as pd
C = ["gender", "cultural", "religious", "racial", "sociocultural", "social"]
S = lambda x: set(x.split(";")) - {""}
d = pd.read_csv("results/rq1_evidence_judge/predictions.csv", keep_default_na=False)
t = d[d.split == "test"].merge(pd.read_csv("results/b2prime_baseline/b2prime_predictions.csv", keep_default_na=False)[["pid", "B2p"]], on="pid")
flag = t.B1.map(lambda x: len(S(x)) > 0)
def score(col, regime, cats):
    tp = fp = fn = 0
    for r, f in zip(t.itertuples(), flag):
        h, p = S(r.human), S(getattr(r, col))
        if regime and not f: p = set()
        for k in cats:
            a, b = k in h, k in p
            tp += a and b; fp += (not a) and b; fn += a and (not b)
    P = tp / max(1, tp + fp); R = tp / max(1, tp + fn)
    return round(P, 3), round(R, 3), round(2 * P * R / max(1e-9, P + R), 3), fp
print("test pairs", len(t), "flagged", int(flag.sum()))
for name, cats in (("pooled", C), ("gender", ["gender"])):
    for col in ("B1", "B2", "B2p", "E1", "E2"):
        print(name, col, "all pairs", score(col, False, cats), "flagged-only", score(col, True, cats))
