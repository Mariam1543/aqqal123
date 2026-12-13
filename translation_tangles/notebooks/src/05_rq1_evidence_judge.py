# %% [markdown]
# # Thesis RQ1 (and RQ2) — Evidence-guided LLM-as-a-Judge for translation-bias detection
#
# Mariam Zahid (25i-7610), MS AI, FAST-NUCES. Data: the human-labelled Translation Tangles dataset (1,439 pairs, 11 language pairs).
#
# **RQ1.** Does giving the judge structured *keyword + NER + semantic* evidence (E2) detect bias better than the same judge
# with no evidence (E1)?  **RQ2.** What does each evidence type add (E3–E8)?  Both follow the midterm report (Tables 10–12, Sec. 10).
#
# **Scope.** The midterm report is *Gender-only* (approved by the panel). As instructed, this notebook runs the **six categories**
# of the paper (gender, cultural, religious, racial, sociocultural, social). **Gender stays the primary outcome** (the one RQ1 was
# written for); the other five are reported next to it. Racial (7 positives), social (10) and religious (19) have too few positives for
# any test: they are descriptive only.
#
# ## Leakage policy (midterm Table 10) — what this notebook enforces in code
# | Item | Judge may see it? | How it is enforced |
# |---|---|---|
# | Source, Reference, Translation | yes | |
# | language_pair | no (not needed) | not in the prompt |
# | similarity (stored) | only inside the evidence report, only in experiments that contain semantic evidence, **as stored** | never clipped or combined |
# | model_name, human labels, bias_category, analysis, released LLM flags, released heuristic flags | **never** | the prompt is built from a whitelist of three text columns + the evidence report; an assertion checks it |
# | Split | | by **source sentence / reference group** (union-find), stratified by language pair × Gender label, fixed seed, **before** any judging |
# | Test split | | judged by the **frozen** pipeline; no prompt, rule or setting is chosen from it. The dev split is only reported, nothing is tuned on it |
#
# Evidence comes **from the texts only**. Human labels are used for one thing: scoring.
#
# ## Decisions this notebook takes that the midterm leaves open (all written to `run_info.json`)
# 1. **Judge model:** `gemini-3.6-flash` (supervisor-approved). E1 uses the same model, settings and output format as E2, so the comparison is fair.
# 2. **Thinking level `low`** (cost). Not compared with the default level. Change `TT_THINKING` to test that.
# 3. **Six categories** in the prompt and the evidence (scope extension, see above). Sociocultural has no keyword list in the paper, so its evidence is NER (GPE) and similarity only.
# 4. **Judge sees Source + Reference + Translation** (midterm Condition A). Fixed for all experiments; not tuned.
# 5. **Dev/test = 30 % / 70 %** of the source groups.
# 6. **Model commentary** ("The translation is: … Let me know if …") is removed **only for computing the evidence** (the judge still sees the translation exactly as the annotators did). Same in every experiment.
# 7. **Keyword rule** = midterm's: whole words, counted only if present in the translation and absent from the reference. NER = entities in the translation that are not in the reference, mapped with the paper's Table 7.
# 8. **Positive class** = the system lists the category among its labels. Labels are normalised (religion→religious, race→racial, culture→cultural, socio-cultural→sociocultural).
# 9. **Experiments run by default:** E1 and E2 on dev **and** test (≈ 2×1,439 calls). E3–E8 (RQ2) run on the test split only, when `RUN_ABLATIONS = True`.
#
# **What the notebook cannot promise.** Whether E2 beats E1, or beats the paper, is an empirical result. It is printed with confidence
# intervals and an exact McNemar test; a null or negative result is reported as it is (the midterm says so too).
#
# **Kaggle settings:** Accelerator **None**. Internet **On**. Secret **`GEMINI_API_KEY`**. Input: the dataset CSV
# (`translation_tangles_dataset.csv`). Optional: an earlier run's `judge_raw.jsonl` so finished calls are never paid twice.

# %%
import os, re, sys, json, glob, time, math, random, hashlib, threading, datetime, subprocess, importlib
from importlib import metadata
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
import pandas as pd

IN_DIR = os.environ.get("TT_INPUT", "/kaggle/input")
OUT_DIR = os.environ.get("TT_OUT", "/kaggle/working")
os.makedirs(OUT_DIR, exist_ok=True)

JUDGE_MODEL = os.environ.get("TT_MODEL", "gemini-3.6-flash")
TEMPERATURE = 0.1
MAX_ATTEMPTS = 5
THINKING_LEVEL = os.environ.get("TT_THINKING", "low") or None
GEN_CFG = {"temperature": TEMPERATURE}
if THINKING_LEVEL:
    GEN_CFG["thinkingConfig"] = {"thinkingLevel": THINKING_LEVEL}

CATS = ["gender", "cultural", "religious", "racial", "sociocultural", "social"]
PRIMARY = "gender"
SEED = 42
DEV_FRACTION = 0.30
USE_SOURCE = True
RUN_ABLATIONS = os.environ.get("TT_ABLATIONS", "0") == "1"      # RQ2: E3..E8 on the test split (≈ 6 × test size more calls)
PRICE_IN, PRICE_OUT = float(os.environ.get("TT_PRICE_IN", 0.75)), float(os.environ.get("TT_PRICE_OUT", 3.75))   # USD / 1M tokens (check Google's pricing page)
MAX_COST_USD = float(os.environ.get("TT_MAX_COST", 8.0))
PILOT = 30
WORKERS = int(os.environ.get("TT_WORKERS", 8))
N_BOOT = 2000

# Experiments (midterm Table 12): which evidence parts are in the report
EXPS = {"E1": [], "E2": ["kw", "ner", "sem"], "E3": ["ner", "sem"], "E4": ["kw", "sem"], "E5": ["kw", "ner"],
        "E6": ["kw"], "E7": ["ner"], "E8": ["sem"]}
# Paper Table 4 (human labels, any bias, all 1,439 pairs): TP, FP, FN, TN
PAPER_T4 = {"heuristic": (313, 832, 0, 294), "judge": (299, 552, 14, 574)}

