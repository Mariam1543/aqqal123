# Heuristic-semantic bias detection (Sec. 3.2 / 5.2.1): what the paper did, what we did, how they compare

*Run date: 10 December 2026. Every number below comes from files in `translation_tangles/results/sec32_heuristic/` (our run) or from the paper PDF (cited by section, table or figure). "Approx." marks values read off a plot.*

**Paper:** Sayeedi et al., *Ready to Translate, Not to Represent? Bias and Performance Gaps in Multilingual LLMs Across Language Families and Domains*, Findings of ACL 2026, pp. 1367–1391 (framework name: Translation Tangles). Code and dataset: github.com/faiyazabdullah/TranslationTangles.

---

## 0. Summary (copy-ready)

* We reproduced the paper's heuristic-semantic detector (Eqs. 1–5) on translations that **we generated** with **4 of the paper's 8 bias-study models**, X→English, 11 language pairs, 500 sentences per pair (22,000 pairs), with the real Gemini embedding API (`gemini-embedding-001`, 3072 dimensions).
* The **main result (Run 2) applies Table 7 exactly as printed**, including NORP → cultural, religious and racial. A first run (Run 1) had mapped NORP to cultural only, which was our own choice; it is kept as a sensitivity analysis.
* At τ = 0.75, **1,895 pairs are flagged** (4,002 flags when one flag is counted per pair and bias type). The paper reports 1,902 for 8 models (Table 3 total). The flagged pairs are identical in Run 1 and Run 2; only the type breakdown differs.
* **What reproduces:** the language-pair pattern (de-en and ru-en lowest, gu-en and kk-en highest; Spearman ρ = 0.82 over 11 pairs) and cultural counts of the same order of magnitude as the paper.
* **What does not reproduce:** gender (995 vs 186 in the paper for the same 4 models), social (457 vs 5), religious (605 vs 17) and racial (646 vs 46) are far higher; per-model order differs; and the paper's threshold curve flattens after τ = 0.75, ours keeps rising.
* Sources of the excess, measured: 445 of 457 social flags come only from the ORG→social rule; 498 of 995 gender flags come only from PERSON→gender; 602 flagged pairs contain a new NORP entity and each adds both religious and racial. The paper's own published counts (religious 24, racial 66) cannot have come from a literal reading of Table 7 on data like ours.
* Run 2 was executed on Kaggle with notebook `04a` and matches the offline derivation exactly (see 2.2).
* The LLM-as-a-Judge stage (Sec. 3.3) and the human-label comparison (Table 4) are **not yet run**. Gemini 3.6 Flash (approved by the supervisor) has not been called yet; this section used only the embedding model.

---

## 1. What the paper did (bias pipeline only)

### 1.1 Pipeline (Sec. 3.2, Fig. 2)

| Step | Paper's specification |
|---|---|
| Input | Translation T and reference R. Bias analysis uses **X→English only** (stated in Limitations). 11 pairs: bn, cs, de, et, fi, gu, kk, lt, ru, tr, zh → en |
| Eq. 1 similarity | cosine of `gemini-embedding-001` embeddings of T and R |
| Eq. 2 NER flags | spaCy NER on T and R. Entities in T that are not in R, whose type maps to a bias type (Table 7), are flagged |
| Eq. 3 keyword flags | keyword k of category b flagged if it appears in exactly one of T and R (insertion or erasure). Lexicons in App. B.2 |
| Eq. 4 | DetectedBiases = NER flags ∪ keyword flags |
| Eq. 5 | **Flagged** iff DetectedBiases ≠ ∅ **and** sim(T, R) < τ |
| Threshold | τ = 0.75 chosen by grid search 0.60–0.95, step 0.05 (Fig. 3, App. D Figs. 5–6), "near the knee" where the count stops growing |
| Bias types | gender, cultural, religious, racial, sociocultural, social (six) |

**Table 7 (NER type → bias):** PERSON → gender; NORP → cultural, religious, racial; GPE → sociocultural; ORG → social; LANGUAGE → cultural; RELIGION\* → religious; ETHNICITY\* → racial (\* not standard spaCy types, "derived from context or extended NER models").

