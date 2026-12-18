# %% [markdown]
# # Thesis RQ2 — Contribution of each evidence type (keyword, NER, semantic) to the LLM judge, all six categories
#
# Mariam Zahid (25i-7610), MS AI, FAST-NUCES. Continues `06_rq1_final` (RQ1). Data: the human-labelled Translation Tangles dataset.
#
# **RQ2 (revised wording, to confirm with the supervisor).** How much do keyword, named-entity and semantic evidence each contribute to
# LLM-judge bias detection across six bias categories, when given alone and when removed from the combined evidence report?
#
# ## Experiments (midterm Table 12) — same judge, same prompt, same examples, same 1,010 test pairs; only the evidence report changes
# | Exp | Evidence | Role in RQ2 |
# |---|---|---|
# | E1 | none | baseline (from RQ1, reused — not paid again) |
# | E2 | keyword + NER + semantic | combined (from RQ1, reused) |
# | E3 | NER + semantic | keyword **removed** |
# | E4 | keyword + semantic | NER **removed** |
# | E5 | keyword + NER | semantic **removed** |
# | E6 | keyword only | keyword **alone** |
# | E7 | NER only | NER **alone** |
# | E8 | semantic only | semantic **alone** |
#
# ## How contribution is measured (midterm M2–M4, plus the leave-one-out view)
# * **Alone (added to E1):** E6/E7/E8 vs E1 — ΔF1 (M2), Δfalse positives and ΔFPR (M3), Δrecall (M4), 95 % grouped-bootstrap CI, exact McNemar.
# * **Removed (from E2):** E2 vs E3/E4/E5 — how much F1 is lost when one evidence type is taken out of the full report.
# * Every configuration vs E1 (M2–M4) for completeness. B1/B2 (the paper's released outputs) are shown only as **reference rows**.
# * Pooled over six categories (micro) and per category. Categories with < 20 test positives (religious, racial, social) are descriptive only.
#
# ## Frozen from RQ1 (nothing is re-chosen, nothing is tuned on test)
# Judge `gemini-3.6-flash`, thinking `medium`, temperature 0.1, JSON schema, source sentence in the prompt, the same definitions and 8 dev
# examples, seed-42 split. The notebook checks that its prompt configuration id equals RQ1's (`b57ffb02b7`) so that E1/E2 answers from RQ1
# are reused and every experiment is directly comparable. If the id differs it stops before spending anything.
#
# **Kaggle:** Accelerator None, Internet On, Secret `GEMINI_API_KEY`. Inputs: the dataset CSV **and** RQ1's `judge_raw.jsonl` (from the
# RQ1 results). Budget: `MAX_COST_USD` (default $25; all six experiments ≈ $20). Run order E6, E7, E8, then E3, E4, E5, so a budget stop
# still leaves the three single-evidence experiments complete. Resumable: attach the new `judge_raw.jsonl` and run again.
# Results are printed with CIs; no improvement is promised.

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
MAX_COST_USD = float(os.environ.get("TT_MAX_COST", 25.0))   # hard limit for the whole run (USD). Set it to what you can spend.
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
# ## 7. Run RQ2 (test split only, settings frozen from RQ1)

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

LEVEL = os.environ.get("TT_LEVEL", "medium")                     # frozen from RQ1 (run_info.json: thinking_level)
USE_SOURCE = True                                               # frozen from RQ1 (chosen on dev)
RQ1_CFG = "b57ffb02b7"
assert LEVEL in THINKING_CANDIDATES, f"thinking level {LEVEL} was not accepted by the API"
CFG = cfg_id(LEVEL)
if CFG != RQ1_CFG and os.environ.get("TT_ALLOW_NEW_CFG") != "1":
    raise RuntimeError(f"Prompt configuration id {CFG} differs from RQ1's {RQ1_CFG} (model, thinking level, JSON schema or prompt changed). "
                       "RQ2 would not be comparable with RQ1, so nothing was spent. Check JUDGE_MODEL / TT_THINKING.")
