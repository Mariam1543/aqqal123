"""Speaker notes for the Thesis 1 Final Presentation. Writes them into the pptx and into a Word file."""
import os
from pptx import Presentation
from docx import Document
from docx.shared import Pt

HERE = os.path.dirname(os.path.abspath(__file__))
PPTX = os.path.join(HERE, "Thesis1_Final_Presentation_MariamZahid_25i-7610.pptx")

NOTES = [
("Title", [
 "Assalam-o-alaikum and good morning, respected panel. I am Mariam Zahid, MS AI, registration number 25i-7610. My supervisor is Dr. Basharat Hussain.",
 "My thesis title is Evidence-Guided LLM-as-a-Judge for Translation-Bias Detection.",
 "In the next minutes I will show what I completed in Thesis 1, what the results really say, including the weak parts, and what I plan for Thesis 2."]),
("1. Thesis 1 Overview / Progress at a Glance", [
 "Let me start with the aim. A translation can read well and still change who is described. For example, 'her comments' becomes 'his comments'. We call this translation bias.",
 "My aim is to test one idea: if an AI judge also sees hints from the translation pair, such as keyword, name and similarity hints, does it find bias better than a judge that sees only the texts?",
 "In Semester 1 I finished the literature review, the design, the data preparation and the experiments for RQ1 and RQ2. With evidence, the pooled F1 score goes from 0.413 to 0.465.",
 "In this table, each row has a file or a report section as proof. The paper draft and thesis chapters are still ongoing, and checks with other judge models are pending for Thesis 2."]),
("2. Response to Proposal Defence and Mid-Report Feedback", [
 "These are the comments that really changed my work.",
 "First, the panel asked me to narrow the scope. In Thesis 1 I analyse all six categories, and I score each category on its own, so no category is traded against another. I have three reasons. One, the dataset and the base paper are built on six categories. The base detector and judge run on all six, so using fewer would test only a part of the base task. Two, the weakest part of the base design is in cultural and sociocultural, where the precision of both the released rules and the released judge is below 0.13. Also, for RQ2 sociocultural has no keyword list in the base paper, so entity evidence is the only text hint there. Three, a real review system must handle all categories, because false alarms can come from any of them. The work also goes into a journal paper, which covers six categories like the base paper.",
 "Second, the panel asked where the evidence comes from, how this differs from existing work, and why not use the metrics of the literature. Where the evidence comes from: each of my three signals has support in earlier studies. Sandoval and colleagues showed that words and names carry measurable social bias. Yan and colleagues used named-entity recognition with back-translation to find omitted, extra or wrong words. Wang used semantic similarity to detect translation bias in cognate terms, with F1 between 0.85 and 0.94, and Liu and Wen used it to control information distortion in news translation. How it differs: those studies use one signal for one task each. In the base paper the judge sees only the reference and the translation, and the keyword and entity hints stay in the rule stage. The closest work that gives a judge evidence, Tian and colleagues, takes it from outside the pair and targets translation quality. Mine comes from the pair itself, and I test it with a control, E1, because Li and colleagues showed that extra information can help or bias a judge. Why not the metrics of the literature: I reviewed them. WinoMT needs constructed challenge sentences, MT-GenEval needs counterfactual references, Translate with Care needs scenarios with a known pronoun, and FairTranslate and mGeNTE need gender variants or neutral references. My pairs do not have these. My task is to detect bias in given translations and compare with human labels, so precision, recall and F1 are right, as in the base paper. I also added a repeat-run check.",
 "Third, about resources: I used the existing dataset, no new annotation, and when API credit stopped, I resumed from saved answers.",
 "From the mid-report review: the supervisor asked if evidence can cause leakage, so I split the data by source before any judging. He also asked for experiments in stages, so I ran E1 and E2 first and then E3 to E8. RQ3, language pairs, is not reported and moves to a check in Thesis 2."]),
("3. Background, Motivation and Running Example", [
 "Machine translation can quietly change who is described, for example gender, culture or religion. LLM-as-a-judge means a strong model checks the output of another system.",
 "The base paper, Translation Tangles, first uses simple rules, then a Gemini judge, on 1,439 human-labelled pairs from 11 languages to English, with six bias categories.",
 "Think of a news platform that translates posts into English. An automatic check decides which translations go to human reviewers. Too many false alarms waste the reviewers' time. Misses let wrong translations reach readers.",
 "Now the running example, row 372, Lithuanian to English. The reference says 'Her comments', the translation says 'His comments'. The human label is gender. The released judge said no bias, so it missed it. The released rules found gender but also wrongly flagged cultural.",
 "Our judge said gender, with and without evidence. So please note: this example explains the pipeline. It does not prove that evidence helps. That is measured on all 1,010 test pairs.",
 "If asked: the wrong translation was made by a translation model in the dataset. Our judge does not translate or change anything. It only checks."]),
("4. Literature Review and Critical Synthesis", [
 "I found three themes. One: most bias work in translation is about gender. The base paper is the only work I found that covers six categories with human labels.",
 "Two: each of our three signals, keyword, name and similarity, was used before, but one signal at a time and for other tasks.",
 "Three: LLM judges are useful but not always reliable. They vary across languages, and extra information can help or bias them. Fu and Liu found agreement of only about 0.3 and Li and colleagues showed extra information can bias a judge.",
 "So I do not assume that evidence helps. I test it with a control, E1, which is the same judge with no evidence.",
 "Even the closest work that gives a judge evidence, Tian et al., takes it from outside the pair and targets translation quality, not bias. Ours comes from the pair itself.",
 "In the table, the first row is the base paper. The next four are the studies behind my three signals: Sandoval for keyword, Yan for entity, and Wang and Liu and Wen for similarity. Each was used for one signal and one task, and none is about translation bias with a judge. The last three are about judges. The last column says what each study means for my thesis."]),
("5. Updated Research Gap and Problem Statement", [
 "In the base paper, the judge sees only the reference and the translation. The hints that raised the flag stay in the rule stage and never reach the judge.",
 "The released data shows the weakness. The rules have many false alarms, any-bias precision 0.273. The judge has better precision, 0.351, but it misses cases.",
 "After my results, the gap still stands but with a narrower claim. Evidence is improving the result when six categories are pooled. For the smallest categories it is improving, but not that much, and for gender the result is about the same.",
 "What changed since the proposal: six categories instead of one; RQ3 is not carried forward; the judge is Gemini 3.6 Flash; a grouped split was added; and a baseline called B2 prime was added after the results were known.",
 "Now I read the problem statement slowly. It describes the problem, not the solution."]),
("6. Research Questions, Objectives and Traceability", [
 "I carry forward two questions. RQ1: does giving keyword, entity and semantic evidence to an LLM judge improve bias detection compared with a judge with no evidence?",
 "RQ2: how much does each evidence type contribute, separately and together?",
 "RQ1 is answered for the six categories pooled: yes, evidence is improving the result. For the smallest categories it is improving, but not that much, and for gender it is about the same. RQ2 is answered: keyword evidence gives most of the gain, semantic a smaller part, entity none overall.",
 "Each question is linked to an objective, to work I completed, and to files that can be checked.",
 "The wording now says six categories. RQ3 from the mid report is not reported."]),
("7. Research Methodology and Work Completed", [
 "The study is a controlled comparison on an existing human-labelled dataset.",
 "The same judge answers in two conditions. Condition A is E1, with no evidence. Condition B is E2 to E8, with an evidence report. Model, settings, prompt and examples are fixed, so any difference comes from the evidence.",
 "RQ1 is E2 against E1. RQ2 is E1 to E8. Answers are scored against the human labels with precision, recall and F1, with bootstrap intervals and a paired McNemar test.",
 "On ethics: the data is public, there is no new annotation and no personal data. The data is split by source before judging, and the test part was never used to choose a setting.",
 "The table shows what I actually did: 429 development and 1,010 test pairs, about 2,000 judge calls for RQ1, about 8,000 for RQ2, and 871 for the base design re-run."]),
("8. Data / Dataset / Study Context", [
 "I use one dataset, the one released with the base paper: 1,439 pairs, 712 different source sentences, 11 language pairs, human labels in six categories.",
 "I split it by source and by reference, so the same sentence never sits in both parts: 429 pairs for development and 1,010 for testing. The test part has 237 positive labels, gender 135, sociocultural 44, cultural 30, religious 18, racial 6 and social 4.",
 "So racial and social have too few cases for any conclusion.",
 "Two honest points: I have not yet checked the dataset licence, and I did not re-check the human labels, because that needs extra annotators. The sample is also not random.",
 "D2 is the judge answers I produced. D3 is my own translations from the reproduction, which I did not use for RQ1 or RQ2 because they have no human labels. Everything in this table is data I really have. Nothing is only planned."]),
("9. Updated Approach / Framework and Implementation Status", [
 "This is my methodology diagram. It has four stages.",
 "Stage 1: split the data by source and reference first, so nothing leaks.",
 "Stage 2: for each pair, build a short text report with keyword, name and similarity hints, computed from the texts only. The similarity value is the one stored in the released dataset.",
 "Stage 3: the same judge, Gemini 3.6 Flash, answers with only the texts and then with the texts plus the report. The grid at the bottom shows which evidence each experiment E1 to E8 gets.",
 "Stage 4: compare the answers with the human labels, which the judge never sees.",
 "The table on the right shows status. All four stages are implemented and run. The only thing not done is checks with other judge models, which is Thesis 2.",
 "If asked about the reproduction: it was partial. Table 4 of the base paper matched, Table 3 did not, and I did not use it for RQ1 or RQ2. It helped me verify my scoring code, reuse the keyword lists and the cleaning rule, and build the base-judge re-run."]),
("10. Explicit Research Contributions", [
 "I have three contributions, C1 to C3.",
 "C1 is the evidence-guided judge pipeline: the judge gets keyword, name and similarity hints as a text report. In the base paper the judge never sees the evidence.",
 "C2 is a controlled comparison with eight experiments. Earlier work tests one signal for one task. This is demonstrated for the six categories pooled, and only partly for gender and the small categories.",
 "C3 is a per-category check of the released outputs, together with a leakage-safe protocol: grouped split, intervals and paired tests.",
 "Every claim has a status: demonstrated or partial. Nothing here is only proposed."]),
("11. Evaluation Strategy and Experimental Protocol", [
 "Precision tells us how many flags are right. Recall tells us how many real cases we find. F1 combines both. I also count false alarms.",
 "Everything is measured on the held-out test part against the human labels. The development part was only for choosing settings.",
 "Baselines: B1 is the released rules. B2 is the released judge with Gemini 2.5 Flash. B2 prime is the base judge design re-run with our model. E1 is our judge with no evidence, and it is the real control.",
 "For significance I use bootstrap intervals and the McNemar test.",
 "All of this is done, except M5, the scores per language pair, which is planned for Thesis 2."]),
("12. Results Obtained So Far", [
 "All numbers are on the 1,010 held-out test pairs, scored against human labels.",
 "Read the table from top to bottom. The released rules, B1, find most cases but raise 855 false alarms. The released judge, B2, cuts that to 494, with F1 0.383.",
 "Our judge without evidence, E1, has F1 0.413 and 190 false alarms. With evidence, E2, F1 is 0.465 and false alarms are 182. The gain is 0.053. Its interval is 0.013 to 0.097, and the McNemar p-value is 0.021. So the gain is small but statistically clear.",
 "The price is recall: E2 has 0.536 against 0.730 for the released judge.",
 "B2 prime was added after the RQ1 and RQ2 results were known, and I label it that way. Its F1 is 0.364, not clearly different from B2, so the newer model alone does not explain the gain.",
 "The last row is the ablations: keyword evidence alone adds 0.045, and it is the main source of the gain.",
 "Please note, 0.413 is the F1 of our own E1. It is not the base paper's score. The base paper's systems are B1 at 0.333 and B2 at 0.383."]),
("13. Results Analysis and RQ-wise Findings", [
 "What do these numbers mean? For RQ1, evidence helps a little, mostly by removing false alarms: 494 down to 182 against the released judge. The price is lower recall.",
 "E2 is above B2 by 0.082 and above B2 prime by 0.101. E1 is above B2 prime by 0.049, but that is not clear.",
 "For the smallest categories, the result is improving, but not that much. Cultural goes from 0.183 to 0.216, sociocultural from 0.021 to 0.057, and religious from 0.419 to 0.596. These gains are small and the intervals are wide, so I cannot call them clear. Racial and social have only 6 and 4 positives, and our judge found none, so I cannot say anything for them. We are planning work in Thesis 2 so that this increases more.",
 "For gender, the result is about the same. It goes from 0.698 to 0.731, which is a small change and not clear, p is 0.38. It is the same as the base design re-run with our model, 0.729, and still below the released judge, 0.820. The difference is in precision, not in recall. I looked at this after seeing the test results, so it is an explanation, not a result.",
 "For RQ2: keyword evidence is the main gain. Removing it costs 0.043. Entity evidence adds nothing overall. E4 is best at 0.471, but I singled it out after seeing the test results, so E2 stays the main setting.",
 "So RQ1 is answered for six categories pooled: it is improving the result. For gender it is about the same, and for the smallest categories it is improving, but not that much."]),
("14. Detailed Progress Achieved During Thesis 1", [
 "I show progress by work package, not by one percentage.",
 "The mid report gave only a relative plan, so the dates are actual dates from my repository history. They are approximate.",
 "Literature and gap: completed, with 12 core papers compared and 46 references.",
 "Method and data: the split, labels and evidence report are done. The base paper reproduction was partial.",
 "Build and experiments: E1 and E2 were run on 14 and 15 December, E3 to E8 on 18 and 19 December, and the base design re-run in late December. They were delayed because API credit stopped three times, and I resumed from saved answers.",
 "Writing is the only package still ongoing: thesis chapters, and the paper's limitations and conclusion."]),
("15. Challenges, Iterations and Supervisor Feedback", [
 "Not everything worked the first time.",
 "I tried to reproduce the base paper. Table 4 matched, Table 3 did not: agreement was 12.77 percent against 48.79 in the paper. The original code was not reachable. I report it as a partial reproduction and did not use it for RQ1 or RQ2.",
 "API credit and spending limits stopped the runs three times. Saved answers were never lost, so I resumed. In the RQ2 run I also judged E1 and E2 a second time because the first answer file was not attached. That cost extra but gave a stability check.",
 "The released judge differs from mine in model and design, so I added B2 prime. Its result is 0.364, which is not clearly different from the released judge.",
 "I considered re-checking the labels or finding a second dataset. That needs more annotators and no similar dataset is known, so I did not plan it.",
 "Supervisor feedback changed the work: the leakage question led to the grouped split. On my methodology diagram, he asked for a bigger font, done, and to highlight the base model and my results in the tables, done in the paper. He also asked for a more relevant base paper, and that is still pending."]),
("16. Discussion, Limitations and Threats to Validity", [
 "What the results mean: showing a judge the evidence helps a little, mostly by cutting false alarms, and keyword evidence does the work.",
 "What was unexpected: for gender the result is about the same with evidence, and for the smallest categories it is improving, but not that much.",
 "Limits, honestly. Some categories have very few positives. Human labels were not re-checked. It is one dataset and one judge model. B2 prime, the flagged-category view and the choice of E4 were made after I saw the test results. I say so, and none of them changed a setting.",
 "The judge also varies between calls: about 5.6 percent of pairs changed labels, but pooled F1 changed by at most 0.001.",
 "What I can fix in Thesis 2: other judge models, a quantitative error analysis and an external gender check. What stays: one released dataset, labels not re-checked, and dependence on an LLM judge."]),
("17. Conclusion and Readiness for Thesis 2", [
 "To summarise. The gap was that the judge never sees the evidence behind a flag.",
 "In Thesis 1 I built a leakage-safe protocol, an evidence report and a judge pipeline, and compared one judge with and without evidence on 1,010 held-out pairs. Pooled F1 rose from 0.413 to 0.465, mainly because false alarms fell. Keyword evidence gave most of the gain.",
 "RQ1 is answered for six categories pooled: it is improving the result. For gender it is about the same, and for the smallest categories it is improving, but not that much. RQ2 is answered.",
 "Before Thesis 2, I need confirmation of the dataset licence and a budget for new judge runs, about 1 to 3 dollars per model, estimated from my token counts.",
 "My final statement: the research is ready to proceed to Thesis 2 under these conditions. The remaining work is to increase the result more for gender and the smallest categories."]),
("18. Remaining Work Plan for Thesis 2", [
 "This is my plan for Thesis 2, months M1 to M6. It still has to be agreed with my supervisor.",
 "One: a quantitative error analysis from the saved predictions, done by code with no new annotation, plus a language-pair check.",
 "Two: checks with two more judge models, Claude Haiku 5.5 and GPT-5.4 nano, running B2 prime, E1 and E2 with frozen settings. The success criterion is written before the runs: E2 should stay above B2 prime inside each model.",
 "Three: an exploratory refinement for gender and the weaker categories, on the development part only. A change counts as an improvement only if it also holds on unseen data. The test part is not used to judge any change.",
 "Four: a gender-only external check on another dataset, if licence and labels allow.",
 "Then result interpretation, the journal paper, thesis writing, review and defence."]),
("19. Research Integrity, Reproducibility and GenAI Declaration", [
 "I declare that I used Claude Code, an AI coding assistant, for coding, analysis scripts, drafting and reference checking.",
 "I ran the notebooks myself on Kaggle with my own key, I compared the numbers in the report with the saved result files, and I checked new references against publisher or anthology pages. I did not cite AI as a source of any research claim.",
 "Gemini 3.6 Flash is the judge inside the experiments. It is the object of the study, not a source of claims.",
 "To reproduce: the repository has notebooks 06, 08 and 09, the split with seed 42, the prompt configuration id, and the raw judge answers."]),
("20. References", [
 "These are the key sources used in the slides, in IEEE style. The numbers match the final report, which cites 46 distinct references.",
 "If asked which papers I read in full, answer only with the ones you really read in full."]),
]

def apply_to_pptx():
    prs = Presentation(PPTX)
    # slide 1 is the title slide, the others follow in order
    assert len(prs.slides) == len(NOTES), (len(prs.slides), len(NOTES))
    for sl, (_, paras) in zip(prs.slides, NOTES):
        sl.notes_slide.notes_text_frame.text = "\n\n".join(paras)
    prs.save(PPTX)

def write_docx():
    d = Document()
    st = d.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(11.5)
    d.add_heading("Speaker Notes: Thesis 1 Final Presentation", 0)
    d.add_paragraph("Mariam Zahid (25i-7610). Say these in your own words. Short sentences are fine.")
    for i, (title, paras) in enumerate(NOTES, 1):
        d.add_heading(f"Slide {i}: {title}", 2)
        for p in paras:
            d.add_paragraph(p, style="List Bullet")
    d.save(os.path.join(HERE, "Speaker_Notes_Thesis1_Presentation.docx"))

if __name__ == "__main__":
    apply_to_pptx(); write_docx(); print("ok")
