# BERTScore and COMET: what we did, what happened, what the results are

*Written 9 December 2026, for the thesis write-up. All numbers are computed from `translation_tangles/results/neural_metrics_step1b.csv`. The completed BERTScore file from Step 1c is not in the repository yet (see section 6).*

## 1. Purpose

The Translation Tangles paper scores translations with BLEU, chrF, TER, BERTScore, WER, CER, ROUGE and COMET (Sec. 4.4). The quick metrics come from `03a_fast_metrics`. This report covers the two neural metrics, which need a GPU and Hugging Face models: **BERTScore** and **COMET**. They feed Table 1 (size × language family) and Table 2 (domains).

## 2. Definitions used

| Metric | Setting | Why |
|---|---|---|
| BERTScore | F1, `rescale_with_baseline=True` where bert-score ships a baseline for the language | The paper's BERTScore values go negative (Fig. 10), which only happens with rescaling |
| BERTScore, no baseline | raw F1, flagged `bertscore_rescaled = False` | bert-score has no baseline file for these languages |
| COMET | `Unbabel/wmt22-comet-da` | The paper does not name its checkpoint; this is our assumption (SPEC §5) |

BERTScore models picked by bert-score from the target language: roberta-large (English), bert-base-multilingual-cased (most others), dbmdz/bert-base-turkish-cased (Turkish), bert-base-chinese (Chinese).

Scoring input: refusals and empty outputs excluded; the leading "Sure, here is the translation:" line removed for chat-mode outputs; otherwise the answer as generated (same rules as `03a_fast_metrics`).

## 3. Notebooks (all in `translation_tangles/notebooks/`, sources in `src/`)

| Notebook | Job | Kaggle settings | Run time |
|---|---|---|---|
| `03a_fast_metrics` | BLEU, chrF, TER, WER, CER, ROUGE for every output file | CPU, Internet On | about 75 min for 284 directions |
| `03b_bertscore_comet` | BERTScore and COMET for every direction | GPU T4 ×2, Internet On | not recorded |
| `03c_bertscore_fill` | BERTScore for the directions `03b` could not score | GPU T4 ×2, Internet On, inputs: output dataset + `neural_metrics.csv` | 731 s (12 min), 79 of 79 filled |

Input for all three: a Kaggle dataset with `<model>/<suite>/<src>-<tgt>.jsonl` folders. Files without an `output` field (for example the TT source-data folder) are skipped.

Kaggle environment at the time (from `tt_constraints.txt`): Python 3.13, torch 2.11.0+cu130, transformers 5.20.2, numpy 2.1.3, pandas 2.3.3, huggingface-hub 1.33.0, scipy 1.16.3, protobuf 7.36.2.

## 4. What went wrong, in order, and the fix (use for the methods or limitations section)

| Kaggle run | Symptom | Cause | Fix |
|---|---|---|---|
| 1st metrics notebook | `ValueError: numpy.dtype size changed` on `import pandas` | `unbabel-comet` 2.2.7 pins numpy<2, transformers<5 and huggingface-hub<1. Installing it downgraded numpy and broke Kaggle's pandas | stop installing COMET with its pins |
| Version 5 (4,020 s) | `KeyError: 'output'` after all fast metrics | the TT source-data folder was read as model outputs | read only files whose rows have an `output` field |
| Version 6 (4,575 s) | `ensurepip` failed creating a virtual environment | Kaggle's Python has no `ensurepip` | (virtualenv attempted) |
| Version 8 (4,777 s) | `Could not find BertModel` in the virtual environment | the environment's numpy/transformers mix broke the model import | abandon the virtual environment |
| `03b` | COMET for 284 of 284 directions; BERTScore for 205; 79 rows with an error | (a) 78 directions: no rescaling baseline for the target language; bert-score raises only when scoring, so the fallback to raw F1 never ran (b) 1 direction (llama3-8b en-zh): an empty translation made bert-score call a tokenizer method that transformers 5 removed | `03c` |
| `03c` | 79 of 79 filled in 731 s | – | raw F1 where no baseline exists; empty translation scores F1 = 0 |

Also fixed inside `03b`: COMET 2.2.7 unpacks three values from its XLM-R encoder, but transformers 5 returns two (error "not enough values to unpack"). The encoder's forward pass is patched to read the outputs by name.

**How the final notebooks avoid the clashes:** `03b` freezes numpy, torch, transformers, huggingface-hub, tokenizers, protobuf, pandas and scipy at Kaggle's installed versions (a constraints file) and installs COMET and bert-score with `--no-deps`.

**Testing before the final runs:** a local copy of this stack (Python 3.13, torch 2.11.0+cu130, transformers 5.20.2, numpy 2) was built and the notebooks were run end to end on a sample of real Llama-3-8B outputs. This is what caught the COMET unpacking bug and the empty-translation bug before they reached Kaggle. The test scripts are in `tools/neural_test/`. The real model downloads and the GPU path could not be tested locally; they worked on Kaggle.

