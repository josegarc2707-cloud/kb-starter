"""Where every goal and project stands today, and what needs the owner.

    sh scripts/run.sh status           the full picture
    sh scripts/run.sh status --month   has the base held its projects and goals for a month?

"Last worked" comes from git, not from a date somebody has to remember to type.
"""

import datetime
import os
import re
import sys

import check
import lib


def last_worked(name, root):
    code, dirty = lib.git("status", "--porcelain", "--", f"active/{name}", root=root)
    if code == 0 and dirty:
        return lib.today()
    code, out = lib.git("log", "-1", "--format=%cs", "--", f"active/{name}", root=root)
    return lib.parse_date(out) if code == 0 else None


def reviews(root):
    """[(date, 'weekly' or 'monthly')], oldest first."""
    text = lib.read(os.path.join(root, "reviews.md"))
    return sorted((lib.parse_date(d), kind) for d, kind in
                  re.findall(r"^## (\d{4}-\d{2}-\d{2})\s*[:\u2014-]\s*(weekly|monthly)", text, re.M) if lib.parse_date(d))


def ago(days):
    return "today" if days <= 0 else "yesterday" if days == 1 else f"{days} days ago"


def attention(root=lib.ROOT):
    """What needs the owner, most pressing first."""
    now, out = lib.today(), []
    try:
        policy = lib.policy(root)
    except (OSError, ValueError):
        policy = dict(lib.DEFAULT_POLICY)
    projects = [p for p in lib.projects(root) if p["meta"].get("status") == "growing"]

    for g in lib.goals(root):
        if g.get("status", "").lower() != "active":
            continue
        by = lib.parse_date(g.get("by"))
        if by and by < now:
            out.append(f"Goal '{g['title']}' was due {by} ({ago((now - by).days)}). Finish it, move the date or drop it.")
        elif by and (by - now).days <= 7:
            out.append(f"Goal '{g['title']}' is due {by}, in {(by - now).days} days.")
        if not any(p["meta"].get("goal") == g.get("id") for p in projects):
            out.append(f"Goal '{g['title']}' has no growing project, so nothing is moving it.")

    for p in projects:
        last = last_worked(p["name"], root)
        if last and (now - last).days >= policy["quiet_after_days"]:
            out.append(f"Project {p['name']} has been quiet since {last} ({ago((now - last).days)}). "
                       f"Next step: {p['next'] or 'none'}. Do it, make it smaller, or pause the project.")
    if len(projects) > policy["max_growing_projects"]:
        out.append(f"{len(projects)} projects are growing and the limit is {policy['max_growing_projects']}. Pause one.")

    finished, _ = lib.setup_state(root)
    if finished:
        done = reviews(root)
        last = done[-1][0] if done else finished
        if (now - last).days >= policy["review_every_days"]:
            out.append(f"The review is due (last: {last if done else 'none yet'}). Offer it; the review skill has the steps.")
        last_month = max([d for d, kind in done if kind == "monthly"], default=finished)
        if (now - last_month).days >= 30:
            out.append("The 30-day check is due: sh scripts/run.sh status --month, inside the review.")

    inbox = os.path.join(root, "active", "_inbox")
    waiting = [n for n in os.listdir(inbox) if not n.startswith(".")] if os.path.isdir(inbox) else []
    if len(waiting) > 15:
        out.append(f"The inbox holds {len(waiting)} notes. Sort them in the next review.")

    code, branches = lib.git("branch", "-r", "--no-merged", "origin/main", "--format=%(refname:short)", root=root)
    if code == 0:
        names = [b.replace("origin/", "", 1) for b in branches.splitlines() if b.startswith("origin/claude/")]
        if names:
            out.append(f"Waiting for the owner to merge or close: {', '.join(names)}.")
    return out


def picture(root=lib.ROOT):
    now, out = lib.today(), []
    projects = [p for p in lib.projects(root) if p["meta"].get("status") == "growing"]
    goals = [g for g in lib.goals(root) if g.get("status", "").lower() == "active"]
    for g in goals:
        by = lib.parse_date(g.get("by"))
        when = f"by {by}, {(by - now).days} days left" if by and by >= now else f"was due {by}" if by else "ongoing"
        out.append(f"GOAL {g['title']} ({when}). Done when: {g.get('done when', '-')}")
        for p in [p for p in projects if p["meta"].get("goal") == g.get("id")]:
            last = last_worked(p["name"], root)
            out.append(f"  PROJECT {p['name']}: {p['steps_done']} of {p['steps_all']} steps, "
                       f"last worked {ago((now - last).days) if last else 'never'}")
            out.append(f"    Next: {p['next'] or 'none'}")
            out.append(f"    Stopped: {' '.join(p['stopped'].split())[:300] or '-'}")
            if lib.filled(p["waiting"]) and p["waiting"].lower().strip(" .-") not in ("nothing", "none"):
                out.append(f"    Waiting on: {' '.join(p['waiting'].split())[:200]}")
    if not goals:
        out.append("No active goals yet.")
    return out


def month(root=lib.ROOT):
    """(lines, holding?). The base's own test: clear projects and goals for a month."""
    now = lib.today()
    finished, _ = lib.setup_state(root)
    if not finished:
        return ["Setup is not finished, so the month has not started."], False
    days, reasons, out = (now - finished).days, [], []
    policy = lib.policy(root)
    out.append(f"Day {days} since setup finished on {finished}.")

    errors = [f"{path} {message}" for level, path, message in check.problems(root) if level == "error"]
    if errors:
        reasons.append(f"{len(errors)} files are not in order (sh scripts/run.sh check)")
    active = [g for g in lib.goals(root) if g.get("status", "").lower() == "active"]
    late = [g["title"] for g in active if lib.parse_date(g.get("by")) and lib.parse_date(g["by"]) < now]
    if not active:
        reasons.append("there is no active goal")
    if late:
        reasons.append(f"goals past their date: {', '.join(late)}")

    for p in lib.projects(root):
        if p["meta"].get("status") != "growing":
            continue
        code, dates = lib.git("log", "--format=%cs", f"--since={finished}T00:00:00", "--", f"active/{p['name']}", root=root)
        worked = {(lib.parse_date(d) - finished).days // 7 for d in dates.split()} if code == 0 else set()
        out.append(f"{p['name']}: worked on in {len(worked)} of {days // 7 + 1} weeks, {p['steps_done']} of {p['steps_all']} steps done.")
        last = last_worked(p["name"], root)
        if last and (now - last).days >= policy["quiet_after_days"]:
            reasons.append(f"{p['name']} has been quiet for {(now - last).days} days without being paused")

    held = len([d for d, _ in reviews(root) if d >= finished])
    due = days // policy["review_every_days"]
    out.append(f"Reviews: {held} held, {due} were due.")
    if due and held < due * 0.75:
        reasons.append("fewer than three in four reviews were held")
    out.append(("SLIPPING: " + "; ".join(reasons) + ".") if reasons else
               ("HOLDING: every project has a goal, a finish line and a next step, and none went quiet."
                + ("" if days >= 30 else f" The month is not over: {30 - days} days to go.")))
    return out, not reasons


def main():
    if "--month" in sys.argv:
        lines, holding = month()
        print("\n".join(lines))
        return 0 if holding else 1
    print("\n".join(picture()))
    needs = attention()
    print("\nNEEDS THE OWNER" if needs else "\nNothing needs the owner.")
    for n in needs:
        print(f"- {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
