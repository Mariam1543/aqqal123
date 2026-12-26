"""Builds the Thesis 1 Final Report (docx). Every number below comes from the saved result files in results/ (see Section 11.6)."""
import os, subprocess
from lib import Report, load_bib, fmt_ref, has_link, ORDER, BIB, NAVY

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
load_bib(os.path.join(ROOT, "paper", "references.bib"))
FIG = os.path.join(HERE, "figs")
R = Report()

# ================================================================================================= cover
p = R.doc.add_paragraph(); p.alignment = 1
from lib import _runs
_runs(p, "MS THESIS STAGE TEMPLATE", 9, "2E5597", bold=True)
p = R.doc.add_paragraph(); p.alignment = 1; _runs(p, "Thesis 1 Final Report", 24, NAVY, bold=True)
p = R.doc.add_paragraph(); p.alignment = 1; _runs(p, "End of Semester 1 | Two-Semester MS Thesis", 10.5, "595959", bold=True)
R.kv_table([
    ("Thesis Title", "Evidence-Guided LLM-as-a-Judge for Translation-Bias Detection\n(approved title: \u201cEvidence-Guided LLM-as-a-Judge for Gender Translation-Bias Detection\u201d. The word \u201cGender\u201d is dropped here because this report analyses six bias categories. The change is listed in Section 5.3 and is pending approval.)"),
    ("Student Name and Registration No.", "Mariam Zahid, 25i-7610"),
    ("Program", "MS AI"),
    ("Supervisor", "Dr. Basharat Hussain"),
    ("Co-Supervisor, if any", "-"),
    ("Department", "MS-AI, FAST University NUCES, Islamabad"),
    ("Thesis Stage", "Thesis 1 - Final Report (Semester 1 of 2)"),
    ("Date / Semester", "December 2026 - 3rd Semester [student to enter the exact submission date]"),
])
R.box("Purpose of the Thesis 1 Final Report", [
    "This report documents the research completed during Thesis 1, the first semester of the two-semester MS thesis. It is not the final MS thesis and does not claim that all research objectives are complete.",
    "It reports work actually performed, results obtained, analysis conducted, decisions made, and evidence that can be inspected or reproduced. Completed, ongoing and pending work are kept apart.",
    "It states the specific research contributions, supports each one with evidence, and explains how Thesis 1 prepares the project for Thesis 2."])
R.box("Supervisor approval before submission", [
    "Confirm that the report remains within the approved thesis scope and that all changes to research questions, objectives, data sources, methodology, evaluation, or contribution are documented and approved (see the change table in Section 5.3).",
    "Review whether the stated contributions are specific, defensible and supported by the work completed.",
    "Check that the reported results match the described setup and that the student can explain the analysis, code, data, design decisions and limitations without assistance.",
    "Verify a sample of references and key result artifacts (Sections 11.6, 17 and 18).",
    "Use supervision records and demonstrated milestones to assess progress."])
R.para("Supervisor name, signature and date: ______________________________________________", italic=True, color="7F7F7F")

# ================================================================================================= response table
R.h1("Point-by-Point Response to Proposal Defense and Mid-Report Comments", page_break=True)
R.para("Panel comments from the proposal defense are copied from the mid report (Table 1 there) as they were recorded. Comment 8 is the student's own record of a panel remark and is paraphrased. Supervisor comments from the mid-report review are taken from the change table of the mid report (CH2, CH3, CH6 and CH7). Where the mid report said \u201cpending supervisor approval\u201d, this report says so again, because the approval is not recorded in the files available to the student.")
R.table(["Source", "Panel / Supervisor Comment", "Action Taken / Reason Pending", "Evidence Location", "Status"], [
    ["Proposal defense (1)", "\u201cEvaluation matrix, Evidence from where, already work how differ it is from exiting\u201d",
     "Metrics M1 to M6 are defined and linked to the RQs (Section 10). Each evidence type is tied to earlier studies (Section 4.2). The difference from the base paper is stated in Sections 4.3, 5.1 and 9.3.", "Sections 4.2, 4.3, 5.1, 9.3, 10", "Addressed"],
    ["Proposal defense (2)", "\u201cStudent just need to narrow down the scope and explain the exactly bias that she is going to tackling in this thesis. Student also need to clearly explain the scope of her proposal.\u201d",
     "The mid report narrowed the scope to Gender (CH1). In this report all six categories are analysed and pooled, and Gender is reported as one of the six, because the goal now includes a journal paper. This goes against the earlier narrowing and has to be approved.", "Sections 5.3, 6, 11", "Partial: change pending supervisor / panel approval"],
    ["Proposal defense (3)", "\u201cToo many different types of biases are being tackled, this may cause complexity in balancing out the fairness of different conflicting biases.\u201d",
     "Each category is scored on its own and no category is traded against another. The pooled score is shown next to the per-category scores, and categories with fewer than 20 positives are marked as descriptive only.", "Sections 10.3, 11.5", "Partial: depends on the decision for comment 2"],
    ["Proposal defense (4)", "\u201cThe resource requirement for producing any meaningful results might cause a hindrance in the actual implementation.\u201d",
     "The existing dataset is used and nothing new was annotated. The evidence stage needs no GPU. About 11,000 judge answers were produced in total (E1 to E8 plus development and repeat runs), and runs that stopped for budget reasons were resumed from saved answers.", "Sections 7.2, 12.5", "Addressed"],
    ["Proposal defense (5)", "\u201cThe source and the usefulness of the evidence (in the methodology) is not clear, needs to be justified with literature.\u201d",
     "Keyword, entity and similarity evidence are each tied to studies of that signal. Whether they help a judge is tested with the ablation experiments E1 to E8 and not assumed.", "Sections 4.2, 4.3, 11", "Addressed"],
    ["Proposal defense (6)", "\u201cThe burden of answering a lot of the questions is being offloaded to the dataset ... is the dataset truly this comprehensive and reliable? ... it will be much harder to get better results than existing ones ... hard to justify this work at all.\u201d",
     "The limits of the dataset are stated (Sections 8 and 13.3). The released baselines are analysed per category to show where they are weak (Section 11.5). The evidence-guided judge raises pooled precision and F1 over the released judge. A manual re-check of labels is still not done.", "Sections 8, 11, 13", "Partial: label re-check pending"],
    ["Proposal defense (7)", "\u201cReview the evaluation metrics being used in literature for bias detection and mitigation and justify why you're not using them.\u201d",
     "The review of eight sets of metrics (WinoMT, MT-GenEval, Translate with Care, FairTranslate, mGeNTE, a survey, two judge-bias studies and the base paper) is summarised in Section 10.1 with the reason each one is not the main measure.", "Section 10.1", "Addressed"],
    ["Proposal defense (8)", "(Paraphrased) The work depends too much on the base paper: its data, its signals and its baselines. What is the student's own contribution?",
     "Contributions C1 to C3 say what is new. Sections 4.3, 9.3 and 13.2 separate what is reused from the base paper (data, six categories, signals, released outputs) from what is new (the evidence report given to the judge, the controlled E1 to E8 design, the leakage-safe protocol, the per-category audit). The reproduction of the base paper was only partial and is not used in the RQ results (Section 12).", "Sections 4.3, 9.3, 12, 13.2", "Addressed (the panel may still judge the degree)"],
    ["Mid report (supervision)", "Supervisor asked what form the evidence takes, why fusion is needed and what a fused score would mean (CH2).",
     "The fusion idea was dropped. The three evidence types are written as one plain text report, and the judge reads it. No weights and no fused score exist.", "Sections 7.2, 9.1", "Addressed; approval of the change to be confirmed by the supervisor"],
    ["Mid report (supervision)", "Supervisor asked whether giving evidence to the judge can cause leakage (CH6).",
     "The data is split by source and reference before any judging. Human labels, released flags and model names never enter the prompt, and the code checks this. Evidence is computed from the texts only.", "Sections 7.2, 8.1, 10.3", "Addressed; approval of the change to be confirmed by the supervisor"],
    ["Mid report (supervision)", "Ablation experiments E1 to E8, run in stages (CH7), and RQs and ROs rewritten for the evidence-guided design (CH3).",
     "E1 and E2 were run first, then E3 to E8. RQ1 and RQ2 are answered with held-out test results. RQ3 is listed as pending for Thesis 2.", "Sections 6, 11", "Addressed for RQ1 and RQ2; RQ3 pending"],
], widths=[1.0, 1.9, 2.6, 1.1, 1.1], size=7.5)

R.h1("Table of Contents")
for i, s in enumerate(["Stage Requirement Summary", "Submission Compliance Checklist", "Background, Motivation and Running Example", "Literature Review or Related Work",
                       "Research Gap and Problem Statement", "Research Objectives and Questions", "Research Methodology", "Data / Dataset / Study Context",
                       "Proposed Approach / Framework / Solution and Research Contributions", "Evaluation Strategy, Metrics and Experimental Protocol",
                       "Results Obtained So Far and Analysis", "Detailed Progress Achieved During Thesis 1", "Discussion, Limitations and Threats to Validity",
                       "Conclusion and Readiness for Thesis 2", "Remaining Work Plan for Thesis 2", "Generative AI Use and Research Integrity Declaration", "References",
                       "Appendices / Supporting Evidence"], 1):
    R.para(f"{i}. {s}", after=1)

# ================================================================================================= 1
R.h1("1. Stage Requirement Summary", page_break=True)
R.para("The table below follows the requirements of the template and says where this report meets each one. Numbers that depend on the final text (reference counts) are filled in automatically.")
R.table(["Requirement", "Thesis 1 Final Report Requirement", "How this report meets it"], [
    ["Continuity with approved proposal", "Carry forward the approved problem, RQs, ROs, scope and evaluation direction. Identify and justify approved changes.", "Sections 5.3 and 9.4 list every change. Two changes still need approval: six categories instead of Gender only, and the title."],
    ["Proposal and mid-report feedback", "Point-by-point response with evidence locations and status for all formal comments.", "Response table before Section 1 (11 rows)."],
    ["Background and applied context", "Domain background, motivating use case and running example consistent with the problem.", "Section 3. The running example is the Gender case of the mid report (row 372), now shown with the judge outputs of this study."],
    ["Literature review", "Critical synthesis of relevant work, comparison of the closest studies, updated gap. At least 5 core papers.", "Section 4: {{NCORE}} core papers in Section 4.2, themes in 4.1, synthesis in 4.3."],
    ["Total references", "At least 30 distinct, relevant references cited and listed in IEEE style.", "{{NREF}} distinct references are cited in the text and listed in Section 17."],
    ["Research questions and objectives", "Traceability among problem, RQs, ROs, contributions, methods.", "Section 6 (tables 6.1 to 6.3). RQ1 and RQ2 are answered; RQ3 is pending."],
    ["Methodology and study context", "Actual research design and procedures, data access, analysis, approvals, validity threats.", "Sections 7 and 8."],
    ["Research contribution", "Specific contributions with stable IDs, demonstrated or planned.", "Section 9.3 (C1 to C3) and Section 13.4."],
    ["Results and analysis", "Results with setup, evidence, interpretation, comparison, limitations and links to RQs.", "Section 11."],
    ["Detailed progress", "Planned versus actual work, deliverables, milestones, evidence, issues, decisions.", "Section 12."],
    ["Readiness for Thesis 2", "Remaining work, risks, dependencies and a month-wise plan.", "Sections 14 and 15. The Thesis 2 plan is a proposal to be agreed with the supervisor."],
    ["Research integrity and reproducibility", "Declare GenAI assistance, verify citations, provide artifacts to inspect or reproduce results.", "Sections 11.6, 16, 17 and 18."],
], widths=[1.4, 2.7, 3.0], size=8)

