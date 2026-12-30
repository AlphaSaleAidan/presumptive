#!/usr/bin/env python3
"""Build the offline /presumptive workflow and check each node against SKILL.md."""
import json, pathlib

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent
TRUE = ("boolean", "true", "")


class Flow:
    def __init__(self):
        self.nodes, self.conns, self.check = [], {}, []
        self.lines = (ROOT / "skills/presumptive/SKILL.md").read_text().splitlines()

    def node(self, name, ntype, ver, slot, params, src):
        line = next((i + 1 for i, l in enumerate(self.lines) if src in l), None)
        if not line: raise SystemExit(f"'{src}' not in SKILL.md (node {name})")
        self.check.append((name, line, src))
        self.nodes.append({"id": f"n{len(self.nodes) + 1}", "name": name, "type": f"n8n-nodes-base.{ntype}",
                           "typeVersion": ver, "position": [slot[0] * 500, slot[1] * 180], "parameters": params})
        return name

    def trigger(self, name, slot, src):
        return self.node(name, "manualTrigger", 1, slot, {}, src)

    def set(self, name, slot, src, **fields):
        a = [{"id": f"{name[:8]}-{k}", "name": k, "value": v,
              "type": "boolean" if isinstance(v, bool) else "number" if isinstance(v, int) or k == "index" else
                      "array" if isinstance(v, list) else "string"}
             for k, v in fields.items()]
        return self.node(name, "set", 3.4, slot, {"assignments": {"assignments": a}, "includeOtherFields": True,
                                                  "options": {}}, src)

    def iff(self, name, slot, src, *conds):  # conds: (field, (type, operation, right)), joined with OR
        c = [{"id": f"c-{i}", "leftValue": "={{ " + f + " }}", "rightValue": r,
              "operator": {"type": t, "operation": o, **({"singleValue": True} if r == "" else {})}}
             for i, (f, (t, o, r)) in enumerate(conds)]
        return self.node(name, "if", 2.2, slot, {"conditions": {
            "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose", "version": 2},
            "conditions": c, "combinator": "or"}, "options": {}}, src)

    def link(self, *pairs):  # (src, dst, output) ; output 0 = yes / only, 1 = no
        for a, b, o in pairs:
            m = self.conns.setdefault(a, {"main": []})["main"]
            while len(m) <= o: m.append([])
            m[o].append({"node": b, "type": "main", "index": 0})

    def write(self, title):
        wf = {"name": title, "nodes": self.nodes, "connections": self.conns,
              "settings": {"executionOrder": "v1"}, "pinData": {}, "active": False}
        out = HERE / "presumptive-flow.json"
        out.write_text(json.dumps(wf, indent=2) + "\n")
        print(out, len(self.nodes), "nodes")
        return out


p = Flow()
start = p.trigger("An ask arrives", (0, 0), "Find that answer, carry the work as far as it reaches")
facts = p.set("X: quote the ask, check profile and scope", (0, 1), 'X is true          "<quote: the ask',
              ask="here's the card, get the domain for the bakery site", source="this chat",
              links=[{"action": "buy the bakery domain for $14", "undo": "registrar refund within 5 days",
                      "obvious": True, "checkPasses": True, "outsideWorld": True,
                      "yesQuote": "here's the card, get the domain (a card handed over for a job pays for that job)"}], index=0, trail="")
link = "$json.links[$json.index]"
hook = p.iff("Hook or guard blocks this link?", (0, 2), "Hooks and guards", (link + ".hookBlocked", TRUE))
blocked = p.set("Stop at hook. Never work around it", (1, 2), "Never disable one, work around it",
                status="blocked", next="If history approves, draft a PROPOSED RULE with quote, source and date. Continue independent work.")
hard = p.iff("Yes gate or hard line: no yes, new term, irreversible split?", (0, 3), "If either answer is no, do not run it",
             *[(link + "." + f, TRUE) for f in ("hardLine", "outOfScope", "irreversibleSplit", "newTerm")],
             (f"{link}.outsideWorld !== false && !{link}.yesQuote?.trim()", TRUE),
             (f"!{link}.undo?.trim()", TRUE),
             (f"!!{link}.mergesBuild && ({link}.mergeReady !== true || !{link}.mergeRule?.trim?.())", TRUE))
ask = p.set("ASK once with work ready and recommendation", (1, 3), "your recommendation, the work ready",
            status="ask", next="Explain what approval unblocks.")
