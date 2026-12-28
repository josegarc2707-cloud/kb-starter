"""The gate on main, tested by really pushing to a pretend GitHub."""

import os
import unittest
from unittest import mock

import gate
from sandbox import Sandbox


class Gate(Sandbox):
    def setUp(self):
        super().setUp()
        self.origin()

    def push(self, *args):
        r = self.git("push", *args, ok=False)
        return r.returncode == 0, r.stderr

    def refused(self, *args, because):
        landed, said = self.push(*args)
        self.assertFalse(landed, f"the gate let through: git push {' '.join(args)}")
        self.assertIn(because, said)

    def test_content_lands(self):
        self.project()
        self.commit()
        landed, said = self.push("origin", "HEAD:main")
        self.assertTrue(landed, said)

    def test_a_copy_made_on_windows_can_still_push(self):
        """There the gate arrives without its executable mark. Repairing that must not look like a change."""
        self.git("update-index", "--chmod=-x", "scripts/git-hooks/pre-push")
        self.git("commit", "-qm", "as a Windows computer saves it", "--allow-empty")
        os.chmod(os.path.join(self.base, "scripts/git-hooks/pre-push"), 0o644)
        self.git("-c", "core.hooksPath=none", "push", "-q", "origin", "HEAD:main")
        self.run_base("doctor", "--fix")
        self.project()
        self.commit()
        landed, said = self.push("origin", "HEAD:main")
        self.assertTrue(landed, said)
        self.put("CLAUDE.md", "changed\n")
        self.commit()
        self.refused("origin", "HEAD:main", because="CLAUDE.md")

    def test_structure_needs_a_pull_request(self):
        self.put("CLAUDE.md", self.get("CLAUDE.md") + "\nOne more rule.\n")
        self.commit()
        self.refused("origin", "HEAD:main", because="CLAUDE.md")
        landed, said = self.push("origin", "HEAD:claude/one-more-rule")
        self.assertTrue(landed, said)

    def test_moving_a_script_away_is_structure_too(self):
        self.git("mv", "scripts/audit.py", "archive/audit.py")
        self.commit()
        self.refused("origin", "HEAD:main", because="scripts/audit.py")

    def test_history_is_kept(self):
        self.git("commit", "--amend", "-qm", "rewritten")
        self.refused("--force", "origin", "HEAD:main", because="rewrite")
        self.refused("origin", ":main", because="delete")

    def test_a_push_may_not_add_an_error(self):
        self.project(steps="- [x] Everything")
        self.commit()
        self.refused("origin", "HEAD:main", because="no open step")

    def test_a_secret_may_not_leave(self):
        self.put("active/_inbox/note.md", "key: AKIA" + "ABCDEFGHIJKLMNOP\n")
        self.commit()
        self.refused("origin", "HEAD:main", because="AWS key")

    def test_an_error_that_was_already_there_does_not_block(self):
        self.project(steps="- [x] Everything")
        self.commit()
        self.git("-c", "core.hooksPath=none", "push", "-q", "origin", "HEAD:main")
        self.put("active/_inbox/note.md", "an ordinary note\n")
        self.commit()
        landed, said = self.push("origin", "HEAD:main")
        self.assertTrue(landed, said)


class Public(unittest.TestCase):
    UPDATE = [("a" * 40, "refs/heads/claude/x", "0" * 40)]

    def test_nothing_is_pushed_to_a_public_repository(self):
        with mock.patch.object(gate, "visibility", return_value="public"), \
             mock.patch.object(gate.lib, "policy", return_value=dict(gate.lib.DEFAULT_POLICY)):
            self.assertIn("PUBLIC", gate.refusal("https://github.com/me/base.git", self.UPDATE))
        with mock.patch.object(gate, "visibility", return_value="private"):
            self.assertIsNone(gate.refusal("https://github.com/me/base.git", self.UPDATE))

    def test_every_way_to_write_the_address(self):
        asked = []

        def answer(request, timeout):
            asked.append(request.full_url)
            raise gate.urllib.error.HTTPError(request.full_url, 404, "", {}, None)

        with mock.patch.object(gate.urllib.request, "urlopen", answer):
            for url in ("https://github.com/me/base.git", "https://github.com/me/base", "git@github.com:me/base.git",
                        "ssh://git@github.com/me/base.git"):
                self.assertEqual(gate.visibility(url), "private")
        self.assertEqual(set(asked), {"https://api.github.com/repos/me/base"})
        self.assertEqual(gate.visibility(os.path.join("some", "folder")), "unknown")
