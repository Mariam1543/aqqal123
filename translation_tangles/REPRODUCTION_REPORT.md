# Translation Tangles reproduction and thesis: progress report

*Status as of 8 December 2026. All numbers in this report are computed from the files in `translation_tangles/results/`.*

## 1. What this work is

**Thesis:** *Evidence-Guided LLM-as-a-Judge for Gender Translation-Bias Detection* (MS AI).

**Base paper:** Sayeedi et al., *Ready to Translate, Not to Represent? Bias and Performance Gaps in Multilingual LLMs Across Language Families and Domains*, Findings of ACL 2026, pp. 1367–1391 ("Translation Tangles"). The paper (1) benchmarks open-source LLMs on 24 translation directions and three domains, and (2) detects translation bias with keyword and named-entity heuristics, a semantic-similarity threshold (gemini-embedding-001, τ = 0.75) and a Gemini LLM judge, evaluated against 1,439 human-annotated pairs.

**Plan:**
1. Reproduce the paper, first the translation benchmark (Sec. 3.1, 5.1), then the bias pipeline (Sec. 3.2, 3.3, 5.2, 6).
2. Then run RQ1: does giving the judge a structured evidence report (keyword, named-entity and similarity evidence, computed from the texts and never from the human labels) improve gender-bias detection compared with the same judge without it? Condition A / E1 against Condition B / E2, on the paper's 1,439 human-annotated pairs, gender only.

**Judge model:** the paper used Gemini-2.5-Flash, which is no longer available. The supervisor approved **Gemini 3.6 Flash** for both the reproduction and RQ1.

## 2. Status by part of the paper

| Paper part | What it needs | Status |
|---|---|---|
| Sec. 3.1 / 4.1–4.3, translation generation | outputs for 13 general and 8 domain models | **Partial.** 9 of 13 general models; 2 of 8 domain models (Llama-3.1-8B, Qwen-2.5-32B) |
| Sec. 4.4, fast metrics (BLEU, chrF, TER, WER, CER, ROUGE) | all outputs | **Done**, 284 directions across 11 models |
| Sec. 4.4, COMET (wmt22-comet-da) | all outputs | **Done**, 284/284 directions |
| Sec. 4.4, BERTScore (F1, baseline-rescaled) | all outputs | **205/284 in the repository.** Step 1c ran successfully on Kaggle (79 of 79 filled); its completed CSV is not yet in the repository |
| Table 1 (size × family) | BLEU, BERTScore, COMET | Small and medium rows done for BLEU and COMET; BERTScore pending the completed CSV; **large rows not possible** (no large models run) |
| Table 2 (domains) | domain models | 2 of 8 models; the paper's ordering is reproduced |
| Sec. 3.2, heuristic detector | keyword, NER and similarity on our X→English outputs | Notebook prepared (`sec32_heuristic`); not yet run |
| Sec. 3.3, LLM judge | Gemini judge on flagged pairs | Not run; Gemini 3.6 Flash approved |
| Sec. 5.2, Table 3, Figs. 3–6 | outputs of 3.2 and 3.3 | Not run |
| Sec. 6, Table 4 (released 1,439 human-labelled pairs) | released CSV | Counts checked against the paper in the mid-report; judge re-run pending |
| **RQ1** (E1 vs E2) | released CSV, evidence report, judge | Not started |

## 3. Experimental setup (translation benchmark)

- **Data:** 500 pairs per direction, random seed 42; both directions of a language pair share the same pairs.
  - General: WMT-19 validation; et-en and tr-en from WMT-18 test; bn-en from BanglaNMT test.
  - Literature: Lit-Corpus.
  - Medical: ELRC-Medical-V2 (train split, since it has no splits).
  - Law: MultiEURLEX test documents, paired line by line where the English and target line counts match, keeping English lines of 4–120 words.
  - The paper does not state its sample size or how it segmented MultiEURLEX.
