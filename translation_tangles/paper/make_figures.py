"""Figures for the paper, drawn from the saved result files (no new model calls)."""
import ast, os
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "paper")
plt.rcParams.update({"font.size": 8, "font.family": "serif"})
ci = lambda s: ast.literal_eval(s)

# Fig. RQ1: F1 per category for B2 (released judge), E1, E2 (RQ1 run, test split)
a = pd.read_csv(os.path.join(ROOT, "results/rq1_evidence_judge/rq1_test_all_views.csv"))
bp = pd.read_csv(os.path.join(ROOT, "results/b2prime_baseline/b2prime_all_views.csv"))
bp = bp[(bp.scope == "all test pairs") & bp.system.str.startswith("B2'")]
a = pd.concat([a, bp], ignore_index=True)
views = ["ALL 6 categories (micro)", "gender", "cultural", "sociocultural", "religious", "racial", "social"]
labels = ["All six\n(pooled)", "Gender", "Cultural", "Socio-\ncultural", "Religious*", "Racial*", "Social*"]
systems = [("B2 paper judge (released)", "Released judge, B2 (Gemini 2.5)", "#9aa0a6"), ("B2' base design, 3.6 Flash", "Base judge re-run, B2' (Gemini 3.6)", "#e0a458"), ("E1 our judge, no evidence", "E1 no evidence", "#4c78a8"), ("E2 our judge + evidence", "E2 with evidence", "#2e8b57")]
fig, ax = plt.subplots(figsize=(7.0, 2.6))
x = np.arange(len(views))
for k, (name, lab, col) in enumerate(systems):
    s = a[a.system == name].set_index("view").loc[views]
    f1 = s.F1.values; err = np.array([[f - ci(c)[0], ci(c)[1] - f] for f, c in zip(f1, s.F1_CI95)]).T
    ax.bar(x + (k - 1.5) * 0.21, f1, 0.21, yerr=err, capsize=2, label=lab, color=col, error_kw={"lw": 0.7})
ax.set_xticks(x); ax.set_xticklabels(labels); ax.set_ylabel("F1 (95% CI)"); ax.set_ylim(0, 1.3); ax.legend(ncol=2, fontsize=7, loc="upper right")
plt.tight_layout(); plt.savefig(os.path.join(OUT, "fig_rq1.pdf")); plt.close()

# Fig. RQ2: pooled F1 for every experiment (RQ2 run, test split)
b = pd.read_csv(os.path.join(ROOT, "results/rq2_ablations/rq2_all_systems_test.csv"))
b = b[b.view == "ALL 6 categories (micro)"].set_index("exp")
order = ["E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8"]
names = ["E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8"]
f1 = b.loc[order, "F1"].values; err = np.array([[f - ci(c)[0], ci(c)[1] - f] for f, c in zip(f1, b.loc[order, "F1_CI95"])]).T
fig, ax = plt.subplots(figsize=(3.4, 2.5))
cols = ["#4c78a8", "#2e8b57"] + ["#9ecae9"] * 6
ax.bar(range(8), f1, yerr=err, capsize=2, color=cols, error_kw={"lw": 0.7})
ax.axhline(float(b.loc["B2", "F1"]), ls="--", color="#555", lw=0.9); ax.plot([], [], ls="--", color="#555", lw=0.9, label="B2 released judge (Gemini 2.5)"); ax.plot([], [], ls=":", color="#c0701a", lw=1.1, label="B2' base judge re-run (Gemini 3.6)"); ax.legend(fontsize=6, loc="upper right")
b2p = float(bp.set_index("view").loc[views[0], "F1"])
ax.axhline(b2p, ls=":", color="#c0701a", lw=1.1)
ax.set_xticks(range(8)); ax.set_xticklabels(names, fontsize=7); ax.set_ylabel("Pooled F1 (95% CI)"); ax.set_ylim(0, 0.7)
plt.tight_layout(); plt.savefig(os.path.join(OUT, "fig_rq2.pdf")); plt.close()
print("ok")
