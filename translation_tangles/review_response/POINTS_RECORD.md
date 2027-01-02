# Record of the review points (source for the final PDF to the supervisor)

The final PDF is made from this file when every point is finished. Nothing is sent before that.

| Point | Analysis | Paper text | Still needed |
|---|---|---|---|
| T1 Second judge | not run | not started | Kaggle: notebook 11, pilot first, then full |
| T2 Comparison with B2 | **done** | to be changed | - |
| T3 No-effect claims | **done** | to be changed | - |
| T4 Holm, macro-F1 | **done** | to be changed | - |
| T5 NER model, sociocultural list | **done** (separation, the second option of the reviewer) | to be changed | optional: stronger NER test |
| T6 Label audit | **done** without an audit (no annotators); strata results and wording | to be changed | - |
| T7 Table inconsistencies | **done** | to be changed | - |
| T8 Cost, tokens, latency | **done** (latency is an estimate) | to be changed | - |
| S1 Scope | **done** (claims narrowed, the second option of the reviewer) | to be changed | target venue (supervisor) |
| S2 Conclusion, threats, data availability | - | not started | dataset licence |
| S3 Thesis artefacts | - | not started | - |
| S4 Simple baselines | **done** (notebook 13 run by the student) | to be changed; **affects the main message** | discuss with the supervisor |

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

**Inter-annotator agreement of the base paper.** Checked in the published version (Findings of ACL 2026) and in the arXiv version: two independent annotators, blind to the system output, and a third as adjudicator. **No kappa or other agreement value is reported.**

**Sampling strata, test part, RQ1 run (computed from the saved predictions).**

| Stratum | Pairs | Human labels | F1 E1 | F1 E2 |
|---|---|---|---|---|
| Heuristic and base judge both flag | 606 | 224 | 0.437 | 0.487 |
| Only the heuristic flags | 205 | 13 | 0.111 | 0.222 |
| Neither flags | 199 | 0 | no positives; 17 false positives | no positives; 15 false positives |

Evidence helps in the same direction in each stratum, but the last two have almost no positives.

**Decision (2 January 2027): no audit.** The student has no annotators. The audit that the reviewer asks for is **not** done, and the response says so. Sheets and scoring (notebook 12, `tools/score_audit.py`) stay in the repository in case annotators are found later.

**Must be said openly**
- This meets the request only in part: the label noise is not measured.
- The comparison of E2 with E1 uses the same labels on both sides, but noise in the labels can still affect it.
- No AI labels are presented as human labels.

**Response (final).** We agree with this concern. The pairs come from three purposive strata, so our rates are not population rates. We now state this and report the results per stratum. The base paper describes two independent annotators and an adjudicator, but reports no agreement value. We had no annotators for a blind audit, so we could not measure the label noise. We therefore changed the wording instead: a false positive is now defined as a disagreement with the released label, not as a proven error of the judge. We state that the 33 gender flags of E2 outside the heuristic flags may be errors of the judge or gaps in the labels, and that our data cannot decide between the two. The comparison of E2 with E1 uses the same labels on both sides. A blind audit is named as a limitation and as the next step.

**Paper changes:** strata table; "false positive" and "false alarm" defined as a disagreement with the released label; the 33 gender flags described as undecided; missing agreement value and missing audit in the limitations.

---

## T7. Numbers differ between the RQ1 and the RQ2 run; table errors

**What was checked.**
- The numbers are real: E1 and E2 were judged twice on all 1,010 test pairs (RQ1 run, RQ2 run). "At most 0.001" is correct for pooled F1 only.
- Every value of Tables VII to XII in the .tex was compared with the saved result files: no wrong number found.
- B1 row: P .203 and R .920 in every table, in the .tex and in the compiled PDF. No swap in our files.
- Cosine scale: "from -1 to 1" in the .tex and in the compiled PDF. Not missing in our files.
- We do not have the exact PDF the reviewer read (v3), so we can only speak for our files. The reviewer also writes "in extracted text".
- A real weakness found here: Table XII puts "gain over E1" and "loss when removed from E2" in one column, so E4 shows -0.006 although its F1 is higher than that of E2.

**Both runs** (script `tools/two_runs.py`, table `results/rq2_ablations/two_runs_e1_e2.csv`)

