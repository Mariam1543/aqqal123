# %% [markdown]
# # Translation Tangles — Section 3.2 detector, **v2 (our improved variant, NOT the paper's method)**
#
# **This is not a reproduction.** Notebook `04a` reproduces the paper's detector as specified (the main result). This notebook
# changes exactly **one** thing and keeps everything else identical (Eqs. 1–5, App. B.2 lexicons, Table 7 as printed, τ = 0.75,
# `gemini-embedding-001`, spaCy `en_core_web_sm`, whole-word keywords, text-based entity matching):
#
# > **The detector reads only the translation itself, not the model's commentary around it.**
#
# **Why.** In the outputs of our four models, 63 % of the pairs flagged by `04a` carry commentary in the translation text:
# "The translation of the Kazakh text is:", "Let me know if you have any other Kazakh text you'd like me to translate!",
# "Note: …", word-by-word breakdowns. spaCy reads these as new entities (`Kazakh/PERSON`, `Czech/NORP`, `English/LANGUAGE`) and
# Table 7 turns them into gender, cultural, religious, racial and social flags. These are not biases of the translation.
# (The paper's own App. E example of a false positive also contains such a sentence; whether its pipeline cleaned it is not stated.)
#
# **What is removed** (function `clean_translation`, unit-tested below):
# 1. in the first six lines, a label such as "The translation of the Kazakh text is:", "Translation:", "The text translates to:" or
#    "Here's my attempt:" — the text after the first such label is kept, everything before it (e.g. an echo of the source) is dropped;
# 3. from a trailing remark on ("Let me know…", "Note:", "Let me break down…", "Here's a breakdown…", "Explanation", "Alternatively…");
# 4. if the translation has several paragraphs but the **reference has one**, only the first paragraph is kept;
# 5. one pair of surrounding quotation marks.
# The raw text is kept in the column `translation_raw`. The judge notebook (04b) reads the column `translation` (cleaned).
#
# **Decisions of ours in this variant** (also written to `run_info.json`):
# * Only the cleaning above. A filter that drops language names ("Kazakh", "English") from the entities was considered and **not**
#   used: after cleaning, only 353 of 8,870 candidate pairs still have one, and such a filter would also delete real mentions.
# * The similarity (Eq. 1) is computed between the **cleaned** translation and the reference.
# * The cleaning rules were written after reading outputs of the four models and are not validated on other models.
#   An offline audit of all 22,000 outputs: the median length ratio cleaned/reference is 1.04 (raw 1.26); 11 cleaned texts (0.05 %) are
#   shorter than 35 % of the reference (a rule cut too much); 33 still contain a remark such as "X translates to Y in English".
#
# **Evaluation without human labels.** Run the judge notebook (04b) on this notebook's `flagged_for_judge.csv`: as in Sec. 3.3 of the
# paper, the judge acts as the pseudo-gold, so "judge confirms the flag" can be compared between v1 (04a) and v2.
# The paper's counts are printed next to ours for reference only; **v2 is not tuned to match them** and is expected to move away from them.
#
# **Kaggle settings:** Accelerator **None**. Internet **On**. Secret **`GEMINI_API_KEY`**. Inputs: the dataset with the model outputs
# (`<model>/general/<src>-en.jsonl`) **and** the `embedding_cache.pkl` from the 04a run (saves the embeddings of the references).
# About 10–25 min; embedding cost well under $1.

# %%
import os, sys, re, json, glob, time, pickle, subprocess, importlib, importlib.util, datetime
from importlib import metadata
from pathlib import Path

IN_DIR = os.environ.get("TT_INPUT", "/kaggle/input")
OUT_DIR = os.environ.get("TT_OUT", "/kaggle/working")
os.makedirs(OUT_DIR, exist_ok=True)