**The "UNEXPECTED" weight tables and the "unauthenticated HF Hub" warning in the logs are harmless**: they list unused masked-language-model head weights and a download rate-limit notice.

## 5. Results from the `03b` file (COMET complete; BERTScore only where a baseline exists)

Rescaled BERTScore (marked `*`) is averaged **only over the directions that have a baseline**, so these means are not over all 24 directions.

### 5.1 Per model, general suite

| Model | COMET | BERTScore* | BERTScore directions |
|---|---|---|---|
| qwen2.5-0.5b | 0.405 | -0.160 | 18/24 |
| qwen2.5-1.5b | 0.455 | 0.011 | 18/24 |
| qwen2.5-3b | 0.554 | 0.194 | 18/24 |
| olmo-1b | 0.355 | -0.375 | 18/24 |
| olmo2-1b | 0.613 | 0.378 | 18/24 |
| phi-3.5-mini | 0.449 | -0.094 | 18/24 |
| gemma-7b | 0.704 | 0.478 | 18/24 |
| gemma2-9b | 0.638 | 0.406 | 18/24 |
| llama3-8b | 0.581 | 0.318 | 17/24 |
| llama-3.1-8b | 0.778 | 0.543 | 18/24 |

### 5.2 Domains

| Model | Domain | COMET | BERTScore* | BERTScore directions |
|---|---|---|---|---|
| llama-3.1-8b | law | 0.744 | 0.456 | 5/8 |
| llama-3.1-8b | medical | 0.753 | 0.474 | 6/8 |
| llama-3.1-8b | literature | 0.602 | 0.453 | 2/6 |
| qwen-2.5-32b | law | 0.781 | 0.623 | 5/8 |
| qwen-2.5-32b | medical | 0.743 | 0.559 | 6/8 |
| qwen-2.5-32b | literature | 0.581 | 0.414 | 2/6 |

### 5.3 Table 1 (BERTScore and COMET), intra-family = de-en and en-de only

| Size | Family | BERTScore* ours | BERTScore paper | COMET ours | COMET paper |
|---|---|---|---|---|---|
| small | intra | 0.070 (n=10) | 0.346 | 0.510 (n=10) | 0.512 |
| small | cross | -0.104 (n=80) | 0.207 | 0.438 (n=110) | 0.407 |
| medium | intra | 0.502 (n=8) | 0.510 | 0.697 (n=8) | 0.662 |
| medium | cross | 0.430 (n=63) | 0.419 | 0.673 (n=88) | 0.574 |

Large-model rows are not possible (no large model was run).

### 5.4 Reading the results

- The ranking follows BLEU: larger models score higher; the small raw-mode models score lowest. Small-model BERTScore is near zero or negative (after rescaling, negative means less similar to the reference than the baseline).
- **Medium models match Table 1 closely** for BERTScore (0.502 vs 0.510 intra; 0.430 vs 0.419 cross). COMET is higher than the paper's.
- **Small models do not match Table 1** (BERTScore 0.070 and −0.104 against 0.346 and 0.207). A likely contributor, **not verified**: our small models run in raw mode and fill the 400-token limit (for example Qwen-0.5B hit it in about 90–99% of rows, OLMo-1B in all 500), so outputs are several times longer than the references. The paper's outputs look capped at about 256–300 tokens (SPEC §12). A second contributor: Table 1 is inconsistent with the paper's own Fig. 7 (SPEC §13). A test would be to cut these outputs to about 256 tokens and rescore.
- Domain COMET: Qwen-2.5-32B leads only in law; Llama-3.1-8B is equal or better in medical, so the larger model is not better everywhere.

## 6. What is still pending

1. **The completed BERTScore table.** `03c` ran successfully (log: `filled 79 | still missing 0`) and wrote `/kaggle/working/neural_metrics_complete.csv` on Kaggle. That file is **not yet in the repository**. When it is added, re-run the tables in section 5 and update this report and `REPRODUCTION_REPORT.md`.
2. **Do not average rescaled and raw-F1 BERTScore together.** Raw F1 (the 78 no-baseline directions: targets bn (10), el (2), gu (10), hr (2), kk (14), lt (10), pl (4), ro (2), ru (14), tr (10)) sits around 0.7–0.9, a different scale from the paper's rescaled values. Report them in a separate column.
3. COMET checkpoint choice is an assumption; the paper does not name one.

## 7. Files

- Notebooks: `translation_tangles/notebooks/03a_fast_metrics.ipynb`, `03b_bertscore_comet.ipynb`, `03c_bertscore_fill.ipynb` (sources in `notebooks/src/`). They supersede the older `03_metrics` notebook.
- Results: `translation_tangles/results/fast_metrics_<model>.json` (11 models) and `neural_metrics_step1b.csv` (COMET 284/284, BERTScore 205/284).
- Local test scripts: `translation_tangles/tools/neural_test/`.