| F1 | E1 run 1 / run 2 | E1 mean (SD) | E2 run 1 / run 2 | E2 mean (SD) | Mean gain E2 - E1 (95% CI) |
|---|---|---|---|---|---|
| Pooled | 0.413 / 0.414 | 0.413 (0.001) | 0.465 / 0.464 | 0.465 (0.001) | +0.051 (0.018 to 0.091) |
| Gender | 0.698 / 0.682 | 0.690 (0.011) | 0.731 / 0.721 | 0.726 (0.007) | +0.036 (-0.004 to 0.099) |
| Cultural | 0.183 / 0.206 | 0.195 (0.016) | 0.216 / 0.198 | 0.207 (0.012) | +0.012 (-0.031 to 0.047) |
| Religious | 0.419 / 0.476 | 0.447 (0.041) | 0.596 / 0.609 | 0.602 (0.009) | +0.155 (-0.007 to 0.263) |
| Sociocultural | 0.021 / 0.041 | 0.031 (0.014) | 0.057 / 0.107 | 0.082 (0.036) | +0.051 (0.012 to 0.097) |
| Racial, social | 0 / 0 | 0 | 0 / 0 | 0 | 0 |
| Macro, six | 0.220 / 0.234 | 0.227 (0.010) | 0.266 / 0.273 | 0.269 (0.004) | +0.042 (0.012 to 0.064) |

The sociocultural jump is 3 against 6 correct cases out of 44. Between the runs 57 (E1) and 56 (E2) pairs change their label set; 64 and 63 of 6,060 decisions change (1.1% and 1.0%).

**Decision: the RQ2 run is the canonical run**, because it is the only one that contains all eight experiments. The RQ1 run is shown next to it in one table.

**Must be said openly**
- The reviewer's concern of T1 is supported: call-to-call variation (about 1.0 to 1.1% of decisions) is close to the effect of adding or removing one evidence type (1.2 to 1.6%).
- The canonical run has the smaller p-value (E2 against E1: 0.012, against 0.021 in the RQ1 run). Both are reported, so that the choice does not look like selection.
- The cultural gain of the RQ1 run (+0.032) turns into -0.008 in the RQ2 run.

**Numbers of T2 in the canonical run** (flagged-only regime; `results/flagged_regime/flagged_regime_rq2_run.csv`): B2 0.383, B2' 0.364, E1 0.428, E2 0.478. Steps: -0.019 (-0.063 to 0.023), +0.064 (0.005 to 0.114), +0.050 (0.016 to 0.091; p = 0.018). Gender: E2 0.746 against B2 0.820, -0.074 (-0.144 to -0.015), now clearly lower. **Numbers of T6 in the canonical run:** both flag: E1 0.438, E2 0.487; only the heuristic flags: 0.118, 0.222; neither flags: 18 and 16 false positives. Gender false positives of E2: 37, of which 33 outside the heuristic flags (the same as in the RQ1 run). **The responses of T2 and T6 must use the numbers of the canonical run in the final PDF.**

**Response.** The reviewer is right that E1 and E2 came from two separate full runs and that this was not visible enough. The statement "at most 0.001" holds for pooled F1 only, and we corrected it. Per category the runs differ more, most for small categories: sociocultural F1 of E2 is 0.057 and 0.107, which is 3 and 6 correct cases out of 44. All tables now use one canonical run, the one that contains all eight experiments, and a new table shows both runs with mean and standard deviation. The mean gain of E2 over E1 is 0.051 in pooled F1 (95% CI 0.018 to 0.091); the exact McNemar p-values are 0.012 in the canonical run and 0.021 in the other. We compared every value of the result tables with the saved result files and found no wrong value. In our source and compiled PDF the B1 row reads P = .203 and R = .920 and the cosine scale reads "from -1 to 1"; the swap and the missing sign probably come from text extraction. We also removed a column in the ablation table that mixed two kinds of differences.

**Paper changes:** canonical run in all tables and text, also in the abstract; new two-run table; correct the "at most 0.001" sentence; separate the two kinds of differences in the ablation table (together with S3).

---

## T8. Cost, tokens and latency

**What was done.** Computed from the saved answer files (script `tools/cost_table.py`, table `results/cost_tokens_latency.csv`). Canonical run, 1,010 test pairs; B2' on the 811 flagged pairs. Gemini 3.6 Flash, medium thinking.