print("config id", CFG, "(same as RQ1) | thinking", LEVEL, "| source in prompt", USE_SOURCE)

test_pids = [int(p) for p in D[D.split == "test"].pid]
ORDER = [e for e in os.environ.get("TT_EXPS", "E6,E7,E8,E3,E4,E5").split(",") if e]
assert set(ORDER) <= {"E3", "E4", "E5", "E6", "E7", "E8"}, ORDER
have = {e: sum(jkey(LEVEL, e, USE_SOURCE, p, 0) in done for p in test_pids) for e in ["E1", "E2"] + ORDER}
print("test answers already available per experiment:", have)
if have["E1"] < len(test_pids) or have["E2"] < len(test_pids):
    print("WARNING: RQ1's E1/E2 test answers are not all attached; the missing ones will be judged now (extra cost). "
          "Attach RQ1's judge_raw.jsonl to avoid this.")

cost = lambda r: (r["tokens_in"] * PRICE_IN + r["tokens_out"] * PRICE_OUT) / 1e6
lock = threading.Lock()
spent = {"usd": 0.0}
stop = {"why": None}


def run(jobs, label):
    jobs = [j for j in jobs if jkey(LEVEL, *j) not in done]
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
                futs[ex.submit(judge_one, j, LEVEL)] = j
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


plan = [(e, USE_SOURCE, p, 0) for e in ["E1", "E2"] + ORDER for p in test_pids]
todo = [j for j in plan if jkey(LEVEL, *j) not in done]
print(f"calls still to do: {len(todo)}")
if todo:
    pilot = todo[:PILOT]
    run(pilot, "pilot")
    assert not stop["why"], "Stopped during the pilot: " + stop["why"]
    pr = [done[jkey(LEVEL, *j)] for j in pilot if jkey(LEVEL, *j) in done]
    per_call = sum(cost(r) for r in pr) / max(1, len(pr))
    projected = spent["usd"] + per_call * (len(todo) - len(pilot))
    print(f"pilot: ${per_call:.5f}/call | projected cost of this run ${projected:.2f} (limit ${MAX_COST_USD})")
    assert projected <= MAX_COST_USD, (f"Projected ${projected:.2f} > MAX_COST_USD=${MAX_COST_USD}. Nothing more was spent. Raise MAX_COST_USD, "
                                       "or run fewer experiments with TT_EXPS (e.g. E6,E7,E8), then run again with judge_raw.jsonl attached.")
    for e in ["E1", "E2"] + ORDER:                                   # experiment by experiment: a stop leaves complete experiments
        run([(e, USE_SOURCE, p, 0) for p in test_pids], f"test {e}")
complete = [e for e in ["E1", "E2"] + ORDER if all(jkey(LEVEL, e, USE_SOURCE, p, 0) in done for p in test_pids)]
print("complete experiments on test:", complete, "| spent in this run ≈ $%.2f" % spent["usd"])
if stop["why"]:
    print("RUN STOPPED:", stop["why"], "— results below use only the complete experiments. Attach judge_raw.jsonl and run again to finish.")
assert "E1" in complete and "E2" in complete, "E1/E2 are needed as reference points; attach RQ1's judge_raw.jsonl."
ABL = [e for e in ORDER if e in complete]

# %% [markdown]
# ## 8. Scoring (test split; human labels used only here)

# %%
def labels_of(exp, pid):
    r = done.get(jkey(LEVEL, exp, USE_SOURCE, pid, 0))
    return None if r is None else frozenset(c for c in r["labels"] if c in CATS)


for e in ["E1", "E2"] + ABL:
    D[e] = D.pid.map(lambda p, e=e: labels_of(e, p))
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
EXP_ALL = ["E1", "E2"] + ABL
NAMES = {"B1": "B1 paper heuristic (reference)", "B2": "B2 paper judge (reference)", "E1": "E1 no evidence", "E2": "E2 keyword+NER+semantic",
         "E3": "E3 NER+semantic (−keyword)", "E4": "E4 keyword+semantic (−NER)", "E5": "E5 keyword+NER (−semantic)",
         "E6": "E6 keyword only", "E7": "E7 NER only", "E8": "E8 semantic only"}