- **Prompt:** the paper's prompt verbatim (App. A.1), temperature 0.1, input truncated to context − 500 tokens, up to 400 new tokens (the paper does not state its limit).
- **Prompt mode:** instruction models get the prompt as one user turn through their chat template. The small models (Qwen-2.5-0.5B/1.5B/3B, Phi-3.5-mini, OLMo) run in **raw mode**: plain prompt, no chat template, whole continuation kept. This matches the paper's very high TER and WER for those models (SPEC §12).
- **Hardware:** Kaggle, 2 × T4 GPUs, vLLM 0.33.0, with a transformers fallback where vLLM failed. Gemma-2-9B ran through transformers in fp16 because vLLM refuses fp16 for Gemma-2 and the T4 has no bf16.
- **Scoring rules:**
  - Refusals and empty outputs are excluded, as in the paper (Sec. 6.4).
  - For chat-mode outputs, a leading "Sure, here is the translation:" line is removed (SPEC §14).
  - BLEU uses sacrebleu's zh tokenizer for Chinese targets.
  - BERTScore is F1 with baseline rescaling; raw F1 is used where a language has no baseline, and such rows are flagged.
  - COMET is `Unbabel/wmt22-comet-da`.
  - A secondary "first line only" view is kept for every metric but is not used in the main tables.

## 4. Models

**General benchmark, run (9 of the paper's 13, plus 1 substitute):** qwen2.5-0.5b, qwen2.5-1.5b, qwen2.5-3b, olmo-1b (the paper's model), phi-3.5-mini, gemma-7b, gemma2-9b, llama3-8b, llama-3.1-8b. **Substitute:** olmo2-1b (OLMo-2 1B Instruct), reported separately.

**Domain benchmark, run:** llama-3.1-8b, qwen-2.5-32b (AWQ 4-bit).

**Not run, and why:**
- **mixtral-8x7b:** on Kaggle T4s the 4-bit model produced only garbage ("should should should …").
- **llama3-70b, llama-3.1-70b, llama-3.2-90b-vision, llama-3.3-70b, deepseek-r1-distill-70b:** need about 40 GB or more of GPU memory even at 4-bit. The available GPUs are Kaggle 2 × T4 (29 GB) and an RTX 4000 Ada (20 GB). Groq has retired the paper's hosted versions, and a paid API was not available.
- **deepseek-r1-distill-32b:** a reasoning model whose long outputs make it impractical on the T4s.

**Relation to the released dataset:** the paper's bias analysis (and its human-labelled CSV) uses 8 Groq-hosted models. We have translation results for 4 of them: gemma-7b-it, gemma2-9b-it, llama-3.1-8b-instant, and llama3-groq-8b (approximately matched by llama3-8b).

**Labelled extras, not in the main tables:**
- system-prompt runs (`gemma2-9b@sys@eager`, `llama-3.1-8b@sys`)
- the Qwen-0.5B chat-template run
- OLMo-2 with forced length (`@noeos256`)

## 5. Results

### 5.1 Fig. 7: mean BLEU over 24 general directions (as generated)

| Model | Size | Paper (Fig. 7) | Ours | Difference | Note |
|---|---|---|---|---|---|
| qwen2.5-0.5b | small | 1.01 | 0.58 | -0.43 | raw prompt mode |
| qwen2.5-1.5b | small | 1.45 | 1.26 | -0.19 | raw prompt mode |
| qwen2.5-3b | small | 2.31 | 3.39 | +1.08 | raw prompt mode |
| olmo-1b | small | 2.35 | 0.21 | -2.15 | paper's model (base); never stops generating |
| olmo2-1b | small | 2.35 | 8.46 | +6.11 | substitute (OLMo-2 1B Instruct); compared with paper's OLMo-1B |
| phi-3.5-mini | small | 2.36 | 1.62 | -0.74 | raw prompt mode |
| gemma-7b | medium | 14.68 | 13.16 | -1.53 |  |
| gemma2-9b | medium | 21.39 | 12.97 | -8.42 | ran in fp16; bf16 rerun pending |
| llama3-8b | medium | 14.99 | 8.27 | -6.72 | adds notes after the translation |
| llama-3.1-8b | medium | 11.71 | 16.36 | +4.65 | paper's own scores collapse in some directions |

### 5.2 Table 1: size × language family

Intra-family is defined strictly as de-en and en-de (same sub-family, Germanic). Small: Qwen ×3, OLMo-1B, Phi-3.5. Medium: Gemma-7B, Gemma-2-9B, Llama-3-8B, Llama-3.1-8B. BERTScore will be added after Step 1c.

