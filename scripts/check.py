"""Is every file in order? Errors stop a push to main; warnings only speak up.

What it protects is the thing that decays over a month: a project with no goal, no finish
line, no next step, or no note of where it stopped. Nothing here depends on today's date,
so a base that passes today still passes tomorrow. Dates are status.py's job.

What it cannot see: whether what is written is true, or whether a goal is a good one.
"""

import json
import os
import re
import sys

import build
import lib

PLAN_CAP = 12000      # bytes. A plan holds what is true now; history goes to plan-history.md
CONTRACT_CAP = 14000  # bytes. CLAUDE.md is read by every session, so it has to stay short


def problems(root=lib.ROOT):
    """[(level, path, message)], level is 'error' or 'warning'."""
    found = []

    def error(path, message):
        found.append(("error", path, message))

    def warn(path, message):
        found.append(("warning", path, message))

    try:
        policy = lib.policy(root)
    except (OSError, ValueError) as e:
        error("scripts/policy.json", f"cannot be used: {e}")
        policy = dict(lib.DEFAULT_POLICY)

    ids = {}
    for g in lib.goals(root):
        name = f"goal '{g['title']}'"
        gid = g.get("id", "")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", gid):
            error("GOALS.md", f"{name} needs an Id in lower-case-with-dashes")
        elif gid in ids:
            error("GOALS.md", f"two goals share the Id {gid}")
        ids[gid] = g
        status = g.get("status", "").lower()
        if status not in lib.GOAL_STATUSES:
            error("GOALS.md", f"{name} needs a Status: {', '.join(lib.GOAL_STATUSES)}")
        if status == "active":
            if not lib.filled(g.get("done when")):
                error("GOALS.md", f"{name} needs 'Done when': something you could check")
            if g.get("by", "").lower() != "ongoing" and not lib.parse_date(g.get("by")):
                error("GOALS.md", f"{name} needs 'By': a date like 2030-01-31, or ongoing")

    growing = 0
    for p in lib.projects(root):
        where, meta, status = f"active/{p['name']}", p["meta"], p["meta"].get("status")
        if not p["has_overview"]:
            error(where, "has no overview.md (copy templates/overview.md)")
            continue
        if not lib.filled(meta.get("summary")):
            error(f"{where}/overview.md", "needs a one-sentence summary")
        if status not in lib.PROJECT_STATUSES:
            error(f"{where}/overview.md", f"needs a status: {', '.join(lib.PROJECT_STATUSES)}")
        if p["plan_bytes"] > PLAN_CAP:
            error(f"{where}/plan.md", f"is over {PLAN_CAP} bytes; move what is finished to plan-history.md")
        if status == "paused" and not lib.filled(meta.get("resume_when")):
            error(f"{where}/overview.md", "is paused, so it needs resume_when: a date or an event")
        if status == "done":
            warn(where, "is done; move it to archive/ with git mv")
        if status != "growing":
            continue
        growing += 1
        goal = ids.get(meta.get("goal"))
        if not goal:
            error(f"{where}/overview.md", "is growing, so it needs goal: the Id of a goal in GOALS.md")
        elif goal.get("status", "").lower() != "active":
            error(f"{where}/overview.md", f"serves the goal {meta['goal']}, which is {goal.get('status')}; pause it, finish it or give it an active goal")
        if not p["has_plan"]:
            error(where, "is growing, so it needs plan.md (copy templates/plan.md)")
            continue
        if not lib.filled(p["done_when"]):
            error(f"{where}/plan.md", "needs 'Done when': what finished looks like")
        if not p["next"]:
            error(f"{where}/plan.md", "has no open step under 'Steps'; add the next one, or mark the project done or paused")
        if not lib.filled(p["stopped"]):
            error(f"{where}/plan.md", "needs 'Where it stopped', so the next session can pick it up")
    if growing > policy["max_growing_projects"]:
        warn("active/", f"{growing} projects are growing and the limit is {policy['max_growing_projects']}; pause one")

    finished, _ = lib.setup_state(root)
    if finished and not any(g.get("status", "").lower() == "active" for g in ids.values()):
        warn("GOALS.md", "has no active goal")
    if len(lib.read(os.path.join(root, "CLAUDE.md")).encode("utf-8")) > CONTRACT_CAP:
        error("CLAUDE.md", f"is over {CONTRACT_CAP} bytes; move detail into a skill or core/")

    for path in lib.files(root):
        full = os.path.join(root, path)
        if os.path.getsize(full) > 1000000:
            continue
        text = lib.read(full)
        for line, kind in lib.secrets_in(text):
            error(path, f"line {line} looks like a {kind}; take it out and replace the key where it was issued")
        if not path.endswith(".md"):
            continue
        if re.search(r"^(<{7} |>{7} )", text, re.M):
            error(path, "still has merge conflict marks (<<<<<<< or >>>>>>>)")
        meta = lib.frontmatter(text)
        if path.startswith("core/") and not lib.filled(meta.get("summary")):
            error(path, "needs a one-sentence summary at the top")
        elif path.startswith("active/") and "/_inbox/" not in path and not path.endswith(("overview.md", "plan.md")) and not meta.get("summary"):
            warn(path, "has no summary")
        if re.fullmatch(r"\.claude/skills/[^/]+/SKILL\.md", path) and not (meta.get("name") and meta.get("description")):
            error(path, "needs a name and a description, or Claude will not load it")

    for name, text in build.generate(root).items():
        if lib.read(os.path.join(root, name)) != text:
            error(name, "is out of date; run: sh scripts/run.sh build")
    return found


def main():
    found = problems()
    if "--json" in sys.argv:
        print(json.dumps(found))
        return 0
    for level, path, message in found:
        print(f"{level.upper()}: {path} {message}")
    errors = sum(1 for level, _, _ in found if level == "error")
    print(f"{errors} errors, {len(found) - errors} warnings" if found else "Everything is in order.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
