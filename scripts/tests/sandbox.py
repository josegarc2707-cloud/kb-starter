"""A throwaway copy of the base with its own pretend GitHub, for the tests.

Nothing here touches the real base: every git command names the copy, and the copy uses its
own git settings, so the owner's name, e-mail and git setup play no part.
"""

import json
import os
import shutil
import stat
import subprocess
import tempfile
import unittest

import lib

GOAL = """# Goals

## Ship the guide
- Id: guide
- Why: people keep asking
- Done when: one stranger has used it
- By: {by}
- Status: active
"""
OVERVIEW = """---
summary: A short guide
status: {status}
goal: guide
{more}---

# Guide
"""
PLAN = """# Guide: plan

## Done when

One stranger has used it.

## Steps

{steps}

## Where it stopped

{stopped}

## Waiting on

Nothing.
"""


def _writable(func, path, _):
    os.chmod(path, stat.S_IWRITE)
    func(path)


class Sandbox(unittest.TestCase):
    def setUp(self):
        self.top = os.path.realpath(tempfile.mkdtemp(prefix="kb-test-"))
        self.addCleanup(shutil.rmtree, self.top, onerror=_writable)
        self.base = os.path.join(self.top, "base")
        settings = os.path.join(self.top, "gitconfig")
        lib.write(settings, "[user]\n\tname = Test\n\temail = test@example.com\n[init]\n\tdefaultBranch = main\n"
                            "[core]\n\tautocrlf = false\n[commit]\n\tgpgsign = false\n")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "KB_", "CLAUDE_"))}
        self.env.update(GIT_CONFIG_GLOBAL=settings, GIT_CONFIG_NOSYSTEM="1")
        for path in lib.files():
            target = os.path.join(self.base, path)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copy2(os.path.join(lib.ROOT, path), target)
        for folder in ("active/_inbox", "data/private", "archive", "core"):
            os.makedirs(os.path.join(self.base, folder), exist_ok=True)
        # The tests start from a blank base whatever the owner's own copy holds.
        shutil.rmtree(os.path.join(self.base, "active"))
        os.makedirs(os.path.join(self.base, "active", "_inbox"))
        self.put("active/_inbox/.gitkeep", "")
        self.put("GOALS.md", "# Goals\n")
        self.put("reviews.md", "# Reviews\n")
        self.put("setup/progress.md", "# Setup progress\n\nFinished:\n\n- [ ] 1. First step\n")
        self.put("scripts/policy.json", json.dumps(lib.DEFAULT_POLICY, indent=2))
        self.run_base("build")
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-qm", "start")

    def put(self, path, text):
        lib.write(os.path.join(self.base, path), text)

    def get(self, path):
        return lib.read(os.path.join(self.base, path))

    def git(self, *args, ok=True, cwd=None, **env):
        r = subprocess.run(["git", *args], cwd=cwd or self.base, env=dict(self.env, **env),
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if ok and r.returncode:
            raise AssertionError(f"git {' '.join(args)}: {r.stdout}{r.stderr}")
        return r

    def run_base(self, *args, stdin="", **env):
        r = subprocess.run(["sh", "scripts/run.sh", *args], cwd=self.base, input=stdin.encode(),
                           env=dict(self.env, **env), capture_output=True)
        r.out = (r.stdout + r.stderr).decode("utf-8", errors="replace").replace("\r\n", "\n")
        return r

    def commit(self, message="change", date=None):
        self.run_base("build")
        self.git("add", "-A")
        stamp = {"GIT_AUTHOR_DATE": f"{date}T12:00:00", "GIT_COMMITTER_DATE": f"{date}T12:00:00"} if date else {}
        self.git("commit", "-qm", message, "--allow-empty", **stamp)

    def origin(self):
        """A pretend GitHub, with the gate switched on the way the doctor does it."""
        self.git("init", "-q", "--bare", "origin.git", cwd=self.top)
        self.git("remote", "add", "origin", os.path.join(self.top, "origin.git"))
        self.git("push", "-q", "-u", "origin", "main")
        self.run_base("doctor", "--fix")
        self.assertEqual(self.git("config", "core.hooksPath").stdout.strip(), "scripts/git-hooks")

    def project(self, name="guide", status="growing", steps="- [ ] Write page one", stopped="Not started.", by="2030-01-31", more=""):
        self.put("GOALS.md", GOAL.format(by=by))
        self.put(f"active/{name}/overview.md", OVERVIEW.format(status=status, more=more))
        self.put(f"active/{name}/plan.md", PLAN.format(steps=steps, stopped=stopped))

    def setup_done(self, date):
        self.put("setup/progress.md", f"# Setup progress\n\nFinished: {date}\n\n- [x] 1. First step\n")

    def hook(self, name, **call):
        return self.run_base(name, stdin=json.dumps(call), **call.pop("env", {}))
