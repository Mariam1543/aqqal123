# Agreement-Gated Visual Adjudication for Long Visual Document Question Answering

Code, saved results and paper for **gated visual adjudication**, an extension of
[DocLens](https://github.com/dwzhu-pku/DocLens) (Zhu et al., ACL 2026) that changes only its last step.

DocLens samples eight candidate answers and always asks a text-only Adjudicator to choose one. We add

1. an **agreement gate**: when all eight sampled answers agree, the majority answer is returned and the Adjudicator is skipped;
2. a **visual Adjudicator**: when the answers disagree, the judge reads the evidence pages and cropped tables and figures, not only the text of the candidates.

No training is needed, and the Lens Module and the Answer Sampler are unchanged.

## Results (Qwen3-VL-8B, 200 random MMLongBench-Doc questions, seed 0, 2 x T4)

| System | Adjudicator calls | Accuracy (%) |
|---|---|---|
| Vanilla (screenshots) | – | 40.9 |
| Screenshots + OCR | – | 37.3 |
| Majority vote of 8 answers | 0% | 54.8 |
| DocLens (text-only Adjudicator, always) | 100% | 56.3 |
| Gate + text-only Adjudicator | 52% | 56.3 |
| **Gate + visual Adjudicator (ours)** | **52%** | **57.3** |

The gain over DocLens is +1.0 point (95% paired-bootstrap CI -2.5 to +4.5), so it is **not statistically significant** on 200 questions. It is concentrated on table (+5.0) and figure (+2.0) questions, and the method costs 6.7% more tokens. See the paper for the full analysis.

## Layout

| Path | Content |
|---|---|
| `notebooks/01_vanilla_qwen3vl8b.ipynb` | Baseline: Qwen3-VL-8B with page screenshots |
| `notebooks/02_ocr_qwen3vl8b.ipynb` | Baseline: screenshots + OCR text |
| `notebooks/03_doclens_qwen3vl8b.ipynb` | DocLens reproduction with a local vLLM server |
| `notebooks/04_agreement_gated_visual_adjudication.ipynb` | Our method, run on top of the DocLens run |
| `notebooks/05_extra_questions_gated_visual_adjudication.ipynb` | Evaluation on further questions (planned, no results yet) |
| `cdc/` | Python package: local Qwen client, DocLens processor, visual Adjudicator |
| `run_cdc.py` | Entry point (modes `vanilla`, `vanilla_ocr`, `doclens`, `visual_adj`, ...) |
| `scripts/analyze_gate.py` | Gate analysis: accuracy, over-correction, fix rate, thresholds, paired bootstrap |
| `scripts/report_visual_adj.py` | Report for the visual Adjudicator run |
| `results/` | Saved DocLens answers for the 200 questions and the gate report |
| `paper/` | LaTeX source (`main.tex`, `sections/`, `figures/`) |
| `tests/` | Offline tests with a fake LLM |
| `archive/degradation_check/` | An earlier idea (a page-quality check before the Reasoning Module) that we dropped; kept for reference |

The Python package keeps the internal name `cdc` for historical reasons.

## Reproduce

The notebooks run on Kaggle (GPU T4 x2, internet on). Each one clones this repository and DocLens, serves Qwen3-VL-8B with vLLM and writes its results to `/kaggle/working`. Run 01 to 03 for the baselines, then 04 for our method. To re-check the numbers above without a GPU:

```bash
pip install numpy
python scripts/analyze_gate.py results/qwen_doclens_original.jsonl --out gate_report.md
```

To rebuild the paper figures and the PDF: `python paper/figures/make_figures.py` (in `paper/figures`), then `pdflatex`/`bibtex` on `paper/main.tex`.

## Note on the data

`results/qwen_doclens_original.jsonl` holds the saved DocLens run (sampled answers, scores, tokens). The raw output file of the visual Adjudicator run (57.3) is not in this repository yet; add it to `results/` so that the whole table can be re-checked.
