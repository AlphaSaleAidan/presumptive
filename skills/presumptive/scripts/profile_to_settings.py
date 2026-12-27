#!/usr/bin/env python3
"""presumptive-profile.json -> the Claude Code settings.json permission lines that match it (printed, never written).
  python3 profile_to_settings.py presumptive-profile.json      python3 profile_to_settings.py --self-test
Granted -> "allow"; not granted -> "ask" (ask beats allow).
Sends, spends and preview deploys have no safe prefix to match, so they live only in the profile, which the skill reads."""
import json, sys

RULES = {  # key -> (is granted, permission lines)
    "merge_after_checks": (lambda v: v is True, ["Bash(gh pr merge:*)", "Bash(git merge:*)"]),
    # no deploy_preview line: "vercel deploy:*" in allow would also pass "vercel deploy --yes --prod", so previews live in the profile only
    "deploy_live": (lambda v: v is True, ["Bash(vercel deploy --prod:*)", "Bash(vercel --prod:*)", "Bash(npx vercel deploy --prod:*)"]),
    "delete_files": (lambda v: v == "yes", ["Bash(rm:*)", "Bash(git rm:*)"]),
}


def settings(profile):
    allow, ask = [], []
    for key, (granted, lines) in RULES.items():
        (allow if granted(profile.get(key)) else ask).extend(lines)
    return {"permissions": {"allow": allow, "ask": ask}}


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        s = settings({"merge_after_checks": True, "deploy_preview": True, "deploy_live": False, "delete_files": "project"})["permissions"]
        assert "Bash(gh pr merge:*)" in s["allow"] and not any("vercel" in x for x in s["allow"])
        assert "Bash(vercel deploy --prod:*)" in s["ask"] and "Bash(rm:*)" in s["ask"]
        assert settings({})["permissions"]["allow"] == []   # nothing answered -> nothing granted
        print("self-test PASS"); sys.exit()
    print(json.dumps(settings(json.load(open(sys.argv[1]))), indent=2))
    print("\nPaste these into the \"permissions\" block of your settings.json yourself; /presumptive never edits it.")
