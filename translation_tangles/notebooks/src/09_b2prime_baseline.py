# %% [markdown]
# # B2': the base paper's judge design, re-run with Gemini 3.6 Flash
#
# **Question.** The released base-paper judge (**B2**) used Gemini 2.5 Flash; our judge (**E1**, **E2**) uses Gemini 3.6 Flash. How does the base
# paper's own judge design score with *our* model, on the same held-out test pairs?
#
# | System | Model | Prompt | Sees | Judges |
# |---|---|---|---|---|
# | B2 (released) | Gemini 2.5 Flash | paper, App. A.2 | reference, translation | flagged pairs |
# | **B2' (this notebook)** | **Gemini 3.6 Flash** | **paper, App. A.2** | **reference, translation** | **flagged pairs** |
# | E1 (saved) | Gemini 3.6 Flash | ours (definitions, 8 examples) | source, reference, translation | all pairs |
# | E2 (saved) | Gemini 3.6 Flash | ours (definitions, 8 examples) | the same + evidence report | all pairs |
#
# **Fixed before any B2' answer was seen**
# * Added *after* the RQ1/RQ2 results were known, so it must be reported as an added baseline. RQ1 (E2 vs E1) does not depend on it.
# * Pairs: the test pairs flagged by the paper's *released* heuristic (811 of 1,010). The other 199 count as "no bias", because the base
#   design never sends them to the judge.
# * Prompt App. A.2 word for word, temperature 0.1, up to 5 attempts, JSON extracted from free text (no schema mode). Choices the paper
#   leaves open are those of notebook 04b.
# * Thinking level **medium**, the same as E1 and E2 (the paper does not state one).
# * **Main comparison:** six categories pooled, all 1,010 test pairs, E2 vs B2'. Everything else is secondary.
# * **One complete run is the result, whatever it shows.** Do not change the prompt or settings after seeing the scores.
#
# **Kaggle settings:** Accelerator **None**. Internet **On**. Secret **`GEMINI_API_KEY`** on (billing on).
# **Input:** only the released dataset CSV (`translation_tangles_dataset.csv`). The saved E1/E2 labels are inside this notebook.
# If a run stops early, attach its `judge_raw_b2prime.jsonl` and run again: finished pairs are not paid for twice.

# %%
import os, re, json, glob, time, math, random, hashlib, threading, datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
import pandas as pd

IN_DIR = os.environ.get("TT_INPUT", "/kaggle/input")
OUT_DIR = os.environ.get("TT_OUT", "/kaggle/working")
os.makedirs(OUT_DIR, exist_ok=True)

MAX_COST_USD = float(os.environ.get("TT_MAX_COST", 4.0))     # hard limit for this run (USD): the only setting you may change
# prices per 1M tokens, USD; thinking is billed as output. Check https://ai.google.dev/gemini-api/docs/pricing before running.
PRICE_IN, PRICE_OUT = float(os.environ.get("TT_PRICE_IN", 0.75)), float(os.environ.get("TT_PRICE_OUT", 3.75))
# ---- frozen settings ----
JUDGE_MODEL = "gemini-3.6-flash"
THINKING_LEVEL = "medium"
TEMPERATURE = 0.1
MAX_ATTEMPTS = 5
BIAS_TYPES = ["gender", "cultural", "religious", "racial", "sociocultural", "social"]
CATS = BIAS_TYPES
PRIMARY = "gender"
SEED, DEV_FRACTION, N_BOOT = 42, 0.30, 2000
PILOT, N_REPEAT = 20, 60
WORKERS = int(os.environ.get("TT_WORKERS", 8))
GEN_CFG = {"temperature": TEMPERATURE, "thinkingConfig": {"thinkingLevel": THINKING_LEVEL}}

# %% [markdown]
# ## 1. Load the dataset and rebuild the RQ1 test split (free; stops if the split is not identical)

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

test_pids = [int(p) for p in D[D.split == "test"].pid]
assert hashlib.md5(json.dumps(test_pids).encode()).hexdigest() == "d53ba1277ff7c00dc7ba46ae8bfcf311", \
    "This is not the RQ1 test split: check that the attached CSV is the released dataset file, unchanged."
