# Record of the review points (source for the final PDF to the supervisor)

The final PDF is made from this file when every point is finished. Nothing is sent before that.

| Point | Analysis | Paper text | Still needed |
|---|---|---|---|
| T1 Second judge | not run | not started | Kaggle: notebook 11, pilot first, then full |
| T2 Comparison with B2 | **done** | to be changed | - |
| T3 No-effect claims | **done** | to be changed | - |
| T4 Holm, macro-F1 | **done** | to be changed | - |
| T5 NER model, sociocultural list | **done** (separation, the second option of the reviewer) | to be changed | optional: stronger NER test |
| T6 Label audit | sheets and scoring script ready; **audit not done** | to be changed | decision: student audits alone, or no audit (both versions are written) |
| T7 Table inconsistencies | differences confirmed | not started | one canonical run |
| T8 Cost, tokens, latency | not started | not started | calculation from saved answers; latency sample |
| S1 Scope | - | not started | - |
| S2 Conclusion, threats, data availability | - | not started | dataset licence |
| S3 Thesis artefacts | - | not started | - |
| S4 Simple baselines | not started | not started | calculation from saved predictions |

---

## T2. Comparison with the released judge (B2) is confounded

**What was done.** All systems were scored in the regime of B2: answers count only on the 811 test pairs flagged by the released heuristic; the other 199 count as "no bias". Run by the student on Kaggle (notebook 10) and reproduced exactly here.
Files: `results/flagged_regime/`.

| System (pooled, 811 flagged pairs) | Precision | Recall | F1 | False positives |
|---|---|---|---|---|
| B2 released judge | 0.259 | 0.730 | 0.383 | 494 |
| B2' base prompt, our model | 0.262 | 0.595 | 0.364 | 397 |
| E1 no evidence | 0.391 | 0.468 | 0.426 | 173 |
| E2 full evidence | 0.432 | 0.536 | 0.478 | 167 |

| Step | What changes | Change in F1 (95% CI) |
|---|---|---|
| B2 to B2' | model | -0.019 (-0.057 to 0.023) |
| B2' to E1 | prompt, worked examples, source sentence | +0.062 (0.006 to 0.110) |
| E1 to E2 | evidence report only | +0.052 (0.011 to 0.098), McNemar p = 0.028 |
| B2 to E2 | everything | +0.096 (0.033 to 0.154) |

F1 per category, E2 against B2: gender 0.762 / 0.820, cultural 0.218 / 0.173, religious 0.596 / 0.686, sociocultural 0.058 / 0.198, racial 0 / 0.571 (6 positives), social 0 / 0.400 (4 positives).

**Must be said openly**
- E2 is above B2 in pooled F1 but below it in five of the six categories.
- "No clear change from the model" holds for pooled F1 only. McNemar differs (p = 0.015): B2' has more correct decisions (382 against 317) because of fewer false alarms, and it misses more real cases.
- The answers were not collected again; saved answers were restricted to the flagged pairs. The analysis and B2' are post hoc.
- Gemini-2.5-Flash could not be run with our prompts (not available to us, as stated by the student).

