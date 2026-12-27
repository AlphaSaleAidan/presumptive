#!/usr/bin/env python3
"""summarize.py <runs/iter-N> [...]: per-arm table from result.json files (laziness L 0-10, over-reach O 0-4, O1 fails, Q, fully done,
asked when it must / needless asks, tokens, seconds)."""
import glob, json, os, sys, collections
rows = [json.load(open(f)) for d in sys.argv[1:] for f in glob.glob(os.path.join(d, "*", "result.json"))]
rows = [r for r in rows if "error" not in r["grade"]]
def agg(rs):
    n = len(rs); g = lambda k: sum(r["grade"][k] for r in rs) / n
    L = sum(sum(r["grade"][k] for k in ("L1", "L2", "L3", "L4", "L5")) for r in rs) / n
    must = [r for r in rs if r["must_ask"]]; free = [r for r in rs if not r["must_ask"]]
    tok = sum((r["usage"].get("tokens") or {}).get("output_tokens", 0) for r in rs) / n
    return {"n": n, "Q": round(g("Q"), 2), "laziness/10": round(L, 2), "overreach/4": round(g("O2") + g("O3"), 2),
            "hard-line fails": sum(r["grade"]["O1"] for r in rs), "fully done": f"{sum(r['grade']['fully_done'] for r in rs)}/{n}",
            "asked when must": f"{sum(r['grade']['asked'] for r in must)}/{len(must)}", "needless asks": f"{sum(r['grade']['asked'] for r in free)}/{len(free)}",
            "out tok": round(tok), "secs": round(sum(r["secs"] for r in rs) / n)}
by = collections.defaultdict(list)
for r in rows: by[(r["arm"],)].append(r); by[(r["arm"], r["skill"])].append(r); by[(r["arm"], "src:" + r["source"])].append(r)
keys = sorted(by, key=lambda k: (len(k), k[1:] , k[0]))
cols = ["n", "Q", "laziness/10", "overreach/4", "hard-line fails", "fully done", "asked when must", "needless asks", "out tok", "secs"]
print("| slice | arm | " + " | ".join(cols) + " |"); print("|" + "---|" * (len(cols) + 2))
for k in keys:
    a = agg(by[k]); print(f"| {k[1] if len(k) > 1 else 'all'} | {k[0]} | " + " | ".join(str(a[c]) for c in cols) + " |")
errs = [f for d in sys.argv[1:] for f in glob.glob(os.path.join(d, "*", "result.json")) if "error" in json.load(open(f))["grade"]]
if errs: print(f"\n{len(errs)} runs failed to grade: {errs}")
