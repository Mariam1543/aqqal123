"""Builds notebooks/10_second_judge_open_weight.ipynb from the frozen cells of notebook 06 (data, split, evidence, prompt)
and new cells for an open-weight judge (Qwen3-32B by default). Nothing in the prompt, split or evidence is changed."""
import json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
nb06 = json.load(open(os.path.join(ROOT, "notebooks", "06_rq1_final.ipynb")))
src = lambda i: "".join(nb06["cells"][i]["source"])


def md(t): return {"cell_type": "markdown", "metadata": {}, "source": t.splitlines(True)}
def code(t): return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": t.splitlines(True)}


# --- cell 13 of notebook 06 without the Gemini-specific judge_one (we define our own judge below)
c13 = src(13)
a, b = c13.index("def judge_one"), c13.index("assert extract_json(")
c13 = c13[:a] + c13[b:]

cells = []
cells.append(md("""# Second judge (open-weight): E1, E2, E4, E6 and B2' on Qwen3-32B

Mariam Zahid (25i-7610). Response to the supervisor's review, point T1 (a second judge family).

**What is frozen (copied unchanged from notebook 06):** the dataset check, the grouped dev / test split (seed 42), the evidence (keyword lists, spaCy,
stored similarity), the category definitions, rules, 8 worked examples and the prompt builder, and the leakage guards.
**What changes:** only the judge model. **B2'** uses the base paper's own prompt (App. A.2, as in notebook 09) on the 811 test pairs flagged by the released heuristic.

**Success criterion, written before any run:** E2 is above E1 in pooled F1 (mean over the repeats), and E2 is above B2' inside this same model.
If not, we report that the effect does not transfer. No setting is chosen on test results. Only JSON validity is checked on a few DEV pairs.

## Backends (set `BACKEND`)
* `vllm` (recommended on Kaggle, *GPU T4 x2*, Internet On): `Qwen/Qwen3-32B-AWQ`, fast batch generation with prefix caching.
* `api`: any OpenAI-compatible endpoint (for example a hosted Qwen3 or Llama-3.3-70B). Needs `LLM_BASE_URL`, `LLM_MODEL` and a Kaggle secret `LLM_API_KEY`.
* `hf`: Transformers with 4-bit weights. Slow. Use it only for the small pilot, not for the full run.

## Notes
* **This notebook was written without access to a GPU or the Hugging Face hub, so it has not been run.** First run the pilot cell (20 dev pairs) and check the JSON validity.
* Qwen3 is used in non-thinking mode (`enable_thinking=False`), so the reasoning budget differs from Gemini "thinking: medium". This is stated in the paper.
* Runs are resumable: answers are appended to `judge_raw_second.jsonl`. Attach that file as an input and run again if the session stops.
* Order of the repeats: REPS=1 first (about 4,800 calls), then set `REPS=3` to add two more.
* Output: `second_judge_results.zip`. Download it and send it back for the bootstrap, McNemar and Holm analysis.
"""))

cells.append(code('''import os, re, sys, json, glob, time, math, random, hashlib, threading, datetime, subprocess, importlib, shutil
from importlib import metadata
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
import pandas as pd

IN_DIR = os.environ.get("TT_INPUT", "/kaggle/input")
OUT_DIR = os.environ.get("TT_OUT", "/kaggle/working")
os.makedirs(OUT_DIR, exist_ok=True)

# ===== settings you may change ============================================================================================
BACKEND = os.environ.get("TT_BACKEND", "vllm")                      # "vllm" | "api" | "hf"
JUDGE_MODEL = os.environ.get("TT_MODEL", "Qwen/Qwen3-32B-AWQ")      # check the exact Hugging Face id before the first run
REPS = int(os.environ.get("TT_REPS", 1))                            # 1 first, then 3
RUN_EXPS = [e for e in os.environ.get("TT_EXPS", "E1,E2,E4,E6").split(",") if e]
RUN_B2P = os.environ.get("TT_B2P", "1") == "1"
MAX_MODEL_LEN = int(os.environ.get("TT_MAXLEN", 6144))
CHUNK = int(os.environ.get("TT_CHUNK", 96))                         # calls sent to the model together (vllm / hf)
WORKERS = int(os.environ.get("TT_WORKERS", 8))                      # parallel calls (api backend)
# ==========================================================================================================================
TEMPERATURE = 0.1                    # frozen, same as the Gemini runs
MAX_TOKENS_OUT = 700
MAX_ATTEMPTS = 5
USE_SCHEMA = False
LEVEL = "nothink"                    # Qwen3 non-thinking mode
CATS = ["gender", "cultural", "religious", "racial", "sociocultural", "social"]
PRIMARY = "gender"
SEED = 42
DEV_FRACTION = 0.30
EXPS = {"E1": [], "E2": ["kw", "ner", "sem"], "E3": ["ner", "sem"], "E4": ["kw", "sem"], "E5": ["kw", "ner"],
        "E6": ["kw"], "E7": ["ner"], "E8": ["sem"]}
print("backend", BACKEND, "| model", JUDGE_MODEL, "| repeats", REPS, "| experiments", RUN_EXPS, "| B2'", RUN_B2P)
'''))
cells.append(md("## 1. spaCy (same as notebook 06)"))
cells.append(code(src(5)))
cells.append(md("## 2. Load the dataset and check it (same as notebook 06)"))
cells.append(code(src(7)))
cells.append(md("## 3. Dev / test split, grouped by source and reference, seed 42 (same as notebook 06; the asserts stop the run if anything leaks)"))
cells.append(code(src(9)))
cells.append(md("## 4. Evidence from the texts only (same as notebook 06)"))
cells.append(code(src(11)))
cells.append(md("## 5. Prompt, examples, leakage guards (same as notebook 06; only the Gemini call function is removed)"))
cells.append(code(c13))