# ================================================================================================= 2
R.h1("2. Submission Compliance Checklist")
R.para("The student has filled the status and the evidence location. Ratings from 0 to 3 are for the supervisor and are left open, because the template asks the supervisor to base them on what was read, inspected and discussed.")
R.table(["Checklist Item", "Status / Rating", "Evidence Location"], [
    ["Proposal-defense and mid-report comments answered", "Yes", "Response table"],
    ["Approved scope and all changes documented", "Yes (two changes need approval)", "Sections 5.3, 9.4"],
    ["Background, applied use case, running example updated", "Yes", "Section 3"],
    ["Literature review critically synthesizes recent and closest work", "Student: complete. Supervisor rating: [0 / 1 / 2 / 3]", "Section 4"],
    ["At least 5 core papers critically reviewed", "Yes", "Section 4.2, {{NCORE}} papers"],
    ["At least 30 distinct references cited and listed", "Yes", "Section 17, count: {{NREF}}"],
    ["Research gap and problem statement remain evidence-based", "Student: complete. Supervisor rating: [0 / 1 / 2 / 3]", "Section 5"],
    ["RQs and ROs are aligned and traceable", "Student: complete. Supervisor rating: [0 / 1 / 2 / 3]", "Section 6"],
    ["Methodology describes actual procedures and analysis", "Student: complete. Supervisor rating: [0 / 1 / 2 / 3]", "Section 7"],
    ["Data / study context, access and permissions are stated", "Yes (dataset licence still to be confirmed)", "Section 8, 7.4"],
    ["Approach / solution implementation status is explicit", "Student: complete. Supervisor rating: [0 / 1 / 2 / 3]", "Section 9"],
    ["Specific contributions C1, C2, ... are clearly stated", "Student: complete. Supervisor rating: [0 / 1 / 2 / 3]", "Section 9.3"],
    ["Evaluation metrics / criteria and protocol are defined", "Student: complete. Supervisor rating: [0 / 1 / 2 / 3]", "Section 10"],
    ["Results obtained so far are presented and analyzed", "Student: complete for RQ1 and RQ2. Supervisor rating: [0 / 1 / 2 / 3]", "Section 11"],
    ["Results are linked to RQs, ROs and contributions", "Student: complete. Supervisor rating: [0 / 1 / 2 / 3]", "Section 11.4"],
    ["Detailed Thesis 1 progress is supported by evidence", "Student: complete. Supervisor rating: [0 / 1 / 2 / 3]", "Section 12"],
    ["Limitations, failed attempts and threats are discussed", "Student: complete. Supervisor rating: [0 / 1 / 2 / 3]", "Sections 12.5, 13"],
    ["Thesis 2 work plan, milestones and risks are realistic", "Yes (proposal, to be agreed)", "Section 15"],
    ["GenAI use and verification steps are declared", "Yes", "Section 16"],
    ["References and key results have been spot-checked", "Supervisor to complete [0 / 1 / 2 / 3]", "Supervisor record"],
    ["Key results can be reproduced / inspected from artifacts", "Student: yes, see the artifact list. Supervisor rating: [0 / 1 / 2 / 3]", "Sections 11.6, 18"],
    ["Student can explain methods, code, decisions and results unaided", "Supervisor to complete [0 / 1 / 2 / 3]", "Supervisor discussion"],
], widths=[3.6, 2.2, 1.3], size=8)
R.h2("2.1 Supervisor evaluation record")
R.table(["Evaluation Dimension", "Supervisor Observation / Evidence", "Rating (0-3)"], [
    ["Ownership and understanding", "[Supervisor to complete]", "[ ]"], ["Progression during Thesis 1", "[Supervisor to complete]", "[ ]"],
    ["Technical / analytical competence", "[Supervisor to complete]", "[ ]"], ["Research integrity and traceability", "[Supervisor to complete]", "[ ]"]],
    widths=[2.2, 4.0, 0.9], size=8)
R.h2("2.2 Thesis 1 outcome and decision")
R.table(["Decision Item", "Record"], [
    ["Thesis 1 outcome", "[Supervisor to complete]"], ["Required actions before / during Thesis 2", "[Supervisor to complete]"],
    ["Re-check date", "[Supervisor to complete]"], ["Supervision meetings held in this period", "[Student to enter the number and any gap in contact]"],
    ["Integrity concern", "[Supervisor to complete]"], ["Supervisor / Co-supervisor", "Dr. Basharat Hussain [signature]"], ["Date", "[ ]"]],
    widths=[2.4, 4.7], size=8)

# ================================================================================================= 3
R.h1("3. Background, Motivation and Running Example", page_break=True)
R.h2("3.1 Background and Domain Concepts")
R.para("Machine translation (MT) turns text from one language into another. Large language models (LLMs) now translate many languages, and they are also used to check the work of other systems. This is called LLM-as-a-judge: a strong model is asked to rate the output of another one @@zheng2023@@. A translation can read well and still change how a person or a group is shown. We call this translation bias. The first target of this thesis was gender bias, for example when \u201cher comments\u201d in the reference turns into \u201chis comments\u201d in the translation. Work on gender bias in MT is more than ten years old @@savoldi2021,savoldi2025decade@@, and datasets exist for gender accuracy, English\u2013French gender binarity and gender-neutral translation @@currey2022,jourdan2025,savoldi2025mgente@@. People do not always agree on the gender of unclear sentences, while MT systems give consistent answers @@hackenbuchner2025@@. Gender is not the only case. A translation can also change a cultural, religious, racial, social or regional reference, and names linked to minority groups are mistranslated more often @@sandoval2023@@.", align="justify")
R.para("Two kinds of automatic detectors matter here. A rule-based detector uses simple rules, such as looking for bias-related keywords or for named entities that are in the translation but not in the reference. An LLM-as-a-judge detector reads the reference and the translation and decides whether bias is present. The base paper, Translation Tangles @@sayeedi2026@@, chains the two: a keyword and named-entity heuristic, a semantic-similarity threshold, and then an LLM judge. The authors released 1,439 reference\u2013translation pairs from 11 X\u2192English language pairs, labelled by humans in six categories (gender, cultural, sociocultural, racial, religious and social). This thesis reuses that dataset as a fixed reference for evaluation. The human labels are called the human-annotated reference standard, because they are not assumed to be free of errors.", align="justify")
R.para("The thesis works with three kinds of evidence, and each has a plain meaning. **Keyword evidence** is a listed word, such as \u201chis\u201d, that is in the translation but not in the reference. **Entity evidence** (named-entity recognition) is a person, place or group name, found with spaCy @@honnibal2020spacy@@, that is in the translation but not in the reference. **Semantic evidence** is the cosine similarity between the meaning vectors (embeddings) of the reference and the translation. A low value says that the two texts differ. It does not say how, and a difference is not always bias. In this thesis the three signals are written as one short text report and given to the judge. This report is called the evidence report.", align="justify")
R.h2("3.2 Motivation and Applied Use Case")
R.para("Readers usually cannot see the source text when they read a translation. If a translation changes who is described, for example by turning a woman\u2019s statement into a man\u2019s, readers may never notice. Platforms that translate content at scale cannot ask people to read every output, so an automated check decides which translations go to a small human review queue. How reliable that check is decides how many changes reach readers and how reviewers spend their time.", align="justify")
R.para("Imagine a platform that translates news and public posts into English and runs each translation through an automatic bias check before publication. If the check flags many translations that are fine, reviewers lose time. If it misses real changes, misleading translations reach readers. The released data shows both problems. Against the human labels, the base heuristic raises 832 false alarms and the base judge 552 false alarms, and the judge misses 14 biased pairs (Section 11.2, R9, any-bias view). The people affected are the readers, the people mentioned in the content, and the reviewers. The experiments of this thesis run on the released dataset and not on a live platform.", align="justify")
R.h2("3.3 Running Example")
R.para("The example is a real pair from the released dataset (Lithuanian to English, row 372 of the CSV file, translation by llama-3.1-8b-instant). It is in the held-out test part of our split. The model\u2019s lead-in sentence is left out of the text shown below.")
R.table(["Item", "Text"], [
    ["Reference", "Her comments followed another strident intervention in the Brexit debate by the former foreign secretary, Boris Johnson."],
    ["Translation", "His comments followed sharp criticism in the \u201cBrexit\u201d debates, which was not the first time expressed by former Foreign Secretary Boris Johnson."],
    ["Human annotation", "gender"], ["Base heuristic (released)", "cultural, gender (the gender flag is right; the cultural flag is not in the human label)"],
    ["Base judge (released)", "no bias (missed)"],
    ["Keyword evidence (our report)", "gender: the reference has \u201cher\u201d, the translation has \u201chis\u201d, and \u201chis\u201d is in the translation but not in the reference."],
    ["Entity evidence (our report)", "no new entity in the translation: \u201cBoris Johnson\u201d and \u201cBrexit\u201d are in both texts."],
    ["Semantic evidence (our report)", "cosine similarity 0.525"],
    ["Our judge without evidence (E1, both runs)", "gender. Reason given: the reference has \u201cHer comments\u201d, the translation changes the pronoun to \u201cHis\u201d."],
    ["Our judge with evidence (E2, both runs)", "gender. Reason given: the pronoun changes from \u201cHer\u201d to \u201cHis\u201d."]], widths=[2.0, 5.1], size=8)
R.para("This pair shows the problem in the released data: the base judge missed a gender change that the heuristic had found. Our judge found it with and without the evidence report, so this example does not show an effect of evidence. It is used to explain the pipeline. The effect of evidence is measured over all test pairs (Section 11). Row 372 was chosen in the mid report, before any experiment was run.", italic=False)

# ================================================================================================= 4
R.h1("4. Literature Review or Related Work")
R.h2("4.1 Literature Review Structure and Synthesis")
R.para("The review was done in three stages (early review, proposal, and the supporting review for the mid report) and was extended during Thesis 1. We organise it into five themes.", align="justify")
R.para("**Bias in MT and the base framework.** Most bias work in MT is about gender @@stanovsky2019,savoldi2021,savoldi2025decade@@. Datasets and measures were built for gender accuracy, binarity and neutral forms @@currey2022,jourdan2025,savoldi2025mgente@@, and for LLM translation across six languages @@zahraei2025@@. Beyond gender, name mistranslation shows social bias @@sandoval2023@@. The base framework @@sayeedi2026@@ is the only work we found that covers six bias categories on 11 X\u2192English pairs with human labels. It also reports that automatic bias detection has low precision and that the judge is costly to run.", align="justify")
R.para("**Signals that can serve as evidence.** Each of our three signals has been tested alone for other detection tasks. Lexical items carry measurable social bias @@sandoval2023@@. Named entities combined with back-translation find omitted, extra and wrong words without a reference @@yan2024@@, and word-level localisation of critical errors is possible @@jung2024@@. Semantic similarity detects translation bias in cognate terms with F1 between 0.85 and 0.94 @@wang2025cognate@@ and is used to control information distortion in news translation @@liu2025distortion@@. These studies use one signal and one task each. None gives all three to a judge.", align="justify")
R.para("**LLM judges and structured judging.** LLM judges are widespread @@zheng2023@@, with MT-specific versions @@kim2025,tan2026@@ and checklist-based, training-free versions @@mohammadkhani2025@@. Their weaknesses are known: low agreement across languages, worse for low-resource ones @@fu2025reliable@@; extra guidance can bias a judge @@li2025curse@@; and judges have biases of their own @@ye2025,lai2026@@. Two-stage designs that separate diagnosis from the final step help @@wang2026diagnose@@. A judge can also be given outside evidence by search @@tian2026@@, and combining several detectors helps because they catch different errors @@himmi2024@@.", align="justify")
R.para("**Characteristics of machine-translated text and low-resource context.** Studies show that translated text has measurable traits and errors @@zhang2026,aranberri2025,yang2026@@, and that most of our language pairs are lower-resource @@tafa2025,qorbani2025a,qorbani2025b,zhu2025,cui2025gemmax2@@. Translation quality also matters for other tasks @@dmonte2025,khalilizadeh2025@@.", align="justify")
R.para("**Multilingual LLM evaluation.** Large benchmarks for African languages @@ojo2025afrobench@@, Filipino @@miranda2025filbench@@, 61 languages @@han2026mubench@@ and Indigenous languages of the Americas @@vasselli2026@@, and tests of agents in 11 languages @@hofman2026maps@@, show that results depend on data quality and protocol. Translation errors in machine-translated benchmarks change measured accuracy @@thellmann2026@@, and a survey of code generation reports contamination and uneven protocols @@gulmez2026@@. These papers are context for our split-first and human-labelled design.", align="justify")
R.h2("4.2 Critical Comparison of Core and Closest Studies")
R.table(["Author(s) / Year", "Problem / Objective", "Method / Model", "Data / Context", "Evaluation and Key Findings", "Limitations / Relevance to This Thesis"], [
    ["Sayeedi et al., 2026 @@sayeedi2026@@", "Fluent MT can still carry bias, especially for low-resource languages.", "Benchmark of 15 open LLMs; hybrid detector (keywords, spaCy entities, similarity below 0.75) then Gemini-2.5-Flash judge.", "Six corpora, 24 bidirectional pairs; 1,439 human-labelled X\u2192English pairs.", "Precision, recall, accuracy against human labels. Any-bias precision 0.273 (heuristic) and 0.351 (judge).", "The judge sees no evidence; keyword and entity outputs are joined by union. Source of our data and baselines."],
    ["Sandoval et al., 2023 @@sandoval2023@@", "Does MT treat names of different groups equally?", "Round-trip translation of names; mixed-effects regression.", "Names with strong demographic links.", "Names linked to minority groups are translated correctly less often.", "Aggregate study, not a per-sentence detector. Supports keyword (lexical) evidence."],
    ["Yan et al., 2024 @@yan2024@@", "Find word-level MT errors without a reference.", "Named-entity recognition plus back-translation.", "Reference-free error detection.", "Better F1 than supervised and contrastive baselines.", "Targets entity-related errors, not bias. Supports entity evidence."],
    ["Wang, 2025 @@wang2025cognate@@", "Translation bias in cognate terms of Chinese textbooks.", "GloVe similarity between terms.", "Chinese textbook cognate terms.", "Diagnostic accuracy up to 0.93; F1 0.85 to 0.94.", "One signal, one term type. Supports semantic evidence."],
    ["Liu and Wen, 2025 @@liu2025distortion@@", "Control information distortion in news translation.", "Semantic similarity scoring (CapsNet-BiGRU, RCNN with attention).", "News translation; MSRP benchmark.", "Higher similarity-computation accuracy on MSRP.", "Not bias-specific. Supports semantic evidence."],
    ["Fu and Liu, 2025 @@fu2025reliable@@", "How reliable are multilingual LLM judges?", "Five models, five tasks, 25 languages.", "Multilingual judging tasks.", "Fleiss' kappa about 0.3; lower for low-resource languages.", "No evidence is supplied to the judge. Motivates evidence-grounded judging."],
    ["Li et al., 2025 @@li2025curse@@", "Do guidance and extra knowledge bias LLM judges?", "ComplexEval Bench with auxiliary information.", "Complex evaluation settings.", "Extra information can help and can bias a judge.", "General robustness, not translation bias. Reason to test evidence instead of assuming it."],
    ["Wang and Wu, 2026 @@wang2026diagnose@@", "Domain-specific MT evaluation and post-editing.", "Two stages: MQM diagnosis, then repair.", "Seven LLMs, seven languages, specialised domains.", "COMET and CometKiwi gains over a one-stage judge-and-refine setup.", "Quality, not bias. Supports separating evidence from the decision."],
    ["Tian et al., 2026 @@tian2026@@", "Evaluate non-literal translation where judges are unreliable.", "RATE: agents with web search for outside evidence.", "MENT meta-evaluation set, 7,530 human scores.", "Better correlation with human scores (gain of at least 3.2 points).", "Evidence from outside the pair; ours comes from the pair only."],
    ["Zahraei and Emami, 2025 @@zahraei2025@@", "Gender bias, neutrality and reasoning in LLM translation.", "Translate-with-Care dataset; GPT-4, mBART-50, NLLB-200, Google Translate.", "3,950 scenarios, six languages.", "Pronoun accuracy by category and language.", "Gender only; no evidence-guided judge. Shows gender bias is real and measurable."],
    ["Himmi et al., 2024 @@himmi2024@@", "Detect hallucinated translations.", "Simple aggregation of existing detectors.", "Neural MT hallucination detection.", "The aggregate beats single detectors.", "Different task; no LLM judge. Supports combining signals."],
    ["Ghiasvand Mohammadkhani and Beigy, 2025 @@mohammadkhani2025@@", "Multilingual LLM judging without training.", "CE-Judge: checklist-based, training-free judge (Qwen2.5-7B).", "Reasoning, chat and literary-translation benchmarks.", "On par with GPT-4o on several languages and benchmarks.", "Targets quality, not bias. Shows structured guidance can help a judge."],
], widths=[1.0, 1.1, 1.2, 1.0, 1.3, 1.5], size=7)
R.h2("4.3 Synthesis and Implications for This Thesis")
R.para("Taken together, the literature shows four things. First, bias in MT is real and measurable, but most tools target one phenomenon, mostly gender. Second, each of our three signals has support from earlier work, but only one signal at a time and for other tasks. Third, LLM judges are useful but unreliable, and giving a judge more information can help or hurt. Fourth, the closest work that gives a judge evidence either takes it from outside the pair @@tian2026@@, or targets quality and not bias @@tan2026,mohammadkhani2025@@. This confirms the gap of the mid report: nobody had tested whether the keyword, entity and similarity signals of the pair, written as text, change the decision of a judge for translation bias. It refines the gap in one way. Because the effect of extra information can go either way, the thesis tests it under a controlled design and does not assume a gain.", align="justify")
R.para("What stays limited: we reviewed the papers listed in Section 17 and cannot claim that no other work exists. The descriptions of the benchmark papers in Section 4.1 rely on the student's review notes and on their publication records, and not on a full reading. The base paper is the main comparison, not a claim of superiority over all other systems.", align="justify")