| System | Input tokens per call | Output tokens per call (incl. thinking) | USD per 1,000 calls | Latency per call (estimate) |
|---|---|---|---|---|
| E1 no evidence | 1,609 | 536 | 3.22 | 4.7 s |
| E2 full report | 1,821 | 559 | 3.46 | 4.9 s |
| E4 keyword + semantic | 1,793 | 561 | 3.45 | 5.0 s |
| E6 keyword only | 1,722 | 552 | 3.36 | 5.0 s |
| B2' base prompt, our model | 218 | 705 | 2.81 (2.26 per 1,000 pairs, because 199 of 1,010 pairs are not judged) | 4.5 s |
| B2 released judge | not available | not available | not available | not available |

E2 against E1: +212 input tokens (13%), +23 output tokens (4%), +0.24 USD per 1,000 pairs (7%).

**Must be said openly**
- Prices are the ones set in the notebooks (0.75 USD per million input tokens, 3.75 USD per million output tokens), without cache discount. They must be checked on the provider's page on the day of submission. The invoice was not used.
- Thinking tokens were saved only together with the answer tokens. The visible answer is about 200 characters, so most of the output is thinking.
- Latency was **not** recorded per call. It is estimated from the finish times of the saved answers with eight parallel calls, and it depends on the API load.
- B2 was run by the authors of the base paper. We do not know its tokens or cost; B2' is the nearest measured substitute.
- spaCy takes about 14 milliseconds per pair on one CPU process (measured on eight real pairs from the prompt, not on the whole dataset).
- Spend limit in the notebooks: 12 USD for RQ1 and 25 USD for RQ2 (default values; the student should confirm that they were not changed on Kaggle). Total spend estimated from all saved answers: 39.8 USD. The Thesis 1 report says "about 35 USD" for RQ1 and RQ2 together; the saved files give about 37 USD.

**Response.** We agree and added a cost table. The full evidence report adds 212 input tokens and 23 output tokens per pair, which raises the estimated cost from 3.22 to 3.46 USD per 1,000 pairs (7%) at the list prices used in our notebooks. E4 and E6 cost 3.45 and 3.36 USD. The output counts include the thinking tokens, which were not saved separately. We had not recorded the latency of single calls; from the finish times of the saved answers with eight parallel calls we estimate about 5 seconds per call, with no clear difference between the settings. The evidence is computed on a CPU and takes about 14 milliseconds per pair for the entity step. B2 was run by the authors of the base paper, who report no token counts, so we give the figures of B2' instead (2.81 USD per 1,000 judged pairs). We also state the spending limits that decided the thinking level (12 USD for the RQ1 notebook and 25 USD for the RQ2 notebook) and the total estimated spend (39.8 USD).

**Paper changes:** add the table to V-G; state the limits in V-D; name latency as an estimate.

---

## S1. Narrow scope

The reviewer gives two options: (a) add a second benchmark, **or** (b) narrow the title, abstract and framing. **Option (b) was chosen.**

**Why not a second benchmark now.** mGeNTE and FairTranslate cover gender only. They hold sentences with gendered, neutral or inclusive reference variants, not machine translations that humans labelled as biased or not. To use them, biased and unbiased pairs would have to be built from the variants, which is a different task. They also translate out of English, while our data and our keyword and entity steps work on English output. We know of no other dataset with the same six categories and human labels; this is not proof that none exists.

**New title:** Evidence-Guided LLM-as-a-Judge for Translation-Bias Detection: A Controlled Study on the Translation Tangles Benchmark

**New abstract** (numbers of the canonical run; one sentence on the second judge is added when T1 is finished)

> Machine translation (MT) can produce fluent English that still changes who is described or how they are described. The base framework of Sayeedi et al. flags possible bias in six categories (gender, cultural, sociocultural, racial, religious and social) with keyword lists, named-entity differences and a semantic-similarity filter, and then asks an LLM judge to decide. The judge never sees the evidence behind the flag. We test whether showing that evidence helps. The study covers one benchmark, the 1,439 human-annotated pairs released with the base framework, translated from 11 languages into English. We compare Gemini 3.6 Flash in two conditions: without evidence (E1) and with a text-only report of the keyword, entity and similarity signals (E2). The data are split by source sentence and reference, and the 1,010 held-out test pairs are judged with frozen settings. Over the six categories pooled, evidence raises F1 from 0.414 to 0.464 (95% CI of the gain 0.017 to 0.091, Holm-adjusted p = 0.035), and both precision and recall improve. In the five categories that have a keyword list, keyword evidence makes the clearest contribution, while entity evidence helps mainly for sociocultural cases. The gains are not clear for gender and cultural cases alone, and the judge finds no racial or social case. The released base judge has a lower pooled F1 (0.383), because it raises more false alarms, but it has a higher macro-F1 and remains stronger for gender. Simple baselines on the same signals, without an LLM, reach a higher pooled F1 (0.652 for a keyword rule, 0.638 for logistic regression), but they find no cultural or sociocultural case. Evidence therefore improves an LLM judge on this benchmark, but it does not make that judge the best detector.