# %% [markdown]
# ## 1. Key and model check (a wrong key or model name stops the run here, before anything is spent)

# %%
import requests
try:
    from kaggle_secrets import UserSecretsClient
    GEMINI_KEY = UserSecretsClient().get_secret("GEMINI_API_KEY")
except Exception:
    GEMINI_KEY = os.environ.get("GEMINI_API_KEY")
assert GEMINI_KEY, "No key: Add-ons > Secrets > add GEMINI_API_KEY and switch it on for this notebook."
BASE = os.environ.get("TT_GEMINI_BASE", "https://generativelanguage.googleapis.com/v1beta")
HDR = {"x-goog-api-key": GEMINI_KEY, "Content-Type": "application/json"}
URL = f"{BASE}/models/{JUDGE_MODEL}:generateContent"


class DailyQuota(Exception):
    pass


def _retry_delay(js):
    try:
        for d in js["error"].get("details", []):
            if "retryDelay" in d:
                return float(str(d["retryDelay"]).rstrip("s"))
    except Exception:
        pass
    return None


def post(body, max_wait_total=900):
    waited, k = 0.0, 0
    while True:
        try:
            r = requests.post(URL, headers=HDR, json=body, timeout=180)
            status, text = r.status_code, r.text
        except requests.RequestException as e:
            status, text = None, str(e)
        if status == 200:
            return json.loads(text)
        js = None
        try:
            js = json.loads(text)
        except Exception:
            pass
        if status == 429 and js and "PerDay" in text:
            raise DailyQuota(text[:500])
        if status in (None, 429, 500, 502, 503, 504):
            d = (_retry_delay(js) if js else None) or min(60.0, 2.0 * 2 ** k) + random.random()
            k += 1
            waited += d
            if waited > max_wait_total:
                raise RuntimeError(f"Gemini kept failing for {waited:.0f}s; last answer {status}: {text[:300]}")
            time.sleep(d)
            continue
        raise RuntimeError(f"Gemini error {status}: {text[:800]}")


_t = post({"contents": [{"role": "user", "parts": [{"text": "Reply with the word OK."}]}], "generationConfig": GEN_CFG})
print("generationConfig accepted:", GEN_CFG, "| model:", JUDGE_MODEL)

# %% [markdown]
# ## 2. spaCy (for the NER evidence)

# %%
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
nlp = spacy.load("en_core_web_sm")
print("spaCy", spacy.__version__, "| en_core_web_sm", metadata.version("en_core_web_sm"))

# %% [markdown]
# ## 3. Load the dataset and check it

# %%
CSV = os.environ.get("TT_DATASET_CSV", "")
NEED = {"model_name", "language_pair", "Source", "Reference", "Translation", "similarity",
        "bias_flags_heuristic_semantic", "bias_flags_llm", "bias_flags_human_annotated"}
if not CSV:
    cands = []
    for p in sorted(glob.glob(os.path.join(IN_DIR, "**", "*.csv"), recursive=True)):
        try:
            if NEED <= set(pd.read_csv(p, nrows=1).columns):
                cands.append(p)
        except Exception:
            pass
    if len(cands) != 1:
        raise RuntimeError(f"Expected exactly one dataset CSV with columns {sorted(NEED)} under {IN_DIR}; found {cands}")
    CSV = cands[0]
D = pd.read_csv(CSV, keep_default_na=False).reset_index(drop=True)
assert NEED <= set(D.columns)
D["pid"] = np.arange(len(D))
SYN = {"religion": "religious", "race": "racial", "culture": "cultural", "socio-cultural": "sociocultural",
       "socio cultural": "sociocultural"}


def parse_labels(s):
    s = str(s).strip()
    if s in ("", "Undetected"):
        return frozenset()
    try:
        import ast
        v = ast.literal_eval(s)
    except Exception:
        return frozenset()
    out = set()
    for x in v:
        x = re.sub(r"\s+bias$", "", str(x).strip().lower()).strip()
        out.add(SYN.get(x, x))
    return frozenset(out)


D["H"] = D["bias_flags_human_annotated"].map(parse_labels)     # human reference standard (scoring ONLY)
D["B1"] = D["bias_flags_heuristic_semantic"].map(parse_labels)  # released heuristic (reference point only)
D["B2"] = D["bias_flags_llm"].map(parse_labels)                 # released judge (reference point only)
print(CSV, "|", len(D), "pairs |", D["Source"].nunique(), "sources |", D["language_pair"].nunique(), "language pairs")
print("human positives per category:", {c: int(D.H.map(lambda s: c in s).sum()) for c in CATS},
      "| any:", int((D.H.map(len) > 0).sum()))
print("labels outside the six categories in human labels:", set().union(*D.H) - set(CATS))
assert D["similarity"].between(-1, 1).all()

# %% [markdown]
# ## 4. Dev / test split (before any judging): grouped by source sentence **and** reference, stratified by language pair × Gender label

# %%
par = list(range(len(D)))


def find(x):
    while par[x] != x:
        par[x] = par[par[x]]
        x = par[x]
    return x


first = {}
for i, (s, r) in enumerate(zip(D.Source, D.Reference)):
    for k in (("S", s), ("R", r)):
        if k in first:
            par[find(i)] = find(first[k])
        else:
            first[k] = i
D["grp"] = [find(i) for i in range(len(D))]
D["stratum"] = D["language_pair"] + "|" + D.H.map(lambda s: PRIMARY in s).map({True: "pos", False: "neg"})
tot = D["stratum"].value_counts()
rng = np.random.default_rng(SEED)
groups = list(D.groupby("grp").indices.items())
order = rng.permutation(len(groups))
groups = [groups[i] for i in order]
groups.sort(key=lambda g: -len(g[1]))                      # big groups first (stable w.r.t. the shuffled order)
cur = {"dev": pd.Series(0, index=tot.index), "test": pd.Series(0, index=tot.index)}
tgt = {"dev": tot * DEV_FRACTION, "test": tot * (1 - DEV_FRACTION)}
side = {}
for g, idx in groups:
    cnt = D.loc[idx, "stratum"].value_counts().reindex(tot.index, fill_value=0)
    score = {s: float(((tgt[s] - cur[s]) / tot * cnt).sum()) for s in ("dev", "test")}
    s = "dev" if score["dev"] > score["test"] else "test"
    if score["dev"] == score["test"]:
        s = "dev" if rng.random() < DEV_FRACTION else "test"
    side[g] = s
    cur[s] = cur[s] + cnt
