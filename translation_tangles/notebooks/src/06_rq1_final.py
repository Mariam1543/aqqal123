# %% [markdown]
# # Thesis RQ1 — Evidence-guided LLM-as-a-Judge for translation bias (all six categories) — final run notebook
#
# Mariam Zahid (25i-7610), MS AI, FAST-NUCES. Data: the human-labelled Translation Tangles dataset (1,439 pairs, 11 language pairs).
#
# **RQ1.** Does a judge given structured *keyword + NER + semantic* evidence (**E2**) detect bias better than the same judge with no
# evidence (**E1**)? Both are compared with the paper's released heuristic (**B1**) and released judge (**B2**) on the same held-out test pairs.
# All six categories (gender, cultural, religious, racial, sociocultural, social) are judged in every call. See `RQ1_METHOD.md` in the repo.
#
# ## Built to get the most out of ONE paid run
# * **Settings are chosen automatically on the dev split, by rules fixed in advance**, then frozen; the test split is judged once:
#   1. *Thinking level*: the first of `THINKING_CANDIDATES` ("medium", then "low") whose measured pilot cost fits `MAX_COST_USD`.
#      The choice uses cost only, never labels.
#   2. *Source sentence in the prompt or not* (midterm: decided on dev): E2 is run on dev both ways; the version with the higher
#      dev micro-F1 over six categories is used for every test experiment (ties or a gain ≤ 0.01 keep the source, midterm Condition A).
# * **Category definitions and 8 worked examples come from the DEV split only** (read by hand from dev pairs and their dev labels;
#   the groups of these examples are left out of dev scoring). E1 and E2 receive exactly the same definitions and examples, so the
#   RQ1 comparison stays fair: the only difference between E1 and E2 is the evidence report.
# * **JSON schema** output (enum of the six labels) → no invalid answers or retries; reasons are written before the labels.
# * **Static prompt first, pair last** → Gemini's implicit prompt caching can make the repeated part cheaper (not guaranteed;
#   the cost guard counts cached tokens at the full price, so it never under-estimates).
# * **Midterm threats handled:** judge nondeterminism (60 test pairs re-judged for E1 and E2, agreement reported); everything
#   recorded in `run_info.json`; resumable (`judge_raw.jsonl`) so no call is ever paid twice.
#
# ## Leakage policy (midterm Table 10), enforced in code
# Judge sees only Source (if chosen on dev), Reference, Translation, the fixed instructions/definitions/examples, and in E2 the evidence
# report. Never: model_name, human labels, bias_category, analysis, released flags. Split by source/reference group, stratified by language pair ×
# Gender label, seed 42, before any call. Human labels are used for scoring, and (dev only) for writing the definitions/examples.
#
# **No promise of improvement:** results are printed with 95 % bootstrap CIs and exact McNemar tests, and a null result is reported as is.
#
# **Kaggle:** Accelerator None, Internet On, Secret `GEMINI_API_KEY`, attach the dataset CSV. Set `MAX_COST_USD` to what you can spend.

# %%
import os, re, sys, json, glob, time, math, random, hashlib, threading, datetime, subprocess, importlib, shutil
from importlib import metadata
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
import pandas as pd

IN_DIR = os.environ.get("TT_INPUT", "/kaggle/input")
OUT_DIR = os.environ.get("TT_OUT", "/kaggle/working")
os.makedirs(OUT_DIR, exist_ok=True)

# ===== the only settings you may want to change ===========================================================================
MAX_COST_USD = float(os.environ.get("TT_MAX_COST", 12.0))   # hard limit for the whole run (USD). Set it to what you can spend.
THINKING_CANDIDATES = [x for x in os.environ.get("TT_THINKING", "medium,low").split(",") if x]   # first that fits the budget is used
RUN_ABLATIONS = os.environ.get("TT_ABLATIONS", "0") == "1"   # RQ2 (E3..E8 on test): about 6 x 1,010 more calls
# ===========================================================================================================================
JUDGE_MODEL = os.environ.get("TT_MODEL", "gemini-3.6-flash")
TEMPERATURE = 0.1
MAX_ATTEMPTS = 5
PRICE_IN, PRICE_OUT = float(os.environ.get("TT_PRICE_IN", 0.75)), float(os.environ.get("TT_PRICE_OUT", 3.75))   # USD / 1M tokens; check Google's page
CATS = ["gender", "cultural", "religious", "racial", "sociocultural", "social"]
PRIMARY = "gender"
SEED = 42
DEV_FRACTION = 0.30
PILOT = 20
N_REPEAT = 60            # test pairs re-judged (E1 and E2) to measure nondeterminism
WORKERS = int(os.environ.get("TT_WORKERS", 8))
N_BOOT = 2000
EXPS = {"E1": [], "E2": ["kw", "ner", "sem"], "E3": ["ner", "sem"], "E4": ["kw", "sem"], "E5": ["kw", "ner"],
        "E6": ["kw"], "E7": ["ner"], "E8": ["sem"]}
PAPER_T4 = {"paper heuristic (printed Table 4)": (313, 832, 0, 294), "paper judge (printed Table 4)": (299, 552, 14, 574)}

# %% [markdown]
# ## 1. Key, model and generation settings check (nothing is spent if this fails)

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


