"""RQ3 (midterm M5): effect of evidence per language pair, from the saved RQ2 test predictions. Offline, no API call.
Pooled six-category micro-F1 per language pair for B2, E1, E2 and E4 (E4 = best observed pooled configuration; chosen after seeing test,
so it is shown as an observation, E2 is the pre-specified main configuration), delta E2-E1 with grouped-bootstrap 95 % CI
(resampling source/reference groups, 2000 replicates, seed 42), and the macro-average over pairs with >= 1 positive label."""
import os, sys, numpy as np, pandas as pd
RES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "rq2_ablations")
CATS = ["gender", "cultural", "religious", "racial", "sociocultural", "social"]
P = pd.read_csv(os.path.join(RES, "rq2_predictions_test.csv"), keep_default_na=False)
S = lambda x: frozenset(c for c in str(x).split(";") if c in CATS)
SYSTEMS = ["B2", "E1", "E2", "E4"]
LPS = sorted(P.language_pair.unique()); G = {g: i for i, g in enumerate(sorted(P.grp.unique()))}
def counts(cats, col):                       # array [group, language pair, tp/fp/fn/tn]
    a = np.zeros((len(G), len(LPS), 4))
    for r in P.itertuples():
        h, s = S(r.human), S(getattr(r, col))
        for c in cats:
            k = (0 if c in h and c in s else 1 if c in s else 2 if c in h else 3)
            a[G[r.grp], LPS.index(r.language_pair), k] += 1
    return a
f1 = lambda t: 2 * t[..., 0] / np.maximum(1, 2 * t[..., 0] + t[..., 1] + t[..., 2])
rng = np.random.default_rng(42); IDX = rng.integers(0, len(G), (2000, len(G)))
def boot(a):                                  # [B, language pair, 4]
    out = np.zeros((len(IDX), len(LPS), 4))
    for i in range(0, len(IDX), 100): out[i:i + 100] = a[IDX[i:i + 100]].sum(1)
    return out
def ci(v): return tuple(round(float(x), 3) for x in np.percentile(v, [2.5, 97.5]))
rows, macro = [], {}
for view, cats in (("all six categories (micro)", CATS), ("gender", ["gender"])):
    A = {s: counts(cats, s) for s in SYSTEMS}; T = {s: A[s].sum(0) for s in SYSTEMS}; B = {s: boot(A[s]) for s in SYSTEMS}
    npos = T["E1"][:, 0] + T["E1"][:, 2]
    for j, lp in enumerate(LPS):
        r = {"view": view, "language_pair": lp, "n_pairs": int(P[P.language_pair == lp].shape[0]), "positives": int(npos[j])}
        for s in SYSTEMS: r[f"F1_{s}"] = round(float(f1(T[s][j])), 3)
        d = f1(B["E2"][:, j]) - f1(B["E1"][:, j]); r["dF1_E2-E1"] = round(float(f1(T["E2"][j]) - f1(T["E1"][j])), 3); r["dF1_CI95"] = ci(d)
        r["note"] = "descriptive (<10 positives)" if npos[j] < 10 else ""
        rows.append(r)
    keep = npos >= 1
    for s in SYSTEMS + ["E2-E1"]:
        if s == "E2-E1": val = f1(T["E2"])[keep].mean() - f1(T["E1"])[keep].mean(); bs = (f1(B["E2"])[:, keep].mean(1) - f1(B["E1"])[:, keep].mean(1))
        else: val = f1(T[s])[keep].mean(); bs = f1(B[s])[:, keep].mean(1)
        macro[(view, s)] = (round(float(val), 3), ci(bs))
    macro[(view, "pairs_with_positives")] = int(keep.sum())
R = pd.DataFrame(rows); R.to_csv(os.path.join(RES, "rq3_per_language_pair_test.csv"), index=False)
M = pd.DataFrame([{"view": v, "item": k, "value": x[0] if isinstance(x, tuple) else x, "CI95": x[1] if isinstance(x, tuple) else ""} for (v, k), x in macro.items()])
M.to_csv(os.path.join(RES, "rq3_macro_test.csv"), index=False)
pd.set_option("display.width", 220); print(R.to_string(index=False)); print(M.to_string(index=False))

# figure: per-pair F1 (B2, E1, E2) and the E2-E1 change with its 95 % CI
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
Rm = R[R.view.str.startswith("all")].reset_index(drop=True); x = np.arange(len(Rm))
fig, ax = plt.subplots(1, 2, figsize=(13, 4.2))
for k, (col, lab, c) in enumerate((("F1_B2", "B2 paper judge", "#9aa0a6"), ("F1_E1", "E1 no evidence", "#4c78a8"), ("F1_E2", "E2 with evidence", "#2e8b57"))):
    ax[0].bar(x + (k - 1) * 0.27, Rm[col], 0.27, label=lab, color=c)
ax[0].set_xticks(x); ax[0].set_xticklabels(Rm.language_pair, rotation=45); ax[0].set_ylabel("pooled six-category F1 (test)"); ax[0].set_ylim(0, 0.9); ax[0].legend(fontsize=8, ncol=3, loc="upper right"); ax[0].set_title("F1 per language pair")
d = Rm["dF1_E2-E1"].values; lo = np.array([c[0] for c in Rm.dF1_CI95]); hi = np.array([c[1] for c in Rm.dF1_CI95])
ax[1].errorbar(x, d, yerr=[d - lo, hi - d], fmt="o", color="#2e8b57", capsize=4); ax[1].axhline(0, color="#777", lw=1)
ax[1].set_xticks(x); ax[1].set_xticklabels(Rm.language_pair, rotation=45); ax[1].set_ylabel("F1 change, E2 minus E1 (95 % CI)"); ax[1].set_title("Effect of evidence per language pair")
plt.tight_layout(); plt.savefig(os.path.join(RES, "rq3_language_pairs.png"), dpi=150)
