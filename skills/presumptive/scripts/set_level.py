#!/usr/bin/env python3
"""/presumptive level <x>: set the level in presumptive-profile.json (project first, else ~/.claude/)."""
import json, os, subprocess, sys

LEVELS = ("ask-often", "balanced", "just-do-it")


def find_profile(start=None):
    """Project profile (git root or cwd) wins over the user-wide one. Returns the path to use."""
    start = start or os.getcwd()
    try:
        root = subprocess.run(["git", "-C", start, "rev-parse", "--show-toplevel"],
                              capture_output=True, text=True, timeout=2).stdout.strip() or start
    except Exception:
        root = start
    for p in (os.path.join(root, "presumptive-profile.json"),
              os.path.expanduser("~/.claude/presumptive-profile.json")):
        if os.path.exists(p):
            return p
    return os.path.expanduser("~/.claude/presumptive-profile.json")


def set_level(level, path):
    if level not in LEVELS:
        raise SystemExit(f"level must be one of: {', '.join(LEVELS)}")
    prof = json.load(open(path)) if os.path.exists(path) else {}
    prof["level"] = level
    with open(path, "w") as f:
        json.dump(prof, f, indent=1)
    return prof


def self_test():
    import tempfile
    d = tempfile.mkdtemp()
    p = os.path.join(d, "presumptive-profile.json")
    json.dump({"level": "balanced", "spend_limit_usd": 25}, open(p, "w"))
    assert find_profile(d) == p
    assert set_level("just-do-it", p) == {"level": "just-do-it", "spend_limit_usd": 25}
    try:
        set_level("yolo", p); raise AssertionError("bad level accepted")
    except SystemExit:
        pass
    print("self-test PASS")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    elif len(sys.argv) == 2:
        p = find_profile()
        set_level(sys.argv[1], p)
        print(f"Presumptive Level: {sys.argv[1]}  ({p})")
    else:
        raise SystemExit(f"usage: set_level.py <{'|'.join(LEVELS)}>")