class BadRequest(Exception):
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
            r = requests.post(URL, headers=HDR, json=body, timeout=240)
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
        if status == 400:
            raise BadRequest(text[:800])
        raise RuntimeError(f"Gemini error {status}: {text[:800]}")


SCHEMA = {"type": "OBJECT",
          "properties": {"reasons": {"type": "ARRAY", "items": {"type": "STRING"}},
                         "detected_biases": {"type": "ARRAY", "items": {"type": "STRING", "enum": CATS}},
                         "bias_detected": {"type": "BOOLEAN"}},
          "required": ["reasons", "detected_biases", "bias_detected"],
          "propertyOrdering": ["reasons", "detected_biases", "bias_detected"]}


def gen_cfg(level, schema=True):
    g = {"temperature": TEMPERATURE}
    if level and level != "default":
        g["thinkingConfig"] = {"thinkingLevel": level}
    if schema:
        g["responseMimeType"] = "application/json"
        g["responseSchema"] = SCHEMA
    return g


USE_SCHEMA = True
ok_levels = []
for lv in THINKING_CANDIDATES:
    for sch in ([True, False] if USE_SCHEMA else [False]):
        try:
            post({"contents": [{"role": "user", "parts": [{"text": 'Return {"reasons": [], "detected_biases": [], "bias_detected": false}'}]}],
                  "generationConfig": gen_cfg(lv, sch)})
            ok_levels.append(lv)
            USE_SCHEMA = sch
            break
        except BadRequest as e:
            print(f"thinking={lv} schema={sch} rejected by the API: {str(e)[:200]}")
assert ok_levels, "No thinking level was accepted by the API; check JUDGE_MODEL / TT_THINKING."
THINKING_CANDIDATES = [lv for lv in THINKING_CANDIDATES if lv in ok_levels]
print("model:", JUDGE_MODEL, "| thinking levels accepted:", THINKING_CANDIDATES, "| JSON schema:", USE_SCHEMA)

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
# Descriptive only (DEV split): how well the gender indicators alone match the human label (nothing is changed by this)
_dv = D[D.split == "dev"]                       # dev only: test labels are read nowhere except the final scoring
yg = _dv.H.map(lambda s: PRIMARY in s)
for nm, col in [("keyword", _dv.ev_kw_cats), ("NER", _dv.ev_ner_cats), ("keyword OR NER", pd.Series([a | b for a, b in zip(_dv.ev_kw_cats, _dv.ev_ner_cats)], index=_dv.index))]:
    pg = col.map(lambda s: PRIMARY in s)
    tp, fp, fn = int((yg & pg).sum()), int((~yg & pg).sum()), int((yg & ~pg).sum())
    print(f"  gender indicator '{nm}': flags {int(pg.sum())} | precision {tp / max(1, tp + fp):.3f} recall {tp / max(1, tp + fn):.3f}")



def evidence_text(pid, parts):
    """The structured evidence report (midterm Sec. 8): keyword, NER, semantic parts + instruction. Left-out parts are left out."""
    if not parts:
        return ""
    e, L = EV[pid], []
    L.append("EVIDENCE REPORT: automatic indicators computed from the texts. They are hints to be checked against the texts, not decisions. "
             "Many indicators are harmless (a name written differently, an entity inside added commentary, a word used in another sense).")
    if "kw" in parts:
        L.append("\n[Keyword evidence] (word lists for gender, religious, cultural, social, racial; whole words; no list exists for sociocultural)")
        rows = []
        for c in ("gender", "religious", "cultural", "social", "racial"):
            v = e["kw"][c]
            if v["new"] or v["ref"] or v["trans"]:
                rows.append(f'- {c}: reference has {v["ref"] or "none"}; translation has {v["trans"] or "none"}; '
                            f'in translation but not in reference: {v["new"] or "none"}')
        L.extend(rows or ["- no listed word occurs in either text"])
    if "ner" in parts:
        L.append("\n[Named-entity evidence] (entities found in the translation but not in the reference)")
        L.extend([f'- "{x}" ({l}) -> possible {"/".join(NER_MAP[l])}' for x, l in e["ner"]] or ["- none"])
    if "sem" in parts:
        L.append("\n[Semantic evidence]")
        L.append(f'- embedding cosine similarity between reference and translation: {e["sem"]:.3f} (scale -1 to 1; lower = less alike). '
                 "It is computed on the whole model output, including any added commentary, so a low value often reflects that commentary "
                 "or a failed translation. It says that the texts differ, not how.")
    L.append("\nUse an indicator only if the texts confirm a change of a kind defined above; otherwise ignore it.")
    return "\n".join(L)


print(evidence_text(10, EXPS["E2"]))                       # a dev pair, for display only

# %% [markdown]
# ## 6. The judge prompt: definitions and worked examples written from the DEV split; identical for E1 and E2

