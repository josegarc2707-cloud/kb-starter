"""Look for damage, and with --fix repair everything a script can safely repair.

    sh scripts/run.sh doctor          report only
    sh scripts/run.sh doctor --fix    repair, then report what is left for Claude

Runs by itself at the start of every session. It repairs mechanics: missing or broken
scripts, a gate that is switched off, generated files that went stale, a copy that is
behind GitHub. What needs judgement it only reports, and the repair skill takes it from there.
"""

import json
import os
import stat
import sys

import heal

HOOKS = "scripts/git-hooks"
QUIET_GIT = {"GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never",
             "GIT_SSH_COMMAND": "ssh -o BatchMode=yes -o ConnectTimeout=5"}


def protect(root, policy, fix):
    """Every protected folder also needs deny rules and a .gitignore line. Returns what was missing.

    Edit(...) covers every tool that writes; Claude Code ignores a Write(...) rule.
    """
    import lib
    path = os.path.join(root, ".claude", "settings.json")
    settings = json.loads(lib.read(path))
    deny = settings.setdefault("permissions", {}).setdefault("deny", [])
    ignore = lib.read(os.path.join(root, ".gitignore"))
    rules, lines = [], []
    for folder in policy["protected_folders"]:
        rules += [f"{t}({folder}/**)" for t in ("Read", "Edit") if f"{t}({folder}/**)" not in deny]
        if f"{folder}/*" not in ignore.splitlines():
            lines.append(f"{folder}/*")
    if fix and rules:
        deny.extend(rules)
        lib.write(path, json.dumps(settings, indent=2) + "\n")
    if fix and lines:
        lib.write(os.path.join(root, ".gitignore"), ignore.rstrip("\n") + "\n" + "\n".join(lines) + "\n")
    return rules + lines


def catch_up(root, fix):
    """Fetch, and move forward if this copy has nothing of its own. (fixed, left)"""
    import lib
    if lib.git("remote", "get-url", "origin", root=root)[0]:
        return [], ["There is no GitHub copy yet, so there is no backup and no pull-request gate."]
    if lib.git("fetch", "--quiet", "origin", root=root, timeout=12, env=QUIET_GIT)[0]:
        return [], ["GitHub could not be reached, so this copy may be behind."]
    code, behind = lib.git("rev-list", "--count", "HEAD..origin/main", root=root)
    if code or behind == "0":
        return [], []
    own = lib.git("rev-list", "--count", "origin/main..HEAD", root=root)[1]
    dirty = lib.git("status", "--porcelain", root=root)[1]
    if own == "0" and not dirty and fix and not lib.git("merge", "--ff-only", "origin/main", root=root)[0]:
        return [f"Brought in {behind} newer commits from GitHub."], []
    return [], [f"This copy is {behind} commits behind GitHub and has work of its own. Commit it, then: git pull --rebase origin main"]


def examine(root=heal.ROOT, fix=False, network=True):
    """(fixed, left): two lists of plain sentences."""
    fixed, left = [], []
    for rel, wrong, done in heal.heal(root, fix):
        if done:
            fixed.append(f"{rel} {wrong}; {done}. If that differs from main, it needs a pull request.")
        else:
            left.append(f"{rel} {wrong}.")
    try:
        import build
        import check
        import lib
    except Exception as e:
        return fixed, left + [f"The scripts do not load ({type(e).__name__}: {e})."]

    if not lib.is_own_repo(root):
        return fixed, left + ["This folder is not its own git repository, so nothing is saved, backed up or gated. "
                              "Run git init here, or start from a proper copy (README.md)."]
    if network:
        a, b = catch_up(root, fix)
        fixed += a
        left += b

    if lib.git("config", "core.hooksPath", root=root)[1] != HOOKS:
        if fix and not lib.git("config", "core.hooksPath", HOOKS, root=root)[0]:
            fixed.append("Switched on the gate on main for this copy (expected on a new copy or computer; otherwise something turned it off).")
        else:
            left.append("The gate on main is off.")
    hook = os.path.join(root, HOOKS, "pre-push")
    if os.name != "nt" and os.path.isfile(hook) and not os.stat(hook).st_mode & stat.S_IXUSR:
        if fix:
            os.chmod(hook, 0o755)
            # If git recorded the file as not executable (a copy made on Windows or from a zip),
            # the line above would look like a change to a script and block the next push.
            if lib.git("ls-files", "-s", HOOKS + "/pre-push", root=root)[1].startswith("100644"):
                lib.git("config", "core.fileMode", "false", root=root)
            fixed.append("The gate could not run (not executable); it can now.")
        else:
            left.append("The gate cannot run: scripts/git-hooks/pre-push is not executable.")

    for folder in ("active/_inbox", "archive", "core", "data/private", "decisions"):
        if not os.path.isdir(os.path.join(root, folder)):
            if fix:
                os.makedirs(os.path.join(root, folder))
                fixed.append(f"{folder}/ was missing; made it again.")
            else:
                left.append(f"{folder}/ is missing.")
    try:
        missing = protect(root, lib.policy(root), fix)
        if missing:
            (fixed if fix else left).append(f"Protection was incomplete: {', '.join(missing)}."
                                            + (" Added; it needs a pull request." if fix else ""))
    except (OSError, ValueError, KeyError) as e:
        left.append(f"Protected folders could not be checked ({e}).")

    git_dir = lib.git("rev-parse", "--absolute-git-dir", root=root)[1]
    for name, what in (("rebase-merge", "rebase"), ("rebase-apply", "rebase"), ("MERGE_HEAD", "merge")):
        if os.path.exists(os.path.join(git_dir, name)):
            left.append(f"A {what} was left half done. Look at git status before anything else.")
    if fix:
        for name, text in build.generate(root).items():
            path = os.path.join(root, name)
            if lib.read(path) != text:
                lib.write(path, text)
                fixed.append(f"{name} was out of date; rewritten.")
    left += [f"{path} {message}" for level, path, message in check.problems(root) if level == "error"]
    return fixed, left


def main():
    fixed, left = examine(fix="--fix" in sys.argv)
    for f in fixed:
        print(f"FIXED: {f}")
    for item in left:
        print(f"LEFT: {item}")
    if not left:
        print("Healthy.")
    return 1 if left else 0


if __name__ == "__main__":
    sys.exit(main())