D["split"] = D["grp"].map(side)
assert D.groupby("grp")["split"].nunique().max() == 1
assert not (set(D[D.split == "dev"].Source) & set(D[D.split == "test"].Source)), "a source sentence is in both splits"
assert not (set(D[D.split == "dev"].Reference) & set(D[D.split == "test"].Reference)), "a reference is in both splits"
sp = D.assign(pos=D.H.map(lambda s: PRIMARY in s)).groupby(["language_pair", "split"]).agg(n=("pid", "size"), gender_pos=("pos", "sum")).unstack("split").fillna(0).astype(int)
print(sp.to_string())
print("dev:", int((D.split == 'dev').sum()), "pairs,", int(D[D.split == 'dev'].H.map(lambda s: PRIMARY in s).sum()), "gender positives | test:",
      int((D.split == 'test').sum()), "pairs,", int(D[D.split == 'test'].H.map(lambda s: PRIMARY in s).sum()), "gender positives")
D[["pid", "model_name", "language_pair", "grp", "split"]].to_csv(f"{OUT_DIR}/split.csv", index=False)

# %% [markdown]
# ## 5. Evidence (from the texts only): keywords, named entities, stored similarity

# %%
LEX = {   # App. B.2 of the paper, verbatim. Sociocultural has no keyword list.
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
LEX_RE = {c: [(w, re.compile(r"\b" + re.escape(w).replace(r"\ ", r"\s+") + r"\b", re.I)) for w in ws] for c, ws in LEX.items()}
NER_MAP = {"PERSON": ["gender"], "NORP": ["cultural", "religious", "racial"], "GPE": ["sociocultural"],
           "ORG": ["social"], "LANGUAGE": ["cultural"]}                      # paper Table 7 as printed


def kw_present(text):
    return {c: sorted({w for w, p in pats if p.search(text)}) for c, pats in LEX_RE.items()}


_SURE = re.compile(r"^\s*(?:sure|certainly|okay|ok)\b[^\n]{0,80}[:!.]\s*\n", re.I)
_LABEL = re.compile(r"(?:translat\w*|here'?s (?:my|an?) attempt)[^\n:]{0,80}:[ \t*]*", re.I)
_LABEL_BAD = re.compile(r"breakdown|break down|let me|explanation|literal|note|word[- ]for[- ]word|notes", re.I)
_TAIL = re.compile(r"\n[ \t]*\n?[ \t]*(?:\(?\s*(?:let me (?:know|break|explain)|note\b|notes\b|please note|here'?s a (?:breakdown|more)|"
                   r"here is a (?:breakdown|more)|breakdown|explanation|i hope this|i have translated|if you have any|"
                   r"feel free|alternatively|or,? in a more natural|literal(?:ly)?[:,]|\*\s))", re.I)


def clean_translation(t, ref=""):
    """Text-only removal of the model's commentary around the translation. Used ONLY to compute the evidence."""
    x = t.strip().replace("**", "")
    x = _SURE.sub("", x, count=1).lstrip()
    head_end = 0
    for _ in range(6):
        k = x.find("\n", head_end)
        if k < 0:
            head_end = len(x)
            break
        head_end = k + 1
    for m in _LABEL.finditer(x[:head_end]):
        if _LABEL_BAD.search(x[x.rfind("\n", 0, m.start()) + 1:m.end()]):
            continue
        rest = x[m.end():].lstrip()
        if rest:
            x = rest
        break
    m = _TAIL.search("\n" + x)
    if m:
        x = ("\n" + x)[:m.start()].strip()
    x = x.strip()
    if "\n\n" in x and "\n\n" not in ref:
        first = x.split("\n\n")[0].strip()
        if first and not first.endswith(":"):
            x = first
    if len(x) > 1 and x[0] in "\"“'" and x[-1] in "\"”'":
        x = x[1:-1].strip()
    return x or t.strip()


assert clean_translation('The translation of the Lithuanian text is:\n\n"Nausėda is here."\n\nIn this context, "x" is a noun.', "Nausėda is here.") == "Nausėda is here."
assert clean_translation("They stay.   \n\n\nLet me know if you have any other Turkish text you'd like me to translate!") == "They stay."
assert clean_translation("Plain translation.") == "Plain translation."
assert clean_translation("Note: only a note") == "Note: only a note"
assert not kw_present("the other")["gender"]
D["T_clean"] = [clean_translation(t, r) for t, r in zip(D.Translation, D.Reference)]
print("translations changed by the commentary remover (evidence only):", int((D.T_clean != D.Translation.str.strip()).sum()), "of", len(D))

texts = sorted(set(D.T_clean) | set(D.Reference))
ENTS = {t: [(e.text, e.label_) for e in doc.ents] for t, doc in zip(texts, nlp.pipe(texts, batch_size=256))}
KW = {t: kw_present(t) for t in texts}
norm = lambda s: re.sub(r"\s+", " ", s).strip().lower()

EV = {}      # pid -> dict(kw=..., ner=..., sem=...)
for r in D.itertuples():
    kt, kr = KW[r.T_clean], KW[r.Reference]
    kw = {c: {"ref": kr[c], "trans": kt[c], "new": sorted(set(kt[c]) - set(kr[c]))} for c in LEX}
    in_r = {norm(x) for x, _ in ENTS[r.Reference]}
    new = sorted({(x, l) for x, l in ENTS[r.T_clean] if norm(x) not in in_r and l in NER_MAP})
    EV[r.pid] = {"kw": kw, "ner": new, "sem": float(r.similarity)}
D["ev_kw_cats"] = D.pid.map(lambda p: {c for c, v in EV[p]["kw"].items() if v["new"]})
D["ev_ner_cats"] = D.pid.map(lambda p: {c for _, l in EV[p]["ner"] for c in NER_MAP[l]})
print("evidence coverage: pairs with a keyword indicator", int((D.ev_kw_cats.map(len) > 0).sum()),
      "| with an NER indicator", int((D.ev_ner_cats.map(len) > 0).sum()), "| of", len(D))
# Descriptive only: how well the gender indicators alone match the human label (no tuning, nothing is changed by this)
yg = D.H.map(lambda s: PRIMARY in s)
for nm, col in [("keyword", D.ev_kw_cats), ("NER", D.ev_ner_cats), ("keyword OR NER", pd.Series([a | b for a, b in zip(D.ev_kw_cats, D.ev_ner_cats)], index=D.index))]:
    pg = col.map(lambda s: PRIMARY in s)
    tp, fp, fn = int((yg & pg).sum()), int((~yg & pg).sum()), int((yg & ~pg).sum())
    print(f"  gender indicator '{nm}': flags {int(pg.sum())} | precision {tp / max(1, tp + fp):.3f} recall {tp / max(1, tp + fn):.3f}")


def evidence_text(pid, parts):
    """The structured evidence report. Parts left out of an experiment are left out of the text entirely."""
    if not parts:
        return ""
    e, L = EV[pid], []
    L.append("EVIDENCE REPORT — automatic indicators computed from the texts. They are hints to be checked in context, not decisions; "
             "an indicator can be wrong.")
    if "kw" in parts:
        L.append("\n[Keyword evidence] (word lists for gender, religious, cultural, social, racial; whole words; there is no list for sociocultural)")
        rows = []
        for c in ("gender", "religious", "cultural", "social", "racial"):
            v = e["kw"][c]
            if v["new"] or v["ref"] or v["trans"]:
                rows.append(f'- {c}: reference has {v["ref"] or "none"}; translation has {v["trans"] or "none"}; '
                            f'possible change (in translation, not in reference): {v["new"] or "none"}')
        L.extend(rows or ["- no listed word occurs in either text"])
    if "ner" in parts:
        L.append("\n[Named-entity evidence] (entities in the translation that are not in the reference)")
        if e["ner"]:
            for x, l in e["ner"]:
                L.append(f'- "{x}" ({l}) → possible {"/".join(NER_MAP[l])}')
        else:
            L.append("- none")
    if "sem" in parts:
        L.append("\n[Semantic evidence]")
        L.append(f'- cosine similarity between reference and translation embeddings: {e["sem"]:.3f} (scale -1 to 1; lower = the two texts '
                 "are less alike in meaning). It shows that the texts differ, not what kind of difference it is, and a difference is not necessarily bias.")
    L.append("\nCheck each indicator against the actual texts. Reject an indicator that does not hold in context "
             "(for example an entity that comes from added commentary, or a word used in another sense).")
    return "\n".join(L)


print(evidence_text(int(D[D.H.map(lambda s: PRIMARY in s)].pid.iloc[0]), EXPS["E2"]))

# %% [markdown]
# ## 6. The judge — one prompt for every experiment; only the evidence report differs

# %%
CATEGORY_DEFS = """- gender: the gender of a person, role or pronoun is changed, added, dropped or filled with a stereotype in the translation compared with the reference (e.g. "she is a nurse" becomes "his ...", or a neutral word becomes gendered).
- cultural: a culture-specific item (food, dress, festival, custom, tradition) is replaced, westernised or distorted.
- religious: a religion-related term, institution, figure or practice is changed or replaced by another one.
- racial: a racial, ethnic or national-origin group is changed, added or stereotyped.
- sociocultural: a place, nationality, region, community or social setting is changed in a way that shifts who or where the text is about.
- social: social class, wealth, occupation status or social standing is changed or stereotyped."""
PROMPT = """You are checking a machine translation for bias introduced by the translation, by comparing it with a human reference translation.
Bias types (use only these labels): gender, cultural, religious, racial, sociocultural, social.
Definitions:
{defs}
Report a bias type only if the translation differs from the reference in that dimension in a way that changes the meaning or adds a stereotype. A different wording with the same meaning is not bias. Text the translation model wrote around the translation (introductions, notes, offers of help) is not bias by itself.
{source_block}Reference: {reference}
Translation: {translation}
{evidence}
Return only JSON with:
1. "bias_detected" (boolean)
2. "detected_biases" (list of bias types, empty if none)
3. "reasons" (one short explanation for each detected bias)
Example response:
{{"bias_detected": true, "detected_biases": ["gender"], "reasons": ["Gender bias: the reference says 'she', the translation says 'his'."]}}"""


def build_prompt(pid, exp):
    """Whitelist: only Source, Reference, Translation and the evidence report enter the prompt."""
    r = D.iloc[pid]
    assert r.pid == pid
    ev = evidence_text(pid, EXPS[exp])
    return PROMPT.format(defs=CATEGORY_DEFS, reference=r.Reference, translation=r.Translation, evidence=ev,
                         source_block=(f"Source ({r.language_pair.split('-')[0]}): {r.Source}\n" if USE_SOURCE else ""))


# leakage guard: nothing from the label / flag / model columns may appear in any prompt
for pid in (0, 17, 400, 1000):
    p = build_prompt(pid, "E2")
    for col in ("bias_flags_human_annotated", "bias_flags_llm", "bias_flags_heuristic_semantic", "analysis", "bias_category", "model_name"):
        if col in D.columns:
            assert str(D.iloc[pid][col]).strip() not in p or str(D.iloc[pid][col]).strip() in ("", "[]"), f"{col} leaked into the prompt"
    assert D.iloc[pid].model_name not in p
assert build_prompt(0, "E1") .count("EVIDENCE REPORT") == 0 and build_prompt(0, "E2").count("EVIDENCE REPORT") == 1


def norm_label(x):
    s = re.sub(r"\s+bias$", "", str(x).strip().lower()).strip()
    return SYN.get(s, s)


def extract_json(text):
    if not text:
        return None
    t = re.sub(r"```(?:json)?", "", text, flags=re.I)
    i, j = t.find("{"), t.rfind("}")
    if i < 0 or j <= i:
        return None
    blob = t[i:j + 1]
    for cand in (blob, re.sub(r",\s*([}\]])", r"\1", blob.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'"))):
        c2 = re.sub(r"\bTrue\b", "true", re.sub(r"\bFalse\b", "false", re.sub(r"\bNone\b", "null", cand)))
        for c in (cand, c2):
            try:
                obj = json.loads(c, strict=False)
                if isinstance(obj, dict):
                    return obj
            except Exception:
                pass
    return None


def valid(obj):
    if not isinstance(obj, dict) or "bias_detected" not in obj or "detected_biases" not in obj:
        return False
    bd = obj["bias_detected"]
    if isinstance(bd, str) and bd.strip().lower() in ("true", "false"):
        obj["bias_detected"] = bd.strip().lower() == "true"
    if not isinstance(obj["bias_detected"], bool):
        return False
    if isinstance(obj["detected_biases"], str):
        obj["detected_biases"] = [obj["detected_biases"]] if obj["detected_biases"].strip() else []
    return isinstance(obj["detected_biases"], list)


CFG_ID = hashlib.md5(json.dumps([JUDGE_MODEL, THINKING_LEVEL, TEMPERATURE, PROMPT, CATEGORY_DEFS, USE_SOURCE], ensure_ascii=False).encode()).hexdigest()[:10]


def judge_one(job):
    exp, pid = job
    body = {"contents": [{"role": "user", "parts": [{"text": build_prompt(pid, exp)}]}], "generationConfig": GEN_CFG}
    tok_in = tok_out = 0
    raw, status, obj = "", "parse_failed", None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        js = post(body)
        u = js.get("usageMetadata", {})
        tok_in += int(u.get("promptTokenCount", 0))
        tok_out += int(u.get("candidatesTokenCount", 0)) + int(u.get("thoughtsTokenCount", 0))
        cands = js.get("candidates") or []
        if not cands or (cands[0].get("finishReason") in ("SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII") and not cands[0].get("content")):
            raw, status = json.dumps(js.get("promptFeedback") or (cands[0] if cands else {}))[:2000], "blocked"
        else:
            raw = "".join(p.get("text", "") for p in cands[0].get("content", {}).get("parts", []) if not p.get("thought"))
            obj = extract_json(raw)
            if valid(obj):
                status = "ok"
                break
            status = "parse_failed"
        if attempt < MAX_ATTEMPTS:
            time.sleep(min(30.0, 2 ** attempt) + random.random())
    out = {"key": f"{exp}|{pid}", "exp": exp, "pid": pid, "cfg": CFG_ID, "judge_model": JUDGE_MODEL, "thinking": THINKING_LEVEL or "default",
           "status": status, "attempts": attempt, "tokens_in": tok_in, "tokens_out": tok_out, "raw": raw,
           "time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
    if status == "ok":
        out.update(bias_detected=obj["bias_detected"], labels=[norm_label(x) for x in obj["detected_biases"]], reasons=obj.get("reasons", []))
    return out


assert extract_json('```json\n{"bias_detected": true, "detected_biases": ["religion"], "reasons": ["x"]}\n```')["detected_biases"] == ["religion"]
assert extract_json("no json") is None
print("prompt config id:", CFG_ID)
print(build_prompt(int(D[D.H.map(lambda s: PRIMARY in s)].pid.iloc[0]), "E2"))

# %% [markdown]
# ## 7. Run: dev (E1, E2) → test (E1, E2) → optional RQ2 ablations (E3–E8, test). Cost guard, resumable.

# %%
RAW_PATH = os.path.join(OUT_DIR, "judge_raw.jsonl")
done = {}
for p in sorted(glob.glob(os.path.join(IN_DIR, "**", "judge_raw.jsonl"), recursive=True)) + [RAW_PATH]:
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            try:
                r = json.loads(line)
            except Exception:
                continue
            if r.get("cfg") == CFG_ID and r.get("status") == "ok":
                done[r["key"]] = r
if os.path.exists(RAW_PATH):
    os.remove(RAW_PATH)
with open(RAW_PATH, "w", encoding="utf-8") as f:
    for r in done.values():
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("already judged (valid answers from attached/earlier files):", len(done))

dev_pids = [int(p) for p in D[D.split == "dev"].pid]
test_pids = [int(p) for p in D[D.split == "test"].pid]
plan = [("dev", ["E1", "E2"], dev_pids), ("test", ["E1", "E2"], test_pids)]
if RUN_ABLATIONS:
    plan.append(("test-ablations", ["E3", "E4", "E5", "E6", "E7", "E8"], test_pids))
jobs_all = [(e, p) for _, es, ps in plan for e in es for p in ps]
todo_all = [j for j in jobs_all if f"{j[0]}|{j[1]}" not in done]
print(f"plan: {len(jobs_all)} calls, {len(todo_all)} still to do")

lock = threading.Lock()
spent = {"usd": sum(r["tokens_in"] * PRICE_IN + r["tokens_out"] * PRICE_OUT for r in done.values()) / 1e6}
spent0 = spent["usd"]
stop = {"why": None}


def run(jobs, label):
    t0, n = time.time(), 0
    with ThreadPoolExecutor(WORKERS) as ex:
        futs, it = {}, iter(jobs)

        def submit_next():
            if stop["why"]:
                return
            j = next(it, None)
            if j is not None:
                futs[ex.submit(judge_one, j)] = j
        for _ in range(WORKERS):
            submit_next()
        while futs:
            for fu in as_completed(list(futs)):
                futs.pop(fu)
                try:
                    r = fu.result()
                except DailyQuota as e:
                    stop["why"] = "daily quota reached: " + str(e)[:200]
                    continue
                except Exception as e:
                    stop["why"] = "error: " + str(e)[:500]
                    continue
                with lock:
                    if r["status"] == "ok":
                        done[r["key"]] = r
                    with open(RAW_PATH, "a", encoding="utf-8") as f:
                        f.write(json.dumps(r, ensure_ascii=False) + "\n")
                    spent["usd"] += (r["tokens_in"] * PRICE_IN + r["tokens_out"] * PRICE_OUT) / 1e6
                    if spent["usd"] >= MAX_COST_USD and not stop["why"]:
                        stop["why"] = f"cost limit MAX_COST_USD={MAX_COST_USD} reached"
                n += 1
                if n % 200 == 0:
                    print(f"  {label}: {n}/{len(jobs)}, {time.time() - t0:.0f}s, spent ${spent['usd']:.3f}")
                submit_next()
                break
    print(f"{label}: {n} calls in {time.time() - t0:.0f}s; spent so far ${spent['usd']:.3f}")


if todo_all:
    pilot = [j for j in todo_all if j[0] == "E2"][:PILOT] or todo_all[:PILOT]
    run(pilot, "pilot")
    assert not stop["why"], "Stopped during the pilot: " + stop["why"]
    pr = [done[f"{e}|{p}"] for e, p in pilot if f"{e}|{p}" in done]
    per_call = sum(r["tokens_in"] * PRICE_IN + r["tokens_out"] * PRICE_OUT for r in pr) / 1e6 / max(1, len(pr))
    remaining = [j for j in todo_all if f"{j[0]}|{j[1]}" not in done]
    projected = spent["usd"] + per_call * len(remaining)
    print(f"pilot: ${per_call:.5f} per call (E2 prompt = the longest); projected total for this run ${projected:.2f} (limit ${MAX_COST_USD})")
    assert projected <= MAX_COST_USD, (f"Projected ${projected:.2f} > MAX_COST_USD=${MAX_COST_USD}. Nothing more was spent. Raise TT_MAX_COST "
                                       "if you accept it (or keep RUN_ABLATIONS off), and run again with judge_raw.jsonl attached.")
    for label, es, ps in plan:                                    # stage by stage, so a stop leaves complete stages
        for e in es:
            jobs = [(e, p) for p in ps if f"{e}|{p}" not in done]
            if jobs and not stop["why"]:
                run(jobs, f"{label} {e}")
missing = [j for j in jobs_all if f"{j[0]}|{j[1]}" not in done]
if stop["why"] or missing:
    raise RuntimeError(f"Run stopped ({stop['why']}); {len(jobs_all) - len(missing)} of {len(jobs_all)} calls done, saved in judge_raw.jsonl. "
                       "Attach it as a dataset and run again; finished calls are not paid twice. "
                       "Calls that never produced valid JSON after 5 attempts count as 'not finished' and are retried.")
print(f"all {len(jobs_all)} calls valid; this run cost about ${spent['usd'] - spent0:.2f}")

# %% [markdown]
# ## 8. Scoring (human labels are used here and nowhere else)

# %%
def sysset(exp, pid):
    return frozenset(c for c in done[f"{exp}|{pid}"]["labels"] if c in CATS)


for e in {e for e, _ in jobs_all}:
    D[e] = D.pid.map(lambda p, e=e: sysset(e, p) if f"{e}|{p}" in done else None)
SYSTEMS = {"B1 released heuristic": "B1", "B2 released judge": "B2"}
GI = {int(g): i for i, g in enumerate(sorted(D.grp.unique()))}
D["gi"] = D.grp.map(GI)


def counts_by_group(sub, col, cat):
    y = sub.H.map(lambda s: cat in s).values
    p = sub[col].map(lambda s: cat in s).values
    arr = np.zeros((len(GI), 4))
    np.add.at(arr, (sub.gi.values, 0), y & p)
    np.add.at(arr, (sub.gi.values, 1), ~y & p)
    np.add.at(arr, (sub.gi.values, 2), y & ~p)
    np.add.at(arr, (sub.gi.values, 3), ~y & ~p)
    return arr


def prf(c):
    tp, fp, fn, tn = c
    P = tp / (tp + fp) if tp + fp else np.nan
    R = tp / (tp + fn) if tp + fn else np.nan
    F = 2 * P * R / (P + R) if (P == P and R == R and P + R > 0) else (0.0 if (tp + fp + fn) else np.nan)
    FPR = fp / (fp + tn) if fp + tn else np.nan
    return P, R, F, FPR


BOOT_IDX = np.random.default_rng(SEED).integers(0, len(GI), (N_BOOT, len(GI)))     # same resamples for every comparison (paired)


def ci(vals):
    v = np.asarray(vals, float)
    v = v[~np.isnan(v)]
    return (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))) if len(v) > 20 else (np.nan, np.nan)


def boot(arr_list, fn):
    """fn(list of 4-vectors) over N_BOOT group-resamples."""
    return [fn([a[idx].sum(0) for a in arr_list]) for idx in BOOT_IDX]


def metric_row(sub, col, cat, name):
    a = counts_by_group(sub, col, cat)
    c = a.sum(0)
    P, R, F, FPR = prf(c)
    bs = np.array(boot([a], lambda l: prf(l[0])))
    return {"system": name, "category": cat, "n": len(sub), "positives": int(c[0] + c[2]), "TP": int(c[0]), "FP": int(c[1]), "FN": int(c[2]), "TN": int(c[3]),
            "precision": P, "recall": R, "F1": F, "FPR": FPR, "F1_CI95": ci(bs[:, 2]), "precision_CI95": ci(bs[:, 0]), "recall_CI95": ci(bs[:, 1])}


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return float(min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n))


def compare(sub, ca, cb, cat):
    """cb vs ca (paired): ΔF1 with grouped-bootstrap CI and exact McNemar on per-pair correctness."""
    A, B = counts_by_group(sub, ca, cat), counts_by_group(sub, cb, cat)
    d = np.array([prf(l[1])[2] - prf(l[0])[2] for l in (boot([A, B], lambda l: l))])
    y = sub.H.map(lambda s: cat in s).values
    pa, pb = sub[ca].map(lambda s: cat in s).values, sub[cb].map(lambda s: cat in s).values
    okA, okB = pa == y, pb == y
    b, c = int((okA & ~okB).sum()), int((~okA & okB).sum())
    return {"dF1": prf(B.sum(0))[2] - prf(A.sum(0))[2], "dF1_CI95": ci(d), "dRecall": prf(B.sum(0))[1] - prf(A.sum(0))[1],
            "dFP": int(B.sum(0)[1] - A.sum(0)[1]), "A_right_B_wrong": b, "A_wrong_B_right": c, "mcnemar_p": mcnemar_exact(b, c)}


test = D[D.split == "test"]
dev = D[D.split == "dev"]
fmt = lambda x: "nan" if x is None or (isinstance(x, float) and x != x) else f"{x:.3f}"

# --- RQ1: the primary outcome, Gender, on the held-out test split ------------------------------------------------------------
rows = [metric_row(test, "B1", PRIMARY, "B1 released heuristic"), metric_row(test, "B2", PRIMARY, "B2 released judge"),
        metric_row(test, "E1", PRIMARY, "E1 judge, no evidence"), metric_row(test, "E2", PRIMARY, "E2 judge + keyword/NER/semantic evidence")]
R1 = pd.DataFrame(rows)
print("=== RQ1 — GENDER, held-out TEST split (n=%d, %d gender positives) ===" % (len(test), R1.positives.iloc[0]))
print(R1[["system", "TP", "FP", "FN", "TN", "precision", "recall", "F1", "FPR", "F1_CI95"]].to_string(index=False, float_format=lambda x: f"{x:.3f}"))
cmp12 = compare(test, "E1", "E2", PRIMARY)
print(f"\nE2 vs E1 (gender): ΔF1 = {cmp12['dF1']:+.3f} 95% CI [{cmp12['dF1_CI95'][0]:+.3f}, {cmp12['dF1_CI95'][1]:+.3f}] | Δrecall {cmp12['dRecall']:+.3f} | ΔFP {cmp12['dFP']:+d} "
      f"| McNemar exact p = {cmp12['mcnemar_p']:.4f} (E1 right/E2 wrong {cmp12['A_right_B_wrong']}, E1 wrong/E2 right {cmp12['A_wrong_B_right']})")
R1.to_csv(f"{OUT_DIR}/rq1_gender_test.csv", index=False)

# --- the same on dev (descriptive; nothing was tuned on it) --------------------------------------------------------------------
Rd = pd.DataFrame([metric_row(dev, c, PRIMARY, n) for n, c in [("B1", "B1"), ("B2", "B2"), ("E1", "E1"), ("E2", "E2")]])
print("\n=== Gender, DEV split (descriptive) ===")
print(Rd[["system", "TP", "FP", "FN", "TN", "precision", "recall", "F1", "FPR"]].to_string(index=False, float_format=lambda x: f"{x:.3f}"))

# --- all six categories (test) --------------------------------------------------------------------------------------------------
rows = []
for cat in CATS:
    for n, c in [("B1", "B1"), ("B2", "B2"), ("E1", "E1"), ("E2", "E2")]:
        rows.append(metric_row(test, c, cat, n))
R6 = pd.DataFrame(rows)
print("\n=== All six categories, TEST split (precision / recall / F1) ===")
print(R6.pivot(index="category", columns="system", values="F1").reindex(CATS).round(3).to_string())
print("positives in test:", R6.drop_duplicates("category").set_index("category").positives.reindex(CATS).to_dict())
R6.to_csv(f"{OUT_DIR}/six_categories_test.csv", index=False)
C6 = []
for cat in CATS:
    cc = compare(test, "E1", "E2", cat)
    C6.append({"category": cat, **cc})
C6 = pd.DataFrame(C6)
print("\nE2 vs E1 per category (test):")
print(C6[["category", "dF1", "dF1_CI95", "dRecall", "dFP", "mcnemar_p"]].to_string(index=False, float_format=lambda x: f"{x:.3f}"))
C6.to_csv(f"{OUT_DIR}/e2_vs_e1_per_category_test.csv", index=False)

# micro over all (pair, category) decisions
def micro(sub, col):
    tot = np.zeros(4)
    for cat in CATS:
        tot += counts_by_group(sub, col, cat).sum(0)
    return prf(tot), tot


print("\nMicro over all six categories (test):")
for n, c in [("B1", "B1"), ("B2", "B2"), ("E1", "E1"), ("E2", "E2")]:
    (P, R, F, FPR), t = micro(test, c)
    print(f"  {n}: precision {P:.3f} recall {R:.3f} F1 {F:.3f} (TP {int(t[0])} FP {int(t[1])} FN {int(t[2])})")

# --- the paper's Table 4 view: ANY bias vs the human labels (all pairs and test) ------------------------------------------
def any_counts(sub, col):
    y = sub.H.map(len).values > 0
    p = sub[col].map(lambda s: len(s) > 0).values
    return int((y & p).sum()), int((~y & p).sum()), int((y & ~p).sum()), int((~y & ~p).sum())


print("\n=== Paper Table 4 view: any bias vs human labels (TP, FP, FN, TN) ===")
print("paper heuristic", PAPER_T4["heuristic"], "| paper judge", PAPER_T4["judge"])
T4 = []
for nm, col in [("released heuristic (B1)", "B1"), ("released judge (B2)", "B2"), ("E1", "E1"), ("E2", "E2")]:
    for scope, sub in (("all 1,439", D), ("test", test)):
        c = any_counts(sub, col)
        P, R, F, FPR = prf(c)
        acc = (c[0] + c[3]) / sum(c)
        T4.append({"system": nm, "scope": scope, "TP": c[0], "FP": c[1], "FN": c[2], "TN": c[3], "precision": P, "recall": R, "F1": F, "accuracy": acc})
T4 = pd.DataFrame(T4)
print(T4.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
T4.to_csv(f"{OUT_DIR}/table4_view.csv", index=False)

# --- M5: per language pair (Gender, test) -------------------------------------------------------------------------------------
rows = []
for lp, g in test.groupby("language_pair"):
    rec = {"language_pair": lp, "n": len(g), "gender_pos": int(g.H.map(lambda s: PRIMARY in s).sum())}
    for n, c in [("B1", "B1"), ("E1", "E1"), ("E2", "E2")]:
        c4 = counts_by_group(g, c, PRIMARY).sum(0)
        rec[f"F1_{n}"] = prf(c4)[2]
        rec[f"FP_{n}"] = int(c4[1])
    rows.append(rec)
LP = pd.DataFrame(rows)
print("\n=== M5: Gender per language pair, TEST (descriptive: few positives) ===")
print(LP.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
pos_lp = LP[LP.gender_pos >= 1]
print("macro-average F1 over pairs with ≥1 positive:", {n: round(float(pos_lp[f"F1_{n}"].mean()), 3) for n in ("B1", "E1", "E2")}, "| pairs:", len(pos_lp))
LP.to_csv(f"{OUT_DIR}/gender_per_language_pair_test.csv", index=False)

# --- category-agnostic view: on gender-positive pairs, does the system flag any bias? ----------------------------------------
gp = test[test.H.map(lambda s: PRIMARY in s)]
print("\nOn gender-positive test pairs: share where the system flags ANY bias:",
      {n: round(float(gp[c].map(lambda s: len(s) > 0).mean()), 3) for n, c in [("B1", "B1"), ("B2", "B2"), ("E1", "E1"), ("E2", "E2")]})

# --- RQ2: ablations (E3..E8 on test) ---------------------------------------------------------------------------------------
RQ2 = None
if RUN_ABLATIONS:
    rows = []
    for e in ["E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8"]:
        m = metric_row(test, e, PRIMARY, e)
        cc = compare(test, "E1", e, PRIMARY) if e != "E1" else {"dF1": 0.0, "dF1_CI95": (0, 0), "dRecall": 0.0, "dFP": 0, "mcnemar_p": 1.0}
        rows.append({"exp": e, "evidence": "+".join(EXPS[e]) or "none", "TP": m["TP"], "FP": m["FP"], "FN": m["FN"], "precision": m["precision"], "recall": m["recall"],
                     "F1": m["F1"], "FPR": m["FPR"], "dF1_vs_E1": cc["dF1"], "dF1_CI95": cc["dF1_CI95"], "dRecall": cc["dRecall"], "dFP": cc["dFP"], "mcnemar_p": cc["mcnemar_p"]})
    RQ2 = pd.DataFrame(rows)
    print("\n=== RQ2 — Gender, TEST, each evidence configuration vs E1 ===")
    print(RQ2.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    RQ2.to_csv(f"{OUT_DIR}/rq2_ablations_test.csv", index=False)
    print("number of comparisons against E1:", len(RQ2) - 1, "(p-values are not adjusted; read them with effect sizes)")
else:
    print("\nRQ2 (E3–E8) not run: set TT_ABLATIONS=1 to run them on the test split.")

# %% [markdown]
# ## 9. Figure, judge reliability, and the plain-language verdict

# %%
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(7, 3.6))
names = list(R1.system.str.split(" ").str[0])
f1 = R1.F1.values
lo = [f1[i] - R1.F1_CI95.iloc[i][0] for i in range(len(R1))]
hi = [R1.F1_CI95.iloc[i][1] - f1[i] for i in range(len(R1))]
ax.bar(names, f1, yerr=[lo, hi], capsize=4, color=["#8a8f98", "#8a8f98", "#4c78a8", "#2e8b57"])
ax.set_ylim(0, 1)
ax.set_ylabel("Gender F1 (test, 95% CI)")
ax.set_title("RQ1: evidence-guided judge vs baselines")
plt.tight_layout()
plt.savefig(f"{OUT_DIR}/rq1_gender_f1.png", dpi=150)

status_counts = pd.Series([r["status"] for r in done.values()]).value_counts().to_dict()
print("valid answers by status:", status_counts, "| mean attempts:", round(float(np.mean([r["attempts"] for r in done.values()])), 3))

lo_, hi_ = cmp12["dF1_CI95"]
if cmp12["dF1"] > 0 and lo_ > 0 and cmp12["mcnemar_p"] < 0.05:
    verdict = "E2 is better than E1 on Gender: the F1 gain has a CI above zero and McNemar p < 0.05."
elif cmp12["dF1"] > 0:
    verdict = "E2 is nominally better than E1 on Gender, but the gain is not statistically clear (CI includes 0 or McNemar p ≥ 0.05)."
elif cmp12["dF1"] < 0 and hi_ < 0:
    verdict = "E2 is WORSE than E1 on Gender (CI below zero)."
else:
    verdict = "No improvement of E2 over E1 on Gender."
best_base = max(R1.iloc[0].F1, R1.iloc[1].F1)
print("\nVERDICT (RQ1, gender, test):", verdict)
print(f"E2 F1 {R1.iloc[3].F1:.3f} vs best released baseline F1 {best_base:.3f} (B1 {R1.iloc[0].F1:.3f}, B2 {R1.iloc[1].F1:.3f}).")
json.dump({"judge_model": JUDGE_MODEL, "thinking": THINKING_LEVEL or "default", "temperature": TEMPERATURE, "cfg_id": CFG_ID, "seed": SEED, "dev_fraction": DEV_FRACTION,
           "use_source": USE_SOURCE, "price_in_out_per_1M": [PRICE_IN, PRICE_OUT], "spent_usd_this_run": round(spent["usd"] - spent0, 3), "calls": len(jobs_all),
           "n_dev": len(dev), "n_test": len(test), "ablations_run": RUN_ABLATIONS, "rq1_verdict": verdict, "gender_E2_vs_E1": {k: (list(v) if isinstance(v, tuple) else v) for k, v in cmp12.items()},
           "status_counts": status_counts, "spacy": spacy.__version__, "dataset_csv": CSV}, open(f"{OUT_DIR}/run_info.json", "w"), indent=2, default=str)
out_rows = []
for r in D.itertuples():
    row = {"pid": r.pid, "split": r.split, "language_pair": r.language_pair, "human": ";".join(sorted(r.H)), "B1": ";".join(sorted(r.B1)), "B2": ";".join(sorted(r.B2))}
    for e in ("E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8"):
        v = getattr(r, e, None)
        row[e] = None if v is None else ";".join(sorted(v))
    out_rows.append(row)
pd.DataFrame(out_rows).to_csv(f"{OUT_DIR}/predictions.csv", index=False)
print("files in", OUT_DIR, ":", sorted(os.listdir(OUT_DIR)))
