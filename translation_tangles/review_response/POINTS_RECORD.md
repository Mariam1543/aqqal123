# Record of the review points (source for the final PDF to the supervisor)

The final PDF is made from this file when every point is finished. Nothing is sent before that.

| Point | Analysis | Paper text | Still needed |
|---|---|---|---|
| T1 Second judge | not run | not started | Kaggle: notebook 11, pilot first, then full |
| T2 Comparison with B2 | **done** | to be changed | - |
| T3 No-effect claims | **done** | to be changed | - |
| T4 Holm, macro-F1 | quick check only | not started | final calculation |
| T5 NER model, sociocultural list | not started | not started | decision on the NER test |
| T6 Label audit | not started | not started | two people |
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

The responses say "we removed" and "we reworded". They become true only when the paper text is changed, so the paper must be updated before the PDF is sent.
