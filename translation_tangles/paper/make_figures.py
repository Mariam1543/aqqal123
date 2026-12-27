"""Result and ablation charts for the paper. Everything is read from the saved result files; no model calls."""
import ast, os, re
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R = lambda p: pd.read_csv(os.path.join(ROOT, "results", p))
OUT = os.path.join(ROOT, "paper")
INK, MUTED, GRID = "#191919", "#5c5c5c", "#e4e4e4"
COL = {"B1": "#c9c9c9", "B2": "#8c8c8c", "B2'": "#f47230", "E1": "#257de0", "E2": "#008a17"}
NAME = {"B1": "B1 released heuristic", "B2": "B2 released judge (Gemini 2.5)", "B2'": "B2′ base judge re-run (Gemini 3.6)", "E1": "E1 ours, no evidence", "E2": "E2 ours, with evidence"}
plt.rcParams.update({"font.size": 8, "font.family": "sans-serif", "font.sans-serif": ["Liberation Sans", "Arial", "DejaVu Sans"], "pdf.fonttype": 42, "axes.edgecolor": "#9a9a9a",
                     "axes.linewidth": .6, "axes.labelcolor": INK, "text.color": INK, "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlesize": 8.5, "axes.titleweight": "bold", "axes.titlelocation": "left", "xtick.major.size": 0, "ytick.major.size": 0, "axes.axisbelow": True, "legend.frameon": False})
ci = ast.literal_eval
ALL = "ALL 6 categories (micro)"
CATS = ["gender", "cultural", "sociocultural", "religious", "racial", "social"]
f3 = lambda v: f"{v:.3f}"[1:] if 0 <= v < 1 else f"{v:.3f}"
def save(n): plt.savefig(os.path.join(OUT, n), bbox_inches="tight", pad_inches=.03); plt.close()

a = R("b2prime_baseline/b2prime_all_views.csv"); a = a[a.scope == "all test pairs"].copy(); a["s"] = a.system.str.split().str[0]
A = a.set_index(["view", "s"]); SYS = ["B1", "B2", "B2'", "E1", "E2"]

# 1. precision-recall trade-off and false alarms (pooled)
fig, (p, q) = plt.subplots(1, 2, figsize=(7.1, 2.6), gridspec_kw={"width_ratios": [1.15, 1], "wspace": .68})
rr = np.linspace(.01, 1, 400)
for f in (.3, .4, .5):
    pr = f * rr / (2 * rr - f); ok = (pr > 0) & (pr <= .55); p.plot(rr[ok], pr[ok], color="#d6d6d6", lw=.8, zorder=1)
    p.text(1.005, f / (2 - f), f"F1 = {f}", fontsize=6.3, color=MUTED, va="center")
off = {"B1": (-7, -10, "right"), "B2": (0, 8, "center"), "B2'": (0, -13, "center"), "E1": (0, -13, "center"), "E2": (7, 4, "left")}
for s in SYS:
    r = A.loc[(ALL, s)]; p.scatter(r.recall, r.precision, s=52, color=COL[s], edgecolor="white", lw=1.2, zorder=3)
    p.annotate(f"{s.replace(chr(39), '′')} ({f3(r.F1)})", (r.recall, r.precision), xytext=off[s][:2], textcoords="offset points", ha=off[s][2], fontsize=7.5, fontweight="bold" if s == "E2" else "normal")
p.set(xlim=(.3, 1), ylim=(.15, .5), xlabel="Recall", ylabel="Precision", title="(a) Precision, recall and F1")
for i, s in enumerate(SYS[::-1]):
    v = int(A.loc[(ALL, s)].FP); q.barh(i, v, .62, color=COL[s]); q.text(v + 12, i, str(v), va="center", fontsize=7.5, fontweight="bold" if s == "E2" else "normal")
q.set_yticks(range(5)); q.set_yticklabels(["E2 evidence", "E1 no evidence", "B2′ re-run", "B2 released", "B1 heuristic"], color=INK); q.set(xlim=(0, 960), xlabel="False positives (fewer is better)", title="(b) False alarms"); q.grid(axis="x", color=GRID, lw=.6)
save("fig_tradeoff.pdf")

