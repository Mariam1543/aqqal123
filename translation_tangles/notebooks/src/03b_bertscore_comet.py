# %% [markdown]
# # Step 1b — BERTScore and COMET (tested install for Kaggle's numpy 2 / transformers 5)
#
# Why earlier runs failed: `unbabel-comet` 2.2.7 pins numpy<2, transformers<5 and huggingface-hub<1,
# so a normal install downgraded half of Kaggle's environment and something broke each time.
# This notebook installs COMET and bert-score **without** their pins, keeps Kaggle's versions frozen,
# and patches one COMET function for transformers 5. The install, BERTScore and COMET
# (including `load_from_checkpoint`) were tested on a copy of this stack (torch 2.11, transformers 5.20.2, numpy 2).
#
# It is built not to stop early: each language / direction is scored inside its own try-block,
# errors are recorded in the table, and the CSV is saved after every step.
#
# **Kaggle settings:** GPU T4 x2, Internet On. Attach the dataset with the `<model>/<suite>/` folders.
# **Output:** `/kaggle/working/neural_metrics.csv` (model, suite, direction, bertscore, comet, errors).

# %%
import os, subprocess, sys, importlib.metadata as md
CONSTRAINTS = os.path.join(os.environ.get("TT_OUT", "/kaggle/working"), "tt_constraints.txt")
# Freeze the packages that COMET's pins would otherwise downgrade.
KEEP = ["numpy", "torch", "transformers", "huggingface-hub", "tokenizers", "protobuf", "pandas", "scipy"]
pins = []
for p in KEEP:
    try:
        pins.append(f"{p}=={md.version(p)}")
    except md.PackageNotFoundError:
        pass
open(CONSTRAINTS, "w").write("\n".join(pins) + "\n")
print("kept as installed:", pins)
pip = [sys.executable, "-m", "pip", "install", "-q"]
subprocess.run(pip + ["--no-deps", "unbabel-comet==2.2.7", "bert-score==0.3.13", "entmax", "jsonargparse==3.13.1"], check=True)
subprocess.run(pip + ["-c", CONSTRAINTS, "pytorch-lightning>=2.0,<3", "torchmetrics", "sacrebleu>=2,<3"], check=True)
for p in KEEP + ["unbabel-comet", "bert-score", "pytorch-lightning", "torchmetrics", "entmax"]:
    try:
        print(f"  {p} {md.version(p)}")
    except md.PackageNotFoundError:
        print(f"  {p} MISSING")
# pip prints warnings that unbabel-comet "requires numpy<2" etc. — expected: those pins are deliberately not applied.

# %%
import os
INPUT_DIR = os.environ.get("TT_INPUT", "/kaggle/input")
OUT_DIR = os.environ.get("TT_OUT", "/kaggle/working")
COMET_MODEL = "Unbabel/wmt22-comet-da"
SUITES = {"general", "literature", "medical", "law"}
# Only for offline testing; on Kaggle these are unset and the real models are used.
BERT_MODEL_OVERRIDE = os.environ.get("TT_BERT_MODEL")          # e.g. a local model folder
BERT_LAYERS_OVERRIDE = int(os.environ["TT_BERT_LAYERS"]) if os.environ.get("TT_BERT_LAYERS") else None
COMET_CKPT_OVERRIDE = os.environ.get("TT_COMET_CKPT")          # e.g. a local checkpoints/model.ckpt
import torch
GPUS = 1 if torch.cuda.is_available() else 0
print("GPU available:", bool(GPUS))

# %% [markdown]
# ## Patch COMET for transformers 5
# COMET 2.2.7 unpacks three values from the encoder with `return_dict=False`; transformers 5 returns two
# (the unused pooler output is dropped), which raises "not enough values to unpack". Read the output by name instead.

# %%
import comet.encoders.xlmr as _xlmr

def _xlmr_forward(self, input_ids, attention_mask, **kwargs):
    out = self.model(input_ids=input_ids, attention_mask=attention_mask,
                     output_hidden_states=True, return_dict=True)
    last = out.last_hidden_state
    return {"sentemb": last[:, 0, :], "wordemb": last,
            "all_layers": out.hidden_states, "attention_mask": attention_mask}

_xlmr.XLMREncoder.forward = _xlmr_forward

# %% [markdown]
# ## Load the outputs (same rules as Step 1: refusals out, chat preamble removed)

# %%
import glob, json, re, csv
from pathlib import Path
from collections import defaultdict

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