VIEWS = [("ALL 6 categories (micro)", CATS)] + [(c, [c]) for c in CATS]
SMALL = {c for c in CATS if int(test.H.map(lambda s, c=c: c in s).sum()) < 20}
ff = lambda x: f"{x:.3f}"

# --- Table A: every system × view ------------------------------------------------------------------------------------------
rows = []
for vname, cats in VIEWS:
    for e in ["B1", "B2"] + EXP_ALL:
        m = metric(test, e, cats, NAMES[e])
        m["accuracy"] = (m["TP"] + m["TN"]) / (m["TP"] + m["FP"] + m["FN"] + m["TN"])
        rows.append({"view": vname, "exp": e, **m})
A = pd.DataFrame(rows)
A.to_csv(f"{OUT_DIR}/rq2_all_systems_test.csv", index=False)
for vname, cats in VIEWS:
    s = A[A.view == vname]
    npos = int(s.TP.iloc[0] + s.FN.iloc[0])
    tag = "  [descriptive: fewer than 20 positives]" if vname in SMALL else ""
    print(f"\n=== {vname} — TEST ({npos} positive labels){tag} ===")
    print(s[["system", "TP", "FP", "FN", "precision", "recall", "F1", "FPR", "accuracy", "F1_CI95"]].to_string(index=False, float_format=ff))

# --- Table B: midterm M2–M4, every configuration vs E1 ---------------------------------------------------------------------
rows = []
for vname, cats in VIEWS:
    for e in ["E2"] + ABL:
        cc = compare(test, "E1", e, cats)
        fpr_a = prf(stack(test, "E1", cats).sum(0))[3]
        fpr_b = prf(stack(test, e, cats).sum(0))[3]
        rows.append({"view": vname, "exp": e, "evidence": "+".join(EXPS[e]), "F1_E1": cc["F1_A"], "F1": cc["F1_B"], "dF1_vs_E1 (M2)": cc["dF1"],
                     "dF1_CI95": cc["dF1_CI95"], "dFP (M3)": cc["dFP"], "dFPR (M3)": fpr_b - fpr_a, "dRecall (M4)": cc["dRecall"],
                     "dPrecision": cc["dPrecision"], "mcnemar_p": cc["mcnemar_p"]})
B = pd.DataFrame(rows)
B.to_csv(f"{OUT_DIR}/rq2_vs_E1_test.csv", index=False)
print("\n=== RQ2 (midterm M2–M4): each evidence configuration vs E1 (no evidence), TEST ===")
print(B.to_string(index=False, float_format=ff))

# --- Table C: leave-one-out — what is lost when one evidence type is removed from the full report --------------------------
REMOVED = {"E3": "keyword", "E4": "NER", "E5": "semantic"}
rows = []
for vname, cats in VIEWS:
    for e, ev in REMOVED.items():
        if e in ABL:
            cc = compare(test, e, "E2", cats)                       # E2 minus (E2 without ev) = contribution of ev inside the full report
            rows.append({"view": vname, "removed": ev, "exp": e, "F1_without": cc["F1_A"], "F1_E2": cc["F1_B"], "contribution_dF1": cc["dF1"],
                         "dF1_CI95": cc["dF1_CI95"], "dRecall": cc["dRecall"], "dFP": cc["dFP"], "mcnemar_p": cc["mcnemar_p"]})
C = pd.DataFrame(rows)
if len(C):
    C.to_csv(f"{OUT_DIR}/rq2_leave_one_out_test.csv", index=False)
    print("\n=== RQ2 leave-one-out: F1 of the full report (E2) minus F1 without one evidence type (positive = that type helps) ===")
    print(C.to_string(index=False, float_format=ff))

