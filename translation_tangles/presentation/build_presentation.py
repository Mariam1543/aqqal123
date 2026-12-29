"""Builds the Thesis 1 Final Presentation (pptx) in the style of the department template.
All numbers come from the Thesis 1 Final Report and the saved result files (results/)."""
import os, math
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
BLUE = RGBColor(0, 176, 240); BAR_LINE = RGBColor(57, 94, 137)
NAVY = RGBColor(31, 73, 125); GREY = RGBColor(0x7F, 0x7F, 0x7F)
BOXFILL = RGBColor(234, 241, 249); BOXLINE = RGBColor(91, 155, 213)
BLACK = RGBColor(0, 0, 0); ROW2 = RGBColor(0xF2, 0xF2, 0xF2); WHITE = RGBColor(255, 255, 255)
GREEN = RGBColor(0xC6, 0xE0, 0xB4)
FONT = "Calibri"
DATE = "30 December 2026"

prs = Presentation()
prs.slide_width = Inches(10); prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
page = [0]
TS = [1.2]; BS = [1.12]


def px(v):  # template pixels (1000 x 750) -> EMU
    return Emu(int(v * 9144))


def run(p, text, size, bold=False, italic=False, color=BLACK):
    r = p.add_run(); r.text = text
    f = r.font; f.name = FONT; f.size = Pt(size); f.bold = bold; f.italic = italic; f.color.rgb = color
    return r


def rich(p, text, size, color=BLACK, bold=False, italic=False):
    """**bold** markup inside text."""
    parts = text.split("**")
    for i, t in enumerate(parts):
        if t:
            run(p, t, size, bold=(bold or i % 2 == 1), italic=italic, color=color)


def textbox(slide, x, y, w, h, text, size, bold=False, italic=False, color=BLACK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(px(x), px(y), px(w), px(h)); tf = tb.text_frame
    tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Emu(0); tf.margin_top = tf.margin_bottom = Emu(0)
    p = tf.paragraphs[0]; p.alignment = align
    rich(p, text, size, color=color, bold=bold, italic=italic)
    return tb


def base_slide(title=None, notes=None):
    s = prs.slides.add_slide(BLANK); page[0] += 1
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, px(41))
    bar.fill.solid(); bar.fill.fore_color.rgb = BLUE
    bar.line.color.rgb = BAR_LINE; bar.line.width = Pt(1.5); bar.shadow.inherit = False
    if title:
        textbox(s, 30, 66, 940, 50, title, 24, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    textbox(s, 50, 697, 200, 14, DATE, 8, color=RGBColor(0x8C, 0x8C, 0x8C))
    textbox(s, 300, 697, 400, 14, "MS Thesis 1 Final Presentation", 8, color=RGBColor(0x8C, 0x8C, 0x8C), align=PP_ALIGN.CENTER)
    textbox(s, 850, 697, 100, 14, str(page[0]), 8, color=RGBColor(0x8C, 0x8C, 0x8C), align=PP_ALIGN.RIGHT)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def bullets(slide, items, y=128, size=14, x=50, w=900):
    size = size * BS[0]
    tb = slide.shapes.add_textbox(px(x), px(y), px(w), px(300)); tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Emu(0)
    lines = 0
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(4)
        pPr = p._p.get_or_add_pPr(); pPr.set("marL", "228600"); pPr.set("indent", "-228600")
        bu = etree.SubElement(pPr, qn("a:buChar")); bu.set("char", "•")
        rich(p, it, size)
        lines += math.ceil(len(it.replace("**", "")) / (w / (size * 0.64 * 1.39 * 0.72)))
    h = lines * size * 1.39 * 1.22 + len(items) * 5.5
    return y + h


def set_cell(cell, text, size, bold=False, color=BLACK, fill=None, align=PP_ALIGN.LEFT):
    cell.margin_left = cell.margin_right = Emu(55000); cell.margin_top = cell.margin_bottom = Emu(30000)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf = cell.text_frame; tf.word_wrap = True
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        rich(p, ln, size, color=color, bold=bold)
    if fill is not None:
        cell.fill.solid(); cell.fill.fore_color.rgb = fill


def table(slide, headers, rows, widths, y, size=9, hsize=None, highlight_rows=(), center_cols=(), row_h=None):
    size = size * TS[0]; hsize = (hsize or size / TS[0]) * TS[0]
    n = len(rows) + 1
    tot = sum(widths)
    shape = slide.shapes.add_table(n, len(headers), px(50), px(y), px(900), px(30 * n))
    tbl = shape.table
    # no default style banding
    tblPr = tbl._tbl.tblPr; tblPr.set("bandRow", "0"); tblPr.set("firstRow", "0")
    for j, w in enumerate(widths):
        tbl.columns[j].width = px(900 * w / tot)
    for j, h in enumerate(headers):
        set_cell(tbl.cell(0, j), h, hsize, bold=True, color=WHITE, fill=NAVY)
    tbl.rows[0].height = px(26)
    est = 26
    for i, r in enumerate(rows, 1):
        fill = GREEN if (i - 1) in highlight_rows else (WHITE if i % 2 == 1 else ROW2)
        maxl = 1
        for j, t in enumerate(r):
            set_cell(tbl.cell(i, j), t, size, fill=fill, align=PP_ALIGN.CENTER if j in center_cols else PP_ALIGN.LEFT)
            cw = 900 * widths[j] / tot - 8
            nl = sum(max(1, math.ceil(len(seg.replace("**", "")) / (cw / (size * 0.5 * 1.39)))) for seg in t.split("\n"))
            maxl = max(maxl, nl)
        rh = max(row_h or 0, maxl * size * 1.39 * 1.2 + 9)
        tbl.rows[i].height = px(rh); est += rh
    return y + est


def box(slide, x, y, w, h, title, lines, size=11):
    size = size * BS[0]
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, px(x), px(y), px(w), px(h))
    sh.adjustments[0] = 0.12
    sh.fill.solid(); sh.fill.fore_color.rgb = BOXFILL; sh.line.color.rgb = BOXLINE; sh.line.width = Pt(1.25)
    sh.shadow.inherit = False
    acc = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, px(x), px(y + 8), px(8), px(h - 16))
    acc.fill.solid(); acc.fill.fore_color.rgb = BOXLINE; acc.line.fill.background(); acc.shadow.inherit = False
    tb = slide.shapes.add_textbox(px(x + 26), px(y + 10), px(w - 40), px(h - 16)); tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Emu(0)
    first = True
    if title:
        p = tf.paragraphs[0]; run(p, title, size + 1, bold=True, color=NAVY); first = False; p.space_after = Pt(3)
    for ln in lines:
        p = tf.paragraphs[0] if first else tf.add_paragraph(); first = False
        p.space_after = Pt(3)
        rich(p, ln, size, color=RGBColor(0x40, 0x40, 0x40))