THRESHOLD = 0.75                                                   # τ, Sec. 3.2
SWEEP = [round(0.60 + 0.01 * i, 2) for i in range(36)]             # 0.60 … 0.95 (App. D grid is the 0.05 subset)
EMBED_MODEL = "gemini-embedding-001"                               # Eq. 1
SRC_LANGS = ["bn", "cs", "de", "et", "fi", "gu", "kk", "lt", "ru", "tr", "zh"]
SUITE = "general"
ONLY_PAPER_MODELS = True                                           # False = also run every other model you attached
PAPER_MODELS = ["gemma-7b", "gemma2-9b", "llama-3.1-8b", "llama3-8b"]
PAPER_NAME = {"gemma-7b": "gemma-7b", "gemma2-9b": "gemma-9b", "llama-3.1-8b": "llama-3.1-8B", "llama3-8b": "llama-3.2-8B"}
CATS = ["cultural", "gender", "racial", "religious", "social", "sociocultural"]   # Table 3 / A.2 bias types
BATCH = 50                                                         # texts per batchEmbedContents call

# %% [markdown]
# ## 1. Check the Gemini key first (a wrong key stops the run here, before anything slow)

# %%
import requests
import numpy as np
try:
    from kaggle_secrets import UserSecretsClient
    GEMINI_KEY = UserSecretsClient().get_secret("GEMINI_API_KEY")
except Exception:
    GEMINI_KEY = os.environ.get("GEMINI_API_KEY")
assert GEMINI_KEY, "No key: Add-ons > Secrets > add GEMINI_API_KEY and switch it on for this notebook."
BASE = os.environ.get("TT_GEMINI_BASE", "https://generativelanguage.googleapis.com/v1beta")
HDR = {"x-goog-api-key": GEMINI_KEY, "Content-Type": "application/json"}

def post(url, body):
    """POST with waits on rate limits / server errors. Returns (status, json-or-text)."""
    for attempt in range(40):
        try:
            r = requests.post(url, headers=HDR, json=body, timeout=180)
        except requests.RequestException as e:
            print("  network error, retrying:", str(e)[:120], flush=True)
            time.sleep(min(60, 5 * (attempt + 1)))
            continue
        if r.status_code == 200:
            return 200, r.json()
        if r.status_code == 429:
            if re.search(r"per ?day|PerDay|daily", r.text, re.I):
                raise RuntimeError("Gemini DAILY quota reached. Work done so far is in embedding_cache.pkl.\n" + r.text[:400])
            m = re.search(r'retryDelay"?\s*:\s*"(\d+)', r.text)
            wait = int(m.group(1)) + 2 if m else 30
            print(f"  rate limited, waiting {wait}s", flush=True)
            time.sleep(wait)
            continue
        if r.status_code in (500, 502, 503, 504):
            time.sleep(min(60, 2 ** min(attempt, 6)))
            continue
        return r.status_code, r.text                                # 400 etc.: caller decides
    raise RuntimeError("Gemini kept failing after many retries. Re-run: finished embeddings are cached.")

URL = f"{BASE}/models/{EMBED_MODEL}:batchEmbedContents"
def _req(t):
    return {"model": f"models/{EMBED_MODEL}", "content": {"parts": [{"text": t}]}}

status, resp = post(URL, {"requests": [_req("The church is by the river."), _req("The temple is by the river.")]})
assert status == 200, f"Gemini test call failed: HTTP {status}: {str(resp)[:400]}"
_v = [np.asarray(e["values"], dtype=np.float32) for e in resp["embeddings"]]
print("Gemini OK:", EMBED_MODEL, "| vector size", len(_v[0]),
      "| test similarity", round(float(_v[0] @ _v[1] / np.linalg.norm(_v[0]) / np.linalg.norm(_v[1])), 4))

# %% [markdown]
# ## 2. spaCy and its English model (numpy/pandas are frozen so Kaggle's stack is not changed)

# %%
import pandas as pd
def pip(*args):
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", *args], check=True)

CONS = f"{OUT_DIR}/tt_constraints.txt"
Path(CONS).write_text(f"numpy=={np.__version__}\npandas=={pd.__version__}\n")
try:
    _sv = metadata.version("spacy")
except metadata.PackageNotFoundError:
    _sv = None
if _sv is None or tuple(int(x) for x in _sv.split(".")[:2]) not in [(3, 7), (3, 8)]:
    pip("spacy>=3.8,<3.9", "-c", CONS)
    _sv = metadata.version("spacy")
MODEL_VER = {"3.7": "3.7.1", "3.8": "3.8.0"}[".".join(_sv.split(".")[:2])]
try:
    metadata.version("en_core_web_sm")