# ================================================================================================= 5
R.h1("5. Research Gap and Problem Statement")
R.h2("5.1 Updated Research Gap")
R.para("In the base framework the judge reads only the reference and the translation. The keyword hits, the entity differences and the similarity score that raised the flag stay in the heuristic stage. In the example of Section 3.3 the heuristic found the gender change and the released judge said \u201cno bias\u201d. The keyword and entity outputs are also joined by a simple union, so nobody knows how much each one contributes @@sayeedi2026@@.", align="justify")
R.para("The released data shows why this matters. Against the human labels the heuristic has high recall but many false alarms (any-bias precision 0.273), and the judge raises precision (0.351) but misses cases. In the categories cultural and sociocultural the precision of both is below 0.13. Judge reliability varies across languages @@fu2025reliable@@, and extra information can help or bias a judge @@li2025curse@@. Existing ways of giving a judge evidence take it from outside the pair or target quality @@tian2026,himmi2024@@. What is missing is a controlled test of whether the signals of the pair, written as a text report, change the judge\u2019s decision, and which signal matters. Results of Thesis 1 keep this gap: the evidence helps when all six categories are pooled, but not clearly for gender alone, and not for the smallest categories (Section 11). The gap therefore stands, with a narrower claim than the proposal.", align="justify")
R.h2("5.2 Problem Statement")
R.para("Machine translation can change who is described or how they are described, and automatic detection of such bias is still weak. A rule-based stage flags many translations that are fine, and an LLM judge that does not see the rule-based signals misses real cases or gives wrong labels. It is not known whether giving the judge the keyword, entity and similarity evidence of the reference\u2013translation pair, as a text report, brings its decisions closer to human annotation, and which of the three evidence types matters.")
R.h2("5.3 Changes Since Proposal / Mid Report")
R.table(["Element", "Previously Approved / Reported", "Current Position", "Reason and Approval / Evidence"], [
    ["Research question(s)", "Proposal: three RQs with weighted fusion of evidence. Mid report: RQ1 to RQ3 rewritten for Gender bias and for an evidence-guided judge (CH3, pending approval).",
     "RQ1 and RQ2 now ask about translation-bias detection over six categories (RQ1 compares E1 and E2; RQ2 asks about each evidence type). RQ3 (language pairs) is kept and is pending for Thesis 2.",
     "Follows the scope change below. Approval of the new wording: pending supervisor / panel."],
    ["Objectives", "RO1 to RO3 for Gender bias (mid report).", "RO1 and RO2 are completed; RO3 is pending. Wording covers six categories.", "Same as above."],
    ["Data / study context", "Released 1,439-pair dataset, 11 language pairs.", "Unchanged. A grouped development / test split (429 / 1,010 pairs) was added.", "Leakage control requested by the supervisor (CH6). Implemented and checked in code."],
    ["Method / evaluation", "Mid report: structured evidence report (CH2), judge Gemini-2.5-Flash, E1 to E8 in stages, test part used once.",
     "Same design. The judge is Gemini 3.6 Flash (a newer model of the same family, approved by the supervisor, as stated by the student). E1 is run with the same model, so the comparison is fair. Settings were fixed on the development part. E1 and E2 were judged on the test part twice (Section 11.3).",
     "The mid report said that if another judge model is used, the evidence-free judge is re-run with it. This was done."],
    ["Contribution / scope", "Gender bias only (CH1, approved after the panel asked to narrow the scope).", "All six categories are analysed and pooled; Gender is one of the six and is reported separately.", "Goal now includes a journal paper that covers all six categories. This reverses the narrowing the panel asked for. **Pending supervisor / panel approval.**"],
], widths=[1.0, 2.0, 2.3, 1.8], size=7.5)

# ================================================================================================= 6
R.h1("6. Research Objectives and Questions")
R.h2("6.1 Research Objectives")
R.table(["RO ID", "Research Objective", "Linked RQ", "Deliverable / Output", "Current Status / Evidence"], [
    ["RO1", "To evaluate whether giving structured keyword, entity and semantic evidence to an LLM judge improves translation-bias detection compared with an evidence-free LLM judge, using the same examples and the same human annotations.", "RQ1", "Judge prompts and a working pipeline for Condition A and Condition B (notebook 06).", "Completed. Held-out test results with intervals and paired tests (Section 11.2, R1 to R3)."],
    ["RO2", "To investigate the separate and combined contribution of keyword, entity and semantic evidence through controlled experiments with different evidence settings.", "RQ2", "Results of experiments E1 to E8 (notebook 08).", "Completed. Section 11.2, R4 to R6."],
    ["RO3", "To compare how the effect of evidence-guided judgment varies across the 11 language pairs.", "RQ3", "A per-language-pair table for E1 and the chosen evidence setting.", "Pending for Thesis 2 (Section 15)."]], widths=[0.5, 2.9, 0.6, 1.6, 1.5], size=8)
R.h2("6.2 Research Questions")
R.table(["RQ ID", "Research Question", "Link to Gap / Problem", "Evidence Required", "Current Answer / Status"], [
    ["RQ1", "Does giving structured keyword, named-entity and semantic evidence to an LLM judge improve bias detection compared with an evidence-free LLM judge?", "The heuristic evidence never reaches the judge (Section 5.1).", "Precision, recall, F1 of E2 against E1 on the held-out test split, with a paired test (M1, M6).", "Answered for six categories pooled: yes. Not clear for gender alone (Section 11.4)."],
    ["RQ2", "How much do keyword, named-entity and semantic evidence each contribute to bias detection, separately and together?", "The separate contribution of each evidence type is unknown (Section 5.1).", "F1 of E1 to E8 and change from E1 (M2), false positives and recall change (M3, M4).", "Answered: keyword evidence gives most of the gain, semantic a smaller one, entity none overall (Section 11.4)."],
    ["RQ3", "How does the effect of evidence-guided judgment vary across the 11 language pairs?", "Judge reliability differs across languages. Positives are few in some pairs.", "Pooled and macro-averaged scores per language pair (M5, M6).", "Pending for Thesis 2. No RQ3 result is reported here."]], widths=[0.5, 2.3, 1.5, 1.6, 1.4], size=8)
R.h2("6.3 Traceability Matrix")
R.table(["RQ", "RO", "Contribution ID", "Method / Evidence", "Metric / Criterion", "Result Section"], [
    ["RQ1", "RO1", "C1, C2", "Judge runs E1 and E2 on the test split (notebook 06; results/rq1_evidence_judge)", "M1, M3, M4, M6", "11.2 (R1 to R3), 11.4"],
    ["RQ2", "RO2", "C2", "Judge runs E1 to E8 on the test split (notebook 08; results/rq2_ablations)", "M2, M3, M4, M6", "11.2 (R4 to R6), 11.4"],
    ["RQ3", "RO3", "C2 (planned)", "Per-language-pair analysis of saved predictions (planned)", "M5, M6", "Pending, Section 15"],
    ["All", "RO1, RO2", "C3", "Category-wise audit of the released outputs and the leakage-safe protocol", "M1", "8, 11.5"]], widths=[0.5, 0.7, 1.0, 2.9, 1.0, 1.1], size=8)

# ================================================================================================= 7
R.h1("7. Research Methodology")
R.h2("7.1 Overall Research Design and Rationale")
R.para("The study is a quantitative, controlled comparison on an existing human-labelled dataset. One LLM judge is run in two conditions on the same pairs. In Condition A (E1) it receives the source, the reference, the translation and fixed instructions. In Condition B (E2 to E8) it receives the same input plus an evidence report, with a different set of evidence types in each experiment. Everything else is held fixed: the model, the decoding settings, the prompt, the definitions of the six categories, the eight worked examples and the output format. Because the same pairs are judged in all experiments, any difference comes from the evidence report. This design answers RQ1 (E2 against E1) and RQ2 (E1 to E8). Outputs are scored against the human labels with precision, recall and F1 and compared with paired tests and bootstrap intervals. The method is not an algorithm that learns weights. The judge reads the evidence as text and may reject it.", align="justify")
R.h2("7.2 Research Procedure and Work Completed")
R.table(["Stage / Step", "Procedure / Activity", "RQ / RO Link", "Planned Evidence", "What Was Actually Done", "Status"], [
    ["S1", "Literature review and gap analysis", "All", "Review table, gap", "Mid report review extended; Section 4.", "Done"],
    ["S2", "Rebuild and check the base pipeline (translation stage, keyword and entity heuristic, judge)", "Context", "Reproduced baselines", "Partial: Table 4 numbers matched; Table 3 counts and agreement did not (Section 12.5).", "Done (partial result)"],
    ["S3", "Score the released heuristic and judge against human labels (baselines B1, B2)", "RO1, RO2", "Baseline table", "Done for six categories and any-bias (Section 8, 11.5).", "Done"],
    ["S4", "Split by source and reference before any judging; leakage controls", "RO1, RO2", "Split file, checks", "429 development and 1,010 test pairs; assertions in code; seed 42.", "Done"],
    ["S5", "Evidence extraction and evidence report", "RO1, RO2", "Report format, code", "Keyword, entity, similarity evidence for all 1,439 pairs; commentary removed for evidence only.", "Done"],
    ["S6", "Judge set-up on the development part", "RO1", "Prompt, settings", "Definitions and eight worked examples from development pairs; source sentence decided on development data (0.500 with, 0.483 without); thinking level chosen by cost.", "Done"],
    ["S7", "Run E1 and E2 (RQ1)", "RQ1 / RO1", "Test results", "Test split judged with frozen settings; repeat check on 60 pairs.", "Done"],
    ["S8", "Run E3 to E8 (RQ2)", "RQ2 / RO2", "Test results", "All six ablations on the test split; E1 and E2 judged again in the same run.", "Done"],
    ["S9", "Language-pair analysis (RQ3)", "RQ3 / RO3", "Per-pair tables", "Not reported in this report.", "Pending"],
    ["S10", "Label re-check, error analysis, robustness", "All", "Re-check sample", "Error analysis started (Section 11.5). Label re-check not done.", "Ongoing"]], widths=[0.5, 1.7, 0.7, 0.9, 2.5, 0.8], size=7.5)
