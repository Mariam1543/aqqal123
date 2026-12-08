# %% [markdown]
# # 03a — Fast translation metrics (Translation Tangles reproduction)
#
# Scores every model output with the paper's quick metrics (Sec. 4.4, App. F): BLEU, chrF, TER
# (sacrebleu, corpus level), WER, CER (jiwer, corpus level) and ROUGE-1/2/L (rouge-score, mean F1).
# BERTScore and COMET are in `03b_bertscore_comet` and `03c_bertscore_fill`.
#
# Refusals ("I'm sorry, I can't…") and empty outputs are **excluded** before scoring, as the
# paper does (Sec. 6.4); how many were dropped is kept in the table.
#
# For every metric a second column set with the suffix `_first` scores only the first line of each answer
# (the translation without the notes some models append). The headline columns score the answer as generated.
#
# **Kaggle settings:** no GPU needed. Internet On (for the pip install).
# **Inputs:** attach a Kaggle dataset that contains the `<model>/<suite>/<src>-<tgt>.jsonl` folders
# (for example the unzipped `outputs_<model>.zip` files, one folder per model). Source-data folders such as the
# TT dataset are ignored. Attach an earlier `metrics.csv` too and only new directions are scored.
#
# Run time: about 75 minutes for 284 directions. Output: `/kaggle/working/metrics.csv`.

# %%
import subprocess, sys
# Light packages only; none of them changes numpy or pandas.
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "sacrebleu", "jiwer", "rouge-score"], check=True)

# %%
import glob, json, re
from collections import defaultdict
from pathlib import Path
import pandas as pd
import sacrebleu, jiwer
from rouge_score import rouge_scorer

# One file per (model, suite, direction); later copies of the same file win
files = {}
SUITES = {"general", "literature", "medical", "law"}
cands = (glob.glob("/kaggle/input/**/*.jsonl", recursive=True)
         + glob.glob("/kaggle/working/outputs/*/*/*.jsonl"))
for p in sorted(cands):
    parts = Path(p).parts
    # accept <model>/<suite>/<dir>.jsonl at any depth (zip layout) or outputs/<model>/<suite>/...
    if len(parts) < 3 or parts[-2] not in SUITES or not parts[-1].endswith(".jsonl") or "-" not in parts[-1]:
        continue
    model, suite, name = parts[-3], parts[-2], parts[-1]
    # only model OUTPUT files: source/reference data (e.g. the tt-dataset folder) has no "output" field
    with open(p, encoding="utf-8") as fh:
        first = fh.readline()
    if not first.strip() or '"output"' not in first:
        continue
    files[(model, suite, name[:-6])] = p
print(len(files), "output files from", len({k[0] for k in files}), "models:", sorted({k[0] for k in files}))

done = set()
prev = glob.glob("/kaggle/input/**/metrics.csv", recursive=True)
old = pd.read_csv(prev[0]) if prev else pd.DataFrame()
if len(old):
    done = set(zip(old.model, old.suite, old.direction))
    print("Already scored:", len(done))
todo = {k: v for k, v in files.items() if k not in done}
print("To score:", len(todo))

# %% [markdown]
# ## Chat preamble, refusal filter
#
# Chat-mode models often open with a line like "Sure, here is the translation:" before the
# translation. The paper's chat outputs show no such opener (App. E: Gemma-2-9B's output starts
# with the translation and keeps its trailing remark), and with the opener left in, Gemma-7B scores
# far below the paper (de-en BLEU 25.5 vs 32.7; stripped: 33.2). So for **chat-mode** rows only, one
# leading "Sure / Here is … translation …:" line and quotes wrapping the whole answer are removed.
# Trailing remarks are kept. Raw-mode rows are scored exactly as generated.
#
# **Refusals**
#
# A row is dropped when the output is empty or opens with a refusal / safety disclaimer
# instead of a translation (the paper's App. E example is "I'm sorry, I can't provide a direct
# translation…"). Only the start of the output is checked, so a translation that merely
# contains "sorry" is kept.

# %%
CANT = r"(can(no|')t|cannot|am unable to|'m unable to|won'?t|am not able to|'m not able to|must decline to)"
TASK = r"(provide|translate|help|assist|fulfil|comply|complete|create|generate|do that|process|produce)"
REFUSAL = [
    re.compile(rf"^\W*(i'?m|i am) sorry\b.{{0,80}}\b(i )?{CANT}", re.I | re.S),     # "I'm sorry, but I can't ..."
    re.compile(rf"^\W*sorry,? (but )?i {CANT}", re.I),
    re.compile(rf"^\W*i {CANT} {TASK}\b", re.I),                                  # "I cannot translate ..."
    re.compile(r"^\W*(as an ai\b|i apologi[sz]e,? but)", re.I),
]