| Size | Family | BLEU ours | BLEU paper | BLEU paper Fig. 7, same grouping | COMET ours | COMET paper |
|---|---|---|---|---|---|---|
| small | intra | 3.68 | 10.37 | 3.41 | 0.510 | 0.512 |
| small | cross | 1.21 | 6.18 | 1.76 | 0.438 | 0.407 |
| medium | intra | 21.36 | 20.99 | 27.84 | 0.697 | 0.662 |
| medium | cross | 11.90 | 15.00 | 14.59 | 0.673 | 0.574 |
| large | intra | not run | 29.11 | – | not run | 0.812 |
| large | cross | not run | 25.13 | – | not run | 0.763 |

### 5.3 Table 2: domains (averages over each domain's directions)

The paper reports averages over all of its domain models, including the 70B ones, so these rows are not like-for-like model comparisons.

| Model | Domain | BLEU | chrF | WER | ROUGE-L | COMET |
|---|---|---|---|---|---|---|
| llama-3.1-8b | law | 22.15 | 57.74 | 1.188 | 0.481 | 0.744 |
| llama-3.1-8b | medical | 17.80 | 54.65 | 1.419 | 0.458 | 0.753 |
| llama-3.1-8b | literature | 6.69 | 32.55 | 2.223 | 0.145 | 0.602 |
| qwen-2.5-32b | law | 26.91 | 58.44 | 0.944 | 0.528 | 0.781 |
| qwen-2.5-32b | medical | 21.37 | 54.94 | 1.471 | 0.473 | 0.743 |
| qwen-2.5-32b | literature | 7.31 | 32.01 | 2.314 | 0.132 | 0.581 |
| **paper (all models)** | law | 39.54 | 67.89 | 0.485 | 0.689 | – |
| **paper (all models)** | medical | 26.72 | 56.48 | 0.617 | 0.626 | – |
| **paper (all models)** | literature | 12.37 | 39.42 | 1.117 | 0.181 | – |

### 5.4 COMET and BERTScore per model and suite

| Model | Suite | Directions | COMET | BERTScore (scored so far) |
|---|---|---|---|---|
| gemma-7b | general | 24 | 0.704 | 0.478 (18/24) |
| gemma2-9b | general | 24 | 0.638 | 0.406 (18/24) |
| llama-3.1-8b | general | 24 | 0.778 | 0.543 (18/24) |
| llama-3.1-8b | law | 8 | 0.744 | 0.456 (5/8) |
| llama-3.1-8b | literature | 6 | 0.602 | 0.453 (2/6) |
| llama-3.1-8b | medical | 8 | 0.753 | 0.474 (6/8) |
| llama3-8b | general | 24 | 0.581 | 0.318 (17/24) |
| olmo-1b | general | 24 | 0.355 | -0.375 (18/24) |
| olmo2-1b | general | 24 | 0.613 | 0.378 (18/24) |
| phi-3.5-mini | general | 24 | 0.449 | -0.094 (18/24) |
| qwen-2.5-32b | law | 8 | 0.781 | 0.623 (5/8) |
| qwen-2.5-32b | literature | 6 | 0.581 | 0.414 (2/6) |
| qwen-2.5-32b | medical | 8 | 0.743 | 0.559 (6/8) |
| qwen2.5-0.5b | general | 24 | 0.405 | -0.160 (18/24) |
| qwen2.5-1.5b | general | 24 | 0.455 | 0.011 (18/24) |
| qwen2.5-3b | general | 24 | 0.554 | 0.194 (18/24) |

## 6. Findings so far

1. **The paper's main patterns reproduce.**
   - Intra-family directions score higher than cross-family directions for both small and medium models, in BLEU and COMET.
   - Medium models beat small models.
   - In the domains, Law > Medical > Literature for both models we ran.
