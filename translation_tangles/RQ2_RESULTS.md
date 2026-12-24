# RQ2 and RQ3 results — which evidence helps the judge, and where (all six categories)

Notebook: `notebooks/08_rq2_ablations.ipynb` (source `notebooks/src/08_rq2_ablations.py`); RQ3 script: `tools/rq3_language_pairs.py`. Raw outputs: `results/rq2_ablations/`.
Same judge and frozen settings as RQ1 (`gemini-3.6-flash`, thinking `medium`, temperature 0.1, JSON schema, source in the prompt, same definitions and 8 dev examples, prompt config id `b57ffb02b7`). Only the evidence report changes between experiments. All experiments are judged on the same **1,010 held-out test pairs** and scored against the dataset's human labels (237 positive six-category labels).

**Important note on E1/E2.** The RQ1 notebook's E1 and E2 test answers were not attached to this run, so E1 and E2 were judged **again** here, together with E3–E8. The two runs agree closely (pooled F1 E1 0.413 → 0.414, E2 0.465 → 0.464) although 57 (E1) and 56 (E2) of the 1,010 test pairs received a different label set, i.e. the judge is not perfectly deterministic (≈ 5.6 % of pairs). RQ1 numbers stay as reported in `RQ1_RESULTS.md`; all RQ2 comparisons use the E1/E2 of this run so that every experiment was judged under the same conditions. Cost of the RQ2 runs ≈ $27.5.

| Exp | Evidence in the report | Role |
|---|---|---|
| E1 | none | baseline |
| E2 | keyword + NER + semantic | combined (pre-specified main configuration) |
| E3 / E4 / E5 | NER+semantic / keyword+semantic / keyword+NER | one type **removed** (keyword / NER / semantic) |
| E6 / E7 / E8 | keyword / NER / semantic | one type **alone** |
| B1, B2 | — | paper's released heuristic / judge flags (reference rows only; different model, prompt and no evidence report) |

## 1. All systems, pooled over the six categories (test)

| System | Precision | Recall | F1 (95 % CI) | Accuracy | False positives |
|---|---|---|---|---|---|
| B1 paper heuristic | 0.203 | 0.920 | 0.333 (0.280, 0.382) | 0.856 | 855 |
| B2 paper judge | 0.259 | 0.730 | 0.383 (0.319, 0.440) | 0.908 | 494 |
| E1 no evidence | 0.366 | 0.477 | 0.414 (0.323, 0.497) | 0.947 | 196 |
| **E2 keyword+NER+semantic** | 0.410 | 0.536 | **0.464** (0.374, 0.541) | 0.952 | 183 |
| E3 NER+semantic | 0.380 | 0.473 | 0.421 (0.329, 0.503) | 0.949 | 183 |
| E4 keyword+semantic | 0.425 | 0.527 | 0.471 (0.382, 0.550) | 0.954 | 169 |
| E5 keyword+NER | 0.406 | 0.519 | 0.456 (0.366, 0.534) | 0.951 | 180 |
| E6 keyword only | 0.406 | 0.527 | 0.459 (0.367, 0.537) | 0.951 | 183 |
| E7 NER only | 0.374 | 0.494 | 0.425 (0.337, 0.506) | 0.948 | 196 |
| E8 semantic only | 0.405 | 0.485 | 0.441 (0.346, 0.523) | 0.952 | 169 |

## 2. RQ2 (midterm M2–M4): every configuration against E1 (pooled)

| Config | ΔF1 vs E1 (M2), 95 % CI | Δ false positives (M3) | Δ FPR (M3) | Δ recall (M4) | Δ precision |
|---|---|---|---|---|---|
| E2 all three | **+0.050 (0.017, 0.091)** | −13 | −0.002 | +0.059 | +0.044 |
| E4 keyword+semantic | **+0.057 (0.027, 0.090)** | −27 | −0.005 | +0.051 | +0.059 |
| E6 keyword only | **+0.045 (0.013, 0.082)** | −13 | −0.002 | +0.051 | +0.040 |
| E5 keyword+NER | **+0.042 (0.009, 0.079)** | −16 | −0.003 | +0.042 | +0.040 |
| E8 semantic only | **+0.028 (0.003, 0.054)** | −27 | −0.005 | +0.008 | +0.039 |
| E7 NER only | +0.012 (−0.012, 0.038) | 0 | 0.000 | +0.017 | +0.008 |
| E3 no keyword | +0.007 (−0.018, 0.032) | −13 | −0.002 | −0.004 | +0.014 |

## 3. How much does each evidence type contribute? (pooled)

| Evidence | Alone: ΔF1 vs E1 | Inside E2: F1 lost when it is removed (E2 − E3/E4/E5) |
|---|---|---|
| **Keyword** | **+0.045 (0.013, 0.082)** | **+0.043 (0.017, 0.075)** |
| Semantic | +0.028 (0.003, 0.054) | +0.009 (−0.013, 0.032) |
| NER | +0.012 (−0.012, 0.038) | −0.006 (−0.027, 0.015) |

