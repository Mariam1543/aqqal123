"""Point T4: Holm-Bonferroni over the paired comparisons of RQ2 (E2-E8 against E1 and against B2) and macro-F1.
Saved test predictions only (no API calls). Grouped bootstrap, 2,000 resamples, seed 42. F1 of a category without any
true positive is 0 (also in a resample)."""
import math
import numpy as np, pandas as pd
C = ["gender", "cultural", "religious", "racial", "sociocultural", "social"]
C4 = ["gender", "cultural", "religious", "sociocultural"]
S = lambda x: set(x.split(";")) - {""}
R1 = pd.read_csv("results/rq1_evidence_judge/predictions.csv", keep_default_na=False)
ng = R1.grp.nunique(); gi = {g: i for i, g in enumerate(sorted(R1.grp.unique()))}
R1 = R1[R1.split == "test"]
B2P = pd.read_csv("results/b2prime_baseline/b2prime_predictions.csv", keep_default_na=False)[["pid", "B2p"]]
R1 = R1.merge(B2P, on="pid")
R2 = pd.read_csv("results/rq2_ablations/rq2_predictions_test.csv", keep_default_na=False).merge(B2P, on="pid")
assert len(R1) == len(R2) == 1010 and list(R1.human) == list(R2.human)
IDX = np.random.default_rng(42).integers(0, ng, (2000, ng))
mat = lambda col: np.array([[k in S(x) for k in C] for x in col])
H, G = mat(R1.human), R1.grp.map(gi).to_numpy()
def counts(P):                                      # group x category x (tp, fp, fn)
    out = np.zeros((ng, 6, 3))
    np.add.at(out, G, np.stack([P & H, P & ~H, ~P & H], -1))
    return out
f1 = lambda c: 2 * c[..., 0] / np.maximum(1e-12, 2 * c[..., 0] + c[..., 1] + c[..., 2])
VIEW = {"micro": lambda c: f1(c.sum(-2)), "macro6": lambda c: f1(c).mean(-1), "macro4": lambda c: f1(c[..., [C.index(k) for k in C4], :]).mean(-1)}
class Sys:
    def __init__(s, col):
        s.P = mat(col); c = counts(s.P); s.pt = c.sum(0); s.bs = np.array([c[i].sum(0) for i in IDX])
ci = lambda v: "(%.3f, %.3f)" % tuple(np.percentile(v, [2.5, 97.5]))
def mcn(a, b):                                      # b better, a better, exact p
    x, y = int(((b.P == H) & (a.P != H)).sum()), int(((a.P == H) & (b.P != H)).sum()); n = x + y
    return x, y, min(1.0, 2 * sum(math.comb(n, i) for i in range(min(x, y) + 1)) / 2 ** n) if n else 1.0
def holm(p):
    o = np.argsort(p); out = np.zeros(len(p)); m = 0
    for k, i in enumerate(o): m = max(m, min(1, (len(p) - k) * p[i])); out[i] = m
    return out
E = ["E2", "E3", "E4", "E5", "E6", "E7", "E8"]
run1 = {k: Sys(R1[k]) for k in ("B1", "B2", "B2p", "E1", "E2")}
run2 = {k: Sys(R2[k]) for k in ["B1", "B2", "B2p", "E1"] + E}
rows = []
for ref in ("E1", "B2", "B2p"):
    for e in E:
        a, b = run2[ref], run2[e]; x, y, p = mcn(a, b); d = VIEW["micro"](b.bs) - VIEW["micro"](a.bs)
        rows.append({"comparison": f"{e} vs {ref}", "ref": ref, "dF1": round(float(VIEW["micro"](b.pt) - VIEW["micro"](a.pt)), 3), "CI95_unadjusted": ci(d),
                     "right": x, "wrong": y, "p_mcnemar": p, "p_boot_F1": max(1 / 2000, min(1, 2 * min((d <= 0).mean(), (d >= 0).mean())))})
T = pd.DataFrame(rows)
prim = T.ref.isin(["E1", "B2"])                     # the family asked for by the reviewer: 14 tests
for c in ("p_mcnemar", "p_boot_F1"):
    T.loc[prim, c + "_holm14"] = holm(T.loc[prim, c].to_numpy())
    for r in ("E1", "B2", "B2p"): T.loc[T.ref == r, c + "_holm7"] = holm(T.loc[T.ref == r, c].to_numpy())
T.to_csv("results/rq2_ablations/rq2_holm.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(T.drop(columns="ref").to_string(index=False, float_format=lambda v: f"{v:.4f}"))
M = []
for rn, run in (("RQ1 run", run1), ("RQ2 run", run2)):
    for k, s in run.items():
        M.append({"run": rn, "system": k, **{v: round(float(f(s.pt)), 3) for v, f in VIEW.items()}, **{v + "_CI95": ci(f(s.bs)) for v, f in VIEW.items()},
                  **{c: round(float(f1(s.pt[i])), 3) for i, c in enumerate(C)}})
M = pd.DataFrame(M); M.to_csv("results/rq2_ablations/macro_f1.csv", index=False); print(M.to_string(index=False))
DD = []
for rn, run, prs in (("RQ1 run", run1, [("E1", "E2"), ("B2", "E2"), ("B2p", "E2"), ("B1", "E2")]), ("RQ2 run", run2, [("E1", e) for e in E] + [("B2", "E2"), ("B2p", "E2")])):
    for a, b in prs:
        DD.append({"run": rn, "comparison": f"{b} vs {a}", **{k: z for v, f in VIEW.items() for k, z in ((v, round(float(f(run[b].pt) - f(run[a].pt)), 3)), (v + "_CI95", ci(f(run[b].bs) - f(run[a].bs))))}})
DD = pd.DataFrame(DD); DD.to_csv("results/rq2_ablations/macro_f1_differences.csv", index=False); print(DD.to_string(index=False))
