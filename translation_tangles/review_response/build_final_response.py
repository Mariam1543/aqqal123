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

def point(title, comment, response, status):
    d.add_heading(title, 2)
    para(comment, "Comment:", 2); para(response, "Response:", 2); para(status, "Status:", 6)

h = d.add_paragraph(); r = h.add_run("Response to the Review Report"); r.bold = True; r.font.size = Pt(16)
para("Paper: Evidence-Guided LLM-as-a-Judge for Translation-Bias Detection. Student: Mariam Zahid (25i-7610). Supervisor: Dr. Basharat Hussain.", after=8)
para("Dear Sir, thank you for the review. Our point-wise response is below. The analyses are complete except T1. The paper text is being revised to include these changes.")

d.add_heading("Technical points", 1)
point("T1. Second judge model", "All experiments use a single judge.",
      "We chose the open-weight model Qwen3-32B and run E1, E2, E4, E6 and the base-prompt baseline (B2′) with the same prompt and test pairs, with repeated runs. The success criterion was fixed before the run: E2 above E1 and above B2′.",
      "Currently running. It will take about one day. The results will be reported as they come out.")
point("T2. Comparison with the released judge is confounded", "Model, prompt, source sentence and filtering all differ.",
      "We scored all systems on the 811 test pairs flagged by the base heuristic: released judge 0.383, E1 0.428, E2 0.478 (pooled F1). Gemini 2.5 Flash is not available to us, so B2′ (base prompt, our model) isolates the model: 0.364. Causal claims are limited to E2 against E1. For gender, E2 stays below the released judge (0.746 against 0.820).",
      "Analysis done. To be updated in the paper.")
point("T3. No equivalence tests", "“No effect” claims are not supported.",
      "We ran two one-sided tests. Equivalence holds from a margin of 0.034 F1 for entity evidence alone, 0.025 for entity evidence in the full report and 0.028 for semantic evidence in the full report. All “adds nothing” statements are softened.",
      "Analysis done. To be updated in the paper.")
point("T4. Multiple comparisons and macro-F1", "No correction and no macro-F1.",
      "After Holm-Bonferroni over 14 comparisons, E2 against E1 stays significant (McNemar p = 0.035; F1 difference p = 0.026). Macro-F1 over six categories rises from 0.234 to 0.273, and over four categories from 0.351 to 0.409. The released judge is higher in macro-F1 (0.475 and 0.469), and we state this.",
      "Analysis done. To be updated in the paper.")
point("T5. Sociocultural keyword list and NER", "The keyword and entity conclusion may come from missing rules.",
      "We report the five categories with a keyword list separately from sociocultural. There, keyword evidence alone adds 0.050 F1 and entity evidence 0.028, and the difference between them is not clear. For sociocultural cases entity evidence helps (0.062). A stronger NER model was not tested and is named as a limitation.",
      "Analysis done (second option of the comment). To be updated in the paper.")
point("T6. Dataset selection and label noise", "Non-random sample, no inter-annotator agreement, audit required.",
      "The base paper reports two annotators and an adjudicator but no agreement value. We could not do the blind audit because we have no annotators. We report results per sampling stratum and define a false positive as a disagreement with the released label.",
      "Audit not done; stated as a limitation.")
point("T7. Inconsistent numbers", "RQ1 and RQ2 use different runs; table errors.",
      "E1 and E2 were run twice. All tables will use one run, the one with all eight experiments (E1 0.414, E2 0.464), and both runs are reported. We checked the table values against the saved results and found no wrong value.",
      "Tables of RQ1 and Fig. 3 prepared with the new numbers. Remaining text to be updated.")
point("T8. Cost, tokens and latency", "Not reported.",
      "The evidence report raises the estimated cost from 3.22 to 3.46 USD per 1,000 pairs (7%) at list prices. Latency is about 5 seconds per call, estimated from the saved finish times.",
      "Analysis done. Table to be added to the paper.")

d.add_heading("Structural and scientific points", 1)
point("S1. Narrow scope", "Claims about multilingual detection are too broad.",
      "We narrow the title, abstract and introduction to the Translation Tangles benchmark (11 languages into English).",
      "New title and abstract prepared.")
point("S2. Missing sections", "No Conclusion, Limitations or Data Availability.",
      "We add a Conclusion, a Limitations section and a Data and Code Availability statement.",
      "Conclusion and Limitations written. Availability statement to be added.")
point("S3. Thesis text and duplicated sections", "Proposal-defence text and repeated ablation results.",
      "We remove all proposal-defence and panel text, merge the ablation section into RQ2 and reduce the tables to about eight.",
      "To be updated in the paper.")
point("S4. Related work and simple baseline", "Unrelated surveys; no non-LLM baseline.",
      "We added baselines on the same signals. A keyword rule (0.652) and logistic regression (0.638) have a higher pooled F1 than our judge (0.464), but find no cultural or sociocultural case. With the rules used as a filter, evidence still helps (0.560 against 0.514). We therefore claim only that evidence improves the LLM judge. Unrelated surveys will be removed from Section II.",
      "Baselines done. Section II to be updated. We would like your advice on this result.")

out = os.path.join(HERE, "Response_to_Sir_MariamZahid.docx"); d.save(out)
subprocess.run(["soffice", "--headless", "--convert-to", "pdf", out, "--outdir", HERE], check=True, capture_output=True)
