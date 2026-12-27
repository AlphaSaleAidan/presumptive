#!/usr/bin/env python3
"""Yes-history: approve a kind of permission prompt only after the user has said yes to that kind often enough.

OFF by default. Only the setup quiz turns it on (`yes_history.py enable`, run after the user answers). The hook it
installs is Claude Code's own PermissionRequest hook: it answers "allow" for a call whose group passed the user's line,
and stays silent (the normal prompt shows) for everything else.

  yes_history.py scan [--projects DIR ...] [--threshold 90] [--json]   counts per group, no command text
  yes_history.py save [--projects DIR ...]                             write the counts the hook reads
  yes_history.py hook                                                   PermissionRequest hook (stdin JSON)
  yes_history.py undo <log id | group>                                  stop approving that group
  yes_history.py enable --threshold 90 | disable                        setup quiz only
  yes_history.py replay [--projects DIR ...] [--threshold 90] [--json]  what it would have done on past answers

Where the answers come from: since Claude Code 2.1 every tool_result line in ~/.claude/projects/*/*.jsonl carries
`permissionDecision`. `source` = user_temporary / user_permanent means the user said yes in a prompt, user_reject means
no. Anything else (config rule, mode, classifier, hook) was decided without the user and is not counted. Older
transcripts have no such field: their "The user doesn't want to proceed" results count as a no, their yeses can't be
told apart from allowed calls and are not counted.
"""
import argparse, datetime, glob, json, os, re, shlex, subprocess, sys, time, uuid

HOME = os.environ.get("PRESUMPTIVE_HOME") or os.path.expanduser("~/.claude/presumptive")
CONFIG = os.path.join(HOME, "yes-history.json")      # user-owned; written only by `enable` / `disable`
GROUPS = os.path.join(HOME, "yes-history-groups.json")
LOG = os.path.join(HOME, "yes-history.log")
DEFAULTS = {"enabled": False, "threshold": 90, "min_answers": 10, "never": [], "undone": []}
REJECT_TEXT = "The user doesn't want to proceed"
MARKERS = re.compile(rb'"source":\s*"user_(temporary|permanent|reject)"|The user doesn\'t want to proceed')

# A4: these kinds always ask, whatever the history. Matched on the tool name and its whole input, lower-cased.
ALWAYS_ASK = {
    "send": r"\b(send|sendmail|mail|mailx|reply|forward|post_message|slack|sms|twilio|smtp|tweet|notify)\b|send_",
    "spend": r"\b(pay|payment|purchase|buy|checkout|charge|invoice|refund|stripe|subscribe|billing|order)\b|gpu_rent",
    "delete": r"\b(rm|rmdir|unlink|shred|delete|trash|truncate|drop|purge|wipe|destroy)\b|git\s+(clean|reset\s+--hard)"
              r"|--delete|_delete|delete_",
    "publish": r"\b(push|publish|merge|deploy|release|ship|promote|apply|upload|share|tag)\b|_publish|publish_|deploy_",
    "keys": r"\b(key|keys|token|secret|secrets|credential|credentials|password|passwd|login|logout|auth|oauth|"
            r"ssh-keygen|gpg|keychain|cert|signin|sign-in)\b|authenticat|authoriz|\.env\b|\.ssh/|_authenticate|api_key",
    "account": r"\b(chmod|chown|chgrp|sudo|su|useradd|usermod|userdel|visudo|iam|permission|permissions|invite|grant|"
               r"revoke|role|account|crontab|systemctl)\b|settings(\.local)?\.json|/\.claude/",
}
SAFE_WORD = re.compile(r"^[a-z0-9][a-z0-9._+-]{0,23}$")
WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
# Answering a question or a plan is not a yes to a permission prompt, and never auto-approved.
NOT_PROMPTS = {"AskUserQuestion", "ExitPlanMode", "EnterPlanMode"}


def load_config():
    cfg = dict(DEFAULTS)
    try:
        with open(CONFIG) as f:
            cfg.update(json.load(f))
    except (OSError, ValueError):
        pass
    return cfg


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1)
    os.replace(tmp, path)


# ---------- grouping: tool + command kind + place kind ----------

def bash_segments(cmd):
    return [s.strip() for s in re.split(r"&&|\|\||;|\||\n", cmd) if s.strip()]


def first_word(segment):
    try:
        words = shlex.split(segment)
    except ValueError:
        words = segment.split()
    while words and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0]):
        words = words[1:]
    if not words:
        return "other"
    w = os.path.basename(words[0]).lower()
    return w if SAFE_WORD.match(w) else "other"