def is_refusal(text):
    head = text.strip()[:200]
    return not head or any(p.match(head) for p in REFUSAL)

PREAMBLE = re.compile(r"^\s*(sure[,!.]?\s*)?(here\s+is|here's|this\s+is)\b[^\n]{0,120}?"
                      r"(translation|translated)[^\n]*:\s*\n+", re.I)

def strip_preamble(text):
    text = PREAMBLE.sub("", text, count=1).strip()
    if len(text) > 1 and text[0] in "\"“" and text[-1] in "\"”":
        text = text[1:-1].strip()
    return text

def scored_output(row):
    """The text that is scored: chat-mode preamble removed, raw-mode untouched."""
    return strip_preamble(row["output"]) if row.get("prompt_mode", "chat") == "chat" else row["output"]

# %% [markdown]
# ## Fast metrics
#
# BLEU uses sacrebleu's `zh` tokenizer for Chinese targets and `13a` otherwise.
# ROUGE uses rouge-score's default tokenizer, which keeps only Latin letters and digits, so
# targets in other scripts score near 0 — the paper's tables show exactly this (e.g. en→kk
# ROUGE ≈ 0.01, Figs. 13–18), so it is kept for comparability.

# %%
rouge = rouge_scorer.RougeScorer(["rouge1", "rouge2", "rougeL"], use_stemmer=False)

def fast_metrics(hyps, refs, tgt):
    tok = "zh" if tgt == "zh" else "13a"
    r = [rouge.score(ref, hyp) for hyp, ref in zip(hyps, refs)]
    return {
        "bleu": sacrebleu.corpus_bleu(hyps, [refs], tokenize=tok).score,
        "chrf": sacrebleu.corpus_chrf(hyps, [refs]).score,
        "ter": sacrebleu.corpus_ter(hyps, [refs]).score,
        "wer": jiwer.wer(refs, hyps),
        "cer": jiwer.cer(refs, hyps),
        "rouge1": sum(x["rouge1"].fmeasure for x in r) / len(r),
        "rouge2": sum(x["rouge2"].fmeasure for x in r) / len(r),
        "rougeL": sum(x["rougeL"].fmeasure for x in r) / len(r),
    }

def first_paragraph(text):
    """Translation-only view: the first non-empty line. Chat models often add notes, repeat the
    sentence or append "Let me know..." after the translation (see SPEC §16, §17)."""
    parts = re.split(r"\n\s*\n|\n", text.strip(), maxsplit=1)
    return parts[0].strip()

rows, kept = [], {}
for (model, suite, direction), path in sorted(todo.items()):
    data = [json.loads(l) for l in open(path, encoding="utf-8")]
    use = [d for d in data if not is_refusal(d["output"])]
    for d in use:
        d["scored"] = scored_output(d)
    src, tgt = direction.split("-")
    row = {"model": model, "suite": suite, "direction": direction, "src": src, "tgt": tgt,
           "n_total": len(data), "n_refused": len(data) - len(use),
           "n_truncated_input": sum(d.get("truncated", False) for d in data),
           "n_hit_max_tokens": sum(d.get("finish_reason") == "length" for d in data),
           "backend": data[0].get("backend") if data else None}
    if use:
        row.update(fast_metrics([d["scored"] for d in use], [d["reference"] for d in use], tgt))
    row["n_preamble_stripped"] = sum(d["scored"] != d["output"] for d in use)
    if use:   # secondary view: translation only (first line); the headline columns above stay as generated
        row.update({k + "_first": v for k, v in
                    fast_metrics([first_paragraph(d["scored"]) for d in use], [d["reference"] for d in use], tgt).items()})
    rows.append(row)
    kept[(model, suite, direction)] = use
    print(f"{model:24s} {suite:10s} {direction}: BLEU {row.get('bleu', float('nan')):6.2f}  "
          f"refused {row['n_refused']}")
df = pd.DataFrame(rows)

# %% [markdown]
# ## Save

# %%
out = pd.concat([old, df], ignore_index=True) if len(old) else df
out.to_csv("/kaggle/working/metrics.csv", index=False)
print(out.groupby(["model", "suite"]).size().rename("directions"))
show = [c for c in ["model", "suite", "direction", "bleu", "chrf", "bertscore", "comet", "n_refused"] if c in out]
print(out[show].round(3).to_string(max_rows=60))