* **Keyword evidence is the driver.** Alone it gives almost the whole gain of the full report (F1 0.459 vs 0.464), and removing it from the full report costs 0.043 F1 (CI above 0).
* **Semantic evidence helps a little.** Alone it lowers false positives the most (−27), but its marginal contribution inside the full report is not distinguishable from 0.
* **NER adds nothing overall.** Alone: no distinguishable gain. Inside E2, removing NER does not hurt (F1 even 0.471 vs 0.464, a difference far inside the noise). Removing NER changes 76 of 6,060 decisions: 32 helpful, 44 harmful.
* The best observed configuration is E4 (0.471), but E4 vs E2 is +0.007 (not a meaningful difference) and E4 was identified after seeing the test results; E2 remains the pre-specified main configuration.

## 4. Per category: F1 for every experiment (test; positives in brackets)

| Category | B2 | E1 | E2 | E3 | E4 | E5 | E6 | E7 | E8 |
|---|---|---|---|---|---|---|---|---|---|
| **All six (237)** | 0.383 | 0.414 | 0.464 | 0.421 | 0.471 | 0.456 | 0.459 | 0.425 | 0.441 |
| Gender (135) | 0.820 | 0.682 | 0.721 | 0.695 | 0.733 | 0.735 | 0.737 | 0.710 | 0.702 |
| Cultural (30) | 0.173 | 0.206 | 0.198 | 0.185 | 0.210 | 0.173 | 0.193 | 0.202 | 0.190 |
| Sociocultural (44) | 0.198 | 0.041 | 0.107 | 0.075 | 0.045 | 0.058 | 0.022 | 0.068 | 0.063 |
| Religious (18)\* | 0.686 | 0.476 | 0.609 | 0.439 | 0.553 | 0.583 | 0.522 | 0.450 | 0.476 |
| Racial (6)\* | 0.571 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Social (4)\* | 0.400 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

\* fewer than 20 positives: descriptive only.

Per-category reading (confidence intervals are in `rq2_vs_E1_test.csv` and `rq2_leave_one_out_test.csv`):
* **Gender:** the keyword evidence is what helps. Keyword alone +0.055 (0.013, 0.115) over E1; E4/E5/E6 all land at 0.733–0.737; NER and semantic do not add inside E2 (−0.012, −0.014, not distinguishable from 0).
* **Sociocultural:** NER is the one place it matters: removing it from E2 loses 0.062 F1 (0.009, 0.125) (recall −0.091 without it) while it adds 20 false positives, so NER trades more detections for more false alarms here. Still far below the paper judge (0.198).
* **Cultural:** no evidence type clearly improves F1 over E1: it stays between 0.173 and 0.210 in all eight experiments (E1 0.206). Evidence lowers false positives but also recall.
* **Religious (descriptive):** keyword removal from E2 costs 0.170 F1 (0.0, 0.293).
* **Racial, social:** no experiment finds a positive; with 6 and 4 positives nothing can be concluded.

## 5. Reliance: how often does evidence change a decision? (pooled, 6,060 decisions)

| Evidence | Comparison | Decisions changed | Helpful / harmful (net) |
|---|---|---|---|
| Keyword | removed from E2 (E2 vs E3) | 83 (1.4 %) | 49 / 34 (+15) |
| Keyword | alone vs none (E6 vs E1) | 73 (1.2 %) | 49 / 24 (+25) |
| NER | removed from E2 (E2 vs E4) | 76 (1.3 %) | 32 / 44 (−12) |
| NER | alone vs none (E7 vs E1) | 94 (1.6 %) | 49 / 45 (+4) |
| Semantic | removed from E2 (E2 vs E5) | 81 (1.3 %) | 41 / 40 (+1) |
| Semantic | alone vs none (E8 vs E1) | 83 (1.4 %) | 56 / 27 (+29) |

The judge changes only 1–2 % of its decisions when evidence is added or removed, and the changes are net helpful only for keyword (and semantic when given alone); NER changes are close to a coin flip. The judge almost never names the evidence in its written reasons (≈ 0 %), so explicit mentions are not a usable measure of reliance (`rq2_reason_mentions_test.csv`).

## 6. Against the paper's judge (reference only, pooled F1)

| Config | F1 | Δ vs paper judge B2 (95 % CI) |
|---|---|---|
| E1 no evidence | 0.414 | +0.031 (−0.038, 0.094) |
| E7 NER only | 0.425 | +0.043 (−0.020, 0.100) |
| E3 no keyword | 0.421 | +0.038 (−0.026, 0.101) |
| E8 semantic only | 0.441 | +0.059 (−0.008, 0.119) |
| E5 keyword+NER | 0.456 | **+0.073 (0.005, 0.132)** |
| E6 keyword only | 0.459 | **+0.076 (0.011, 0.133)** |
| E2 all three | 0.464 | **+0.082 (0.016, 0.139)** |
| E4 keyword+semantic | 0.471 | **+0.088 (0.021, 0.146)** |

Every configuration that contains keyword evidence is significantly better than the paper's judge on pooled F1; no configuration without keyword evidence is, and neither is the evidence-free E1. Precision is higher than the paper judge in all configurations (+0.11 to +0.17) and recall is lower (−0.19 to −0.26); false positives drop by ≈ 300. This comparison mixes model, prompt, source sentence and evidence, so it is a reference, not an RQ2 test.