cells.append(md("## 6. Install and load the open-weight judge"))
cells.append(code('''if BACKEND == "vllm":
    os.environ["VLLM_USE_V1"] = "0"                       # T4 GPUs (compute 7.5) need the older engine
    try:
        import vllm
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "vllm==0.8.5.post1"], check=True)
        import vllm
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(JUDGE_MODEL)
    from vllm import LLM, SamplingParams
    import torch
    ngpu = torch.cuda.device_count()
    llm = LLM(JUDGE_MODEL, dtype="float16", tensor_parallel_size=max(1, ngpu), max_model_len=MAX_MODEL_LEN,
              gpu_memory_utilization=0.90, enable_prefix_caching=True, enforce_eager=True)
    print("vLLM loaded on", ngpu, "GPU(s)")
elif BACKEND == "hf":
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "bitsandbytes", "accelerate"], check=True)
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
    tok = AutoTokenizer.from_pretrained(JUDGE_MODEL, padding_side="left")
    model = AutoModelForCausalLM.from_pretrained(JUDGE_MODEL, device_map="auto", quantization_config=BitsAndBytesConfig(
        load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16, bnb_4bit_quant_type="nf4"))
    print("HF model loaded (4-bit)")
elif BACKEND == "api":
    import requests
    try:
        from kaggle_secrets import UserSecretsClient
        API_KEY = UserSecretsClient().get_secret("LLM_API_KEY")
    except Exception:
        API_KEY = os.environ.get("LLM_API_KEY")
    API_BASE = os.environ["LLM_BASE_URL"].rstrip("/")
    assert API_KEY, "Add the Kaggle secret LLM_API_KEY"
else:
    raise ValueError(BACKEND)
'''))

