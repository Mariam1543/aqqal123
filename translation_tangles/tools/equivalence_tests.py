"""Equivalence tests (TOST) for the 'no measurable gain' statements of RQ2. Uses the saved RQ2 test predictions only (no API calls).
TOST at 5% is the same as: the 90% interval lies inside (-margin, +margin). Grouped bootstrap, 2,000 resamples, seed 42."""
import numpy as np, pandas as pd
C = ["gender", "cultural", "religious", "racial", "sociocultural", "social"]
S = lambda x: set(x.split(";")) - {""}
D = pd.read_csv("results/rq1_evidence_judge/predictions.csv", keep_default_na=False)
ng = D.grp.nunique(); gi = {g: i for i, g in enumerate(sorted(D.grp.unique()))}
T = pd.read_csv("results/rq2_ablations/rq2_predictions_test.csv", keep_default_na=False)
T["h1"] = T.human
assert len(T) == 1010
IDX = np.random.default_rng(42).integers(0, ng, (2000, ng)); g = T.grp.map(gi).to_numpy()
def cnt(e, cats):
    out = np.zeros((ng, 3))
    for i, h, p in zip(g, T.h1, T[e]):
        h, p = S(h) & set(cats), S(p) & set(cats)
        out[i] += (len(h & p), len(p - h), len(h - p))
    return out
f1 = lambda c: 2 * c[..., 0] / np.maximum(1e-12, 2 * c[..., 0] + c[..., 1] + c[..., 2])
rows = []
for what, a, b, cats in (("entity alone (E7 - E1)", "E1", "E7", C), ("entity inside full report (E2 - E4)", "E4", "E2", C),
                         ("semantic alone (E8 - E1)", "E1", "E8", C), ("semantic inside full report (E2 - E5)", "E5", "E2", C),
                         ("keyword alone (E6 - E1)", "E1", "E6", C), ("keyword inside full report (E2 - E3)", "E3", "E2", C),
                         ("full report (E2 - E1)", "E1", "E2", C), ("gender: E2 - E1", "E1", "E2", ["gender"]), ("cultural: E2 - E1", "E1", "E2", ["cultural"]),
                         ("sociocultural: entity inside full report (E2 - E4)", "E4", "E2", ["sociocultural"])):
    A, B = cnt(a, cats), cnt(b, cats)
    d = f1(B.sum(0)) - f1(A.sum(0)); bs = f1(B[IDX].sum(1)) - f1(A[IDX].sum(1))
    lo, hi = np.percentile(bs, [5, 95]); l2, h2 = np.percentile(bs, [2.5, 97.5])
    r = {"claim": what, "dF1": round(d, 3), "CI95": f"({l2:.3f}, {h2:.3f})", "CI90": f"({lo:.3f}, {hi:.3f})", "smallest margin that passes": round(max(abs(lo), abs(hi)), 3)}
    for m in (.02, .03, .05):
        r[f"TOST p, margin {m}"] = round(max((bs <= -m).mean(), (bs >= m).mean()), 3)
    rows.append(r)
R = pd.DataFrame(rows); R.to_csv("results/rq2_ablations/rq2_equivalence_tests.csv", index=False); print(R.to_string(index=False))
