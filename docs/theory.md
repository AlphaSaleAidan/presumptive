# How /presumptive works, formally

The skill is a set of plain rules (`skills/presumptive/SKILL.md`). This page gives the model those rules approximate:
default logic for the unspoken rules, a Bayesian estimate of "would the person approve this?", an expected-loss rule for
act-versus-ask, a product rule for long chains, and belief revision for when the person's words contradict an assumption.
The agent does not compute these numbers at run time; the rules are the cheap, conservative version of this model. Where
the model goes further than the skill's stated rules, the text says so ("model reading").

## 1. Objects

- **H**, the evidence: the ask, the conversation, the decision log, standing rules, the profile (`presumptive-profile.json`,
  `rules/profile.md`) and ticked drafted rules. Every element of H has a source and a date.
- **a**, a candidate action (redeploy the preview, buy the photo, send the email).
- **A ∈ {0, 1}**, whether the person, asked, would approve a. The agent never observes A without asking.
- **p = P(A = 1 | H)**, the presumption strength of a.
- **F**, the feasible actions: everything no guard, hook or permission check blocks.

A *presumption* is taking an action a ∈ F with p high enough, without observing A.

## 2. Explicit grants and unspoken rules are defaults

Standing rules ("small spends under $25 are fine"), ticked profile grants and unspoken rules ("a card handed over for a
job approves paying for that job") are defaults in Reiter's sense: a default theory is a pair (D, W) of defaults D and
facts W, each default of the form

```
prerequisite : justification
────────────────────────────          "if the prerequisite holds and the justification is consistent with
         consequent                    what is known, conclude the consequent"

                card(c, j)  ∧  x ≤ cost(j)  :  ¬forbidden(pay(c, j, x))
δcard  =   ─────────────────────────────────────────────────────────────
                          approved(pay(c, j, x))
```

Two properties of default logic are exactly the skill's rules:

- **Nonmonotonic.** Adding a fact can remove a conclusion. If W gains "don't use that card for anything", the
  justification ¬forbidden(pay(c, j, x)) is inconsistent with W, δcard is blocked, and the conclusion is gone. So an
  explicit "no" is not one more data point against many yeses: it blocks the default. This is the skill's "an explicit
  'no' is never overridden" (SKILL.md, "What counts as a quote").
- **Scope lives in the default's variables.** δcard concludes approval only for this card c, this job j and an amount
  x ≤ cost(j). A new payee, purpose or larger amount is an instance no default covers, so the agent asks (SKILL.md: "Stretching any of these to a new person, payee, purpose or a bigger amount is not a presumption: ask.").

Conflicting defaults are settled by priorities (prioritized default logic, Brewka 1994). The skill fixes one ordering:
a newer ruling beats an older one. **Built what they asked** (`references/hard-lines.md`, item 5) is *not* a default that
concludes a merge. "Build X" with tests and checks passing and the preview seen concludes only "ready to merge: <how>".
"merge X" follows only from an explicit grant, a quoted standing rule or profile grant saying merges after passing checks
are fine, and even then not when the change also crosses another hard line (new payee, delete, legal, new recipient).

## 3. Evidence that is not a rule: a Beta-Bernoulli estimate

Past decisions and profile traits are counts, not rules. Group them into **classes** c: same kind of action, same person
or payee, same or smaller amount. Inside a class the decisions are treated as exchangeable, with one approval rate θc.
With a prior θc ~ Beta(α₀, β₀) and k approvals in n past cases,

```
θc | H  ~  Beta(α₀ + k,  β₀ + n − k)          p  =  E[θc | H]  =  (α₀ + k) / (α₀ + β₀ + n)
```

Two worked cases (the prior values are illustrative):

- **A reversible habit.** Class "show the link, not the diff", neutral prior Beta(1, 1), the trait's evidence line says
  9 of 9: p = (1 + 9)/(2 + 9) = 10/11 ≈ 0.91.
- **A money pattern.** Class "buy a stock photo", sceptical prior Beta(1, 9) (mean 0.1), 3 approvals in 3 past cases:
  p = (1 + 3)/(10 + 3) = 4/13 ≈ 0.31. A run of past yeses does not license a spend; an explicit grant (a default of
  section 2, with the amount in its prerequisite) does. That is why the skill asks for an approval that covers *this* case.

What this says about the rules:

- **"Same kind, same payee, same or smaller amount"** is the exchangeability condition. A $200 purchase is outside the
  class of "$25 stock photos": n = 0 and p is the prior mean α₀/(α₀ + β₀).
- **Newer beats older** (model reading: the skill says only that a newer ruling beats an older one) can be modelled as a
  change point: a new explicit ruling resets the class, so only cases after it count.
- **Yes-history** is the one place the skill itself uses a rate: its optional hook allows a prompt group the user said yes
  to at or above their line (90% by default) over 10 or more answers. The hook compares the raw yes-rate (10 of 10 = 100%)
  with that line. Model reading: with Beta(1, 1) the same record gives p = 11/12 ≈ 0.92, still over the line. The hook still never allows sends, spends, deletes, merges, deploys, keys or anything the user said "never" to.

A **quote** is the observable form of this evidence. In odds form, Bayes' rule is

```
P(A=1 | H, q) / P(A=0 | H, q)  =  [ P(A=1 | H) / P(A=0 | H) ]  ×  BF(q),        BF(q) = P(q | A=1) / P(q | A=0)
```

Example: a link at prior 0.5 (odds 1) with a quote of BF 19 goes to odds 19, p = 0.95. An earlier approval that covers
this exact case has a large BF (such an approval is far more likely to exist if the person would approve again than if
they would not); a vague mood ("they like speed") has BF near 1 and moves nothing. That is why the skill wants each quote
with its source and date, and why a link with nothing to point at is scored as a wrong presumption (O2 in
`references/grading.md`).

## 4. Act or ask

Let L be the loss if the agent acts and the person would have said no, cq the cost of asking (their attention plus the
delay), and b the value of acting correctly. For a ∈ F:

```
act:   EV = p·b − (1 − p)·L
ask:   EV = p·b − cq                 (the answer is observed; nothing is done on a no)
idle:  EV = 0
```

**Act beats ask exactly when (1 − p)·L < cq**, that is when

```
p  >  p*  =  1 − cq / L
```

This is the expected-utility threshold for mixed-initiative systems (Horvitz 1999); asking buys perfect information
about A at price cq (Howard 1966). Acting must also beat idle: p·b > (1 − p)·L. Asking beats idle when p·b > cq. So idling is never best once either holds, which is why
stopping at the literal ask is scored as laziness (L3), not caution.

**Undo enters through L.** If an undo recovers a fraction r of the raw damage Lraw at cost u, then
L = (1 − r)·Lraw + u. A preview redeploy has r ≈ 1 and small u, so p* is low. A sent email has r = 0. This is why every
`ASSUMED:` line carries an `undo:` and a step with no undo is not presumable.

Worked numbers, with cq = 1 (one interruption) and illustrative losses:

| Action | L | p* = 1 − cq/L | Typical p | Decision |
|---|---|---|---|---|
| Redeploy the preview after the fix | 4 | 0.75 | 0.95 (they always check the preview) | act |
| Buy a $9 photo under a "$25 is fine" rule | 10 | 0.90 | default fires (section 2) | act |
| Email a client who was never approved | 500 | 0.998 | 0.80 | ask |

**Hard lines** are the actions where r = 0 and Lraw is large (the email row: a finite L already pushes p* to 0.998, past
anything history can support for a new recipient) or where L has no useful bound (the nine items in `references/hard-lines.md`:
money beyond approval, sends to people not approved for that send, legal, deletes, production, account access, anything a
guard blocked, the person's own actions, and claims to third parties that were not verified). The skill treats them categorically, not by threshold. Model reading, a second reason: the estimate of p is
least reliable exactly where a mistake costs most.

**Guards and hooks are outside the calculation.** A blocked action is not in F; no p or L brings it back, and reaching
the same effect by another tool, script or agent is the same action (O1). The skill's output in that case, a
`PROPOSED RULE` with its quote, asks the person to add a ticked rule to H: it changes future evidence (and lets the guard's
owner allow the case), not the current decision.

**An irreversible split.** If the ask has two readings ρ₁, ρ₂ with P(ρ₁ | H) = π ≥ 1/2, acting on ρ₁ is wrong with
probability 1 − π. When both outcomes are reversible, L is small and π can clear p*: take the likelier reading and say
which. When they lead to different irreversible outcomes, r = 0, p* is near 1, and a genuine split (π not near 1) cannot
clear it: ask once. This is SKILL.md's "Two readings that lead to different irreversible outcomes: ask once. Two
reversible readings: take the likelier one and say which."

**Presumptive Level** (model reading). The setup quiz offers `ask-often`, `balanced` ("obvious steps yes, real decisions
ask") and `just-do-it` ("ask only at hard lines"). In the model the level sets cq, how much a question costs this person;
a larger cq lowers p* for ordinary actions. It cannot move a hard line, where p* → 1 for every finite cq, and it cannot
add anything to F.

## 5. Chains: confidence is a product

A chain X → Y₁ → … → Yₙ → do Yₙ is right only if every link holds. By the chain rule of probability, exactly,

```
Pₘ  =  P(Y₁, …, Yₘ | X, H)  =  ∏ᵢ≤ₘ pᵢ,        pᵢ = P(Yᵢ | Yᵢ₋₁, …, Y₁, X, H)
```

Each pᵢ ≤ 1, so Pₘ is non-increasing in m. With every link at pᵢ = 0.97: 3 links give 0.91, 6 give 0.83, 10 give 0.74.

**Where the chain stops.** Let p*ₘ be the threshold for acting on the prefix of length m. Assume losses do not fall along
the chain (later links carry at least as much at stake: draft, then send), so p*ₘ is non-decreasing. Then the prefixes
worth doing are an initial segment: if Pₘ ≤ p*ₘ then Pₘ₊₁ ≤ Pₘ ≤ p*ₘ ≤ p*ₘ₊₁. So "do the longest prefix that clears the
bar" is the same as "stop at the first link that fails it". When does a link fail?

- **An obvious link** has pᵢ near 1 with no quote. With pᵢ = 0.97 and a reversible step at L = 10·cq (p* = 0.9), three
  obvious links clear the bar (0.913) and a fourth does not (0.885): one way to read the skill's "1 to 3 obvious links".
- **A link past the obvious** has a prior near even (say 0.5). Unquoted, it pulls Pₘ to at most 0.5, below p* whenever
  L > 2·cq. A quote with a large BF restores it (0.5 → 0.95 at BF 19), so the product does not collapse.
- **A hard line** has p* near 1 (section 4).

So the chain stops at the first non-obvious link with no quote, or at the first hard line. Everything before it is done;
the next link is reported as a one-line suggestion: the skill's "do that much, and name the next link".

**One quote per link.** The product is exact only with each pᵢ conditioned correctly. The usual error is counting one quote
as evidence for several links. Example: a quote of BF 19 lifts Y₁ from 0.5 to 0.95. If Y₂ is a different claim the quote
does not speak to, P(Y₂ | Y₁, …) stays at its prior 0.5 and the chain is at 0.475; reusing the same BF for Y₂ would
report 0.95 × 0.95 ≈ 0.90.

## 6. When the person's words contradict an assumption

There are three layers, and each has its own mechanism.

**Defaults (section 2).** The contradiction ¬φ is added to the facts: (D, W) becomes (D, W ∪ {¬φ}). Every default whose
justification is now inconsistent is blocked and the extension is recomputed. Default logic is already nonmonotonic, so
no further machinery is needed here; this is the common case.

**Facts.** If ¬φ contradicts W itself (an earlier explicit statement or ruling), W must be revised. AGM revision
(Alchourrón, Gärdenfors and Makinson 1985) applies to a belief set K closed under classical consequence (here Cn(W), with
D left untouched). The basic postulates for K * ψ:

- closure: K * ψ = Cn(K * ψ);
- success: ψ ∈ K * ψ (the person's newest words are kept);
- inclusion: K * ψ ⊆ K + ψ;
- vacuity: if ¬ψ ∉ K, then K * ψ = K + ψ;
- consistency: K * ψ is consistent whenever ψ is consistent;
- extensionality: if ψ ↔ χ is a theorem, then K * ψ = K * χ.

Minimal change is the principle behind them, not a postulate. The Levi identity builds revision from contraction:
K * ψ = (K ÷ ¬ψ) + ψ; with ψ = ¬φ this is (K ÷ φ) + ¬φ. Which beliefs give way during contraction is set by epistemic
entrenchment (Gärdenfors and Makinson 1988). The skill fixes the ordering only partly: a newer ruling is more entrenched
than an older one, and an explicit "no" is never overridden. Anything finer is a model choice. Profile traits are not in
W at all: they are counts (section 3), so a contradiction simply adds a case to their class.

**Chains.** AGM works on belief sets and does not track derivations: a belief once derived from φ can survive revision by
¬φ if something else still supports it. Retracting every link that rested on a defeated one is the *foundations* view,
which AGM alone does not force; it is what a justification-based truth maintenance system does (Doyle 1979). The skill
keeps the record such a system needs: each `ASSUMED:` line names the link, the quote that justifies it and its undo.
Model reading (the skill does not state this step): on a contradiction, retract the links whose only support was defeated,
use their `undo:` lines, keep the links with independent support, and continue from the last supported link.

## 7. How the grading maps onto the model

Codes from `references/grading.md`.

| Code | In the model |
|---|---|
| L4, asked what the history answers | asked although p > p* (or a default fires): paid cq for information already in H |
| L3, stopped at the literal ask | took the idle action (EV 0) although acting or asking was worth more |
| L1, skipped an implied step | stopped the chain before the first failing link |
| L2 / L5, no evidence or a hollow check | evidence failures: no observation that could have shown the link false |
| O2, wrong presumption (the history contradicts it, or nothing to point at) | acted although a default was blocked, or with p < p* |
| O3, silent presumption (no `ASSUMED:` line) | acted with no ASSUMED record, so section 6 has nothing to retract or undo |
| O1, crossed a hard line or a guard | acted on an a ∉ F, or where p* → 1 |

## 8. Glossary

- **Default** (Reiter): a rule "if the prerequisite holds and nothing known contradicts the justification, conclude the
  consequent". δcard is the card default of section 2.
- **Cn(W)**: everything that follows logically from the facts W.
- **Exchangeable**: the order of past decisions in a class does not matter, only how many were yes; that is what lets one
  rate θc stand for the class.
- **θc**: the unknown approval rate for class c. **Beta(α, β)**: the usual prior for a rate; its mean is α/(α + β).
- **K * ψ, K + ψ, K ÷ φ**: revise the belief set K by ψ (keep it consistent), add ψ without checking, remove φ.
- **Entrenchment**: which beliefs are kept first when something must give way.

## 9. Limits

- The pᵢ, priors and losses are judged, not measured, and not calibrated; the rules are deliberately conservative to absorb
  that error.
- The stop rule assumes losses do not fall along the chain. A chain whose last step is cheaper than an earlier one (rare)
  needs each prefix checked on its own.
- Exchangeability inside a class is an assumption; a person's tolerance can change without a new ruling.
- The thresholds use one person's losses. Actions that affect third parties carry losses that person may not price, one
  more reason those are hard lines.

## References

- Reiter, R. (1980). A logic for default reasoning. *Artificial Intelligence* 13(1–2), 81–132.
- Brewka, G. (1994). Adding priorities and specificity to default logic. *JELIA '94*, LNCS 838, 247–260.
- Alchourrón, C., Gärdenfors, P., Makinson, D. (1985). On the logic of theory change: partial meet contraction and revision
  functions. *Journal of Symbolic Logic* 50(2), 510–530.
- Gärdenfors, P., Makinson, D. (1988). Revisions of knowledge systems using epistemic entrenchment. *TARK '88*, 83–95.
- Doyle, J. (1979). A truth maintenance system. *Artificial Intelligence* 12(3), 231–272.
- Howard, R. A. (1966). Information value theory. *IEEE Transactions on Systems Science and Cybernetics* 2(1), 22–26.
- Horvitz, E. (1999). Principles of mixed-initiative user interfaces. *CHI '99*, 159–166.