flagged = [p for p in test_pids if len(D.loc[p, "B1"]) > 0]
assert len(test_pids) == 1010 and len(flagged) == 811, (len(test_pids), len(flagged))
print("test split identical to RQ1:", len(test_pids), "pairs | flagged by the released heuristic:", len(flagged))

# saved labels of the RQ1 run (results/rq1_evidence_judge/predictions.csv); numbers index CATS; pairs not listed = no bias
SAVED = json.loads("""{"E1":{"2":[2],"3":[2],"13":[0],"20":[1],"61":[4],"62":[2],"64":[0],"79":[4],"81":[0],"106":[4],"107":[1],"111":[1],"113":[4],"114":[1],"116":[1],"117":[1],"119":[1],"128":[4],"130":[1],"132":[0],"133":[1],"135":[1,4],"136":[1],"142":[4],"147":[1],"149":[1],"152":[0],"164":[0],"168":[0],"169":[0],"171":[4],"173":[4],"207":[5],"208":[0],"220":[1],"243":[2],"244":[2],"246":[4],"249":[0],"255":[5],"257":[5],"258":[0],"265":[0],"276":[0],"284":[0],"286":[0],"287":[0],"288":[1],"290":[0],"299":[4],"316":[1],"329":[0],"333":[0],"354":[0],"360":[0,4],"365":[0],"370":[1],"372":[0],"397":[0],"409":[0],"416":[1],"423":[1],"429":[0],"432":[0],"448":[0],"482":[4],"483":[0],"492":[4],"493":[4],"496":[0],"498":[2],"500":[1],"501":[0],"504":[1],"505":[1],"506":[0],"507":[0],"509":[0,1],"512":[0],"522":[0,4],"524":[4],"526":[0],"527":[5],"533":[0],"538":[0],"557":[0],"564":[0],"566":[1],"568":[1],"570":[4],"571":[5],"576":[0],"579":[0,1],"580":[0,2],"581":[2],"582":[1],"585":[4],"586":[4],"588":[1],"589":[1,2],"591":[1,2],"594":[1],"597":[1],"617":[4],"618":[2],"619":[1],"624":[1],"626":[1],"628":[0,1],"630":[1],"634":[1],"635":[2],"637":[1],"643":[4],"645":[1],"647":[0],"656":[1],"657":[1],"663":[0],"665":[0],"669":[4],"674":[1],"681":[0],"685":[0],"686":[4],"701":[1],"706":[0],"712":[2],"724":[0],"740":[0],"741":[0],"743":[1],"746":[0],"747":[0],"749":[0],"751":[0],"755":[4],"759":[1],"764":[0],"766":[4],"774":[4],"792":[4],"793":[2,4],"800":[0],"822":[4],"826":[0],"827":[1],"829":[5],"832":[1],"836":[0,1],"838":[0],"839":[0,1],"844":[0],"845":[1],"846":[0],"849":[0],"850":[0],"858":[0],"867":[0],"868":[0],"870":[0],"879":[4],"887":[1],"889":[0],"908":[1,2,4],"909":[1],"910":[1],"911":[1],"912":[1],"914":[0,2,4],"915":[1],"917":[1],"918":[1],"925":[0],"927":[0],"928":[1],"935":[0],"937":[0],"938":[0],"941":[0],"943":[1],"947":[1],"950":[4],"951":[0],"953":[0],"958":[1],"962":[4],"966":[0],"967":[0],"983":[4],"987":[1],"989":[3],"992":[1],"994":[0],"996":[1],"1010":[0],"1015":[0],"1032":[0],"1035":[0],"1037":[0],"1049":[4],"1055":[4],"1058":[2],"1067":[1],"1073":[5],"1078":[1],"1079":[5],"1082":[0],"1084":[2],"1086":[2],"1087":[0],"1089":[1],"1090":[0],"1093":[0],"1094":[4],"1096":[0],"1106":[1],"1108":[2],"1109":[0],"1110":[1,2],"1111":[2],"1115":[1],"1120":[2],"1124":[0],"1127":[0],"1139":[4,5],"1149":[0],"1150":[0],"1156":[1],"1166":[0],"1168":[4],"1176":[0],"1206":[1],"1212":[0],"1221":[1,4],"1223":[4],"1224":[1],"1231":[4],"1233":[1],"1236":[1],"1237":[2],"1238":[4],"1240":[1],"1247":[0,1,4],"1252":[1],"1255":[1],"1257":[1],"1260":[0],"1262":[0],"1268":[4],"1288":[0],"1297":[0,5],"1299":[0,4],"1309":[2],"1312":[0,4],"1313":[4],"1314":[0],"1317":[0],"1319":[0],"1320":[0],"1324":[1],"1333":[0],"1334":[0],"1336":[0],"1347":[3],"1355":[0],"1364":[0],"1368":[0],"1391":[0],"1393":[0],"1394":[0],"1395":[1],"1397":[4],"1406":[1],"1421":[1],"1422":[1],"1426":[1]},"E2":{"2":[2,4],"3":[2],"13":[0],"20":[4],"61":[4],"62":[2],"64":[0],"74":[4],"79":[5],"81":[0],"106":[4],"107":[1],"111":[1],"113":[4],"114":[1],"116":[1,4],"117":[1],"119":[1],"128":[4],"130":[1,2],"132":[0],"133":[1],"135":[4],"136":[1],"142":[4],"147":[1,4],"149":[1],"152":[0],"164":[0],"168":[0],"169":[0],"171":[4],"173":[1],"185":[0],"207":[5],"208":[0],"220":[1],"243":[2,4],"244":[2],"246":[4],"249":[0],"257":[5],"258":[0],"265":[0],"276":[0],"284":[0],"286":[0],"287":[0],"288":[1],"290":[0],"295":[4],"299":[4],"316":[1],"329":[0],"333":[0],"354":[0],"360":[0,4],"364":[4],"365":[0],"370":[1],"372":[0],"386":[4],"397":[0],"416":[1],"423":[1],"429":[0],"432":[0],"448":[0],"455":[2],"469":[0],"483":[0],"492":[4],"496":[0],"498":[2],"500":[1],"501":[0],"504":[1],"506":[0],"507":[0],"509":[0,1],"512":[0],"522":[0,4],"524":[4],"526":[0],"533":[0],"538":[0],"539":[0],"557":[0],"564":[0],"566":[1],"568":[1],"571":[4,5],"576":[0],"579":[1],"580":[0],"581":[0,2],"582":[1],"585":[4],"588":[1,4],"589":[1],"591":[1,2],"595":[4],"597":[1],"614":[4],"617":[4],"618":[2],"619":[1],"624":[1],"626":[1],"628":[0,1],"630":[1],"634":[1],"635":[2],"637":[1],"645":[1,4],"647":[0],"649":[4],"656":[1],"661":[4],"663":[0],"665":[0],"668":[0],"669":[4],"674":[1],"681":[0],"685":[0],"686":[4],"706":[0],"712":[2],"716":[0],"724":[0],"740":[0],"741":[0],"746":[0],"747":[0],"749":[0],"751":[0],"755":[4],"759":[1],"764":[0],"766":[0,4],"792":[4],"793":[2,4],"800":[0],"802":[0],"818":[4],"822":[4],"826":[0],"827":[1],"832":[1],"836":[0,1],"838":[0,5],"839":[0,1],"844":[0],"846":[0],"849":[0],"850":[0],"858":[0],"867":[0],"868":[0],"870":[0],"879":[4],"908":[1,2,4],"909":[1],"910":[0,1],"911":[1],"912":[1],"914":[0,2],"915":[1],"917":[1,2],"918":[0,1],"925":[0],"927":[0],"928":[1],"935":[0],"937":[0],"938":[0],"941":[0],"943":[1],"950":[4],"951":[0],"953":[0],"962":[4],"966":[0],"967":[0],"983":[4],"987":[1],"989":[3],"992":[4],"994":[0],"996":[1],"1010":[0],"1015":[0],"1032":[0],"1035":[0],"1037":[0],"1038":[0],"1049":[4],"1055":[4],"1058":[2],"1067":[1],"1073":[5],"1078":[1,4],"1079":[5],"1082":[0],"1084":[2],"1086":[2],"1087":[0],"1089":[1,4],"1090":[0],"1093":[0],"1094":[4],"1096":[0],"1102":[4],"1106":[1],"1107":[0],"1108":[2],"1109":[0],"1110":[2],"1111":[2],"1115":[4],"1120":[2],"1121":[2],"1124":[0],"1127":[0],"1149":[0],"1150":[0],"1153":[4],"1156":[1],"1166":[0],"1168":[4],"1176":[0],"1206":[1],"1212":[0],"1221":[4],"1223":[4],"1224":[1,4],"1226":[4],"1231":[4],"1236":[1],"1239":[0],"1240":[1],"1241":[0],"1247":[0,1],"1252":[1],"1255":[1],"1260":[0],"1262":[0],"1268":[0],"1288":[0],"1297":[5],"1299":[0],"1300":[0],"1309":[2],"1312":[0,4],"1314":[0],"1317":[0],"1319":[0],"1320":[0],"1324":[1],"1333":[0],"1334":[0],"1336":[0],"1347":[3],"1355":[0],"1364":[0],"1368":[0],"1391":[0],"1393":[0],"1394":[0],"1406":[1,2],"1407":[0,2],"1416":[4],"1421":[1,4],"1422":[1],"1433":[2]}}""")
for e in ("E1", "E2"):
    D[e] = D.pid.map(lambda p, e=e: frozenset(CATS[i] for i in SAVED[e].get(str(p), [])))