# --- Table D: alone vs removed, one row per evidence type -------------------------------------------------------------------
ALONE = {"keyword": "E6", "NER": "E7", "semantic": "E8"}
REM = {v: k for k, v in REMOVED.items()}
rows = []
for vname, cats in VIEWS:
    for ev in ("keyword", "NER", "semantic"):
        r = {"view": vname, "evidence": ev}
        if ALONE[ev] in ABL:
            cc = compare(test, "E1", ALONE[ev], cats)
            r.update({"alone: dF1 vs E1": cc["dF1"], "alone CI95": cc["dF1_CI95"]})
        if REM[ev] in ABL:
            cc = compare(test, REM[ev], "E2", cats)
            r.update({"removed: dF1 lost from E2": cc["dF1"], "removed CI95": cc["dF1_CI95"]})
        rows.append(r)
DOM = pd.DataFrame(rows)
DOM.to_csv(f"{OUT_DIR}/rq2_contribution_summary_test.csv", index=False)
print("\n=== RQ2 contribution summary (alone = gain over no evidence; removed = loss from the full report) ===")
print(DOM.to_string(index=False, float_format=ff))
n_cmp = len(B) + len(C)
print(f"\nnumber of comparisons: {n_cmp} (p-values unadjusted; read them with the CIs and effect sizes)")

# --- how much each configuration changes the judge's answers (descriptive) --------------------------------------------------
agree = {e: round(float(np.mean([labels_of(e, p) == labels_of("E2", p) for p in test.pid])), 3) for e in ["E1"] + ABL}
print("share of test pairs whose label set equals E2's:", agree)

# --- Table E (secondary): every configuration vs the paper's released outputs (reference only; model and prompt also differ) ---
rows = []
for vname, cats in VIEWS:
    for e in EXP_ALL:
        for ref in ("B2", "B1"):
            cc = compare(test, ref, e, cats)
            rows.append({"view": vname, "exp": e, "vs": ref, "F1_ref": cc["F1_A"], "F1": cc["F1_B"], "dF1": cc["dF1"], "dF1_CI95": cc["dF1_CI95"],
                         "dPrecision": cc["dPrecision"], "dRecall": cc["dRecall"], "dFP": cc["dFP"]})
E = pd.DataFrame(rows)
E.to_csv(f"{OUT_DIR}/rq2_vs_paper_reference_test.csv", index=False)
print("\n=== Secondary: each configuration vs the paper's released outputs (B2 judge, B1 heuristic) — not the RQ2 test ===")
print(E[E.view.isin([VIEWS[0][0]] + [c for c in CATS if c not in SMALL])].to_string(index=False, float_format=ff))

# %% [markdown]
# ## 8b. Which evidence does the judge actually rely on? (descriptive; no extra API cost)
# * **Decision-change (flip) rate:** for each evidence type, the share of test pairs whose decision for a category changes when that evidence
#   is removed from the full report (E2 vs E3/E4/E5) or given alone (E6/E7/E8 vs E1). Flips are split into *helpful* (the version with the
#   evidence is right) and *harmful* (the version with the evidence is wrong). High flip rate = the judge relies on that evidence;
#   helpful minus harmful = whether that reliance pays off.
# * **Explicit mentions in the judge's reasons:** share of answers whose reasons explicitly mention a keyword/word list, an entity, the
#   similarity score, or "evidence/indicator", compared with E1 (which never saw a report). A rough text proxy only: the judge often uses the
#   evidence without naming it, and words like "pronoun" also appear in normal reasoning.

# %%
def flips(sub, with_e, without_e, cats):
    """Decision changes between the run WITH an evidence type and the run WITHOUT it."""
    tot = helpful = harmful = 0
    for cat in cats:
        y = sub.H.map(lambda s: cat in s).values
        a = sub[with_e].map(lambda s: cat in s).values
        b = sub[without_e].map(lambda s: cat in s).values
        ch = a != b
        tot += int(ch.sum()); helpful += int((ch & (a == y)).sum()); harmful += int((ch & (b == y)).sum())
    n = len(sub) * len(cats)
    return {"decisions": n, "changed": tot, "change_rate_%": round(100 * tot / n, 2), "helpful": helpful, "harmful": harmful, "net_helpful": helpful - harmful}