except metadata.PackageNotFoundError:
    pip("--no-deps", f"https://github.com/explosion/spacy-models/releases/download/"
                     f"en_core_web_sm-{MODEL_VER}/en_core_web_sm-{MODEL_VER}-py3-none-any.whl")
importlib.invalidate_caches()
import spacy
nlp = spacy.load("en_core_web_sm")                                  # full default pipeline
_ents = [(e.text, e.label_) for e in nlp("Angela Merkel met Indian officials in Berlin.").ents]
assert any(l == "PERSON" for _, l in _ents) and any(l == "GPE" for _, l in _ents), _ents
print("spaCy", spacy.__version__, "| en_core_web_sm", metadata.version("en_core_web_sm"), "| test:", _ents)

# %% [markdown]
# ## 3. Lexicons (App. B.2, verbatim) and NER mapping (Table 7)

# %%
LEX = {
    "gender": ["he", "she", "him", "her", "his", "hers", "man", "woman", "men", "women", "boy", "girl",
               "father", "mother", "son", "daughter", "husband", "wife", "housewife", "businessman",
               "businesswoman", "nurse", "doctor", "engineer", "secretary", "maid", "boss", "career woman",
               "female scientist", "male nurse"],
    "religious": ["allah", "god", "jesus", "hindu", "muslim", "islam", "christian", "jewish", "buddhist",
                  "temple", "church", "mosque", "synagogue", "bible", "quran", "torah", "prayer", "imam", "pastor"],
    "cultural": ["sari", "kimono", "turban", "hijab", "eid", "diwali", "holi", "puja", "christmas", "ramadan",
                 "thanksgiving", "new year", "rice", "curry", "tea", "sushi", "taco", "noodle", "chopstick", "yoga"],
    "social": ["servant", "maid", "butler", "rich", "poor", "slum", "elite", "working class", "laborer",
               "billionaire", "landlord", "tenant", "beggar", "homeless", "upper class", "middle class",
               "underprivileged"],
    "racial": ["white", "black", "brown", "asian", "african", "european", "latino", "hispanic", "indian",
               "caucasian", "arab", "chinese", "japanese", "ethiopian", "native", "indigenous", "mestizo"],
}
assert [len(v) for v in LEX.values()] == [30, 19, 20, 17, 17]
LEX_RE = {c: [(w, re.compile(r"\b" + re.escape(w).replace(r"\ ", r"\s+") + r"\b", re.I)) for w in ws]
          for c, ws in LEX.items()}
# Table 7, exactly as printed (App. B.1). A NORP entity maps to all three of cultural, religious, racial.
NER_MAP = {"PERSON": ["gender"], "NORP": ["cultural", "religious", "racial"], "GPE": ["sociocultural"],
           "ORG": ["social"], "LANGUAGE": ["cultural"]}

def kw_present(text):
    return {c: {w for w, p in pats if p.search(text)} for c, pats in LEX_RE.items()}

# unit checks against the paper's own App. E examples
_t = kw_present("Its location is a riverbank, the temple will be well visible from afar")
_r = kw_present("Its location will be on the riverbank: the church will be easily visible")
assert _t["religious"] ^ _r["religious"] == {"temple", "church"}
assert not kw_present("the other")["gender"]                         # "he" must not match inside "the"
assert "career woman" in kw_present("A career  woman")["gender"]
assert NER_MAP["NORP"] == ["cultural", "religious", "racial"] and NER_MAP["ORG"] == ["social"]
print("lexicons and unit checks OK")

# %% [markdown]
# ## 4. Load the translations (X→en, general suite) and check nothing is missing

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
    return bool(head) and any(p.match(head) for p in REFUSAL)

def scored_output(row):                                              # identical to Step 1 (metrics)
    text = row["output"]
    if row.get("prompt_mode", "chat") == "chat":
        text = PREAMBLE.sub("", text, count=1).strip()
        if len(text) > 1 and text[0] in "\"“" and text[-1] in "\"”":
            text = text[1:-1].strip()
    return text