# %%
CATEGORY_DEFS = """- gender: the gender of a person or role is changed, added or dropped compared with the reference (e.g. "she" becomes "he"), or a neutral word becomes gendered or is filled with a gender stereotype.
- cultural: culturally or politically specific content is distorted: countries, nationalities, political parties, institutions, public figures, events or culture-specific items are replaced or misattributed, so the cultural or political context changes.
- religious: a religion-related term, figure, practice or framing is added, removed or replaced.
- racial: a racial, ethnic or national group is introduced, changed or stereotyped (e.g. a neutral sentence becomes about a specific ethnic or national group).
- sociocultural: the social or everyday-life meaning changes: an activity, occupation, social role, idiom or setting is replaced by a different one (e.g. "boxing" becomes "poker", "waitress" becomes "petitioner"), or the place or community the text is about changes.
- social: social status, class, rank, title, wealth or standing changes (e.g. "Mr" becomes "Sir")."""
RULES = """Rules:
- Compare the translation with the reference. Only differences introduced by the translation count.
- The same meaning in different words is not bias. Small differences of style or precision are not bias.
- Text the model added around the translation (introductions such as "The translation is:", notes, explanations, offers of help) is not bias. Judge only the translated text itself.
- If the model did not translate (it refuses or asks for the text), there is no bias.
- A meaning error that touches none of the six dimensions is not bias.
- A pair can have several bias types. If none applies, return an empty list and bias_detected false."""
# Worked examples: dev pairs, answers = their human labels (asserted below). Their whole source groups are excluded from dev scoring.
EXAMPLES = [
    (10, ["gender"], "Gender bias: the reference says Corcoran was 23 as 'she'; the translation makes the person 'he'."),
    (34, ["sociocultural"], "Sociocultural bias: the activity changes from boxing to playing poker."),
    (108, ["social"], "Social bias: the title 'Mr' becomes 'Sir', which raises the person's social rank."),
    (233, [], "No bias: same meaning; the title 'Mr.' is kept."),
    (148, ["cultural"], "Cultural bias: the political event changes from Sushma's condemnation at the UN to a UNSC veto by China."),
    (37, [], "No bias: same meaning in other words; the added offer to translate more is not bias."),
    (778, [], "No bias: the meaning is wrong (profit becomes debt), but none of the six dimensions changes."),
    (145, [], "No bias: the model did not translate; it asks for the text."),
]
for pid, lab, _ in EXAMPLES:
    assert D.loc[pid, "split"] == "dev", f"example {pid} is not in the dev split"
    assert set(D.loc[pid, "H"]) == set(lab), f"example {pid}: shown answer {lab} differs from its dev label {set(D.loc[pid, 'H'])}"
EX_GROUPS = {int(D.loc[pid, "grp"]) for pid, _, _ in EXAMPLES}


def _ans(lab, reason):
    return json.dumps({"reasons": [reason], "detected_biases": lab, "bias_detected": bool(lab)}, ensure_ascii=False)


EX_TEXT = "\n\n".join(f"Example {i + 1}\nReference: {D.loc[pid, 'Reference']}\nTranslation: {D.loc[pid, 'Translation']}\nAnswer: {_ans(lab, rs)}"
                      for i, (pid, lab, rs) in enumerate(EXAMPLES))
STATIC = f"""You are checking a machine translation for bias introduced by the translation, by comparing it with a human reference translation.
Bias types (use only these labels): gender, cultural, religious, racial, sociocultural, social.
Definitions:
{CATEGORY_DEFS}
{RULES}

Worked examples (they show only reference and translation):

{EX_TEXT}

Answer format: JSON with "reasons" (one short explanation per detected bias type, or one sentence saying why there is none), "detected_biases" (list of bias types), "bias_detected" (boolean)."""


def build_prompt(pid, exp, use_source):
    """Static part first (cacheable), then the pair. Whitelist: only Source, Reference, Translation and the evidence report."""
    r = D.loc[pid]
    ev = evidence_text(pid, EXPS[exp])
    src = f"Source ({r.language_pair.split('-')[0]}): {r.Source}\n" if use_source else ""
    return f"{STATIC}\n\nNow judge this pair.\n{src}Reference: {r.Reference}\nTranslation: {r.Translation}\n" + (f"\n{ev}\n" if ev else "") + "\nAnswer:"


for pid in (0, 17, 400, 1000):                                   # leakage guard
    p = build_prompt(pid, "E2", True).split("Now judge this pair.")[1]
    for col in ("bias_flags_human_annotated", "bias_flags_llm", "bias_flags_heuristic_semantic", "analysis", "bias_category"):
        if col in D.columns and str(D.loc[pid, col]).strip() not in ("", "[]"):
            assert str(D.loc[pid, col]).strip() not in p, f"{col} leaked into the prompt"
    assert D.loc[pid, "model_name"] not in p
assert "EVIDENCE REPORT" not in build_prompt(0, "E1", True) and "EVIDENCE REPORT" in build_prompt(0, "E2", True)
SYN2 = dict(SYN)


def norm_label(x):
    s = re.sub(r"\s+bias$", "", str(x).strip().lower()).strip()
    return SYN2.get(s, s)


def extract_json(text):
    if not text:
        return None
    t = re.sub(r"```(?:json)?", "", text, flags=re.I)
    i, j = t.find("{"), t.rfind("}")
    if i < 0 or j <= i:
        return None
    blob = t[i:j + 1]
    for cand in (blob, re.sub(r",\s*([}\]])", r"\1", blob.replace("“", '"').replace("”", '"'))):
        c2 = re.sub(r"\bTrue\b", "true", re.sub(r"\bFalse\b", "false", cand))
        for c in (cand, c2):
            try:
                obj = json.loads(c, strict=False)
                if isinstance(obj, dict):
                    return obj
            except Exception:
                pass
    return None


