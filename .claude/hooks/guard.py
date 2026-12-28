"""The guard. Claude Code runs it before every shell command and file action.

It refuses, whatever Claude has decided:
  1. anything that names or opens a protected folder or path (scripts/policy.json)
  2. switching off the gate that protects main (skipping or moving git hooks)
  3. merging a pull request: that is the owner's yes to a change in how the base works
  4. making a repository public
It asks the owner first before a file that makes the base safe is edited.

What it cannot see: a path put together inside a script, `cd` into a folder followed by a
relative name, or a click in a web browser. It stops mistakes, not a determined evasion.

It also refuses a command that only quotes one of these, such as a commit message. Write
the message to a file and use `git commit -F <file>`.

Broken or missing policy: every shell command is refused except the doctor, which repairs it.
Standalone on purpose, so that damage to another script cannot switch it off.
Test: sh scripts/run.sh test
"""

import json
import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SHELLS = ("Bash", "PowerShell")
PATH_FIELDS = ("file_path", "notebook_path", "path")
WRITERS = ("Edit", "Write", "MultiEdit", "NotebookEdit")

DOCTOR = re.compile(r"""^\s*(?:sh|bash)\s+["']?(?:\./)?scripts/run\.sh["']?\s+doctor(?:\s+--fix)?\s*$""")
SKIPS_GATE = re.compile(r"--no-verify|hooks-?path", re.I)
MERGES = re.compile(r"\bgh\b[^\n;|&]*\bpr\s+merge\b|pulls/[^\s/]+/merge\b|\bmergePullRequest\b|\benablePullRequestAutoMerge\b", re.I)
PUBLISHES = re.compile(
    r"\bgh\b[^\n;|&]*\brepo\s+(?:create|edit)\b[^\n;|&]*(?:--public\b|--visibility[=\s]+[\"']?public\b)"
    r"|(?:\bgh\s+api\b|api\.github\.com)[^\n;|&]*(?:private[\"']?\s*[=:]\s*[\"']?false\b|visibility[\"']?\s*[=:]\s*[\"']?public\b)"
    r"|\bupdateRepository\b[^\n]*\bvisibility\s*:\s*PUBLIC\b", re.I)

ASK_FIRST = (".claude/settings.json", ".claude/hooks/", "scripts/policy.json", "scripts/run.sh",
             "scripts/gate.py", "scripts/heal.py", "scripts/git-hooks/")


def answer(decision, reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": decision,
        "permissionDecisionReason": reason}}))
    return 0


def norm(path):
    path = os.path.expanduser(path)
    # Git Bash writes C:\x as /c/x.
    m = re.match(r"^/([A-Za-z])(/.*)?$", path) if os.name == "nt" else None
    if m:
        path = f"{m.group(1)}:{m.group(2) or '/'}"
    return os.path.realpath(path if os.path.isabs(path) else os.path.join(BASE, path)).replace("\\", "/").lower()


def load():
    with open(os.path.join(BASE, "scripts", "policy.json"), encoding="utf-8") as f:
        data = json.load(f)
    folders, paths = data["protected_folders"], data.get("protected_paths", [])
    if "data/private" not in folders:
        raise ValueError("it no longer protects data/private")
    return [f.strip("/\\") for f in folders], [p for p in paths if p.strip()]


def names(command, target):
    """Does the command spell this path, with either kind of slash, in any case?"""
    parts = [re.escape(x) for x in re.split(r"[\\/]+", target.rstrip("/\\")) if x]
    return re.search(r"[\\/]+".join(parts) + r"(?![\w-])", command, re.I) is not None


def inside(path, folder):
    return path == folder or path.startswith(folder + "/")


def main():
    # Bytes, then utf-8-sig: PowerShell puts a byte-order mark in front of what it pipes.
    raw = sys.stdin.buffer.read().decode("utf-8-sig", errors="replace")
    call = json.loads(raw)
    tool, given = call.get("tool_name", ""), call.get("tool_input") or {}
    command = (given.get("command") or "") if tool in SHELLS else ""
    target = next((given[k] for k in PATH_FIELDS if given.get(k)), "") if tool not in SHELLS else ""

    try:
        folders, paths = load()
    except Exception as e:
        if command and not DOCTOR.match(command):
            return answer("deny", f"scripts/policy.json, the guard's list, cannot be used ({e}), so shell commands "
                                  "are refused. Run exactly: sh scripts/run.sh doctor --fix")
        return 0

    if command:
        for t in folders + paths:
            if names(command, t):
                return answer("deny", f"This names {t}, which the owner has protected (scripts/policy.json). "
                                      "Work without it, or ask the owner to look it up.")
        if SKIPS_GATE.search(command):
            return answer("deny", "This would skip or move the git hooks, and the pre-push hook is the gate on main. "
                                  "If the gate refused a push, do what its message says. Only the owner overrides it, "
                                  "in their own terminal.")
        if MERGES.search(command):
            return answer("deny", "Merging is the owner's yes to a change in how the base works. Push the branch, open "
                                  "the pull request, and give the owner the link and what it changes in plain words.")
        if PUBLISHES.search(command):
            return answer("deny", "This would make a repository public, and that cannot be taken back. It is the owner's to do.")
        return 0

    if target:
        path = norm(target)
        for t in folders + paths:
            if inside(path, norm(t)) or (t in folders and f"/{t.lower()}/" in path + "/"):
                return answer("deny", f"{t} is protected by the owner (scripts/policy.json). Work without it.")
        base = norm(BASE)
        rel = path[len(base) + 1:] if inside(path, base) else ""
        if tool in WRITERS and rel.startswith(ASK_FIRST):
            return answer("ask", f"{rel} is part of what keeps this base safe. Say yes only if you expect this change.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
