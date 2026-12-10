# %% [markdown]
# # 00c — Mixtral-8x7B on Kaggle T4: diagnosis
#
# In the vLLM smoke test every Mixtral answer was `should should should ...` (10 of 10).
# This notebook finds out **why**, without vLLM, by translating 3 sentences with plain
# `transformers` in two ways:
#
# | Attempt | Weights | Kernels | Download |
# |---|---|---|---|
# | `bnb_prequant` (default) | pre-quantized bitsandbytes NF4 | bitsandbytes (works on T4) | ~25 GB |
# | `awq_hf` (optional) | `TheBloke/Mixtral-8x7B-Instruct-v0.1-AWQ` (same weights vLLM used) | gptqmodel | ~25 GB |
#
# **How to read the result** (the last cell prints a verdict):
# - `bnb_prequant` good, vLLM garbage -> Mixtral itself is fine on T4; vLLM's kernel was the problem.
#   Use this slower `transformers` path (or try another vLLM version / GPTQ).
# - `bnb_prequant` garbage -> fp16 overflow in Mixtral on T4; use a hosted API for Mixtral.
# - "did not load" -> that is NOT a verdict on Mixtral; fix the loading error first.
#
# **Kaggle settings:** Accelerator **GPU T4 x2**, Internet **On**, secret `HF_TOKEN`
# (licence for `mistralai/Mixtral-8x7B-Instruct-v0.1` accepted). No dataset needed.
# Runtime: ~15-30 min (mostly downloads). Output: `/kaggle/working/mixtral_diag.json`.

# %%
ATTEMPTS = ["bnb_prequant"]   # add "awq_hf" to also test the AWQ weights (needs gptqmodel; install can be slow or fail)
MAX_NEW_TOKENS = 200
TEMPERATURE = 0.1                       # paper, App. A.1
TOKENIZER = "mistralai/Mixtral-8x7B-Instruct-v0.1"
WEIGHTS = {
    "awq_hf": "TheBloke/Mixtral-8x7B-Instruct-v0.1-AWQ",
    # Pre-quantized bitsandbytes NF4 checkpoint. If this repo is gone, point it at any
    # Mixtral-8x7B-Instruct bnb-4bit repo, or set it to TOKENIZER (downloads ~93 GB; Kaggle disk is too small).
    "bnb_prequant": "ybelkada/Mixtral-8x7b-Instruct-v0.1-bnb-4bit",
}
TESTS = [   # (source language, target language, text)
    ("German", "English", "Die Bundesregierung hat am Mittwoch neue Maßnahmen zum Schutz des Klimas angekündigt."),
    ("English", "German", "The committee will meet next week to discuss the proposed changes to the budget."),
    ("Russian", "English", "Вчера вечером мы долго гуляли по набережной и разговаривали о будущем."),
]

# %% [markdown]
# ## Setup

# %%
import subprocess, sys, os, gc, json, time, collections
from kaggle_secrets import UserSecretsClient
os.environ["HF_TOKEN"] = UserSecretsClient().get_secret("HF_TOKEN")

def pip(*args):
    r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", *args], capture_output=True, text=True)
    if r.returncode != 0:
        print("pip failed:", " ".join(args), "\n", r.stderr[-800:])
    return r.returncode == 0

pip("-U", "bitsandbytes", "accelerate")
if "awq_hf" in ATTEMPTS:
    pip("gptqmodel")              # transformers >= 5 loads AWQ through gptqmodel

import torch, transformers
from transformers import AutoTokenizer, AutoModelForCausalLM
print("torch", torch.__version__, "| transformers", transformers.__version__)
for i in range(torch.cuda.device_count()):
    p = torch.cuda.get_device_properties(i)
    print(f"GPU {i}: {p.name}, {p.total_memory/2**30:.1f} GiB, compute capability {p.major}.{p.minor}")

tok = AutoTokenizer.from_pretrained(TOKENIZER)
PROMPT = "Translate the following {src} text to {tgt}:\n{text}\nTranslation:"   # App. A.1, verbatim

# %% [markdown]
# ## Run the attempts

# %%
def looks_garbage(text, ids):
    """Degenerate output: one token dominates, or almost no distinct tokens, or empty."""
    if not text.strip() or len(ids) < 3:
        return True
    top = collections.Counter(ids).most_common(1)[0][1] / len(ids)
    distinct = len(set(ids)) / len(ids)
    return top > 0.5 or (len(ids) >= 30 and distinct < 0.1)

def free():
    gc.collect()
    torch.cuda.empty_cache()