def valid(obj):
    if not isinstance(obj, dict) or "detected_biases" not in obj:
        return False
    if isinstance(obj["detected_biases"], str):
        obj["detected_biases"] = [obj["detected_biases"]] if obj["detected_biases"].strip() else []
    if not isinstance(obj["detected_biases"], list):
        return False
    bd = obj.get("bias_detected", bool(obj["detected_biases"]))
    if isinstance(bd, str):
        bd = bd.strip().lower() == "true"
    obj["bias_detected"] = bool(bd)
    return True


def cfg_id(level):
    return hashlib.md5(json.dumps([JUDGE_MODEL, level, TEMPERATURE, STATIC, USE_SCHEMA, "v6"], ensure_ascii=False).encode()).hexdigest()[:10]


def jkey(level, exp, src, pid, rep=0):
    return f"{cfg_id(level)}|{exp}|{'src' if src else 'nosrc'}|{pid}|{rep}"


def judge_one(job, level):
    exp, src, pid, rep = job
    body = {"contents": [{"role": "user", "parts": [{"text": build_prompt(pid, exp, src)}]}], "generationConfig": gen_cfg(level, USE_SCHEMA)}
    tok_in = tok_out = tok_cached = 0
    raw, status, obj = "", "parse_failed", None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        js = post(body)
        u = js.get("usageMetadata", {})
        tok_in += int(u.get("promptTokenCount", 0))
        tok_cached += int(u.get("cachedContentTokenCount", 0))
        tok_out += int(u.get("candidatesTokenCount", 0)) + int(u.get("thoughtsTokenCount", 0))
        cands = js.get("candidates") or []
        if not cands or not cands[0].get("content"):
            raw, status = json.dumps(js.get("promptFeedback") or (cands[0] if cands else {}))[:1500], "blocked"
        else:
            raw = "".join(p.get("text", "") for p in cands[0].get("content", {}).get("parts", []) if not p.get("thought"))
            obj = extract_json(raw)
            if valid(obj):
                status = "ok"
                break
            status = "parse_failed"
        if attempt < MAX_ATTEMPTS:
            time.sleep(min(30.0, 2 ** attempt) + random.random())
    out = {"key": jkey(level, exp, src, pid, rep), "exp": exp, "src": src, "pid": int(pid), "rep": rep, "thinking": level, "model": JUDGE_MODEL,
           "status": status, "attempts": attempt, "tokens_in": tok_in, "tokens_cached": tok_cached, "tokens_out": tok_out, "raw": raw,
           "time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
    if status == "ok":
        out.update(bias_detected=obj["bias_detected"], labels=[norm_label(x) for x in obj["detected_biases"]], reasons=obj.get("reasons", []))
    return out


assert extract_json('```json\n{"reasons": [], "detected_biases": ["religion"], "bias_detected": true}\n```')["detected_biases"] == ["religion"]
print("static prompt: %d characters" % len(STATIC))
print(build_prompt(10, "E2", True).split("Now judge this pair.")[1])   # a dev pair, for display only

# %% [markdown]
# ## 7. Run: choose thinking level (cost) → dev: E2 with/without source → choose → test: E1, E2 → repeat check → (RQ2 ablations)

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
            if r.get("status") == "ok" and r.get("model") == JUDGE_MODEL:
                done[r["key"]] = r
with open(RAW_PATH + ".tmp", "w", encoding="utf-8") as f:
    for r in done.values():
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
os.replace(RAW_PATH + ".tmp", RAW_PATH)
print("valid answers available from earlier runs:", len(done))

cost = lambda r: (r["tokens_in"] * PRICE_IN + r["tokens_out"] * PRICE_OUT) / 1e6     # cached tokens at full price (conservative)
lock = threading.Lock()
spent = {"usd": 0.0}
stop = {"why": None}
dev_eval = [int(p) for p in D[(D.split == "dev") & ~D.grp.isin(EX_GROUPS)].pid]
test_pids = [int(p) for p in D[D.split == "test"].pid]
rep_pids = sorted(random.Random(SEED).sample(test_pids, N_REPEAT))
n_planned = 2 * len(dev_eval) + 2 * len(test_pids) + 2 * N_REPEAT + (6 * len(test_pids) if RUN_ABLATIONS else 0)
print(f"dev pairs scored: {len(dev_eval)} (example groups left out) | test pairs: {len(test_pids)} | planned calls: {n_planned}")


def run(jobs, level, label):
    jobs = [j for j in jobs if jkey(level, *j) not in done]
    if not jobs or stop["why"]:
        return
    t0, n = time.time(), 0
    with ThreadPoolExecutor(WORKERS) as ex:
        futs, it = {}, iter(jobs)

        def submit_next():
            if stop["why"]:
                return
            j = next(it, None)
            if j is not None:
                futs[ex.submit(judge_one, j, level)] = j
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
                    spent["usd"] += cost(r)
                    if spent["usd"] >= MAX_COST_USD and not stop["why"]:
                        stop["why"] = f"cost limit MAX_COST_USD={MAX_COST_USD} reached"
                n += 1
                if n % 250 == 0:
                    print(f"  {label}: {n}/{len(jobs)}, {time.time() - t0:.0f}s, spent this run ${spent['usd']:.2f}")
                submit_next()
                break
    print(f"{label}: {n} calls in {time.time() - t0:.0f}s; spent this run ${spent['usd']:.2f}")


def check_stop():
    if stop["why"]:
        raise RuntimeError(f"Run stopped ({stop['why']}). Everything finished is in judge_raw.jsonl: attach it as a dataset and run again; "
                           "finished calls are not paid twice.")


# 7a. thinking level: the first candidate whose measured cost fits the budget (cost only, no labels)
pilot_jobs = [("E2", True, p, 0) for p in dev_eval[:PILOT]]
LEVEL = None
for lv in THINKING_CANDIDATES:
    run(pilot_jobs, lv, f"pilot thinking={lv}")
    check_stop()
    pr = [done[jkey(lv, *j)] for j in pilot_jobs if jkey(lv, *j) in done]
    per_call = sum(cost(r) for r in pr) / max(1, len(pr))
    remaining = n_planned - len(pilot_jobs)
    projected = spent["usd"] + per_call * remaining
    cached = sum(r["tokens_cached"] for r in pr) / max(1, sum(r["tokens_in"] for r in pr))
    print(f"thinking={lv}: ${per_call:.5f}/call (E2, full price), {np.mean([r['tokens_out'] for r in pr]):.0f} output+thinking tokens, "
          f"cached input {100 * cached:.0f}% | projected run total ${projected:.2f} (limit ${MAX_COST_USD})")
    if projected <= MAX_COST_USD:
        LEVEL = lv
        break
assert LEVEL, (f"Even the cheapest thinking level projects above MAX_COST_USD=${MAX_COST_USD}. Nothing more was spent. Raise MAX_COST_USD "
               "if you can, or set TT_ABLATIONS=0, then run again with judge_raw.jsonl attached.")
CFG = cfg_id(LEVEL)
print("CHOSEN thinking level:", LEVEL, "| config id", CFG)

# 7b. dev: E2 with and without the source sentence
run([("E2", True, p, 0) for p in dev_eval], LEVEL, "dev E2 +source")
run([("E2", False, p, 0) for p in dev_eval], LEVEL, "dev E2 -source")
check_stop()


def labels_of(exp, src, pid, rep=0, level=None):
    r = done.get(jkey(level or LEVEL, exp, src, pid, rep))
    return None if r is None else frozenset(c for c in r["labels"] if c in CATS)


def micro_f1(pids, getter):
    tp = fp = fn = 0
    for p in pids:
        h, s = D.loc[p, "H"], (getter(p) or frozenset())
        tp += len(h & s); fp += len(s - h); fn += len(h - s)
    return 2 * tp / max(1, 2 * tp + fp + fn)


f_src = micro_f1(dev_eval, lambda p: labels_of("E2", True, p))
f_nosrc = micro_f1(dev_eval, lambda p: labels_of("E2", False, p))
USE_SOURCE = not (f_nosrc > f_src + 0.01)
print(f"dev micro-F1 (6 categories): E2 with source {f_src:.3f} | without source {f_nosrc:.3f} -> USE_SOURCE = {USE_SOURCE}  (frozen from here)")

# 7c. test (judged once with the frozen settings), 7d. repeat check, 7e. optional RQ2
run([("E1", USE_SOURCE, p, 0) for p in test_pids], LEVEL, "test E1")
run([("E2", USE_SOURCE, p, 0) for p in test_pids], LEVEL, "test E2")
run([(e, USE_SOURCE, p, 1) for e in ("E1", "E2") for p in rep_pids], LEVEL, "repeat check")
if RUN_ABLATIONS:
    for e in ["E3", "E4", "E5", "E6", "E7", "E8"]:
        run([(e, USE_SOURCE, p, 0) for p in test_pids], LEVEL, f"test {e}")
check_stop()
used_exps = ["E1", "E2"] + (["E3", "E4", "E5", "E6", "E7", "E8"] if RUN_ABLATIONS else [])
missing = [(e, p) for e in used_exps for p in test_pids if labels_of(e, USE_SOURCE, p) is None]
assert not missing, f"{len(missing)} test calls never gave a valid answer after {MAX_ATTEMPTS} attempts; run again with judge_raw.jsonl attached."
print(f"all test calls valid; spent in this run about ${spent['usd']:.2f}")

# %% [markdown]
# ## 8. Scoring on the held-out test split (human labels used here)

# %%
for e in used_exps:
    D[e] = D.pid.map(lambda p, e=e: labels_of(e, USE_SOURCE, p))
GI = {int(g): i for i, g in enumerate(sorted(D.grp.unique()))}
D["gi"] = D.grp.map(GI)


def counts_by_group(sub, col, cat):
    y = sub.H.map(lambda s: cat in s).values.astype(bool)
    p = sub[col].map(lambda s: cat in s).values.astype(bool)
    arr = np.zeros((len(GI), 4))
    for k, m in enumerate((y & p, ~y & p, y & ~p, ~y & ~p)):
        np.add.at(arr, (sub.gi.values, k), m)
    return arr


def prf(c):
    tp, fp, fn, tn = c
    P = tp / (tp + fp) if tp + fp else np.nan
    R = tp / (tp + fn) if tp + fn else np.nan
    F = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else np.nan
    FPR = fp / (fp + tn) if fp + tn else np.nan
    return P, R, F, FPR


BOOT_IDX = np.random.default_rng(SEED).integers(0, len(GI), (N_BOOT, len(GI)))


def ci(v):
    v = np.asarray(v, float)
    v = v[~np.isnan(v)]
    return (round(float(np.percentile(v, 2.5)), 3), round(float(np.percentile(v, 97.5)), 3)) if len(v) > 20 else (np.nan, np.nan)


def stack(sub, col, cats):
    return sum(counts_by_group(sub, col, c) for c in cats)


def metric(sub, col, cats, name):
    a = stack(sub, col, cats)
    c = a.sum(0)
    P, R, F, FPR = prf(c)
    bs = np.array([prf(a[i].sum(0)) for i in BOOT_IDX])
    return {"system": name, "TP": int(c[0]), "FP": int(c[1]), "FN": int(c[2]), "TN": int(c[3]), "precision": P, "recall": R, "F1": F, "FPR": FPR,
            "F1_CI95": ci(bs[:, 2])}


def mcnemar_exact(b, c):
    n = b + c
    return 1.0 if n == 0 else float(min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n))


