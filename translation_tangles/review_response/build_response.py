"""Builds the point-wise response to the supervisor's review report (docx -> pdf)."""
import os, subprocess
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
NAVY = RGBColor(0x1F, 0x49, 0x7D)
d = Document()
for s in d.sections:
    s.left_margin = s.right_margin = Cm(2); s.top_margin = s.bottom_margin = Cm(1.8)
st = d.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(10.5)


def shade(cell, hexcol):
    tcPr = cell._tc.get_or_add_tcPr(); sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), hexcol); tcPr.append(sh)


def H(text, lvl=1):
    h = d.add_heading(text, lvl)
    for r in h.runs:
        r.font.color.rgb = NAVY; r.font.name = "Calibri"
    return h


def P(text, bold_lead=None, italic=False, after=4):
    p = d.add_paragraph(); p.paragraph_format.space_after = Pt(after)
    if bold_lead:
        r = p.add_run(bold_lead + " "); r.bold = True
    r = p.add_run(text); r.italic = italic
    return p


def B(text, lead=None):
    p = d.add_paragraph(style="List Bullet"); p.paragraph_format.space_after = Pt(2)
    if lead:
        r = p.add_run(lead + " "); r.bold = True
    p.add_run(text)


def table(headers, rows, widths):
    t = d.add_table(rows=1, cols=len(headers)); t.style = "Table Grid"; t.autofit = False
    for j, h in enumerate(headers):
        c = t.rows[0].cells[j]; c.text = ""; r = c.paragraphs[0].add_run(h); r.bold = True
        r.font.color.rgb = RGBColor(255, 255, 255); r.font.size = Pt(9.5); shade(c, "1F497D")
    for i, row in enumerate(rows):
        cells = t.add_row().cells
        for j, v in enumerate(row):
            cells[j].text = ""; run = cells[j].paragraphs[0].add_run(v); run.font.size = Pt(9)
            if i % 2: shade(cells[j], "F2F2F2")
    for j, w in enumerate(widths):
        t.columns[j].width = Cm(w)
    for row in t.rows:
        for j, w in enumerate(widths):
            row.cells[j].width = Cm(w)
    d.add_paragraph().paragraph_format.space_after = Pt(2)


def point(code, title, reviewer, answer, actions, note=None):
    H(f"{code}. {title}", 2)
    P(reviewer, bold_lead="Reviewer's point:", italic=True)
    P(answer, bold_lead="Our answer:")
    P("", bold_lead="What we will do:", after=1)
    for a in actions:
        B(a)
    if note:
        P(note, bold_lead="Honest note:")


# ------------------------------------------------------------------ title
t = d.add_heading("Response to the Review Report (Paper 1)", 0)
for r in t.runs:
    r.font.color.rgb = NAVY
P("Manuscript: Evidence-Guided LLM-as-a-Judge for Multilingual Translation-Bias Detection (student article v3). Author: Mariam Zahid (25i-7610). Supervisor: Dr. Basharat Hussain.", after=2)
P("Verdict received: Major revision, not yet ready for submission. We accept the verdict. The strengths named by the reviewer (grouped split, frozen test protocol, paired intervals, honest null and negative results) stay. "
  "Below, each point has our answer, the action, and a note on what the action can and cannot show. Nothing will be changed in the results to make them look better, and any result that comes out against us will be reported.", after=6)

