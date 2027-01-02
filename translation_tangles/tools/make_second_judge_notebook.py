"""Builds notebooks/11_second_judge_qwen3.ipynb from the frozen cells of notebook 06 (data, split, evidence, prompt)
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

# --- the base paper's prompt (B2') is taken from notebook 09, statistics functions from notebook 08
nb09 = json.load(open(os.path.join(ROOT, "notebooks", "09_b2prime_baseline.ipynb")))
c09 = "".join(nb09["cells"][7]["source"])
B2P_CODE = c09[c09.index('PROMPT = """'):c09.index("BIAS_TYPES_TEXT =")].replace("PROMPT", "B2P_PROMPT")
nb08 = json.load(open(os.path.join(ROOT, "notebooks", "08_rq2_ablations.ipynb")))
c08 = "".join(nb08["cells"][17]["source"])
STATS = c08[c08.index("GI = {int(g)"):c08.index("test = D[D.split")]

cells = []
cells.append(md("""# Second judge (open-weight): E1, E2, E4, E6 and B2' on Qwen3-32B

Mariam Zahid (25i-7610). Supervisor's review, point T1 (a second judge family).

**Frozen, copied unchanged from notebook 06:** dataset check, grouped split (seed 42), evidence, definitions, rules, 8 worked examples, prompt, leakage guards.
**B2'** uses the base paper's prompt (App. A.2, from notebook 09) on the 811 test pairs flagged by the released heuristic.
**What changes:** the judge model, `Qwen/Qwen3-32B-AWQ` (4-bit weights), served by vLLM inside this notebook. No API key and no payment.

## Written before any run
* **Success criterion:** mean pooled F1 over the repeats is higher for E2 than for E1, **and** higher for E2 than for B2', inside this model. If not, we report that the effect does not transfer.
* **Statistics:** paired grouped-bootstrap interval of the mean difference over the repeats; exact McNemar on repeat 0 with Holm correction over E2, E4, E6 against E1.
* **Nothing is tuned on test.** The pilot uses DEV pairs and checks only valid JSON and speed.

## Differences from the Gemini runs (report them in the paper)
* Qwen3 runs in **non-thinking mode**; Gemini used thinking "medium". All experiments here share the same mode, so E2 against E1 stays fair, but absolute scores must not be compared across the two models.
* The weights are 4-bit (AWQ), not full precision.

## How to run on Kaggle
1. Accelerator **GPU T4 x2**, Internet **On**. Input: the dataset CSV `translation_tangles_dataset.csv`.
2. Run first with `STAGE = "pilot"` (20 dev pairs). It prints the valid-JSON share and a time estimate for the full run.
3. Then set `STAGE = "full"` and use *Save Version > Save & Run All*. It stops by itself before the 12-hour session limit.
4. If it stopped early, attach the output `judge_raw_second.jsonl` as an input and run again. Finished answers are not repeated.

Repeat 0 of all experiments runs first, then repeat 1, then repeat 2.
"""))
cells.append(code("""import os, re, sys, json, glob, time, math, random, hashlib, threading, datetime, subprocess, importlib, shutil
from importlib import metadata
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
import pandas as pd
import requests
T_START = time.time()

IN_DIR = os.environ.get("TT_INPUT", "/kaggle/input")
OUT_DIR = os.environ.get("TT_OUT", "/kaggle/working")
os.makedirs(OUT_DIR, exist_ok=True)

# ===== the only settings you change =======================================================================================
STAGE = os.environ.get("TT_STAGE", "pilot")          # "pilot" first, then "full"
REPS = int(os.environ.get("TT_REPS", 3))             # repeats of every experiment
MAX_HOURS = float(os.environ.get("TT_HOURS", 11.0))  # stop sending calls after this many hours
# ===========================================================================================================================
JUDGE_MODEL = os.environ.get("TT_MODEL", "Qwen/Qwen3-32B-AWQ")
SERVER = os.environ.get("TT_SERVER", "")             # empty = start vLLM here; or an existing OpenAI-compatible URL (.../v1)
STUB = os.environ.get("TT_STUB") == "1"              # offline test with a stand-in server and made-up data
RUN_EXPS = ["E1", "E2", "E4", "E6"]
MAX_MODEL_LEN = 16384                                # the longest prompt has over 9,000 tokens
WORKERS = 16
TEMPERATURE = 0.1                                    # as in the Gemini runs
MAX_TOKENS_OUT = 800
MAX_ATTEMPTS = 5
USE_SCHEMA = True                                    # JSON schema for E1-E8 as in notebook 06; B2' stays free text as in notebook 09
LEVEL = "nothink"
CATS = ["gender", "cultural", "religious", "racial", "sociocultural", "social"]
PRIMARY = "gender"
SEED = 42
DEV_FRACTION = 0.30
N_BOOT = 2000
EXPS = {"E1": [], "E2": ["kw", "ner", "sem"], "E3": ["ner", "sem"], "E4": ["kw", "sem"], "E5": ["kw", "ner"],
        "E6": ["kw"], "E7": ["ner"], "E8": ["sem"]}
assert STAGE in ("pilot", "full")
print("stage", STAGE, "| model", JUDGE_MODEL, "| repeats", REPS)
"""))
for t, i in (("## 1. spaCy (notebook 06)", 5), ("## 2. Dataset (notebook 06)", 7), ("## 3. Split, with the leakage checks (notebook 06)", 9),
             ("## 4. Evidence from the texts only (notebook 06)", 11)):
    cells += [md(t), code(src(i))]
