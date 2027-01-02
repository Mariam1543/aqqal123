"""Scores the filled audit sheets (point T6). Usage: python3 tools/score_audit.py sheet1.xlsx sheet2.xlsx
Released labels are not changed. 'unsure' counts as its own answer for kappa and as 'not confirmed' below."""
import sys, math
import pandas as pd
C = ["gender", "cultural", "religious", "racial", "sociocultural", "social"]
K = pd.read_csv("review_response/audit/audit_key.csv", keep_default_na=False).set_index("item")
def load(p):
    d = pd.read_excel(p, sheet_name="Pairs", keep_default_na=False).set_index("item").loc[K.index, C].apply(lambda s: s.astype(str).str.strip().str.lower())
    bad = (~d.isin(["yes", "no", "unsure"])).sum().sum(); assert bad == 0, f"{p}: {bad} empty or wrong cells"
    return d
a, b = load(sys.argv[1]), load(sys.argv[2])
def kappa(x, y):
    po = (x == y).mean(); pe = sum((x == v).mean() * (y == v).mean() for v in ("yes", "no", "unsure")); return po, (po - pe) / (1 - pe) if pe < 1 else float("nan")
def wilson(k, n, z=1.96):
    p = k / n; m = (p + z * z / (2 * n)) / (1 + z * z / n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n); return f"{k}/{n} = {p:.2f} (95% CI {m - h:.2f} to {m + h:.2f})"
print("agreement between the two annotators (share, kappa)")
for c in C: print(f"  {c}: {kappa(a[c], b[c])[0]:.2f}, {kappa(a[c], b[c])[1]:.2f}")
fl = lambda d: pd.concat([d[c] for c in C], ignore_index=True)
print("  all six: %.2f, %.2f" % kappa(fl(a), fl(b)))
def line(txt, st, c, v):
    i = K.index[K.stratum.str.startswith(st)]; x, y = a.loc[i, c] == v, b.loc[i, c] == v
    print(f"{txt}\n    both: {wilson((x & y).sum(), len(i))} | annotators disagree or unsure: {(x != y).sum()}")
line("A. gender flags of E2 that the released label calls 'no': annotators say gender (possible gap in the label)", "A", "gender", "yes")
line("B. sociocultural labels missed by E2: annotators say no (possible extra label)", "B", "sociocultural", "no")
line("C. religious labels missed by E2: annotators say no", "C", "religious", "no")
line("D. control, gender by label and E2: annotators say gender", "D", "gender", "yes")
i = K.index[K.stratum.str.startswith("E")]; print("E. control, no label: both annotators give no 'yes':", wilson(int(((a.loc[i] != "yes").all(axis=1) & (b.loc[i] != "yes").all(axis=1)).sum()), len(i)))