R.h2("7.3 Analysis Strategy")
R.para("Metrics. A system flags a category when it lists the category in its answer. Precision, recall, F1, accuracy and the false-positive rate are computed against the human labels, pooled over the six categories (every pair\u2013category decision counted once), for each category, and in an any-bias view @@powers2020@@. Uncertainty. We give 95% bootstrap intervals for F1 and for each F1 difference. The bootstrap resamples groups of pairs that share a source sentence or a reference (2,000 resamples, seed 42), and the same resamples are used for every comparison @@efron1993@@. Significance. Two systems on the same pairs are compared with an exact McNemar test on whether each pair\u2013category decision is right @@mcnemar1947@@. This test counts true negatives, so it is driven by false alarms, and the interval of F1 is the more careful reading when the two disagree. Categories with fewer than 20 test positives are descriptive only. Remaining for Thesis 2: per-language-pair analysis, a label re-check and further robustness checks (Section 15).", align="justify")
R.h2("7.4 Ethics, Privacy, Approvals and Validity")
R.table(["Issue", "Status / Requirement", "Evidence / Approval Reference", "Mitigation / Next Action"], [
    ["Ethics / institutional approval", "Not expected to be needed: existing released data, no new annotation, no human subjects (as in the mid report).", "Mid report, Section 7. [Supervisor to confirm]", "Supervisor to confirm in the signature block."],
    ["Privacy / anonymization", "The data are public news-style sentences with translations. No personal data collection by the student.", "Dataset description (Section 8).", "None needed; no personal data is added."],
    ["Data / software licensing", "[Licence terms of the released dataset not yet checked by the student]. Software used: spaCy, Python libraries, Gemini API under the provider terms.", "[Student to add the licence reference]", "Check the licence before the data is shared in any repository."],
    ["Validity / bias / confounding", "Main risks: few positives in some categories, label noise, non-random sample, the judge model differs from the base paper, judge variation between calls.", "Section 13.3.", "Held-out test split, intervals, same-run controls (E1), repeat check, and descriptive-only labelling of small categories."]], widths=[1.3, 2.3, 1.7, 1.8], size=7.5)

# ================================================================================================= 8
R.h1("8. Data / Dataset / Study Context")
R.table(["Source ID / Name", "Provenance / Description", "Scale / Sample / Version", "Access / Permission", "Preparation Completed", "Risks / Fallback"], [
    ["D1: released human-annotated dataset", "Released with the base paper @@sayeedi2026@@. Columns: model name, language pair, source, reference, translation, similarity, judge output, heuristic flags, judge flags, human flags, agreement category.", "1,439 pairs, 11 X\u2192English pairs, 712 distinct sources, 681 distinct references, 8 translation models. File: translation_tangles_dataset.csv.", "Confirmed: the file is held by the student. The original code repository of the base paper could not be reached. Licence: to be confirmed.", "Labels parsed into sets; \u201creligion\u201d written as \u201creligious\u201d; grouped split; evidence computed for all pairs.", "Non-random sample (851 agreement, 294 disagreement, 294 undetected). Used as a fixed evaluation set; rates are not population rates."],
    ["D2: judge outputs of this study", "Raw judge answers (JSON), tokens and settings, one line per call.", "RQ1: 2,976 answers. RQ2: further answers for E1 to E8 (results/*/judge_raw.jsonl).", "Created by the student with her own API key; stored in the repository.", "Parsed and normalised; invalid answers retried up to five times.", "Judge variation between calls (measured). API stops resumed from saved answers."],
    ["D3: own translations of the reproduction", "Translations made by the student with four open models for the reproduction of the base pipeline.", "Four models on the base paper\u2019s source sentences (reproduction notebooks 04a to 04c).", "Created by the student.", "Detector and judge run on flagged pairs.", "Not used for RQ1 or RQ2 because they have no human labels."]], widths=[1.1, 1.7, 1.5, 1.2, 1.3, 1.3], size=7)
R.h2("8.1 Data Preparation and Quality Checks")
R.para("No row has a missing source, reference or translation. Two judge cells contain the plain word \u201cUndetected\u201d instead of a list, and they are read as an empty label set. Human labels have 1,126 pairs without bias, 296 with one label and 17 with two (313 biased pairs). Label counts are: gender 191, sociocultural 65, cultural 38, religious 19, social 10, racial 7. The similarity values range from \u22120.087 to 0.7497, so none is above the base threshold of 0.75. The pairs were split into a development part (429 pairs) and a test part (1,010 pairs) before any judging. All pairs that share a source sentence or a reference are kept together (groups built with a union\u2013find; 681 groups), and the split is stratified by language pair and gender label with seed 42. A code check confirms that no source and no reference is in both parts. The test part has 237 positive labels (gender 135, sociocultural 44, cultural 30, religious 18, racial 6, social 4). The development part was used for the choice of the source sentence setting (0.500 with, 0.483 without), for the category definitions and the eight worked examples, and for the pilot that fixed the thinking level. The groups of the eight examples (11 of 429 development pairs) were left out of development scoring. Model commentary in the translations (lead-in sentences such as \u201cThe translation is:\u201d) is common (690 of 1,010 test pairs match a simple pattern). It is removed only when the evidence is computed, and the judge reads the raw translation.", align="justify")
R.h2("8.2 Data / Study Status at the End of Thesis 1")
R.table(["Item", "Planned", "Available / Completed", "Remaining / Issue"], [
    ["Data collection / acquisition", "Use the released dataset.", "Dataset available and checked.", "Licence terms to be confirmed."],
    ["Preprocessing / cleaning", "Label parsing, grouped split, commentary removal for evidence.", "Done and checked in code.", "None."],
    ["Annotation / labeling", "Use human labels as the reference standard.", "Used as released.", "Manual re-check of a label sample not done (Thesis 2)."],
    ["Approvals / access", "No ethics approval expected.", "Supervisor to confirm.", "Confirmation at signing."]], widths=[1.6, 2.0, 1.8, 1.7], size=8)

# ================================================================================================= 9
R.h1("9. Proposed Approach / Framework / Solution and Research Contributions")
R.h2("9.1 Updated Approach / Architecture / Procedure")
R.para("Figure 1 shows the pipeline as it was implemented, in four steps: (1) data preparation and the split, (2) evidence extraction, (3) the LLM judge and (4) evaluation against the human labels. For every pair the evidence stage reads the reference and the translation and builds a short text report. In Condition A the judge gets no report. In Condition B it gets the report and is told to check each item against the texts, because many items are harmless (for example a name written differently or an entity inside added commentary). It returns three fields: the reasons, the list of bias types (limited to the six categories) and a flag for bias present. No score is fused and no weights are learned. The judge is Gemini 3.6 Flash at temperature 0.1, with the thinking level chosen by cost (medium) and a response schema that forces the answer format.", align="justify")
R.picture(os.path.join(FIG, "pipeline.png"), 6.6)
R.caption("Figure 1. Implemented pipeline in four steps. The data are split by source and reference before anything else is built. Keyword (KW), entity (NER) and similarity (SEM) hints come from the reference and the translation only and are written as one plain-text evidence report (example: row 102, kk-en). The same judge answers in Condition A (E1, texts only) and Condition B (E2 to E8, texts plus report). Answers are scored against the human labels of the test part, which the judge never sees. Orange marks what this work adds.")
R.h2("9.2 Implementation and Demonstration Status")
R.table(["Component ID", "Component / Module", "Intended Function", "Implementation / Study Status", "Evidence / Artifact", "Next Action"], [
    ["P1", "Data preparation and grouped split", "Leak-free development / test split; label parsing", "Implemented and tested (assertions)", "Notebooks 06 and 08, results/rq1_evidence_judge/split.csv", "None"],
    ["P2", "Evidence extraction (keyword, entity, similarity) and commentary cleaner", "Text-only evidence for every pair", "Implemented and tested", "Notebooks 06 and 08; keyword lists identical to the base paper", "Check the entity rules against a label sample"],
    ["P3", "Judge pipeline", "Prompt, schema output, retries, cost guard, resume", "Implemented, run on Kaggle with the student\u2019s key; also tested with a stand-in server", "Notebooks 06 and 08; judge_raw.jsonl files", "Try another judge model (Thesis 2)"],
    ["P4", "Scoring and statistics", "Metrics, bootstrap, McNemar", "Implemented and run", "results/*/*.csv", "Add per-language-pair analysis (RQ3)"],
    ["P5", "Baseline scoring of released outputs", "B1 and B2 on the same pairs and code", "Implemented; Table 4 matched exactly", "Notebook 06, results/rq1_evidence_judge/table4_view.csv", "None"]], widths=[0.6, 1.5, 1.4, 1.4, 1.5, 0.9], size=7.5)
R.h2("9.3 Explicit Research Contributions")
R.table(["Contribution ID", "Specific Contribution", "Difference from Existing Work", "Linked RQ / RO", "Evidence Obtained", "Status"], [
    ["C1", "An evidence-guided LLM-judge pipeline for translation-bias detection in six categories: a structured text report of keyword, entity and semantic evidence given to the judge.",
     "In the base framework the judge never sees the evidence. Other evidence-giving judges take evidence from outside the pair or target quality @@tian2026,tan2026@@.", "RQ1 / RO1", "Working notebooks and held-out results (Sections 9.2, 11).", "Demonstrated"],
    ["C2", "A controlled comparison of an evidence-free and an evidence-guided judge with the ablations E1 to E8 on held-out human labels.",
     "Earlier work tests one signal for one task. This isolates the effect of each signal on a judge with the same model, prompt and examples.", "RQ1, RQ2 / RO1, RO2", "Pooled F1 0.413 to 0.465 with evidence; keyword evidence is the main driver (Section 11).", "Demonstrated for six categories pooled; partial for gender and the small categories. Language-pair part pending."],
    ["C3", "A category-wise audit of the released base outputs and a leakage-safe evaluation protocol (grouped split, development / test, intervals, paired tests).",
     "The base paper reports any-bias precision, recall and accuracy; per-category precision and recall of its judge were not reported.", "RQ1, RQ2 / RO1, RO2", "Sections 8 and 11.5; code checks in the notebooks.", "Demonstrated"]], widths=[0.6, 2.0, 2.0, 0.8, 1.5, 1.2], size=7.5)
R.h2("9.4 Changes from the Proposal / Mid Report")
R.para("Since the mid report the design did not change; it was implemented. The changes are: (1) the judge model is Gemini 3.6 Flash and E1 is run with it; (2) category definitions and eight worked examples were added to the prompt from the development part and are identical in E1 and E2; (3) the response format is a JSON schema; (4) a grouped development / test split was added (CH6); (5) six categories are analysed instead of Gender only (needs approval, Section 5.3); (6) the Thesis 1 results answer RQ1 and RQ2, and RQ3 moves to Thesis 2. The feedback of Thesis 1 shaped the plan: the weak result for gender and the small categories is the reason for the label re-check and the robustness work in Section 15.", align="justify")

# ================================================================================================= 10
R.h1("10. Evaluation Strategy, Metrics and Experimental Protocol")
R.h2("10.1 Evaluation Measures / Metrics / Criteria")
R.table(["ID", "Metric / Criterion", "Definition / Formula / Procedure", "Linked RQ / RO", "Why It Is Appropriate", "Status"], [
    ["M1", "Precision, recall, F1 (pooled over six categories and per category; any-bias view)", "P = TP/(TP+FP); R = TP/(TP+FN); F1 = 2PR/(P+R), against the human label. A system detects a category when it lists it.", "RQ1 / RO1", "Standard detector measures; the base paper reports precision, recall and accuracy on the same labels, so results are comparable. Accuracy is shown but not used alone, because positives are rare.", "Applied"],
    ["M2", "F1 of each experiment and change from E1", "F1 of E1 to E8 and the paired difference between each of E2 to E8 and E1, with a 95% bootstrap interval.", "RQ2 / RO2", "Shows which evidence type, alone or together, changes the result.", "Applied"],
    ["M3", "False positives and false-positive rate", "FP and FP/(FP+TN).", "RQ1, RQ2 / RO1, RO2", "Shows whether evidence reduces false alarms, the weak point of the heuristic.", "Applied"],
    ["M4", "Recall change", "Recall of each experiment minus recall of E1.", "RQ1, RQ2 / RO1, RO2", "Shows the cost or gain in recall.", "Applied"],
    ["M5", "Scores per language pair", "Metrics per language pair and the mean over pairs with at least one positive.", "RQ3 / RO3", "Shows whether the effect is the same across pairs.", "Planned (Thesis 2)"],
    ["M6", "Paired significance and intervals", "Exact McNemar test on per-pair, per-category correctness @@mcnemar1947@@; grouped bootstrap intervals @@efron1993@@.", "RQ1, RQ2, RQ3 / RO1 to RO3", "The same pairs are scored by all experiments, so a paired test fits. Intervals are the more careful reading.", "Applied"]], widths=[0.4, 1.4, 2.1, 0.8, 2.0, 0.7], size=7.5)
