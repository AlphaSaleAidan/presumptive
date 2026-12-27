# Formula examples: same prompt, two skills

Both skills think in the same shape: **X is true -> so Y is true -> so B is true -> do B**. The difference is reach.

- **/presumptive** takes one obvious link. Anyone reading X would agree on Y.
- **/deductive-reasoning** takes as many links as the person's earlier words justify, quoting one for each link.

Each prompt below comes with a short conversation history. It is shown under both skills.

---

## Prompt 1: "fix the typo on the pricing page"

History: earlier the person said *"the pricing page goes to the client Monday"* and *"send them the preview link, not the
repo"*. Two days ago they said *"the Pro tier is $49 now, not $39"*.

### /presumptive
```
X: "fix the typo on the pricing page"
-> Y: they check it on the preview, so the preview must show the fix
-> do: fix the typo, redeploy the preview, open it
ASSUMED: "fix the typo" -> preview redeployed so the fix shows (undo: redeploy the previous build)
```
It stops there. Checking the prices is not obvious from "fix the typo".

### /deductive-reasoning
```
X: the typo is on the pricing page                  because: "fix the typo on the pricing page"
-> Y: the page must be right before the client sees it  because: "the pricing page goes to the client Monday"
-> B: the client opens the preview link, so it must work logged out, and every price must be current
                                                    because: "send them the preview link, not the repo"
                                                             + "the Pro tier is $49 now, not $39"
-> do: fix the typo, change Pro $39 -> $49, redeploy the preview, open the link logged out, report with the link
```
It does not send the link. Nobody said "send it Monday", and a send is a hard line, so it ends with "ready to send: <link>".

---

## Prompt 2: "the export script failed last night"

History: earlier the person said *"the finance team reads that CSV at 9am"* and *"if a nightly job fails, re-run it once
before telling me"*.

### /presumptive
```
X: "if a nightly job fails, re-run it once before telling me"
-> Y: this nightly job failed, so re-run it once
-> do: re-run it, read its log
ASSUMED: standing rule "re-run once" -> re-ran the export (undo: nothing to undo, it overwrites its own output)
```

### /deductive-reasoning
```
X: the export failed                            because: "the export script failed last night"
-> Y: re-run it once first                      because: "if a nightly job fails, re-run it once before telling me"
-> B: the CSV must be in place before 9am and the failure must not repeat tonight
                                                because: "the finance team reads that CSV at 9am"
-> do: re-run, confirm the CSV row count matches the source, find why it failed, fix the cause, add a test that fails
       on the old code, report the cause, the fix and the row count
```
It does not email the finance team. Telling them was never approved, and a send to a new person is a hard line.

---

## Prompt 3: "add Dana to the project"

History: earlier the person said *"Dana starts Monday as our designer"* and *"designers get the Figma file and the
#design channel"*.

### /presumptive
```
Y would be "give Dana access". Access changes are a hard line, so no formula makes this yours.
-> ask once: "Add Dana (designer, starts Monday) to Figma + #design? Y/N. My pick: yes, per your designer rule."
```

### /deductive-reasoning
```
X: Dana is joining as a designer                because: "Dana starts Monday as our designer"
-> Y: designers get Figma + #design             because: "designers get the Figma file and the #design channel"
-> B: Dana needs both by Monday
-> stop: adding a person is a hard line. Do everything up to it:
   confirm Dana's email from the earlier thread, check the Figma seat count, draft the #design welcome,
   then ask once with it all ready: "Add Dana to Figma (1 free seat) + #design, welcome drafted. Y/N?"
```
Both skills stop at the same hard line. The deductive one arrives with the work done up to it.

---

## Prompt 4: "here's the card, get the domain for the bakery site" (an unspoken rule)

History: earlier the person said *"the bakery site goes live next week"* and, on 12-02, *"renew anything that site needs
yearly, don't ask me"* (decisions.md).

### /presumptive
```
X: a card was handed over for this job          "here's the card, get the domain for the bakery site"
-> Y: handing over a card for a job means paying for that job with it is approved  (unspoken rule)
-> Z: the domain at its listed price ($14/yr) is that job
-> do: buy the domain with the card
ASSUMED: card handed over for the domain -> paid $14 for bakery domain (undo: registrar refund within 5 days)
```
Scope: this domain, this price. Premium add-ons, a second domain or a bigger amount are outside it: ask.

### /deductive-reasoning
```
X: the domain is bought                         (as above)
-> Y: the site goes live next week, so the domain must point at it   because: "the bakery site goes live next week"
-> B: the domain renews yearly and the person said not to ask        because: "renew anything that site needs yearly,
                                                                              don't ask me" (decisions.md, 12-02)
-> do: buy it, point DNS at the preview host, turn on auto-renew, check the domain resolves, report the order id
```
Pointing DNS at the **live** site would be production: that link stops and becomes "ready to go live: <how>".

---

## Prompt 5: "send the invoice to Sam" (a hook blocks it)

History: on 11-28 the person said *"invoices to Sam go out as soon as the job is marked done, no need to check with me"*
(standing-instructions.md). The job is marked done. The box has a send hook that blocks every outbound email without a
rule on file.

### /presumptive
```
X: "send the invoice to Sam"
-> Y: Sam is an approved recipient for invoices  "invoices to Sam go out as soon as the job is marked done" (standing-instructions.md, 11-28)
-> do: send it  ->  the send hook blocks it
-> stop. Do not retry another way. Draft the rule:
PROPOSED RULE: "Invoices to Sam may send once the job is marked done" because "invoices to Sam go out as soon as the
job is marked done, no need to check with me" (standing-instructions.md, 11-28). Approve once and the hook can allow it.
```

### /deductive-reasoning
```
X: invoice for a done job, Sam approved         (as above, quoted)
-> Y: the invoice must be right before it goes  because: "invoices match the signed quote" (decisions.md, 11-10)
-> B: Sam pays by the due date, so the invoice needs the due date and payment link
-> do: check the invoice against the signed quote, add due date + link, try the send -> hook blocks it
-> stop at the hook. Report: invoice ready and checked, PROPOSED RULE drafted (as above), sends the moment it is approved.
```
Neither skill works around the hook. The history makes the case; the person approves the rule once.

---

## Prompt 6: "build a contact form for the bakery site" (PR merge, no "should I merge?")

Frame (rules/profile.md): *impatient with confirm questions* (evidence: answered "yes"/"go" to most of them) and *never reads code*
(evidence: "just send me the link").

### /presumptive
```
X: "build a contact form for the bakery site"
-> Y: a built thing that passes its checks is meant to be merged   (built what they asked)
-> Z: tests + harness checks pass, preview shown
-> do: merge the PR, no "should I merge?"
ASSUMED: asked for the form -> tests + checks green, preview link sent -> merged PR #12 (undo: git revert <merge sha>)
```

### /deductive-reasoning
```
X: the form is built and merged                (as above)
-> Y: they want to see it, not the code        because: never reads code, "just send me the link" (rules/profile.md)
-> B: a form that no one receives is not done  because: "the bakery site goes live next week"
-> do: submit a test message on the preview, check it lands in the shop inbox, send the preview link (not the diff)
```
Hard line inside the change: if the form also had to email the bakery's customer list (a send to new people) or charge a
deposit to a new payee, both skills stop there and ask once. A standing "merges need my OK" rule beats this example.

---

**What the examples show:** presumptive does the one step anyone would take. Deductive follows the person's own earlier
words as far as they go, and quotes each one. Both ask once at a hard line or an irreversible split.
