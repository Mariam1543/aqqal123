"""Point S4: combining the rules and the evidence-free judge OUTSIDE the prompt. Saved predictions only; no training, no threshold.
gate: keep a category of the judge only if the released heuristic (KW or NER, similarity below 0.75) flagged it for that pair. union: judge or heuristic."""
import runpy, io, contextlib
import pandas as pd
with contextlib.redirect_stdout(io.StringIO()): m = runpy.run_path("tools/holm_and_macro_f1.py")
Sys, V, ci, mcn, f1, C, S = (m[k] for k in ("Sys", "VIEW", "ci", "mcn", "f1", "C", "S")); out, dif = [], []
for rn, R in (("RQ1 run", m["R1"]), ("RQ2 run", m["R2"])):
    j = lambda e, op: pd.Series([";".join(sorted(op(S(a), S(b)))) for a, b in zip(R[e], R.B1)])
    X = {"B1": Sys(R.B1), "B2": Sys(R.B2), "E1": Sys(R.E1), "E2": Sys(R.E2), "E1 gated": Sys(j("E1", set.__and__)), "E1 union": Sys(j("E1", set.__or__)),
         "E2 gated": Sys(j("E2", set.__and__)), "B2' gated": Sys(j("B2p", set.__and__))}
    for k, s in X.items():
        c = s.pt.sum(0); out.append({"run": rn, "system": k, "P": round(c[0] / (c[0] + c[1]), 3), "R": round(c[0] / 237, 3), "FP": int(c[1]), **{v: round(float(g(s.pt)), 3) for v, g in V.items()}, **{q: round(float(f1(s.pt[i])), 3) for i, q in enumerate(C)}})
    for a, b in (("E1", "E1 gated"), ("E2", "E1 gated"), ("E1 gated", "E2 gated"), ("B2", "E2 gated"), ("B2", "E1 gated")):
        dif.append({"run": rn, "comparison": f"{b} vs {a}", **{k: z for v, g in V.items() for k, z in ((v, round(float(g(X[b].pt) - g(X[a].pt)), 3)), (v + "_CI", ci(g(X[b].bs) - g(X[a].bs))))}, "mcnemar_p": round(mcn(X[a], X[b])[2], 4)})
pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40)
O, Q = pd.DataFrame(out), pd.DataFrame(dif); O.to_csv("results/rq2_ablations/gated_baselines.csv", index=False); Q.to_csv("results/rq2_ablations/gated_baselines_differences.csv", index=False)
print(O.to_string(index=False)); print(Q.to_string(index=False))