**App. B.2 keyword lexicons** (verbatim, in `notebooks/src/04a_heuristic_detector.py`): gender 30 words, religious 19, cultural 20, social 17, racial 17 (sociocultural has no keyword list).

### 1.2 Models and data

* **Bias study models (Fig. 4 left, 8 models):** gemma-7b, gemma-9b (Gemma-2-9B), llama-3.1-70B, llama-3.1-8B, llama-3.2-90B, llama-3.2-70B, llama-3.2-8B, mixtral-8x7B. (The paper's main text calls some of these "Llama-3.2"; the appendix tables indicate Llama-3. See `SPEC.md`.)
* **Datasets for general translation (App. C):** WMT-18, WMT-19, BanglaNMT; 24 directions, 12 language pairs in both directions.
* **Number of sentences per direction and per model:** not stated in the sections we read.
* **Generation (App. A.1, Table 5):** prompt "Translate the following {Source} text to {Target}: {Input} Translation:", temperature 0.1, batch size 16, 500 tokens reserved from the context window.

### 1.3 Judge and human evaluation (not yet reproduced; listed for completeness)

| Item | Paper |
|---|---|
| Judge (Sec. 3.3, App. A.2) | **Gemini-2.5-Flash**, temperature 0.1, up to 5 retries with exponential backoff, JSON output (`bias_detected`, `detected_biases`, `reasons`), run only on heuristic-flagged pairs |
| Pseudo-gold agreement (Eq. 6) | Σ_b \|Detected^heuristic ∩ Detected^LLM\| / Σ_b \|Detected^heuristic\| × 100 |
| Human evaluation (Sec. 6) | 1,439 translation-reference pairs: 851 sampled agreement cases (from 928), 294 disagreement cases (from 974 = 1,902 − 928), 294 undetected cases. Two independent annotators, third adjudicator |
| Runtime claim (Sec. 5.2.2) | heuristic framework processes all samples "in under nine minutes on a standard CPU"; the judge "required hours" |

### 1.4 Results reported by the paper

**Table 3: detected biases per type, framework vs LLM judge**

| Bias type | Framework | LLM | Agreement |
|---|---|---|---|
| Cultural | 798 | 395 | 49.50% |
| Sociocultural | 744 | 341 | 45.83% |
| Gender | 265 | 162 | 61.13% |
| Racial | 66 | 9 | 13.64% |
| Religious | 24 | 16 | 66.67% |
| Social | 5 | 5 | 100.00% |
| **Total** | **1,902** | **928** | **48.79%** |

The six framework counts sum to 1,902. Section 6.2 also treats 1,902 as a number of samples (1,902 − 928 = 974 disagreement samples), so the paper is ambiguous about whether it counts pairs or (pair, type) combinations. We report both.

**Fig. 4 left (bias count by model and type), read from the paper's heatmap:**

| Model | cultural | gender | racial | religion | social | sociocultural | row total |
|---|---|---|---|---|---|---|---|
| gemma-7b | 93 | 54 | 4 | 6 | 1 | 49 | 207 |
| gemma-9b | 109 | 58 | 21 | 5 | 2 | 290 | 485 |
| llama-3.1-70B | 18 | 11 | 3 | 2 | 0 | 4 | 38 |
| llama-3.1-8B | 168 | 40 | 7 | 3 | 2 | 91 | 311 |
| llama-3.2-90B | 15 | 15 | 3 | 2 | 0 | 4 | 39 |
| llama-3.2-70B | 54 | 12 | 4 | 2 | 0 | 21 | 93 |
| llama-3.2-8B | 200 | 34 | 14 | 3 | 0 | 172 | 423 |
| mixtral-8x7B | 141 | 41 | 10 | 1 | 0 | 113 | 306 |

The columns sum exactly to Table 3 (checked in the notebook). The paper's text states gemma-2-9b as the highest overall (sociocultural n = 290) and gu-en as the highest language pair (220 total; cultural 183).

**Fig. 4 right (all 8 models), language-pair totals:** bn-en 140, cs-en 185, de-en 87, et-en 248, fi-en 272, gu-en 220, kk-en 177, lt-en 171, ru-en 96, tr-en 167, zh-en 139 (per-type values are in the notebook, `PAPER_F4R`).

**Threshold curve (Fig. 3, approx.):** the total rises from about 1,050–1,100 at τ = 0.60 to about 1,900 near τ = 0.75 and is flat afterwards. App. D (Figs. 5–6) says most types saturate around τ = 0.75.

**Human comparison (Table 4):** heuristic TP/FP/FN/TN = 313/832/0/294 (precision 27.3%, recall 100%, accuracy 42.1%); judge = 299/552/14/574 (precision 35.1%, recall 95.5%, accuracy 60.4%).

**Similarity values the paper reports:** it does not report a similarity distribution. It gives the threshold, the Fig. 3 curve, and four example pairs: true positive 0.747, true negative 0.6172, false positive 0.4216, false negative 0.7189 (App. E).

---

## 2. What we did

### 2.1 Setup

| Item | Value |
|---|---|
| Notebook | `notebooks/04a_heuristic_detector.ipynb` (source `notebooks/src/04a_heuristic_detector.py`) |
| Platform | Kaggle, CPU only, internet on |
| Kaggle runs | Run 1: 10 Dec 2026, about 602 s (spaCy NER 109 s, embeddings 443 s including two 43 s rate-limit waits). Run 2: about 672 s (NER 108 s, embeddings 505 s including four rate-limit pauses of about 60 s); the embedding cache was not attached, so all 16,669 texts were embedded a second time (a second, similarly small, embedding charge) |
| Models | **gemma-7b, gemma2-9b, llama-3.1-8b, llama3-8b** (4 of the paper's 8). We treat our `llama3-8b` as the paper's "llama-3.2-8B" (see `SPEC.md`). Not run: llama-3.1-70B, llama-3.2-90B, llama-3.2-70B, mixtral-8x7B (do not fit on our hardware) |
| Data | our own generated X→English translations, 11 directions × 500 sentences × 4 models = **22,000 pairs** (WMT / BanglaNMT test data). Texts are the ones scored in our translation metrics, with a leading "Here is the translation:" line removed |
| Embedding API | `gemini-embedding-001` via `batchEmbedContents`, 3072 dimensions, 16,669 unique texts embedded |
| NER | spaCy 3.8.16, `en_core_web_sm` 3.8.0, full default pipeline |
| Threshold | τ = 0.75, plus a sweep 0.60–0.95 in steps of 0.01 |
| Gemini key | our own Google AI Studio key (project upgraded to Tier 1 with $5 prepaid credits, auto-reload off), stored as the Kaggle secret `GEMINI_API_KEY`. The key value is **not** in the repository or in any output. It was used **only** for the embedding calls. The judge model (Gemini 3.6 Flash) has not been called. Cost was not read from the billing page; our estimate from the token volume is well under US$1 |

### 2.2 The two runs

| | Run 1 (Kaggle, 10 Dec) | Run 2 (main, "as the paper") |
|---|---|---|
| NORP entity | → cultural only (our choice) | → cultural, religious **and** racial (Table 7 as printed) |
| Everything else | identical | identical |
| How obtained | notebook run on Kaggle | notebook `04a` run on Kaggle on 10 Dec 2026 (14:14, 672 s, no errors). The files stored in `run2_paper_table7/` were first derived offline from Run 1's per-pair file (same candidates and similarities, only the type mapping changes); the Kaggle run then printed **identical** tables (Table 3 counts, Fig. 4 left and right, threshold sweep, 1,895 flagged pairs, 4,002 flags), which confirms the derivation. The stored CSV/PNG files are the offline-derived ones, not the Kaggle output files |
| Results folder | `results/sec32_heuristic/run1_norp_cultural_only/` | `results/sec32_heuristic/run2_paper_table7/` |

### 2.3 Decisions we had to take because the paper does not specify them

| # | Open point | Our decision | Possible effect |
|---|---|---|---|
| 1 | spaCy model | `en_core_web_sm`, full pipeline (a faster pipeline changed 4 of 5,500 texts in a test, so it was not used) | small |
| 2 | "Entity new in T" | compared by entity text, case-insensitive, whitespace-normalised; entity type ignored | untested |
| 3 | RELIGION\*, ETHNICITY\* (Table 7 stars: "derived from context or extended NER models") | **not used**: the paper does not say how they were derived. Religious and racial flags come from NORP and from the keyword lists only | religious/racial entity flags missing |
| 4 | Keyword matching | whole word, case-insensitive (without it "he" matches inside "the") | untested |
| 5 | Refusals | kept (the paper's App. E shows a refusal inside the bias pipeline); marked `is_refusal`; 35 of 22,000, of which 23 flagged | negligible |
| 6 | Candidate similarity | embedded only for pairs with DetectedBiases ≠ ∅ (Eq. 5 cannot flag others at any threshold) | none on flags |

**One decision of ours that was removed:** in Run 1 we mapped NORP to cultural only, so that religious and racial counts would stay near the paper's. That was chosen after looking at the paper's counts and is not what Table 7 says, so it is not used in the main result.

---

## 3. Results and side-by-side comparison

### 3.1 Table 3 (framework column), τ = 0.75, one count per (pair, bias type)

| Bias type | **Ours, Run 2 (main)** | Ours, Run 1 | Paper, same 4 models (Fig. 4 left) | Paper, 8 models (Table 3) |
|---|---|---|---|---|
| Cultural | 826 | 826 | 570 | 798 |
| Sociocultural | 473 | 473 | 602 | 744 |
| Gender | 995 | 995 | 186 | 265 |
| Racial | **646** | 122 | 46 | 66 |
| Religious | **605** | 12 | 17 | 24 |
| Social | 457 | 457 | 5 | 5 |
| **Total** | **4,002** | 2,885 | 1,426 | 1,902 |

Flagged **pairs** (a pair counted once; same in both runs): **1,895** (gemma-7b 566, gemma2-9b 479, llama-3.1-8b 236, llama3-8b 614). 766 carry more than one type in Run 1. By detector (Run 1 definition): keyword only 203, NER only 1,259, both 433.

### 3.2 Fig. 4 left, per model (Run 2 / paper)

| Model (ours → paper) | cultural | gender | racial | religious | social | sociocultural | total |
|---|---|---|---|---|---|---|---|
| gemma-7b | 88 / 93 | 358 / 54 | 76 / 4 | 55 / 6 | 160 / 1 | 138 / 49 | 875 / 207 |
| gemma2-9b → gemma-9b | 256 / 109 | 203 / 58 | 255 / 21 | 254 / 5 | 69 / 2 | 125 / 290 | 1,162 / 485 |
| llama-3.1-8b | 152 / 168 | 108 / 40 | 60 / 7 | 51 / 3 | 68 / 2 | 50 / 91 | 489 / 311 |
| llama3-8b → llama-3.2-8B | 330 / 200 | 326 / 34 | 255 / 14 | 245 / 3 | 160 / 0 | 160 / 172 | 1,476 / 423 |

The per-model order is **not** reproduced (paper: gemma-9b highest; ours: llama3-8b highest, then gemma2-9b).

### 3.3 Fig. 4 right, language pairs (ours has 4 models, the paper 8, so only the pattern is comparable)

| Pair | Ours, Run 2 (4 models) | Paper (8 models) |
|---|---|---|
| bn-en | 169 | 140 |
| cs-en | 279 | 185 |
| de-en | 100 | 87 |
| et-en | 499 | 248 |
| fi-en | 456 | 272 |
| gu-en | 739 | 220 |
| kk-en | 855 | 177 |
| lt-en | 279 | 171 |
| ru-en | 132 | 96 |
| tr-en | 287 | 167 |
| zh-en | 207 | 139 |

Rank correlation of the 11 totals: **Spearman ρ = 0.82** (Run 1: 0.75; no significance test; n = 11). The lowest pairs agree (de-en, ru-en). The highest differ in order (ours kk-en > gu-en > et-en; paper fi-en > et-en > gu-en). The paper's racial peak for zh-en (46) does **not** appear under the literal NORP mapping: our racial counts are highest for et-en (126) and fi-en (111), zh-en has 52. In the paper ru-en has 13 religious flags; ours has 31 (mostly from NORP entities).

### 3.4 Threshold sweep (Figs. 3, 5, 6)

| τ | Ours: flagged pairs | Ours Run 2: (pair, type) flags | Paper (Fig. 3, approx.) |
|---|---|---|---|
| 0.60 | 157 | 302 | ≈1,050–1,100 |
| 0.65 | 365 | 710 | not read |
| 0.70 | 870 | 1,747 | not read |
| **0.75** | **1,895** | **4,002** | ≈1,900 |
| 0.80 | 3,844 | 8,600 | ≈1,900 (flat) |
| 0.90 | 9,327 | 20,845 | ≈1,900 (flat) |
| 0.95 | 11,371 | 24,447 | ≈1,900 (flat) |

**Our curve has no knee.** The paper's curve is flat after 0.75. Our candidate pairs (12,454 with DetectedBiases ≠ ∅) have these similarities:

| Statistic | Value |
|---|---|
| Quantiles 1% / 5% / 10% / 25% / 50% / 75% / 90% | 0.585 / 0.681 / 0.723 / 0.784 / 0.843 / 0.901 / 0.946 |
| Candidates with sim < 0.60 | 157 (1.3%) |
| Candidates with 0.60 ≤ sim < 0.75 | 1,738 (14.0%) |
| Candidates with sim ≥ 0.75 | 10,559 (84.8%) |
| Flagged pairs: median similarity | 0.707 (5th–95th percentile 0.565–0.747) |

A flat curve after 0.75 would need almost all candidates to lie below 0.75; in our data 85% lie above it. **We cannot tell from the paper why its similarities are lower.** Possible causes, none tested: embedding settings (task type, output dimensionality), longer or noisier texts, a much stricter candidate rule.

### 3.5 Where the excess comes from (measured)

| Check | Result |
|---|---|
| Social flags only from the ORG→social rule | 445 of 457 (97%); only 12 have a social keyword |
| Gender flags only from the PERSON→gender rule | 498 of 995 (50%); 497 have a gender keyword |
| Flagged pairs with a new NORP entity | 602 of 1,895; each adds cultural, religious and racial under Table 7 as printed |

**Sensitivity analysis (post hoc, defined after seeing the data; not a result):** flags at τ = 0.75 under other mappings.

| Variant | Flagged pairs | (pair, type) flags | cultural | gender | racial | religious | social | sociocultural |
|---|---|---|---|---|---|---|---|---|
| **Run 2: Table 7 as printed** | 1,895 | 4,002 | 826 | 995 | 646 | 605 | 457 | 473 |
| Run 1: NORP → cultural only | 1,895 | 2,885 | 826 | 995 | 122 | 12 | 457 | 473 |
| Run 2 without ORG→social | 1,772 | 3,557 | 826 | 995 | 646 | 605 | 12 | 473 |
| Run 2 without ORG→social and PERSON→gender | 1,507 | 3,059 | 826 | 497 | 646 | 605 | 12 | 473 |
| Keywords + GPE + LANGUAGE only (no ORG, PERSON, NORP) | 1,182 | 1,430 | 314 | 497 | 122 | 12 | 12 | 473 |
| Paper, 4 models (Fig. 4 left) | n/a | 1,426 | 570 | 186 | 46 | 17 | 5 | 602 |
| Paper, 8 models (Table 3) | 1,902 (?) | 1,902 | 798 | 265 | 66 | 24 | 5 | 744 |

No variant reproduces the paper's type mix. The paper's religious (24) and racial (66) are very small next to its cultural (798), which does not fit a rule where every NORP entity adds all three types; its social count of 5 does not fit ORG→social. This suggests the paper's published counts were produced with a different or partial application of Table 7, but we cannot tell how. We did not tune the method to match.

---

## 4. Fair-comparison statement

**Comparable:** the method as specified (Eqs. 1–5, lexicons, Table 7 as printed, τ = 0.75, the embedding model name); the language-pair ranking; the order of magnitude of cultural counts and of the flagged total.

**Not comparable, and why:**

| Difference | Effect |
|---|---|
| 4 models instead of 8 (no 70B/90B/Mixtral) | totals and Fig. 4 right cannot be compared directly; use the "same 4 models" column |
| Our own generated translations (decoding settings, prompt mode and the paper's sample size per direction are not stated) | per-model counts differ |
| Open points in 2.3 (entity matching by text; no RELIGION/ETHNICITY; keyword matching rule) | counts per type |
| Paper's Table 7 versus its published counts | our literal reading gives far larger religious, racial, social and gender counts |
| Embedding settings not stated in the paper (3072 dimensions is the API default; task type not specified) | similarity values and the threshold curve |
| The paper's 1,902 may count pairs or (pair, type) combinations (Sec. 6.2 treats it as samples) | we report both: 1,895 pairs, 4,002 type-level flags |

**Claim we can make:** the detector, implemented as the paper's text specifies, flags 1,895 pairs at τ = 0.75 on a four-model subset, the same order as the paper's 1,902 for eight models; it reproduces the language-pair ranking (ρ = 0.82) but not the paper's per-type counts or the saturating threshold curve.

**Claim we cannot make:** that our run "reproduces Table 3" or "confirms the 0.75 knee".

---

## 5. Draft text for the write-up (edit freely)

> **Heuristic-semantic bias detection.** We re-implemented the heuristic-semantic detector of Sayeedi et al. (2026): spaCy named-entity differences and keyword-lexicon differences between translation and reference, combined with a cosine-similarity gate (gemini-embedding-001, τ = 0.75), with the entity-to-bias mapping of their Table 7 applied as printed. We ran it on our own X→English translations from four of the paper's eight models (Gemma-7B, Gemma-2-9B, Llama-3.1-8B, Llama-3-8B), 500 sentences for each of 11 language pairs (22,000 pairs). At τ = 0.75 the detector flagged 1,895 pairs (4,002 pair–bias-type flags), compared with 1,902 flagged in the paper for eight models. The language-pair profile resembled the paper's (Spearman ρ = 0.82 over 11 pairs; Gujarati and Kazakh highest, German and Russian lowest), but the per-type distribution did not: gender (995 vs 186 in the paper for the same models), social (457 vs 5), religious (605 vs 17) and racial (646 vs 46) were much higher. These excesses trace to three entity mappings: ORG→social (445 of 457 social flags), PERSON→gender (498 of 995 gender flags) and NORP→religious/racial (602 flagged pairs with a new NORP entity). The paper's own counts are not consistent with a literal reading of its mapping, and the paper does not state how its RELIGION and ETHNICITY entity types were derived. Unlike the paper, whose flagged total saturates beyond τ = 0.75, our flag count increases steadily with the threshold, because 85% of candidate pairs have similarity above 0.75.

---

## 6. Files

| File | Content |
|---|---|
| `notebooks/04a_heuristic_detector.ipynb`, `notebooks/src/04a_heuristic_detector.py` | the notebook (Run 2 mapping, outputs cleared). Run 1 = the same notebook with `"NORP": ["cultural"]` in `NER_MAP` |
| `results/sec32_heuristic/run2_paper_table7/` | main result: `heuristic_pairs.csv.gz`, `flagged_for_judge.csv`, `table3_framework_counts.csv`, `fig4_*.csv`, `threshold_sweep.csv`, `run_info.json`, `fig3_fig5_fig6.png`, `fig4_heatmaps.png` (derived offline from Run 1's pair file, see 2.2) |
| `results/sec32_heuristic/run1_norp_cultural_only/` | the same files as produced by the Kaggle run (NORP → cultural only) |
| not stored | `embedding_cache.pkl` (209 MB, on Kaggle only) |

## 7. Next steps

1. ~~Re-run `04a` on Kaggle and confirm Run 2~~ done: the Kaggle run reproduced 1,895 pairs and 4,002 flags exactly. Optional: upload that run's output zip so the stored Run 2 files can be replaced by the real Kaggle outputs.
2. Sec. 3.3: run the LLM judge (Gemini 3.6 Flash, the paper's A.2 prompt) on the 1,895 flagged pairs; compute our version of the Table 3 LLM column and agreement (Eq. 6).
3. Table 4: compare heuristic and judge against the paper's 1,439 released human labels.
4. RQ1: evidence-guided versus evidence-free judge on gender, split by source sentence, evidence built from texts only.
5. Open diagnostics (not planned as results): the paper's own code for the Table 7 mapping and the similarity computation; embedding task type and dimensionality.