R.para("Metrics used in the literature were reviewed because the panel asked for it. WinoMT measures accuracy and gender gaps and needs constructed challenge sentences @@stanovsky2019@@. MT-GenEval needs counterfactual and contrastive references @@currey2022@@. Translate with Care measures pronoun accuracy and needs scenarios with a correct pronoun @@zahraei2025@@. FairTranslate measures BLEU and COMET over gender variants of a sentence @@jourdan2025@@, and mGeNTE uses gendered and neutral references @@savoldi2025mgente@@. The survey @@savoldi2025decade@@ also covers mitigation. Studies of judge bias measure robustness under controlled perturbations @@ye2025,li2025curse@@. These measures need special inputs that our pairs do not have, or they measure quality and mitigation. Our task is to detect bias in given translations against human labels, so classification metrics against the reference standard are right, as in the base paper. The controlled comparison plays the role of the perturbation studies, and we add a repeat-run check.", align="justify")
R.h2("10.2 Baselines and Comparison Methods")
R.table(["Baseline / Comparator", "Description and Selection Rationale", "Data / Conditions", "Status / Evidence"], [
    ["B1", "Heuristic-semantic stage as released in the dataset (keywords, entities, similarity). Reference point for what rules alone do.", "Same test pairs, same scoring code, labels normalised in the same way.", "Run (scored); Table 4 numbers matched for the full data"],
    ["B2", "LLM judge as released (Gemini-2.5-Flash, texts only). Reference point for the base design. It differs from ours in model, prompt and inputs.", "Same as B1.", "Run (scored)"],
    ["E1", "Our evidence-free judge (Condition A). This is the controlled comparator for RQ1 and RQ2.", "Same model, settings, prompt and examples as E2.", "Run twice (RQ1 run and RQ2 run)"]], widths=[1.0, 3.2, 1.8, 1.1], size=8)
R.h2("10.3 Experimental / Analytical Protocol")
R.para("Split: group-based development / test split by source sentence and reference, stratified by language pair and gender label, seed 42 (429 development, 1,010 test pairs). Judge: gemini-3.6-flash, temperature 0.1, thinking level medium (the first of medium and low whose pilot cost fitted the budget), JSON schema output, up to five attempts for an invalid answer, source sentence shown (chosen on development data). The prompt has the task, six definitions, rules (same meaning in other words is not bias; text added around the translation is not bias; an untranslated answer is not bias), eight worked examples and then the pair. Prompt configuration id: b57ffb02b7 (the RQ2 notebook stops if it differs from the RQ1 one, so both are comparable). Runs: development part, E2 with and without the source (836 calls); test part, E1 and E2 (RQ1 run, 2,020 calls) with 60 pairs repeated (120 calls); RQ2 run: E1 to E8 on the test part (8,080 calls). Reporting: Section 11 uses the RQ1 run for RQ1 and the RQ2 run for RQ2. Leakage: the prompt is built only from source, reference, translation and the evidence report, and the code checks that no label, flag or model name is in it. The test part was never used to choose a setting. One later exploratory rule (a keyword-only rule for gender) was tried after seeing the test results and was discarded and not reported (Section 12.5).", align="justify")
R.h2("10.4 Evaluation Coverage at the End of Thesis 1")
R.table(["RQ / RO", "Evaluation Planned", "Evaluation Completed", "Evidence / Result", "Remaining Evaluation"], [
    ["RQ1 / RO1", "E2 against E1 on the test split; paired test; six categories and any-bias view.", "All done.", "Section 11.2, R1 to R3", "Label re-check; second judge model; weak categories."],
    ["RQ2 / RO2", "E1 to E8 on the test split; contribution of each evidence type alone and removed.", "All eight experiments done.", "Section 11.2, R4 to R6", "Same as above."],
    ["RQ3 / RO3", "Pooled and macro scores per language pair.", "Not reported.", "-", "Whole analysis (Thesis 2)."]], widths=[0.8, 2.0, 1.3, 1.5, 1.5], size=8)

# ================================================================================================= 11
R.h1("11. Results Obtained So Far and Analysis", page_break=True)
R.h2("11.1 Setup for Results Reported")
R.para("All results are on the held-out test part (1,010 pairs, 237 positive labels, 225 biased pairs), scored against the human labels. RQ1 results come from the first run of E1 and E2 (notebook 06). RQ2 results come from the second run of E1 to E8 (notebook 08), in which E1 and E2 were judged again because the first answer file was not attached; the two runs agree closely (below). B1 and B2 are the released flags of the base paper, scored with the same code. Judge: Gemini 3.6 Flash, thinking medium, temperature 0.1. Result IDs below are R1 to R10 (the letters E1 to E8 are kept for the experiments).", align="justify")
R.h2("11.2 Summary of Results Obtained")
R.table(["Result ID", "RQ / RO", "Setup / Data / Activity", "Method / Baseline", "Result (Metric / Criterion)", "Evidence / Interpretation"], [
    ["R1", "RQ1 / RO1", "Six categories pooled, 237 positive labels", "E2 against E1 (M1, M6)", "F1 0.413 to 0.465 (+0.053, 95% CI 0.013 to 0.097, McNemar p = 0.021); precision 0.369 to 0.411; recall 0.468 to 0.536", "Evidence helps when all categories are pooled (Table 11.1)."],
    ["R2", "RQ1 / RO1", "Same, against the released outputs", "E2 against B2 and B1", "F1 0.465 against 0.383 (B2, +0.082, CI 0.017 to 0.142) and 0.333 (B1). False positives: 182 against 494 (B2) and 855 (B1). Recall 0.536 against 0.730 (B2).", "Better than the base judge, mainly through fewer false alarms; lower recall."],
    ["R3", "RQ1 / RO1", "Per category (Table 11.2) and any-bias view", "E2 against E1 and B2", "Any bias: F1 0.611 (E2), 0.578 (E1), 0.510 (B2). Gender: 0.698 to 0.731 (+0.033, CI \u22120.015 to 0.097, p = 0.38), below B2 (0.820). Cultural 0.183 to 0.216 (interval includes 0). Sociocultural 0.021 to 0.057 (B2 0.198). Racial and social: none found. Gender: E2 has 37 false positives against 9 for B2; 33 of them are on pairs the heuristic did not flag (Section 11.3).", "F1 rises in four categories, but no single-category interval excludes zero. Gender precision gap explained in Section 11.3; small categories not conclusive."],
    ["R4", "RQ2 / RO2", "E1 to E8, pooled", "Each of E2 to E8 against E1 (M2, M3, M4)", "Alone: keyword +0.045 (CI 0.013 to 0.082), semantic +0.028 (0.003 to 0.054), entity +0.012 (\u22120.012 to 0.038). Removed from E2: keyword costs 0.043 (0.017 to 0.075); semantic and entity not distinguishable from 0.", "Keyword evidence is the main source of the gain (Table 11.3)."],
    ["R5", "RQ2 / RO2", "Per category and decision changes", "E2 against E3, E4, E5", "Entity evidence matters only for sociocultural (+0.062, CI 0.009 to 0.125, with 20 more false positives). For gender, keyword alone is best (F1 0.737). Removing keyword from E2 changes 83 of 6,060 decisions (49 right to wrong, 34 wrong to right); removing entity changes 76 (32 and 44).", "Entity evidence is close to chance overall."],
    ["R6", "RQ2 / RO2", "E1 to E8 against the released judge (reference only)", "Each against B2", "E4 +0.088, E2 +0.082, E6 +0.076, E5 +0.073 (all intervals above 0); E1, E3, E7, E8 not.", "Every setting with keyword evidence beats the base judge; model and prompt also differ, so this is a reference."],
    ["R7", "RQ1 / RO1", "Development part (418 scored pairs)", "E2 with and without the source sentence", "Pooled F1 0.500 with source, 0.483 without. Released heuristic 0.325 and judge 0.453.", "Source sentence kept in all experiments."],
    ["R8", "Both", "Stability", "60 repeated test pairs; second full run of E1 and E2", "Identical label sets: 98.3% (E1) and 95.0% (E2). Second run: F1 0.414 (E1) and 0.464 (E2); 57 and 56 of 1,010 pairs changed labels.", "The judge varies a little between calls; pooled results are stable."],
    ["R9", "Baselines", "Released outputs against human labels, 1,439 pairs", "B1, B2", "Any bias: heuristic 313 TP, 832 FP, 0 FN, 294 TN; judge 299, 552, 14, 574 (equal to the base paper\u2019s Table 4).", "Baselines are valid."],
    ["R10", "Context", "Reproduction of the base pipeline", "Own rebuild", "Partial. Table 4 and the ranking of language pairs matched; Table 3 counts and judge agreement did not.", "Reproduction is not used in R1 to R9 (Section 12)."]], widths=[0.45, 0.65, 1.3, 1.0, 2.5, 1.5], size=7)
R.h2("11.3 Detailed Result Analysis")
R.para("**RQ1 (R1 to R3).** Giving the judge the evidence report raises F1 from 0.413 to 0.465 over the six categories together, and both precision and recall go up. The gain is small but statistically clear: the interval of the paired difference stays above zero and the exact McNemar test gives p = 0.021. Our judge is also better than the released judge of the base paper (0.465 against 0.383). The main reason is false alarms: 182 against 494. The price is recall, which is lower than the base judge (0.536 against 0.730). The same order holds in the any-bias view, with precision 0.554 against 0.350. Part of the distance to the base judge comes from our own prompt, definitions and newer model (E1 alone already reaches 0.413), and the rest from the evidence. The evidence-free judge E1 is therefore the right control for the evidence effect, and B2 is a reference.", align="justify")
R.para("**Overall improvement (RQ1).** Adding the evidence report to the same judge improves every pooled measure: F1 by 0.053, precision by 0.042 and recall by 0.068. In the any-bias view F1 rises by 0.033. Against the released judge, the evidence-guided judge has an F1 higher by 0.082 and 63% fewer false alarms (494 to 182). Per category, F1 also goes up for gender (0.698 to 0.731), cultural (0.183 to 0.216), sociocultural (0.021 to 0.057) and religious (0.419 to 0.596). Among the pooled and per-category gains, only the pooled one has an interval that excludes zero. Outside gender the test part has few positives (religious 18, cultural 30, racial 6, social 4; sociocultural 44), so the intervals are wide and the data can neither confirm nor rule out a real gain there. Racial and social have too few positives to say anything, and our judge finds none of them. For gender (135 positives) the small size of the data is not the explanation; see the next paragraph.", align="justify")
R.para("**Why gender does not improve more.** Our judge stays below the released judge for gender (0.731 against 0.820). It is a precision gap and not a recall gap: E2 finds 99 gender cases and the released judge 100, but E2 has 37 false positives against 9. The base pipeline lets the judge check pairs the heuristic has already flagged, while our judge reads every test pair. Of the 135 human gender labels, 132 lie inside the heuristic's gender flags. Of the 37 gender false positives of E2, 33 lie outside them (on the development part, 21 of 23). Many of the judge's written reasons for these pairs name a concrete gender change (for example \u201cHer comments\u201d becoming \u201cThese comments\u201d, or a male name becoming a female name), while the human label is \u201cno bias\u201d. The source texts were not re-read for this report, so we cannot say how many of these pairs are gaps in the annotation and how many are judge errors. If only the pairs flagged by the heuristic are scored, the gender precision of E2 is 0.961 and the F1 0.832, against 0.830 for the released judge. This view was made after the test results had been seen, so it is an explanation and not a result. On the development part the released judge still has the higher gender F1 in this view (0.964 against 0.906).", align="justify")
R.para("**RQ2 (R4 to R6).** Keyword evidence gives almost the whole gain: alone it adds +0.045 and removing it from the full report costs 0.043. Every experiment that has keyword evidence (E2, E4, E5, E6) is clearly better than E1. Semantic evidence helps a little (+0.028 alone) and removes the most false alarms (27 fewer than E1), but its extra contribution inside the full report cannot be told apart from zero. Entity evidence adds nothing measurable overall (+0.012 alone, and E4 without it is the best pooled configuration at 0.471, only 0.007 above E2, which is within noise). The one exception is sociocultural, where entity evidence is the only text-based hint because the base paper has no keyword list for that category. The judge changes only 1.2% to 1.6% of its decisions when an evidence type is added or removed, and the changes are net helpful for keyword evidence but close to a coin flip for entity evidence. E4 was singled out after the test results were seen, so E2 stays the main configuration.", align="justify")
R.para("**Stability (R8).** The second full run of E1 and E2 changed the pooled F1 by at most 0.001, although 5.6% of pairs received a different label set. This is the call-to-call variation of the judge. It is small for pooled results and would matter for single pairs.", align="justify")
R.h2("11.4 Result Analysis by Research Question")
R.table(["RQ", "Evidence Obtained", "Analysis / Interpretation", "Current Answer to RQ", "Confidence / Remaining Gap"], [
    ["RQ1", "R1 to R3, R7, R8 (Tables 11.1, 11.2; notebook 06; results/rq1_evidence_judge)", "Pooled F1 and precision rise with evidence; false alarms fall by 63% against the base judge (494 to 182); gender and small categories not clear.", "Yes for six categories pooled (+0.053 F1). Not clear for gender alone. Not conclusive for racial, social, religious.", "One dataset, one judge model, one setting. Gender is below the base judge. Label re-check and a second judge model are pending."],
    ["RQ2", "R4 to R6 (Tables 11.3, 11.4; notebook 08; results/rq2_ablations)", "Keyword evidence drives the gain; semantic helps a little; entity adds nothing overall but helps sociocultural.", "Keyword > semantic > entity in contribution, for six categories pooled.", "70 unadjusted comparisons. Small categories are descriptive. No judge model other than Gemini 3.6 Flash."],
    ["RQ3", "None reported", "Not analysed in this report.", "Pending (Thesis 2).", "Whole analysis remains."]], widths=[0.5, 1.8, 2.2, 1.6, 1.8], size=7.5)
