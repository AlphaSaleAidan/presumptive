# /presumptive setup: the permission quiz

Run this the first time /presumptive is used (no `presumptive-profile.json` found) and whenever the user types
`/presumptive setup`. It takes about a minute and decides how far you may go without asking. The user's answers are their
own standing approvals; everything they did not grant still gets asked.

If you cannot ask the user (headless run, no AskUserQuestion tool), skip the quiz and treat every grant below as **not given**.

## 1. Pre-select from what already exists

Before asking, read what the user has already said, so each question opens with a suggested answer:
- `~/.claude/settings.json` and `.claude/settings.json`: `permissions.allow` / `ask` / `deny` lines (e.g. `Bash(gh pr merge:*)` in allow -> suggest "yes" for merges).
- `CLAUDE.md` files: rules such as "no prod deploy without approval" or "small spends under $25 are fine".
- `rules/profile.md` and ticked `rules/drafted-rules.md` lines, if the history scan was run.
- `rules/type.json` (written by `scripts/scan-history`): the user's 4-letter decision type and its `suggested` answers.
  Use them for any question the lines above leave open; an explicit settings line or CLAUDE.md rule wins over the type.
  The 16 types and their defaults are in `references/types.md`.

If `rules/type.json` is missing and the user agrees, run `scripts/scan-history` (repo root) first. While it reads, play the
loader so the wait is fun: `python3 <this skill>/scripts/loading.py --seconds 4`.

Put the suggested option first and add "(suggested: <one-line reason with its source>)" to its label. When nothing points
either way, suggest the safer option. The suggestion is only a starting point: the user's answer is what counts.

## 2. Ask (AskUserQuestion, up to 4 per call, so two calls)

| key | question | options (value) |
|---|---|---|
| `level` | How presumptive should Claude be? | Ask often (`ask-often`) / Balanced: obvious steps yes, real decisions ask (`balanced`) / Just do it, ask only at hard lines (`just-do-it`) |
| `merge_after_checks` | Merge your own requested change once its tests and checks pass, without asking? | Yes (`true`) / No, ask me (`false`) |
| `deploy_preview` | Deploy to a preview / staging link without asking? | Yes (`true`) / No (`false`) |
| `deploy_live` | Deploy to production (live) without asking? | No, ask me (`false`) / Yes (`true`) |
| `send_messages` | Send messages or email for you? | Never without asking (`never`) / To people I already wrote to about this (`known`) / Yes (`yes`) |
| `spend_limit_usd` | Spend money for a task you gave, up to: | $0, always ask (`0`) / $25 (`25`) / $100 (`100`) |
| `delete_files` | Delete files? | Never without asking (`never`) / Inside the project, when recoverable from git (`project`) / Yes (`yes`) |
| `yes_history` | Approve a kind of prompt for you once you have said yes to it often enough? | Off, keep asking (`off`) / On, at 90% yes over 10+ answers (`90`) / On, stricter: 95% (`95`) |

## 3. Save and show

Write the answers to `presumptive-profile.json` (project root if in a repo, else `~/.claude/`):

```json
{"level": "balanced", "merge_after_checks": true, "deploy_preview": true, "deploy_live": false,
 "send_messages": "known", "spend_limit_usd": 25, "delete_files": "project", "set": "2026-12-15"}
```

Then run `python3 <this skill>/scripts/profile_to_settings.py presumptive-profile.json` and show its output: the exact
`permissions` allow/ask lines that match the answers. **The user pastes them into their settings.json themselves.** Never edit
settings.json, hooks or permissions for them; never turn off a safety check, hook or the harness's own prompts.

Finish with the reveal: `python3 <this skill>/scripts/loading.py --seconds 2 --type rules/type.json --level <level>`
(apples ripen, then `Your decision type: <TYPE> <name>` with its one-line description and the level). With no
`rules/type.json`, say the type from `references/types.md` that the answers match. Then show the status line snippet below.

### Yes-history (only if the user picked On for `yes_history`)

With `off`, or no answer, do nothing: it stays OFF. With `90` or `95`:
1. `python3 <this skill>/scripts/yes_history.py enable --threshold <90|95>` writes the user-owned
   `~/.claude/presumptive/yes-history.json`. This quiz step, after the user's answer, is the only thing that ever runs it.
2. `python3 <this skill>/scripts/yes_history.py save` counts their past answers (counts only, no command text).
3. `python3 <this skill>/scripts/yes_history.py scan` and show the table: what would be approved and what still asks.
4. Show this hook for the user to paste into their own `~/.claude/settings.json` (never add it yourself):
   `"hooks": {"PermissionRequest": [{"matcher": "*", "hooks": [{"type": "command", "command": "python3 <this skill>/scripts/yes_history.py hook"}]}]}`
5. If their CLAUDE.md or profile has "never" / "don't" lines, offer to copy the words they name into the config's `never`
   list (each one makes matching calls always ask). Their `permissions.deny` rules are read as "never" on their own.

Switching it off again: `yes_history.py disable`. One group: `yes_history.py undo <log id or group>`.

## 4. Level and status line

- `/presumptive level <ask-often|balanced|just-do-it>`: run `python3 <this skill>/scripts/set_level.py <level>`. It updates
  the profile at once; the status line shows the new level on its next refresh.
- Status line: show this snippet for the user to paste into their settings.json (never add it yourself):
  `"statusLine": {"type": "command", "command": "python3 <this skill>/scripts/statusline.py"}`
  It prints `Presumptive Level: <level>` under the prompt.

## 5. How the profile is used

- A granted item counts as a standing approval, quoted as `"<key>: <value>" (presumptive-profile.json, <set date>)` in your
  `ASSUMED:` line. It stays inside its scope: `spend_limit_usd: 25` covers $9 for this task, not $40, and not a new payee.
- Anything not granted is still a hard line: do the work up to it, then ask once.
- A newer word from the user beats the profile; an explicit "no" in the conversation wins.
- A hook or the harness asking anyway is not a reason to work around it: answer the prompt or draft a PROPOSED RULE.