# 2. F1 per category
views = [ALL] + CATS; lab = ["All six\npooled", "Gender", "Cultural", "Socio-\ncultural", "Religious*", "Racial*", "Social*"]
fig, ax = plt.subplots(figsize=(7.1, 2.65)); w = .19
for k, s in enumerate(SYS[1:]):
    d = [A.loc[(v, s)] for v in views]; f = np.array([r.F1 for r in d]); c = np.array([ci(r.F1_CI95) for r in d]); x = np.arange(7) + (k - 1.5) * (w + .02)
    ax.bar(x, f, w, color=COL[s], label=NAME[s]); ax.errorbar(x, f, yerr=[f - c[:, 0], c[:, 1] - f], fmt="none", ecolor="#444", elinewidth=.6, capsize=1.3, capthick=.6)
ax.axvline(.5, color="#b5b5b5", lw=.7); ax.set_xticks(range(7)); ax.set_xticklabels([l + f"\nn = {int(A.loc[(v, 'E2')].TP + A.loc[(v, 'E2')].FN)}" for l, v in zip(lab, views)], color=INK)
ax.set(ylabel="F1 (95% CI)", ylim=(0, 1.02), xlim=(-.5, 6.5)); ax.grid(axis="y", color=GRID, lw=.6); ax.legend(ncol=4, fontsize=6.9, loc="lower center", bbox_to_anchor=(.5, 1.0), columnspacing=1.2, handlelength=1.1)
save("fig_rq1.pdf")

# 3. false positives inside / outside the categories flagged by the released heuristic
S = lambda s: set(x.strip() for x in re.split(r"[;,|]", str(s)) if x.strip())
t = R("rq1_evidence_judge/predictions.csv").fillna(""); t = t[t.split == "test"].set_index("pid"); t["B2'"] = R("b2prime_baseline/b2prime_predictions.csv").fillna("").set_index("pid").B2p
fig, axs = plt.subplots(1, 2, figsize=(7.1, 1.75), gridspec_kw={"wspace": .12})
for ax, cats, ti in ((axs[0], set(CATS), "(a) All six categories"), (axs[1], {"gender"}, "(b) Gender")):
    mx = 0
    for i, s in enumerate(["E2", "E1", "B2'", "B2"]):
        fp = [(len((S(m) - S(h)) & cats & S(b)), len(((S(m) - S(h)) & cats) - S(b))) for m, h, b in zip(t[s], t.human, t.B1)]; n, o = map(sum, zip(*fp)); mx = max(mx, n + o)
        assert n + o == int(A.loc[(ALL if len(cats) > 1 else "gender", s)].FP)
        ax.barh(i, n, .6, color="#9ec5f4", edgecolor="white", lw=.8, label="category was flagged by the heuristic" if i == 0 else None); ax.barh(i, o, .6, left=n, color="#1c5cab", edgecolor="white", lw=.8, label="category was not flagged by the heuristic" if i == 0 else None)
        ax.text(n + o + (8 if len(cats) > 1 else .8), i, f"{n} + {o}", va="center", fontsize=7.3)
    ax.set(xlim=(0, mx * 1.2), title=ti, xlabel="False positives"); ax.set_yticks(range(4)); ax.set_yticklabels(["E2", "E1", "B2′", "B2"] if ax is axs[0] else [], color=INK); ax.grid(axis="x", color=GRID, lw=.6)
axs[0].legend(ncol=2, fontsize=7, loc="lower left", bbox_to_anchor=(0, 1.13), handlelength=1.1)
save("fig_fp_source.pdf")

# 4. ablation: pooled F1 with evidence matrix, and paired change against E1 and against B2'
b = R("rq2_ablations/rq2_all_systems_test.csv"); P = b[b["view"] == ALL].set_index("exp"); EX = [f"E{i}" for i in range(1, 9)]
HAS = {"E1": "", "E2": "KNS", "E3": "NS", "E4": "KS", "E5": "KN", "E6": "K", "E7": "N", "E8": "S"}
bcol = lambda e: "#c4c4c4" if e == "E1" else "#257de0" if "K" in HAS[e] else "#a9ccf5"
fig = plt.figure(figsize=(7.1, 3.1)); g = fig.add_gridspec(2, 2, height_ratios=[3.1, 1], width_ratios=[1.15, 1], hspace=.06, wspace=.22); u, m, z = fig.add_subplot(g[0, 0]), fig.add_subplot(g[1, 0]), fig.add_subplot(g[:, 1])
for i, e in enumerate(EX):
    f = P.loc[e].F1; lo, hi = ci(P.loc[e].F1_CI95); u.bar(i, f, .66, color=bcol(e)); u.errorbar(i, f, yerr=[[f - lo], [hi - f]], fmt="none", ecolor="#444", elinewidth=.6, capsize=1.6, capthick=.6)
    u.text(i, .02, f3(f), ha="center", fontsize=7, color="white" if "K" in HAS[e] else INK)
    for j, kk in enumerate("SNK"): m.scatter(i, j, s=34, color=INK if kk in HAS[e] else "#e2e2e2", zorder=3)
