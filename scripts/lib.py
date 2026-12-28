"""Shared by the scripts: where the base is and how its files are read.

Standard library only, so there is nothing to install and nothing to go out of date.
"""

import datetime
import json
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Changes to these go through a pull request the owner merges. Everything else is
# content and lands on main directly. scripts/gate.py enforces the split.
STRUCTURE = ("CLAUDE.md", "ACTIONS.md", ".gitignore", ".gitattributes",
             ".claude/", ".github/", "scripts/", "core/")

PROJECT_STATUSES = ("seed", "growing", "paused", "done")
GOAL_STATUSES = ("active", "done", "dropped")

DEFAULT_POLICY = {
    "owner": "",
    "protected_folders": ["data/private"],
    "protected_paths": [],
    "max_growing_projects": 3,
    "quiet_after_days": 10,
    "review_every_days": 7,
    "allow_public_origin": False,
}


def today():
    """Today's date. KB_TODAY overrides it, which is how the tests live through a month."""
    forced = os.environ.get("KB_TODAY")
    return datetime.date.fromisoformat(forced) if forced else datetime.date.today()


def parse_date(text):
    try:
        return datetime.date.fromisoformat((text or "").strip())
    except ValueError:
        return None


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def write(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def git(*args, root=ROOT, timeout=30, env=None):
    """(exit code, output). Never raises: a missing git or a timeout is a non-zero code."""
    # Inside a git hook these variables point every git command at the hook's own
    # repository, whatever folder it is asked about.
    clean = {k: v for k, v in os.environ.items()
             if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_PREFIX")}
    clean.update(env or {})
    try:
        r = subprocess.run(["git", "-C", root, *args], capture_output=True, timeout=timeout,
                           stdin=subprocess.DEVNULL, env=clean)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)
    out = r.stdout if r.returncode == 0 else (r.stdout + r.stderr)
    return r.returncode, out.decode("utf-8", errors="replace").rstrip("\n")


def is_own_repo(root=ROOT):
    """True only if the base is itself a git repository, not a folder inside another one."""
    code, top = git("rev-parse", "--show-toplevel", root=root)
    return code == 0 and os.path.normcase(os.path.realpath(top)) == os.path.normcase(os.path.realpath(root))


def policy(root=ROOT):
    """scripts/policy.json over the defaults. Raises ValueError if it cannot be used."""
    with open(os.path.join(root, "scripts", "policy.json"), encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("scripts/policy.json is not an object")
    merged = dict(DEFAULT_POLICY, **data)
    if "data/private" not in merged["protected_folders"]:
        raise ValueError("scripts/policy.json no longer protects data/private")
    for key in ("max_growing_projects", "quiet_after_days", "review_every_days"):
        if not isinstance(merged[key], int) or merged[key] < 1:
            raise ValueError(f"scripts/policy.json: {key} must be a whole number above 0")
    return merged


def frontmatter(text):
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    out = {}
    for line in text[3:end].splitlines():
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m:
            out[m.group(1)] = m.group(2).strip().strip("\"'")
    return out


def filled(value):
    """False for empty text and for a template's <placeholder>."""
    v = (value or "").strip()
    return bool(v) and not re.fullmatch(r"<[^<>]*>", v)


def section(text, heading):
    """The text under '## heading', up to the next '## '. HTML comments are dropped."""
    m = re.search(r"^## " + re.escape(heading) + r"\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return re.sub(r"<!--.*?-->", "", m.group(1), flags=re.S).strip() if m else ""


def goals(root=ROOT):
    """GOALS.md as a list of {title, id, why, done when, by, status}."""
    text = re.sub(r"<!--.*?-->", "", read(os.path.join(root, "GOALS.md")), flags=re.S)
    out = []
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        lines = block.splitlines()
        goal = {"title": lines[0].strip()}
        for line in lines[1:]:
            m = re.match(r"^- (Id|Why|Done when|By|Status):\s*(.*)$", line.strip(), re.I)
            if m:
                goal[m.group(1).lower()] = m.group(2).strip()
        out.append(goal)
    return out


def projects(root=ROOT):
    """Every folder in active/, with what its overview.md and plan.md say."""
    base = os.path.join(root, "active")
    out = []
    for name in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        folder = os.path.join(base, name)
        if not os.path.isdir(folder) or name.startswith((".", "_")):
            continue
        overview = read(os.path.join(folder, "overview.md"))
        plan = read(os.path.join(folder, "plan.md"))
        steps = re.findall(r"^\s*- \[([ xX])\] (.+)$", section(plan, "Steps"), re.M)
        todo = [t.strip() for mark, t in steps if mark == " " and filled(t)]
        out.append({
            "name": name,
            "meta": frontmatter(overview),
            "has_overview": bool(overview),
            "has_plan": bool(plan),
            "plan_bytes": len(plan.encode("utf-8")),
            "done_when": section(plan, "Done when"),
            "stopped": section(plan, "Where it stopped"),
            "waiting": section(plan, "Waiting on"),
            "steps_done": sum(1 for mark, t in steps if mark != " "),
            "steps_all": len(steps),
            "next": todo[0] if todo else "",
        })
    return out


def files(root=ROOT):
    """Every file that is, or would be, committed: relative paths with forward slashes."""
    if os.path.exists(os.path.join(root, ".git")):
        code, out = git("-c", "core.quotepath=off", "ls-files", "-co", "--exclude-standard", root=root)
        if code == 0:
            return sorted(p for p in set(out.splitlines()) if os.path.isfile(os.path.join(root, p)))
    found = []
    for cur, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__")]
        found += [os.path.relpath(os.path.join(cur, n), root).replace(os.sep, "/") for n in names]
    return sorted(found)


def setup_state(root=ROOT):
    """(finished date or None, [steps still open]) from setup/progress.md."""
    text = read(os.path.join(root, "setup", "progress.md"))
    m = re.search(r"^Finished:\s*(\S+)", text, re.M)
    return parse_date(m.group(1)) if m else None, re.findall(r"^- \[ \] (.+)$", text, re.M)


SECRETS = [
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("API key", re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}")),
    ("Google key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("AWS key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}")),
    ("Hugging Face token", re.compile(r"\bhf_[A-Za-z0-9]{30,}\b")),
]


def secrets_in(text):
    """[(line number, kind)]. Never the secret itself."""
    return [(n, kind) for n, line in enumerate(text.splitlines(), 1)
            for kind, pattern in SECRETS if pattern.search(line)]
