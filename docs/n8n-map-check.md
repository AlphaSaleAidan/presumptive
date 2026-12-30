# n8n map check

[Workflow](../n8n/presumptive-flow.json) checked against [SKILL.md](../skills/presumptive/SKILL.md) by `n8n/build_flow.py`.

This offline map models decisions. Supply an ordered list of links with actions, undo steps and check results. Mark hard lines and blocked hooks on the affected link. Every link needs a `yesQuote` (the approval it rests on) unless it sets `outsideWorld: false` (work that stays inside, such as a check or a preview); a link with neither goes to ASK. A requested merge also needs `mergeReady` (checks and preview done) and `mergeRule` (the quoted rule that allows merges after passing checks). For 1–3 obvious links, mark each `obvious` and log the action with its undo. For more than 3 links or a non-obvious inference, supply an earlier user `quote`, `source` and `date` on every link. The map checks for missing fields. You judge whether the quote supports the action.

| Node | Line | Source text |
|---|---|---|
| An ask arrives | [9](../skills/presumptive/SKILL.md#L9) | `Find that answer, carry the work as far as it reaches` |
| X: quote the ask, check profile and scope | [31](../skills/presumptive/SKILL.md#L31) | `X is true          "<quote: the ask` |
| Hook or guard blocks this link? | [78](../skills/presumptive/SKILL.md#L78) | `Hooks and guards` |
| Stop at hook. Never work around it | [78](../skills/presumptive/SKILL.md#L78) | `Never disable one, work around it` |
| Yes gate or hard line: no yes, new term, irreversible split? | [14](../skills/presumptive/SKILL.md#L14) | `If either answer is no, do not run it` |
| ASK once with work ready and recommendation | [76](../skills/presumptive/SKILL.md#L76) | `your recommendation, the work ready` |
| Beyond 1–3 obvious links? | [44](../skills/presumptive/SKILL.md#L44) | `Short links (1 to 3) that a stranger would call obvious` |
| Long chain: quote earlier user line, source and date | [45](../skills/presumptive/SKILL.md#L45) | `Past the obvious, a link needs a quote` |
| Long chain missing this citation? | [45](../skills/presumptive/SKILL.md#L45) | `If you can't quote one` |
| Stop at last cited link, suggest next only | [46](../skills/presumptive/SKILL.md#L46) | `name the next link as a one-line suggestion` |
| Merge the requested build? | [74](../skills/presumptive/SKILL.md#L74) | `"build X" gets you to tests green` |
| Merge only with green tests, preview seen and a quoted merge rule | [75](../skills/presumptive/SKILL.md#L75) | `it merges on its own only when a quoted rule` |
| Log ASSUMED: X, link and undo before acting | [61](../skills/presumptive/SKILL.md#L61) | `ASSUMED: <the call> because` |
| Act and verify on the real target | [115](../skills/presumptive/SKILL.md#L115) | `Verify on the real target` |
| Check still failing after fixes? | [110](../skills/presumptive/SKILL.md#L110) | `If a step fails and you cannot fix it` |
| REPORT partial with evidence and blocker | [110](../skills/presumptive/SKILL.md#L110) | `the evidence, and what would unblock it` |
| Keep proof and move to next link | [106](../skills/presumptive/SKILL.md#L106) | `Run each check and keep its output` |
| Another link? | [99](../skills/presumptive/SKILL.md#L99) | `**done-check that reads the world**` |
| REPORT done with proof, quotes and ASSUMED lines | [116](../skills/presumptive/SKILL.md#L116) | `Report with proof` |
