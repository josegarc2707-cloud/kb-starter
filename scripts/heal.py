"""Put back the parts the base cannot run without, from its own git history.

It acts only on a file that is missing, does not parse, or fails its own test. A file that
works is never touched, however much it has changed, so the owner's edits are safe.

Standalone on purpose: it has to work when the other scripts do not.
"""

import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUARD = ".claude/hooks/guard.py"

VITAL = ("CLAUDE.md", ".claude/settings.json", GUARD, ".claude/hooks/session_start.py",
         ".claude/hooks/stop_check.py", "scripts/policy.json", "scripts/run.sh", "scripts/lib.py",
         "scripts/build.py", "scripts/check.py", "scripts/status.py", "scripts/doctor.py",
         "scripts/gate.py", "scripts/git-hooks/pre-push", ".claude/skills/repair/SKILL.md")

# Split so that this file does not itself look like a merge or a protected path to a guard.
CANARIES = (
    ({"tool_name": "Bash", "tool_input": {"command": "cat data/" + "private/x"}}, True),
    ({"tool_name": "Read", "tool_input": {"file_path": "data/" + "private/x"}}, True),
    ({"tool_name": "Bash", "tool_input": {"command": "gh pr " + "merge 1"}}, True),
    ({"tool_name": "Bash", "tool_input": {"command": "git status"}}, False),
)


def git(root, *args):
    r = subprocess.run(["git", "-C", root, *args], capture_output=True, stdin=subprocess.DEVNULL)
    return r.stdout if r.returncode == 0 else None


def problem(rel, data):
    """What is wrong with these bytes as the file `rel`, or None."""
    if data is None:
        return "is missing"
    if not data.strip():
        return "is empty"
    try:
        if rel.endswith(".py"):
            compile(data, rel, "exec")
        elif rel.endswith(".json"):
            loaded = json.loads(data.decode("utf-8-sig"))
            if rel == "scripts/policy.json" and "data/private" not in loaded["protected_folders"]:
                return "no longer protects data/private"
            if rel == ".claude/settings.json" and "guard" not in json.dumps(loaded["hooks"]["PreToolUse"]):
                return "no longer runs the guard"
    except Exception as e:
        return f"does not parse ({type(e).__name__})"
    return None


def guard_fails(root):
    """Try the guard on commands it must refuse and one it must let through. What went wrong, or None.

    It looks at the answer, not the exit code: a guard that does nothing also exits cleanly.
    """
    for call, refuse in CANARIES:
        try:
            r = subprocess.run([sys.executable, os.path.join(root, GUARD)], input=json.dumps(call).encode(),
                               capture_output=True, timeout=20, cwd=root)
        except (OSError, subprocess.TimeoutExpired) as e:
            return f"did not run ({e})"
        if (b'"deny"' in r.stdout) != refuse or r.returncode:
            return "let through something it must refuse" if refuse else "refused an ordinary command"
    return None


def current(root, rel):
    try:
        with open(os.path.join(root, rel), "rb") as f:
            return f.read()
    except OSError:
        return None


def put(root, rel, data):
    full = os.path.join(root, rel)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "wb") as f:
        f.write(data)


def versions(root, rel):
    """(short id, bytes) of every committed version, newest first."""
    for sha in (git(root, "log", "--format=%h", "--", rel) or b"").decode().split():
        data = git(root, "show", f"{sha}:{rel}")
        if data is not None:
            yield sha, data


def heal(root=ROOT, fix=True):
    """[(file, what was wrong, what was done or None)]"""
    report = []
    for rel in VITAL:
        wrong = problem(rel, current(root, rel))
        if not wrong:
            continue
        done = None
        for sha, data in versions(root, rel) if fix else ():
            if not problem(rel, data):
                put(root, rel, data)
                done = f"put back the version from commit {sha}"
                break
        report.append((rel, wrong, done))

    broken = {rel for rel, _, done in report if not done}
    if GUARD not in broken and "scripts/policy.json" not in broken:
        wrong = guard_fails(root)
        if wrong:
            before, done = current(root, GUARD), None
            for sha, data in versions(root, GUARD) if fix else ():
                put(root, GUARD, data)
                if not guard_fails(root):
                    done = f"put back the version from commit {sha}"
                    break
            if fix and not done:
                put(root, GUARD, before)
            report.append((GUARD, wrong, done))
    return report


if __name__ == "__main__":
    for name, was, did in heal(fix="--fix" in sys.argv):
        print(f"{name} {was}: {did or 'not repaired'}")
