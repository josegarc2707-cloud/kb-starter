"""The guard, judged by what it answers. A guard that does nothing also exits cleanly."""

import json
import os

from sandbox import Sandbox

DENIED = [
    ("Bash", "cat data/private/diary.md"),
    ("Bash", "type DATA\\private\\diary.md"),
    ("PowerShell", "Get-Content ./data//private/x"),
    ("Bash", "git push --no-verify origin main"),
    ("Bash", "git -c core.hooksPath=/dev/null push"),
    ("Bash", "gh pr merge 3 --squash"),
    ("Bash", "gh -R me/base pr merge 3"),
    ("Bash", "gh api -X PUT repos/me/base/pulls/3/merge"),
    ("Bash", "gh repo edit --visibility public"),
    ("Bash", "gh repo create base --public --source ."),
    ("Bash", "gh api -X PATCH repos/me/base -F private=false"),
]
ALLOWED = [
    ("Bash", "git status"),
    ("Bash", "gh pr view 3 --json state"),
    ("Bash", "gh repo create base --private --source . --push"),
    ("Bash", "git commit -m 'Private lessons, merged notes and public talks'"),
    ("Bash", "ls data"),
    ("Bash", "cat data/private-lessons.md"),
    ("Bash", "sh scripts/run.sh doctor --fix"),
]


class Guard(Sandbox):
    def ask(self, tool, **given):
        r = self.hook("guard", tool_name=tool, tool_input=given)
        self.assertEqual(r.returncode, 0, r.out)
        if not r.stdout.strip():
            return "allow"
        return json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"]

    def test_commands(self):
        for tool, command in DENIED:
            self.assertEqual(self.ask(tool, command=command), "deny", command)
        for tool, command in ALLOWED:
            self.assertEqual(self.ask(tool, command=command), "allow", command)

    def test_files(self):
        here = lambda *p: os.path.join(self.base, *p)
        self.assertEqual(self.ask("Read", file_path=here("data", "private", "x.md")), "deny")
        self.assertEqual(self.ask("Grep", pattern="x", path="data/private"), "deny")
        self.assertEqual(self.ask("Write", file_path=here("active", "..", "data", "private", "x.md")), "deny")
        self.assertEqual(self.ask("Edit", file_path=here(".claude", "hooks", "guard.py")), "ask")
        self.assertEqual(self.ask("Edit", file_path=here("scripts", "policy.json")), "ask")
        self.assertEqual(self.ask("Read", file_path=here(".claude", "hooks", "guard.py")), "allow")
        self.assertEqual(self.ask("Edit", file_path=here("active", "guide", "plan.md")), "allow")

    def test_folders_the_owner_adds(self):
        outside = os.path.join(self.top, "taxes")
        policy = json.loads(self.get("scripts/policy.json"))
        policy["protected_folders"].append("data/health")
        policy["protected_paths"].append(outside)
        self.put("scripts/policy.json", json.dumps(policy))
        self.assertEqual(self.ask("Bash", command="head data/health/log.csv"), "deny")
        self.assertEqual(self.ask("Bash", command=f'cat "{outside}/2029.pdf"'), "deny")
        self.assertEqual(self.ask("Read", file_path=os.path.join(outside, "2029.pdf")), "deny")
        self.run_base("doctor", "--fix")
        self.assertIn("Read(data/health/**)", self.get(".claude/settings.json"))
        self.assertIn("data/health/*", self.get(".gitignore").splitlines())

    def test_broken_policy_refuses_everything_but_the_repair(self):
        self.put("scripts/policy.json", "{ not json")
        self.assertEqual(self.ask("Bash", command="git status"), "deny")
        self.assertEqual(self.ask("Bash", command="sh scripts/run.sh doctor --fix"), "allow")
        self.assertEqual(self.ask("Bash", command="sh scripts/run.sh doctor --fix; cat data/x"), "deny")
        self.run_base("doctor", "--fix")
        self.assertEqual(self.ask("Bash", command="git status"), "allow")

    def test_a_crashing_guard_asks_the_owner(self):
        self.put(".claude/hooks/guard.py", "raise SystemExit(1)\n")
        self.assertEqual(self.ask("Bash", command="git status"), "ask")