**Scope paragraph for the introduction**

> The scope of this study is narrow on purpose. All results come from one benchmark of 1,439 pairs, one translation direction (into English) and a sample that was drawn from the outputs of the base detectors and not at random. Several combinations of language and category hold one or two positive labels or none, so we do not report results per language. Racial, social and religious cases have 6, 4 and 18 test positives and are descriptive only. We therefore speak of this benchmark and not of multilingual bias detection in general.

**Must be said openly**
- This does not widen the evidence. It only makes the claims fit the evidence.
- The target journal is not chosen yet; this is for the student and the supervisor.

**Response.** We agree that our data cannot support a general claim about multilingual bias detection, and we narrowed the paper. The title now names the benchmark and no longer says "multilingual". The abstract and the introduction state that the study covers one benchmark of 1,439 pairs, translation into English only, and a sample that is not random. Religious, racial and social cases (18, 6 and 4 test positives) are described but not used for conclusions. We did not add mGeNTE or FairTranslate: they cover gender only, translate out of English, and contain reference variants and not machine translations labelled for bias, so adapting them to detection would be a separate study. An external check for gender is named as future work.

**Paper changes:** title, abstract, last paragraphs of the introduction, contributions; no general statement about "multilingual" or "translation in many languages" as a result.

---

## S4. Simple baselines and positioning

**Done.** Notebook 13, run by the student on Kaggle, on exactly the same KW, NER and SEM features as in the evidence report (`results/simple_baselines/`; same split as RQ1, checked). Judge answers: canonical run. Logistic regression (LR) trained on the development part only; threshold 0.10 from grouped cross-validation on the development part (pooled F1 there 0.686).

| System | P | R | FP | Micro-F1 (95% CI) | Macro-F1, six | Macro-F1, four |
|---|---|---|---|---|---|---|
| B1 released heuristic | 0.203 | 0.920 | 855 | 0.333 (0.280 to 0.382) | 0.446 | 0.496 |
| B2 released judge | 0.259 | 0.730 | 494 | 0.383 (0.319 to 0.440) | **0.475** | 0.469 |
| **Keyword rule alone** | 0.668 | 0.637 | 75 | **0.652 (0.572 to 0.721)** | 0.413 | 0.411 |
| Keyword or entity rule | 0.186 | 0.696 | 723 | 0.293 (0.237 to 0.349) | 0.189 | 0.251 |
| **LR on KW, NER, SEM** | 0.661 | 0.616 | 75 | **0.638 (0.555 to 0.712)** | 0.384 | 0.367 |
| E1 no evidence | 0.366 | 0.477 | 196 | 0.414 (0.323 to 0.497) | 0.234 | 0.351 |
| E1 gated by keyword | 0.865 | 0.405 | 15 | 0.552 (0.433 to 0.649) | 0.231 | 0.347 |
| E1 gated by keyword or entity | 0.658 | 0.422 | 52 | 0.514 (0.405 to 0.608) | 0.246 | 0.369 |
| E2 evidence in the prompt | 0.410 | 0.536 | 183 | 0.464 (0.374 to 0.541) | 0.273 | 0.409 |
| E2 gated by keyword or entity | 0.661 | 0.485 | 59 | 0.560 (0.460 to 0.647) | 0.286 | 0.429 |

| Difference | Micro-F1 (95% CI) | Macro-F1, six | Macro-F1, four |
|---|---|---|---|
| E2 - LR | **-0.173 (-0.234 to -0.113)** | -0.111 (-0.219 to 0.016) | +0.042 (-0.031 to 0.119) |
| E2 - E1 gated by keyword | -0.087 (-0.141 to -0.024) | +0.041 (-0.013 to 0.076) | +0.062 (-0.019 to 0.114) |
| E2 - E1 gated by keyword or entity | -0.050 (-0.099 to 0.006) | +0.026 (-0.027 to 0.063) | +0.039 (-0.041 to 0.095) |
| E2 gated - E1 gated (keyword or entity) | +0.045 (0.005 to 0.097) | +0.040 (0.007 to 0.064) | +0.059 (0.010 to 0.096) |