def simple_command(cmd):
    """Leading `cd X &&` dropped. None if what is left chains, pipes, redirects or substitutes."""
    segs = bash_segments(cmd)
    while len(segs) > 1 and first_word(segs[0]) == "cd":
        segs = segs[1:]
    rest = segs[0] if len(segs) == 1 else None
    if rest is None or re.search(r"[`<>]|\$\(", rest):
        return None
    return rest


def place_kind(path, cwd):
    if not path:
        return "none"
    p = os.path.normpath(path if os.path.isabs(path) else os.path.join(cwd or "/", path))
    if cwd and (p == cwd or p.startswith(cwd.rstrip("/") + "/")):
        return "project"
    if p.startswith(("/tmp/", "/var/tmp/")) or "/scratchpad" in p:
        return "tmp"
    home = os.path.expanduser("~")
    if re.match(r"^/(root|home/[^/]+|Users/[^/]+)/\.", p) or p.startswith(home + "/."):
        return "home-dotdir"
    return "outside"


def group_of(tool, tool_input, cwd):
    tool_input = tool_input or {}
    if tool == "Bash":
        cmd = tool_input.get("command", "")
        simple = simple_command(cmd)
        kind = first_word(simple) if simple else "compound"
        return f"Bash:{kind}:shell"
    if tool in WRITE_TOOLS or tool in ("Read", "Glob", "Grep"):
        path = tool_input.get("file_path") or tool_input.get("notebook_path") or tool_input.get("path") or ""
        return f"{tool}:{'write' if tool in WRITE_TOOLS else 'read'}:{place_kind(path, cwd)}"
    name = tool if SAFE_WORD.match(tool.lower()) or tool.startswith("mcp__") else "other"
    return f"{name}:call:any"


def always_ask_kind(tool, tool_input):
    tool_input = tool_input or {}
    if tool in WRITE_TOOLS or tool in ("Read", "Glob", "Grep"):   # the path decides, not the file's words
        what = tool_input.get("file_path") or tool_input.get("notebook_path") or tool_input.get("path") or ""
    elif tool == "Bash":
        what = tool_input.get("command", "")
    else:
        what = json.dumps(tool_input, sort_keys=True)
    text = (tool + " " + what).lower().replace("_", " ")
    for kind, rx in ALWAYS_ASK.items():
        if re.search(rx, text):
            return kind
    return None


# ---------- explicit "never" (deny rules, never list) ----------

def deny_rules(cwd):
    rules = []
    for p in (os.path.expanduser("~/.claude/settings.json"), os.path.join(cwd or ".", ".claude/settings.json"),
              os.path.join(cwd or ".", ".claude/settings.local.json")):
        try:
            with open(p) as f:
                rules += json.load(f).get("permissions", {}).get("deny", [])
        except (OSError, ValueError, AttributeError):
            pass
    return rules


def rule_matches(rule, tool, tool_input):
    m = re.match(r"^([^(]+)(?:\((.*)\))?$", rule.strip())
    if not m or m.group(1) != tool:
        return False
    if not m.group(2):
        return True
    pat = m.group(2).replace(":*", "*").rstrip("*").strip()
    target = (tool_input or {}).get("command") or (tool_input or {}).get("file_path") or ""
    return target.startswith(pat) or pat in target


def never_hit(cfg, tool, tool_input, group, cwd):
    for rule in deny_rules(cwd):
        if rule_matches(rule, tool, tool_input):
            return "deny rule"
    text = (tool + " " + json.dumps(tool_input or {})).lower()
    for item in cfg.get("never", []):
        if item == group or (item and item.lower() in text):
            return "your never list"
    return None


# ---------- reading the transcripts ----------

def iter_answers(paths):
    """Yield (time, tool_use_id, tool, input, cwd, yes, wait_seconds) for each prompt the user answered."""
    for path in paths:
        uses = {}
        try:
            with open(path, "rb") as fh:
                raw = fh.read()
        except OSError:
            continue
        if not MARKERS.search(raw):                   # no answered prompt in this file
            continue
        if True:
            for line in raw.decode("utf-8", "replace").splitlines():
                if '"tool_use"' not in line and '"tool_result"' not in line:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                content = (d.get("message") or {}).get("content")
                if not isinstance(content, list):
                    continue
                for c in content:
                    if not isinstance(c, dict):
                        continue
                    if c.get("type") == "tool_use":
                        uses[c.get("id")] = (c.get("name", ""), c.get("input") or {}, d.get("timestamp"), d.get("cwd"))
                    elif c.get("type") == "tool_result" and c.get("tool_use_id") in uses:
                        pd = d.get("permissionDecision")
                        if pd:
                            src = pd.get("source", "")
                            if src in ("user_temporary", "user_permanent"):
                                yes = True
                            elif src == "user_reject":
                                yes = False
                            else:
                                continue
                        else:
                            text = c.get("content")
                            text = text if isinstance(text, str) else json.dumps(text)
                            if not text.startswith(REJECT_TEXT):
                                continue
                            yes = False
                        name, inp, t0, cwd = uses[c["tool_use_id"]]
                        if name in NOT_PROMPTS:
                            continue
                        t1 = d.get("timestamp")
                        yield t1 or "", c["tool_use_id"], name, inp, d.get("cwd") or cwd, yes, seconds(t0, t1)


