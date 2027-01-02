"""Builds notebooks/13_simple_baselines.ipynb (point S4): logistic regression and rule gates on the KW, NER and SEM features."""
import json, base64, zlib
nb = json.load(open("notebooks/06_rq1_final.ipynb")); src = lambda i: "".join(nb["cells"][i]["source"])
emb = base64.b64encode(zlib.compress(open("results/rq2_ablations/rq2_predictions_test.csv", "rb").read(), 9)).decode()
md0 = """# Simple baselines without evidence in the prompt (review point S4)

**No API key, no GPU.** Input: `translation_tangles_dataset.csv`. Internet On (only if spaCy's small model has to be installed).
Split, keyword lists, entity rules and similarity are copied unchanged from notebook 06. The saved answers of the judge (RQ2 run) are embedded.

**Written before any score of these baselines on exact features was seen**
* **LR:** one logistic regression over all pair-category decisions. Features: category, new keyword of this category, listed keyword that disappeared, new entity mapped to this category, similarity, and the first two crossed with the category. scikit-learn default regularisation (C = 1), no class weights. Trained on the 429 **development** pairs only.
* **Threshold:** one value for all categories, the one with the best pooled F1 in grouped 5-fold cross-validation on the development part.
* **Gates (no training):** keep a category of E1 (or E2) only if the rules point to it: keyword only, or keyword or entity.
* The gate with the *released* flags was already looked at in Thesis 1, after the test results were known. Gates are therefore post hoc.
* A model that learns from E1's answers as well cannot be trained, because E1 was never run on the development part.

Whatever comes out is reported, also if a simple baseline is better than E2."""
c0 = '''import os, re, sys, json, glob, math, subprocess, importlib, io, base64, zlib
from importlib import metadata
from pathlib import Path
import numpy as np
import pandas as pd
IN_DIR = os.environ.get("TT_INPUT", "/kaggle/input"); OUT_DIR = os.environ.get("TT_OUT", "/kaggle/working"); os.makedirs(OUT_DIR, exist_ok=True)
CATS = ["gender", "cultural", "religious", "racial", "sociocultural", "social"]; PRIMARY = "gender"; SEED = 42; DEV_FRACTION = 0.30'''
c5 = '''S = lambda x: set(x.split(";")) - {""}
ANS = pd.read_csv(io.StringIO(zlib.decompress(base64.b64decode("''' + emb + '''")).decode()), keep_default_na=False).set_index("pid")
TE, DV = D[D.split == "test"].reset_index(drop=True), D[D.split == "dev"].reset_index(drop=True)
assert list(TE.pid) == list(ANS.index) and all(set(h) == S(x) for h, x in zip(TE.H, ANS.human)), "split or labels differ from the saved run"
n = len(CATS)


def features(df):
    X = []
    for p in df.pid:
        e = EV[p]
        for i, c in enumerate(CATS):
            k = e["kw"].get(c, {"ref": [], "trans": [], "new": []})
            new, gone = float(bool(k["new"])), float(bool(set(k["ref"]) - set(k["trans"]))); ent = float(any(c in NER_MAP[l] for _, l in e["ner"]))
            one = np.eye(n)[i]
            X.append(np.r_[one, new, gone, ent, e["sem"], one * new, one * ent])
    return np.array(X)


Y = lambda df: np.array([[c in h for c in CATS] for h in df.H])
def counts(P, H, g, G):
    out = np.zeros((G, n, 3)); np.add.at(out, g, np.stack([P & H, P & ~H, ~P & H], -1)); return out
f1 = lambda c: 2 * c[..., 0] / np.maximum(1e-12, 2 * c[..., 0] + c[..., 1] + c[..., 2])
micro = lambda c: f1(c.sum(-2)); macro6 = lambda c: f1(c).mean(-1); macro4 = lambda c: f1(c[..., [0, 1, 2, 4], :]).mean(-1)'''
c6 = '''from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
XD, YD, XT = features(DV), Y(DV), features(TE); yd = YD.ravel(); gd = np.repeat(DV.grp.to_numpy(), n)
new_lr = lambda: LogisticRegression(max_iter=5000)
oof = np.zeros(len(yd))
for a, b in GroupKFold(5).split(XD, yd, gd):
    oof[b] = new_lr().fit(XD[a], yd[a]).predict_proba(XD[b])[:, 1]
grid = np.round(np.arange(0.05, 0.96, 0.01), 2)
cv = [2 * ((oof >= t) & yd).sum() / max(1, (oof >= t).sum() + yd.sum()) for t in grid]
TH = float(grid[int(np.argmax(cv))]); LR = new_lr().fit(XD, yd)
P_LR = (LR.predict_proba(XT)[:, 1] >= TH).reshape(-1, n)
print("development positives per category:", dict(zip(CATS, YD.sum(0).tolist())), "| threshold", TH, "| cross-validated pooled F1 on dev %.3f" % max(cv))'''
c7 = '''mat = lambda sets: np.array([[c in s for c in CATS] for s in sets])
KW = mat(D.loc[TE.pid, "ev_kw_cats"]); RU = KW | mat(D.loc[TE.pid, "ev_ner_cats"]); E1, E2 = mat(ANS.E1.map(S)), mat(ANS.E2.map(S))
SYS = {"B1 released heuristic": mat(TE.B1), "B2 released judge": mat(TE.B2), "rules: keyword": KW, "rules: keyword or entity": RU, "LR on KW+NER+SEM (dev-trained)": P_LR, "E1 no evidence": E1,
       "E1 gated by keyword": E1 & KW, "E1 gated by keyword or entity": E1 & RU, "E2 evidence in the prompt": E2, "E2 gated by keyword or entity": E2 & RU}
H = Y(TE); gs = sorted(D.grp.unique()); G = len(gs); gi = TE.grp.map({g: i for i, g in enumerate(gs)}).to_numpy()
IDX = np.random.default_rng(SEED).integers(0, G, (2000, G)); K = {k: counts(P, H, gi, G) for k, P in SYS.items()}; BS = {k: np.array([c[i].sum(0) for i in IDX]) for k, c in K.items()}
ci = lambda v: "(%.3f, %.3f)" % tuple(np.percentile(v, [2.5, 97.5]))
rows = []
for k, c in K.items():
    t = c.sum(0); tp, fp, fn = t.sum(0)
    rows.append({"system": k, "P": tp / max(1, tp + fp), "R": tp / (tp + fn), "FP": int(fp), "micro_F1": micro(t), "CI95": ci(micro(BS[k])), "macro6": macro6(t), "macro4": macro4(t), **dict(zip(CATS, f1(t)))})
RES = pd.DataFrame(rows)
def mcnemar(a, b):
    x, y = int(((a != H) & (b == H)).sum()), int(((a == H) & (b != H)).sum()); m = x + y
    return min(1.0, 2 * sum(math.comb(m, i) for i in range(min(x, y) + 1)) / 2 ** m) if m else 1.0
E2n, E1g, E2g, LRn = "E2 evidence in the prompt", "E1 gated by keyword or entity", "E2 gated by keyword or entity", "LR on KW+NER+SEM (dev-trained)"
rows = []
for b, a in ((E2n, LRn), (E2n, "E1 gated by keyword"), (E2n, E1g), (E2g, E1g), (E2g, LRn), (E1g, "E1 no evidence")):
    r = {"comparison": f"{b}  minus  {a}"}
    for nm, f in (("micro", micro), ("macro6", macro6), ("macro4", macro4)):
        r[nm] = f(K[b].sum(0)) - f(K[a].sum(0)); r[nm + "_CI95"] = ci(f(BS[b]) - f(BS[a]))
    rows.append({**r, "mcnemar_p": mcnemar(SYS[a], SYS[b])})
CMP = pd.DataFrame(rows); pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.max_colwidth", 90)
print(RES.round(3).to_string(index=False)); print(); print(CMP.round(4).to_string(index=False))
RES.to_csv(f"{OUT_DIR}/simple_baselines_scores.csv", index=False); CMP.to_csv(f"{OUT_DIR}/simple_baselines_comparisons.csv", index=False)
json.dump({"threshold": TH, "dev_cv_micro_f1": max(cv), "coef": LR.coef_[0].round(3).tolist(), "intercept": float(LR.intercept_[0]), "spacy": spacy.__version__}, open(f"{OUT_DIR}/simple_baselines_info.json", "w"), indent=1)
print("\\nDONE. Download the three simple_baselines files and send them back.")'''
def cell(k, s, i):
    c = {"cell_type": k, "metadata": {}, "source": s.splitlines(True), "id": f"c{i}"}
    return {**c, "execution_count": None, "outputs": []} if k == "code" else c
L = [("markdown", md0), ("code", c0)] + [("code", src(i).split("\nprint(evidence_text(10")[0]) for i in (5, 7, 9, 11)] + [("code", c5), ("markdown", "## Logistic regression, trained on the development part only"), ("code", c6), ("markdown", "## Scores on the test part"), ("code", c7)]
json.dump({"cells": [cell(k, s, i) for i, (k, s) in enumerate(L)], "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}}, "nbformat": 4, "nbformat_minor": 5},
          open("notebooks/13_simple_baselines.ipynb", "w"), ensure_ascii=False, indent=1)
