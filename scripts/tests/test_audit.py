"""The audit of an old knowledge base: it changes nothing, and it never repeats a secret."""

import hashlib
import os

import lib
from sandbox import Sandbox

SECRET = "AKIA" + "ABCDEFGHIJKLMNOP"


class Audit(Sandbox):
    def old(self, path, text):
        lib.write(os.path.join(self.top, "old base", path), text)

    def fingerprint(self):
        out = {}
        for cur, _, names in os.walk(os.path.join(self.top, "old base")):
            for n in names:
                full = os.path.join(cur, n)
                with open(full, "rb") as f:
                    out[full] = (hashlib.sha1(f.read()).hexdigest(), os.path.getmtime(full))
        return out

    def test_audit(self):
        long = "The same long paragraph, kept in two places. " * 10
        self.old("CLAUDE.md", "# My rules\n")
        self.old("Projects/Garden/README.md", "# Garden guide\n\n- [ ] Draw the map\n- [x] Pick a name\n")
        self.old("Projects/Trip/notes.md", "# Trip\n\nNo plan here.\n")
        self.old("copies/a.md", long)
        self.old("copies/b.md", long)
        self.old("keys.md", f"aws: {SECRET}\n")
        self.old(".env", "PASSWORD=hunter2\n")
        self.old("health/diary.md", "# Do not open\n")
        self.old("node_modules/x/README.md", "# Not a note\n")
        before = self.fingerprint()
        r = self.run_base("audit", os.path.join(self.top, "old base"), "--skip", "health")
        self.assertEqual(r.returncode, 0, r.out)
        self.assertEqual(self.fingerprint(), before, "the audit changed the old base")
        self.assertIn("Projects/Garden: 1 files, 1 open and 1 ticked boxes", r.out)
        self.assertIn("- CLAUDE.md", r.out)
        self.assertIn("keys.md: AWS key", r.out)
        self.assertIn(".env: environment file", r.out)
        self.assertIn("copies/a.md = copies/b.md", r.out)
        for absent in (SECRET, "hunter2", "diary", "node_modules"):
            self.assertNotIn(absent, r.out)

    def test_it_will_not_audit_itself(self):
        self.assertEqual(self.run_base("audit", self.base).returncode, 2)
