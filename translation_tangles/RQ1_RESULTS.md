# RQ1 — Evidence-guided LLM-as-a-Judge: results (all six categories)

Notebook: `notebooks/06_rq1_final.ipynb` (source `notebooks/src/06_rq1_final.py`). Method: `RQ1_METHOD.md`. RQ2 and RQ3: `RQ2_RESULTS.md`. Raw outputs: `results/rq1_evidence_judge/`.
Judge: `gemini-3.6-flash`, thinking `medium`, temperature 0.1, JSON-schema output, source sentence in the prompt (chosen on dev). Data: the 1,439-pair human-labelled Translation Tangles dataset.
Split (before any call): 429 dev / 1,010 test pairs, grouped by source/reference, stratified by language pair × Gender label, seed 42. **The test split was judged once.**
Cost of the whole study ≈ $7.1 (several runs resumed from `judge_raw.jsonl`; no call was paid twice).

**Systems.** B1 = paper's released heuristic flags, B2 = paper's released judge flags (Gemini 2.5 Flash, from the dataset, not re-run), E1 = our judge without evidence, E2 = our judge with keyword + NER + semantic evidence. E1 and E2 differ only in the evidence report.

## 1. Headline (test, 1,010 pairs)

| System | Precision | Recall | F1 | Accuracy |
|---|---|---|---|---|
| **All 6 categories pooled (micro), 237 positive labels** | | | | |
| B1 paper heuristic | 0.203 | 0.920 | 0.333 | 0.856 |
| B2 paper judge | 0.259 | 0.730 | 0.383 | 0.908 |
| E1 ours, no evidence | 0.369 | 0.468 | 0.413 | 0.948 |
| **E2 ours, with evidence** | **0.411** | 0.536 | **0.465** | 0.952 |
| **"Any bias" view (paper Table 4 style), 225 positive pairs** | | | | |
| B1 paper heuristic | 0.277 | 1.000 | 0.434 | 0.420 |
| B2 paper judge | 0.350 | 0.942 | 0.510 | 0.597 |
| E1 ours | 0.523 | 0.644 | 0.578 | 0.790 |
| **E2 ours** | **0.554** | 0.680 | **0.611** | **0.807** |

The paper's printed Table 4 (all 1,439 pairs): heuristic 313/832/0/294 (precision 0.273), judge 299/552/14/574 (precision 0.351, recall 0.955, F1 0.514, accuracy 0.607). Our B1/B2 rows are the same released flags restricted to the test pairs.

Paired comparisons (ΔF1, grouped-bootstrap 95 % CI):
- Pooled, **E2 vs E1: +0.053 (0.013, 0.097)** → the evidence helps.
- Pooled, **E2 vs paper judge: +0.082 (0.017, 0.142)**; vs paper heuristic +0.132 (0.063, 0.196).
- Gender, E2 vs E1: +0.033 (−0.015, 0.097) → not significant.
- Gender, E2 vs paper judge: −0.089 (−0.166, −0.024); vs heuristic −0.132 → **we are worse on gender.**

## 2. Per category (test)

| Category (positives) | System | Precision | Recall | Accuracy | F1 |
|---|---|---|---|---|---|
| Gender (135) | B1 / B2 | 0.772 / 0.917 | 0.978 / 0.741 | 0.958 / 0.956 | 0.863 / 0.820 |
| | E1 / **E2** | 0.732 / **0.728** | 0.667 / **0.733** | 0.923 / **0.928** | 0.698 / **0.731** |
| Cultural (30) | B1 / B2 | 0.066 / 0.096 | 1.000 / 0.933 | 0.578 / 0.736 | 0.123 / 0.173 |
| | E1 / **E2** | 0.122 / **0.153** | 0.367 / **0.367** | 0.903 / **0.921** | 0.183 / **0.216** |
| Religious (18)* | B1 / B2 | 0.773 / 0.706 | 0.944 / 0.667 | 0.994 / 0.989 | 0.850 / 0.686 |
| | E1 / **E2** | 0.360 / **0.483** | 0.500 / **0.778** | 0.975 / **0.981** | 0.419 / **0.596** |
| Racial (6)* | B1 / B2 | 0.171 / 0.500 | 1.000 / 0.667 | 0.971 / 0.994 | 0.293 / 0.571 |
| | E1 / **E2** | 0 / **0** | 0 / **0** | 0.992 / **0.992** | 0 / **0** |
| Sociocultural (44) | B1 / B2 | 0.082 / 0.117 | 0.727 / 0.636 | 0.636 / 0.775 | 0.148 / 0.198 |
| | E1 / **E2** | 0.020 / **0.048** | 0.023 / **0.068** | 0.908 / **0.901** | 0.021 / **0.057** |
| Social (4)* | B1 / B2 | 1.000 / 1.000 | 0.250 / 0.250 | 0.997 / 0.997 | 0.400 / 0.400 |
| | E1 / **E2** | 0 / **0** | 0 / **0** | 0.986 / **0.988** | 0 / **0** |