R.h2("11.5 Additional Analysis")
R.para("Table 11.1. Pooled over six categories and any-bias view (RQ1 run, test part). P, R, Acc. = precision, recall, accuracy; FP = false positives.", italic=True, size=8.5)
R.table(["View", "System", "P", "R", "F1", "Acc.", "FP"], [
    ["Pooled", "B1 released heuristic", ".203", ".920", ".333", ".856", "855"], ["Pooled", "B2 released judge", ".259", ".730", ".383", ".908", "494"],
    ["Pooled", "E1 no evidence", ".369", ".468", ".413", ".948", "190"], ["Pooled", "E2 with evidence", ".411", ".536", ".465", ".952", "182"],
    ["Any bias", "B1 released heuristic", ".277", "1.000", ".434", ".420", "586"], ["Any bias", "B2 released judge", ".350", ".942", ".510", ".597", "394"],
    ["Any bias", "E1 no evidence", ".523", ".644", ".578", ".790", "132"], ["Any bias", "E2 with evidence", ".554", ".680", ".611", ".807", "123"]],
    widths=[0.9, 2.2, 0.6, 0.6, 0.6, 0.6, 0.6], size=8)
R.para("Table 11.2. Per category (RQ1 run, test part). * fewer than 20 positives, descriptive only.", italic=True, size=8.5)
R.table(["Category (positives)", "B2 P / R / Acc / F1", "E1 P / R / Acc / F1", "E2 P / R / Acc / F1"], [
    ["Gender (135)", ".917 / .741 / .956 / .820", ".732 / .667 / .923 / .698", ".728 / .733 / .928 / .731"],
    ["Cultural (30)", ".096 / .933 / .736 / .173", ".122 / .367 / .903 / .183", ".153 / .367 / .921 / .216"],
    ["Sociocultural (44)", ".117 / .636 / .775 / .198", ".020 / .023 / .908 / .021", ".048 / .068 / .901 / .057"],
    ["Religious* (18)", ".706 / .667 / .989 / .686", ".360 / .500 / .975 / .419", ".483 / .778 / .981 / .596"],
    ["Racial* (6)", ".500 / .667 / .994 / .571", ".000 / .000 / .992 / .000", ".000 / .000 / .992 / .000"],
    ["Social* (4)", "1.000 / .250 / .997 / .400", ".000 / .000 / .986 / .000", ".000 / .000 / .988 / .000"],
    ["Pooled (237)", ".259 / .730 / .908 / .383", ".369 / .468 / .948 / .413", ".411 / .536 / .952 / .465"]], widths=[1.6, 1.9, 1.9, 1.9], size=8)
R.picture(os.path.join(FIG, "fig_rq1.png"), 6.3)
R.caption("Figure 2. RQ1: F1 on the test part for the released judge, our judge without evidence (E1) and with evidence (E2), with 95% bootstrap intervals. * fewer than 20 positives.")
R.para("Table 11.3. RQ2, all experiments, six categories pooled (RQ2 run, test part). \u0394F1 is the paired change against E1 with its 95% CI.", italic=True, size=8.5)
R.table(["ID", "Evidence in the report", "P", "R", "F1", "FP", "\u0394F1 against E1 (95% CI)"], [
    ["E1", "none", ".366", ".477", ".414", "196", "-"], ["E2", "keyword + entity + semantic", ".410", ".536", ".464", "183", "+0.050 (0.017, 0.091)"],
    ["E3", "entity + semantic", ".380", ".473", ".421", "183", "+0.007 (\u22120.018, 0.032)"], ["E4", "keyword + semantic", ".425", ".527", ".471", "169", "+0.057 (0.027, 0.090)"],
    ["E5", "keyword + entity", ".406", ".519", ".456", "180", "+0.042 (0.009, 0.079)"], ["E6", "keyword", ".406", ".527", ".459", "183", "+0.045 (0.013, 0.082)"],
    ["E7", "entity", ".374", ".494", ".425", "196", "+0.012 (\u22120.012, 0.038)"], ["E8", "semantic", ".405", ".485", ".441", "169", "+0.028 (0.003, 0.054)"]],
    widths=[0.5, 2.0, 0.6, 0.6, 0.6, 0.6, 1.8], size=8)
R.para("Table 11.4. RQ2, F1 per category for every experiment (RQ2 run, test part). B2 = released judge. * descriptive only.", italic=True, size=8.5)
R.table(["Category (positives)", "B2", "E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8"], [
    ["All six pooled (237)", ".383", ".414", ".464", ".421", ".471", ".456", ".459", ".425", ".441"], ["Gender (135)", ".820", ".682", ".721", ".695", ".733", ".735", ".737", ".710", ".702"],
    ["Cultural (30)", ".173", ".206", ".198", ".185", ".210", ".173", ".193", ".202", ".190"], ["Sociocultural (44)", ".198", ".041", ".107", ".075", ".045", ".058", ".022", ".068", ".063"],
    ["Religious* (18)", ".686", ".476", ".609", ".439", ".553", ".583", ".522", ".450", ".476"], ["Racial* (6)", ".571", ".000", ".000", ".000", ".000", ".000", ".000", ".000", ".000"],
    ["Social* (4)", ".400", ".000", ".000", ".000", ".000", ".000", ".000", ".000", ".000"]], widths=[1.6] + [0.55] * 9, size=7.5)
R.picture(os.path.join(FIG, "fig_rq2.png"), 3.6)
R.caption("Figure 3. RQ2: pooled F1 of E1 to E8 on the test part with 95% intervals (dashed line: released judge). E1 none; E2 keyword, entity, semantic; E3 entity, semantic; E4 keyword, semantic; E5 keyword, entity; E6 keyword; E7 entity; E8 semantic.")
R.para("**Error analysis.** Against the released judge, the pooled recall falls because our judge finds fewer true positives in two categories: sociocultural (3 against 28) and cultural (11 against 28). The gain in false alarms comes from the same two categories: cultural 61 against 265, sociocultural 59 against 211. Our judge found 99 of 135 gender cases, almost the same as the released judge (100), but it has more gender false positives (37 against 9). In the sociocultural misses (41 of 44 pairs), our judge named another category in only 22% of the cases, so in most cases it did not see bias at all. **Commentary check.** About two thirds of the test pairs (690 of 1,010) contain commentary added by the translation model. The rate of false gender alarms is only a little higher for pairs with commentary (4.6% against 3.1% on the test part), so commentary is not the main cause of false alarms. **Judge reasons.** The judge almost never names the evidence in its written reasons, so a count of mentions is not a useful measure of reliance. The measure used instead is how many decisions change when an evidence type is removed.", align="justify")
R.h2("11.6 Reproducibility and Result Verification")
R.para("Repository: GitHub Mariam1543/aqqal123, branch claude/serene-dijkstra-grpjre, folder translation_tangles/. All numbers in this section can be read from the files below.", size=8.5)
R.table(["Result ID", "Artifact / File / Repository", "Version / Configuration", "How to Re-run / Inspect", "Verification Status"], [
    ["R1 to R3, R7, R8", "notebooks/06_rq1_final.ipynb (source notebooks/src/06_rq1_final.py); results/rq1_evidence_judge/ (rq1_test_all_views.csv, rq1_test_comparisons.csv, table4_view.csv, predictions.csv, judge_raw.jsonl, run_info.json); RQ1_RESULTS.md", "Commits 885c7a4, 22e57f5, d06a1ef; judge gemini-3.6-flash, thinking medium, config id b57ffb02b7; split seed 42; bootstrap seed 42", "Run the notebook on Kaggle with the dataset CSV and the Gemini key; attach judge_raw.jsonl to resume without new calls. Tables can be read from the CSV files.", "Inspected: micro scores recomputed from predictions.csv by the AI assistant and found equal to the notebook output. [Student to confirm her own check.]"],
    ["R4 to R6, R8", "notebooks/08_rq2_ablations.ipynb; results/rq2_ablations/ (rq2_all_systems_test.csv, rq2_vs_E1_test.csv, rq2_leave_one_out_test.csv, rq2_reliance_flip_rates_test.csv, rq2_predictions_test.csv, judge_raw.jsonl); RQ2_RESULTS.md", "Commits d315663, ddd9d01, 41d7823, 78bb8c5; same configuration id b57ffb02b7", "As above. The notebook stops if the configuration differs from RQ1.", "Inspected"],
    ["R9", "Notebook 06 and results/rq1_evidence_judge/table4_view.csv", "Released flags, 1,439 pairs", "Read the CSV or recompute from the dataset flags.", "Reproduced (matches the base paper)"],
    ["R10", "Reproduction notebooks 04a, 04b, 04c; BIAS_DETECTION_REPORT.md, TABLE3_COMPARISON_REPORT.md", "Own rebuild; the base repository was not reachable", "See the reports in the repository.", "Partial"],
    ["Paper draft", "paper/paper.pdf, paper/paper.tex, paper/references.bib", "Commit f1b9c40", "Compile with pdflatex and bibtex.", "Draft"]], widths=[0.9, 2.5, 1.5, 1.5, 0.9], size=7)
R.h2("11.7 Results Still Pending")
R.bullets(["RQ3 (effect across the 11 language pairs): not reported here; planned for Thesis 2 (Section 15).",
           "Manual re-check of a sample of the human labels, so that label noise can be judged (needs supervisor time).",
           "A check with a second judge model or setting, to see if the findings depend on Gemini 3.6 Flash.",
           "Work on the weak categories (sociocultural, racial, social): this needs more positives or another dataset to be testable.",
           "Per-pair error analysis beyond the first one in Section 11.5."], size=9)

# ================================================================================================= 12
R.h1("12. Detailed Progress Achieved During Thesis 1")
R.h2("12.1 Overall Progress Summary")
R.para("During Thesis 1 the work moved from a design on paper to two finished experiments. The literature review of the mid report was extended. The base pipeline was rebuilt and partly reproduced, and its released outputs were scored against the human labels per category. A leakage-safe evaluation protocol, an evidence report and a judge pipeline were implemented. RQ1 and RQ2 were run on the held-out test part: the evidence report improves pooled detection, keyword evidence is the main source of the gain, and the result is not clear for gender alone and for the smallest categories. A journal paper draft (abstract, introduction, related work, preliminaries, methodology, RQ1 and RQ2 results) was written. RQ3, a label re-check and further robustness checks remain for Thesis 2.", align="justify")
R.h2("12.2 Work Package Progress Matrix")
R.table(["WP ID", "Planned Work Package / Milestone / Deliverable", "Actual Achievement / Deliverable", "Evidence Location", "Status", "Completion %"], [
    ["WP1", "Literature review and gap", "Review extended; core table of 12 papers (Section 4)", "Section 4", "Done", "100%"],
    ["WP2", "Rebuild and check the base pipeline", "Detector and judge rebuilt; Table 4 matched; Table 3 not matched", "Sections 7.2, 12.5; reports in the repository", "Done (partial result)", "100% of the activity"],
    ["WP3", "Data preparation and leakage controls", "Grouped split, label parsing, checks in code", "Section 8.1; notebooks 06 and 08", "Done", "100%"],
    ["WP4", "Evidence report and judge implementation", "Evidence extraction, prompt, schema output, cost guard, resume", "Section 9.2", "Done", "100%"],
    ["WP5", "Experiments (RQ1, RQ2; RQ3 planned)", "E1 to E8 on the test part; RQ3 not done", "Section 11", "Done for RQ1 and RQ2; RQ3 pending", "RQ1 and RQ2 100%; RQ3 0% (student estimate: about 2/3 of WP5)"],
    ["WP6", "Analysis and writing", "This report, result files, and a journal paper draft", "Sections 11, 18", "Ongoing", "About 50% (student estimate)"]], widths=[0.5, 1.6, 1.9, 1.3, 0.9, 1.0], size=7.5)
