"""Short point-wise response to the supervisor (all text black). Numbers from POINTS_RECORD.md."""
import os, subprocess
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
HERE = os.path.dirname(os.path.abspath(__file__)); K = RGBColor(0, 0, 0)
d = Document()
for s in d.sections:
    s.left_margin = s.right_margin = Cm(1.9); s.top_margin = s.bottom_margin = Cm(1.4)
for n in ("Normal", "Title", "Heading 1", "Heading 2"):
    st = d.styles[n]; st.font.name = "Calibri"; st.font.color.rgb = K
    rf = st.element.get_or_add_rPr().get_or_add_rFonts()
    for a in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"): rf.attrib.pop(qn("w:" + a), None)
d.styles["Normal"].font.size = Pt(10.3); d.styles["Heading 1"].font.size = Pt(13); d.styles["Heading 2"].font.size = Pt(11.5)

def para(text="", bold=None, after=4):
    p = d.add_paragraph(); p.paragraph_format.space_after = Pt(after)
    if bold: p.add_run(bold + " ").bold = True
    p.add_run(text); return p

import pandas as pd
R = lambda f: pd.read_csv(os.path.join(HERE, "..", "results", f))
f3 = lambda v: f"{float(v):.3f}"
def table(headers, rows, widths, cap=None):
    if cap: para(cap, "Results:", 2)
    t = d.add_table(rows=1, cols=len(headers)); t.style = "Table Grid"; t.autofit = False
    for i, row in enumerate([headers] + rows):
        cells = t.rows[0].cells if i == 0 else t.add_row().cells
        for j, v in enumerate(row):
            cells[j].width = Cm(widths[j]); cells[j].text = ""; r = cells[j].paragraphs[0].add_run(str(v)); r.font.size = Pt(9); r.bold = (i == 0)
    for j, w in enumerate(widths): t.columns[j].width = Cm(w)
    d.add_paragraph().paragraph_format.space_after = Pt(0)

def t2():
    table(["System (811 flagged pairs)", "Pooled F1", "Gender F1", "False positives"],
          [["B2 released judge", "0.383", "0.820", "494"], ["B2′ base prompt, our model", "0.364", "0.729", "397"], ["E1 no evidence", "0.428", "0.710", "178"], ["E2 with evidence", "0.478", "0.746", "167"]], [7, 3, 3, 3.5], "Same operating regime for all systems.")
    q = R("flagged_regime/flagged_regime_rq2_run.csv"); q = q[q["view"] == "pooled"]
    name = {"B2p vs B2": "Model only (B2 to B2′)", "E1 vs B2p": "Prompt and source (B2′ to E1)", "E2 vs E1": "Evidence only (E1 to E2)", "E2 vs B2": "All changes (B2 to E2)"}
    table(["What changes", "Change in F1", "95% CI"], [[name[r.comparison], f"{r.dF1:+.3f}", r.CI95] for r in q.itertuples()], [8, 3.5, 5])

def t3():
    q = R("rq2_ablations/rq2_equivalence_tests.csv")
    keep = ["entity alone", "entity inside", "semantic inside", "gender", "cultural:"]
    rows = [[r.claim, f"{r.dF1:+.3f}", r.CI95, f3(r["_4"])] if False else None for r in []]
    rows = [[c[0].upper() + c[1:].replace(" - ", " − "), f"{d_:+.3f}", ci, f3(m)] for c, d_, ci, m in zip(q.claim, q.dF1, q.CI95, q["smallest margin that passes"]) if any(c.startswith(k) for k in keep)]
    table(["Claim", "Change in F1", "95% CI", "Smallest margin that passes"], rows, [7.5, 2.5, 3.5, 3], "Two one-sided tests.")

def t4():
    q = R("rq2_ablations/rq2_holm.csv"); q = q[q.comparison.str.endswith("vs E1")]
    table(["Against E1", "Change in F1", "McNemar p (Holm)", "F1 test p (Holm)"],
          [[r.comparison.split()[0], f"{r.dF1:+.3f}", "<0.001" if r.p_mcnemar_holm14 < .001 else f3(r.p_mcnemar_holm14), f3(r.p_boot_F1_holm14)] for r in q.itertuples()], [4.5, 4, 4, 4], "Holm-Bonferroni over 14 tests.")
    m = R("rq2_ablations/macro_f1.csv"); m = m[m.run == "RQ2 run"]
    nm = {"B1": "B1 released heuristic", "B2": "B2 released judge", "B2p": "B2′", "E1": "E1 no evidence", "E2": "E2 with evidence"}
    table(["System", "Micro-F1", "Macro-F1 (6)", "Macro-F1 (4)"], [[nm[r.system], f3(r.micro), f3(r.macro6), f3(r.macro4)] for r in m.itertuples() if r.system in nm], [6.5, 3.3, 3.3, 3.3])