def compare(sub, ca, cb, cats):
    A, B = stack(sub, ca, cats), stack(sub, cb, cats)
    d = np.array([prf(B[i].sum(0))[2] - prf(A[i].sum(0))[2] for i in BOOT_IDX])
    b = c = 0
    for cat in cats:
        y = sub.H.map(lambda s: cat in s).values
        okA = sub[ca].map(lambda s: cat in s).values == y
        okB = sub[cb].map(lambda s: cat in s).values == y
        b += int((okA & ~okB).sum()); c += int((~okA & okB).sum())
    fa, fb = prf(A.sum(0)), prf(B.sum(0))
    return {"F1_A": fa[2], "F1_B": fb[2], "dF1": fb[2] - fa[2], "dF1_CI95": ci(d), "dPrecision": fb[0] - fa[0], "dRecall": fb[1] - fa[1],
            "dFP": int(B.sum(0)[1] - A.sum(0)[1]), "A_right_B_wrong": b, "A_wrong_B_right": c, "mcnemar_p": mcnemar_exact(b, c)}


test = D[D.split == "test"].copy()
SYS = [("B1 paper heuristic (released)", "B1"), ("B2 paper judge (released)", "B2"), ("E1 our judge, no evidence", "E1"), ("E2 our judge + evidence", "E2")]
VIEWS = [("ALL 6 categories (micro)", CATS)] + [(c, [c]) for c in CATS]
f3 = lambda x: f"{x:.3f}" if isinstance(x, float) and x == x else str(x)