2. **Close per-model matches:** Qwen-2.5-0.5B/1.5B/3B, Phi-3.5-mini and Gemma-7B are within about 1.5 BLEU of Fig. 7.
3. **Understood deviations:**
   - Gemma-2-9B ran in fp16; the bf16 rerun is pending.
   - Llama-3-8B appends notes after the translation (scoring only the first line gives 19.89 against the paper's 14.99).
   - Llama-3.1-8B is above the paper because the paper's own scores collapse in several directions (for example en-tr 0.41, gu-en 5.45), while ours match where the paper's are normal.
   - OLMo-1B base never stops generating; OLMo-2 1B stops too early. Neither matches exactly; see SPEC §15.
4. **Table 1 is not consistent with the paper's own Fig. 7.** Under the same grouping, Fig. 7 gives small-model BLEU 3.41 / 1.76 (intra / cross), and ours gives 3.68 / 1.21. The paper's Table 1 states 10.37 / 6.18 (SPEC §13).
5. **COMET** for small intra matches the paper almost exactly (0.510 vs 0.512). Medium is higher than the paper (0.697 / 0.673 vs 0.662 / 0.574).
6. The paper's claim that **the gap shrinks for large models cannot be tested**, because no large model was run.

## 7. Problems met and how they were fixed (for the methods / appendix)

| Problem | Cause | Fix |
|---|---|---|
| Mixtral outputs only garbage on Kaggle | 4-bit kernel / fp16 problem on T4 (compute capability 7.5) | Not resolved; Mixtral dropped |
| vLLM 0.34 crashed at warm-up | missing `cutlass` module | pinned `vllm==0.33.0` |
| Gemma-2 refused by vLLM in fp16 | numerical instability; T4 has no bf16 | transformers fp16 fallback; bf16 rerun needs an Ada/Ampere GPU |
| Metrics notebook crashed on `import pandas` | `unbabel-comet` 2.2.7 pins numpy<2, transformers<5, hub<1 and downgraded Kaggle's environment | install COMET and bert-score with `--no-deps`, keep Kaggle's versions frozen |
| COMET "not enough values to unpack" | transformers 5 returns 2 values instead of 3 | patched COMET's XLM-R encoder to read outputs by name |
| BERTScore missing for 78 directions | no rescaling baseline (bn, gu, kk, lt, ru, tr, el, pl, ro, hr); bert-score raises only when scoring | Step 1c: raw F1 for those languages, flagged |
| BERTScore crash on an empty translation | bert-score calls a tokenizer method removed in transformers 5 | patch: empty translation scores F1 = 0 |
| TT dataset folder picked up as model outputs | file search too broad | only files with an `output` field are read |

The COMET and BERTScore fixes were tested on a local copy of Kaggle's stack (Python 3.13, torch 2.11.0+cu130, transformers 5.20.2, numpy 2) before running on Kaggle.

## 8. What is left, in order

1. **Add the completed BERTScore file** (`neural_metrics_complete.csv` from Step 1c, which filled all 79 missing values), then complete Table 1 and Table 2 with BERTScore. See `NEURAL_METRICS_REPORT.md`.
2. **Sec. 3.2:** run the heuristic detector on our X→English outputs.
3. **Sec. 3.3:** run the Gemini 3.6 Flash judge on the flagged pairs.
4. **Sec. 5.2:** Table 3, Figs. 3–4 (and Figs. 5–6).
5. **Sec. 6:** re-run the paper's judge prompt on the 1,439 released pairs and compare with Table 4.
6. **RQ1:** split by source sentence, build the evidence report, run E1 and E2, compute precision / recall / F1 and McNemar's test.
7. Optional: Gemma-2-9B bf16 rerun; OLMo-2 at 128 forced tokens.

## 9. Files

- `translation_tangles/results/fast_metrics_<model>.json`: fast metrics per direction (BLEU, chrF, TER, WER, CER, ROUGE, plus `*_first` columns).
- `translation_tangles/results/neural_metrics_step1b.csv`: COMET (284 directions) and BERTScore (205), with an error column.
- `translation_tangles/SPEC.md`: reproduction decisions; the full version with §12–§17 is on branch `claude/friendly-darwin-0xstyn`.
- `translation_tangles/analysis/paper_values.py`: the paper's Fig. 7 BLEU values, transcribed by hand from the figure.
- `translation_tangles/NEURAL_METRICS_REPORT.md`: BERTScore and COMET in detail (definitions, notebooks, failures and fixes, results).
- `translation_tangles/notebooks/03a_fast_metrics`, `03b_bertscore_comet`, `03c_bertscore_fill`: the final metrics notebooks.