files = {}
for p in sorted(glob.glob(f"{INPUT_DIR}/**/*.jsonl", recursive=True)):
    parts = Path(p).parts
    if len(parts) < 3 or parts[-2] not in SUITES:
        continue
    with open(p, encoding="utf-8") as fh:
        first = fh.readline()
    if '"output"' not in first:          # skips source-data folders such as tt-dataset
        continue
    files[(parts[-3], parts[-2], parts[-1][:-6])] = p
print(len(files), "output files from", len({k[0] for k in files}), "models:", sorted({k[0] for k in files}))

segments = {}
for (model, suite, direction), path in sorted(files.items()):
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    use = [r for r in rows if not is_refusal(r["output"])]
    if use:
        segments[f"{model}|{suite}|{direction}"] = {
            "tgt": direction.split("-")[1],
            "src": [r["source"] for r in use],
            "mt": [scored_output(r) for r in use],
            "ref": [r["reference"] for r in use]}
print("directions to score:", len(segments))

results = {k: {"bertscore": "", "bertscore_rescaled": "", "comet": "", "error": ""} for k in segments}

def save():
    path = f"{OUT_DIR}/neural_metrics.csv"
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["model", "suite", "direction", "bertscore", "bertscore_rescaled", "comet", "error"])
        for k, r in sorted(results.items()):
            w.writerow(k.split("|") + [r["bertscore"], r["bertscore_rescaled"], r["comet"], r["error"]])
    return path

# %% [markdown]
# ## BERTScore (F1, rescaled with the baseline where one exists, else raw F1)

# %%
from bert_score import BERTScorer

def make_scorer(lang):
    if BERT_MODEL_OVERRIDE:
        s, resc = BERTScorer(model_type=BERT_MODEL_OVERRIDE, num_layers=BERT_LAYERS_OVERRIDE), False
    else:
        try:
            s, resc = BERTScorer(lang=lang, rescale_with_baseline=True), True
        except Exception as e:
            print(f"[{lang}] no rescale baseline ({type(e).__name__}); using raw F1")
            s, resc = BERTScorer(lang=lang), False
    s._tokenizer.model_max_length = min(s._tokenizer.model_max_length, 512)   # guard against unset limits
    return s, resc

by_tgt = defaultdict(list)
for k, s in segments.items():
    by_tgt[s["tgt"]].append(k)
for tgt, keys in sorted(by_tgt.items()):
    try:
        scorer, rescaled = make_scorer(tgt)
    except Exception as e:
        for k in keys:
            results[k]["error"] += f"bertscore load: {type(e).__name__}: {str(e)[:150]} "
        print(f"[{tgt}] BERTScore model failed to load: {e!r:.300}")
        continue
    for k in keys:
        try:
            s = segments[k]
            _, _, f1 = scorer.score(s["mt"], s["ref"], batch_size=64)
            results[k]["bertscore"] = round(f1.mean().item(), 6)
            results[k]["bertscore_rescaled"] = rescaled
        except Exception as e:
            results[k]["error"] += f"bertscore: {type(e).__name__}: {str(e)[:150]} "
    print(f"BERTScore done for target '{tgt}': {len(keys)} directions", flush=True)
    del scorer
    if GPUS:
        torch.cuda.empty_cache()
    save()

# %% [markdown]
# ## COMET (`Unbabel/wmt22-comet-da`)

# %%
from comet import download_model, load_from_checkpoint
try:
    ckpt = COMET_CKPT_OVERRIDE or download_model(COMET_MODEL)
    comet = load_from_checkpoint(ckpt)
    print("COMET model loaded:", ckpt)
except Exception as e:
    comet = None
    print(f"COMET model failed to load: {e!r:.500}")
    for k in results:
        results[k]["error"] += f"comet load: {type(e).__name__} "
if comet is not None:
    for i, (k, s) in enumerate(sorted(segments.items()), 1):
        try:
            data = [{"src": a, "mt": b, "ref": c} for a, b, c in zip(s["src"], s["mt"], s["ref"])]
            out = comet.predict(data, batch_size=64, gpus=GPUS, progress_bar=False)
            results[k]["comet"] = round(float(out.system_score), 6)
        except Exception as e:
            results[k]["error"] += f"comet: {type(e).__name__}: {str(e)[:150]} "
        if i % 10 == 0 or i == len(segments):
            save()
            print(f"COMET {i}/{len(segments)} directions", flush=True)

# %% [markdown]
# ## Summary

# %%
path = save()
n_b = sum(1 for r in results.values() if r["bertscore"] != "")
n_c = sum(1 for r in results.values() if r["comet"] != "")
n_err = sum(1 for r in results.values() if r["error"])
print(f"saved {path}: {len(results)} directions | BERTScore {n_b} | COMET {n_c} | rows with errors {n_err}")
for k, r in sorted(results.items()):
    if r["error"]:
        print("  error:", k, r["error"][:200])
