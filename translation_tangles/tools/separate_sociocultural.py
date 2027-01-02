"""Point T5: keyword against entity evidence with the sociocultural category (no keyword list) separated from the five
categories that have a list. Saved RQ2 test predictions only. Grouped bootstrap, 2,000 resamples, seed 42."""
import runpy, io, contextlib
import numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()):
    m = runpy.run_path("tools/holm_and_macro_f1.py")
C, f1, run = m["C"], m["f1"], m["run2"]
rows = []
for view, cats in (("all six", C), ("five categories with a keyword list", [c for c in C if c != "sociocultural"]), ("sociocultural only", ["sociocultural"])):
    ix = [C.index(c) for c in cats]; v = lambda c: f1(c[..., ix, :].sum(-2))
    for what, a, b in (("keyword alone (E6-E1)", "E1", "E6"), ("entity alone (E7-E1)", "E1", "E7"), ("keyword in full report (E2-E3)", "E3", "E2"),
                       ("entity in full report (E2-E4)", "E4", "E2"), ("keyword minus entity (E6-E7)", "E7", "E6"), ("full report (E2-E1)", "E1", "E2")):
        d = v(run[b].bs) - v(run[a].bs)
        rows.append({"view": view, "comparison": what, "F1_a": round(float(v(run[a].pt)), 3), "F1_b": round(float(v(run[b].pt)), 3),
                     "dF1": round(float(v(run[b].pt) - v(run[a].pt)), 3), "CI95": "(%.3f, %.3f)" % tuple(np.percentile(d, [2.5, 97.5]))})
R = pd.DataFrame(rows); R.to_csv("results/rq2_ablations/rq2_sociocultural_separated.csv", index=False); print(R.to_string(index=False))
t = pd.DataFrame([{"exp": e, **dict(zip(("TP", "FP", "FN"), run[e].pt[C.index("sociocultural")].astype(int)))} for e in run]); print(t.to_string(index=False))
