---
name: repair
description: "Fix this knowledge base when something in it is broken: a failing check, a crashing script or hook, a refused push, a missing start-up check, a merge conflict, or a rule that keeps going wrong. Use when the start-up check reports BASE HEALTH problems, when any scripts/ or .claude/ command errors, or when the owner says the base is broken."
---

# Repair

Nobody outside maintains this base. You do the repair; the owner approves it.

## 1. Let it repair itself

`sh scripts/run.sh doctor --fix`. It puts back missing or damaged parts from git history, turns the gate back on, rewrites stale generated files and catches up with GitHub. If everything it reports is FIXED, tell the owner in one line. If it changed a file under `scripts/` or `.claude/`, carry on at step 4.

If `run.sh` itself is broken: `git log --oneline -- scripts/run.sh`, then `git checkout <the last good commit> -- scripts/run.sh`.

## 2. Sort what is left

- **A file is not in order** (no next step, no goal, a summary missing): content. Fix it from what the files say. If only the owner knows, ask. Never invent a goal, a date or a finish line to make the check pass.
- **A refused push:** do what the message says. If the gate is wrong, that is a broken script.
- **A merge conflict:** keep both sides' facts. For `INDEX.md` and `STATUS.md`, take either side and run `sh scripts/run.sh build`.
- **A secret was found:** take it out, and tell the owner to replace the key where it was issued. If it was ever pushed, replacing it is the only real fix.
- **A script or hook misbehaves:** go to step 3.

## 3. Fix a script

1. **Make it fail in front of you.** Run it, read the error, find the smallest case. No fix before you have seen the failure.
2. **What changed?** `git log -5 --stat -- scripts .claude`. If the last change broke it, undo that change: `git revert <commit>`. If nothing changed here, look at what changed around it: Python, git or Claude Code. For Claude Code, read https://code.claude.com/docs/en/hooks; do not rely on memory.
3. On a branch from `origin/main`, **add a test to `scripts/tests/` that fails because of the bug.** Then fix it and see the test pass.
4. Run `sh scripts/run.sh test`. All of it.

Never repair by weakening: do not remove a guard rule, a test or a check to make an error go away. If one is truly wrong, say so and let the owner decide.

## 4. Hand it over

Push the branch and give the owner the link with four lines: what was broken, what it could have caused, what the fix does, how to undo it (`git revert`). They merge. Then add a block to `decisions/log.md`.

## If it breaks twice

The same thing failing again means the fix was in the wrong place. Rules in `CLAUDE.md` get forgotten in long sessions, so a rule that keeps being missed becomes a check in `scripts/check.py` or a hook, with a test. If the part is not worth that, propose removing it.