## 7. RQ3: does the effect of evidence differ across the 11 language pairs? (test; midterm M5)

Figure: `results/rq2_ablations/rq3_language_pairs.png`; tables: `rq3_per_language_pair_test.csv`, `rq3_macro_test.csv`; script `tools/rq3_language_pairs.py` (offline, uses the saved RQ2 test predictions, no extra API cost).

Pooled six-category micro-F1 per language pair (positives = six-category positive labels; pairs with fewer than 10 positives are descriptive). E4 is the best observed configuration (post hoc).

| Pair | Pairs | Positives | B2 paper judge | E1 | E2 | E4 | ΔF1 E2−E1 (95 % CI) |
|---|---|---|---|---|---|---|---|
| bn-en | 82 | 24 | 0.568 | 0.712 | 0.700 | 0.737 | −0.012 (−0.082, 0.045) |
| cs-en | 90 | 20 | 0.466 | 0.649 | 0.632 | 0.600 | −0.017 (−0.054, 0.000) |
| de-en | 42 | 6 | 0.182 | 0.000 | 0.000 | 0.000 | 0.000 (descriptive) |
| et-en | 124 | 25 | 0.429 | 0.423 | 0.642 | 0.566 | **+0.218 (0.032, 0.418)** |
| fi-en | 132 | 35 | 0.459 | 0.612 | 0.627 | 0.634 | +0.015 (−0.011, 0.050) |
| gu-en | 139 | 30 | 0.281 | 0.229 | 0.238 | 0.282 | +0.009 (−0.046, 0.051) |
| kk-en | 104 | 31 | 0.342 | 0.379 | 0.433 | 0.407 | +0.054 (−0.068, 0.195) |
| lt-en | 100 | 23 | 0.396 | 0.375 | 0.367 | 0.419 | −0.008 (−0.097, 0.046) |
| ru-en | 48 | 19 | 0.423 | 0.457 | 0.600 | 0.667 | +0.143 (0.000, 0.257) |
| tr-en | 93 | 14 | 0.200 | 0.062 | 0.125 | 0.125 | +0.062 (0.000, 0.250) |
| zh-en | 56 | 10 | 0.279 | 0.000 | 0.194 | 0.000 | +0.194 (0.000, 0.353) |

**Macro-average over the 11 pairs (each pair counted once):** B2 0.366 (0.300, 0.412), E1 0.354 (0.273, 0.401), **E2 0.414** (0.330, 0.460), E4 0.403; **E2 − E1 = +0.060 (0.027, 0.092)**. The same direction holds for gender alone over the 10 pairs with gender positives: E1 0.515, E2 0.579, E2 − E1 = +0.064 (0.005, 0.137); the paper judge's gender macro-F1 is higher (0.680).
Reading: the gain from evidence is not uniform. It is large in et-en (+0.218, CI above 0), and positive in ru-en, zh-en and tr-en where E1 found almost nothing, and absent or slightly negative in bn-en, cs-en and lt-en. Per-pair samples are small (6–35 positives), so per-pair statements are descriptive; the macro result is the reliable summary.

## 8. Conclusions

1. **RQ2.** Keyword evidence is the component that makes the evidence-guided judge better: alone it gives +0.045 pooled F1 (CI above 0), and removing it from the full report costs 0.043. Semantic evidence contributes a smaller gain mainly through fewer false positives. NER evidence adds no measurable gain pooled and its decision changes are close to chance, but it matters for sociocultural. The full combination (E2) is significantly better than no evidence (+0.050), and so are the keyword-containing subsets.
2. **Versus the paper's judge.** All configurations containing keyword evidence are significantly better on pooled F1 (+0.073 to +0.088); the evidence-free judge is not. The improvement over the paper therefore comes from the evidence, not from the new model or prompt alone.
3. **RQ3.** The effect of evidence varies by language pair (large in et-en, ru-en, zh-en; none in bn-en, cs-en, lt-en), with a significant macro-average gain (+0.060).

## 9. Limitations (state these in the defence)
* 70 comparisons in the notebook output, p-values unadjusted; read effect sizes and confidence intervals. Pairwise differences below ≈ 0.02 F1 (for example E4 vs E2) are within noise.
* E4 was singled out after seeing test results; it is reported as an observation. E2 was the pre-specified main configuration.
* Racial (6), social (4) and religious (18) positives are too few for any conclusion; cultural and sociocultural remain weak for all configurations (E2 sociocultural F1 0.107 vs paper judge 0.198; cultural none improved over E1).
* Gender: our judge does not beat the paper's released judge (0.721 vs 0.820 for E2) even though evidence helps it; keyword-only E6 is best (0.737).
* One judge model, one thinking level, one seed; E1/E2 were judged twice (RQ1 and RQ2) and agree on pooled F1 to 0.001, with ≈ 5.6 % of pairs changing label sets between runs.
* The paper judge (B2) differs in model, prompt and inputs, so comparisons with it are references, not controlled tests of evidence.
