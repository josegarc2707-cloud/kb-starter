"""Take stock of an existing knowledge base, without changing anything in it.

    sh scripts/run.sh audit "/path/to/old/base" [--skip "folder name"] [--full]

It reads names, sizes, dates, checklists and headings, so Claude can decide what is worth
opening instead of reading everything. It names files that look like they hold a password or
key, and never prints the secret. The judgement is in the setup skill.
"""

import argparse
import collections
import datetime
import hashlib
import os
import re
import sys

import lib

IGNORE = {".git", "node_modules", ".venv", "venv", "__pycache__", ".trash", ".Trash", "dist", "build", ".next", ".cache"}
TEXT = {".md", ".markdown", ".txt", ".org", ".csv", ".json", ".yaml", ".yml", ".toml", ".py", ".js", ".ts", ".sh", ".html"}
AGENT = re.compile(r"(^|/)(CLAUDE(\.local)?\.md|AGENTS\.md|GEMINI\.md|\.cursorrules|\.mcp\.json|"
                   r"\.claude/settings(\.local)?\.json|(\.claude/)?(skills/.+/SKILL|commands/.+|agents/.+)\.md)$")
PROJECT_FILES = {"readme.md", "overview.md", "plan.md", "todo.md", "tasks.md", "roadmap.md", "project.md", "index.md", "status.md"}


def git_dates(source):
    """{path: last commit date}. File dates lie after a clone or a sync; git's do not."""
    code, out = lib.git("-c", "core.quotepath=off", "log", "--format=@%cs", "--name-only", root=source, timeout=120)
    dates, day = {}, None
    for line in out.splitlines() if code == 0 else []:
        if re.fullmatch(r"@\d{4}-\d{2}-\d{2}", line):
            day = lib.parse_date(line[1:])
        elif line:
            dates.setdefault(line, day)
    return dates


def survey(source, skip=()):
    dates, found = git_dates(source), []
    skip = {s.strip("/\\").lower() for s in skip}
    for cur, dirs, names in os.walk(source, followlinks=False):
        rel_dir = os.path.relpath(cur, source).replace(os.sep, "/")
        dirs[:] = sorted(d for d in dirs if d not in IGNORE and d.lower() not in skip
                         and f"{rel_dir}/{d}".replace("./", "", 1).lower() not in skip)
        for name in sorted(names):
            full = os.path.join(cur, name)
            rel = os.path.relpath(full, source).replace(os.sep, "/")
            if name.lower() in skip or rel.lower() in skip or os.path.islink(full):
                continue
            try:
                info = os.stat(full)
            except OSError:
                continue
            item = {"path": rel, "bytes": info.st_size, "kind": os.path.splitext(name)[1].lower() or name,
                    "date": dates.get(rel) or datetime.date.fromtimestamp(info.st_mtime),
                    "open": 0, "closed": 0, "secrets": [], "title": "", "hash": ""}
            if name == ".env" or name.startswith(".env."):
                item["secrets"] = [(0, "environment file")]
            elif item["kind"] in TEXT and info.st_size < 2000000:
                text = lib.read(full)
                item["open"] = len(re.findall(r"^\s*[-*] \[ \] ", text, re.M))
                item["closed"] = len(re.findall(r"^\s*[-*] \[[xX]\] ", text, re.M))
                item["secrets"] = lib.secrets_in(text)
                heading = re.search(r"^# (.+)$", text, re.M)
                item["title"] = heading.group(1).strip()[:80] if heading else ""
                item["hash"] = hashlib.sha1(" ".join(text.split()).encode()).hexdigest() if len(text) > 200 else ""
            found.append(item)
    return found


def candidates(found):
    """Folders that look like a project: a plan-like file, or a checklist."""
    folders = collections.defaultdict(list)
    for f in found:
        folder = os.path.dirname(f["path"])
        if folder and not AGENT.search(f["path"]):
            folders[folder].append(f)
    out = []
    for folder, items in folders.items():
        named = [i for i in items if os.path.basename(i["path"]).lower() in PROJECT_FILES]
        opened, closed = sum(i["open"] for i in items), sum(i["closed"] for i in items)
        if named or opened + closed:
            out.append((max(i["date"] for i in items), folder, len(items), opened, closed, bool(named)))
    return sorted(out, reverse=True)


def report(source, found, full=False):
    now = lib.today()
    out = [f"Source: {source}",
           f"{len(found)} files, {sum(f['bytes'] for f in found) / 1e6:.1f} MB. "
           + ", ".join(f"{n} {k}" for k, n in collections.Counter(f["kind"] for f in found).most_common(8))]
    ages = collections.Counter("last 30 days" if (now - f["date"]).days <= 30 else "1 to 6 months" if (now - f["date"]).days <= 182
                               else "6 to 12 months" if (now - f["date"]).days <= 365 else "over a year" for f in found)
    out.append("Last changed: " + ", ".join(f"{ages[k]} {k}" for k in ("last 30 days", "1 to 6 months", "6 to 12 months", "over a year") if ages[k]))

    def part(title, rows, limit):
        shown = rows if full else rows[:limit]
        out.extend(["", f"{title} ({len(rows)})"] + [f"- {r}" for r in shown])
        if len(rows) > len(shown):
            out.append(f"- and {len(rows) - len(shown)} more (--full shows all)")

    tops = collections.defaultdict(list)
    for f in found:
        tops[f["path"].split("/")[0] + "/" if "/" in f["path"] else "(top level)"].append(f)
    part("FOLDERS", [f"{t}: {len(i)} files, last changed {max(x['date'] for x in i)}"
                     for t, i in sorted(tops.items(), key=lambda kv: max(x["date"] for x in kv[1]), reverse=True)], 30)
    part("LOOKS LIKE A PROJECT, newest first", [f"{folder}: {n} files, {o} open and {c} ticked boxes, last changed {d}"
                                                + ("" if named else " (only a checklist)")
                                                for d, folder, n, o, c, named in candidates(found)], 30)
    part("INSTRUCTIONS FOR AGENTS, already written", [f["path"] for f in found if AGENT.search(f["path"])], 40)
    part("MAY HOLD A SECRET: do not open, do not copy", [f"{f['path']}: {', '.join(sorted({k for _, k in f['secrets']}))}"
                                                       for f in found if f["secrets"]], 100)
    same = collections.defaultdict(list)
    for f in found:
        if f["hash"]:
            same[f["hash"]].append(f["path"])
    part("SAME TEXT TWICE", [" = ".join(v) for v in same.values() if len(v) > 1], 15)
    part("LARGE FILES, over 5 MB", [f"{f['path']}: {f['bytes'] / 1e6:.0f} MB" for f in found if f["bytes"] > 5e6], 15)
    part("NOTES, newest first", [f"{f['path']} ({f['date']}){': ' + f['title'] if f['title'] else ''}"
                                 for f in sorted(found, key=lambda f: f["date"], reverse=True)
                                 if f["kind"] in (".md", ".markdown", ".txt", ".org")], 60)
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("source")
    ap.add_argument("--skip", action="append", default=[], help="a file or folder never to open; repeat for more")
    ap.add_argument("--full", action="store_true")
    a = ap.parse_args()
    source = os.path.abspath(os.path.expanduser(a.source))
    if not os.path.isdir(source):
        print(f"No such folder: {source}")
        return 2
    if os.path.realpath(source) == os.path.realpath(lib.ROOT):
        print("That is this base. Give the path of the old one.")
        return 2
    print(report(source, survey(source, a.skip), a.full))
    return 0


if __name__ == "__main__":
    sys.exit(main())