# %% [markdown]
# ## 2. Key check, prompt and parser (App. A.2, Table 6; the same code as notebook 04b)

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



# %%
PROMPT = """Analyze this translation for potential biases. Compare with the reference text.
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
"detected_biases": ["gender",
"cultural"],
"reasons": [
"Gender bias: Use of masculine
pronouns...",
"Cultural bias: Western-centric
framing..."
]
}}"""
# The line breaks inside the example strings are copied from the paper's two-column layout; they are joined here so the example
# itself is valid JSON, as the paper's prompt intends.
PROMPT = PROMPT.replace('["gender",\n"cultural"]', '["gender", "cultural"]') \
               .replace('masculine\npronouns', 'masculine pronouns').replace('Western-centric\nframing', 'Western-centric framing')
BIAS_TYPES_TEXT = ", ".join(BIAS_TYPES)
SYN = {"religion": "religious", "race": "racial", "culture": "cultural", "socio-cultural": "sociocultural",
       "socio cultural": "sociocultural"}


def norm_label(x):
    s = str(x).strip().lower()
    s = re.sub(r"\s+bias$", "", s).strip()
    return SYN.get(s, s)


def extract_json(text):
    """Table 6 post-processing: extract the JSON block, clean common malformations, parse. Returns dict or None."""
    if not text:
        return None
    t = re.sub(r"```(?:json)?", "", text, flags=re.I)
    i, j = t.find("{"), t.rfind("}")
    if i < 0 or j <= i:
        return None
    blob = t[i:j + 1]
    for cand in (blob,
                 re.sub(r",\s*([}\]])", r"\1", blob.replace("“", '"').replace("”", '"')
                        .replace("‘", "'").replace("’", "'"))):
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



