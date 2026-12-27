# Chain templates (each step: output -> done-check that reads real state)

Adapt the closest one. Steps marked **[ask first]** cross a hard line unless a standing rule covers them: do everything before
them, then ask once with the work ready. Steps marked **(only if asked)** are skipped when the ask doesn't call for them: report
"ready to ship" instead.

## 1. Message (email, text, post): "write and send X to Y"
1. Context -> what was last said to Y, open threads, their name/role spelled right | check: quote the last message's date + gist
2. Facts -> every claim, number and link in the message is true | check: each link opened in a browser (not just a 200), each
   number traced to its source
3. Draft -> the message | check: reads correctly to someone with no context; under the length Y expects
4. Check against the bar, loop -> a reviewer (or a second pass with fresh eyes) finds nothing to fix | check: reviewer note
5. Send **[ask first unless this send was approved]** -> sent | check: the sent copy fetched back from the sent folder / API,
   links still intact, attachment opens
6. Verify -> delivered, no bounce | check: delivery status or no bounce after a few minutes
7. Report -> what was sent, to whom, sent id, when | check: the report quotes the id

## 2. Code fix: "fix the bug"
1. Reproduce -> a failing test or a scripted repro | check: it fails on the current code, for the reported reason
2. Root cause -> the line(s) and why | check: every caller of the touched function listed
3. Fix -> smallest change | check: the repro now passes
4. Regressions -> the existing suite | check: suite output, all green
5. Review -> diff read once more (or by a reviewer) for edge cases and leftovers | check: no TODO / debug prints / dead code
6. Ship to where the bug was seen **(only if asked)** **[ask first if that is production]** -> deployed / merged | check: commit on the target branch
7. Verify on the real target -> the original symptom gone where it was reported | check: the repro run against the target
8. Report -> cause, fix, test, commit, undo line | check: the report names the commit and the undo

## 3. Page / UI: "make the landing page"
1. Brief -> who it is for, the one job of the page, real content and brand | check: the facts and assets exist (no placeholder copy)
2. Build -> the page | check: builds with no errors
3. Use it like a person -> click every control, phone and desktop width | check: no console errors, no dead buttons, no
   empty or test data (a real-use run)
4. Look -> screenshots at the sizes users see | check: you looked at them; layout holds at phone width
5. Grade, loop -> independent grade against a reference | check: the grader's score and its fix list cleared or capped
6. Publish to a preview -> a link the person can open | check: the link opens logged-out
7. Go live **(only if asked)** **[ask first]** -> production | check: the live URL serves the new version
8. Report -> link, shots, score, what's next | check: the report has the link and shot paths

## 4. Data / report: "get the numbers for Monday"
1. Source -> where each number comes from, the window | check: the query / file and its date range written down
2. Pull -> raw rows | check: row count, date range of the rows
3. Compute -> the numbers | check: one number recomputed by hand from raw rows matches
4. Sanity -> no impossible values, totals reconcile | check: totals vs the source's own total
5. Present -> the report | check: every number has its source next to it; estimates are labelled as estimates
6. Deliver to where it is read **[ask first if it is a new recipient]** | check: the file / message is there
7. Report -> what, where, caveats | check: caveats named

## 5. Recurring job: "set up the nightly sync"
1. Run once by hand -> the job does its work | check: its output / effect observed
2. Make it safe to repeat -> idempotent, locked against overlap, logs | check: two runs in a row give the same end state
3. Schedule -> cron / timer | check: the schedule line, and the next run time
4. Failure path -> it alerts or logs loudly on error | check: a forced failure shows up where someone will see it
5. Verify the first scheduled run -> it ran on its own | check: the log entry from the scheduled run, not the manual one
6. Report -> what runs when, where the log is, how to stop it | check: the report has the stop / undo command
