#!/usr/bin/env python3
"""Claude Code statusLine command: prints 'Presumptive Level: <level>' from presumptive-profile.json."""
import json, os, sys
from set_level import find_profile

COLORS = {"ask-often": "38;2;94;122;58", "balanced": "38;2;201;154;62", "just-do-it": "38;2;184;56;42"}

if __name__ == "__main__":
    try:  # Claude Code passes session JSON on stdin; use its folder so the project profile wins
        cwd = json.load(sys.stdin).get("workspace", {}).get("current_dir")
    except Exception:
        cwd = None
    try:
        level = json.load(open(find_profile(cwd))).get("level", "not set")
    except Exception:
        level = "not set (run /presumptive setup)"
    print(f"\033[2mPresumptive Level:\033[0m \033[1;{COLORS.get(level, '37')}m{level}\033[0m")