**Response.** We agree that the comparison with B2 was confounded. We now score all systems in the operating regime of B2: only the 811 pairs flagged by the base heuristic are judged, and the other 199 count as no bias. Gemini-2.5-Flash is no longer available to us, so we isolate the model with B2', which runs the base paper's prompt and input on our model. Changing the model alone gives no clear change in pooled F1 (0.383 to 0.364). Our prompt, worked examples and source sentence add 0.062 (B2' to E1), and the evidence report adds 0.052 (E1 to E2, 95% CI 0.011 to 0.098, p = 0.028). The gain over B2 is therefore not due to the evidence alone. We removed that statement, restrict causal claims about the evidence to E2 against E1, and present B2 and B2' as references. For gender, E2 remains below B2 in this regime (0.762 against 0.820).

**Paper changes:** abstract and VI-A lead with E2 against E1; remove "the evidence and not from the newer model or the new prompt alone" in VI-B; add the two tables; state the category results.

---

## T3. "Adds nothing" claims have no equivalence test

**What was done.** Two one-sided tests on the saved RQ2 predictions (grouped bootstrap, 2,000 resamples, seed 42; the 90% interval must lie inside the margin). Script `tools/equivalence_tests.py`, table `results/rq2_ablations/rq2_equivalence_tests.csv`.

| Claim | Change in F1 | 95% CI | Smallest margin that passes | p at 0.03 |
|---|---|---|---|---|
| Entity alone | +0.012 | -0.012 to 0.038 | 0.034 | 0.077 |
| Entity inside the full report | -0.006 | -0.027 to 0.015 | 0.025 | 0.016 |
| Semantic inside the full report | +0.009 | -0.013 to 0.032 | 0.028 | 0.036 |
| Gender, E2 against E1 | +0.039 | -0.002 to 0.107 | 0.094 | 0.585 |
| Cultural, E2 against E1 | -0.008 | -0.071 to 0.044 | 0.060 | 0.232 |

**Must be said openly**
- No margin was fixed before the experiments, so the smallest passing margin is reported instead of a pass or fail. At 0.02 none of the claims passes.
- These values come from the RQ2 run; the gender and cultural values differ from the RQ1 run (+0.033 and +0.032).

**Response.** We agree that an interval that includes zero does not show the absence of an effect. We reworded every such statement. We also ran two one-sided tests with the grouped bootstrap. As we had not fixed a smallest effect size before the experiments, we report the smallest margin at which equivalence holds: 0.034 F1 for entity evidence alone, 0.025 for entity evidence within the full report, and 0.028 for semantic evidence within the full report. For gender and cultural bias the margins are 0.094 and 0.060, so the data support neither a gain nor its absence. The benefit of entity evidence for sociocultural cases (+0.062, 95% CI 0.009 to 0.125) is now stated as an exception.

**Paper changes**

| Now | New |
|---|---|
| "Entity evidence adds nothing measurable overall" (abstract, VI-B) | "We found no clear overall effect of entity evidence; the data do not exclude a small effect of up to about 0.03 F1" |
| "gives no measurable gain overall" (introduction) | "showed no clear overall gain" |
| "adds little once keywords are present" (VII) | "its extra contribution is not clear once keywords are present (+0.009, CI -0.013 to 0.032)" |
| "Entities do not help overall" (VII) | "Entities showed no clear overall benefit, but they help for sociocultural cases (+0.062, CI 0.009 to 0.125)" |

---

## T4. Multiple comparisons and class imbalance

**What was done.** Holm-Bonferroni over the family named by the reviewer: E2 to E8 against E1 and against B2, 14 tests, pooled F1, RQ2 run. Two p-values are corrected: the exact McNemar test (correct decisions) and a grouped-bootstrap test of the F1 difference. Macro-F1 over six categories and over the four with at least 18 positives, with grouped-bootstrap intervals, for both runs.
Script `tools/holm_and_macro_f1.py`; tables `rq2_holm.csv`, `macro_f1.csv`, `macro_f1_differences.csv` in `results/rq2_ablations/`.

| Against E1 | Change in F1 | 95% CI (unadjusted) | McNemar p, raw | Holm (14) | F1 bootstrap p, raw | Holm (14) |
|---|---|---|---|---|---|---|
| E2 full report | +0.050 | 0.017 to 0.091 | 0.012 | **0.035** | 0.002 | **0.026** |
| E3 entity + semantic | +0.007 | -0.018 to 0.032 | 0.235 | 0.471 | 0.568 | 0.852 |
| E4 keyword + semantic | +0.057 | 0.027 to 0.090 | <0.001 | **<0.001** | 0.0005 | **0.007** |
| E5 keyword + entity | +0.042 | 0.009 to 0.079 | 0.008 | **0.032** | 0.018 | 0.162 |
| E6 keyword | +0.045 | 0.013 to 0.082 | 0.005 | **0.023** | 0.006 | 0.072 |
| E7 entity | +0.012 | -0.012 to 0.038 | 0.757 | 0.757 | 0.383 | 0.852 |
| E8 semantic | +0.028 | 0.003 to 0.054 | 0.002 | **0.012** | 0.021 | 0.162 |

Against B2: McNemar stays below 0.001 for all seven after Holm, but it is driven by false alarms. For F1 itself no comparison with B2 survives Holm over 14 tests (E2: raw 0.015, adjusted 0.150; E4: 0.077).

| System | Micro-F1 | Macro-F1, six | Macro-F1, four |
|---|---|---|---|
| B1 released heuristic | 0.333 | 0.446 | 0.496 |
| B2 released judge | 0.383 | **0.475** | 0.469 |
| B2' base prompt, our model | 0.364 | 0.295 | 0.342 |
| E1 (RQ1 / RQ2 run) | 0.413 / 0.414 | 0.220 / 0.234 | 0.330 / 0.351 |
| E2 (RQ1 / RQ2 run) | **0.465** / 0.464 | 0.266 / 0.273 | 0.400 / 0.409 |

| E2 against | Micro (RQ1 run) | Macro, six | Macro, four |
|---|---|---|---|
| E1 | +0.053 (0.013 to 0.097) | +0.046 (0.010 to 0.073) | +0.069 (0.015 to 0.109) |
| B2 | +0.082 (0.017 to 0.142) | **-0.208 (-0.318 to -0.045)** | **-0.069 (-0.151 to -0.011)** |
| B2' | +0.101 (0.055 to 0.141) | -0.028 (-0.071 to 0.060) | +0.058 (0.021 to 0.094) |

**Must be said openly**
- The evidence effect (E2 against E1) survives Holm and also holds for macro-F1, in both runs.
- E2 does **not** beat the released judge when all categories count equally. B2 and the heuristic B1 are clearly better in macro-F1. "E2 is better than B2" is true only for micro-F1.
- Single evidence types (E5, E6, E8) keep a significant McNemar result after Holm but not a significant F1 difference, so "every setting with keyword evidence is significantly better than E1" must be softened.
- Macro-F1 over six categories depends on 6 racial and 4 social positives.
- E4 was singled out after the results were seen.

**Response.** We agree with both parts. We applied the Holm-Bonferroni correction to the 14 comparisons of E2 to E8 against E1 and against B2, and we report raw and adjusted p-values next to the unadjusted intervals. The gain of the full evidence report over the evidence-free judge remains significant after correction (McNemar 0.035; bootstrap test of the F1 difference 0.026). For keyword evidence alone, semantic evidence alone and keyword plus entity evidence, the McNemar result remains significant but the F1 difference does not, and we softened these claims. We also report macro-F1. With evidence, macro-F1 rises from 0.220 to 0.266 over six categories (difference 0.046, 95% CI 0.010 to 0.073) and from 0.330 to 0.400 over the four categories with at least 18 positives (0.069, 0.015 to 0.109). However, the released judge has a higher macro-F1 than ours (0.475 over six and 0.469 over four categories), and our judge finds no racial or social case. We therefore no longer claim that our judge is better than the released judge overall; its advantage is limited to pooled F1 and comes from fewer false alarms.

**Paper changes:** add the Holm table and the macro-F1 rows; abstract, introduction and VI-A must state the macro-F1 result against B2; soften "every experiment that contains keyword evidence is significantly better than E1"; name F1 = 0.000 for racial and social.

---

## T5. No sociocultural keyword list, small NER model

The reviewer gives two options: (a) test a stronger NER model and a sociocultural list, **or** (b) separate the missing list from the general finding. **Option (b) was done.** Option (a) was not run.
Script `tools/separate_sociocultural.py`, table `results/rq2_ablations/rq2_sociocultural_separated.csv` (RQ2 run, grouped bootstrap, seed 42, unadjusted intervals).

| F1 | Five categories with a list | Sociocultural only |
|---|---|---|
| E1 no evidence | 0.496 | 0.041 |
| E7 entity only | 0.523 | 0.068 |
| E6 keyword only | 0.545 | 0.022 |
| E2 full report | 0.556 | 0.107 |

| Change in F1 (95% CI) | All six | Five categories with a keyword list | Sociocultural only (no list) |
|---|---|---|---|
| Keyword alone (E6 - E1) | +0.045 (0.013 to 0.082) | +0.050 (0.015 to 0.091) | -0.019 (-0.067 to 0.005) |
| Entity alone (E7 - E1) | +0.012 (-0.012 to 0.038) | +0.028 (0.001 to 0.057) | +0.027 (-0.008 to 0.073) |
| Keyword in the full report (E2 - E3) | +0.043 (0.017 to 0.075) | +0.048 (0.018 to 0.085) | +0.032 (-0.005 to 0.084) |
| Entity in the full report (E2 - E4) | -0.006 (-0.027 to 0.015) | +0.001 (-0.021 to 0.022) | **+0.062 (0.009 to 0.125)** |
| Keyword minus entity (E6 - E7) | +0.033 (0.005 to 0.063) | +0.022 (-0.008 to 0.056) | -0.046 (-0.106 to 0.002) |
| Full report (E2 - E1) | +0.050 (0.017 to 0.091) | +0.061 (0.024 to 0.107) | +0.066 (0.015 to 0.128) |

**Must be said openly**
- The reviewer is partly right. In the five categories with a list, entity evidence alone also helps a little, and the direct difference between keyword and entity is not clear. "Keyword dominates, entity fails" is too strong.
- What stays: inside the full report only keyword evidence has a clear extra contribution in these five categories; entity evidence has one for sociocultural only.
- Sociocultural stays weak: E2 finds 6 of 44 cases in this run (E1 finds 2); B2 finds 28.
- The split into five and one category was made after the results were seen.
- No stronger NER model and no sociocultural list was tested, so nothing can be said about what they would change. The list was not left out by us: the base paper has none.
- Development has only 21 sociocultural positives, too few to write a reliable list from it.

**Optional test (not run).** Entity evidence from `en_core_web_trf`, then E2 and E7 again: 2,020 calls, about 7 USD with Gemini 3.6 Flash (from the token counts and the prices in the notebooks), or without cost on Qwen3-32B if T1 works.

**Response.** We agree that the coverage of the rules limits this conclusion. The base paper publishes no sociocultural keyword list, and we used its lists as published, so that our evidence stays the same as in the base framework. Following the second option of the reviewer, we now report the five categories with a list and the sociocultural category separately. In the five categories, keyword evidence alone raises F1 by 0.050 (95% CI 0.015 to 0.091) and entity evidence alone by 0.028 (0.001 to 0.057); the difference between the two is not clear (0.022, -0.008 to 0.056). Within the full report, only keyword evidence has a clear extra contribution in these categories (0.048, 0.018 to 0.085). For sociocultural cases, which have no list, entity evidence is the type that helps (0.062 within the full report, 0.009 to 0.125). We therefore no longer state that keyword evidence dominates in general or that entity evidence fails. We also state that entity evidence was tested only with the small spaCy model and that a stronger tagger and a sociocultural list remain to be tested.

**Paper changes:** add the table; rewrite the keyword and entity paragraphs in VI-B and VII; abstract: "keyword evidence gives most of the gain in the categories with a keyword list"; name the small spaCy model and the missing list under limitations. The wording of T3 for entity evidence must agree with this.

---

## T6. Non-random dataset, no inter-annotator agreement, possible label noise

**Status: open.** The audit has to be done by two people. The response below has blanks that are filled from the audit, and only from it.

**Inter-annotator agreement of the base paper.** Checked in the published version (Findings of ACL 2026) and in the arXiv version: two independent annotators, blind to the system output, and a third as adjudicator. **No kappa or other agreement value is reported.**

**Sampling strata, test part, RQ1 run (computed from the saved predictions).**

| Stratum | Pairs | Human labels | F1 E1 | F1 E2 |
|---|---|---|---|---|
| Heuristic and base judge both flag | 606 | 224 | 0.437 | 0.487 |
| Only the heuristic flags | 205 | 13 | 0.111 | 0.222 |
| Neither flags | 199 | 0 | no positives; 17 false positives | no positives; 15 false positives |

Evidence helps in the same direction in each stratum, but the last two have almost no positives.

**Audit design** (notebook 12; key `review_response/audit/audit_key.csv`, not to be opened by the annotators; scoring `tools/score_audit.py`). Seed 42, 92 test pairs:

| Group | Pairs |
|---|---|
| A. Gender flags of E2 outside the heuristic flags, label says no | 33 (all) |
| B. Sociocultural labels missed by E2 | 20 of 41 |
| C. Religious labels missed by E2 | 4 (all) |
| D. Control: gender, label and E2 agree | 15 of 99 |
| E. Control: no label and E2 finds nothing | 20 of 662 |

The controls are there so that the annotators cannot guess that every pair is disputed. The definitions in the sheet follow the base paper and not our prompt, so that the audit does not favour our judge. The base paper gives no definition for sociocultural; the sheet uses its description of place entities.

**Must be said openly**
- The audit is done after the results were seen. Labels and scores are not changed.
- If the student is one of the two annotators, this must be stated.
- The annotators compare with the reference and may not read the source language.
- The audit covers E2's disputed pairs, so it cannot give the noise rate of the whole dataset.

**Response (draft, blanks open).** We agree. The pairs come from three purposive strata, so our rates are not population rates, and we now state this and report the results per stratum. The base paper describes two independent annotators and an adjudicator, but reports no agreement value. We carried out a blind audit of 92 test pairs by two annotators who saw neither the released labels nor any system output. Their agreement was [__] (Cohen's kappa [__]). Of the 33 gender flags of E2 outside the heuristic flags, both annotators judged [__] to be a gender change. Of the 20 missed sociocultural and 4 missed religious labels that were audited, both annotators found no such bias in [__] and [__]. The released labels and all scores are unchanged, and we describe false alarms as disagreements with the released labels.

**The student has no annotators (2 January 2027). Two honest versions are possible:**

*Version 1, the student audits alone* (sheet of notebook 12, one annotator). Use the response above with these changes: "one annotator, the first author, who did not see the released labels or the system output while labelling but knows the aims of the study"; no agreement value or kappa; listed as a limitation.

*Version 2, no audit.* **Response (Version 2).** We agree with this concern. The pairs come from three purposive strata, so our rates are not population rates. We now state this and report the results per stratum. The base paper describes two independent annotators and an adjudicator, but reports no agreement value. We had no annotators for a blind audit, so we could not measure the label noise. We therefore changed the wording instead: a false positive is now defined as a disagreement with the released label, not as a proven error of the judge. We state that the 33 gender flags of E2 outside the heuristic flags may be errors of the judge or gaps in the labels, and that our data cannot decide between the two. The comparison of E2 with E1 uses the same labels on both sides. A blind audit is named as a limitation and as the next step.

An AI system must not be presented as a human annotator in either version.

**Paper changes:** strata table; "false alarm" defined as a disagreement with the released label; audit subsection; statement on the missing agreement value.

---

**Before sending:** The responses say "we removed" and "we reworded", "we softened". They become true only when the paper text is changed, so the paper must be updated before the PDF is sent.
