"""End of a turn: if a growing project was worked on, its plan must say where it stopped.

Continuity over a month comes from one habit: the plan is current when the session ends.
Asking for it in CLAUDE.md is not enough, because instructions get forgotten in long
sessions. So this speaks up once per project per session.

It checks that plan.md was touched, not that what it says is right. It never blocks twice
in a row, and any problem of its own lets the turn end.
"""

import json
import os
import re
import sys

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(BASE, "scripts"))


def main():
    call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig", errors="replace") or "{}")
    if call.get("stop_hook_active"):
        return 0
    path = os.path.join(BASE, ".claude", "state", re.sub(r"[^\w-]", "", call.get("session_id") or "")[:80] + ".json")
    if not os.path.isfile(path):
        return 0
    import lib
    with open(path, encoding="utf-8") as f:
        state = json.load(f)
    quoted = ("-c", "core.quotepath=off")
    since = lib.git(*quoted, "diff", "--name-only", state["head"], root=BASE)
    new = lib.git(*quoted, "ls-files", "--others", "--exclude-standard", root=BASE)
    if since[0] or new[0]:
        return 0
    changed = (set(since[1].splitlines()) | set(new[1].splitlines())) - set(state["dirty"])
    late = [p["name"] for p in lib.projects(BASE)
            if p["meta"].get("status") == "growing" and p["name"] not in state["told"]
            and any(c.startswith(f"active/{p['name']}/") for c in changed)
            and f"active/{p['name']}/plan.md" not in changed]
    if late:
        state["told"] += late
        lib.write(path, json.dumps(state))
        print(json.dumps({"decision": "block", "reason":
              f"You changed {', '.join(late)} but not its plan.md. Tick what is done, make sure the first open step is the "
              "real next one, and overwrite 'Where it stopped' so a new session could carry on from it. If the plan is "
              "already right, say so in one line."}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"stop_check: {e}", file=sys.stderr)
        sys.exit(0)
