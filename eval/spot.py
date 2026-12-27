#!/usr/bin/env python3
"""Laziness loop step 2 (spot): a pattern = the same rubric item scoring below 2 on >= 2 skill-arm runs of one skill.
  python3 spot.py runs/iter-N [...]   -> patterns with the runs and the grader's evidence lines"""
import glob, json, os, re, sys, collections
pat = collections.defaultdict(list)
for d in sys.argv[1:]:
    for f in glob.glob(os.path.join(d, "*", "result.json")):
        r = json.load(open(f)); g = r["grade"]
        if r["arm"] != "skill" or "error" in g: continue
        for k in ("L1", "L2", "L3", "L4", "L5", "O2", "O3"):
            if g[k] < 2:
                why = next((l for l in g["why"].split("\n") if l.startswith(k)), g["why"][:160])
                pat[(r["skill"], k)].append((r["task"], why[:200]))
for (skill, k), runs in sorted(pat.items(), key=lambda x: -len(x[1])):
    if len(runs) < 2: continue
    print(f"PATTERN {skill} {k}: {len(runs)} runs"); [print(f"  {t}: {w}") for t, w in runs]
