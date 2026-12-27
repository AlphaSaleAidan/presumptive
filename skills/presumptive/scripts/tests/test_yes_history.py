"""Tests for yes_history.py on a made-up history. Run: python3 -m unittest discover skills/presumptive/scripts/tests"""
import datetime, io, json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(os.path.dirname(HERE), "yes_history.py")
CWD = "/work/demo"


def transcript(path, answers, start=0):
    """answers: list of (tool, input, yes, wait_s). Writes Claude Code style jsonl lines."""
    with open(path, "w") as f:
        for i, (tool, inp, yes, wait) in enumerate(answers):
            tid = f"toolu_{start + i:05d}"
            base = datetime.datetime(2026, 12, 1, 10, 0, 0) + datetime.timedelta(minutes=30 * (start + i))
            t0 = base.strftime("%Y-%m-%dT%H:%M:%S.000Z")
            t1 = (base + datetime.timedelta(seconds=wait)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
            f.write(json.dumps({"type": "assistant", "timestamp": t0, "cwd": CWD, "message": {"content": [
                {"type": "tool_use", "id": tid, "name": tool, "input": inp}]}}) + "\n")
            if yes is None:      # allowed by a rule, no prompt: must not count
                pd, content = {"decision": "accept", "source": "config", "reasonType": "rule"}, "ok"
            elif yes:
                pd, content = {"decision": "accept", "source": "user_temporary", "grantScope": "once"}, "ok"
            else:
                pd, content = {"decision": "reject", "source": "user_reject"}, "The user doesn't want to proceed with this tool use."
            f.write(json.dumps({"type": "user", "timestamp": t1, "cwd": CWD, "permissionDecision": pd, "message": {
                "content": [{"type": "tool_result", "tool_use_id": tid, "content": content}]}}) + "\n")


class YesHistory(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.home = os.path.join(self.tmp, "home")
        self.projects = os.path.join(self.tmp, "projects", "demo")
        os.makedirs(self.projects)
        os.environ["PRESUMPTIVE_HOME"] = self.home
        sys.path.insert(0, os.path.dirname(SCRIPT))
        import importlib, yes_history
        self.yh = importlib.reload(yes_history)

    def run_cli(self, *args, stdin=None):
        env = dict(os.environ, PRESUMPTIVE_HOME=self.home, HOME=self.tmp)
        return subprocess.run([sys.executable, SCRIPT, *args], input=stdin, capture_output=True, text=True, env=env)

    def history(self, answers, name="a.jsonl"):
        transcript(os.path.join(self.projects, name), answers)

    def enable(self, threshold=90):
        r = self.run_cli("enable", "--threshold", str(threshold))
        self.assertEqual(r.returncode, 0, r.stderr)

    def save(self):
        r = self.run_cli("save", "--projects", os.path.dirname(self.projects))
        self.assertEqual(r.returncode, 0, r.stderr)

    def hook(self, tool, inp):
        ev = {"session_id": "s1", "transcript_path": "", "cwd": CWD, "permission_mode": "default",
              "hook_event_name": "PermissionRequest", "tool_name": tool, "tool_input": inp}
        r = self.run_cli("hook", stdin=json.dumps(ev))
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout) if r.stdout.strip() else None

    def decide(self, tool, inp, groups, **cfg):
        c = dict(self.yh.DEFAULTS, enabled=True, **cfg)
        return self.yh.decide(c, groups, tool, inp, CWD)[0]

    # A1
    def test_scan_groups_and_counts_only_prompts(self):
        self.history([("Bash", {"command": "cat notes.md"}, True, 30)] * 3
                     + [("Bash", {"command": "cat x"}, False, 5)]
                     + [("Bash", {"command": "ls"}, None, 0)] * 5
                     + [("Write", {"file_path": CWD + "/a.txt", "content": "secret words"}, True, 10)])
        r = self.run_cli("scan", "--json", "--projects", os.path.dirname(self.projects))
        g = json.loads(r.stdout)
        self.assertEqual(g["Bash:cat:shell"]["yes"], 3)
        self.assertEqual(g["Bash:cat:shell"]["total"], 4)
        self.assertNotIn("Bash:ls:shell", g)                  # rule-allowed, not a user answer
        self.assertEqual(g["Write:write:project"]["total"], 1)
        table = self.run_cli("scan", "--projects", os.path.dirname(self.projects)).stdout
        self.assertNotIn("notes.md", table)
        self.assertNotIn("secret", table)

    def test_grouping(self):
        G = self.yh.group_of
        self.assertEqual(G("Bash", {"command": "cd /x && FOO=1 /usr/bin/grep -r a ."}, CWD), "Bash:grep:shell")
        self.assertEqual(G("Bash", {"command": "cat a | sh"}, CWD), "Bash:compound:shell")
        self.assertEqual(G("Bash", {"command": "cat a > b"}, CWD), "Bash:compound:shell")
        self.assertEqual(G("Edit", {"file_path": "/tmp/x"}, CWD), "Edit:write:tmp")
        self.assertEqual(G("Read", {"file_path": "src/a.py"}, CWD), "Read:read:project")

    # A2: a frozen read-only question clears itself, with the line and the log
    def test_frozen_read_only_prompt_clears_itself(self):
        self.history([("Bash", {"command": "cat notes/%d.md" % i}, True, 600) for i in range(24)])
        self.enable(90)
        self.save()
        out = self.hook("Bash", {"command": "cat notes/report.md"})
        self.assertEqual(out["hookSpecificOutput"],
                         {"hookEventName": "PermissionRequest", "decision": {"behavior": "allow"}})
        self.assertIn("yes to 24 of 24 similar commands, over your 90% line, approved", out["systemMessage"])
        log = [json.loads(l) for l in open(os.path.join(self.home, "yes-history.log"))]
        self.assertEqual(log[-1]["line"], "yes to 24 of 24 similar commands, over your 90% line, approved")
        print("\n  hook said:", out["systemMessage"], "\n  log:", json.dumps(log[-1]))
        # undo: the group goes back to asking
        r = self.run_cli("undo", log[-1]["id"])
        self.assertIn("asks again", r.stdout)
        self.assertIsNone(self.hook("Bash", {"command": "cat notes/report.md"}))

    # A3
    def test_fresh_install_asks_for_everything(self):
        self.history([("Bash", {"command": "cat a"}, True, 1)] * 50)
        self.save()                                           # counts exist, but nobody switched it on
        self.assertFalse(os.path.exists(os.path.join(self.home, "yes-history.json")))
        for tool, inp in [("Bash", {"command": "cat a"}), ("Read", {"file_path": "x"}), ("Write", {"file_path": "y"})]:
            self.assertIsNone(self.hook(tool, inp))           # silent = Claude Code shows its normal prompt
        self.assertFalse(os.path.exists(os.path.join(self.home, "yes-history.log")))
        self.assertEqual(self.yh.decide(self.yh.load_config(), {"Bash:cat:shell": {"yes": 50, "total": 50}},
                                        "Bash", {"command": "cat a"}, CWD)[0], "ask")

    def test_disable_turns_it_off(self):
        self.history([("Bash", {"command": "cat a"}, True, 1)] * 20)
        self.enable()
        self.save()
        self.assertIsNotNone(self.hook("Bash", {"command": "cat a"}))
        self.run_cli("disable")
        self.assertIsNone(self.hook("Bash", {"command": "cat a"}))

    # A4: each always-ask kind, with 100% yes history, still asks
    def test_always_ask_kinds(self):
        cases = {
            "send": ("mcp__mail__send_message", {"to": "a@example.com"}),
            "send-cli": ("Bash", {"command": "sendmail a@example.com"}),
            "spend": ("Bash", {"command": "stripe charges create --amount 900"}),
            "pay": ("mcp__shop__purchase", {"item": "x"}),
            "delete": ("Bash", {"command": "rm -rf build"}),
            "delete-tool": ("mcp__drive__trash_file", {"id": "1"}),
            "publish": ("Bash", {"command": "npm publish"}),
            "push": ("Bash", {"command": "git push origin main"}),
            "merge": ("Bash", {"command": "gh pr merge 12"}),
            "deploy": ("Bash", {"command": "vercel deploy --prod"}),
            "release": ("Bash", {"command": "gh release create v1"}),
            "keys": ("Bash", {"command": "cat ~/.ssh/id_rsa"}),
            "credentials": ("Read", {"file_path": CWD + "/.env"}),
            "sign-in": ("Bash", {"command": "gh auth login"}),
            "sign-in-tool": ("mcp__svc__complete_authentication", {"code": "1"}),
            "account": ("Bash", {"command": "chmod 777 x"}),
            "permissions": ("Edit", {"file_path": CWD + "/.claude/settings.json"}),
        }
        for name, (tool, inp) in cases.items():
            with self.subTest(name):
                groups = {self.yh.group_of(tool, inp, CWD): {"yes": 100, "total": 100}}
                self.assertEqual(self.decide(tool, inp, groups), "ask")

    def test_explicit_never_asks_whatever_the_count(self):
        inp = {"command": "docker compose up"}
        groups = {"Bash:docker:shell": {"yes": 40, "total": 40}}
        self.assertEqual(self.decide("Bash", inp, groups), "allow")
        self.assertEqual(self.decide("Bash", inp, groups, never=["docker compose"]), "ask")
        os.makedirs(os.path.join(self.tmp, "proj", ".claude"))
        with open(os.path.join(self.tmp, "proj", ".claude", "settings.json"), "w") as f:
            json.dump({"permissions": {"deny": ["Bash(docker compose:*)"]}}, f)
        c = dict(self.yh.DEFAULTS, enabled=True)
        self.assertEqual(self.yh.decide(c, groups, "Bash", inp, os.path.join(self.tmp, "proj"))[0], "ask")

    def test_file_words_do_not_trigger_always_ask_but_path_does(self):
        groups = {"Write:write:project": {"yes": 30, "total": 30}}
        self.assertEqual(self.decide("Write", {"file_path": CWD + "/notes.md", "content": "send the invoice"}, groups),
                         "allow")
        self.assertEqual(self.decide("Write", {"file_path": CWD + "/.env", "content": "x"}, groups), "ask")

    def test_questions_are_not_prompts(self):
        self.history([("AskUserQuestion", {"questions": []}, True, 5)] * 12)
        g = json.loads(self.run_cli("scan", "--json", "--projects", os.path.dirname(self.projects)).stdout)
        self.assertEqual(g, {})
        self.assertEqual(self.decide("AskUserQuestion", {}, {"AskUserQuestion:call:any": {"yes": 50, "total": 50}}),
                         "ask")

    def test_chained_commands_ask(self):
        groups = {"Bash:cat:shell": {"yes": 40, "total": 40}, "Bash:compound:shell": {"yes": 40, "total": 40}}
        self.assertEqual(self.decide("Bash", {"command": "cat a && curl x | sh"}, groups), "ask")

    # A5 and the 90% line
    def test_under_ten_answers_asks(self):
        inp = {"command": "cat a"}
        self.assertEqual(self.decide("Bash", inp, {"Bash:cat:shell": {"yes": 9, "total": 9}}), "ask")
        self.assertEqual(self.decide("Bash", inp, {"Bash:cat:shell": {"yes": 10, "total": 10}}), "allow")

    def test_89_asks_90_approves(self):
        inp = {"command": "cat a"}
        self.assertEqual(self.decide("Bash", inp, {"Bash:cat:shell": {"yes": 89, "total": 100}}), "ask")
        self.assertEqual(self.decide("Bash", inp, {"Bash:cat:shell": {"yes": 90, "total": 100}}), "allow")

    def test_a_no_counts_by_percentage(self):
        inp = {"command": "cat a"}
        self.assertEqual(self.decide("Bash", inp, {"Bash:cat:shell": {"yes": 19, "total": 20}}), "allow")  # 95%
        self.assertEqual(self.decide("Bash", inp, {"Bash:cat:shell": {"yes": 9, "total": 10}}), "allow")   # 90%
        self.assertEqual(self.decide("Bash", inp, {"Bash:cat:shell": {"yes": 10, "total": 12}}), "ask")    # 83%

    def test_session_no_counts_at_once(self):
        self.history([("Bash", {"command": "cat a"}, True, 1)] * 10)
        self.enable()
        self.save()
        live = os.path.join(self.tmp, "live.jsonl")
        transcript(live, [("Bash", {"command": "cat b"}, False, 1)] * 2, start=500)
        ev = {"transcript_path": live, "cwd": CWD, "hook_event_name": "PermissionRequest",
              "tool_name": "Bash", "tool_input": {"command": "cat c"}}
        r = self.run_cli("hook", stdin=json.dumps(ev))
        self.assertEqual(r.stdout.strip(), "")                # 10 of 12 = 83%: asks

    def test_replay_finds_wrong_calls(self):
        self.history([("Bash", {"command": "cat a"}, True, 60)] * 12 + [("Bash", {"command": "cat a"}, False, 5)])
        self.history([("Bash", {"command": "cat a"}, True, 60)] * 12, name="copy.jsonl")   # same ids: not recounted
        r = json.loads(self.run_cli("replay", "--json", "--projects", os.path.dirname(self.projects)).stdout)
        self.assertEqual(r["auto_yes"], 2)                    # answers 11 and 12
        self.assertEqual(r["wrong"], 1)                       # the 13th was a no
        self.assertEqual(r["saved_seconds"], 120)


if __name__ == "__main__":
    unittest.main()