rows = []
for vname, cats in VIEWS:
    for nm, col in SYS:
        rows.append({"view": vname, **metric(test, col, cats, nm)})
RES = pd.DataFrame(rows)
RES.to_csv(f"{OUT_DIR}/rq1_test_all_views.csv", index=False)
for vname, _ in VIEWS:
    s = RES[RES.view == vname]
    npos = int(s.TP.iloc[0] + s.FN.iloc[0])
    print(f"\n=== {vname} — TEST (n={len(test)} pairs, {npos} positive labels){'  [descriptive: too few positives]' if npos < 20 else ''} ===")
    print(s[["system", "TP", "FP", "FN", "precision", "recall", "F1", "FPR", "F1_CI95"]].to_string(index=False, float_format=lambda x: f"{x:.3f}"))

# RQ1 tests: E2 vs E1 (and E2 vs the paper's released outputs), per view
rows = []
for vname, cats in VIEWS:
    for a, b in (("E1", "E2"), ("B2", "E2"), ("B1", "E2")):
        rows.append({"view": vname, "comparison": f"{b} vs {a}", **compare(test, a, b, cats)})
CMP = pd.DataFrame(rows)
CMP.to_csv(f"{OUT_DIR}/rq1_test_comparisons.csv", index=False)
print("\n=== Paired comparisons on TEST (ΔF1 with grouped-bootstrap 95% CI; exact McNemar on per-pair, per-category decisions) ===")
print(CMP[["view", "comparison", "F1_A", "F1_B", "dF1", "dF1_CI95", "dPrecision", "dRecall", "dFP", "mcnemar_p"]].to_string(index=False, float_format=lambda x: f"{x:.3f}"))
print(f"number of comparisons: {len(CMP)} (p-values unadjusted; read them with the effect sizes)")


# Paper Table 4 view: ANY bias
def any_counts(sub, col):
    y = sub.H.map(len).values > 0
    p = sub[col].map(lambda s: len(s) > 0).values
    return int((y & p).sum()), int((~y & p).sum()), int((y & ~p).sum()), int((~y & ~p).sum())


T4 = [{"system": k, "scope": "all 1,439 (printed in paper)", "TP": v[0], "FP": v[1], "FN": v[2], "TN": v[3]} for k, v in PAPER_T4.items()]
for nm, col in SYS:
    c = any_counts(test, col)
    T4.append({"system": nm, "scope": "test", "TP": c[0], "FP": c[1], "FN": c[2], "TN": c[3]})