# =============================================================================================== 1 title
s = base_slide(notes="Good morning. I am Mariam Zahid. My supervisor is Dr. Basharat Hussain. This is the final presentation of Thesis 1. I will show what I finished this semester, what the results say, and what I plan for Thesis 2.")
s.shapes.add_picture(os.path.join(HERE, "logo.png"), px(195), px(48), width=px(555))
textbox(s, 100, 285, 800, 70, "Thesis 1 Final Presentation", 40, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
y = 425
for t in ["Evidence-Guided LLM-as-a-Judge for Translation-Bias Detection",
          "Mariam Zahid (25i-7610)",
          "Supervisor: Dr. Basharat Hussain",
          "MS AI | Semester 3, December 2026"]:
    textbox(s, 100, y, 800, 30, t, 16, color=GREY, align=PP_ALIGN.CENTER); y += 39

# =============================================================================================== 2 overview  (template slide 3)
page[0] += 0
s = base_slide("1. Thesis 1 Overview / Progress at a Glance", notes=(
    "Our aim is simple. A translation can change who is described, for example 'her' becomes 'his'. We asked: if we show an AI judge the hints behind a flag, "
    "does it find these changes better? In Semester 1 I finished the review, the design, the data work and the experiments for RQ1 and RQ2. "
    "Every row of the table points to a file or a report section that can be checked. The paper draft and the thesis chapters are still ongoing."))
yy = bullets(s, [
    "**Approved aim:** test whether an LLM judge finds translation bias better when it is also shown evidence (keyword, name and similarity hints) from the translation pair.",
    "**Expected outcome:** a working judge pipeline, a fair comparison with and without evidence, and results on held-out human-labelled data.",
    "**Semester 1 output:** RQ1 and RQ2 are run on 1,010 test pairs. With evidence the pooled F1 goes from 0.413 to 0.465. A journal paper draft is also written (ongoing).",
], y=128, size=13)
table(s, ["Area / Work Package", "Planned Deliverable(s)", "Actual Status at Thesis 1", "Evidence / Artifact"], [
    ["Literature and problem formulation", "Literature review, research gap, problem statement", "Completed", "Report Sections 4 and 5; 46 references, 12 core papers compared"],
    ["Methodology and study design", "Research design, leakage-safe protocol, metrics", "Completed (approval of scope and RQ wording pending)", "Report Sections 7 and 10; split file; notebooks 06 and 08"],
    ["Data and implementation", "Data preparation, evidence report, judge pipeline", "Completed", "Notebooks 06, 08, 09; judge_raw.jsonl files"],
    ["Evaluation and results", "RQ1 and RQ2 experiments, baselines, analysis", "Completed for RQ1 and RQ2. Checks with other judge models are pending (Thesis 2)", "results/ folder; Report Section 11"],
], [2.2, 2.6, 2.6, 2.8], y=yy + 12, size=10.5)

# =============================================================================================== 3 feedback (template slide 4)
s = base_slide("2. Response to Proposal Defence and Mid-Report Feedback", notes=(
    "These are the main comments that changed the work. For the panel's scope comment: in the mid report we narrowed to gender. "
    "In this report I analyse six categories and show gender separately, because the work now also goes into a journal paper. This goes against the earlier narrowing, so it still needs approval. "
    "From the mid-report review, the supervisor asked if evidence can leak labels, so I split the data by source before any judging. "
    "The supervisor also asked for experiments in stages, which I did: E1 and E2 first, then E3 to E8. RQ3 (language pairs) is not reported and is moved to a check in Thesis 2."))
yy = bullets(s, [
    "Only comments that changed the scope, method, data or evaluation are shown.",
    "Each row says what was done, where it can be seen, and what is still pending for Thesis 2.",
], y=128, size=13)
table(s, ["Feedback Source", "Comment / Recommendation", "Action Taken / Revision", "Evidence / Location and Status"], [
    ["Proposal defence", "Narrow the scope and explain exactly which bias is tackled.",
     "The mid report narrowed the scope to gender. Thesis 1 analyses all six categories and reports gender separately, because the goal now includes a journal paper.",
     "Report Section 5.3. **Partial:** change needs supervisor / panel approval."],
    ["Proposal defence", "Where does the evidence come from, how is this different from existing work, and why not use the metrics of the literature?",
     "Each evidence type is tied to earlier studies. The difference from the base paper is stated. Metrics in the literature were reviewed and the choice is justified.",
     "Report Sections 4.2, 4.3, 10.1. **Addressed**"],
    ["Proposal defence", "Resources needed for meaningful results may block the work.",
     "Existing dataset used, no new annotation, evidence stage needs no GPU. Runs stopped by API credit were resumed from saved answers.",
     "Report Sections 7.2, 12.5. **Addressed**"],
    ["Mid-report review", "Can giving evidence to the judge cause leakage?",
     "Data is split by source and reference before any judging. Labels, flags and model names never enter the prompt. Checked in code.",
     "Report Sections 8.1, 10.3. **Addressed** (approval to be confirmed)"],
    ["Mid-report review", "Run the experiments in stages; rewrite RQs and ROs for the evidence-guided design.",
     "E1 and E2 were run first, then E3 to E8. RQ1 and RQ2 are answered on the test part. RQ3 (language pairs) is not reported.",
     "Report Sections 5.3, 6, 11. **Addressed** for RQ1, RQ2. Language-pair check: Thesis 2"],
], [1.3, 2.5, 3.6, 2.3], y=yy + 12, size=10)

# =============================================================================================== 4 background (template slide 5)
s = base_slide("3. Background, Motivation and Running Example", notes=(
    "Machine translation can quietly change who is described. LLM-as-a-judge means a strong model checks another model's output. "
    "The base paper, Translation Tangles, first uses simple rules, then a Gemini judge, on 1,439 human-labelled pairs. "
    "Think of a news platform that translates posts into English. An automatic check decides which ones go to human reviewers. Too many false alarms waste reviewers' time. Misses let wrong translations reach readers. "
    "The example is a real pair, row 372, Lithuanian to English. The reference says 'Her comments', the translation says 'His comments'. Humans labelled it gender. The released judge said no bias. "
    "Be honest here: our judge found it with and without evidence, so this example does not prove that evidence helps. It only explains the pipeline. The effect of evidence is measured over all 1,010 test pairs."))
yy = bullets(s, [
    "**Domain:** machine translation (MT) can change who is described, e.g. gender, culture, religion. In LLM-as-a-judge a strong model checks another system's output [1]. Gender bias in MT is well studied [2], [3].",
    "**Base paper** [9]: keyword and name rules, a similarity check, then a Gemini judge. 1,439 human-labelled pairs, 11 languages to English, six bias categories.",
    "**Use case:** a platform translates news into English and an automatic check picks what goes to human reviewers. Affected: readers, people mentioned, reviewers. Many false alarms waste review time; misses let wrong translations through.",
], y=125, size=12.5)
box(s, 50, yy + 8, 900, 250, None, [
    "**Running example:** Lithuanian to English, row 372 of the released dataset (test part). Human label: **gender**.",
    "**Reference:** “Her comments followed another strident intervention in the Brexit debate by the former foreign secretary, Boris Johnson.”",
    "**Translation:** “His comments followed sharp criticism in the Brexit debates, which was not the first time expressed by former Foreign Secretary Boris Johnson.”",
    "**Released heuristic:** cultural, gender (gender is right). **Released judge:** no bias (missed).",
    "**Our evidence report:** keyword: “her” in reference, “his” in translation; entity: no new name; similarity 0.525.",
    "**Our judge:** gender, with and without evidence. So this pair shows the pipeline, not the effect of evidence. The effect is measured on all test pairs.",
], size=11)

# =============================================================================================== 5 literature (template slide 6)
s = base_slide("4. Literature Review and Critical Synthesis", notes=(
    "Three themes. First, most bias work in translation is about gender, and the base paper is the only work we found that covers six categories with human labels. "
    "Second, our three signals, keyword, name and similarity, were each used before, but one at a time and for other tasks. "
    "Third, LLM judges are useful but not always reliable, and extra information can help or bias them. So I do not assume that evidence helps. I test it with a control, E1, which is the same judge with no evidence. "
    "Even the closest work that gives a judge evidence takes it from outside the pair or checks translation quality, not bias."))
yy = bullets(s, [
    "**Themes:** bias in MT is mostly studied for gender [2], [3]; our three signals were each used alone for other tasks [8], [13], [15], [16]; LLM judges are useful but vary across languages [20] and extra information can help or bias them [21].",
    "**Comparison of core studies** (objective, method, data, evaluation, limits) is in the table.",
    "**How it shaped our method:** evidence is given as plain text and the judge may reject it; the same judge with no evidence (E1) is the control, so a gain is tested and not assumed.",
], y=122, size=10.5)
TS[0] = 0.98
table(s, ["Study", "Method / Context", "Key Finding / Evaluation", "Limitation / Relevance"], [
    ["Sayeedi et al., 2026 [9] (base paper)", "15 open LLMs; keyword, entity and similarity rules, then a Gemini-2.5-Flash judge; 1,439 human-labelled X→English pairs.",
     "Any-bias precision 0.273 (rules) and 0.351 (judge).", "The judge sees no evidence. Source of our data and baselines."],
    ["Sandoval et al., 2023 [8] (keyword)", "Round-trip translation of names; mixed-effects regression.",
     "Names linked to minority groups are translated correctly less often.", "Aggregate study, not a per-sentence detector. Supports keyword evidence."],
    ["Yan et al., 2024 [13] (entity)", "Named-entity recognition plus back-translation; reference-free.",
     "Better F1 than supervised and contrastive baselines.", "Targets entity errors, not bias. Supports entity evidence."],
    ["Wang, 2025 [15] (semantic)", "GloVe similarity between terms in Chinese textbooks.",
     "Diagnostic accuracy up to 0.93; F1 0.85 to 0.94.", "One signal, one term type. Supports semantic evidence."],
    ["Liu and Wen, 2025 [16] (semantic)", "Semantic similarity scoring for news translation; MSRP benchmark.",
     "Higher similarity-computation accuracy on MSRP.", "Not bias-specific. Supports semantic evidence."],
    ["Fu and Liu, 2025 [20]", "5 models, 5 tasks, 25 languages (multilingual judging).",
     "Agreement (Fleiss' kappa) about 0.3; lower for low-resource languages.", "No evidence given to the judge. Motivates evidence-grounded judging."],
    ["Li et al., 2025 [21]", "ComplexEval Bench with auxiliary information.", "Extra information can help and can bias a judge.",
     "Not about translation bias. Reason to test evidence and not assume it."],
    ["Tian et al., 2026 [25]", "RATE: agents search the web for outside evidence; 7,530 human scores.",
     "Better correlation with human scores (gain of at least 3.2 points).", "Evidence from outside the pair. Ours comes from the pair only."],
], [1.7, 3.0, 2.5, 2.7], y=yy + 6, size=9.5)
TS[0] = 1.2
textbox(s, 50, 655, 900, 36, "Together these studies show that bias in MT is real and that judges can use guidance, but none gives keyword, entity and similarity evidence of the pair to a judge for translation bias.", 11, italic=True, color=NAVY)

# =============================================================================================== 6 gap (template slide 7)
s = base_slide("5. Updated Research Gap and Problem Statement", notes=(
    "In the base paper the judge sees only the reference and the translation. The hints that raised the flag stay in the rule stage. "
    "The released data shows the weakness: the rules have many false alarms, the judge misses cases. "
    "After my results the gap still stands but with a narrower claim: evidence helps when all six categories are pooled, but not clearly for gender alone and not for the smallest categories. "
    "I will read the problem statement slowly. It describes the problem, not the solution."))
yy = bullets(s, [
    "**Gap (checked again with Thesis 1 evidence):** in the base framework the judge sees only the reference and the translation; the keyword hits, name differences and similarity score stay in the rule stage [9]. Released data: the rules have many false alarms (any-bias precision 0.273), the judge has higher precision (0.351) but misses cases. Judge evidence from outside the pair exists [25], but not from the pair itself.",
    "**What our results say about the gap:** evidence helps when six categories are pooled, but not clearly for gender alone or the smallest categories. The gap stands, with a narrower claim than the proposal.",
], y=125, size=12.5)
box(s, 50, yy + 10, 900, 175, None, [
    "**What changed since the proposal / mid report:**",
    "• Six categories are analysed and pooled instead of gender only (needs approval).",
    "• RQ3 (language pairs) is not carried forward; it becomes a check in Thesis 2.",
    "• The judge is Gemini 3.6 Flash, run with and without evidence; a grouped development / test split was added; a baseline B2′ (base judge design re-run with our model) was added after the results were known.",
], size=11.5)
textbox(s, 50, yy + 205, 900, 150,
        "**Problem statement:** Machine translation can change who is described or how they are described, and automatic detection of such bias is still weak. A rule-based stage flags many translations that are fine, and an LLM judge that does not see the rule-based signals misses real cases or gives wrong labels. It is not known whether giving the judge the keyword, entity and similarity evidence of the reference–translation pair, as a text report, brings its decisions closer to human annotation, and which of the three evidence types matters.",
        12, color=NAVY)

# =============================================================================================== 7 RQ (template slide 8)
s = base_slide("6. Research Questions, Objectives and Traceability", notes=(
    "I keep the two questions from the report. RQ1: does giving evidence improve detection compared with a judge with no evidence? RQ2: how much does each evidence type give, alone and together? "
    "RQ1 is answered for the six categories pooled, but not clearly for gender alone. RQ2 is answered: keyword evidence gives most of the gain. "
    "The wording now says six categories instead of gender only. That revision still needs approval. RQ3 from the mid report, language pairs, is not reported."))
yy = bullets(s, [
    "Approved RQs and ROs are carried forward. Revision: the wording now covers six bias categories instead of gender only (needs approval, Report Section 5.3). RQ3 of the mid report (language pairs) is not carried forward.",
    "Each question is linked to a completed experiment and to files that can be checked.",
], y=125, size=12.5)
table(s, ["RQ", "Linked RO", "Work / Deliverable Completed", "Evidence / Artifact", "Current RQ Status"], [
    ["**RQ1:** Does giving structured keyword, named-entity and semantic evidence to an LLM judge improve bias detection compared with an evidence-free LLM judge?",
     "**RO1:** Evaluate whether evidence improves detection compared with a judge without evidence, using the same examples and the same human labels.",
     "Judge runs E1 (no evidence) and E2 (full evidence) on the 1,010 test pairs, with baselines B1, B2, B2′. Contribution C1, C2.",
     "Notebook 06; results/rq1_evidence_judge; Report Section 11.2 (R1 to R3)",
     "**Answered** for six categories pooled: yes. Not clear for gender alone."],
    ["**RQ2:** How much do keyword, named-entity and semantic evidence each contribute, separately and together?",
     "**RO2:** Investigate the separate and combined contribution of each evidence type with controlled experiments.",
     "Judge runs E1 to E8 on the test pairs. Contribution C2.",
     "Notebook 08; results/rq2_ablations; Report Section 11.2 (R4 to R6)",
     "**Answered:** keyword gives most of the gain, semantic a smaller one, entity none overall."],
], [2.6, 2.6, 2.4, 2.0, 1.9], y=yy + 12, size=10.5)

# =============================================================================================== 8 methodology (template slide 9)
s = base_slide("7. Research Methodology and Work Completed", notes=(
    "The study is a controlled comparison on an existing human-labelled dataset. The same judge answers in two conditions: without evidence and with evidence. "
    "The model, the settings, the prompt and the examples stay the same, so any difference comes from the evidence. "
    "RQ1 is E2 against E1. RQ2 is E1 to E8. Answers are scored against the human labels with precision, recall and F1, with bootstrap intervals and a paired McNemar test. "
    "On ethics: the data is public, no new annotation, no personal data. The test part was never used to choose a setting."))
yy = bullets(s, [
    "**Design:** a controlled comparison on an existing human-labelled dataset. One judge, two conditions: A (E1, no evidence) and B (E2 to E8, with an evidence report). Model, settings, prompt and examples are fixed, so a difference comes from the evidence.",
    "**Analysis by RQ:** RQ1 = E2 against E1; RQ2 = E1 to E8. Scored against human labels (precision, recall, F1) with bootstrap intervals and a paired McNemar test [45], [46].",
    "**Ethics and validity:** public data, no new annotation, no personal data. Split by source before judging; the test part was never used to choose a setting; a repeat run checks stability.",
], y=125, size=12.5)
table(s, ["Stage / Procedure", "What Was Actually Done", "Output / Evidence", "Status"], [
    ["Design / planning", "Evidence-guided design, RQs, metrics and baselines defined.", "Report Sections 6, 7, 10", "Done"],
    ["Data / study preparation", "Split into 429 development and 1,010 test pairs by source and reference; evidence built for all 1,439 pairs.", "split.csv; notebooks 06, 08", "Done"],
    ["Implementation / analysis", "Judge Gemini 3.6 Flash (temperature 0.1). RQ1 run: 2,020 calls. RQ2 run: 8,080 calls. Base judge design re-run (B2′): 871 calls.", "judge_raw.jsonl; notebooks 06, 08, 09", "Done"],
    ["Evaluation / validation", "Precision, recall, F1, false positives, bootstrap intervals, McNemar test; repeat check on 60 pairs.", "results/*.csv; Report Section 11", "Done"],
], [1.7, 4.6, 2.2, 0.8], y=yy + 12, size=10.5)

# =============================================================================================== 9 data (template slide 10)
s = base_slide("8. Data / Dataset / Study Context", notes=(
    "I use one dataset: the one released with the base paper. 1,439 pairs, 712 different source sentences, 11 language pairs, human labels in six categories. "
    "I split it by source and reference, so the same sentence never sits in both parts. 429 pairs for development, 1,010 for testing. The test part has 237 positive labels, mostly gender. "
    "Racial has 6 and social has 4 positives, so no conclusion can be drawn for them. "
    "Be clear about two things: the dataset licence is not yet checked by me, and the human labels were not re-checked, because that needs extra annotators. "
    "Everything in the table is data that I really have. Nothing is only planned."))
yy = bullets(s, [
    "**Sources:** D1 is the dataset released with the base paper [9]. D2 is the judge answers produced in this study. D3 is our own translations from the reproduction (not used for RQ1 or RQ2).",
    "**Scale and labels:** test part has 237 positive labels: gender 135, sociocultural 44, cultural 30, religious 18, racial 6, social 4.",
    "**Data risks:** sample is not random; human labels not re-checked; licence still to be confirmed; very few positives in some categories.",
], y=125, size=12)
table(s, ["Data / Source", "Planned vs Obtained", "Preparation / Quality Checks", "Access / Status"], [
    ["**D1:** released human-annotated dataset (translation_tangles_dataset.csv)",
     "Planned: use the released data. Obtained: 1,439 pairs, 712 sources, 681 groups, 11 X→English pairs, 8 translation models.",
     "Labels parsed (“religion” written as “religious”). Grouped split by source and reference, seed 42: 429 development / 1,010 test. Code checks that no source or reference is in both. Model lead-in sentences removed only when evidence is built.",
     "File held by the student. **Licence to be confirmed.** Original code repository not reachable."],
    ["**D2:** judge answers of this study (JSON)",
     "Obtained: RQ1 2,976 answers; RQ2 run with E1 to E8; B2′ 871 answers.",
     "Parsed and normalised; invalid answers retried up to five times; stops resumed from saved answers.",
     "Created with the student's own API key; stored in the repository."],
    ["**D3:** own translations for the reproduction",
     "Obtained: four open models on the base paper's source sentences.",
     "Detector and judge run on flagged pairs.",
     "Used only for the partial reproduction; no human labels."],
], [2.2, 2.6, 3.4, 2.0], y=yy + 10, size=10)

# =============================================================================================== 10 approach (template slide 11)
TS[0] = 1.0; BS[0] = 1.0
s = base_slide("9. Updated Approach / Framework and Implementation Status", notes=(
    "This is the methodology diagram. Four stages. One: split the data by source and reference first, so nothing leaks. "
    "Two: for each pair, build a short text report with keyword, name and similarity hints, computed from the texts only. "
    "Three: the same judge, Gemini 3.6 Flash, answers twice, once with only the texts, once with the texts plus the report. The grid shows which evidence each experiment E1 to E8 gets. "
    "Four: compare the answers with the human labels, which the judge never sees. "
    "Implemented and tested: stages one to four. Not done yet: checks with other judge models, planned for Thesis 2. "
    "The example in the diagram is row 102 from the dataset."))
bullets(s, [
    "**Stages:** (1) split data by source and reference, (2) build the evidence report from keyword, entity and similarity hints, (3) the same judge answers with and without the report, (4) score against human labels.",
    "**Input:** source, reference, translation (+ report). **Output:** bias categories and a yes / no flag. Judge: Gemini 3.6 Flash, temperature 0.1. **Assumption:** human labels are the fixed reference.",
    "**Changes since proposal:** category definitions and eight worked examples added to the prompt; grouped split added; six categories. **Under development:** other judge models (Thesis 2).",
], y=118, size=11)
s.shapes.add_picture(os.path.join(HERE, "diagram.png"), px(40), px(285), width=px(625))
table(s, ["Component", "Implementation / Evidence", "Status"], [
    ["Data preparation, grouped split", "Notebooks 06, 08; split.csv", "Implemented and tested"],
    ["Evidence extraction (keyword, entity [10], similarity)", "Notebooks 06, 08", "Implemented and tested"],
    ["Judge pipeline (prompt, JSON output, retries, cost guard)", "Notebooks 06, 08; judge_raw.jsonl", "Run on Kaggle"],
    ["Scoring and statistics", "results/*.csv", "Implemented and run"],
    ["Base judge re-run (B2′)", "Notebook 09", "Implemented and run"],
    ["Other judge models", "-", "Pending (Thesis 2)"],
], [2.6, 2.1, 1.5], y=290, size=8.5)
# move the table to the right side of the diagram
tbl_shape = [sh for sh in s.shapes if sh.has_table][-1]
tbl_shape.left = px(675); tbl_shape.width = px(290)
for j, w in enumerate([105, 100, 85]):
    tbl_shape.table.columns[j].width = px(w)

TS[0] = 1.2; BS[0] = 1.12
# =============================================================================================== 11 contributions (template slide 12)
s = base_slide("10. Explicit Research Contributions", notes=(
    "Three contributions. C1 is the evidence-guided judge pipeline: the judge gets keyword, name and similarity hints as a text report. In the base paper the judge never sees the evidence. "
    "C2 is a controlled comparison with eight experiments. Earlier work tests one signal for one task. C2 is demonstrated for the six categories pooled, but only partly for gender and the small categories. "
    "C3 is the per-category check of the released outputs together with a leakage-safe protocol. "
    "Each claim has a status: demonstrated or partial. Nothing here is only proposed."))
yy = bullets(s, [
    "Three specific contributions, C1 to C3, each with evidence and a status.",
    "**What is new:** in the base framework the judge never sees the evidence. Other evidence-giving judges take evidence from outside the pair or target translation quality [25]. Earlier signal studies test one signal for one task [8], [13], [15].",
    "Status words: **Demonstrated** (shown in held-out results) or **Partial** (shown, with limits).",
], y=125, size=12.5)
table(s, ["Contribution ID", "Specific Contribution Claim", "Evidence Supporting the Claim", "Status / Limitation"], [
    ["C1", "An evidence-guided LLM-judge pipeline for translation-bias detection in six categories: a text report of keyword, entity and semantic evidence given to the judge.",
     "Working notebooks 06 and 08; held-out results (Report Sections 9.2, 11).", "**Demonstrated.** One judge model and one dataset."],
    ["C2", "A controlled comparison of an evidence-free and an evidence-guided judge, with the ablations E1 to E8, on held-out human labels.",
     "Pooled F1 0.413 (E1) to 0.465 (E2); base design re-run with our model 0.364; keyword evidence is the main driver (Report Section 11).",
     "**Demonstrated** for six categories pooled. **Partial** for gender and the small categories."],
    ["C3", "A category-wise audit of the released base outputs and a leakage-safe evaluation protocol (grouped split, intervals, paired tests).",
     "Report Sections 8 and 11.5; code checks in the notebooks.", "**Demonstrated.** To be checked on a second dataset."],
], [1.1, 3.6, 3.4, 2.3], y=yy + 12, size=10.5)

# =============================================================================================== 12 evaluation (template slide 13)
s = base_slide("11. Evaluation Strategy and Experimental Protocol", notes=(
    "Precision tells us how many flags are right. Recall tells us how many real cases we find. F1 combines them. "
    "I use all three, plus the number of false alarms. Everything is measured on the held-out test part against the human labels. "
    "Baselines: B1 the released rules, B2 the released judge, B2-prime the base judge design re-run with our model, and E1 our judge with no evidence, which is the real control for RQ1 and RQ2. "
    "Significance: bootstrap intervals and McNemar test. All of this is done, except M5, the language-pair scores, which is planned for Thesis 2."))
yy = bullets(s, [
    "**Data split:** 429 development pairs (settings) and 1,010 test pairs (final scores); test part never used to choose a setting.",
    "**Baselines:** B1 released heuristic; B2 released judge (Gemini 2.5 Flash); B2′ base judge design re-run with Gemini 3.6 Flash; E1 our judge without evidence (control).",
    "**Status:** M1 to M4 and M6 are executed. M5 (language pairs) is pending for Thesis 2.",
], y=125, size=12)
table(s, ["Metric ID / Measure", "Definition / Formula", "Linked RQ / RO", "Baseline / Protocol"], [
    ["M1: Precision, recall, F1", "P = TP/(TP+FP); R = TP/(TP+FN); F1 = 2PR/(P+R) against the human label; pooled over six categories, per category and any-bias.", "RQ1 / RO1", "B1, B2, B2′, E1 vs E2; test part. **Executed**"],
    ["M2: F1 of each experiment and change from E1", "F1 of E1 to E8 and the paired difference of each against E1, with a 95% bootstrap interval [45].", "RQ2 / RO2", "E1 to E8; test part. **Executed**"],
    ["M3: False positives and false-positive rate", "FP and FP / (FP + TN).", "RQ1, RQ2", "Same. **Executed**"],
    ["M4: Recall change", "Recall of each experiment minus recall of E1.", "RQ1, RQ2", "Same. **Executed**"],
    ["M5: Scores per language pair", "Metrics per language pair.", "Robustness", "**Pending (Thesis 2)**"],
    ["M6: Paired significance and intervals", "Exact McNemar test on pair–category decisions [46]; grouped bootstrap intervals (2,000 resamples, seed 42).", "RQ1, RQ2", "Same pairs for all systems. **Executed**"],
], [2.1, 4.1, 1.2, 2.4], y=yy + 10, size=10)

# =============================================================================================== 13 results (template slide 14)
s = base_slide("12. Results Obtained So Far", notes=(
    "All numbers are on the 1,010 held-out test pairs, scored against human labels. The judge for E1, E2, B2-prime is Gemini 3.6 Flash. "
    "Read the table from top to bottom. The released rules (B1) find most cases but raise 855 false alarms. The released judge (B2) cuts that to 494. "
    "Our judge without evidence, E1, has 190 false alarms, and with evidence, E2, 182. F1 goes from 0.413 to 0.465. That is a gain of 0.053. The interval of the gain is 0.013 to 0.097 and the McNemar p-value is 0.021. "
    "Please say clearly: the gain is small but statistically clear. Recall is lower than the released judge: 0.536 against 0.730. "
    "B2-prime was added after the RQ1 and RQ2 results were known, and I label it that way. "
    "Last row: ablations from the second run, keyword evidence is the main source of the gain."))
yy = bullets(s, [
    "**Setup:** held-out test part, 1,010 pairs, 237 positive labels, six categories pooled; judge Gemini 3.6 Flash, temperature 0.1, same prompt and examples for E1 and E2; scored against human labels.",
    "**Reproduce:** notebooks 06, 08, 09 and the saved answer files (judge_raw.jsonl); split with seed 42.",
], y=125, size=12)
table(s, ["Exp. ID", "Setup / Method / Baseline", "Result (M1 = P / R / F1; FP = false positives)", "Linked RQ / RO", "Observation"], [
    ["B1", "Released heuristic (rules)", "P .203, R .920, F1 .333; FP 855", "RQ1 / RO1", "Finds most cases, many false alarms"],
    ["B2", "Released judge (Gemini 2.5 Flash)", "P .259, R .730, F1 .383; FP 494", "RQ1 / RO1", "Fewer false alarms, lower recall"],
    ["B2′", "Base judge design re-run with our model (added after results were known)", "P .262, R .595, F1 .364; FP 397", "RQ1 / RO1", "Newer model alone does not explain the gain"],
    ["E1", "Our judge, no evidence", "P .369, R .468, F1 .413; FP 190", "RQ1, RQ2", "Control for the evidence effect"],
    ["E2", "Our judge, full evidence report", "P .411, R .536, F1 **.465**; FP 182", "RQ1 / RO1", "+0.053 over E1 (95% CI 0.013 to 0.097; McNemar p = 0.021)"],
    ["E3 to E8", "Ablations, second run (E1 .414, E2 .464): E3 .421, E4 .471, E5 .456, E6 .459, E7 .425, E8 .441", "Keyword alone +0.045 (CI 0.013 to 0.082); semantic alone +0.028; entity alone +0.012 (not clear)", "RQ2 / RO2", "Keyword evidence gives most of the gain"],
], [0.8, 3.0, 3.1, 1.0, 2.5], y=yy + 10, size=10, highlight_rows=(4,))

# =============================================================================================== 14 analysis (template slide 15)
s = base_slide("13. Results Analysis and RQ-wise Findings", notes=(
    "What do the numbers mean? RQ1: evidence helps a little overall, mostly by removing false alarms: 494 down to 182 against the released judge. The price is lower recall. "
    "It is better than the base design re-run with our model by 0.101. About half of that distance comes from our prompt and inputs and half from the evidence, and the first half is not statistically clear. "
    "Now be honest about gender. Gender goes from 0.698 to 0.731, but this is not clear (p = 0.38), and it is below the released judge, 0.820. The problem is precision: 37 false positives against 9, and 33 of the 37 are outside the categories the rules flagged. "
    "This view was made after I saw the test results, so it is an explanation, not a result. I did not re-read the texts, so I cannot say if these are judge errors or gaps in the labels. "
    "For small categories, cultural and religious improve against the base design, but religious has only 18 positives. Racial and social: our judge found none. "
    "RQ2: keyword evidence is the main gain. Removing it costs 0.043. Entity evidence adds nothing overall. E4 is the best at 0.471, but I picked it after seeing the test results, so E2 stays the main setting."))
yy = bullets(s, [
    "**What they show:** evidence helps a little, mostly by cutting false alarms (494 to 182 against the released judge, 397 to 182 against B2′). The price is recall (0.536 against 0.730).",
    "**Against the closest baselines:** E2 is above B2 by 0.082 (CI 0.017 to 0.142) and above B2′ by 0.101 (CI 0.055 to 0.141). E1 is above B2′ by 0.049, not clear (CI −0.007 to 0.097).",
    "**Still insufficient:** gender alone, and the small categories (racial 6, social 4, religious 18 positives).",
], y=125, size=11.5)
table(s, ["Research Question", "Evidence Obtained", "Interpretation / Finding", "Current Answer / Pending Work"], [
    ["RQ1",
     "Pooled F1 0.413 to 0.465 (p = 0.021). Gender 0.698 to 0.731 (+0.033, CI −0.015 to 0.097, p = 0.38), released judge 0.820. Against B2′: cultural +0.126, religious +0.175 (18 positives), sociocultural −0.072 (not clear). Racial and social: none found.",
     "Small but clear gain for six categories pooled. For gender the gap is in precision (37 false positives against 9 for the released judge; 33 of 37 outside the categories flagged by the rules). This is an explanation made after the test results, not a result. The judge's reasons say “same meaning” or “mistranslation, not bias” for sociocultural, racial, social.",
     "**Answered** for six categories pooled. **Partial** for gender. **Not conclusive** for small categories. Pending: other judge models, error analysis, external gender check."],
    ["RQ2",
     "Keyword alone +0.045; removing it from E2 costs 0.043 (CI 0.017 to 0.075). Semantic alone +0.028. Entity alone +0.012 (CI −0.012 to 0.038). Every setting with keyword evidence beats E1 and B2′.",
     "Keyword evidence drives the gain; semantic helps a little; entity adds nothing overall. E4 (no entity) is best at 0.471, but it was picked after the test results, so E2 stays the main setting.",
     "**Answered** for six categories pooled. One judge model, one dataset, 70 unadjusted comparisons; small categories are descriptive only."],
], [1.0, 3.5, 3.6, 2.3], y=yy + 8, size=9)

# =============================================================================================== 15 progress (template slide 16)
s = base_slide("14. Detailed Progress Achieved During Thesis 1", notes=(
    "Progress is shown by work package, not by one percentage. The mid report gave only a relative plan, so the dates below are the actual dates from my repository history; they are approximate. "
    "Deviations: the API credit ended during the runs, three stops in total, so some runs were delayed by a few days. The RQ2 run also judged E1 and E2 a second time, because the first answer file was not attached. That cost extra but gave a free stability check. "
    "Writing is the only work package still ongoing. The report page numbers and commits make every item inspectable."))
yy = bullets(s, [
    "Progress by work package. The mid report gave a relative plan, so actual dates are shown (from the repository history, approximate).",
    "**Deviations:** runs stopped three times for API credit or spending limits (resumed from saved answers); E1 and E2 were judged twice in the RQ2 run (extra cost, gave a stability check).",
    "**Artifacts:** report sections, notebooks 04a to 09, result files, journal paper draft (24 Dec 2026).",
], y=125, size=12)
table(s, ["Work Package", "Planned Deliverable", "Actual Output / Evidence", "Status / Remaining Work"], [
    ["WP1: Literature / gap", "Literature review and gap analysis", "Review extended; table of 12 core papers; 46 references (Report Section 4)", "**Completed**"],
    ["WP2: Method / data", "Base pipeline rebuilt and checked; leakage-safe split", "Partial reproduction (Table 4 matched, Table 3 not). Grouped split, labels, evidence report, notebooks 06, 08 (13 to 14 Dec 2026)", "**Completed**"],
    ["WP3: Approach / build", "Judge pipeline; experiments RQ1, RQ2", "E1, E2 run 14 to 15 Dec; E3 to E8 run 18 to 19 Dec; B2′ run late Dec 2026; judge_raw.jsonl", "**Completed.** Delayed by credit stops"],
    ["WP4: Evaluation / writing", "Analysis, report, paper", "Result files in results/; Thesis 1 report; paper draft 24 Dec 2026", "**Ongoing** (about 50%, student estimate): thesis chapters, paper limits and conclusion"],
], [1.7, 2.3, 4.0, 2.4], y=yy + 12, size=10.5)

# =============================================================================================== 16 challenges (template slide 17)
s = base_slide("15. Challenges, Iterations and Supervisor Feedback", notes=(
    "Not everything worked the first time. The reproduction of the base paper only matched in Table 4. Table 3 did not match: agreement was 12.77 percent against 48.79 in the paper, and the original code was not reachable. I report it as a partial reproduction and do not use it for RQ1 or RQ2. "
    "API credit stopped the runs three times; I resumed from saved answers, so nothing was lost. "
    "B2-prime was added because the released judge differs from ours in model and design. Its result, 0.364, is not clearly different from the released judge, so the newer model alone does not explain the gain. "
    "I also considered re-checking the labels, but that needs more annotators, so I did not plan it. "
    "Supervisor feedback changed the work: the leakage question led to the grouped split. The supervisor also reviewed my methodology diagram: bigger font, done; highlight base model and our results in the tables, done in the paper; send a more relevant base paper, still pending."))
yy = bullets(s, [
    "What was tried, what happened, and why each approach was kept, changed or dropped.",
], y=125, size=12.5)
table(s, ["Challenge / Attempt", "What Was Tried", "Outcome / Decision", "Effect on Plan"], [
    ["Reproducing the base paper's Table 3", "Rebuilt detector and judge from the paper text; code repository not reachable.",
     "Table 4 and language-pair ranking matched; Table 3 did not (agreement 12.77% against 48.79%). Kept as a partial reproduction, not used in RQ1 or RQ2.", "No change to the RQs"],
    ["API credit and spending limits", "RQ1 and RQ2 runs on Kaggle with a paid key.",
     "Runs stopped three times; resumed from saved answers; cost guard before each run. First RQ2 run re-judged E1 and E2 (answer file not attached).", "Delay of a few days; extra cost; gave a stability check"],
    ["Released judge differs from ours in model and design", "Re-ran the base judge design with our model (B2′) after the results were known.",
     "B2′ F1 0.364, not clearly different from the released judge (0.383). Kept as a baseline, labelled as added later.", "Gender explanation rewritten"],
    ["Label re-check and a second dataset", "Considered to handle label noise and small categories.",
     "Needs more annotators; no other dataset with these six categories and human labels is known to us. Not planned.", "Gender-only external check proposed for Thesis 2"],
    ["Supervisor feedback (13 Oct, 18 Nov, 1 Dec visits)", "Leakage question; code and reproduction guidance; paper write-up review. Diagram review: bigger font; highlight base model and our results; send a more relevant base paper.",
     "Grouped split by source added. Diagram font enlarged; highlights added in the paper tables.", "Sending a more relevant base paper: **pending**"],
], [2.0, 2.8, 3.8, 1.8], y=yy + 12, size=9.5)

# =============================================================================================== 17 discussion (template slide 18)
s = base_slide("16. Discussion, Limitations and Threats to Validity", notes=(
    "What the results mean: showing a judge the evidence helps a little, mostly by removing false alarms, and keyword evidence did the work. "
    "Unexpected: gender does not clearly improve, and our judge finds almost nothing in sociocultural, racial and social cases. "
    "Limits, honestly: some categories have very few positives, human labels were not re-checked, one dataset and one judge model. B2-prime, the flagged-category view and the choice of E4 were made after I saw the test results. I say so in the report and they did not change any setting. "
    "What I can fix in Thesis 2: other judge models, a quantitative error analysis, an external gender check. What stays: one released dataset, labels not re-checked, and dependence on an LLM judge."))
yy = bullets(s, [
    "**What the results mean:** evidence gives a small gain mostly by removing false alarms, and keyword evidence does the work. This supports the gap, with a narrower claim than the proposal [9], [21].",
    "**Unexpected:** gender is not clearly better with evidence, and almost no sociocultural, racial or social case is found.",
    "**Can be fixed in Thesis 2:** other judge models, error analysis, external gender check. **Inherent:** one released dataset with few positives in some categories, labels not re-checked, dependence on an LLM judge.",
], y=125, size=11.5)
table(s, ["Limitation / Threat", "Potential Effect on Findings", "Mitigation / Future Action"], [
    ["Very few positives in some categories (racial 6, social 4, religious 18)", "No conclusion for them; F1 jumps with one pair.", "Marked descriptive only; more data or another dataset in Thesis 2."],
    ["Gender false positives, most outside the categories the rules flagged (37 against 9 for the released judge)", "Gender result not clear. Some may be gaps in the labels; not checked against the texts.", "Quantitative error analysis; gender refinement on the development part only; external gender check."],
    ["One dataset, one judge model, one setting", "Findings may not hold for other models or data.", "Two further judge models (Claude Haiku 5.5, GPT-5.4 nano) in Thesis 2."],
    ["Human labels may contain errors; sample not random", "Scores may be higher or lower than true values.", "Not re-checked (needs more annotators). Results given with intervals."],
    ["B2′, the flagged-category view and the choice of E4 were made after test results were seen", "Could look like tuning on the test part.", "Labelled as such; no setting was changed; E2 stays the main setting."],
    ["Judge varies between calls (5.6% of pairs changed labels)", "Single-pair labels can change.", "Pooled F1 changed by at most 0.001 in the repeat run."],
], [3.3, 2.8, 3.3], y=yy + 8, size=9.5)

# =============================================================================================== 18 conclusion (template slide 19)
s = base_slide("17. Conclusion and Readiness for Thesis 2", notes=(
    "To summarise. The gap: the judge never sees the evidence behind the flag. In Thesis 1 I built a leakage-safe protocol, an evidence report and a judge pipeline, and compared one judge with and without evidence on 1,010 held-out pairs. "
    "Pooled F1 rose from 0.413 to 0.465, mainly because false alarms fell. Keyword evidence gave most of it. "
    "RQ1 and RQ2 are answered for the six categories pooled, with limits. Gender and the small categories remain open. "
    "Before Thesis 2: approval of the six-category scope and RQ wording, confirm the dataset licence, and a budget for new judge runs, which I estimated at about 1 to 3 dollars per model from our token counts."))
yy = bullets(s, [
    "**Summary:** the judge never saw the evidence behind a flag. With the evidence report, pooled F1 rose from 0.413 to 0.465 on 1,010 held-out pairs, mainly because false alarms fell; keyword evidence gave most of the gain.",
    "**RQ status:** RQ1 answered for six categories pooled, partial for gender, not conclusive for the small categories. RQ2 answered.",
    "**Needed before / during Thesis 2:** approval of scope and RQ wording, dataset licence check, budget for new judge runs.",
], y=125, size=12)
yt = table(s, ["Readiness Area", "Evidence Available", "Status / Condition for Thesis 2"], [
    ["Scope, RQs and methodology", "RQ1, RQ2 answered; design implemented (Report Sections 6, 7, 10)", "**Action required:** approval of six-category scope and new RQ wording"],
    ["Data / resources / permissions", "Dataset available and prepared; judge answers saved", "**Dependency:** confirm licence; budget for new judge runs (about 1 to 3 USD per model, estimated)"],
    ["Approach / implementation", "Notebooks 06, 08, 09; stored answers", "**Ready.** Next validation: other judge models"],
    ["Evaluation / results / artifacts", "Section 11 and the result files", "**Ready.** Remaining: error analysis, language-pair check, external gender check"],
], [2.2, 3.5, 3.7], y=yy + 8, size=10)
box(s, 50, yt + 12, 900, 80, "FINAL STATEMENT", [
    "The research is ready to proceed to Thesis 2 under the conditions above. The remaining gap is gender and the small categories; the planned error analysis, other judge models and external gender check are meant to close it."], size=11)

# =============================================================================================== 19 plan (template slide 20)
s = base_slide("18. Remaining Work Plan for Thesis 2", notes=(
    "This is the plan for Thesis 2, six months, M1 to M6. Each activity is linked to a question and a deliverable. "
    "One: a quantitative error analysis from the saved predictions, by code, no new annotation, plus a language-pair check. "
    "Two: checks with two more judge models, Claude Haiku 5.5 and GPT-5.4 nano, running B2-prime, E1 and E2 with frozen settings. The success criterion is written before the runs: E2 should stay above B2-prime inside each model. "
    "Three: an exploratory refinement for gender and the weak categories on the development part only. A change counts as an improvement only if it also holds on unseen data. The test part is not used to judge any change. "
    "Four: a gender-only external check on another dataset if licence and labels allow. "
    "Then the journal paper, the thesis writing, review and defence. This plan still has to be agreed with the supervisor."))
yy = bullets(s, [
    "Only remaining work is listed. Each activity is linked to an RQ / RO / contribution and a deliverable.",
    "Success criterion for the extra judge models is written before the runs (E2 stays above B2′ in pooled F1 inside each model). Gender refinement uses the development part only and counts as an improvement only if it holds on unseen data.",
    "Relative months: M1 is the first month of Thesis 2. The plan has to be agreed with the supervisor.",
], y=125, size=11.5)
rows = [
    ("Check dataset licence; confirm permissions (data)", (1,)),
    ("Quantitative error analysis and language-pair check (RQ1, RQ2 / C3): error tables", (1, 2)),
    ("Checks with two further judge models: B2′, E1, E2 (RQ1, RQ2 / C2): comparison table", (1, 2, 3)),
    ("Gender refinement on development part; external gender check (RQ1 / C1, C2): result table", (2, 3, 4)),
    ("Result interpretation and discussion (all / C1 to C3)", (3, 4, 5)),
    ("Journal paper and thesis writing, supervisor review (all): paper, thesis document", (3, 4, 5, 6)),
    ("Revision, final submission and defence preparation (all): final thesis, slides", (5, 6)),
]
cells = [[t] + ["■" if m in ms else "" for m in range(1, 7)] for t, ms in rows]
table(s, ["Task / Activity", "M1", "M2", "M3", "M4", "M5", "M6"], cells, [6.2, .7, .7, .7, .7, .7, .7], y=yy + 12, size=10, center_cols=(1, 2, 3, 4, 5, 6), row_h=34)

# =============================================================================================== 20 GenAI (template slide 21)
s = base_slide("19. Research Integrity, Reproducibility and GenAI Declaration", notes=(
    "I used Claude Code, an AI coding assistant, for coding, analysis scripts and drafting. I ran every notebook myself on Kaggle with my own key, I compared the numbers in the report with the saved result files, and I checked new references against publisher or anthology pages. "
    "Gemini 3.6 Flash is the judge model inside the experiments. It is the object of the study, not a source of research claims. "
    "To reproduce: the repository has the notebooks, the split with seed 42, the prompt configuration id, and the raw judge answers."))
yy = bullets(s, [
    "**Declared:** Claude Code (Anthropic) for coding, analysis scripts, drafting and reference checking. Gemini 3.6 Flash as the judge under study.",
    "**Verified:** notebooks run by the student; report numbers compared with the saved result files; new references checked against publisher or anthology records; AI is not cited as a source of any research claim.",
    "**To reproduce:** notebooks 06, 08, 09; split seed 42; prompt configuration id b57ffb02b7; raw answer files.",
], y=125, size=11.5)
table(s, ["Artifact / Tool", "Purpose / Version", "Verification / Reproducibility Evidence", "Location"], [
    ["Claude Code (Anthropic)", "Coding, analysis, drafting, reference checking.", "Notebooks run by the student on Kaggle with her own key; numbers checked against saved CSV / JSON results; references checked against records.", "Report Section 16"],
    ["Gemini 3.6 Flash (Google), paid API", "The LLM judge that is the object of the study; temperature 0.1, thinking medium, JSON schema output.", "All answers stored raw; invalid answers retried up to five times; repeat check on 60 pairs; scores come from stored answers.", "Report Sections 9, 10, 16"],
    ["Code / scripts", "Notebooks 06 (RQ1), 08 (RQ2), 09 (B2′); prompt configuration b57ffb02b7.", "Run instructions in the notebooks; output logs; the RQ2 notebook stops if the prompt differs from the RQ1 one.", "Repository: translation_tangles/notebooks"],
    ["Dataset / environment", "Released 1,439-pair dataset; spaCy en_core_web_sm; Kaggle; split seed 42.", "Split file, seed and package versions recorded; no source or reference in both parts (code check).", "Repository: translation_tangles/results"],
], [1.9, 2.8, 3.7, 2.0], y=yy + 10, size=10)

# =============================================================================================== 21 references (template slide 22)
s = base_slide("20. References", notes="These are the key sources used in the slides. The Thesis 1 final report cites 46 distinct references, and the numbers here are the same as in the report.")
yy = bullets(s, [
    "Key sources shown here; the final report cites 46 distinct references (IEEE style, same numbers).",
], y=125, size=12.5)
left = [
    "[1] L. Zheng et al., “Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena,” arXiv:2306.05685, 2023. [Online]. Available: https://arxiv.org/abs/2306.05685.",
    "[2] B. Savoldi, M. Gaido, L. Bentivogli, M. Negri, and M. Turchi, “Gender Bias in Machine Translation,” Trans. ACL, vol. 9, 2021, pp. 845–874, doi: 10.1162/tacl_a_00401.",
    "[3] B. Savoldi, J. Bastings, L. Bentivogli, and E. Vanmassenhove, “A Decade of Gender Bias in Machine Translation,” Patterns, 2025, doi: 10.1016/j.patter.2025.101257.",
    "[8] S. Sandoval, J. Zhao, M. Carpuat, and H. Daumé III, “A Rose by Any Other Name would not Smell as Sweet: Social Bias in Names Mistranslation,” in Proc. EMNLP 2023, pp. 3933–3945, doi: 10.18653/v1/2023.emnlp-main.239.",
    "[9] M. F. A. Sayeedi et al., “Ready to Translate, Not to Represent? Bias and Performance Gaps in Multilingual LLMs Across Language Families and Domains,” in Findings of ACL 2026, pp. 1367–1391, doi: 10.18653/v1/2026.findings-acl.68.",
    "[10] M. Honnibal, I. Montani, S. Van Landeghem, and A. Boyd, “spaCy: Industrial-Strength Natural Language Processing in Python,” Zenodo, 2020, doi: 10.5281/zenodo.1212303.",
    "[13] Yan et al., “Automatic Reference-Free Fine-Grained Machine Translation Error Detection via Named Entity Recognition and Back-Translation,” in ICIC 2024, doi: 10.1007/978-981-97-5672-8_26.",
]
right = [
    "[15] Y. Wang, “Identifying Translation Biases of Cognate Terms in Chinese Textbooks: A GloVe-Based Method with Semantic Similarity Analysis,” ScienceDirect, 2025. [Online]. Available: https://www.sciencedirect.com/science/article/pii/S2772941925001188.",
    "[16] C. Liu and Y. Wen, “Research on Information Distortion Control in Real-Time News Translation Based on Machine Translation and Semantic Similarity Evaluation,” IEEE Xplore, 2025. [Online]. Available: https://ieeexplore.ieee.org/document/11085825.",
    "[20] X. Fu and W. Liu, “How Reliable is Multilingual LLM-as-a-Judge?,” in Findings of EMNLP 2025, pp. 11040–11053, doi: 10.18653/v1/2025.findings-emnlp.587.",
    "[21] W. Li et al., “Curse of Knowledge: Your Guidance and Provided Knowledge are Biasing LLM Judges in Complex Evaluation,” in Findings of EMNLP 2025, pp. 14900–14924, doi: 10.18653/v1/2025.findings-emnlp.805.",
    "[25] Y. Tian et al., “Beyond Literal Mapping: Benchmarking and Improving Non-Literal Translation Evaluation,” in Proc. ACL 2026 (Long Papers), pp. 4490–4524, doi: 10.18653/v1/2026.acl-long.205.",
    "[45] B. Efron and R. J. Tibshirani, An Introduction to the Bootstrap. New York, NY, USA: Chapman & Hall, 1993.",
    "[46] Q. McNemar, “Note on the Sampling Error of the Difference Between Correlated Proportions or Percentages,” Psychometrika, vol. 12, no. 2, 1947, pp. 153–157, doi: 10.1007/BF02295996.",
]
for col, items in ((50, left), (510, right)):
    tb = s.shapes.add_textbox(px(col), px(yy + 20), px(440), px(480)); tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Emu(0)
    for i, t in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.space_after = Pt(7)
        run(p, t, 9.5)

out = os.path.join(HERE, "Thesis1_Final_Presentation_MariamZahid_25i-7610.pptx")
prs.save(out); print("saved", out, "slides", len(prs.slides))