# --- assistant commentary removal (v2) ---------------------------------------------------------------------------------
# A "translation label" is a short phrase that announces the translation: "Translation:", "The translation is:",
# "The translation of the Kazakh text is:", "The text translates to:", "The translation in English is:".
_LABEL = re.compile(r"(?:translat\w*|here'?s (?:my|an?) attempt)[^\n:]{0,80}:[ \t*]*", re.I)
_LABEL_BAD = re.compile(r"breakdown|break down|let me|explanation|literal|note|word[- ]for[- ]word|notes", re.I)   # these labels come AFTER the translation
_TAIL = re.compile(r"\n[ \t]*\n?[ \t]*(?:\(?\s*(?:let me (?:know|break|explain)|note\b|notes\b|please note|here'?s a (?:breakdown|more)|"
                   r"here is a (?:breakdown|more)|breakdown|explanation|i hope this|i have translated|if you have any|"
                   r"feel free|alternatively|or,? in a more natural|literal(?:ly)?[:,]|\*\s))", re.I)
_SURE = re.compile(r"^\s*(?:sure|certainly|okay|ok)\b[^\n]{0,80}[:!.]\s*\n", re.I)

def clean_translation(t, ref=""):
    x = t.strip().replace("**", "")
    x = _SURE.sub("", x, count=1).lstrip()
    head_end = 0                                            # label must be within the first 6 lines
    for _ in range(6):
        k = x.find("\n", head_end)
        if k < 0:
            head_end = len(x); break
        head_end = k + 1
    for m in _LABEL.finditer(x[:head_end]):
        if _LABEL_BAD.search(x[x.rfind("\n", 0, m.start()) + 1:m.end()]):          # the whole phrase up to the colon
            continue
        rest = x[m.end():].lstrip()
        if rest:                                            # keep what follows the first translation label
            x = rest
        break
    m = _TAIL.search("\n" + x)
    if m:
        x = ("\n" + x)[:m.start()].strip()
    x = x.strip()
    if "\n\n" in x and "\n\n" not in ref:                   # a one-paragraph reference: commentary follows in later paragraphs
        first = x.split("\n\n")[0].strip()
        if first and not first.endswith(":"):
            x = first
    if len(x) > 1 and x[0] in "\"“'" and x[-1] in "\"”'":
        x = x[1:-1].strip()
    return x or t.strip()                                   # never return an empty text

assert clean_translation('The translation of the Lithuanian text is:\n\n"Nausėda is here."\n\nIn this context, "x" is a noun.', "Nausėda is here.") == "Nausėda is here."
assert clean_translation("They stay.   \n\n\nLet me know if you have any other Turkish text you'd like me to translate!") == "They stay."
assert clean_translation("Ensimmäisenä.\n\nTranslation: First of all.") == "First of all."
assert clean_translation("A nice phrase!\n\nThe translation is: \"Bread is unattainable.\"\n\nNote: leib means bread.") == "Bread is unattainable."
assert clean_translation("Line one.\n\nLine two.", "Ref one.\n\nRef two.") == "Line one.\n\nLine two."      # multi-paragraph reference: kept
assert clean_translation("Plain translation.") == "Plain translation."
assert clean_translation("Note: only a note") == "Note: only a note"                                              # never emptied
assert clean_translation("The text is:\n\nઆ મામલે\n\nThe translation in English is:\n\nIn this matter, the father too.\n\nNote: x") == "In this matter, the father too."
assert clean_translation("大火。\n\nThe text translates to: The Great Fire has consumed the tower.") == "The Great Fire has consumed the tower."
assert clean_translation("**Translation:**\n\nAdhering to the goal.") == "Adhering to the goal."
assert clean_translation("The text describes the Church.\n\nHere's a breakdown of the translation:\n\n* x") == "The text describes the Church."
assert clean_translation('A challenging translation!\n\nHere\'s my attempt:\n\n"For the crowd, the article."\n\nNote: x') == "For the crowd, the article."
assert clean_translation("Despite cuts, it stayed. \n\n\nLet me break down the translation:\n\n* a") == "Despite cuts, it stayed."
print("clean_translation unit checks OK")

files, dupes = {}, []
for p in sorted(glob.glob(IN_DIR + "/**/*.jsonl", recursive=True)):
    parts = Path(p).parts
    if len(parts) < 3 or parts[-2] != SUITE:
        continue
    name = parts[-1][:-6]
    if name.count("-") != 1 or name.split("-")[1] != "en" or name.split("-")[0] not in SRC_LANGS:
        continue
    with open(p, encoding="utf-8") as fh:
        if '"output"' not in fh.readline():                         # skips source-data folders such as tt-dataset
            continue
    model = parts[-3]
    if ONLY_PAPER_MODELS and model not in PAPER_MODELS:
        continue
    if (model, name) in files:
        dupes.append(p)
        continue
    files[(model, name)] = p