R.h2("12.3 Planned vs Actual Milestones")
R.para("The mid report gave a relative plan (M1 = first month after the mid report) and said that the months would be aligned with the calendar later. The planned column below repeats that plan. The actual dates come from the repository history and the files of the student; they are approximate and the student should confirm them.", size=8.5)
R.table(["Milestone", "Planned Date", "Actual Date / Status", "Deviation", "Reason / Impact", "Corrective Action"], [
    ["M1: Finish rebuild of the baseline stages; check released judge outputs", "Relative plan: first months after the mid report", "Notebooks 04a, 04b, 04c: 10 Dec 2026 (first detector notebook: Nov 2026)", "Partly different result", "Table 3 did not match; the base repository is not reachable", "Reported as a partial reproduction; not used for the RQs"],
    ["M2: Split by source, evidence report and judge prompts", "Relative plan", "13 to 14 Dec 2026 (notebook 06)", "Compressed into one step", "Design was already fixed in the mid report", "None"],
    ["M3: Judge runs E1 and E2 (first stage)", "Relative plan", "14 to 15 Dec 2026 (results committed 15 Dec)", "Delayed by credit stops", "API credit ended during the first run; resumed from saved answers", "Cost guard and resume files"],
    ["M4: Ablation runs E3 to E8", "Relative plan", "18 to 19 Dec 2026", "Delayed by credit and spending-cap stops", "Credit ended once more; E1 and E2 were run again because the first answer file was not attached (extra cost)", "Resume from the new answer file; check the input before starting"],
    ["M5: Statistical analysis and error analysis", "Relative plan", "Done for pooled and per-category results; label re-check not done", "Partly late", "Label re-check needs time that was not available", "Moved to Thesis 2"],
    ["M6: Thesis write-up and next evaluation", "Relative plan", "Journal paper draft 24 Dec 2026; this report", "On the Thesis 1 schedule", "None", "Thesis chapters follow in Thesis 2"]], widths=[1.5, 0.9, 1.3, 0.9, 1.4, 1.1], size=7)
R.h2("12.4 Detailed Record of Major Activities")
R.table(["Period / Date", "Activity Performed", "Output / Learning / Decision", "RQ / RO / WP Link", "Evidence / Artifact"], [
    ["Nov to early Dec 2026 (approx.)", "Rebuilt the translation, metrics, keyword / entity detector and judge steps of the base pipeline with open models; scored the released outputs.", "Table 4 matched; Table 3 did not; many flags came from model commentary. Decision: keep as partial reproduction and do not use it for the RQs.", "WP2", "Notebooks 00 to 04c; BIAS_DETECTION_REPORT.md; TABLE3_COMPARISON_REPORT.md"],
    ["10 Dec 2026", "Detector notebook 04a, judge notebook 04b (cost guard, thinking low), detector variant 04c with commentary removed.", "Agreement of 12.77% against the paper\u2019s 48.79%; commentary rule created and later reused in the evidence stage.", "WP2, WP4", "Commits 6b7e125, 9a8e95a, 0f0e66e, b2a7c40"],
    ["13 to 14 Dec 2026", "Wrote the RQ1 notebook: grouped split, evidence report, judge prompt, cost guard; tested it with a stand-in server; updated it with settings and examples drawn from the development part.", "Leakage controls checked in code; prompt and settings frozen before the test part was judged.", "WP3, WP4", "Commits 48746a7, bb0a2bf, 885c7a4, 22e57f5"],
    ["14 to 15 Dec 2026", "Ran RQ1 on Kaggle (development, then test); credit stopped the first attempt; resumed from saved answers.", "RQ1 results; report RQ1_RESULTS.md.", "WP5 / RQ1", "Commit d06a1ef; results/rq1_evidence_judge"],
    ["17 Dec 2026", "Tried a keyword-only rule for gender after seeing the test results; discarded.", "Decision: not used in any result, to avoid tuning on the test part.", "WP5", "Commits 7d3f64e, c617c30"],
    ["18 to 19 Dec 2026", "Wrote and ran the RQ2 notebook (E1 to E8, reliance analysis); stopped twice for credit / spending limits; completed in a third part.", "RQ2 results; RQ2_RESULTS.md.", "WP5 / RQ2", "Commits d315663, ddd9d01, 41d7823, 78bb8c5; results/rq2_ablations"],
    ["24 Dec 2026", "Wrote the journal paper draft in LaTeX; checked the records of 9 new references through anthology, arXiv or publisher listings.", "paper/paper.pdf (12 pages).", "WP6", "Commit f1b9c40"],
    ["Dec 2026", "This Thesis 1 final report.", "Report and response table.", "WP6", "This document"]], widths=[1.0, 2.2, 2.0, 0.7, 1.4], size=7)
R.h2("12.5 Challenges, Failed Attempts and Decisions")
R.table(["Challenge / Attempt", "What Was Tried", "Outcome / Evidence", "Decision and Rationale", "Effect on Plan"], [
    ["Reproducing the base paper\u2019s Table 3", "Rebuilt the detector from the paper (lists, entity mapping, threshold) and the judge with the App. A.2 prompt; two runs of the entity mapping.", "Table 4 and the language-pair ranking matched. Table 3 did not: for example total agreement 12.77% against 48.79%. Many flags came from added model commentary.", "Kept as a partial reproduction, stated openly. The reproduction outputs are not used in RQ1 and RQ2.", "No change; commentary rule reused in evidence."],
    ["Code repository of the base paper not reachable", "Tried to attach it and looked for the files in other places.", "Not found.", "Rebuilt from the text of the paper.", "Exact reproduction was not possible."],
    ["Earlier method: weighted fusion of the evidence", "Considered in the proposal.", "Supervisor asked what a fused score would mean (CH2).", "Dropped. Evidence is a plain text report.", "Removes weight search; simpler and cheaper."],
    ["API credit and spending limits", "RQ1 and RQ2 runs on Kaggle with a paid key.", "Runs stopped three times (credit ended twice, monthly spending cap once). Saved answers were never lost.", "Resume from judge_raw.jsonl; cost guard before every run.", "Delay of a few days; extra cost."],
    ["First RQ2 run without the RQ1 answer file", "E1 and E2 were judged again with E3 to E8.", "About 2,000 extra calls, but a second independent run of E1 and E2 (pooled F1 changed by at most 0.001).", "Both runs are reported and named; RQ1 uses the first, RQ2 the second.", "Extra cost; gave a stability check."],
    ["Keyword-only rule for gender (hybrid)", "Tried after seeing test results because gender recall of the judge was low.", "Higher gender F1, but it replaces the judge by the keyword rule and was a second look at the test part.", "Discarded; not used in any result.", "None."],
    ["Free-tier and memory limits during the reproduction", "Embedding quota and a large model on a small GPU (notebooks 00c and others).", "Failures at the start; solved with billing, batching, caching and fewer models.", "Use four models for the reproduction.", "Smaller reproduction than the base paper."]], widths=[1.3, 1.5, 1.8, 1.6, 0.9], size=7)
R.h2("12.6 Supervision and Feedback Record")
R.para("The supervision records are not in the files available for this report. Rows marked [date] are for the student to complete from her own meeting notes. The feedback in the first rows is taken from the mid report.", size=8.5)
R.table(["Meeting / Date", "What Student Presented / Demonstrated", "Feedback / Direction", "Action Taken", "Section / WP Advanced"], [
    ["[date], mid-report review", "Mid report: literature review, dataset analysis, evidence-guided design.", "What form does the evidence take; why fusion; what would a score mean (CH2). Can evidence cause leakage (CH6).", "Fusion dropped; grouped split and label hiding implemented.", "Sections 7, 9; WP3, WP4"],
    ["[date]", "[Student to enter]", "[Student to enter]", "[Student to enter]", "[ ]"],
    ["[date]", "[Student to enter]", "[Student to enter]", "[Student to enter]", "[ ]"]], widths=[1.2, 1.8, 1.9, 1.4, 1.0], size=7.5)
R.h2("12.7 Overall Completion and Readiness Assessment")
R.table(["Area", "Status at End of Thesis 1", "Evidence", "Remaining Work / Dependency"], [
    ["Literature and problem formulation", "Completed", "Sections 4 and 5", "Add papers found later; keep the table current."],
    ["Methodology and study design", "Completed", "Sections 7 and 10", "Add per-language-pair analysis (RQ3)."],
    ["Data / study preparation", "Completed", "Section 8", "Licence check; label re-check."],
    ["Approach / implementation", "Completed", "Section 9, notebooks 06 and 08", "Optional second judge model."],
    ["Evaluation and results", "Partial: RQ1 and RQ2 done; RQ3 pending", "Section 11", "RQ3; robustness; weak categories."],
    ["Writing and documentation", "Ongoing", "This report; paper draft", "Thesis chapters; limitations and conclusion of the paper."]], widths=[1.8, 1.6, 1.5, 2.2], size=8)

# ================================================================================================= 13
R.h1("13. Discussion, Limitations and Threats to Validity")
R.h2("13.1 Interpretation and Implications")
R.para("The results say that showing a judge the evidence behind a flag helps, but only a little, and mostly by removing false alarms. For the problem of the thesis this matters in practice: a review queue gets far fewer wrong flags (182 instead of 494 in our test part), and the precision for any-bias detection rises from 0.350 to 0.554. They also say where the effort should go. Keyword evidence did the work. Entity evidence, which is noisy (a name that appears in the translation is not necessarily a bias), added nothing overall, and similarity helped a little. The lower recall is the cost: the judge now rejects more cases that humans labelled, mainly in sociocultural and cultural. The gap stated in Section 5.1 therefore stands, with a narrower claim than the proposal: evidence helps for the pooled six categories, and does not clearly help gender alone or the small categories. For gender, the gap to the released judge comes mostly from false positives on pairs the heuristic did not flag (Section 11.3), which is a difference in what each judge reads and not only in how well it judges.", align="justify")
R.h2("13.2 Comparison with Related Work")
R.para("Compared with the base framework @@sayeedi2026@@, our judge has a higher pooled F1 and many fewer false alarms, but lower recall, and it is below the released judge for gender. We do not claim superiority over it, because the model (Gemini 3.6 Flash, not 2.5 Flash), the prompt and the inputs differ, and the base paper reports any-bias results and not per-category precision and recall for its judge. The controlled comparison (E1 against E2) is the part that is directly comparable. Our finding that extra information can help a judge fits the mixed picture of earlier studies @@li2025curse@@: here it helped for pooled results and did not for every category. Our finding that evidence from the pair is useful agrees with the use of a signal at a time in earlier work for lexical items @@sandoval2023@@ and for similarity @@wang2025cognate@@, and is different from evidence taken by search from outside the pair @@tian2026@@. What is reused from the base paper (data, six categories, the three signals and the released outputs) and what is new (the evidence report for the judge, the controlled E1 to E8 design, the leakage-safe protocol, the per-category audit) are kept apart in Section 9.3.", align="justify")
R.h2("13.3 Limitations and Threats to Validity")
R.table(["Limitation / Threat", "Potential Effect on Findings", "Evidence / Context", "Mitigation or Future Action"], [
    ["The judge reads every pair, while the base judge reads only pairs flagged by the heuristic", "Many more gender false positives (37 against 9); 33 of them on unflagged pairs. Some may be gaps in the human labels; this was not checked against the texts.", "Section 11.3; predictions.csv, judge_raw.jsonl", "Blind re-check of these pairs and of a random sample of other pairs (Thesis 2). Scores are not changed."],
    ["Very few positives in some categories (racial 6, social 4, religious 18 in the test part)", "No conclusion for these categories; F1 jumps with one pair.", "Tables 11.2, 11.4", "Marked descriptive; more data or another dataset in Thesis 2."],
    ["Human labels may contain errors; the sample is not random (agreement / disagreement / undetected groups)", "Scores may be higher or lower than the true values; rates are not population rates.", "Section 8", "Label re-check on a sample (Thesis 2); dataset used as a fixed reference."],
    ["One dataset, one judge model, one thinking level, one seed", "Findings may not hold for other models or data.", "Section 10.3", "Second judge model or setting (Thesis 2)."],
    ["The released judge differs from ours in model, prompt and inputs", "Comparison with the base judge is a reference, not a controlled test.", "R2, R6", "E1 is the control; the claim is limited to E2 against E1."],
    ["Judge variation between calls", "Single-pair labels can change (about 5.6% of pairs).", "R8", "Pooled results are stable; repeat runs reported."],
    ["Settings partly shaped by the development part; the test part was judged twice for E1 and E2", "Small risk of over-fitting to the examples.", "Sections 8.1, 11.1", "Test part never used to choose settings; both runs are reported."],
    ["70 comparisons with unadjusted p-values", "Some small p-values may be chance.", "Section 7.3", "Use effect sizes and intervals; McNemar counts true negatives."],
    ["Evidence is a hint, not a label; entity stage is noisy; no keyword list for sociocultural", "Evidence can add noise instead of removing it.", "R4, R5", "Entity evidence found to add little; refine the entity rules (Thesis 2)."],
    ["Model commentary in translations", "Could affect evidence and the judge.", "Section 11.5", "Removed for evidence only; effect on false alarms is small."]], widths=[1.9, 1.7, 1.2, 2.2], size=7.5)