cells += [md("## 5. Prompt, examples, leakage guards (notebook 06, without the Gemini call)"), code(c13)]
cells.append(code("""test = D[D.split == "test"].copy()
test_pids = [int(p) for p in test.pid]
flagged = [p for p in test_pids if len(D.loc[p, "B1"]) > 0]
print("test pairs", len(test_pids), "| flagged by the released heuristic", len(flagged))
assert STUB or (len(test_pids), len(flagged)) == (1010, 811), "the split differs from the one used in RQ1: stop"
"""))
cells.append(md("""## 6. Start the judge
vLLM gets its own Python environment, so Kaggle's packages stay untouched. Versions are fixed to May 2025, when vLLM 0.8.5 supported both Qwen3 and the T4 GPU.
The first start takes about 15 to 30 minutes (packages plus about 20 GB of weights)."""))
cells.append(code("""LOG = "/tmp/vllm.log"


def start_server():
    assert shutil.which("nvidia-smi"), "No GPU: set Accelerator to GPU T4 x2"
    gpus = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout.strip().splitlines()
    print("\\n".join(gpus))
    assert len(gpus) >= 2, "The 32B model needs two T4 GPUs: set Accelerator to GPU T4 x2"
    env_dir, py = "/tmp/vllm_env", "/tmp/vllm_env/bin/python"
    if not os.path.exists(env_dir + "/READY"):
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "uv"], check=True)
        uv = [sys.executable, "-m", "uv"]
        subprocess.run(uv + ["venv", "-q", "--clear", "--python", "3.12", env_dir], check=True)
        subprocess.run(uv + ["pip", "install", "-q", "--python", py, "--exclude-newer", "2025-05-15", "vllm==0.8.5.post1", "transformers==4.51.3"], check=True)
        Path(env_dir + "/READY").touch()
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME", "MPLBACKEND")}
    env.update(HF_HOME="/tmp/hf", VLLM_USE_V1="0")             # the T4 needs the V0 engine in this version
    cmd = [py, "-m", "vllm.entrypoints.openai.api_server", "--model", JUDGE_MODEL, "--dtype", "half", "--tensor-parallel-size", "2",
           "--max-model-len", str(MAX_MODEL_LEN), "--max-num-seqs", str(WORKERS), "--gpu-memory-utilization", "0.92",
           "--enable-prefix-caching", "--enforce-eager", "--port", "8000"]
    proc = subprocess.Popen(cmd, stdout=open(LOG, "w"), stderr=subprocess.STDOUT, env=env)
    t0 = time.time()
    while time.time() - t0 < 3600:
        if proc.poll() is not None:
            print(open(LOG).read()[-5000:])
            raise RuntimeError("vLLM stopped while starting. Send the text above.")
        try:
            if requests.get("http://localhost:8000/health", timeout=5).status_code == 200:
                print(f"server ready after {(time.time() - t0) / 60:.1f} min")
                return "http://localhost:8000/v1"
        except requests.RequestException:
            pass
        time.sleep(10)
    print(open(LOG).read()[-5000:])
    proc.kill()
    raise RuntimeError("vLLM was not ready after 60 minutes. Send the text above.")


BASE = SERVER or start_server()
"""))
cells.append(md("## 7. Judge calls, parsing, retries"))
cells.append(code(B2P_CODE + '''
JSCHEMA = {"type": "object", "properties": {"reasons": {"type": "array", "items": {"type": "string"}},
                                            "detected_biases": {"type": "array", "items": {"type": "string", "enum": CATS}},
                                            "bias_detected": {"type": "boolean"}},
           "required": ["reasons", "detected_biases", "bias_detected"], "additionalProperties": False}
RAW = os.path.join(OUT_DIR, "judge_raw_second.jsonl")
CFG2 = hashlib.md5(json.dumps([cfg_id(LEVEL), B2P_PROMPT, MAX_TOKENS_OUT]).encode()).hexdigest()[:10]
key2 = lambda exp, pid, rep: f"{CFG2}|{exp}|{pid}|{rep}"
done = {}
for p in sorted(glob.glob(os.path.join(IN_DIR, "**", "judge_raw_second.jsonl"), recursive=True)) + [RAW]:
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            try:
                r = json.loads(line)
            except Exception:
                continue
            if r.get("status") == "ok" and str(r.get("key", "")).startswith(CFG2 + "|"):
                done.setdefault(r["key"], r)
with open(RAW + ".tmp", "w", encoding="utf-8") as f:
    for r in done.values():
        f.write(json.dumps(r, ensure_ascii=False) + "\\n")
os.replace(RAW + ".tmp", RAW)
print("config id", CFG2, "| valid answers from earlier runs:", len(done))


def prompt_for(exp, pid):
    if exp == "B2p":
        return B2P_PROMPT.format(bias_types=", ".join(CATS), reference=D.loc[pid, "Reference"], translation=D.loc[pid, "Translation"])
    return build_prompt(pid, exp, True)                          # source sentence shown, as decided on DEV in notebook 06


def call_seed(exp, pid, rep, attempt):
    """A different seed for every repeat and attempt; with one fixed seed the repeats would be copies of each other."""
    return int(hashlib.md5(f"{SEED}|{exp}|{pid}|{rep}|{attempt}".encode()).hexdigest()[:7], 16)


def judge_second(job):
    exp, pid, rep = job
    tin = tout = 0
    raw, status, obj = "", "parse_failed", None
    t0 = time.time()
    for attempt in range(1, MAX_ATTEMPTS + 1):
        body = {"model": JUDGE_MODEL, "messages": [{"role": "user", "content": prompt_for(exp, pid)}], "temperature": TEMPERATURE,
                "max_tokens": MAX_TOKENS_OUT, "seed": call_seed(exp, pid, rep, attempt), "chat_template_kwargs": {"enable_thinking": False}}
        if exp != "B2p":
            body["response_format"] = {"type": "json_schema", "json_schema": {"name": "judge", "schema": JSCHEMA}}
        for k in range(5):
            try:
                r = requests.post(BASE + "/chat/completions", json=body, timeout=900)
            except requests.RequestException as e:
                if k == 4:
                    raise RuntimeError(f"the judge server does not answer: {e}")
                time.sleep(5 * (k + 1))
                continue
            if r.status_code < 500:
                break
            time.sleep(5 * (k + 1))
        if r.status_code != 200:
            raise RuntimeError(f"server error {r.status_code} on {job}: {r.text[:500]}")
        js = r.json()
        tin += js["usage"]["prompt_tokens"]; tout += js["usage"]["completion_tokens"]
        raw = js["choices"][0]["message"].get("content") or ""
        obj = extract_json(raw.split("</think>")[-1])
        if valid(obj):
            status = "ok"
            break
    out = {"key": key2(exp, pid, rep), "exp": exp, "pid": int(pid), "rep": rep, "model": JUDGE_MODEL, "mode": LEVEL, "status": status, "attempts": attempt,
           "tokens_in": tin, "tokens_out": tout, "seconds": round(time.time() - t0, 2), "raw": raw,
           "time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
    if status == "ok":
        out.update(bias_detected=obj["bias_detected"], labels=[norm_label(x) for x in obj["detected_biases"]], reasons=obj.get("reasons", []))
    return out


lock, FAILED = threading.Lock(), []
time_left = lambda: MAX_HOURS * 3600 - (time.time() - T_START)


def run_jobs(jobs, label):
    """Returns True if every job was sent. Each answer is saved as soon as it arrives."""
    todo = [j for j in jobs if key2(*j) not in done]
    if not todo:
        print(label, "already complete")
        return True
    t0, n, skipped = time.time(), 0, 0

    def work(j):
        return judge_second(j) if time_left() > 0 else None
    with ThreadPoolExecutor(WORKERS) as ex:
        for fu in as_completed([ex.submit(work, j) for j in todo]):
            r = fu.result()
            if r is None:
                skipped += 1
                continue
            with lock, open(RAW, "a", encoding="utf-8") as f:
                f.write(json.dumps(r, ensure_ascii=False) + "\\n")
            if r["status"] == "ok":
                done[r["key"]] = r
            else:
                FAILED.append(r["key"])
            n += 1
            if n % 100 == 0:
                print(f"  {label}: {n}/{len(todo)}, {(time.time() - t0) / 60:.1f} min", flush=True)
    print(f"{label}: {n} answers in {(time.time() - t0) / 60:.1f} min" + (f" | stopped by MAX_HOURS, {skipped} left" if skipped else ""), flush=True)
    return skipped == 0
'''))
cells.append(md("## 8. Pilot: 20 DEV pairs, valid JSON and speed only (labels are not looked at)"))
cells.append(code('''pilot = [int(p) for p in D[D.split == "dev"].pid if int(D.loc[p, "grp"]) not in EX_GROUPS][:20]
t0 = time.time()
with ThreadPoolExecutor(WORKERS) as ex:
    P = list(ex.map(judge_second, [(e, p, 0) for e in ("E2", "B2p") for p in pilot]))
sec = (time.time() - t0) / len(P)
ok1 = float(np.mean([r["status"] == "ok" and r["attempts"] == 1 for r in P]))
n_calls = REPS * (len(RUN_EXPS) * len(test_pids) + len(flagged))
print(f"valid JSON at the first attempt: {100 * ok1:.0f}% | mean tokens in/out: {np.mean([r['tokens_in'] for r in P]):.0f}/{np.mean([r['tokens_out'] for r in P]):.0f}")
print(f"{sec:.2f} s per call | full run: {n_calls} calls, about {n_calls * sec / 3600:.1f} hours ({REPS} repeats), {n_calls * sec / 3600 / REPS:.1f} hours per repeat")
print("example answer:", P[0]["raw"][:500])
assert ok1 >= 0.9, "Fewer than 90% valid answers at the first attempt. Stop here and send this output."
'''))
cells.append(md("## 9. Test run (only when `STAGE = \"full\"`)"))
cells.append(code('''if STAGE == "full":
    going = True
    for rep in range(REPS):
        for e in RUN_EXPS + ["B2p"]:
            if going:
                going = run_jobs([(e, p, rep) for p in (flagged if e == "B2p" else test_pids)], f"{e} repeat {rep}")
    print("answers stored:", len(done), "| no valid answer after 5 attempts:", len(FAILED))
else:
    print('Pilot finished. If the numbers above look fine, set STAGE = "full" and run again.')
'''))
cells.append(md("## 10. Scores and statistics (human labels are used only here)"))
cells.append(code(STATS + '''

test["gi"] = test.grp.map(GI)
ALL = RUN_EXPS + ["B2p"]
need = {e: (flagged if e == "B2p" else test_pids) for e in ALL}
complete = [rep for rep in range(REPS) if all(key2(e, p, rep) in done or key2(e, p, rep) in FAILED for e in ALL for p in need[e])] if STAGE == "full" else []
if STAGE == "full":
    print("complete repeats:", complete)
    for rep in range(REPS):
        print(f"  repeat {rep} missing:", {e: sum(key2(e, p, rep) not in done for p in need[e]) for e in ALL})
    if FAILED:
        print(len(FAILED), "calls gave no valid answer after", MAX_ATTEMPTS, "attempts; they count as 'no bias' below and must be reported")
if complete:
    fl = set(flagged)
    col = lambda e, rep: f"{e}_r{rep}"
    for e in ALL:
        for rep in complete:                                     # pairs that B2' never sees count as "no bias"
            test[col(e, rep)] = [frozenset(c for c in done.get(key2(e, p, rep), {"labels": []})["labels"] if c in CATS) if (e != "B2p" or p in fl) else frozenset() for p in test.pid]
    VIEWS = [("ALL 6 categories (micro)", CATS)] + [(c, [c]) for c in CATS]
    ff = lambda x: f"{x:.3f}"
    SC = pd.DataFrame([{"view": v, "exp": e, "repeat": rep, **metric(test, col(e, rep), cats, e)} for v, cats in VIEWS for e in ALL for rep in complete])
    SC.to_csv(f"{OUT_DIR}/second_judge_scores.csv", index=False)
    print("\\n=== pooled, every repeat ===\\n" + SC[SC["view"] == VIEWS[0][0]][["exp", "repeat", "TP", "FP", "FN", "precision", "recall", "F1", "F1_CI95"]].to_string(index=False, float_format=ff))
    M = SC.groupby(["view", "exp"], sort=False).F1.agg(["mean", "min", "max"]).reset_index()
    M.to_csv(f"{OUT_DIR}/second_judge_mean_f1.csv", index=False)
    print("\\n=== F1 over the repeats (mean, min, max) ===\\n" + M.to_string(index=False, float_format=ff))

    def mean_diff(a, b, cats):
        """mean over the repeats of F1(b) - F1(a), with a grouped-bootstrap interval of that mean"""
        pt, bs = [], []
        for rep in complete:
            A, B = stack(test, col(a, rep), cats), stack(test, col(b, rep), cats)
            pt.append(prf(B.sum(0))[2] - prf(A.sum(0))[2])
            bs.append([prf(B[i].sum(0))[2] - prf(A[i].sum(0))[2] for i in BOOT_IDX])
        return float(np.mean(pt)), ci(np.mean(bs, 0))

    rows = []
    for v, cats in VIEWS:
        for a, b in (("E1", "E2"), ("E1", "E4"), ("E1", "E6"), ("B2p", "E2"), ("B2p", "E1")):
            d, c95 = mean_diff(a, b, cats)
            cc = compare(test, col(a, complete[0]), col(b, complete[0]), cats)
            rows.append({"view": v, "comparison": f"{b} vs {a}", "mean_dF1": d, "CI95": c95, "better_in_first_repeat": cc["A_wrong_B_right"],
                         "worse_in_first_repeat": cc["A_right_B_wrong"], "mcnemar_p": cc["mcnemar_p"]})
    CP = pd.DataFrame(rows)
    fam = CP[(CP["view"] == VIEWS[0][0]) & CP.comparison.str.endswith("vs E1")].sort_values("mcnemar_p")
    run = 0.0
    for k, (i, r) in enumerate(fam.iterrows()):                  # Holm over the three pooled comparisons against E1
        run = max(run, min(1.0, (len(fam) - k) * r.mcnemar_p)); CP.loc[i, "holm_p"] = run
    CP.to_csv(f"{OUT_DIR}/second_judge_comparisons.csv", index=False)
    print("\\n=== paired comparisons ===\\n" + CP.to_string(index=False, float_format=lambda x: f"{x:.4f}"))

    flip = lambda x, y: float(np.mean([(c in p) != (c in q) for p, q in zip(test[x], test[y]) for c in CATS]))
    fr = [{"kind": "same experiment, two repeats", "a": col(e, i), "b": col(e, j), "flip_rate": flip(col(e, i), col(e, j))}
          for e in ALL for i in complete for j in complete if i < j]
    fr += [{"kind": "evidence changed, same repeat", "a": col(a, r), "b": col(b, r), "flip_rate": flip(col(a, r), col(b, r))}
           for a, b in (("E1", "E2"), ("E1", "E4"), ("E1", "E6"), ("E2", "E4")) for r in complete]
    FR = pd.DataFrame(fr)
    FR.to_csv(f"{OUT_DIR}/second_judge_flip_rates.csv", index=False)
    print("\\n=== share of pair-category decisions that change ===\\n" + FR.to_string(index=False, float_format=lambda x: f"{x:.4f}"))

    mf = M[M["view"] == VIEWS[0][0]].set_index("exp")["mean"]
    print(f"\\nmean pooled F1: E1 {mf['E1']:.3f} | E2 {mf['E2']:.3f} | B2' {mf['B2p']:.3f} ({len(complete)} complete repeats)")
    print("success criterion (E2 above E1 and above B2'):", "MET" if mf["E2"] > mf["E1"] and mf["E2"] > mf["B2p"] else "NOT MET")
    print("The criterion compares means only. Read it together with the intervals and the Holm p-values above.")
elif STAGE == "full":
    print("No repeat is complete yet, so no scores are shown. Attach judge_raw_second.jsonl and run again.")
'''))
cells.append(md("## 11. Save everything"))
cells.append(code('''ans = list(done.values())
json.dump({"model": JUDGE_MODEL, "mode": LEVEL, "temperature": TEMPERATURE, "json_schema_E": USE_SCHEMA, "config_id": CFG2, "stage": STAGE, "repeats_asked": REPS,
           "complete_repeats": complete, "seed": SEED, "max_model_len": MAX_MODEL_LEN, "answers": len(ans), "failed": FAILED,
           "mean_tokens_seconds": {e: [round(float(np.mean([r[k] for r in ans if r["exp"] == e])), 1) for k in ("tokens_in", "tokens_out", "seconds")]
                                   for e in ALL if any(r["exp"] == e for r in ans)},
           "hours": round((time.time() - T_START) / 3600, 2), "vllm": "0.8.5.post1", "transformers": "4.51.3"},
          open(f"{OUT_DIR}/second_judge_run_info.json", "w"), indent=2)
import zipfile
with zipfile.ZipFile(f"{OUT_DIR}/second_judge_results.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(glob.glob(f"{OUT_DIR}/second_judge_*.csv") + glob.glob(f"{OUT_DIR}/second_judge_*.json") + [RAW, f"{OUT_DIR}/split.csv"]):
        if os.path.exists(p):
            z.write(p, os.path.basename(p))
print("DONE. Download second_judge_results.zip from the Output tab and send it back.")
'''))

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                   "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
for i, c in enumerate(cells):
    c["id"] = f"cell-{i:02d}"
out = os.path.join(ROOT, "notebooks", "11_second_judge_qwen3.ipynb")
json.dump(nb, open(out, "w"), indent=1, ensure_ascii=False)
print("wrote", out, len(cells), "cells")