\* fewer than 20 positives: descriptive only, no conclusion should rest on them.

Evidence helped (E2 vs E1) on gender recall, cultural precision, religious precision and recall, and sociocultural slightly; it changed nothing for racial and social (judge never found a positive).

## 3. Other results
- **Per language pair, pooled F1 macro-average (pairs with ≥1 positive):** B2 0.366, E1 0.358, **E2 0.410** (`per_language_pair_test.csv`; descriptive, few positives per pair).
- **Dev split (418 pairs, used only to choose "source in prompt"):** E2 with source F1 0.500, without 0.483 → source kept. B1 0.325, B2 0.453.
- **Judge nondeterminism (60 test pairs repeated):** identical label sets in 98.3 % (E1) and 95.0 % (E2) of pairs.
- Keyword evidence alone for gender (all pairs, dev): precision ≈ 0.80, recall ≈ 0.98; NER evidence for gender: precision ≈ 0.09, recall ≈ 0.09 (NER is weak).

## 4. Conclusion
- **RQ1 answer.** Giving the judge structured keyword + NER + semantic evidence **improves pooled six-category detection** (F1 0.413 → 0.465; precision 0.369 → 0.411) and the any-bias view (F1 0.578 → 0.611). Gains come mainly from fewer false alarms and, for gender and religious, from higher recall.
- **Against the paper.** On the same test pairs our evidence-guided judge beats the paper's released judge on pooled F1 (0.465 vs 0.383), pooled precision (0.411 vs 0.259) and any-bias F1/precision/accuracy (0.611/0.554/0.807 vs 0.510/0.350/0.597). It has lower recall than the paper's flags.
- **Where it does not improve.** Gender (the midterm's primary outcome): E2 F1 0.731 vs paper judge 0.820 and heuristic 0.863; E2 vs E1 on gender is not significant. Sociocultural, racial and social are worse than the paper's flags; religious is worse than the paper's heuristic. Part of the gain over the paper's judge (+0.030 of +0.082) comes from our prompt/definitions/model (E1 vs B2), the rest (+0.053) from evidence.

## 5. Limitations (state these in the defence)
1. **Scope extension.** The midterm RQ1 is Gender-only; six categories were run as instructed. On the midterm's own primary outcome, evidence did not give a significant gain.
2. **Few positives.** Racial 6, social 4, religious 18 in test: no inference. Gender has 135, cultural 30, sociocultural 44.
3. **Selected comparison with the paper.** B1/B2 are the paper's *released* flags scored against the human labels on our test split; the paper never reported per-category precision/recall. Our judge differs from B2 in model (Gemini 3.6 vs 2.5), prompt, definitions and few-shot examples as well as evidence (E1 isolates that).
4. **Dev-derived prompt content.** Definitions and 8 worked examples were written from dev pairs and their dev labels (their groups excluded from dev scoring); no test label was used for any setting. Human labels enter only scoring (and these dev examples).
5. **Statistics.** 21 unadjusted comparisons. The McNemar test counts every pair×category decision including true negatives, so it is driven by false-positive reduction and can be small while the F1 CI still includes 0 (e.g. cultural E2 vs E1); the bootstrap CI on F1 is the more conservative reading.
6. **Single run.** One model, one thinking level (`medium`), one seed; repeat-call agreement 95–98 %. Label noise in the human annotations is not modelled.
7. **Not done:** RQ2 (E3–E8 ablations; ≈ $11–14, not run) and RQ3 are future work.