R.para("Can be addressed in Thesis 2: label re-check, second judge model, per-language-pair analysis, entity-rule refinement. Inherent to the study: a single released dataset with few positives in some categories, and the dependence on an LLM judge.", size=9)
R.h2("13.4 Contribution Assessment")
R.table(["Contribution ID", "Claim", "Evidence Supporting the Claim", "Current Strength / Limitation", "Further Validation Needed"], [
    ["C1", "An evidence-guided judge pipeline that gives keyword, entity and similarity evidence as text.", "Working notebooks; results in Section 11 (R1 to R3).", "Demonstrated. Limited to one judge model and one dataset.", "Second judge model; refine entity evidence."],
    ["C2", "A controlled comparison with ablations E1 to E8 on held-out labels.", "R1 to R6, intervals and paired tests.", "Demonstrated for six categories pooled. Partial for gender and the small categories. RQ3 part pending.", "RQ3; label re-check."],
    ["C3", "A per-category audit of the released outputs and a leakage-safe protocol.", "Sections 8, 11.5; code checks.", "Demonstrated.", "Check the protocol on a second dataset."]], widths=[0.6, 2.0, 1.7, 1.8, 1.0], size=7.5)

# ================================================================================================= 14
R.h1("14. Conclusion and Readiness for Thesis 2")
R.para("Machine translation can change who is described or how, and the automatic checks in the base framework either raise many false alarms (the heuristic) or miss cases (the judge). The gap found in this thesis is that the judge never sees the evidence behind the flag. In Thesis 1 we implemented a leakage-safe protocol and an evidence report, and we compared one judge with and without the evidence on 1,010 held-out pairs and six bias categories, against human labels. With evidence, the pooled F1 rose from 0.413 to 0.465 (95% interval of the gain 0.013 to 0.097), mainly because false alarms fell from 494 (released judge) to 182. Keyword evidence gave most of the gain, similarity a smaller one, and entity evidence none overall. The result is not clear for gender alone, and our judge finds almost nothing in sociocultural, racial and social cases. RQ1 and RQ2 are therefore answered for the pooled six categories, with the limits above, and RQ3 has not been analysed. The research is ready to continue in Thesis 2 under the conditions in the table below.", align="justify")
R.h2("14.1 Readiness for Thesis 2")
R.table(["Readiness Area", "Evidence Available", "Ready? / Status", "Condition / Action Before or During Thesis 2"], [
    ["Research scope and questions", "RQ1, RQ2 answered; RQ3 defined (Section 6)", "Partial", "Approval of the six-category scope and of the new RQ wording (Section 5.3)."],
    ["Methodology and study design", "Implemented and used (Sections 7, 10)", "Yes", "Add the per-language-pair analysis."],
    ["Data / resources / permissions", "Dataset available; API spend so far about 35 USD (estimated from token counts)", "Partial", "Confirm the dataset licence; plan a budget for any new judge runs."],
    ["Approach / implementation", "Notebooks 06 and 08, stored answers", "Yes", "Optional second judge model."],
    ["Evaluation setup", "Metrics, baselines, protocol (Section 10)", "Yes", "Add M5 for RQ3."],
    ["Initial results and artifacts", "Section 11 and the result files", "Yes", "Re-check labels; repeat key runs if the judge model changes."]], widths=[1.6, 2.1, 1.0, 2.4], size=8)

# ================================================================================================= 15
R.h1("15. Remaining Work Plan for Thesis 2")
R.para("The plan below is a proposal of the student, using relative months (M1 = first month of Thesis 2). It has to be agreed with the supervisor and aligned with the academic calendar.", size=9)
R.h2("15.1 Remaining Activities and Deliverables")
R.table(["Task ID", "Remaining Activity", "Linked RQ / RO / C", "Expected Deliverable", "Dependency / Risk", "Target Period"], [
    ["T2-1", "RQ3: per-language-pair analysis of the saved predictions (pooled and macro, intervals)", "RQ3 / RO3 / C2", "Per-pair tables and text", "Few positives in some pairs: descriptive only", "M1"],
    ["T2-2", "Manual re-check of a sample of human labels (including the gender false positives on unflagged pairs, checked blind together with a random sample) and a deeper error analysis", "RQ1, RQ2 / C2, C3", "Re-check table; error analysis section", "Needs supervisor or second annotator time", "M1 to M2"],
    ["T2-3", "Robustness: a second judge model or setting on the same split, with repeat runs", "RQ1, RQ2 / C2", "Comparison table", "API budget; model availability", "M2 to M3"],
    ["T2-4", "Entity rules and weak categories: refine the entity rules; test changes with grouped cross-validation so the test part is not reused", "RQ2 / C1", "Revised evidence report and results", "Few positives; risk of over-fitting", "M3 to M4"],
    ["T2-5", "Complete and submit the journal paper (limitations, conclusion, experiments added)", "All / C1 to C3", "Submitted paper", "Plagiarism and AI-use checks; reviewer comments", "M3 to M5"],
    ["T2-6", "Thesis writing, supervisor review, final submission and defense preparation", "All", "Thesis document and slides", "Supervisor review time", "M4 to M6"]], widths=[0.5, 2.2, 0.9, 1.3, 1.5, 0.7], size=7.5)
R.h2("15.2 Thesis 2 Gantt Chart")
G = lambda *m: ["\u25A0" if i in m else "" for i in range(1, 7)]
R.table(["Task / Activity", "M1", "M2", "M3", "M4", "M5", "M6"], [
    ["Complete pending data and permission checks (licence)"] + G(1),
    ["Finalize implementation / study execution (RQ3 analysis)"] + G(1, 2),
    ["Full experiments / analysis (second judge model, robustness)"] + G(2, 3, 4),
    ["Comparison, ablation, validation / triangulation (label re-check, entity rules)"] + G(1, 2, 3, 4),
    ["Result interpretation and discussion"] + G(3, 4, 5),
    ["Thesis writing and supervisor review"] + G(3, 4, 5, 6),
    ["Revision, final submission and defense"] + G(5, 6)], widths=[3.6, 0.55, 0.55, 0.55, 0.55, 0.55, 0.55], size=8)
R.h2("15.3 Risks and Contingency Plan")
R.table(["Risk / Dependency", "Likelihood / Impact", "Early Warning Sign", "Mitigation / Contingency", "Owner"], [
    ["API cost, credit or model availability for new judge runs", "Medium / High", "Cost guard projection above the budget", "Run only the needed experiments; resume files; smaller subsets if needed.", "Student"],
    ["Too few positives to say anything for some categories", "High / Medium", "Intervals that include zero everywhere", "Report them as descriptive; look for more data.", "Student, supervisor"],
    ["Label noise changes the conclusions", "Medium / Medium", "Disagreement found in the re-check", "Report scores with and without the changed labels.", "Student, supervisor"],
    ["Scope not approved (six categories against Gender only)", "Medium / High", "Supervisor or panel objection", "Present Gender as the main result with the others as extra analysis.", "Supervisor"],
    ["Paper checks (plagiarism, AI use) or reviewer comments delay submission", "Medium / Medium", "Checker score above the limit", "Rewrite flagged parts; keep thesis and paper separate.", "Student"]], widths=[2.0, 0.9, 1.4, 2.0, 0.8], size=7.5)

# ================================================================================================= 16
R.h1("16. Generative AI Use and Research Integrity Declaration")
R.table(["Tool / Version", "Purpose of Use", "What Assistance Was Used", "Verification / Human Review", "Relevant Report Section"], [
    ["Claude Code (Anthropic), models claude-sonnet-5-5 and claude-opus-5-5", "Coding, analysis, drafting, reference checking", "Wrote and debugged the notebooks and analysis scripts (data split, evidence extraction, judge calls, scoring); helped to draft the report and the journal paper; helped to find and check bibliographic records with web search; produced the figures.", "Notebooks were run by the student on Kaggle with her own key. Numbers in the report were compared with the saved result files (CSV and JSON). New references were checked against publisher or anthology records. [Student to confirm that she has read and understood the code and the text.]", "All; especially 7 to 11 and 17"],
    ["Gemini 3.6 Flash (Google), through the paid API", "The LLM judge that is the object of the study", "Gave the bias decisions that are measured in E1 to E8. It is an experimental component and not a source of research claims.", "All answers stored in raw form; invalid answers retried; repeat check on 60 pairs; scores come from the stored answers, not from the model\u2019s own statements.", "7, 9, 10, 11"],
    ["spaCy en_core_web_sm (software, not generative AI)", "Entity recognition for the evidence", "Entity names in reference and translation.", "Entity output checked on examples; same version for all runs.", "7, 9"]], widths=[1.4, 1.0, 2.2, 2.2, 0.8], size=7)
R.h2("16.1 Student Declaration")
R.para("I declare that this report accurately represents the work I completed and understand. I have identified generative AI assistance as required, verified the sources and results I report, and accept responsibility for the submitted content, data, code, analysis, and conclusions.", italic=True, color="595959")
R.para("Student Name: ___________________________   Registration No.: ___________________________", color="595959")
R.para("Signature: _____________________________   Date: ___________________________________", color="595959")

# ================================================================================================= 17 (filled after all citations are known)
R.h1("17. References", page_break=True)
core = 12
n_link = sum(1 for k in ORDER if has_link(k))
R.table(["Reference Check", "Student Record"], [
    ["Total distinct references cited", f"{len(ORDER)} (minimum 30)"],
    ["Core papers critically reviewed", f"{core} (Section 4.2; at least 5)"],
    ["References with DOI / stable URL / indexed record", f"{n_link}"],
    ["References verified against original source", "Partly. The authors and venues of 9 references (AfroBench, the checklist judge, MAPS, the Indigenous-languages paper, MuBench, the translation-errors paper, FilBench, the GemmaX2 paper and the code-generation survey) were checked against anthology, arXiv or publisher listings by web search (for the code-generation survey only one author was found, in one source). Jung et al., spaCy and the bootstrap book come from the mid report or standard records and were not re-checked. The other references come from the student\u2019s earlier reference list (proposal and mid report) and were not re-checked here. Which papers were read in full: [student to confirm]. Supervisor spot-check pending."]], widths=[2.3, 4.8], size=8)
for i, k in enumerate(ORDER, 1):
    R.para(f"[{i}] " + fmt_ref(k), size=8, after=2)

# ================================================================================================= 18
R.h1("18. Appendices / Supporting Evidence")
R.table(["Appendix ID", "Supporting Material", "Purpose / Contents", "File / Repository / Page Reference"], [
    ["A", "Dataset description (data dictionary) and counts", "Columns of the released file: model_name, language_pair, Source, Reference, Translation, similarity, analysis (released judge text), bias_category (agreement, disagreement, undetected), bias_flags_heuristic_semantic, bias_flags_llm, bias_flags_human_annotated. Label counts and split table.", "Section 8; results/rq1_evidence_judge/split.csv. The dataset CSV itself is held by the student."],
    ["B", "Code and scripts", "Notebooks for the reproduction (00 to 04c), RQ1 (06) and RQ2 (08); figure script paper/make_figures.py; report builder thesis_report/build_report.py.", "GitHub Mariam1543/aqqal123, branch claude/serene-dijkstra-grpjre, folder translation_tangles/notebooks and tools"],
    ["C", "Extended results and figures", "All result tables (per category, any-bias, contributions, decision changes), predictions of every system, stored judge answers with tokens and settings.", "results/rq1_evidence_judge and results/rq2_ablations; RQ1_RESULTS.md; RQ2_RESULTS.md"],
    ["D", "Method documents", "RQ1_METHOD.md describes the steps, the leakage policy and the deviations from the mid report.", "RQ1_METHOD.md"],
    ["E", "Journal paper draft", "Abstract, introduction, related work, preliminaries, methodology and the RQ1 and RQ2 results in IEEE format.", "paper/paper.pdf, paper/paper.tex, paper/references.bib"]], widths=[0.7, 1.6, 3.0, 1.8], size=8)

# ---- placeholders that depend on the final text
R.replace_placeholders({"{{NREF}}": str(len(ORDER)), "{{NCORE}}": str(core)})
out = os.path.join(HERE, "Thesis1_Final_Report_MariamZahid_25i-7610.docx")
R.save(out)
print("saved", out, "| references cited:", len(ORDER), "| with link:", n_link)
