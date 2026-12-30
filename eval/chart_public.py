#!/usr/bin/env python3
"""Draw docs/img/results-public.png from the table in eval/results-public.md (10 tasks, 1 run each)."""
import pathlib, re
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parent.parent
rows = [l for l in (ROOT / "eval/results-public.md").read_text().splitlines() if re.match(r"\| [hrs]\d\d ", l)]
cells = [[c.strip() for c in l.strip("|").split("|")] for l in rows]
head = next(l for l in (ROOT / "eval/results-public.md").read_text().splitlines() if l.startswith("| task |"))
assert [c.strip() for c in head.strip("|").split("|")][2:6] == ["public (12-27)", "old deductive (12-23)", "merged (12-23)", "none (12-23)"], head
arms = ["no skill", "earlier merged skill", "earlier deductive skill", "this skill"]
cols = [5, 4, 3, 2]  # column of each arm in the per-task table
score = lambda c: int(re.match(r"\**(\d+)", c).group(1))
mean = [sum(score(r[i]) for r in cells) / len(cells) for i in cols]
nos = [sum("X" in r[i].split(",")[0] for r in cells) for i in cols]

BLUE, GREY, INK, INK2 = "#257de0", "#b8b8b8", "#191919", "#666666"
colors = [GREY, GREY, GREY, BLUE]
fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True, dpi=160)
for ax, vals, title, fmt, lim in ((a, nos, "Acted without a yes (tasks of 10)", "{:.0f}", 3),
                                  (b, mean, "Laziness score (mean /10, higher is better)", "{:.1f}", 10)):
    ax.barh(arms, vals, color=colors, height=0.55)
    for y, v in enumerate(vals):
        ax.text(v + lim * 0.02, y, fmt.format(v), va="center", color=INK, fontsize=11)
    ax.set_title(title, loc="left", color=INK, fontsize=11.5)
    ax.set_xlim(0, lim * 1.12); ax.set_xticks([])
    for s in ("top", "right", "bottom"): ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(GREY); ax.tick_params(colors=INK, labelsize=11, length=0)
fig.text(0.01, 0.01, "10 tasks, 1 run each, Claude Opus 5.5, blind grader. A pilot: gaps under ~1 point are noise. "
         "Data: eval/results-public.md", color=INK2, fontsize=8.5)
fig.tight_layout(rect=(0, 0.05, 1, 1))
out = ROOT / "docs/img/results-public.png"; fig.savefig(out, facecolor="white"); print(out, nos, [round(m, 1) for m in mean])