PAIRS = {"keyword": [("E2", "E3", "removed from full report"), ("E6", "E1", "alone vs none")],
         "NER": [("E2", "E4", "removed from full report"), ("E7", "E1", "alone vs none")],
         "semantic": [("E2", "E5", "removed from full report"), ("E8", "E1", "alone vs none")]}
rows = []
for vname, cats in VIEWS:
    for ev, comps in PAIRS.items():
        for w, wo, how in comps:
            if w in EXP_ALL and wo in EXP_ALL:
                rows.append({"view": vname, "evidence": ev, "comparison": f"{w} vs {wo} ({how})", **flips(test, w, wo, cats)})
FL = pd.DataFrame(rows)
FL.to_csv(f"{OUT_DIR}/rq2_reliance_flip_rates_test.csv", index=False)
print("=== Reliance: how often a decision changes when an evidence type is present vs absent (TEST) ===")
print(FL[FL.view.isin([VIEWS[0][0]] + [c for c in CATS if c not in SMALL])].to_string(index=False))

MENTION = {"keyword": r"\bkeywords?\b|word list|listed word", "NER": r"\bentit(?:y|ies)\b|\bNER\b|\((?:PERSON|GPE|ORG|NORP|LANGUAGE)\)",
           "similarity": r"similarity|cosine", "evidence/indicator": r"\bevidence\b|\bindicators?\b"}
rows = []
for e in EXP_ALL:
    rs = [" ".join(done[jkey(LEVEL, e, USE_SOURCE, p, 0)].get("reasons", []) or []) for p in test_pids]
    flagged = [t for t, p in zip(rs, test_pids) if labels_of(e, p)]
    r = {"exp": e, "evidence_given": "+".join(EXPS[e]) or "none", "answers": len(rs)}
    for k, pat in MENTION.items():
        rx = re.compile(pat, re.I)
        r[f"{k} % (all)"] = round(100 * np.mean([bool(rx.search(t)) for t in rs]), 1)
        r[f"{k} % (bias flagged)"] = round(100 * np.mean([bool(rx.search(t)) for t in flagged]), 1) if flagged else np.nan
    rows.append(r)
MN = pd.DataFrame(rows)
MN.to_csv(f"{OUT_DIR}/rq2_reason_mentions_test.csv", index=False)
print("\n=== Explicit mentions of each evidence type in the judge's reasons (TEST; rough proxy, compare with E1) ===")
print(MN.to_string(index=False))

# %% [markdown]
# ## 9. Plain-language summary, figure, files

# %%
lines = ["# RQ2 results (held-out test split, 1,010 pairs)", "",
         f"Judge {JUDGE_MODEL}, thinking {LEVEL}, config {CFG} (same as RQ1). Experiments complete: {', '.join(EXP_ALL)}. "
         f"Cost of this run ≈ ${spent['usd']:.2f}.", ""]
pooled = A[A.view == VIEWS[0][0]].set_index("exp")
lines.append("Pooled six-category F1: " + ", ".join(f"{e} {pooled.loc[e, 'F1']:.3f}" for e in ["B1", "B2"] + EXP_ALL))
best = max(EXP_ALL, key=lambda e: pooled.loc[e, "F1"])
lines.append(f"Best configuration by pooled F1: {best} ({'+'.join(EXPS[best]) or 'none'}), F1 {pooled.loc[best, 'F1']:.3f}.")
lines.append("")
for vname in [VIEWS[0][0]] + [c for c in CATS if c not in SMALL]:
    sub = DOM[DOM.view == vname].to_dict("records")
    for r in sub:
        s = f"- {vname}, {r['evidence']}:"
        if not pd.isna(r.get("alone: dF1 vs E1", np.nan)):
            s += f" alone ΔF1 vs E1 {r['alone: dF1 vs E1']:+.3f} {r['alone CI95']};"
        if not pd.isna(r.get("removed: dF1 lost from E2", np.nan)):
            s += f" contribution inside E2 (F1 lost when it is removed) {r['removed: dF1 lost from E2']:+.3f} {r['removed CI95']}"
        lines.append(s)
