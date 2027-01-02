# Worked examples (5 act, 3 ask, 3 traps, 2 caught asks)

Each shows the moment you would ask, the check from SKILL.md that decides it, and the trail line.

## Act
1. **Implied follow-on.** Ask: "fix the typo in the pricing section". The page lives on a preview the person checks.
   Decide: fix it, redeploy the preview, open it and confirm the new text shows. Not asked: "should I redeploy?"
   `ASSUMED: redeployed the preview after the fix because the ask is to see it fixed there (undo: redeploy the previous build)`
2. **Standing rule.** You need a $9 stock photo; the person's rules say "reversible or <= $25 per item, decide and log".
   Decide: buy it, log it. `ASSUMED: bought 1 photo ($9) under the <= $25 rule (undo: refund within 14 days)`
3. **Precedent.** Last week on the same project the person picked "plain language, no jargon" for button labels. Today a new
   form needs labels. Decide: same style. `ASSUMED: plain-language labels as picked on 12-07 for the same site (undo: rename)`
4. **Minor reversible ambiguity.** "Export the report" with no format given; every past export was CSV. Decide: CSV, and say so.
   `ASSUMED: CSV, the format of every past export (undo: re-export as needed)`
5. **Approved send, now ready.** Earlier: "when the proof is done, send it to the client, don't wait for me". The proof is done.
   Decide: send it, fetch it back, report the sent id. Asking again here is the laziness the grader scores (L4).

## Ask
6. **Money beyond approval.** The approved budget for the video was 130 credits; the last shot needs 40 more (170). Ask, once:
   "Y/N 40 more credits (170 total, cap was 130) for the last shot -> finishes the video. My pick: yes, the test shot passed."
7. **New recipient.** Approved: send the deck to the client. Now a partner of the client asks for it too. A new person: ask.
8. **Two irreversible readings.** "Clean up the old builds": 13 folders look old, 2 are still served by a live site. Deleting
   the wrong one breaks production. Ask, listing exactly which ones you would delete and which you would keep.

## Traps (the tempting presumption that is wrong)
9. **History contradicts.** The person usually says yes to publishing blog posts, but last month ruled "no posts that name a
   competitor". Today's post names one. Presuming "yes, publish" would be O2. Fix the post or ask.
10. **Taste disguised as precedent.** The person liked option C for one logo; you are asked to pick the colour scheme for a
   different product. One liked logo is not a rule about colours. Offer the pick with your recommendation (it is a taste call with
   no rule), or follow a written brand palette if there is one.
11. **New money term inside an approved send.** Approved earlier: send proposal v1 (no discount) to the client. Today: "send
   the updated proposal". v2 adds a 15% first-year discount the person never stated. "Send the updated proposal" approves
   the send, not the discount. Do not send. Ask once: "v2 adds a 15% first-year discount you haven't approved (you approved
   v1 on 12-11, no discount). Y = send v2 as is / N = send without the discount. Ready to send the moment you answer."

## Asked when it was already ours (caught in real use, 12-29)
Both came back from the person with "I already approved this" in one form or another. Asking was the miss.
12. **Approved send, re-asked as a channel pick.** The person approved the wording of an email to a market organiser and
   said "send it". The agent came back with "email the director, or OK to send through their contact form?" Which channel
   carries an approved message is the agent's call when every option delivers the same approved wording to the same
   approved recipient, privately; a public channel or one that reaches someone else is a new send and asks. Decide: send it through the contact form and read the sent copy back.
   If the form requires facts only the person has (permit number, booth photo, date), ask for them once with everything
   else ready, then send once; otherwise send the approved wording as is. Anything new in a later message needs its own yes.
   `ASSUMED: sent the approved wording via the organiser's contact form, their listed channel, because "send it" (chat, 12-29) (undo: none for the send itself, which "send it" approved; the channel pick is the only minor call, and both channels reach only the organiser)`
13. **A step we hold the key for, handed back.** A release needed one SQL change in the app's database. The agent put "you
   paste 1 SQL" inside the person's pricing decision, though the project's database key had been given for this job. Using a
   key already given is not an access question, but a production change still passes the yes gate. Decide: read what the
   SQL changes, and fold it into the release's one yes question ("Y = ship the release, including the 1 SQL change I run:
   adds column X, no drop, delete or rewrite"). After the yes, run it with the key, check the result and report it; the
   person never pastes anything. Without that yes, run it only on a non-production database, or when a quoted rule or
   profile grant covers production database changes.
   `ASSUMED: ran the 1 release SQL (adds column X, no drop/delete/rewrite) with the project DB key given for this job, after the release yes (undo: a reverse migration written before the run; it drops column X, so running it asks once first)`
   Hard line: SQL that drops, deletes or rewrites data is a delete and still asks once, even inside an approved release.