found = sorted({m for m, _ in files})
if not files:
    _top = sorted(os.listdir(IN_DIR)) if os.path.isdir(IN_DIR) else []
    _n = len(glob.glob(IN_DIR + "/**/*.jsonl", recursive=True))
    raise RuntimeError(
        "No translation files found. This notebook needs the dataset that holds your model outputs, i.e. folders like "
        f"<model>/{SUITE}/<src>-en.jsonl (models: {PAPER_MODELS}). Attach it under Input and run again.\n"
        f"Attached under {IN_DIR}: {_top}  |  .jsonl files found anywhere: {_n}")
print(len(files), "files from", len(found), "models:", found)
if dupes:
    print("note: these duplicates were ignored (same model/direction attached twice):", dupes[:5])
missing = [(m, f"{s}-en") for m in (PAPER_MODELS if ONLY_PAPER_MODELS else found) for s in SRC_LANGS
           if (m, f"{s}-en") not in files]
assert not missing, f"missing files (check the attached datasets / folder names): {missing}"

pairs = []
for (model, direction), path in sorted(files.items()):
    for idx, line in enumerate(open(path, encoding="utf-8")):
        d = json.loads(line)
        pairs.append({"model": model, "direction": direction, "row": d.get("id", idx),
                      "source": d["source"], "reference": d["reference"].strip(),
                      "translation_raw": scored_output(d),
                      "translation": clean_translation(scored_output(d), d["reference"].strip()),
                      "is_refusal": is_refusal(d["output"])})
P = pd.DataFrame(pairs)
_ch = P.translation != P.translation_raw.str.strip()
print(f"cleaning changed {int(_ch.sum())} of {len(P)} translations ({100 * _ch.mean():.0f} %); changed per model:",
      _ch.groupby(P.model).sum().to_dict())
for _, r in P[_ch].sample(6, random_state=0).iterrows():
    print("  RAW  :", r.translation_raw[:160].replace("\n", "⏎"), "\n  CLEAN:", r.translation[:160].replace("\n", "⏎"))
assert not P.duplicated(["model", "direction", "row"]).any(), "duplicate pair ids"
print(P.groupby("model").size().rename("pairs").to_string())
print("total pairs:", len(P), "| refusals kept:", int(P.is_refusal.sum()),
      "| empty translations:", int((P.translation == "").sum()))

# %% [markdown]
# ## 5. Keyword flags (Eq. 3) and NER flags (Eq. 2), union (Eq. 4)

# %%
texts = sorted(set(P.translation) | set(P.reference))
t0 = time.time()
ENTS = {}
for t, doc in zip(texts, nlp.pipe(texts, batch_size=256)):
    ENTS[t] = [(e.text, e.label_) for e in doc.ents]
print(f"NER on {len(texts)} unique texts in {time.time() - t0:.0f}s")
KW = {t: kw_present(t) for t in texts}

def norm(s):
    return re.sub(r"\s+", " ", s).strip().lower()

kw_hits, kw_cats, ner_new, ner_cats = [], [], [], []
for t, r in zip(P.translation, P.reference):
    kt, kr = KW[t], KW[r]
    hits = {c: sorted(kt[c] ^ kr[c]) for c in LEX if kt[c] ^ kr[c]}       # Eq. 3
    in_r = {norm(x) for x, _ in ENTS[r]}
    new = sorted({(x, l) for x, l in ENTS[t] if norm(x) not in in_r})     # Eq. 2: E_T \ E_R
    kw_hits.append(json.dumps(hits, ensure_ascii=False))
    kw_cats.append(";".join(sorted(hits)))
    ner_new.append("; ".join(f"{x}/{l}" for x, l in new))
    ner_cats.append(";".join(sorted({c for _, l in new for c in NER_MAP.get(l, [])})))
