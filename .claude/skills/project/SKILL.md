---
name: project
description: "Start, pause, resume, finish or drop a project in this knowledge base. Use when the owner wants to begin something new, set something aside, pick it up again, or says something is done or no longer matters."
---

# Projects

Each of these is a change of direction, so get the owner's yes first. End each one with `sh scripts/run.sh build`, `sh scripts/run.sh check`, a commit and a push.

## Start

1. **Which goal does it serve?** If none, say so. Either there is a goal missing from `GOALS.md`, or this is a seed.
2. **Is there room?** If the growing projects are at the limit in `scripts/policy.json`, ask which one pauses. Do not raise the limit to get around this.
3. **What does finished look like?** Something you could check. "Learn Spanish" cannot be; "hold a 15-minute call in Spanish" can.
4. Copy `templates/overview.md` and `templates/plan.md` into `active/<name-in-dashes>/`. Set `status: growing`.
5. Write the first three to five steps, not the whole road. The first is one sitting of work.

An idea without a next step is a **seed**: only `overview.md`, with `status: seed`.

## Pause

Set `status: paused` and `resume_when:` to a date or an event. Write "Where it stopped" with extra care: whoever reads it next will have forgotten everything. Pausing is an ordinary choice, not a failure.

## Resume

Read "Where it stopped", check that it is still true, and get a new next step. Then set `status: growing`.

## Finish

1. Check "Done when" against the thing itself: open it, run it, look at it. If part is missing, it is not finished; offer to change the finish line openly instead.
2. Ask what is worth keeping. Knowledge that will matter to other projects goes to `core/`, by pull request.
3. Set `status: done`, then `git mv active/<name> archive/<name>`.
4. If that completes a goal, ask whether to set the goal to done.

## Drop

The same as finish, but write one line in `decisions/log.md` saying why, so it is not started again by accident.