# ------------------------------------------------------------------ overview table
H("1. Overview of the plan", 1)
table(["Point", "Action", "New judge runs?", "Effort"], [
    ["T1 Second judge", "Run E1, E2, E4, E6 (and B2′) on one open-weight judge, with 3 repeated runs; report pooled F1, ΔF1, flip rates", "Yes (open-weight, low cost)", "High"],
    ["T2 B2 confounded", "Restrict causal claims to E2 vs E1. Score E1 and E2 on the heuristic-flagged subset from saved predictions. Optional: Gemini-2.5-Flash with our prompts", "No (optional small run)", "Low"],
    ["T3 No-effect claims", "Reword every “adds nothing” claim; report intervals; TOST only where the interval can support it", "No", "Low"],
    ["T4 Multiple tests, macro-F1", "Holm–Bonferroni adjusted p-values and macro-F1 from saved results", "No", "Low"],
    ["T5 NER and sociocultural list", "Separate the missing list from the general finding; test en_core_web_trf as a follow-up", "Yes for the NER test", "Medium"],
    ["T6 Label noise", "Blind audit of 50 to 100 pairs by two people, report agreement; state what the base paper reports", "No", "Medium (people time)"],
    ["T7 Table inconsistencies", "One canonical run for all tables, both runs shown in one table, fix any swapped column or range", "No", "Low"],
    ["T8 Cost and latency", "Tokens and USD per 1,000 pairs from saved answers; time a 50-pair sample for latency", "Tiny", "Low"],
    ["S1 Scope", "Narrow title, abstract and framing to the benchmark; second dataset stays a Thesis 2 task", "No", "Low"],
    ["S2 Missing sections", "Add Conclusion, Threats to Validity, Data and Code Availability", "No", "Low"],
    ["S3 Thesis artefacts", "Remove proposal-defence text; merge the duplicated ablation sections", "No", "Low"],
    ["S4 Novelty, baselines", "Trim Section II; add logistic regression and rule-gated E1 on the same KW, NER, SEM features", "No", "Medium"],
], [3.2, 8.0, 3.2, 2.2])

# ------------------------------------------------------------------ T1
H("2. Point T1: second judge (open-weight), our plan", 1)
P("The reviewer asks for E1, E2, E4 and E6 on at least one more judge family, with repeated runs. We agree. This is the most important point, and we will do it first.", after=3)
H("2.1 Which open-weight judge", 2)
P("We looked for a judge that suits our method: it must follow a long prompt with definitions and examples, return valid JSON, read the short English reference and translation, cope with source sentences in 11 languages, and be cheap enough to run for all experiments and repeats. A web search did not give a reliable ranking of open-weight judges for this task, so the choice below is a reasoned recommendation and not a proven best. Current availability and prices must be checked before the run.", after=3)
table(["Option", "Why it suits our method", "How to run", "Risk"], [
    ["Primary: Qwen3-32B (open weights)", "Strong multilingual coverage for the source sentences; good instruction following and JSON output; can run with or without its reasoning mode", "Kaggle GPU in 4-bit (about 20 GB, fits 2 × T4), or a hosted API", "Slower locally; a 32B model may score lower than Gemini in absolute terms"],
    ["Backup: Llama-3.3-70B-Instruct", "Very strong English instruction following; a different model family, which is what the reviewer asks for", "Hosted API (the base paper's models were served on Groq)", "Too big for free Kaggle GPUs; needs a paid or free-tier API"],
    ["Optional third: gpt-oss-120b (open weights)", "Has low, medium and high reasoning levels, a close match to our thinking setting", "Hosted API", "Availability and price to verify"],
], [3.6, 6.0, 3.6, 3.4])
P("Decision: Qwen3-32B (4-bit weights) is the second judge, because it can run on free Kaggle GPUs. Llama-3.3-70B-Instruct stays the backup if Qwen3-32B cannot keep the JSON format or is too slow. It runs in non-thinking mode to fit the free GPU hours, while Gemini used medium thinking, so scores are compared inside each model and not across the two models. We cannot promise that any of them will give good results. The test is stated in advance (below).", after=3)
H("2.2 Protocol (fixed before any run)", 2)
B("Same frozen prompt, definitions, 8 examples, evidence report and 1,010 test pairs. Only the model changes. The prompt configuration id is recorded.", "What stays the same:")
B("E1, E2, E4 and E6, plus B2′ (base-paper prompt) on the same model, so that E2 is compared with B2′ inside each model and not across models.", "Experiments:")
B("Three repeated runs per experiment, so that call-to-call variance is measured for this model as well (the reviewer's concern about 5.5 to 5.6% label changes).", "Repeats:")
B("Pooled F1, ΔF1 against E1 with a bootstrap interval, false positives, and decision-flip rates between E1 and E2/E4/E6, reported as mean and range over the three runs.", "Reported:")
B("Written before the run: E2 is above E1 in pooled F1 in the mean of the runs, and above B2′ inside the same model. If it is not, we report that the effect does not transfer.", "Success criterion:")
B("Settings for JSON validity may be adjusted on the development part only (for example the retry rule). No setting is chosen on test results.", "No tuning on test:")
P("If the second judge shows the same direction (keyword evidence helps), the evidence-guidance claim is stronger. If it does not, the claim is restricted to Gemini 3.6 Flash, and the paper says so.", bold_lead="What each outcome means:")

