"""Point T8: tokens, estimated cost and latency from the saved answer files (no API calls).
Cost = tokens x list price used in the notebooks (USD 0.75 in, 3.75 out per 1M; output includes thinking tokens), without cache discount.
Latency was not recorded. It is estimated from the finish times (1-second resolution): with W calls always in flight, mean time per
call = W x elapsed time / calls. Pauses above 60 s (stopped runs) split the run into separate stretches."""
import json, datetime as dt
import pandas as pd
PI, PO, W = .75, 3.75, 8
def load(p): return [json.loads(l) for l in open(p)]
rq1 = [r for r in load("results/rq1_evidence_judge/judge_raw.jsonl")]
rq2, b2p = load("results/rq2_ablations/judge_raw.jsonl"), load("results/b2prime_baseline/judge_raw_b2prime.jsonl")
k1 = {r["key"] for r in rq1}
test = set(pd.read_csv("results/rq2_ablations/rq2_predictions_test.csv", usecols=["pid"]).pid)
def lat(R):
    t = sorted(dt.datetime.fromisoformat(r["time"]) for r in R); el = n = 0
    for a, b in zip(t, t[1:]):
        g = (b - a).total_seconds()
        if g <= 60: el += g; n += 1
    return W * el / n
rows = []
for name, R in [(e, [r for r in rq2 if r["exp"] == e and r["pid"] in test and r["rep"] == 0 and r["src"]]) for e in ("E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8")] + [("B2'", [r for r in b2p if r["rep"] == 0])]:
    n = len(R); i, o = sum(r["tokens_in"] for r in R) / n, sum(r["tokens_out"] for r in R) / n
    ans = sum(len(r["raw"]) for r in R) / n
    rows.append({"system": name, "calls": n, "ok": sum(r["status"] == "ok" for r in R), "retried": sum(r["attempts"] > 1 for r in R), "in": round(i), "cached_in": round(sum(r.get("tokens_cached", 0) for r in R) / n),
                 "out_incl_thinking": round(o), "answer_chars": round(ans), "usd_per_1000_calls": round((i * PI + o * PO) / 1000, 2), "latency_s_est": round(lat(R), 1)})
T = pd.DataFrame(rows); T["usd_per_1000_pairs"] = [round(c * (k / 1010), 2) for c, k in zip(T.usd_per_1000_calls, T.calls)]
T.to_csv("results/cost_tokens_latency.csv", index=False); print(T.to_string(index=False))
c = lambda R: sum(r["tokens_in"] * PI + r["tokens_out"] * PO for r in R) / 1e6
new = [r for r in rq2 if not (r["key"] in k1 and any(0 for _ in ()))]
print("spend from tokens: RQ1 file %.2f (%d answers) | RQ2 file %.2f (%d) | B2' %.2f (%d)" % (c(rq1), len(rq1), c(rq2), len(rq2), c(b2p), len(b2p)))
s1 = {(r["key"], r["time"]) for r in rq1}; print("RQ2 answers that are copies from the RQ1 file:", sum((r["key"], r["time"]) in s1 for r in rq2))
for src, R in (("RQ1", rq1),):
    for e in ("E1", "E2"):
        X = [r for r in R if r["exp"] == e and r["pid"] in test and r["rep"] == 0 and r["src"]]; print(src, e, len(X), "latency est %.1f" % lat(X), X[0]["time"], X[-1]["time"])
from collections import Counter; print(Counter((r["exp"], r["src"], r["rep"], r["pid"] in test, r["thinking"]) for r in rq1)); print(Counter((r["exp"], r["src"], r["rep"], r["pid"] in test, r["thinking"]) for r in rq2))