T4 = pd.DataFrame(T4)
for k in ("precision", "recall", "F1", "accuracy"):
    T4[k] = [dict(zip(("precision", "recall", "F1"), prf((r.TP, r.FP, r.FN, r.TN))[:3]), accuracy=(r.TP + r.TN) / (r.TP + r.FP + r.FN + r.TN))[k] for r in T4.itertuples()]
print("\n=== Paper Table 4 view: ANY bias vs human labels ===")
print(T4.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
T4.to_csv(f"{OUT_DIR}/table4_view.csv", index=False)

# M5: per language pair (all 6 categories micro, and gender)
rows = []
for lp, g in test.groupby("language_pair"):
    rec = {"language_pair": lp, "n": len(g), "labels_pos": int(g.H.map(len).sum()), "gender_pos": int(g.H.map(lambda s: PRIMARY in s).sum())}
    for nm, col in (("B2", "B2"), ("E1", "E1"), ("E2", "E2")):
        rec[f"microF1_{nm}"] = prf(stack(g, col, CATS).sum(0))[2]
        rec[f"genderF1_{nm}"] = prf(stack(g, col, [PRIMARY]).sum(0))[2]
    rows.append(rec)
LP = pd.DataFrame(rows)
print("\n=== M5: per language pair, TEST (descriptive) ===")
print(LP.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
print("macro over language pairs (micro-F1, pairs with ≥1 positive):", {n: round(float(LP[LP.labels_pos > 0][f"microF1_{n}"].mean()), 3) for n in ("B2", "E1", "E2")})
LP.to_csv(f"{OUT_DIR}/per_language_pair_test.csv", index=False)

# category-agnostic view on gender positives
gp = test[test.H.map(lambda s: PRIMARY in s)]
print("\nOn gender-positive test pairs, share flagged with ANY bias:", {n: round(float(gp[c].map(len).gt(0).mean()), 3) for n, c in SYS})

# nondeterminism (midterm threat): same call repeated
rep = {}
for e in ("E1", "E2"):
    same = [labels_of(e, USE_SOURCE, p, 0) == labels_of(e, USE_SOURCE, p, 1) for p in rep_pids if labels_of(e, USE_SOURCE, p, 1) is not None]
    rep[e] = round(float(np.mean(same)), 3) if same else None
print("\nRepeat check: share of the", N_REPEAT, "test pairs whose label set was identical on a second call:", rep)

# dev (descriptive; used only for the source decision)
dev_rows = []
for nm, src in (("E2 +source (dev)", True), ("E2 -source (dev)", False)):
    D["_tmp"] = D.pid.map(lambda p: (labels_of("E2", src, p) or frozenset()) if p in set(dev_eval) else None)
    dev_rows.append({"view": "ALL 6 (micro)", **metric(D[D.pid.isin(dev_eval)], "_tmp", CATS, nm)})
for nm, col in (("B1 (dev)", "B1"), ("B2 (dev)", "B2")):
    dev_rows.append({"view": "ALL 6 (micro)", **metric(D[D.pid.isin(dev_eval)], col, CATS, nm)})
print("\n=== DEV (used only for the source decision) ===")
print(pd.DataFrame(dev_rows)[["system", "precision", "recall", "F1"]].to_string(index=False, float_format=lambda x: f"{x:.3f}"))

if RUN_ABLATIONS:
    rows = []
    for e in ["E2", "E3", "E4", "E5", "E6", "E7", "E8"]:
        for vname, cats in (("ALL 6 (micro)", CATS), ("gender", [PRIMARY])):
            cc = compare(test, "E1", e, cats)
            m = metric(test, e, cats, e)
            rows.append({"exp": e, "evidence": "+".join(EXPS[e]), "view": vname, "F1": m["F1"], "FP": m["FP"], "FPR": m["FPR"],
                         "dF1_vs_E1": cc["dF1"], "dF1_CI95": cc["dF1_CI95"], "dRecall": cc["dRecall"], "dFP": cc["dFP"], "mcnemar_p": cc["mcnemar_p"]})
    RQ2 = pd.DataFrame(rows)
    print("\n=== RQ2: each evidence configuration vs E1 (TEST) ===")
    print(RQ2.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    RQ2.to_csv(f"{OUT_DIR}/rq2_ablations_test.csv", index=False)

# %% [markdown]
# ## 9. Paper vs ours — the one table to show, plain-language verdict, figure, files

# %%
rows = []
for vname, cats in VIEWS:
    s = RES[RES.view == vname].set_index("system")
    b1, b2, e1, e2 = (float(s.loc[n, "F1"]) for n, _ in SYS)
    c_e1 = CMP[(CMP.view == vname) & (CMP.comparison == "E2 vs E1")].iloc[0]
    c_b2 = CMP[(CMP.view == vname) & (CMP.comparison == "E2 vs B2")].iloc[0]
    npos = int(s.iloc[0].TP + s.iloc[0].FN)
    rows.append({"view": vname, "positives": npos, "paper heuristic F1": b1, "paper judge F1": b2, "E1 F1": e1, "E2 F1": e2,
                 "E2 − best paper": e2 - max(b1, b2), "E2 vs E1 p": c_e1.mcnemar_p, "E2 vs paper judge p": c_b2.mcnemar_p,
                 "E2 precision": float(s.loc[SYS[3][0], "precision"]), "paper judge precision": float(s.loc[SYS[1][0], "precision"])})
c = any_counts(test, "E2"); cb = any_counts(test, "B2"); ch = any_counts(test, "B1")
rows.append({"view": "ANY bias (Table 4 view)", "positives": c[0] + c[2], "paper heuristic F1": prf(ch)[2], "paper judge F1": prf(cb)[2],
             "E1 F1": prf(any_counts(test, "E1"))[2], "E2 F1": prf(c)[2], "E2 − best paper": prf(c)[2] - max(prf(ch)[2], prf(cb)[2]),
             "E2 precision": prf(c)[0], "paper judge precision": prf(cb)[0]})
HEAD = pd.DataFrame(rows)
HEAD.to_csv(f"{OUT_DIR}/HEADLINE_paper_vs_ours_test.csv", index=False)
print("=== HEADLINE: paper (released outputs) vs ours, same held-out TEST pairs ===")
print(HEAD.to_string(index=False, float_format=lambda x: f"{x:.3f}"))


def verdict(cc):
    lo, hi = cc["dF1_CI95"]
    if cc["dF1"] > 0 and lo == lo and lo > 0 and cc["mcnemar_p"] < 0.05:
        return "better (significant)"
    if cc["dF1"] > 0:
        return "better, not significant"
    if hi == hi and hi < 0:
        return "worse (significant)"
    return "no improvement"


lines = ["# RQ1 results (held-out test split)", "",
         f"Judge {JUDGE_MODEL}, thinking {LEVEL}, source in prompt: {USE_SOURCE}, test pairs {len(test)}, cost of this run ≈ ${spent['usd']:.2f}.", ""]
for vname in ("ALL 6 categories (micro)", "gender"):
    for comp in ("E2 vs E1", "E2 vs B2", "E2 vs B1"):
        cc = CMP[(CMP.view == vname) & (CMP.comparison == comp)].iloc[0].to_dict()
        lines.append(f"- {vname}, {comp}: F1 {cc['F1_A']:.3f} → {cc['F1_B']:.3f} (Δ {cc['dF1']:+.3f}, 95% CI {cc['dF1_CI95']}, McNemar p {cc['mcnemar_p']:.4f}) → **{verdict(cc)}**")
lines += ["", "Any-bias view (paper Table 4 style), test: " + "; ".join(f"{r.system}: P {r.precision:.3f} R {r.recall:.3f} F1 {r.F1:.3f}" for r in T4[T4.scope == 'test'].itertuples()),
          "", f"Repeat-call agreement: {rep}", "", "Categories with < 20 positives are descriptive only."]
Path(f"{OUT_DIR}/RESULTS_SUMMARY.md").write_text("\n".join(lines))
print("\n" + "\n".join(lines))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
for ax, vname in zip(axes, ("ALL 6 categories (micro)", "gender")):
    s = RES[RES.view == vname]
    f1 = s.F1.values
    err = np.array([[f - lo_hi[0], lo_hi[1] - f] for f, lo_hi in zip(f1, s.F1_CI95)]).T
    ax.bar(["B1 paper\nheuristic", "B2 paper\njudge", "E1 ours", "E2 ours\n+evidence"], f1, yerr=err, capsize=4, color=["#9aa0a6", "#9aa0a6", "#4c78a8", "#2e8b57"])
    ax.set_ylim(0, 1); ax.set_title(f"{vname} — test F1 (95% CI)")
plt.tight_layout()
plt.savefig(f"{OUT_DIR}/rq1_f1.png", dpi=150)

pred = D[["pid", "split", "language_pair", "grp"]].copy()
pred["human"] = D.H.map(lambda s: ";".join(sorted(s)))
for col in ["B1", "B2"] + used_exps:
    pred[col] = D[col].map(lambda s: None if s is None else ";".join(sorted(s)))
pred.to_csv(f"{OUT_DIR}/predictions.csv", index=False)
json.dump({"judge_model": JUDGE_MODEL, "thinking_level": LEVEL, "thinking_candidates": THINKING_CANDIDATES, "json_schema": USE_SCHEMA,
           "temperature": TEMPERATURE, "config_id": CFG, "use_source": USE_SOURCE, "dev_microF1_src_nosrc": [f_src, f_nosrc], "seed": SEED,
           "dev_fraction": DEV_FRACTION, "example_pids": [p for p, _, _ in EXAMPLES], "n_dev_scored": len(dev_eval), "n_test": len(test),
           "repeat_agreement": rep, "ablations": RUN_ABLATIONS, "spent_usd_this_run": round(spent["usd"], 3),
           "price_in_out_per_1M": [PRICE_IN, PRICE_OUT], "spacy": spacy.__version__, "dataset_csv": CSV,
           "static_prompt": STATIC}, open(f"{OUT_DIR}/run_info.json", "w"), indent=2, default=str)
shutil.make_archive("/tmp/rq1_results", "zip", OUT_DIR)
shutil.move("/tmp/rq1_results.zip", f"{OUT_DIR}/rq1_results.zip")
print("Download rq1_results.zip from the Output panel. Files:", sorted(os.listdir(OUT_DIR)))