# ------------------------------------------------------------------ rest
H("3. Point-wise answers for the other technical points", 1)

point("T2", "Comparison with the released judge is confounded",
      "B2 differs from E2 in model, prompt, source sentence and filtering, so the gain over B2 cannot be attributed to the evidence. Required: a controlled baseline on the heuristic-flagged subset, or restrict causal claims to E2 versus E1.",
      "We agree. The only causal estimate of the evidence is E2 against E1 (same judge, prompt, examples and pairs). B2 and B2′ are reference points for the whole base design, and B2′ was added only to separate the model from the design. The abstract and Section VI-A should not lead with the B2 comparison.",
      ["Rewrite the abstract and Section VI so that E2 versus E1 is the headline and B2, B2′ are labelled as whole-design references.",
       "From saved predictions, score E1 and E2 only on the 811 test pairs flagged by the released heuristic, counting the other 199 as no bias, which is the regime of B2 and B2′. This needs no new API calls.",
       "Optional and small: run Gemini-2.5-Flash with our E1 and E2 prompts, if the model is still available and the cost is acceptable."],
      "The flagged-subset score may show that part of the gain over B2 comes from reading all pairs. That result will be reported as it is.")

point("T3", "“Adds nothing” claims are underpowered, no equivalence test",
      "Intervals that cross zero do not show absence of an effect. Required: TOST with a justified smallest effect size, or reword.",
      "We agree. An interval such as entity alone +0.012 (−0.012 to 0.038) does not exclude small effects in either direction, and entity evidence clearly matters for sociocultural (+0.062). “Adds nothing” is too strong.",
      ["Reword every such claim to: “no detectable overall effect; the interval does not exclude small positive or negative effects (about 0.03 to 0.04 F1)”.",
       "Report TOST only for one stated margin (for example ±0.03 F1) and say openly that the margin is our assumption.",
       "Keep the sociocultural result for entity evidence as an explicit exception."],
      "We ran TOST on the saved RQ2 predictions (equivalence at margin m holds if the 90% interval lies inside ±m). The smallest margins that pass are 0.034 for entity alone, 0.025 for entity inside the full report and 0.028 for semantic inside the full report. At ±0.03, entity alone does not pass (p = 0.077). Gender (0.094) and cultural (0.060) are far from equivalence. So we reword the claims and report these margins, and do not pick a margin after seeing the results in order to pass the test.")

point("T4", "Multiple comparisons and class imbalance",
      "No Holm–Bonferroni correction; pooled F1 is dominated by gender (135 of 237); macro-F1 is never reported.",
      "We agree on both. A quick check on the saved RQ2 run (seven comparisons of E2 to E8 against E1, using the exact McNemar p-values) gives Holm-adjusted p-values of about 0.035 for E2, 0.023 for E6, 0.012 for E8 and close to 0 for E4. E7 and E3 stay not significant. This is our own quick calculation and must be redone cleanly.",
      ["Define the primary family in advance (E2 to E8 against E1; and, separately, against B2 and B2′), apply Holm–Bonferroni, and report adjusted and unadjusted p-values and the intervals.",
       "Add macro-F1 over all six categories and over the four categories with at least 18 positives, for E1, E2 and the baselines.",
       "State in the text that racial and social are F1 = 0.000 and that the pooled score hides this."],
      "If the family includes the comparisons against B2 as well, more tests are counted, and the adjusted value for E2 against E1 will be higher. We will report the result of the final definition, whatever it is.")

