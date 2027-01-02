"""Point T7: E1 and E2 in both full test runs (RQ1 run, RQ2 run), and the flagged-only regime of T2 on the RQ2 run.
Saved predictions only. Grouped bootstrap, 2,000 resamples, seed 42."""
import runpy, io, contextlib
import numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()):
    m = runpy.run_path("tools/holm_and_macro_f1.py")
C, f1, V, mcn, Sys, R1, R2 = (m[k] for k in ("C", "f1", "VIEW", "mcn", "Sys", "R1", "R2")); a, b = m["run1"], m["run2"]
ci = m["ci"]; rows = []
views = {"pooled": lambda c: f1(c.sum(-2)), **{k: (lambda c, i=i: f1(c[..., i, :])) for i, k in enumerate(C)}, "macro, six": V["macro6"], "macro, four": V["macro4"]}
for v, g in views.items():
    r = {"view": v}
    for e in ("E1", "E2"):
        x, y = float(g(a[e].pt)), float(g(b[e].pt)); r.update({f"{e} run1": round(x, 3), f"{e} run2": round(y, 3), f"{e} mean": round((x + y) / 2, 3), f"{e} SD": round(float(np.std([x, y], ddof=1)), 3)})
    d = lambda q, k: g(q["E2"].bs if k else q["E2"].pt) - g(q["E1"].bs if k else q["E1"].pt)
    r.update({"E2-E1 run1": round(float(d(a, 0)), 3), "E2-E1 run2": round(float(d(b, 0)), 3), "mean E2-E1": round(float((d(a, 0) + d(b, 0)) / 2), 3), "CI95 of mean": ci((d(a, 1) + d(b, 1)) / 2)}); rows.append(r)
T = pd.DataFrame(rows); T.to_csv("results/rq2_ablations/two_runs_e1_e2.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30); print(T.to_string(index=False))
for e in ("E1", "E2"):
    print(e, "pairs with another label set:", int((a[e].P != b[e].P).any(1).sum()), "| decisions changed:", int((a[e].P != b[e].P).sum()), "of 6060",
          "| sociocultural TP/FP/FN run1", a[e].pt[4].astype(int), "run2", b[e].pt[4].astype(int))
print("McNemar E2 vs E1: run1 %s run2 %s" % (mcn(a["E1"], a["E2"]), mcn(b["E1"], b["E2"])))
flag = R2.B1.map(len) > 0; F = {k: Sys(R2[k].where(flag, "")) for k in ("B2", "B2p", "E1", "E2")}; rr = []
for v in ("pooled", "gender"):
    g = views[v]
    for k, s in F.items(): print(v, "flagged-only run2", k, round(float(g(s.pt)), 3), "FP", int(s.pt[:, 1].sum() if v == "pooled" else s.pt[0, 1]))
    for x, y in (("B2", "B2p"), ("B2p", "E1"), ("E1", "E2"), ("B2", "E2")):
        rr.append({"view": v, "comparison": f"{y} vs {x}", "dF1": round(float(g(F[y].pt) - g(F[x].pt)), 3), "CI95": ci(g(F[y].bs) - g(F[x].bs)), "mcnemar_p": round(mcn(F[x], F[y])[2], 4) if v == "pooled" else ""})
Q = pd.DataFrame(rr); Q.to_csv("results/flagged_regime/flagged_regime_rq2_run.csv", index=False); print(Q.to_string(index=False))