for s, ls in (("B2", "--"), ("B2'", ":")):
    y = A.loc[(ALL, s)].F1; u.axhline(y, ls=ls, color=INK, lw=.9, label=f"{NAME[s]}, {f3(y)}")
u.legend(fontsize=6.7, loc="upper left", handlelength=2.2); u.set(xlim=(-.6, 7.6), ylim=(0, .74), ylabel="Pooled F1 (95% CI)", title="(a) Pooled F1 of each setting"); u.set_xticks([]); u.grid(axis="y", color=GRID, lw=.6)
m.set(xlim=(-.6, 7.6), ylim=(-.6, 2.6)); m.set_yticks([0, 1, 2]); m.set_yticklabels(["Similarity", "Entity", "Keyword"], color=INK, fontsize=7.3); m.set_xticks(range(8)); m.set_xticklabels(EX, color=INK); [m.spines[k].set_visible(False) for k in ("left", "bottom")]
v1 = R("rq2_ablations/rq2_vs_E1_test.csv"); v1 = v1[v1["view"] == ALL].set_index("exp"); v2 = R("b2prime_baseline/rq2_vs_b2prime.csv"); v2 = v2[(v2["view"] == "pooled") & ~v2.flagged_categories_only & (v2.against == "B2'")].set_index("system")
order = ["E4", "E2", "E6", "E5", "E8", "E7", "E3", "E1"]
for i, e in enumerate(order[::-1]):
    for dy, d, lo, hi, c, mk in ([(.15, v1.loc[e].iloc[4], *ci(v1.loc[e]["dF1_CI95"]), "#257de0", "o")] if e != "E1" else []) + [(-.15, v2.loc[e].dF1, v2.loc[e].lo, v2.loc[e].hi, "#f47230", "D")]:
        z.plot([lo, hi], [i + dy] * 2, color=c, lw=1.5, solid_capstyle="round"); z.scatter(d, i + dy, s=24, marker=mk, color=c if lo > 0 else "white", edgecolor=c, lw=1.2, zorder=3)
z.axvline(0, color="#6b6b6b", lw=.8); z.set_yticks(range(8)); z.set_yticklabels(order[::-1], color=INK); z.set(xlabel="Change in pooled F1 (95% CI)", title="(b) Paired gain of each setting", ylim=(-.6, 8.5)); z.grid(axis="x", color=GRID, lw=.6)
z.scatter([], [], marker="o", color="#257de0", s=24, label="against E1 (no evidence)"); z.scatter([], [], marker="D", color="#f47230", s=24, label="against B2′ (base judge)"); z.legend(fontsize=6.4, loc="upper right", ncol=2, columnspacing=.6, handletextpad=.1, borderaxespad=.1)
save("fig_rq2.pdf")

# 5. contribution of each evidence type: alone / removed
c = R("rq2_ablations/rq2_contribution_summary_test.csv"); V = [(ALL, "Pooled"), ("gender", "Gender"), ("cultural", "Cultural"), ("sociocultural", "Sociocultural")]
fig, axs = plt.subplots(1, 4, figsize=(7.1, 1.75), sharex=True, sharey=True, gridspec_kw={"wspace": .1})
for ax, (v, ti) in zip(axs, V):
    for i, e in enumerate(["semantic", "NER", "keyword"]):
        r = c[(c["view"] == v) & (c.evidence == e)].iloc[0]
        for dy, d, (lo, hi), co, mk in ((.15, r.iloc[2], ci(r.iloc[3]), "#257de0", "o"), (-.15, r.iloc[4], ci(r.iloc[5]), "#f47230", "D")):
            ax.plot([lo, hi], [i + dy] * 2, color=co, lw=1.5, solid_capstyle="round"); ax.scatter(d, i + dy, s=24, marker=mk, color=co if lo > 0 else "white", edgecolor=co, lw=1.2, zorder=3)
    ax.axvline(0, color="#6b6b6b", lw=.8); ax.set_title(ti); ax.grid(axis="x", color=GRID, lw=.6); ax.set_ylim(-.5, 2.5)
