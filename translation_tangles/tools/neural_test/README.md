# Local test of the BERTScore and COMET notebooks

These scripts were used to test `03b_bertscore_comet` and `03c_bertscore_fill` before running them on Kaggle.

1. Build a virtual environment with the same versions as Kaggle: Python 3.13, torch 2.11.0, transformers 5.20.2, numpy 2.x, pandas, scipy, sentencepiece (see `tt_constraints.txt` in the Kaggle output).
2. `functest.py <work_dir>` builds a tiny BERT and a tiny XLM-R model, then checks that BERTScore, COMET `predict`, and COMET `load_from_checkpoint` all work, including the transformers-5 patch for COMET's encoder.
3. The notebooks read their input and output folders from the environment variables `TT_INPUT` and `TT_OUT`, and accept `TT_BERT_MODEL`, `TT_BERT_LAYERS` and `TT_COMET_CKPT` for a local model, so the whole notebook can be run on a small sample of real outputs without Hugging Face access.

What this does not test: downloading the real models and running on a GPU.