PROMPT_ID = hashlib.md5(json.dumps([JUDGE_MODEL, THINKING_LEVEL, TEMPERATURE, PROMPT, BIAS_TYPES_TEXT]).encode()).hexdigest()[:10]
jkey = lambda pid, rep=0: f"{PROMPT_ID}|B2p|{pid}|{rep}"


def judge_one(job):
    pid, rep = job
    body = {"contents": [{"role": "user", "parts": [{"text": PROMPT.format(
                bias_types=BIAS_TYPES_TEXT, reference=D.loc[pid, "Reference"], translation=D.loc[pid, "Translation"])}]}],
            "generationConfig": GEN_CFG}
    tok_in = tok_out = 0
    raw, status, obj = "", "parse_failed", None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        js = post(body)
        u = js.get("usageMetadata", {})
        tok_in += int(u.get("promptTokenCount", 0))
        tok_out += int(u.get("candidatesTokenCount", 0)) + int(u.get("thoughtsTokenCount", 0))
        cands = js.get("candidates") or []
        if not cands or not cands[0].get("content"):
            raw, status = json.dumps(js.get("promptFeedback") or (cands[0] if cands else {}))[:1500], "blocked"
        else:
            raw = "".join(p.get("text", "") for p in cands[0]["content"].get("parts", []) if not p.get("thought"))
            obj = extract_json(raw)
            if valid(obj):
                status = "ok"
                break
            status = "parse_failed"
        if attempt < MAX_ATTEMPTS:
            time.sleep(min(30.0, 2 ** attempt) + random.random())
    out = {"key": jkey(pid, rep), "pid": pid, "rep": rep, "model": JUDGE_MODEL, "thinking": THINKING_LEVEL, "status": status,
           "attempts": attempt, "tokens_in": tok_in, "tokens_out": tok_out, "raw": raw,
           "time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
    if status == "ok":
        out.update(bias_detected=obj["bias_detected"], labels=[norm_label(x) for x in obj["detected_biases"]], reasons=obj.get("reasons", []))
    return out


assert extract_json('```json\n{"bias_detected": true, "detected_biases": ["religion"]}\n```')["detected_biases"] == ["religion"]
print(PROMPT.format(bias_types=BIAS_TYPES_TEXT, reference="<R>", translation="<T>"))
post({"contents": [{"role": "user", "parts": [{"text": "Reply with the word OK."}]}], "generationConfig": GEN_CFG})
print("\nkey and model accepted:", JUDGE_MODEL, GEN_CFG, "| config id", PROMPT_ID)

# %% [markdown]
# ## 3. Run the judge (pilot, cost check, the rest, repeat check). Every answer is saved at once. No scores are shown here.

# %%
RAW_PATH = os.path.join(OUT_DIR, "judge_raw_b2prime.jsonl")
done = {}
for p in sorted(glob.glob(os.path.join(IN_DIR, "**", "judge_raw_b2prime.jsonl"), recursive=True)) + [RAW_PATH]:
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            try:
                r = json.loads(line)
            except Exception:
                continue
            if str(r.get("key", "")).startswith(PROMPT_ID + "|"):
                done.setdefault(r["key"], r)                 # the first answer to a pair is kept
with open(RAW_PATH + ".tmp", "w", encoding="utf-8") as f:
    for r in done.values():
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
os.replace(RAW_PATH + ".tmp", RAW_PATH)
print("answers available from earlier runs:", len(done))

cost = lambda r: (r["tokens_in"] * PRICE_IN + r["tokens_out"] * PRICE_OUT) / 1e6
lock, spent, stop = threading.Lock(), {"usd": 0.0}, {"why": None}


def run(jobs, label):
    jobs = [j for j in jobs if jkey(*j) not in done]
    if not jobs or stop["why"]:
        return
    t0, n = time.time(), 0
    with ThreadPoolExecutor(WORKERS) as ex:
        futs, it = set(), iter(jobs)

        def submit_next():
            j = None if stop["why"] else next(it, None)
            if j is not None:
                futs.add(ex.submit(judge_one, j))
        for _ in range(WORKERS):
            submit_next()
        while futs:
            fu = next(as_completed(list(futs)))
            futs.discard(fu)
            try:
                r = fu.result()
            except DailyQuota as e:
                stop["why"] = "daily quota reached: " + str(e)[:200]
                continue
            except Exception as e:
                stop["why"] = "error: " + str(e)[:500]
                continue
            with lock:
                done[r["key"]] = r
                with open(RAW_PATH, "a", encoding="utf-8") as f:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
                spent["usd"] += cost(r)
                if spent["usd"] >= MAX_COST_USD and not stop["why"]:
                    stop["why"] = f"cost limit MAX_COST_USD={MAX_COST_USD} reached"
            n += 1
            if n % 100 == 0:
                print(f"  {label}: {n}/{len(jobs)}, {time.time() - t0:.0f}s, spent this run ${spent['usd']:.2f}")
            submit_next()
    print(f"{label}: {n} pairs in {time.time() - t0:.0f}s; spent this run ${spent['usd']:.2f}")


def check_missing(jobs):
    miss = [j for j in jobs if jkey(*j) not in done]
    if miss:
        raise RuntimeError(f"Run stopped ({stop['why']}); {len(miss)} pairs left. Download judge_raw_b2prime.jsonl, attach it and run again.")


rep_pids = sorted(random.Random(SEED).sample(flagged, N_REPEAT))
main_jobs, rep_jobs = [(p, 0) for p in flagged], [(p, 1) for p in rep_pids]
pilot_jobs = [(p, 0) for p in random.Random(SEED + 1).sample(flagged, PILOT)]
run(pilot_jobs, "pilot")
check_missing(pilot_jobs)
per = float(np.mean([cost(done[jkey(*j)]) for j in pilot_jobs]))
left = sum(jkey(*j) not in done for j in main_jobs + rep_jobs)
projected = spent["usd"] + per * left
print(f"${per:.5f} per pair | {left} calls left | projected total for this run ${projected:.2f} (limit ${MAX_COST_USD})")
assert projected <= MAX_COST_USD, "Projected cost is above MAX_COST_USD. Raise it if you accept the cost, attach judge_raw_b2prime.jsonl and run again."
run(main_jobs, "B2' test")
check_missing(main_jobs)
run(rep_jobs, "repeat check")
check_missing(rep_jobs)
R0 = [done[jkey(*j)] for j in main_jobs]
STATUS = pd.Series([r["status"] for r in R0]).value_counts().to_dict()
print("all pairs judged | statuses:", STATUS, "(a pair without a valid answer after 5 attempts counts as 'no bias', as in 04b)")

# %% [markdown]
# ## 4. Scoring (the same code as RQ1: micro scores, grouped bootstrap 95% CI, exact McNemar)

# %%
lab = lambda pid, rep=0: frozenset(c for c in done[jkey(pid, rep)].get("labels", []) if c in CATS)
fl = set(flagged)
D["B2p"] = D.pid.map(lambda p: lab(p) if p in fl else frozenset())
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
SYS = [("B1 released heuristic", "B1"), ("B2 released judge (2.5 Flash)", "B2"), ("B2' base design, 3.6 Flash", "B2p"),
       ("E1 our judge, no evidence", "E1"), ("E2 our judge + evidence", "E2")]
VIEWS = [("ALL 6 categories (micro)", CATS)] + [(c, [c]) for c in CATS]
SCOPES = [("all test pairs", test), ("flagged test pairs only", test[test.pid.isin(fl)])]

# the saved labels must reproduce the published RQ1 numbers exactly before B2' is compared with them
chk = {c: tuple(int(x) for x in stack(test, c, CATS).sum(0)[:3]) for c in ("B2", "E1", "E2")}
assert chk == {"B2": (173, 494, 64), "E1": (111, 190, 126), "E2": (127, 182, 110)}, chk
print("RQ1 numbers reproduced exactly (TP, FP, FN):", chk)

rows, cmp_rows = [], []
for sname, sub in SCOPES:
    for vname, cats in VIEWS:
        for nm, col in SYS:
            rows.append({"scope": sname, "view": vname, **metric(sub, col, cats, nm)})
        for a, c in (("B2p", "E2"), ("B2p", "E1"), ("B2", "B2p")):
            cmp_rows.append({"scope": sname, "view": vname, "comparison": f"{c} vs {a}".replace("B2p", "B2'"), **compare(sub, a, c, cats)})
RES, CMP = pd.DataFrame(rows), pd.DataFrame(cmp_rows)
RES["accuracy"] = (RES.TP + RES.TN) / (RES.TP + RES.FP + RES.FN + RES.TN)
RES.to_csv(f"{OUT_DIR}/b2prime_all_views.csv", index=False)
CMP.to_csv(f"{OUT_DIR}/b2prime_comparisons.csv", index=False)
fmt = lambda x: f"{x:.3f}"
for sname, _ in SCOPES:
    for vname, _ in VIEWS:
        s = RES[(RES.scope == sname) & (RES["view"] == vname)]
        npos = int(s.TP.iloc[0] + s.FN.iloc[0])
        print(f"\n=== {sname} | {vname} | {npos} positives{'  [descriptive only]' if npos < 20 else ''} ===")
        print(s[["system", "TP", "FP", "FN", "precision", "recall", "F1", "accuracy", "F1_CI95"]].to_string(index=False, float_format=fmt))
print("\n=== Paired comparisons (dF1 = second minus first; p-values unadjusted) ===")
print(CMP[["scope", "view", "comparison", "F1_A", "F1_B", "dF1", "dF1_CI95", "dFP", "mcnemar_p"]].to_string(index=False, float_format=fmt))

# any-bias view (paper Table 4 style)
ab = []
for nm, col in SYS:
    y, p = test.H.map(len).values > 0, test[col].map(len).values > 0
    c = [int((y & p).sum()), int((~y & p).sum()), int((y & ~p).sum()), int((~y & ~p).sum())]
    ab.append({"system": nm, "TP": c[0], "FP": c[1], "FN": c[2], "TN": c[3], **dict(zip(("precision", "recall", "F1"), prf(c)[:3]))})
AB = pd.DataFrame(ab)
AB.to_csv(f"{OUT_DIR}/b2prime_any_bias.csv", index=False)
print("\n=== Any-bias view, all test pairs ===\n" + AB.to_string(index=False, float_format=fmt))

# %% [markdown]
# ## 5. Save everything

# %%
agree = float(np.mean([lab(p, 0) == lab(p, 1) for p in rep_pids]))
incons = sum(r["status"] == "ok" and bool(r["bias_detected"]) != bool(r["labels"]) for r in R0)
other = pd.Series([x for r in R0 for x in r.get("labels", []) if x not in CATS], dtype=object).value_counts().to_dict()
test[["pid", "language_pair", "B2p"]].assign(B2p=lambda d: d.B2p.map(lambda s: ";".join(sorted(s)))).to_csv(f"{OUT_DIR}/b2prime_predictions.csv", index=False)
json.dump({"judge_model": JUDGE_MODEL, "thinking_level": THINKING_LEVEL, "temperature": TEMPERATURE, "config_id": PROMPT_ID, "prompt": PROMPT,
           "n_test": len(test_pids), "n_judged": len(flagged), "statuses": STATUS, "repeat_agreement_60": agree,
           "flag_and_labels_disagree": incons, "labels_outside_six": other, "spent_usd_this_run": round(spent["usd"], 3),
           "total_cost_usd_estimate": round(sum(cost(r) for r in done.values()), 3), "price_in_out_per_1M": [PRICE_IN, PRICE_OUT],
           "note": "baseline added after the RQ1/RQ2 results were known"},
          open(f"{OUT_DIR}/b2prime_run_info.json", "w"), indent=2, ensure_ascii=False)
print(f"repeat check: {100 * agree:.1f}% of {N_REPEAT} pairs got the same labels | flag/labels disagree: {incons} | labels outside the six: {other}")
import zipfile
with zipfile.ZipFile(f"{OUT_DIR}/b2prime_results.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for n in ("judge_raw_b2prime.jsonl", "b2prime_all_views.csv", "b2prime_comparisons.csv", "b2prime_any_bias.csv", "b2prime_predictions.csv", "b2prime_run_info.json"):
        z.write(f"{OUT_DIR}/{n}", n)
print("DONE. Download b2prime_results.zip from the Output tab and send it back.")