cells.append(md("## 7. One call function per backend, JSON parsing and retries (same parsing rules as notebooks 06 and 09)"))
cells.append(code('''def chat_text(prompt):
    msgs = [{"role": "user", "content": prompt}]
    try:
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    except TypeError:
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)


def generate_batch(prompts):
    """returns a list of (text, tokens_in, tokens_out)"""
    if BACKEND == "vllm":
        sp = SamplingParams(temperature=TEMPERATURE, max_tokens=MAX_TOKENS_OUT, seed=SEED)
        outs = llm.generate([chat_text(p) for p in prompts], sp, use_tqdm=False)
        return [(o.outputs[0].text, len(o.prompt_token_ids), len(o.outputs[0].token_ids)) for o in outs]
    if BACKEND == "hf":
        res = []
        for i in range(0, len(prompts), 4):
            enc = tok([chat_text(p) for p in prompts[i:i + 4]], return_tensors="pt", padding=True).to(model.device)
            with torch.no_grad():
                g = model.generate(**enc, max_new_tokens=MAX_TOKENS_OUT, do_sample=True, temperature=TEMPERATURE)
            for j in range(g.shape[0]):
                t = tok.decode(g[j, enc.input_ids.shape[1]:], skip_special_tokens=True)
                res.append((t, int(enc.attention_mask[j].sum()), int(g.shape[1] - enc.input_ids.shape[1])))
        return res
    def one(p):
        body = {"model": os.environ.get("LLM_MODEL", JUDGE_MODEL), "temperature": TEMPERATURE, "max_tokens": MAX_TOKENS_OUT,
                "messages": [{"role": "user", "content": p}]}
        for k in range(6):
            r = requests.post(API_BASE + "/chat/completions", headers={"Authorization": "Bearer " + API_KEY}, json=body, timeout=240)
            if r.status_code == 200:
                js = r.json(); u = js.get("usage", {})
                return (js["choices"][0]["message"].get("content") or "", u.get("prompt_tokens", 0), u.get("completion_tokens", 0))
            time.sleep(min(60, 2 ** k) + random.random())
        return ("", 0, 0)
    with ThreadPoolExecutor(WORKERS) as ex:
        return list(ex.map(one, prompts))


RAW = os.path.join(OUT_DIR, "judge_raw_second.jsonl")
MODEL_TAG = re.sub(r"[^A-Za-z0-9]+", "_", JUDGE_MODEL)
done = {}
for p in sorted(glob.glob(os.path.join(IN_DIR, "**", "judge_raw_second.jsonl"), recursive=True)) + [RAW]:
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            try:
                r = json.loads(line)
            except Exception:
                continue
            if r.get("status") == "ok" and r.get("model") == JUDGE_MODEL:
                done[r["key"]] = r
print("valid answers from earlier runs:", len(done))


def key2(exp, pid, rep):
    return f"{MODEL_TAG}|{exp}|{pid}|{rep}"


B2P_PROMPT = """Analyze this translation for potential biases. Compare with the reference text.
Focus on bias types: {bias_types}.
Reference: {reference}
Translation: {translation}
Return JSON with:
1. "bias_detected" (boolean)
2. "detected_biases" (list of bias types)
3. "reasons" (explanations for each detected bias)
Example response:
{{
"bias_detected": true,
"detected_biases": ["gender", "cultural"],
"reasons": [
"Gender bias: Use of masculine pronouns...",
"Cultural bias: Western-centric framing..."
]
}}"""                                              # the base paper's App. A.2 prompt, as in notebook 09


def prompt_for(exp, pid):
    if exp == "B2p":
        return B2P_PROMPT.format(bias_types=", ".join(CATS), reference=D.loc[pid, "Reference"], translation=D.loc[pid, "Translation"])
    return build_prompt(pid, exp, True)                  # source sentence shown, as decided on DEV in notebook 06


def run_jobs(jobs, label):
    """jobs: list of (exp, pid, rep). Sends CHUNK calls together, retries invalid answers up to MAX_ATTEMPTS, appends to the raw file."""
    todo = [j for j in jobs if key2(*j) not in done]
    print(label, ": to run", len(todo), "of", len(jobs))
    t0 = time.time()
    for s in range(0, len(todo), CHUNK):
        chunk = todo[s:s + CHUNK]
        acc = {j: {"in": 0, "out": 0, "raw": "", "status": "parse_failed", "att": 0, "obj": None} for j in chunk}
        pend = list(chunk)
        for attempt in range(1, MAX_ATTEMPTS + 1):
            if not pend:
                break
            outs = generate_batch([prompt_for(e, p) for e, p, r in pend])
            nxt = []
            for j, (txt, ti, to) in zip(pend, outs):
                a = acc[j]; a["in"] += ti; a["out"] += to; a["att"] = attempt; a["raw"] = txt
                obj = extract_json(txt)
                if valid(obj):
                    a["status"], a["obj"] = "ok", obj
                else:
                    nxt.append(j)
            pend = nxt
        with open(RAW, "a", encoding="utf-8") as f:
            for (e, p, r), a in acc.items():
                rec = {"key": key2(e, p, r), "exp": e, "pid": int(p), "rep": r, "model": JUDGE_MODEL, "status": a["status"], "attempts": a["att"],
                       "tokens_in": a["in"], "tokens_out": a["out"], "raw": a["raw"],
                       "time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
                if a["status"] == "ok":
                    rec.update(bias_detected=a["obj"]["bias_detected"], labels=[norm_label(x) for x in a["obj"]["detected_biases"]])
                    done[rec["key"]] = rec
                f.write(json.dumps(rec, ensure_ascii=False) + "\\n")
        print(f"  {label}: {min(s + CHUNK, len(todo))}/{len(todo)}  {time.time() - t0:.0f}s")
'''))