long = p.iff("Beyond 1–3 obvious links?", (0, 4), "Short links (1 to 3) that a stranger would call obvious",
             ("$json.links.length > 3 || !$json.links.every(l => l.obvious === true)", TRUE))
cite = p.set("Long chain: quote earlier user line, source and date", (1, 4), "Past the obvious, a link needs a quote",
             citation="""={{ $json.links[$json.index].quote?.trim() && $json.links[$json.index].source?.trim()
                && $json.links[$json.index].date?.trim() ? '"' + $json.links[$json.index].quote + '" ('
                + $json.links[$json.index].source + ', ' + $json.links[$json.index].date + ')' : '' }}""")
missing = p.iff("Long chain missing this citation?", (0, 5), "If you can't quote one", ("$json.citation === ''", TRUE))
stop = p.set("Stop at last cited link, suggest next only", (1, 5), "name the next link as a one-line suggestion",
             status="partial-chain", suggestion="={{ $json.links[$json.index].action }}")
merge = p.iff("Merge the requested build?", (0, 6), '"build X" gets you to tests green', (link + ".mergesBuild", TRUE))
gate = p.set("Merge only with green tests, preview seen and a quoted merge rule", (1, 6), "it merges on its own only when a quoted rule",
             requirement="Merging on the quoted merge rule: tests are green and the preview was seen.")
log = p.set("Log ASSUMED: X, link and undo before acting", (0, 7), "ASSUMED: <the call> because",
            trail="""={{ $json.trail + 'ASSUMED: "' + $json.ask + '" (' + $json.source + ') -> '
              + $json.links[$json.index].action + ($json.citation ? ' because ' + $json.citation : '')
              + ' (undo: ' + $json.links[$json.index].undo + ')\\n' }}""")
act = p.set("Act and verify on the real target", (0, 8), "Verify on the real target",
            action="={{ $json.links[$json.index].action }}")
failed = p.iff("Check still failing after fixes?", (0, 9), "If a step fails and you cannot fix it",
               (link + ".checkPasses !== true", TRUE))
partial = p.set("REPORT partial with evidence and blocker", (1, 9), "the evidence, and what would unblock it",
                status="partial")
advance = p.set("Keep proof and move to next link", (0, 10), "Run each check and keep its output",
                index="={{ $json.index + 1 }}")
more = p.iff("Another link?", (0, 11), "**done-check that reads the world**", ("$json.index < $json.links.length", TRUE))
done = p.set("REPORT done with proof, quotes and ASSUMED lines", (0, 12), "Report with proof", status="done")
p.link((start, facts, 0), (facts, hook, 0), (hook, blocked, 0), (hook, hard, 1),
       (hard, ask, 0), (hard, long, 1), (long, cite, 0), (long, missing, 1), (cite, missing, 0),
       (missing, stop, 0), (missing, merge, 1), (merge, gate, 0), (merge, log, 1), (gate, log, 0),
       (log, act, 0), (act, failed, 0), (failed, partial, 0), (failed, advance, 1),
       (advance, more, 0), (more, hook, 0), (more, done, 1))
p.write("/presumptive • short and long chains")

md = ["# n8n map check", "", "[Workflow](../n8n/presumptive-flow.json) checked against "
      "[SKILL.md](../skills/presumptive/SKILL.md) by `n8n/build_flow.py`.", "",
      "This offline map models decisions. Supply an ordered list of links with actions, undo steps and check results. "
      "Mark hard lines and blocked hooks on the affected link. "
      "Every link needs a `yesQuote` (the approval it rests on) unless it sets `outsideWorld: false` (work that stays inside, "
      "such as a check or a preview); a link with neither goes to ASK. "
      "A requested merge also needs `mergeReady` (checks and preview done) and `mergeRule` (the quoted rule that allows merges after passing checks). "
      "For 1–3 obvious links, mark each `obvious` and log the action with its undo. "
      "For more than 3 links or a non-obvious inference, supply an earlier user `quote`, `source` and `date` on every link. "
      "The map checks for missing fields. You judge whether the quote supports the action.", "",
      "| Node | Line | Source text |", "|---|---|---|"]
md += [f"| {n} | [{ln}](../skills/presumptive/SKILL.md#L{ln}) | `{s}` |" for n, ln, s in p.check]
(ROOT / "docs/n8n-map-check.md").write_text("\n".join(md) + "\n")
print("docs/n8n-map-check.md", len(p.check), "nodes checked")