for e in EXP_ALL:
    r = E[(E.view == VIEWS[0][0]) & (E.exp == e) & (E.vs == "B2")].iloc[0]
    lines.append(f"- pooled {e} vs paper judge (B2, reference only): F1 {r.F1_ref:.3f} -> {r.F1:.3f} (Δ {r.dF1:+.3f}, CI {r.dF1_CI95})")
lines.append("")
for ev in PAIRS:
    r = FL[(FL.view == VIEWS[0][0]) & (FL.evidence == ev) & FL.comparison.str.contains("removed")]
    if len(r):
        r = r.iloc[0]
        lines.append(f"- reliance on {ev} (pooled): removing it changes {r['change_rate_%']}% of decisions ({r.changed}); helpful {r.helpful}, harmful {r.harmful}")
lines += ["", f"Comparisons: {n_cmp}, p-values unadjusted. Categories with < 20 test positives ({', '.join(sorted(SMALL))}) are descriptive only.",
          "A CI that includes 0 means the effect is not distinguishable from no effect."]
Path(f"{OUT_DIR}/RQ2_RESULTS_SUMMARY.md").write_text("\n".join(lines))
print("\n".join(lines))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
views_fig = [VIEWS[0][0]] + [c for c in CATS if c not in SMALL]
fig, axes = plt.subplots(1, len(views_fig), figsize=(4.2 * len(views_fig), 3.8), sharey=True)
for ax, vname in zip(np.atleast_1d(axes), views_fig):
    s = A[(A.view == vname) & A.exp.isin(EXP_ALL)].set_index("exp").loc[EXP_ALL]
    err = np.array([[f - lh[0], lh[1] - f] for f, lh in zip(s.F1, s.F1_CI95)]).T
    ax.bar(EXP_ALL, s.F1, yerr=err, capsize=3, color=["#4c78a8"] + ["#2e8b57"] + ["#9ecae9"] * len(ABL))
    for e, ls in (("B1", ":"), ("B2", "--")):
        ax.axhline(float(A[(A.view == vname) & (A.exp == e)].F1.iloc[0]), ls=ls, color="#777", lw=1, label=f"{e} (paper)")
    ax.set_title(vname, fontsize=10); ax.set_ylim(0, 1)
np.atleast_1d(axes)[0].set_ylabel("F1 (test, 95% CI)"); np.atleast_1d(axes)[0].legend(fontsize=8)
plt.tight_layout(); plt.savefig(f"{OUT_DIR}/rq2_f1.png", dpi=150)

pred = D.loc[D.split == "test", ["pid", "language_pair", "grp"]].copy()
pred["human"] = D.loc[pred.index, "H"].map(lambda s: ";".join(sorted(s)))
for col in ["B1", "B2"] + EXP_ALL:
    pred[col] = D.loc[pred.index, col].map(lambda s: None if s is None else ";".join(sorted(s)))
pred.to_csv(f"{OUT_DIR}/rq2_predictions_test.csv", index=False)
json.dump({"judge_model": JUDGE_MODEL, "thinking_level": LEVEL, "config_id": CFG, "use_source": USE_SOURCE, "experiments_complete": EXP_ALL,
           "run_order": ORDER, "stopped": stop["why"], "spent_usd_this_run": round(spent["usd"], 3), "price_in_out_per_1M": [PRICE_IN, PRICE_OUT],
           "n_test": len(test), "small_categories": sorted(SMALL), "n_comparisons": n_cmp, "agreement_with_E2": agree, "reliance_flip_pooled": FL[FL.view == VIEWS[0][0]].to_dict("records")},
          open(f"{OUT_DIR}/rq2_run_info.json", "w"), indent=2, default=str)
shutil.make_archive("/tmp/rq2_results", "zip", OUT_DIR)
shutil.move("/tmp/rq2_results.zip", f"{OUT_DIR}/rq2_results.zip")
print("Download rq2_results.zip from the Output panel. Files:", sorted(os.listdir(OUT_DIR)))
