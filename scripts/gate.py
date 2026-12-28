"""The gate on main. Git runs it before every push, through scripts/git-hooks/pre-push.

For any push:   refuse if the GitHub repository is public. This base holds private notes.
For main only:  refuse to delete it or rewrite its history;
                refuse changes to how the base works (lib.STRUCTURE): those need a pull request;
                refuse a push that adds an error scripts/check.py can see.

What it cannot see: a merge made on GitHub (that is the owner's yes), `git push` with the
hooks skipped (the owner's override; the guard refuses it to Claude), and a secret that was
committed and then removed again before the push.
"""

import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request

import lib

ZERO = "0" * 40


def visibility(url):
    """'public', 'private' or 'unknown', by asking GitHub the way a stranger would."""
    m = re.search(r"github\.com[:/]+([^/]+)/(.+?)(?:\.git)?/?$", url)
    if not m:
        return "unknown"
    request = urllib.request.Request(f"https://api.github.com/repos/{m.group(1)}/{m.group(2)}",
                                     headers={"User-Agent": "kb-gate"})
    try:
        with urllib.request.urlopen(request, timeout=8):
            return "public"
    except urllib.error.HTTPError as e:
        return "private" if e.code == 404 else "unknown"
    except OSError:
        return "unknown"


def errors_at(sha):
    """The errors check.py finds in that commit, using the commit's own scripts."""
    tar = subprocess.run(["git", "archive", "--format=tar", sha], capture_output=True, cwd=lib.ROOT)
    if tar.returncode:
        return None
    with tempfile.TemporaryDirectory() as folder:
        with tarfile.open(fileobj=io.BytesIO(tar.stdout)) as t:
            t.extractall(folder)
        script = os.path.join(folder, "scripts", "check.py")
        if not os.path.isfile(script):
            return set()
        r = subprocess.run([sys.executable, script, "--json"], capture_output=True, cwd=folder,
                           env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")})
        try:
            return {f"{path} {message}" for level, path, message in json.loads(r.stdout) if level == "error"}
        except ValueError:
            return None


def refusal(url, updates):
    """Why this push must not happen, or None. updates: [(local sha, remote ref, remote sha)]"""
    try:
        allow_public = lib.policy()["allow_public_origin"] is True
    except (OSError, ValueError) as e:
        return f"scripts/policy.json cannot be used ({e}). Run: sh scripts/run.sh doctor --fix"
    if not allow_public and visibility(url) == "public":
        return ("This GitHub repository is PUBLIC, so anyone could read what you push. Make it private first: "
                "on GitHub, Settings, General, Danger Zone, Change visibility.")

    for sha, ref, remote_sha in updates:
        if ref != "refs/heads/main":
            continue
        if sha == ZERO:
            return "This would delete main."
        if remote_sha == ZERO:
            continue  # the very first push: there is nothing on main to protect yet
        if lib.git("cat-file", "-e", remote_sha + "^{commit}")[0]:
            return "GitHub has commits this copy does not. Run: git pull --rebase origin main, then push again."
        if lib.git("merge-base", "--is-ancestor", remote_sha, sha)[0]:
            return "This would rewrite main's history. Run: git pull --rebase origin main, then push again."
        # --no-renames: otherwise moving a script out of scripts/ shows only its new name.
        changed = lib.git("-c", "core.quotepath=off", "diff", "--name-only", "--no-renames", remote_sha, sha)[1].splitlines()
        structure = [c for c in changed if any(c == s or (s.endswith("/") and c.startswith(s)) for s in lib.STRUCTURE)]
        if structure:
            return ("These files decide how the base works, so they need a pull request the owner merges:\n    "
                    + "\n    ".join(structure) + "\nPush them to a branch: git push -u origin HEAD:claude/<what-it-does>")
        after = errors_at(sha)
        if after is None:
            return "The check could not run on what you are pushing. Run: sh scripts/run.sh doctor --fix"
        added = after - (errors_at(remote_sha) or set()) if after else set()
        if added:
            return ("This push would add errors:\n    " + "\n    ".join(sorted(added))
                    + "\nFix them, commit, and push again. (sh scripts/run.sh check)")
        if after:
            print("gate: main already had errors that this push did not cause. Run: sh scripts/run.sh check", file=sys.stderr)
    return None


def main():
    url = sys.argv[2] if len(sys.argv) > 2 else ""
    updates = []
    for line in sys.stdin.read().splitlines():
        parts = line.split()
        if len(parts) == 4:
            updates.append((parts[1], parts[2], parts[3]))
    why = refusal(url, updates)
    if why:
        print(f"gate: REFUSED. {why}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
