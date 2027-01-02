"""Fig. 3 of the paper (RQ1) with E1 and E2 from the canonical run (point T7). Saved predictions only."""
import runpy, io, contextlib
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
with contextlib.redirect_stdout(io.StringIO()): m = runpy.run_path("tools/holm_and_macro_f1.py")
f1, C, X = m["f1"], m["C"], m["run2"]
plt.rcParams.update({"font.size": 8, "font.family": "sans-serif", "font.sans-serif": ["Liberation Sans", "Arial", "DejaVu Sans"], "pdf.fonttype": 42,
                     "axes.spines.top": False, "axes.spines.right": False, "xtick.major.size": 0, "ytick.major.size": 0, "axes.axisbelow": True, "legend.frameon": False})
order = [None, "gender", "cultural", "sociocultural", "religious", "racial", "social"]
lab = ["All six\npooled", "Gender", "Cultural", "Socio-\ncultural", "Religious*", "Racial*", "Social*"]
n = [237, 135, 30, 44, 18, 6, 4]
val = lambda a, c: f1(a.sum(-2)) if c is None else f1(a[..., C.index(c), :])
fig, ax = plt.subplots(figsize=(7.1, 2.65)); w = .25
for k, (s, col, name) in enumerate((("B2", "#8c8c8c", "Released judge (B2)"), ("E1", "#257de0", "E1 no evidence"), ("E2", "#008a17", "E2 with evidence"))):
    f = np.array([val(X[s].pt, c) for c in order]); q = np.array([np.percentile(val(X[s].bs, c), [2.5, 97.5]) for c in order]); x = np.arange(7) + (k - 1) * (w + .02)
    ax.bar(x, f, w, color=col, label=name); ax.errorbar(x, f, yerr=[np.maximum(0, f - q[:, 0]), np.maximum(0, q[:, 1] - f)], fmt="none", ecolor="#444", elinewidth=.6, capsize=1.6, capthick=.6)
    print(s, [round(float(v), 3) for v in f])
ax.axvline(.5, color="#b5b5b5", lw=.7); ax.set_xticks(range(7)); ax.set_xticklabels([f"{l}\nn = {v}" for l, v in zip(lab, n)])
ax.set(ylabel="F1 (95% CI)", ylim=(0, 1.02), xlim=(-.5, 6.5)); ax.grid(axis="y", color="#e4e4e4", lw=.6); ax.legend(ncol=3, fontsize=7, loc="lower center", bbox_to_anchor=(.5, 1.0))
for p in ("paper/revised/fig_rq1.pdf", "paper/revised/fig_rq1.png"): plt.savefig(p, bbox_inches="tight", pad_inches=.03, dpi=250)