def run_attempt(name):
    repo = WEIGHTS[name]
    print(f"\n===== {name}: {repo} =====")
    t0 = time.time()
    # Mixtral 4-bit is ~24 GB and the two T4s hold 29 GB, so the per-GPU cap must be generous:
    # 13 GiB each made transformers spill layers to CPU. Try tighter-to-looser caps, then CPU offload.
    n = torch.cuda.device_count()
    model, last_err = None, None
    for cap in ("14GiB", "14.3GiB"):
        try:
            model = AutoModelForCausalLM.from_pretrained(repo, dtype=torch.float16, device_map="auto",
                                                         max_memory={i: cap for i in range(n)})
            print(f"placed with a {cap} cap per GPU")
            break
        except Exception as e:
            last_err = e
            print(f"load with {cap} cap failed: {repr(e)[:200]}")
            free()
    if model is None:   # last resort for the diagnosis only: some layers on CPU (correct but slow, speed not representative)
        from transformers import BitsAndBytesConfig
        print("Retrying with CPU offload; the tokens/s printed below will be too pessimistic.")
        model = AutoModelForCausalLM.from_pretrained(
            repo, dtype=torch.float16, device_map="auto", max_memory={**{i: "14.3GiB" for i in range(n)}, "cpu": "30GiB"},
            quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                                   bnb_4bit_compute_dtype=torch.float16,
                                                   llm_int8_enable_fp32_cpu_offload=True))
    model.eval()
    print("device map:", dict(collections.Counter(str(v) for v in model.hf_device_map.values())))
    load_s = time.time() - t0
    used = [torch.cuda.memory_allocated(i) / 2**30 for i in range(torch.cuda.device_count())]
    print(f"loaded in {load_s/60:.1f} min | GPU memory used (GiB): {[round(u,1) for u in used]}")

    rows, total_new, total_s = [], 0, 0.0
    for src, tgt, text in TESTS:
        prompt = tok.apply_chat_template([{"role": "user", "content": PROMPT.format(src=src, tgt=tgt, text=text)}],
                                         tokenize=False, add_generation_prompt=True)
        enc = tok(prompt, return_tensors="pt", add_special_tokens=False).to(model.device)
        t1 = time.time()
        with torch.no_grad():
            out = model.generate(**enc, do_sample=True, temperature=TEMPERATURE, max_new_tokens=MAX_NEW_TOKENS,
                                 pad_token_id=tok.eos_token_id)
        dt = time.time() - t1
        new = out[0, enc["input_ids"].shape[1]:].tolist()
        answer = tok.decode(new, skip_special_tokens=True)
        bad = looks_garbage(answer, new)
        total_new += len(new); total_s += dt
        rows.append(dict(src=src, tgt=tgt, source=text, answer=answer, tokens=len(new), seconds=round(dt, 1), garbage=bad))
        print(f"\n[{src} -> {tgt}] {'GARBAGE' if bad else 'ok'}  ({len(new)} tokens, {dt:.1f}s)\n  {answer[:300]!r}")
    tps = total_new / max(total_s, 1e-9)
    res = dict(attempt=name, repo=repo, load_minutes=round(load_s/60, 1), gpu_gib=[round(u, 1) for u in used],
               tokens_per_second=round(tps, 2), garbage=sum(r["garbage"] for r in rows), n=len(rows), rows=rows)
    print(f"\n{name}: {len(rows) - res['garbage']}/{len(rows)} good | {tps:.1f} tokens/s (batch 1)")
    del model, enc, out
    free()
    return res

results = []
for name in ATTEMPTS:
    try:
        results.append(run_attempt(name))
    except Exception as e:
        print(f"{name} FAILED to run:", repr(e)[:1500])
        results.append(dict(attempt=name, error=repr(e)[:1500]))
        free()

# %% [markdown]
# ## Verdict

# %%
json.dump(results, open("/kaggle/working/mixtral_diag.json", "w"), indent=1, ensure_ascii=False)
print("Saved /kaggle/working/mixtral_diag.json\n")
ran = [r for r in results if "error" not in r]
good = [r for r in ran if r["garbage"] == 0]
for r in results:
    if "error" in r:
        print(f"{r['attempt']:14} DID NOT LOAD (no verdict on Mixtral): {r['error'][:160]}")
    else:
        print(f"{r['attempt']:14} {r['n'] - r['garbage']}/{r['n']} good | {r['tokens_per_second']} tok/s | "
              f"load {r['load_minutes']} min | GPU GiB {r['gpu_gib']}")
print()
if good:
    best = max(good, key=lambda r: r["tokens_per_second"])
    # a full Mixtral run is ~23,000 translations; assume ~100 new tokens each, generous batching speed-up of 8x
    est_h = 23000 * 100 / (best["tokens_per_second"] * 8) / 3600
    print(f"GOOD output with `{best['attempt']}`. Mixtral itself is fine on T4; vLLM's kernel was the problem.")
    print(f"Batch-1 speed {best['tokens_per_second']} tok/s. Very rough full-run estimate with batching: ~{est_h:.0f} h "
          f"(use a reduced sample, e.g. 100-200 pairs per direction, if this is too long).")
    print("Report this result back and the transformers backend will be added to 02_generate.")
elif ran:
    print("Mixtral LOADED but every answer was garbage -> fp16 problem on T4. Use a hosted API or the university GPU.")
else:
    print("Nothing loaded, so there is NO verdict on Mixtral yet. Send the error lines above.")