point("T5", "Missing sociocultural list and a light NER model",
      "The finding that keyword evidence dominates and entity evidence fails may be an artefact of no sociocultural list and the small spaCy model.",
      "This is a fair limit. The base paper gives no keyword list for sociocultural and does not say how it derived its religion and ethnicity entity types, so we used the lists as published. Our statement must be that keyword evidence helps where a list exists, and that entity evidence was tested only with the small spaCy model.",
      ["Reword the claim in the abstract, Section VI-B and Section VII to separate “no sociocultural list” and “small NER model” from the general keyword versus entity comparison.",
       "Follow-up test: rebuild the entity evidence with en_core_web_trf (no GPU needed for the NER step) and rerun E2, E3 and E7 with the judge. A new sociocultural keyword list may be written only from development data and frozen before the test run.",
       "Development has 21 sociocultural positives, so a list written from it is weak. We will say this."])

point("T6", "Dataset selection bias and no inter-annotator agreement",
      "The dataset is purposive, not random. Some gender false positives may be gaps in the labels. Required: a blind audit of 50 to 100 pairs and the base paper's inter-annotator agreement.",
      "We agree that the sample is not random (851 agreement, 294 disagreement and 294 undetected cases) and that we did not verify the out-of-heuristic gender false positives against the source texts. The base paper describes two independent annotators and a third one to settle disagreements, but in the text we read we did not find an agreement value such as kappa.",
      ["Blind audit of 50 to 100 pairs, drawn by a fixed seed: E2's gender false positives outside the heuristic flags, and missed sociocultural and religious cases. Two people label without seeing the system answers or the released labels, and we report their agreement and the share of disagreements with the released label.",
       "The audit is a sensitivity analysis. Released labels used for scoring are not changed.",
       "Ask the authors of the base paper for the agreement value, and say in the paper that it was not reported if they do not answer."],
      "The audit will be done after the test results were seen, so it must be described as a noise estimate and not as a way to improve the scores.")

point("T7", "Inconsistent numbers and table errors",
      "E2 sociocultural F1 is 0.057 in one table and 0.107 in another; E1 religious 0.419 and 0.476; E1 gender 0.698 and 0.682. Column swaps in the B1 row and a cosine range typo.",
      "The numbers are real and come from two separate full runs of E1 and E2 (RQ1 run and RQ2 run). Checked on the saved files: pooled F1 is 0.413 and 0.465 in the RQ1 run and 0.414 and 0.464 in the RQ2 run, so the statement “at most 0.001” is true for pooled F1 only. Per category the change is larger: sociocultural E2 0.057 against 0.107, religious E1 0.419 against 0.476, gender E1 0.698 against 0.682. This is call-to-call variation of the judge in small categories, and it supports the reviewer's concern in T1.",
      ["Use one canonical run for every table. The RQ2 run is the natural choice because all eight experiments come from it. Add one table that shows the per-category E1 and E2 results of both runs side by side, so the variation is visible.",
       "Say in the text that the statement of stability applies to pooled F1, and describe the per-category variation.",
       "Check every column order and sign in the compiled PDF (Tables III, VII, IX, XI, XII). In our latest .tex file the B1 row reads P .203 and R .920, so the swap may come from text extraction. We will verify it in the PDF, and fix it if it is there.",
       "Correct the cosine range to −1 to 1 wherever it is wrong."],
      "Changing the canonical run changes some headline values slightly, and the McNemar p-value for E2 against E1 has to be taken from the canonical run. We will report the new value.")

point("T8", "Cost, tokens and latency are not reported",
      "No token counts, latency or cost per 1,000 pairs for E1, E2, E4, E6 and B2.",
      "We agree this is useful for practitioners. The saved answer files record input, cached and output tokens per call, so tokens and cost can be computed with the prices used in the notebooks. Latency was not recorded as a duration.",
      ["Table of average input, output and total tokens per pair, and estimated USD per 1,000 pairs, for E1, E2, E4, E6 and B2′ (B2 was not run by us; its cost is not known).",
       "Time a sample of 50 pairs for E1 and E2 to report latency per pair, and say that it depends on the API and the load.",
       "State the budget limit used in the notebooks and the spend estimated from token counts (not the invoice)."])