def t5():
    table(["Change in F1", "Five categories with a list", "Sociocultural (no list)"],
          [["Keyword alone", "+0.050", "−0.019"], ["Entity alone", "+0.028", "+0.027"], ["Keyword in full report", "+0.048", "+0.032"], ["Entity in full report", "+0.001", "+0.062"], ["Full report (E2 − E1)", "+0.061", "+0.066"]], [6.5, 5, 5])

def t6():
    table(["Sampling stratum", "Pairs", "Human labels", "F1 E1", "F1 E2"],
          [["Heuristic and base judge flag", "606", "224", "0.438", "0.487"], ["Only heuristic flags", "205", "13", "0.118", "0.222"], ["Neither flags", "199", "0", "18 false positives", "16 false positives"]], [6, 1.8, 2.5, 3.2, 3.2], "Results per stratum (test part).")

def t7():
    q = R("rq2_ablations/two_runs_e1_e2.csv")
    rows = [[r["view"], f"{f3(r['E1 run1'])} / {f3(r['E1 run2'])}", f"{f3(r['E2 run1'])} / {f3(r['E2 run2'])}", f"{r['mean E2-E1']:+.3f}", r["CI95 of mean"]]
            for _, r in q.iterrows() if r["view"] in ("pooled", "gender", "cultural", "religious", "sociocultural")]
    table(["F1", "E1 run 1 / run 2", "E2 run 1 / run 2", "Mean gain", "95% CI"], rows, [3.5, 3.5, 3.5, 2.3, 3.7], "Both full runs of E1 and E2.")

def t8():
    q = R("cost_tokens_latency.csv"); q = q[q.system.isin(["E1", "E2", "E4", "E6", "B2'"])]
    table(["System", "Input tokens", "Output tokens (with thinking)", "USD per 1,000 calls", "Seconds per call (estimate)"],
          [[r.system, int(r["in"]) if False else int(r[4]), int(r[6]), f"{r[8]:.2f}", r[9]] for r in []] or
          [[a, int(b), int(c), f"{e:.2f}", f] for a, b, c, e, f in zip(q.system, q["in"], q.out_incl_thinking, q.usd_per_1000_calls, q.latency_s_est)], [2.5, 2.7, 4.5, 3.2, 3.6])

def s4():
    q = R("simple_baselines/simple_baselines_scores.csv")
    table(["System", "Pooled F1", "False positives", "Macro-F1 (4)"],
          [[{"rules: keyword": "Keyword rule only", "LR on KW+NER+SEM (dev-trained)": "Logistic regression"}.get(r.system, r.system), f3(r.micro_F1), int(r.FP), f3(r.macro4)] for r in q.itertuples() if r.system in ("B2 released judge", "rules: keyword", "LR on KW+NER+SEM (dev-trained)", "E1 no evidence", "E2 evidence in the prompt", "E1 gated by keyword or entity", "E2 gated by keyword or entity")], [7.5, 3, 3, 3], "Simple baselines on the same signals.")

def point(title, comment, response, status, results=None):
    d.add_heading(title, 2)
    para(comment, "Comment:", 2); para(response, "Response:", 2)
    if results: results()
    para(status, "Status:", 6)

h = d.add_paragraph(); r = h.add_run("Response to the Review Report"); r.bold = True; r.font.size = Pt(16)
para("Paper: Evidence-Guided LLM-as-a-Judge for Translation-Bias Detection. Student: Mariam Zahid (25i-7610). Supervisor: Dr. Basharat Hussain.", after=8)
para("Dear Sir, thank you for the review. Our point-wise response is below. The analyses are complete except T1. The paper text is being revised to include these changes.")

d.add_heading("Technical points", 1)
point("T1. Second judge model", "All experiments use a single judge.",
      "We chose the open-weight model Qwen3-32B and run E1, E2, E4, E6 and the base-prompt baseline (B2′) with the same prompt and test pairs, with repeated runs. The success criterion was fixed before the run: E2 above E1 and above B2′.",
      "Currently running. It will take about one day. The results will be reported as they come out.")