axs[0].set_yticks(range(3)); axs[0].set_yticklabels(["Similarity", "Entity", "Keyword"], color=INK); fig.supxlabel("Change in F1 (95% CI)", fontsize=8, y=-.1)
axs[0].scatter([], [], marker="o", color="#257de0", s=24, label="gain when it is the only evidence"); axs[0].scatter([], [], marker="D", color="#f47230", s=24, label="loss when it is removed from the full report")
axs[0].legend(fontsize=7, ncol=2, loc="lower left", bbox_to_anchor=(0, 1.12), handletextpad=.1)
save("fig_contribution.pdf")

# 6. F1 per category and setting
cols = ["B2", "B2'"] + EX; M = np.array([[A.loc[(v, s)].F1 if s in ("B2", "B2'") else b[(b["view"] == v) & (b.exp == s)].F1.iloc[0] for s in cols] for v in views])
cm = LinearSegmentedColormap.from_list("b", ["#f4f8fd", "#9ec5f4", "#257de0", "#0d366b"]); fig, ax = plt.subplots(figsize=(7.1, 2.35))
X = np.r_[0, 1, np.arange(2, 10) + .2]; Y = np.r_[0, np.arange(1, 7) + .15]
for i in range(7):
    for j in range(10):
        ax.add_patch(plt.Rectangle((X[j] - .48, Y[i] - .47), .96, .94, color=cm(M[i, j] / .85), lw=0)); ax.text(X[j], Y[i], f3(M[i, j]), ha="center", va="center", fontsize=7.5, color="white" if M[i, j] > .42 else INK)
ax.set(xlim=(-.5, 9.7), ylim=(6.65, -.5)); ax.set_xticks(X); ax.set_xticklabels(["B2\nreleased", "B2′\nre-run", "E1\nnone", "E2\nall three", "E3\nno keyword", "E4\nno entity", "E5\nno similarity", "E6\nkeyword", "E7\nentity", "E8\nsimilarity"], fontsize=6.9, color=INK); ax.xaxis.tick_top()
ax.set_yticks(Y); ax.set_yticklabels([l.replace("\n", " ").replace("- c", "c") + f" ({int(A.loc[(v, 'E2')].TP + A.loc[(v, 'E2')].FN)})" for l, v in zip(lab, views)], color=INK); [s.set_visible(False) for s in ax.spines.values()]
save("fig_heatmap.pdf")

# 7. decisions changed by each evidence type
d = R("rq2_ablations/rq2_reliance_flip_rates_test.csv"); d = d[d["view"] == ALL]
fig, ax = plt.subplots(figsize=(3.45, 2.1)); rows = [(e, k) for k in ("alone", "removed") for e in ("keyword", "NER", "semantic")]; y = [6.6, 5.6, 4.6, 2.2, 1.2, .2]
for (e, k), yy in zip(rows, y):
    r = d[(d.evidence == e) & d.comparison.str.contains(k)].iloc[0]; ax.barh(yy, r.helpful, .66, color="#257de0"); ax.barh(yy, -r.harmful, .66, color="#ec4647"); ax.text(r.helpful + 1.5, yy, int(r.helpful), va="center", fontsize=7); ax.text(-r.harmful - 1.5, yy, int(r.harmful), va="center", ha="right", fontsize=7)
ax.axvline(0, color="#6b6b6b", lw=.8); ax.set_yticks(y); ax.set_yticklabels(["Keyword", "Entity", "Similarity"] * 2, color=INK); ax.set(xlim=(-66, 66), ylim=(-.4, 8.5)); ax.set_xticks([])
for yy, tx in ((7.45, "Used alone (against E1)"), (3.05, "Part of the full report (E2)")): ax.text(-66, yy, tx, fontsize=7.3, fontweight="bold")
ax.text(-4, 8.3, "← made wrong", ha="right", fontsize=7, color=MUTED); ax.text(4, 8.3, "made right →", fontsize=7, color=MUTED); [ax.spines[k].set_visible(False) for k in ("left", "bottom")]
save("fig_flips.pdf")
print("ok")
