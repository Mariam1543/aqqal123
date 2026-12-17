"""Post-hoc hybrid for RQ1 (offline, no API call). Rules were declared and compared on the DEV split only:
  H1: gender = E2 OR keyword-gender indicator;  H2: gender = keyword-gender indicator only; all other categories = E2.
Dev result chose H2 (dev gender F1 0.876 vs 0.768 for E2). This script applies H1 and H2 to the TEST split once.
The test split had already been seen for E2/E1, so this is a SECOND LOOK and must be reported as exploratory.
Inputs: dataset CSV, results/rq1_evidence_judge/predictions.csv (+split.csv). Needs spaCy only because the shared
evidence code builds NER too (not used by the rule). Run: python 07_rq1_hybrid_posthoc.py"""
import os, re, json, ast, math, numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RES = os.path.join(ROOT, "results", "rq1_evidence_judge")
CSV = os.environ["TT_DATASET_CSV"]
SRC = open(os.path.join(ROOT, "notebooks", "src", "06_rq1_final.py"), encoding="utf-8").read()
CATS = ["gender", "cultural", "religious", "racial", "sociocultural", "social"]
D = pd.read_csv(CSV, keep_default_na=False).reset_index(drop=True)
D["pid"] = np.arange(len(D))
sp = pd.read_csv(os.path.join(RES, "split.csv"))
D["split"], D["grp"] = sp["split"].values, sp["grp"].values
SYN = {"religion": "religious", "race": "racial", "culture": "cultural", "socio-cultural": "sociocultural", "socio cultural": "sociocultural"}
def P(s):
    s = str(s).strip()
    if s in ("", "Undetected"): return frozenset()
    try: v = ast.literal_eval(s)
    except Exception: return frozenset()
    return frozenset(SYN.get(re.sub(r"\s+bias$", "", str(x).strip().lower()).strip(), str(x).strip().lower()) for x in v)
D["H"] = D.bias_flags_human_annotated.map(P)
import spacy; nlp = spacy.load("en_core_web_sm"); PRIMARY = "gender"
exec(SRC[SRC.index("LEX = {"):SRC.index("def evidence_text")])      # same keyword/NER evidence code as the notebook
pr = pd.read_csv(os.path.join(RES, "predictions.csv"), keep_default_na=False).set_index("pid")
S = lambda x: frozenset(filter(None, str(x).split(";")))
for c in ("B1", "B2", "E1", "E2"):
    D[c] = D.pid.map(lambda p, c=c: S(pr.loc[p, c]))
kwg = lambda p: frozenset({"gender"}) if EV[p]["kw"]["gender"]["new"] else frozenset()
D["H1"] = [e | kwg(p) for p, e in zip(D.pid, D.E2)]
D["H2"] = [(e - {"gender"}) | kwg(p) for p, e in zip(D.pid, D.E2)]
test = D[D.split == "test"].copy()
GI = {int(g): i for i, g in enumerate(sorted(D.grp.unique()))}; D["gi"] = D.grp.map(GI); test["gi"] = test.grp.map(GI)
BOOT = np.random.default_rng(42).integers(0, len(GI), (2000, len(GI)))
def cg(sub, col, cat):
    y = sub.H.map(lambda s: cat in s).values.astype(bool); p = sub[col].map(lambda s: cat in s).values.astype(bool)
    a = np.zeros((len(GI), 4))
    for k, m in enumerate((y & p, ~y & p, y & ~p, ~y & ~p)): np.add.at(a, (sub.gi.values, k), m)
    return a
def prf(c):
    tp, fp, fn, tn = c
    return (tp / (tp + fp) if tp + fp else np.nan, tp / (tp + fn) if tp + fn else np.nan,
            2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else np.nan, (tp + tn) / (tp + fp + fn + tn))
def stack(sub, col, cats): return sum(cg(sub, col, c) for c in cats)
ci = lambda v: tuple(np.round(np.percentile(np.asarray(v)[~np.isnan(v)], [2.5, 97.5]), 3))
rows = []
for view, cats in [("ALL 6 (micro)", CATS)] + [(c, [c]) for c in CATS]:
    for name in ("B1", "B2", "E1", "E2", "H1", "H2"):
        a = stack(test, name, cats); c = a.sum(0); P_, R_, F_, A_ = prf(c)
        rows.append({"view": view, "system": name, "TP": int(c[0]), "FP": int(c[1]), "FN": int(c[2]), "TN": int(c[3]), "precision": P_, "recall": R_, "accuracy": A_, "F1": F_,
                     "F1_CI95": ci([prf(a[i].sum(0))[2] for i in BOOT])})
R = pd.DataFrame(rows); R.to_csv(os.path.join(RES, "hybrid_posthoc_test.csv"), index=False)
cmp = []
for view, cats in [("ALL 6 (micro)", CATS), ("gender", ["gender"])]:
    for a_, b_ in (("E2", "H2"), ("B2", "H2"), ("B1", "H2"), ("E2", "H1")):
        A, B = stack(test, a_, cats), stack(test, b_, cats)
        d = [prf(B[i].sum(0))[2] - prf(A[i].sum(0))[2] for i in BOOT]
        cmp.append({"view": view, "comparison": f"{b_} vs {a_}", "dF1": prf(B.sum(0))[2] - prf(A.sum(0))[2], "dF1_CI95": ci(d)})
C = pd.DataFrame(cmp); C.to_csv(os.path.join(RES, "hybrid_posthoc_comparisons.csv"), index=False)
def anyc(sub, col):
    y = sub.H.map(len).values > 0; p = sub[col].map(len).values > 0
    return int((y & p).sum()), int((~y & p).sum()), int((y & ~p).sum()), int((~y & ~p).sum())
for n in ("B2", "E2", "H2"): print("any-bias", n, anyc(test, n), "P/R/F1/Acc", [round(x, 3) for x in prf(anyc(test, n))])
pd.set_option("display.width", 250)
print(R[["view", "system", "precision", "recall", "accuracy", "F1", "F1_CI95", "FP"]].to_string(index=False, float_format=lambda x: f"{x:.3f}"))
print(C.to_string(index=False))