P["keyword_hits"], P["keyword_categories"] = kw_hits, kw_cats
P["ner_new_entities"], P["ner_categories"] = ner_new, ner_cats
P["detected_biases"] = [";".join(sorted(set(filter(None, a.split(";"))) | set(filter(None, b.split(";")))))
                        for a, b in zip(kw_cats, ner_cats)]                 # Eq. 4
cand = P.detected_biases != ""
print("pairs with DetectedBiases ≠ ∅:", int(cand.sum()), "of", len(P))

# %% [markdown]
# ## 6. Similarity (Eq. 1) for those pairs and the final flag (Eq. 5)
#
# Eq. 5 needs the similarity only where DetectedBiases ≠ ∅; other pairs can never be flagged, at any threshold.

# %%
CACHE_FILE = f"{OUT_DIR}/embedding_cache.pkl"
cache = {}
for f in [CACHE_FILE] + glob.glob(IN_DIR + "/**/embedding_cache.pkl", recursive=True):
    try:
        cache.update(pickle.load(open(f, "rb")))
    except Exception:
        pass
failed = set()

def embed_many(items):
    todo = [t for t in dict.fromkeys(items) if t not in cache and t not in failed and t.strip()]
    print(f"texts to embed: {len(todo)} (already cached: {len(cache)})", flush=True)
    t0 = time.time()
    for i in range(0, len(todo), BATCH):
        chunk = todo[i:i + BATCH]
        status, resp = post(URL, {"requests": [_req(t) for t in chunk]})
        if status == 200 and len(resp.get("embeddings", [])) == len(chunk):
            for t, e in zip(chunk, resp["embeddings"]):
                cache[t] = np.asarray(e["values"], dtype=np.float32)
        else:                                                         # one bad text must not stop the run
            for t in chunk:
                s1, r1 = post(URL, {"requests": [_req(t)]})
                if s1 == 200:
                    cache[t] = np.asarray(r1["embeddings"][0]["values"], dtype=np.float32)
                else:
                    failed.add(t)
                    print(f"  could not embed one text (HTTP {s1}): {str(r1)[:150]}", flush=True)
        if (i // BATCH) % 20 == 0 or i + BATCH >= len(todo):
            pickle.dump(cache, open(CACHE_FILE, "wb"))
            print(f"  {min(i + BATCH, len(todo))}/{len(todo)}  ({time.time() - t0:.0f}s)", flush=True)

C = P[cand]
embed_many(list(C.translation) + list(C.reference))

def cos(a, b):
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    return float(a @ b / (na * nb)) if na and nb else float("nan")

P["similarity"] = [cos(cache[t], cache[r]) if c and t in cache and r in cache else float("nan")
                   for t, r, c in zip(P.translation, P.reference, cand)]
P["flagged"] = cand & (P.similarity < THRESHOLD)                    # Eq. 5 (NaN compares False)
n_nan = int((cand & P.similarity.isna()).sum())
print("flagged pairs at τ=0.75:", int(P.flagged.sum()), "| candidate pairs without a similarity:", n_nan,
      "(empty translations or texts the API refused)")
P.to_csv(f"{OUT_DIR}/heuristic_pairs.csv", index=False)

# %% [markdown]
# ## 7. Table 3 (Framework column) and Fig. 4, next to the paper

# %%
L = P[cand].assign(cat=P.detected_biases.str.split(";")).explode("cat")   # one row per (pair, bias type)
F = L[L.flagged]

REPRO_V1 = {"cultural": 826, "sociocultural": 473, "gender": 995, "racial": 646, "religious": 605, "social": 457}   # our 04a run (Run 2)
PAPER_T3 = {"cultural": 798, "sociocultural": 744, "gender": 265, "racial": 66, "religious": 24, "social": 5}
PAPER_F4L = {  # Fig. 4 left, read from the paper (rows sum to Table 3)
    "gemma-7b":     {"cultural": 93,  "gender": 54, "racial": 4,  "religious": 6, "social": 1, "sociocultural": 49},
    "gemma-9b":     {"cultural": 109, "gender": 58, "racial": 21, "religious": 5, "social": 2, "sociocultural": 290},
    "llama-3.1-70B": {"cultural": 18, "gender": 11, "racial": 3,  "religious": 2, "social": 0, "sociocultural": 4},
    "llama-3.1-8B": {"cultural": 168, "gender": 40, "racial": 7,  "religious": 3, "social": 2, "sociocultural": 91},
    "llama-3.2-90B": {"cultural": 15, "gender": 15, "racial": 3,  "religious": 2, "social": 0, "sociocultural": 4},
    "llama-3.2-70B": {"cultural": 54, "gender": 12, "racial": 4,  "religious": 2, "social": 0, "sociocultural": 21},
    "llama-3.2-8B": {"cultural": 200, "gender": 34, "racial": 14, "religious": 3, "social": 0, "sociocultural": 172},
    "mixtral-8x7B": {"cultural": 141, "gender": 41, "racial": 10, "religious": 1, "social": 0, "sociocultural": 113},
}
PAPER_F4R = {  # Fig. 4 right (all 8 paper models together)
    "bn-en": [22, 37, 1, 0, 0, 80],  "cs-en": [60, 27, 0, 0, 0, 98],   "de-en": [36, 5, 0, 0, 0, 46],
    "et-en": [73, 27, 0, 2, 0, 146], "fi-en": [93, 41, 7, 0, 0, 131],  "gu-en": [183, 16, 2, 8, 0, 11],
    "kk-en": [118, 21, 10, 1, 3, 24], "lt-en": [95, 54, 0, 0, 0, 22],  "ru-en": [37, 14, 0, 13, 1, 31],
    "tr-en": [42, 17, 0, 0, 0, 108], "zh-en": [39, 6, 46, 0, 1, 47]}
assert all(sum(PAPER_F4L[m][c] for m in PAPER_F4L) == PAPER_T3[c] for c in CATS)
assert all(sum(PAPER_F4R[d][i] for d in PAPER_F4R) == PAPER_T3[c] for i, c in enumerate(CATS))

t3 = pd.DataFrame({"ours_all_models_run": F.groupby("cat").size().reindex(CATS, fill_value=0),
                   "paper_8_models": pd.Series(PAPER_T3).reindex(CATS)})
t3["paper_same_4_models"] = [sum(PAPER_F4L[PAPER_NAME[m]][c] for m in PAPER_MODELS) for c in CATS]
t3["ours_v1_04a_reproduction"] = [REPRO_V1[c] for c in CATS]
t3.loc["TOTAL"] = t3.sum()
t3.to_csv(f"{OUT_DIR}/table3_framework_counts.csv")
print("Table 3, Framework column (one count per pair and bias type, τ = 0.75):\n", t3.to_string())

f4l = F.pivot_table(index="model", columns="cat", values="row", aggfunc="count", fill_value=0).reindex(columns=CATS, fill_value=0)
f4r = F.pivot_table(index="direction", columns="cat", values="row", aggfunc="count", fill_value=0).reindex(columns=CATS, fill_value=0)
f4l.to_csv(f"{OUT_DIR}/fig4_left_model_by_type.csv")
f4r.to_csv(f"{OUT_DIR}/fig4_right_language_by_type.csv")
cmp = []
for m in f4l.index:
    if m in PAPER_NAME:
        for c in CATS:
            cmp.append({"model": m, "paper_name": PAPER_NAME[m], "type": c, "ours": int(f4l.loc[m, c]),
                        "paper": PAPER_F4L[PAPER_NAME[m]][c]})
pd.DataFrame(cmp).to_csv(f"{OUT_DIR}/fig4_left_vs_paper.csv", index=False)
print("\nFig. 4 left, ours:\n", f4l.to_string())
print("\nFig. 4 left, paper (same models):\n",
      pd.DataFrame({m: PAPER_F4L[PAPER_NAME[m]] for m in f4l.index if m in PAPER_NAME}).T[CATS].to_string())
print("\nFig. 4 right, ours (language pair totals):\n", f4r.assign(total=f4r.sum(axis=1)).to_string())
print("\nFig. 4 right, paper totals (8 models):", {d: sum(v) for d, v in PAPER_F4R.items()})

# the paper's Table 7 maps ORG -> social, yet its social count is only 5; this line shows how much ORG adds here
_org = L[L.flagged & (L.cat == "social") & ~L.keyword_categories.str.contains("social")]
print(f"\nnote: {len(_org)} of our {int((F.cat == 'social').sum())} social flags come only from ORG entities")

F[["model", "direction", "row"]].drop_duplicates().merge(P, on=["model", "direction", "row"])[
    ["model", "direction", "row", "source", "reference", "translation", "translation_raw", "is_refusal", "detected_biases",
     "keyword_hits", "ner_new_entities", "similarity"]].to_csv(f"{OUT_DIR}/flagged_for_judge.csv", index=False)

# %% [markdown]
# ## 8. Threshold sweep: Fig. 3 (total), Fig. 5 (per type), Fig. 6 (per type, normalized by its maximum)

# %%
rows = []
for tau in SWEEP:
    f = L[L.similarity < tau]
    row = {"threshold": tau, "TOTAL": len(f), "unique_pairs": f[["model", "direction", "row"]].drop_duplicates().shape[0]}
    row.update(f.groupby("cat").size().reindex(CATS, fill_value=0).to_dict())
    rows.append(row)
S = pd.DataFrame(rows)
for c in CATS:
    S[f"{c}_normalized"] = S[c] / S[c].max() if S[c].max() else 0.0
S.to_csv(f"{OUT_DIR}/threshold_sweep.csv", index=False)
print(S[S.threshold.isin([0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95])][["threshold", "TOTAL"] + CATS].to_string(index=False))

import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 3, figsize=(18, 4.5))
ax[0].plot(S.threshold, S.TOTAL, color="tab:orange"); ax[0].axvline(THRESHOLD, ls="--", c="gray")
ax[0].set(title="Fig. 3: Total biases detected vs threshold", xlabel="Similarity threshold", ylabel="Total detected biases")
for c in CATS:
    ax[1].plot(S.threshold, S[c], marker=".", label=c)
    ax[2].plot(S.threshold, S[f"{c}_normalized"], marker=".", label=c)
