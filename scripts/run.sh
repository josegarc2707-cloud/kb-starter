#!/bin/sh
# One command for everything this base can do, on Windows, Mac and Linux:
#
#   sh scripts/run.sh status      where every goal and project stands today
#   sh scripts/run.sh check       is every file in order? (also runs before each push to main)
#   sh scripts/run.sh build       rewrite the generated files, INDEX.md and STATUS.md
#   sh scripts/run.sh doctor      look for damage; add --fix to repair what a script can
#   sh scripts/run.sh audit PATH  take stock of an existing knowledge base, read-only
#   sh scripts/run.sh test        test the guard, the gate and the rest
#
# It finds a Python 3 that really runs. Existing is not enough: on Windows, `python3`
# is often a stub that only opens the Microsoft Store.

here=$(cd "$(dirname "$0")" && pwd)
base=$(dirname "$here")
name=$1
[ $# -gt 0 ] && shift

case "$name" in
    guard|session_start|stop_check) file="$base/.claude/hooks/$name.py" ;;
    status|check|build|doctor|audit|gate) file="$here/$name.py" ;;
    test) file="$here/selftest.py" ;;
    *) sed -n '2,10p' "$0" >&2; exit 2 ;;
esac

py=""
names="python3 python py"
[ "$OS" = "Windows_NT" ] && names="python py python3"
for c in $names; do
    if "$c" -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" </dev/null >/dev/null 2>&1; then
        py=$c
        break
    fi
done

export PYTHONDONTWRITEBYTECODE=1
export PYTHONIOENCODING=utf-8

if [ "$name" = guard ]; then
    # A guard that cannot run must not wave everything through, and must not lock the
    # owner out either. So it asks the owner about each action until it is repaired.
    if [ -n "$py" ] && out=$("$py" "$file"); then
        [ -n "$out" ] && printf '%s\n' "$out"
        exit 0
    fi
    why="The guard could not run"
    [ -n "$py" ] || why="The guard needs Python 3.9 or newer and found none"
    printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"%s, so every action needs your yes. Claude: run sh scripts/run.sh doctor --fix, then use the repair skill."}}\n' "$why"
    exit 0
fi

if [ -z "$py" ]; then
    echo "This base needs Python 3.9 or newer, and none was found. Install it from https://www.python.org/downloads/ and try again."
    [ "$name" = session_start ] || [ "$name" = stop_check ] && exit 0
    exit 1
fi

if [ "$name" = session_start ]; then
    "$py" "$file" "$@" && exit 0
    echo "BASE HEALTH: the start-up check itself crashed. Before other work, run: sh scripts/run.sh doctor --fix. If that crashes too, use the repair skill."
    exit 0
fi

exec "$py" "$file" "$@"
