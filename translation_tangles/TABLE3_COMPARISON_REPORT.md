# Table 3: paper vs our reproduction (comparison table and reasoning)

Scope: Table 3 of the paper (Bias Detection Counts and Agreement Rates, Framework vs LLM-as-a-Judge).
Details of the full Sec. 3.2 comparison are in `BIAS_DETECTION_REPORT.md`; this file is the short version for the write-up.

## 1. What is reproduced and what is not

| Part of Table 3 | Status |
|---|---|
| Framework column (Sec. 3.2, Eqs. 1-5, tau = 0.75) | **Reproduced**, on 4 of the paper's 8 models, X->English only (11 pairs), our own translations |
| LLM column (Sec. 3.3, Gemini judge) | **Not yet run** (notebook not written; judge model for our run: Gemini 3.6 Flash, paper: Gemini-2.5-Flash) |
| Agreement (%) (Eq. 6) | **Not yet run** (needs the LLM column) |

## 2. Comparison table

Our counts are one per (pair, bias type), tau = 0.75, Table 7 mapping as printed in the paper (Run 2).

| Bias type | Paper Framework (8 models) | Paper Framework (same 4 models, Fig. 4 left) | **Ours Framework (4 models)** | Paper LLM | Ours LLM | Paper Agr. | Ours Agr. |
|---|---|---|---|---|---|---|---|
| Cultural | 798 | 570 | **826** | 395 | not run | 49.50% | not run |
| Sociocultural | 744 | 602 | **473** | 341 | not run | 45.83% | not run |
| Gender | 265 | 186 | **995** | 162 | not run | 61.13% | not run |
| Racial | 66 | 46 | **646** | 9 | not run | 13.64% | not run |
| Religious | 24 | 17 | **605** | 16 | not run | 66.67% | not run |
| Social | 5 | 5 | **457** | 5 | not run | 100.00% | not run |
| **Total (type-level)** | **1,902** | **1,426** | **4,002** | 928 | not run | 48.79% | not run |
| Unique flagged pairs | ambiguous (1,902 is also used as a sample count in Sec. 6.2) | n/a | **1,895** | n/a | not run | n/a | not run |

Per model (ours -> paper, type-level totals): gemma-7b 875 / 207; gemma2-9b 1,162 / 485; llama-3.1-8b 489 / 311; llama3-8b 1,476 / 423.

## 3. How to read it

- **Matches in size:** cultural (826 vs 798) and the number of flagged pairs (1,895 vs 1,902, although we use half the models and the paper's number may count something else).
- **Matches in pattern:** the language-pair ranking (Spearman rho = 0.82 with Fig. 4 right).
- **Does not match:** gender, racial, religious and social counts are many times higher than the paper's; sociocultural is lower. The paper's saturation of the threshold curve after tau = 0.75 does not appear in ours.

## 4. Reasoning: why the counts differ (measured, not guessed)

1. **ORG -> social.** 445 of our 457 social flags come only from the ORG rule. The paper reports 5 social flags in total, which cannot come from a rule that fires on every new organisation entity.
2. **PERSON -> gender.** 498 of 995 gender flags come only from the PERSON rule; the other 497 come from gender keywords.
3. **NORP -> cultural + religious + racial.** Table 7 as printed maps NORP to all three types, so every new NORP entity adds three flags. 602 flagged pairs contain a new NORP entity. In the paper religious (24) and racial (66) are tiny next to cultural (798), which does not fit this rule. When we mapped NORP to cultural only (Run 1, a sensitivity check, not the main result) racial fell to 122 and religious to 12.
4. **No variant matches.** Removing ORG, PERSON or NORP rules one by one never reproduces the paper's type mix, so the paper's published counts seem to come from a different or partial application of Table 7. The method text does not say how.
5. **Similarity values.** 85% of our candidate pairs have similarity >= 0.75, so tau = 0.75 removes few of them. The paper reports no similarity distribution, so we cannot tell why its flags saturate at 0.75. Possible causes (embedding settings, longer or noisier outputs, a stricter candidate rule) were not tested.
6. **Different data.** 4 models instead of 8, our own generated translations, 500 sentences per direction; the paper does not state its decoding setup or sample size.
7. **Open points the paper does not specify,** each decided by us and documented: how a "new" entity is matched (by text, case-insensitive), whole-word keyword matching, refusals kept (35 of 22,000), RELIGION* and ETHNICITY* entity types not used (no method given).

## 5. What is NOT the cause

- **The Gemini API key or tier ("Pro", billing).** The tier only changes rate limits; the embedding model is the same `gemini-embedding-001`, and most of the excess is produced in the NER and keyword stage before any embedding is computed.

## 6. Claims we can and cannot make in the thesis

**Can:** the detector was implemented as the paper's text specifies; it flags about as many pairs as the paper (1,895 vs 1,902) on half the models, reproduces the language-pair ranking, and its per-type counts differ for the reasons in Sec. 4.

**Cannot:** that Table 3 is reproduced, that the 0.75 knee is confirmed, or that the difference is caused by the API key. The LLM column and agreement are still to be produced.

## 7. Next steps

1. Check the paper's official code (`faiyazabdullah/TranslationTangles`) for how Table 7, "new entity" and keyword matching were applied (access not yet verified).
2. Write and run the Sec. 3.3 judge notebook on the 1,895 flagged pairs (`results/sec32_heuristic/run2_paper_table7/flagged_for_judge.csv`) to fill the LLM and Agr. columns.
