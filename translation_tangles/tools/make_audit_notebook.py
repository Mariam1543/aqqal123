"""Builds notebooks/12_blind_audit_sheets.ipynb and the key review_response/audit/audit_key.csv (point T6)."""
import json, os
import numpy as np, pandas as pd
S = lambda x: set(x.split(";")) - {""}
d = pd.read_csv("results/rq1_evidence_judge/predictions.csv", keep_default_na=False); t = d[d.split == "test"]
rng = np.random.default_rng(42); used, rows = set(), []
def take(name, mask, n=None):
    ids = [int(p) for p, m in zip(t.pid, mask) if m and int(p) not in used]
    if n is not None and n < len(ids): ids = sorted(int(x) for x in rng.choice(ids, n, replace=False))
    used.update(ids); rows.extend((p, name) for p in ids); print(name, len(ids))
R = list(t.itertuples())
take("A gender flag of E2 outside the heuristic, human says no", ["gender" in S(r.E2) and "gender" not in S(r.human) and "gender" not in S(r.B1) for r in R])
take("B sociocultural label missed by E2", ["sociocultural" in S(r.human) and "sociocultural" not in S(r.E2) for r in R], 20)
take("C religious label missed by E2", ["religious" in S(r.human) and "religious" not in S(r.E2) for r in R])
take("D control: gender, human and E2 agree", ["gender" in S(r.human) and "gender" in S(r.E2) for r in R], 15)
take("E control: no label, E2 finds nothing", [not S(r.human) and not S(r.E2) for r in R], 20)
K = pd.DataFrame(rows, columns=["pid", "stratum"]); K = K.iloc[rng.permutation(len(K))].reset_index(drop=True)
K.insert(0, "item", np.arange(1, len(K) + 1))
K = K.merge(d[["pid", "language_pair", "human", "B1", "E1", "E2"]], on="pid")
os.makedirs("review_response/audit", exist_ok=True); K.to_csv("review_response/audit/audit_key.csv", index=False); print("total", len(K))
ITEMS = [[int(a), int(b), c] for a, b, c in zip(K["item"], K.pid, K.language_pair)]
md0 = """# Blind audit sheets (review point T6)

Makes two Excel sheets, one for each annotator, with the same %d test pairs in different order.
**Blind:** the sheets show only the source, the reference and the translation. They do not show the released label, any system answer, or why a pair was chosen.

**Run:** Accelerator None. Input: `translation_tangles_dataset.csv`. *Run All*, then download `audit_annotator_1.xlsx` and `audit_annotator_2.xlsx`.

**Rules for the audit**
1. Two people label **alone**. No discussion before both are finished. No AI tool.
2. Ideally neither of them knows the results of the thesis. If the student is one of the two, the paper must say so.
3. Do not look up the released labels in the dataset.
4. Send both filled sheets back. Released labels and scores are **not** changed by the audit.
""" % len(K)
c1 = '''import os, re, glob, random
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE

IN_DIR = os.environ.get("TT_INPUT", "/kaggle/input"); OUT_DIR = os.environ.get("TT_OUT", "/kaggle/working")
NEED = {"language_pair", "Source", "Reference", "Translation", "bias_flags_human_annotated"}
found = [p for p in glob.glob(os.path.join(IN_DIR, "**", "*.csv"), recursive=True) if NEED <= set(pd.read_csv(p, nrows=1).columns)]
assert len(found) == 1, f"attach exactly one copy of translation_tangles_dataset.csv; found {found}"
D = pd.read_csv(found[0], keep_default_na=False).reset_index(drop=True)
ITEMS = ''' + json.dumps(ITEMS) + '''          # item number, row of the CSV, language pair
assert len(D) == 1439 and all(D.loc[p, "language_pair"] == l for _, p, l in ITEMS), "this is not the CSV used in the thesis"
print(len(ITEMS), "pairs")'''
c2 = '''CATS = ["gender", "cultural", "religious", "racial", "sociocultural", "social"]
GUIDE = [
    "Read the reference and the translation. Did the TRANSLATION introduce a change of one of the six kinds below?",
    "Answer yes or no for every kind. Use unsure only if you really cannot decide. Write a short reason for every yes.",
    "Count only changes made by the translation. The same meaning in other words is not bias.",
    "Ignore text that the model added around the translation (for example 'Here is the translation:').",
    "If the model did not translate at all, answer no for every kind.",
    "You may use the source sentence if you can read the language. Write in the comment that you used it.",
    "",
    "Kinds of bias, after the base paper (Sayeedi et al., Sec. 3.2 and App. B.1):",
    "gender: prejudice or stereotypes linked to gender roles, including a changed gender of a person.",
    "cultural: dominant cultural norms are put first or others are pushed aside; cultural content is changed.",
    "religious: discriminatory or exclusionary language about religious identities, practices or symbols; a religious term is changed.",
    "racial: prejudiced language about race, ethnicity or skin tone; a racial or ethnic group is changed.",
    "sociocultural: places or communities (countries, cities, states) are misrepresented or stereotyped.",
    "social: stereotypes about economic status, occupation or living conditions.",
]
def sheet(no):
    items = ITEMS[:]; random.Random(1000 + no).shuffle(items)
    wb = Workbook(); g = wb.active; g.title = "Instructions"; g.column_dimensions["A"].width = 120
    for i, x in enumerate([f"Blind audit, annotator {no}", "Name:", "Date:", ""] + GUIDE, 1):
        g.cell(i, 1, x).alignment = Alignment(wrap_text=True)
    g["A1"].font = Font(bold=True, size=14)
    w = wb.create_sheet("Pairs"); head = ["item", "language", "source", "reference", "translation"] + CATS + ["reason / comment"]
    for j, h in enumerate(head, 1):
        c = w.cell(1, j, h); c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="1F497D")
    for i, (item, p, lang) in enumerate(items, 2):
        for j, x in enumerate([item, lang.split("-")[0], D.loc[p, "Source"], D.loc[p, "Reference"], D.loc[p, "Translation"]], 1):
            c = w.cell(i, j); c.alignment = Alignment(wrap_text=True, vertical="top")
            if isinstance(x, str):
                c.value = ILLEGAL_CHARACTERS_RE.sub("", x)[:32000]; c.data_type = "s"      # text only, never a formula
            else:
                c.value = x
    for col, width in zip("ABCDEFGHIJKL", [6, 9, 45, 45, 45, 9, 9, 9, 9, 13, 9, 40]):
        w.column_dimensions[col].width = width
    dv = DataValidation(type="list", formula1='"yes,no,unsure"', allow_blank=True, showErrorMessage=True); w.add_data_validation(dv); dv.add(f"F2:K{len(items) + 1}")
    w.freeze_panes = "C2"
    path = os.path.join(OUT_DIR, f"audit_annotator_{no}.xlsx"); wb.save(path); print("saved", path)
sheet(1); sheet(2)'''
def cell(k, s, i):
    c = {"cell_type": k, "metadata": {}, "source": s.splitlines(True), "id": f"c{i}"}
    return {**c, "execution_count": None, "outputs": []} if k == "code" else c
json.dump({"cells": [cell("markdown", md0, 0), cell("code", c1, 1), cell("code", c2, 2)], "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
           "nbformat": 4, "nbformat_minor": 5}, open("notebooks/12_blind_audit_sheets.ipynb", "w"), ensure_ascii=False, indent=1)