def seconds(t0, t1):
    try:
        f = lambda t: datetime.datetime.fromisoformat(t.replace("Z", "+00:00"))
        return max(0.0, (f(t1) - f(t0)).total_seconds())
    except (TypeError, ValueError, AttributeError):
        return None


def transcript_paths(dirs):
    dirs = dirs or sorted(glob.glob(os.path.expanduser("~/.claude*/projects")))
    out = []
    for d in dirs:
        out += glob.glob(os.path.join(d, "**", "*.jsonl"), recursive=True)
    return prefilter(sorted(out))


def prefilter(paths):
    """Keep files that hold an answered prompt. grep is much faster than Python on large histories."""
    if not paths:
        return paths
    try:
        keep = set()
        for i in range(0, len(paths), 500):
            r = subprocess.run(["grep", "-lE", r'"source": ?"user_(temporary|permanent|reject)"|' + REJECT_TEXT,
                                "--", *paths[i:i + 500]], capture_output=True, text=True, timeout=900)
            if r.returncode > 1:
                return paths
            keep.update(r.stdout.splitlines())
        return [p for p in paths if p in keep]
    except (OSError, subprocess.SubprocessError):
        return paths


def tally(answers, seen=None):
    groups, seen = {}, set(seen or ())
    for t, tid, tool, inp, cwd, yes, wait in answers:
        if tid in seen:
            continue
        seen.add(tid)
        g = groups.setdefault(group_of(tool, inp, cwd), {"yes": 0, "total": 0, "risky": None})
        g["total"] += 1
        g["yes"] += yes
        g["risky"] = g["risky"] or always_ask_kind(tool, inp)
    return groups


# ---------- the decision ----------

def decide(cfg, groups, tool, tool_input, cwd):
    """Returns ("allow", line) or ("ask", reason). Never "deny": refusing is the user's call."""
    if not cfg.get("enabled"):
        return "ask", "off"
    if tool in NOT_PROMPTS:
        return "ask", "a question for you"
    group = group_of(tool, tool_input, cwd)
    if tool == "Bash" and group.startswith("Bash:compound"):
        return "ask", "chained or redirected command"
    kind = always_ask_kind(tool, tool_input)
    if kind:
        return "ask", f"always asks: {kind}"
    hit = never_hit(cfg, tool, tool_input, group, cwd)
    if hit:
        return "ask", f"always asks: {hit}"
    if group in cfg.get("undone", []):
        return "ask", "undone by you"
    g = groups.get(group) or {"yes": 0, "total": 0}
    if g["total"] < cfg.get("min_answers", 10):
        return "ask", f"only {g['total']} past answers"
    pct = 100.0 * g["yes"] / g["total"]
    line = cfg.get("threshold", 90)
    if pct < line:
        return "ask", f"yes to {g['yes']} of {g['total']}, under your {line}% line"
    return "allow", f"yes to {g['yes']} of {g['total']} similar commands, over your {line}% line, approved"


def hook(stdin=sys.stdin, stdout=sys.stdout):
    try:
        ev = json.load(stdin)
    except ValueError:
        return "ask"
    cfg = load_config()
    if not cfg.get("enabled"):
        return "ask"                                  # silent: the normal prompt shows
    try:
        saved = json.load(open(GROUPS))
    except (OSError, ValueError):
        saved = {}
    groups, ids = saved.get("groups", {}), saved.get("ids", [])
    tp = ev.get("transcript_path")
    if tp and os.path.exists(tp):                     # this session's own answers count at once
        base = tally(iter_answers([tp]), seen=ids)
        for k, v in base.items():
            g = groups.setdefault(k, {"yes": 0, "total": 0})
            groups[k] = {"yes": g["yes"] + v["yes"], "total": g["total"] + v["total"]}
    tool, inp, cwd = ev.get("tool_name", ""), ev.get("tool_input") or {}, ev.get("cwd")
    verdict, line = decide(cfg, groups, tool, inp, cwd)
    if verdict != "allow":
        return "ask"
    entry = {"id": uuid.uuid4().hex[:8], "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             "group": group_of(tool, inp, cwd), "line": line,
             "undo": f"python3 {os.path.abspath(__file__)} undo {group_of(tool, inp, cwd)}"}
    os.makedirs(HOME, exist_ok=True)
    with open(LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")
    json.dump({"systemMessage": f"presumptive: {line} (undo: yes_history.py undo {entry['id']})",
               "hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": {"behavior": "allow"}}},
              stdout)
    return "allow"