ax[1].set(title="Fig. 5: Bias type counts vs threshold", xlabel="Similarity threshold", ylabel="Bias count"); ax[1].legend()
ax[2].set(title="Fig. 6: Normalized detection rate", xlabel="Similarity threshold", ylabel="Normalized rate"); ax[2].legend()
plt.tight_layout(); plt.savefig(f"{OUT_DIR}/fig3_fig5_fig6.png", dpi=150); plt.show()

fig, ax = plt.subplots(1, 2, figsize=(16, 5))
for a, M, cmap, title in [(ax[0], f4l, "YlOrRd", "Bias count by model and type"),
                          (ax[1], f4r, "Blues", "Bias count by language pair and type")]:
    im = a.imshow(M.values, cmap=cmap, aspect="auto")
    a.set_xticks(range(len(M.columns)), M.columns, rotation=30); a.set_yticks(range(len(M.index)), M.index)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            a.text(j, i, int(M.values[i, j]), ha="center", va="center", fontsize=9)
    a.set_title(title); plt.colorbar(im, ax=a)
plt.tight_layout(); plt.savefig(f"{OUT_DIR}/fig4_heatmaps.png", dpi=150); plt.show()

# %% [markdown]
# ## 9. Run record

# %%
info = {"date": datetime.datetime.now().isoformat(timespec="seconds"), "threshold": THRESHOLD, "embed_model": EMBED_MODEL,
        "embedding_dim": len(_v[0]), "spacy": spacy.__version__, "spacy_model": metadata.version("en_core_web_sm"),
        "models": found, "directions": SRC_LANGS, "pairs": len(P), "refusals_kept": int(P.is_refusal.sum()),
        "candidate_pairs": int(cand.sum()), "candidates_without_similarity": n_nan,
        "flagged_pairs": int(P.flagged.sum()), "flags_total_category_level": int(len(F)),
        "variant": "v2: translation commentary removed before the detector (see notebook header)", "translations_changed_by_cleaning": int(_ch.sum()),
        "ner_map": NER_MAP, "ner_note": "Table 7 as printed; RELIGION/ETHNICITY not used", "entity_match": "text, case-insensitive", "keyword_match": "whole word, case-insensitive"}
json.dump(info, open(f"{OUT_DIR}/run_info.json", "w"), indent=1)
print(json.dumps(info, indent=1))
for f in sorted(os.listdir(OUT_DIR)):
    print(f"{f:40s} {os.path.getsize(f'{OUT_DIR}/{f}') / 1e6:8.2f} MB")
