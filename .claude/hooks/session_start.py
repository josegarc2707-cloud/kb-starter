"""Start of every session: repair what can be repaired, then tell Claude where things stand.

This is what lets a new session pick a project up without the owner explaining it again.
What it prints becomes part of the conversation.
"""

import json
import os
import re
import sys
import time

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATE = os.path.join(BASE, ".claude", "state")
sys.path.insert(0, os.path.join(BASE, "scripts"))


def remember(session):
    """Note where git stands now, so the end-of-turn check knows what this session changed."""
    import lib
    path = os.path.join(STATE, re.sub(r"[^\w-]", "", session)[:80] + ".json")
    if not session or os.path.exists(path):
        return
    os.makedirs(STATE, exist_ok=True)
    for name in os.listdir(STATE):
        old = os.path.join(STATE, name)
        if time.time() - os.path.getmtime(old) > 30 * 86400:
            os.remove(old)
    dirty = lib.git("-c", "core.quotepath=off", "status", "--porcelain", "-uall", root=BASE)[1]
    lib.write(path, json.dumps({"head": lib.git("rev-parse", "HEAD", root=BASE)[1],
                                "dirty": [line[3:].strip('"') for line in dirty.splitlines()], "told": []}))


def main():
    try:
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig", errors="replace") or "{}")
    except ValueError:
        call = {}
    import heal
    repaired = heal.heal(BASE)  # first, so that the imports below find working files
    import doctor
    import lib
    import status

    fixed, left = doctor.examine(BASE, fix=True, network=call.get("source") != "compact")
    fixed = [f"{rel} {wrong}; {done}. If that differs from main, it needs a pull request."
             for rel, wrong, done in repaired if done] + fixed

    finished, open_steps = lib.setup_state(BASE)
    out = []
    if not finished:
        out += ["SETUP IS NOT FINISHED. Load the setup skill now and carry on from the first open step. "
                "If the owner's first message is about something else, answer it, then offer to go on with setup.",
                "Next step: " + (open_steps[0] if open_steps else "write the Finished date in setup/progress.md"), ""]
    else:
        out += ["WHERE THINGS STAND TODAY, " + str(lib.today())] + status.picture(BASE) + [""]
    needs = status.attention(BASE)
    if finished and needs:
        out += ["NEEDS THE OWNER. Open your first reply with the one that matters most, in one line, then do what was asked:"]
        out += [f"- {n}" for n in needs] + [""]
    if fixed:
        out += ["REPAIRED JUST NOW. Tell the owner in one line:"] + [f"- {f}" for f in fixed] + [""]
    if left:
        out += ["BASE HEALTH: needs you. Use the repair skill, before other work if it blocks saving:"]
        out += [f"- {item}" for item in left[:12]]
    else:
        out += ["BASE HEALTH: good."]
    dirty = lib.git("status", "--porcelain", root=BASE)[1]
    if dirty and call.get("source") in ("startup", None):
        out += [f"{len(dirty.splitlines())} files were changed and never committed (git status). See what they are before you add to them."]
    print("\n".join(out))
    remember(call.get("session_id") or "")
    return 0


if __name__ == "__main__":
    sys.exit(main())
