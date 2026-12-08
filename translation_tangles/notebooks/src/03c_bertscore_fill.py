# %% [markdown]
# # Step 1c — fill in the missing BERTScore values (79 directions)
#
# Step 1b scored COMET for all 284 directions and BERTScore for 205. The other 79 failed for two reasons:
# - **No rescaling baseline** for the target language (bn, gu, kk, lt, ru, tr, el, pl, ro, hr): bert-score only
#   raises this when scoring, so the fallback to raw F1 never ran. Here those get **raw F1** (`bertscore_rescaled` = False),
#   as the spec decided (SPEC §11).
# - **One empty translation** (llama3-8b en-zh): bert-score calls a tokenizer method that transformers 5 removed.
#   Patched below; an empty translation scores F1 = 0, as bert-score intends.
#
# Tested on a copy of this Kaggle stack before sending (transformers 5.20.2, numpy 2, torch 2.11).
#
# **Kaggle settings:** GPU T4 x2, Internet On.
# **Inputs:** (1) the same output dataset (`<model>/<suite>/` folders), (2) the `neural_metrics.csv` from Step 1b.
# **Output:** `/kaggle/working/neural_metrics_complete.csv`.

# %%
import os, subprocess, sys
try:
    import bert_score  # noqa: F401
except ImportError:
    # --no-deps: bert-score's own dependencies (torch, transformers, pandas, ...) are already on Kaggle
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-deps", "bert-score==0.3.13"], check=True)

# %%
INPUT_DIR = os.environ.get("TT_INPUT", "/kaggle/input")
OUT_DIR = os.environ.get("TT_OUT", "/kaggle/working")
SUITES = {"general", "literature", "medical", "law"}
BERT_MODEL_OVERRIDE = os.environ.get("TT_BERT_MODEL")           # offline testing only; unset on Kaggle
BERT_LAYERS_OVERRIDE = int(os.environ["TT_BERT_LAYERS"]) if os.environ.get("TT_BERT_LAYERS") else None

# %% [markdown]
# ## Patch: empty translations under transformers 5

# %%
import bert_score.utils as _bu
_orig_sent_encode = _bu.sent_encode

def _sent_encode(tokenizer, sent):
    if sent.strip() == "":
        return tokenizer.encode("", add_special_tokens=True)   # [CLS] [SEP], what the removed method returned
    return _orig_sent_encode(tokenizer, sent)

_bu.sent_encode = _sent_encode

# %% [markdown]
# ## Which directions are missing

# %%
import csv, glob, json, re
from pathlib import Path
from collections import defaultdict

prev = sorted(glob.glob(f"{INPUT_DIR}/**/neural_metrics.csv", recursive=True))
assert prev, "Attach the neural_metrics.csv from Step 1b as an input"
rows = list(csv.DictReader(open(prev[0], encoding="utf-8")))
missing = {f'{r["model"]}|{r["suite"]}|{r["direction"]}' for r in rows if r["bertscore"] == ""}
print(f"{prev[0]}: {len(rows)} rows, {len(missing)} without BERTScore")

# %% [markdown]
# ## Load those outputs (same rules as Step 1: refusals out, chat preamble removed)

# %%
PREAMBLE = re.compile(r"^\s*(sure[,!.]?\s*)?(here\s+is|here's|this\s+is)\b[^\n]{0,120}?"
                      r"(translation|translated)[^\n]*:\s*\n+", re.I)
CANT = r"(can(no|')t|cannot|am unable to|'m unable to|won'?t|am not able to|'m not able to|must decline to)"
TASK = r"(provide|translate|help|assist|fulfil|comply|complete|create|generate|do that|process|produce)"
REFUSAL = [re.compile(rf"^\W*(i'?m|i am) sorry\b.{{0,80}}\b(i )?{CANT}", re.I | re.S),
           re.compile(rf"^\W*sorry,? (but )?i {CANT}", re.I),
           re.compile(rf"^\W*i {CANT} {TASK}\b", re.I),
           re.compile(r"^\W*(as an ai\b|i apologi[sz]e,? but)", re.I)]

def is_refusal(text):
    head = text.strip()[:200]
    return not head or any(p.match(head) for p in REFUSAL)

def scored_output(row):
    text = row["output"]
    if row.get("prompt_mode", "chat") == "chat":
        text = PREAMBLE.sub("", text, count=1).strip()
        if len(text) > 1 and text[0] in "\"“" and text[-1] in "\"”":
            text = text[1:-1].strip()
    return text

segments = {}
for p in sorted(glob.glob(f"{INPUT_DIR}/**/*.jsonl", recursive=True)):
    parts = Path(p).parts
    if len(parts) < 3 or parts[-2] not in SUITES:
        continue
    key = f"{parts[-3]}|{parts[-2]}|{parts[-1][:-6]}"
    if key not in missing or key in segments:
        continue
    with open(p, encoding="utf-8") as fh:
        first = fh.readline()
    if '"output"' not in first:
        continue
    data = [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    use = [r for r in data if not is_refusal(r["output"])]
    segments[key] = {"tgt": key.split("|")[2].split("-")[1],
                     "mt": [scored_output(r) for r in use], "ref": [r["reference"] for r in use]}
print("found outputs for", len(segments), "of", len(missing), "missing directions")

# %% [markdown]
# ## BERTScore: rescaled where a baseline exists, raw F1 otherwise

# %%
import torch
from bert_score import BERTScorer

def make_scorer(lang):
    kw = dict(model_type=BERT_MODEL_OVERRIDE, num_layers=BERT_LAYERS_OVERRIDE) if BERT_MODEL_OVERRIDE else {}
    s = BERTScorer(lang=lang, rescale_with_baseline=True, **kw)
    s._tokenizer.model_max_length = min(s._tokenizer.model_max_length, 512)
    try:
        s.score(["test"], ["test"])          # the baseline is only loaded when scoring
        return s, True
    except ValueError as e:
        if "Baseline not Found" not in str(e):
            raise
        print(f"[{lang}] no rescaling baseline -> raw F1")
        s = BERTScorer(lang=lang, rescale_with_baseline=False, **kw)
        s._tokenizer.model_max_length = min(s._tokenizer.model_max_length, 512)
        return s, False

filled = {}
by_tgt = defaultdict(list)
for k, s in segments.items():
    by_tgt[s["tgt"]].append(k)
for tgt, keys in sorted(by_tgt.items()):
    try:
        scorer, rescaled = make_scorer(tgt)
    except Exception as e:
        print(f"[{tgt}] could not load BERTScore model: {e!r:.300}")
        continue
    for k in keys:
        try:
            _, _, f1 = scorer.score(segments[k]["mt"], segments[k]["ref"], batch_size=64)
            filled[k] = (round(f1.mean().item(), 6), rescaled)
        except Exception as e:
            print(f"  {k}: {type(e).__name__}: {str(e)[:200]}")
    print(f"[{tgt}] done: {len(keys)} directions (rescaled={rescaled})", flush=True)
    del scorer
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

# %% [markdown]
# ## Save the completed table

# %%
for r in rows:
    k = f'{r["model"]}|{r["suite"]}|{r["direction"]}'
    if k in filled:
        r["bertscore"], r["bertscore_rescaled"] = filled[k]
        r["error"] = ""
out = f"{OUT_DIR}/neural_metrics_complete.csv"
with open(out, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
still = [r for r in rows if r["bertscore"] == ""]
print(f"saved {out}: filled {len(filled)} | still missing {len(still)}")
for r in still:
    print("  missing:", r["model"], r["suite"], r["direction"], r["error"][:150])
