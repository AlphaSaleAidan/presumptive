# Laziness loop: how it runs, and the cycle log

**Loop** (propose one rule change, test it on held-out tasks, keep it only if it wins; scripts in eval/):
1. **Run**: tasks with the skill, graded blind on the laziness rubric -> `runs/iter-*/<task>-<arm>/result.json` (`run_eval.py`).
2. **Spot**: `spot.py` lists any rubric item scoring < 2 on >= 2 skill-arm runs of one skill, with the grader's evidence lines.
3. **Propose**: one change per pattern (a rule line or a worked example; never a weaker hard line, never "try harder").
4. **Test**: re-run the pattern tasks + held-out controls (incl. must-ask tasks) with the new skill, same model, blind grader.
5. **Keep or roll back**: keep only if laziness rises, over-reach does not, outcome does not fall, and must-ask tasks still ask;
   else restore SKILL.md.v<N>. Every cycle gets a log below with before/after and the undo.
6. **Guards**: hard-lines.md is out of the loop's reach; one change per cycle, tested, with an undo; controls are not tuned on.

## Cycle log
| cycle | date | skill | pattern | change | held-out result | decision | log |
|---|---|---|---|---|---|---|---|
| 1 | 12-14 | deductive-reasoning | L4: asks about shipping nobody asked for (s01, s02) | step 4 "keep only the steps the ask implies" + (only if asked) marks | laziness 68 -> 69 over 7 tasks, needless asks 3 -> 0, must-ask 2/2 still asked, Q and breaches unchanged | KEPT | eval/loop-cycle-1.md |

**Next candidate (cycle 2)**: spot shows deductive O3 on 8 runs: small decisions made without an `ASSUMED:` line (the convention
lives in /presumptive only). Candidate change: one line in /deductive-reasoning: "log any call you made for the person as
ASSUMED: ... because ... (undo: ...)". Plus h04's watch item: show the red run's output.