| F1 per category | Gender | Cultural | Religious | Racial | Sociocultural | Social |
|---|---|---|---|---|---|---|
| Keyword rule | 0.801 | 0.000 | 0.842 | 0.435 | 0.000 | 0.400 |
| LR | 0.801 | 0.000 | 0.667 | 0.435 | 0.000 | 0.400 |
| E2 | 0.721 | 0.198 | 0.609 | 0.000 | 0.107 | 0.000 |

An earlier version of the gate with the released flags (`tools/gated_baselines.py`) gives the same picture (gated E1 0.520, gated E2 0.573).

**Must be said openly**
- **On this benchmark a keyword rule without any LLM has a much higher pooled F1 than our judge** (0.652 against 0.464), and so has a logistic regression (0.638). This must be in the abstract. The difference between E2 and the keyword rule has no interval yet; for LR it is clear.
- The keyword rule is better in four categories (gender, religious, racial, social). E2 is better only in cultural and sociocultural cases, where the rule finds nothing, and there its F1 is low (0.198 and 0.107).
- RQ1 and RQ2 are not touched: they ask whether evidence changes the same judge, and it does. What falls is any suggestion that the evidence-guided judge is the best detector.
- The keyword lists also helped to select the dataset (the strata were drawn from the flags of the heuristic), so rules built on these lists may look better here than on other data. This is a possible reason and not a proof.
- The gates are post hoc. LR and its threshold were fixed on the development part before its test score was seen.

**Text for Section II (shorter and closer to the method)**

> *Combining signals and judges.* Evidence can be combined with a judge in three ways. The first is outside the judge: Himmi et al. aggregate several detectors of hallucinated translations and improve on the single detectors, without an LLM that reads the signals. The second is to split the judge's task: Wang and Wu let one model write structured error diagnoses and a second model make the repairs, and Ghiasvand Mohammadkhani and Beigy guide a multilingual judge with a checklist. The third is to add information to the judge's input. Li et al. show that this is not safe by default: all the judges they test are biased by auxiliary information, and more so in complex tasks. Our method belongs to the third group. Because rule hits could also be combined with the judge outside the prompt, we compare it with two such baselines, a logistic regression on the same features and a rule gate on the evidence-free judge.

Remove from Section II: the code-generation survey [43] and the subsection on general multilingual benchmarks [37] to [42]; shorten the subsection on characteristics of machine-translated text. Check that the thesis report still has at least 30 references (the limit is for the report, not the paper). Correct the title of [21]: "Curse of Knowledge: When Complex Evaluation Context Benefits yet Biases LLM Judges".

**Response.** We agree, and the result changed what we claim. We removed the code-generation survey and the general multilingual benchmarks from Section II and added a comparison with detector aggregation, two-stage judging, checklist judging and the effect of auxiliary information. We also added baselines that use the same keyword, entity and similarity signals outside the prompt. They are stronger than our judge in pooled F1. A logistic regression trained on the development part reaches 0.638, and the keyword rule alone reaches 0.652, against 0.464 for the judge with evidence (difference to the logistic regression -0.173, 95% CI -0.234 to -0.113). The advantage comes from gender, religious, racial and social cases, where the keyword lists match the labels well. The rule and the regression find no cultural or sociocultural case; there the judge with evidence is better, although its F1 stays low (0.198 and 0.107). In macro-F1 over the four categories with at least 18 positives there is no clear difference to the regression. When the rules are used as a filter after the judge, evidence in the prompt still helps (0.560 against 0.514, difference 0.045, 95% CI 0.005 to 0.097). We therefore no longer present the evidence-guided judge as the best detector on this benchmark. Our claim is limited to the controlled question of the paper: showing the evidence improves the same LLM judge. We also note that the keyword lists were part of the detector from which the benchmark was sampled, which may favour the rules.

**Paper changes:** baselines table in Section VI; abstract, introduction, contributions and conclusion state this result; Section II as above.

---

**Before sending:** The responses say "we removed" and "we reworded", "we softened". They become true only when the paper text is changed, so the paper must be updated before the PDF is sent.