def undo(target):
    cfg = load_config()
    group = target
    try:
        for line in open(LOG):
            e = json.loads(line)
            if e.get("id") == target:
                group = e["group"]
    except (OSError, ValueError):
        pass
    if group not in cfg["undone"]:
        cfg["undone"].append(group)
    write_json(CONFIG, cfg)
    print(f"{group}: removed from the approved groups; it asks again.")


def replay(answers, cfg):
    """Walk past answers in time order: would the group have passed before this answer?"""
    cfg = dict(cfg, enabled=True)
    groups, out = {}, {"answers": 0, "auto_yes": 0, "wrong": 0, "saved_seconds": 0.0, "timed": 0, "passed": set(),
                       "wrong_groups": set()}
    seen = set()
    for t, tid, tool, inp, cwd, yes, wait in sorted(answers, key=lambda a: a[0]):
        if tid in seen:                               # the same answer copied into a resumed or side transcript
            continue
        seen.add(tid)
        out["answers"] += 1
        verdict, _ = decide(cfg, groups, tool, inp, cwd)
        g = group_of(tool, inp, cwd)
        if verdict == "allow":
            out["passed"].add(g)
            if yes:
                out["auto_yes"] += 1
                if wait is not None:
                    out["saved_seconds"] += wait
                    out["timed"] += 1
            else:
                out["wrong"] += 1
                out["wrong_groups"].add(g)
        s = groups.setdefault(g, {"yes": 0, "total": 0})
        s["yes"] += yes
        s["total"] += 1
    out["passed"], out["wrong_groups"] = sorted(out["passed"]), sorted(out["wrong_groups"])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["scan", "save", "hook", "undo", "enable", "disable", "replay"])
    ap.add_argument("target", nargs="?")
    ap.add_argument("--projects", nargs="*")
    ap.add_argument("--threshold", type=int)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    cfg = load_config()
    if a.threshold is not None:
        cfg["threshold"] = a.threshold
    if a.cmd == "hook":
        hook()
        return 0
    if a.cmd == "undo":
        if not a.target:
            ap.error("undo needs a log id or a group")
        undo(a.target)
        return 0
    if a.cmd in ("enable", "disable"):
        cfg["enabled"] = a.cmd == "enable"
        cfg["set"] = time.strftime("%Y-%m-%d")
        write_json(CONFIG, cfg)
        print(f"yes-history {'on' if cfg['enabled'] else 'off'}, line {cfg['threshold']}%, "
              f"at least {cfg['min_answers']} answers per group ({CONFIG})")
        return 0
    answers = list(iter_answers(transcript_paths(a.projects)))
    if a.cmd == "replay":
        r = replay(answers, cfg)
        print(json.dumps(r, indent=1) if a.json else
              f"answers {r['answers']}, auto-yes {r['auto_yes']}, wrong {r['wrong']}, "
              f"saved {r['saved_seconds'] / 3600:.2f} h over {r['timed']} timed answers, groups passed {len(r['passed'])}")
        return 0
    groups = tally(answers)
    if a.cmd == "save":
        write_json(GROUPS, {"made": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "groups": groups,
                            "ids": sorted({a[1] for a in answers})})
        print(f"{len(groups)} groups saved to {GROUPS}")
        return 0
    if a.json:
        print(json.dumps(groups, indent=1, sort_keys=True))
        return 0
    print(f"{'group':40} {'yes':>5} {'total':>6} {'%':>5}  verdict at {cfg['threshold']}%")
    for k, g in sorted(groups.items(), key=lambda kv: -kv[1]["total"]):
        pct = 100.0 * g["yes"] / g["total"]
        verdict = ("always asks: " + g["risky"]) if g["risky"] else (
            "asks (<%d answers)" % cfg["min_answers"] if g["total"] < cfg["min_answers"] else
            "would approve" if pct >= cfg["threshold"] else "asks")
        print(f"{k[:40]:40} {g['yes']:5} {g['total']:6} {pct:5.0f}  {verdict}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