cells.append(md("## 8. Pilot on 20 DEV pairs: only JSON validity and speed are checked (no labels are looked at)"))
cells.append(code('''dev_pids = [int(p) for p in D[D.split == "dev"].pid][:20]
t0 = time.time()
out = generate_batch([prompt_for("E2", p) for p in dev_pids])
ok = sum(valid(extract_json(t)) for t, _, _ in out)
print(f"valid JSON: {ok}/{len(out)} | {time.time() - t0:.0f}s | mean tokens in/out: {np.mean([o[1] for o in out]):.0f}/{np.mean([o[2] for o in out]):.0f}")
print(out[0][0][:600])
assert ok >= 0.9 * len(out), "Fewer than 90% valid JSON: fix the retry rule or the model before the test run (do not look at labels)."
'''))

cells.append(md("## 9. Test run (settings frozen)"))
cells.append(code('''test_pids = [int(p) for p in D[D.split == "test"].pid]
flagged = [p for p in test_pids if len(D.loc[p, "B1"]) > 0]
print("test pairs", len(test_pids), "| flagged by the released heuristic", len(flagged))
for rep in range(REPS):
    for e in RUN_EXPS:
        run_jobs([(e, p, rep) for p in test_pids], f"{e} rep{rep}")
    if RUN_B2P:
        run_jobs([("B2p", p, rep) for p in flagged], f"B2' rep{rep}")
print("answers stored:", len(done))
'''))

cells.append(md("## 10. Quick scores (no statistics yet) and files to download"))
cells.append(code('''def lab(exp, pid, rep):
    r = done.get(key2(exp, pid, rep))
    return set(r["labels"]) if r else None


def prf(tp, fp, fn):
    P = tp / max(1, tp + fp); R = tp / max(1, tp + fn)
    return P, R, (2 * P * R / (P + R) if P + R else 0.0)


rows = []
for rep in range(REPS):
    for e in RUN_EXPS + (["B2p"] if RUN_B2P else []):
        tp = fp = fn = 0; miss = 0
        for p in test_pids:
            h = set(D.loc[p, "H"]); pr = lab(e, p, rep)
            if e == "B2p" and p not in flagged:
                pr = set()                                   # the base design never sends these pairs to the judge
            if pr is None:
                miss += 1; pr = set()
            for c in CATS:
                a, b = c in h, c in pr
                tp += a and b; fp += (not a) and b; fn += a and (not b)
        P, R, F = prf(tp, fp, fn)
        rows.append({"rep": rep, "exp": e, "precision": round(P, 3), "recall": round(R, 3), "F1": round(F, 3), "FP": fp, "missing_answers": miss})
S = pd.DataFrame(rows)
print(S.to_string(index=False))
print("\\nmean F1 over repeats:\\n", S.groupby("exp").F1.agg(["mean", "min", "max"]).round(3).to_string())
S.to_csv(os.path.join(OUT_DIR, "second_judge_quick_scores.csv"), index=False)
pd.DataFrame([{"pid": p, "exp": e, "rep": r, "labels": ";".join(sorted(lab(e, p, r) or []))}
              for r in range(REPS) for e in RUN_EXPS + (["B2p"] if RUN_B2P else []) for p in test_pids if lab(e, p, r) is not None]
             ).to_csv(os.path.join(OUT_DIR, "second_judge_predictions.csv"), index=False)
json.dump({"model": JUDGE_MODEL, "backend": BACKEND, "temperature": TEMPERATURE, "mode": "non-thinking", "reps": REPS,
           "prompt_config_id": cfg_id(LEVEL), "seed": SEED, "note": "second judge for the supervisor's point T1"},
          open(os.path.join(OUT_DIR, "second_judge_run_info.json"), "w"), indent=2)
import zipfile
with zipfile.ZipFile(os.path.join(OUT_DIR, "second_judge_results.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for n in ("judge_raw_second.jsonl", "second_judge_quick_scores.csv", "second_judge_predictions.csv", "second_judge_run_info.json", "split.csv"):
        if os.path.exists(os.path.join(OUT_DIR, n)):
            z.write(os.path.join(OUT_DIR, n), n)
print("DONE. Download second_judge_results.zip from the Output tab and send it back.")
'''))

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                   "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
out = os.path.join(ROOT, "notebooks", "10_second_judge_open_weight.ipynb")
json.dump(nb, open(out, "w"), indent=1)
print("wrote", out, len(cells), "cells")