H("4. Structural and scientific points", 1)
point("S1", "Narrow scope",
      "One dataset and one judge; a title about multilingual translation-bias detection is too broad. Add a second benchmark or narrow the framing.",
      "We agree and will narrow the framing now. A second benchmark needs a detection dataset with labels. mGeNTE and FairTranslate are built for gender and neutrality and must be adapted, so we treat this as Thesis 2 work.",
      ["Change the title, abstract and introduction to say that the study is on the 1,439-pair Translation Tangles benchmark (X to English, 11 language pairs).",
       "State that racial and social (6 and 4 positives) are descriptive only.",
       "Keep the gender external check (for example on GATE X-E, if licence and labels allow) in the future-work plan."])

point("S2", "No Conclusion, Limitations or Data Availability",
      "The paper ends after Section VII-C.",
      "We agree. Earlier, the draft kept these sections out on purpose. Given the review, they are required and we will add them.",
      ["Conclusion: the evidence report gives a small and clear pooled gain over the evidence-free judge, keyword evidence gives most of it, and gender and the smallest categories do not improve clearly.",
       "Threats to Validity: one dataset, non-random sample, labels not re-checked, one judge (plus the second judge after T1), small categories, post-hoc analyses (B2′, E4, the flagged-category view), run-to-run variation.",
       "Data and Code Availability: repository, frozen prompts, split file with seed, saved judge answers. The repository must be made public or shared before submission, and the dataset licence of the base paper must be confirmed first."])

point("S3", "Thesis artefacts and duplicated sections",
      "Section II-H and other text refers to the proposal defence and the panel; the RQ2 results appear twice.",
      "We agree. These parts come from the thesis version.",
      ["Remove Section II-H and every mention of the proposal defence and the panel. Keep the literature content in Section II.",
       "Merge Section VI-B (Tables IX to XI) and Section VII (Table XII) into one ablation section without repeated tables."])

point("S4", "Novelty and a simple non-LLM baseline",
      "Section II spends space on unrelated papers and too little on judge guidance and aggregation. No calibrated classifier over KW, NER and SEM features is tested.",
      "This is a strong point, and it can be done at almost no cost. Without it we cannot say that giving the evidence to the judge is better than combining the signals outside the judge.",
      ["Trim Section II: remove the code-generation survey [43] and shorten the general benchmark papers [37] to [42]. Compare more closely with [21], [24], [26] and the checklist judge.",
       "Baseline 1: logistic regression on the KW, NER and SEM features, trained on the 429 development pairs only, scored on the test pairs. The small number of positives in some categories will limit it, and we will say so.",
       "Baseline 2: rule-gated E1, which keeps an E1 label only if the heuristic also flagged that category (from saved predictions).",
       "Report both next to E1 and E2."],
      "These baselines may do as well as E2 in some categories. If so, it will be reported, and the claim becomes narrower.")

H("5. Order of work", 1)
for i, x in enumerate([
    "Offline on saved results (no API cost): T2 flagged-subset scoring, T4 Holm and macro-F1, T7 consolidation, T8 tokens and cost, S4 baselines.",
    "Writing fixes: rewording for T3, T5, S1; S2 and S3 sections.",
    "T1 second judge (first run on the development part to check JSON validity, then the frozen test protocol with three repeats).",
    "T5 NER follow-up and T6 audit, which need more time and people.",
    "Rebuild the paper, check every table in the compiled PDF, and send the new version with a short change log."], 1):
    B(x, f"Step {i}:")
P("Open questions for the supervisor: (1) Which target venue, since the length and the required sections depend on it. (2) Whether Qwen3-32B is acceptable as the second judge. (3) Who can be the second annotator for the audit in T6.", bold_lead="")

out = os.path.join(HERE, "Response_to_Supervisor_Review_MariamZahid.docx")
d.save(out)
subprocess.run(["soffice", "--headless", "--convert-to", "pdf", out, "--outdir", HERE], check=True, capture_output=True)
print("ok")