point("T2. Comparison with the released judge is confounded", "Model, prompt, source sentence and filtering all differ.",
      "We scored all systems on the 811 test pairs flagged by the base heuristic: released judge 0.383, E1 0.428, E2 0.478 (pooled F1). Gemini 2.5 Flash is not available to us, so B2′ (base prompt, our model) isolates the model: 0.364. Causal claims are limited to E2 against E1. For gender, E2 stays below the released judge (0.746 against 0.820).",
      "Analysis done. To be updated in the paper.", t2)
point("T3. No equivalence tests", "“No effect” claims are not supported.",
      "We ran two one-sided tests. Equivalence holds from a margin of 0.034 F1 for entity evidence alone, 0.025 for entity evidence in the full report and 0.028 for semantic evidence in the full report. All “adds nothing” statements are softened.",
      "Analysis done. To be updated in the paper.", t3)
point("T4. Multiple comparisons and macro-F1", "No correction and no macro-F1.",
      "After Holm-Bonferroni over 14 comparisons, E2 against E1 stays significant (McNemar p = 0.035; F1 difference p = 0.026). Macro-F1 over six categories rises from 0.234 to 0.273, and over four categories from 0.351 to 0.409. The released judge is higher in macro-F1 (0.475 and 0.469), and we state this.",
      "Analysis done. To be updated in the paper.", t4)
point("T5. Sociocultural keyword list and NER", "The keyword and entity conclusion may come from missing rules.",
      "We report the five categories with a keyword list separately from sociocultural. There, keyword evidence alone adds 0.050 F1 and entity evidence 0.028, and the difference between them is not clear. For sociocultural cases entity evidence helps (0.062). A stronger NER model was not tested and is named as a limitation.",
      "Analysis done (second option of the comment). To be updated in the paper.", t5)
point("T6. Dataset selection and label noise", "Non-random sample, no inter-annotator agreement, audit required.",
      "The base paper reports two annotators and an adjudicator but no agreement value. We could not do the blind audit because we have no annotators. We report results per sampling stratum and define a false positive as a disagreement with the released label.",
      "Audit not done; stated as a limitation.", t6)
point("T7. Inconsistent numbers", "RQ1 and RQ2 use different runs; table errors.",
      "E1 and E2 were run twice. All tables will use one run, the one with all eight experiments (E1 0.414, E2 0.464), and both runs are reported. We checked the table values against the saved results and found no wrong value.",
      "Tables of RQ1 and Fig. 3 prepared with the new numbers. Remaining text to be updated.", t7)
point("T8. Cost, tokens and latency", "Not reported.",
      "The evidence report raises the estimated cost from 3.22 to 3.46 USD per 1,000 pairs (7%) at list prices. Latency is about 5 seconds per call, estimated from the saved finish times.",
      "Analysis done. Table to be added to the paper.", t8)
d.add_heading("Structural and scientific points", 1)
point("S1. Narrow scope", "Claims about multilingual detection are too broad.",
      "We narrow the title, abstract and introduction to the Translation Tangles benchmark (11 languages into English).",
      "New title: “Evidence-Guided LLM-as-a-Judge for Translation-Bias Detection: A Controlled Study on the Translation Tangles Benchmark”. New abstract prepared.")
point("S2. Missing sections", "No Conclusion, Limitations or Data Availability.",
      "We add a Conclusion, a Limitations section and a Data and Code Availability statement.",
      "Conclusion and Limitations written. Availability statement to be added.")
point("S3. Thesis text and duplicated sections", "Proposal-defence text and repeated ablation results.",
      "We remove all proposal-defence and panel text, merge the ablation section into RQ2 and reduce the tables to about eight.",
      "To be updated in the paper.")
point("S4. Related work and simple baseline", "Unrelated surveys; no non-LLM baseline.",
      "We added baselines on the same signals. A keyword rule (0.652) and logistic regression (0.638) have a higher pooled F1 than our judge (0.464), but find no cultural or sociocultural case. With the rules used as a filter, evidence still helps (0.560 against 0.514). We therefore claim only that evidence improves the LLM judge. Unrelated surveys will be removed from Section II.",
      "Baselines done. Section II to be updated. We would like your advice on this result.", s4)
out = os.path.join(HERE, "Response_to_Sir_MariamZahid.docx"); d.save(out)
subprocess.run(["soffice", "--headless", "--convert-to", "pdf", out, "--outdir", HERE], check=True, capture_output=True)
