"""The base repairs itself: break one thing at a time, start a session, look again."""

import os

import heal
from sandbox import Sandbox


class Repair(Sandbox):
    def start(self, **call):
        return self.hook("session_start", source="startup", session_id="s1", **call).out

    def test_each_vital_file_comes_back(self):
        # run.sh and session_start.py start the repair, so they are covered separately below.
        for rel in heal.VITAL:
            if rel in ("scripts/run.sh", ".claude/hooks/session_start.py"):
                continue
            good = self.get(rel)
            os.remove(os.path.join(self.base, rel))
            said = self.start()
            self.assertEqual(self.get(rel), good, f"{rel} did not come back\n{said}")
            self.assertIn(rel, said)

    def test_damage_is_replaced_by_the_last_good_version(self):
        good = self.get("scripts/lib.py")
        self.put("scripts/lib.py", "def broken(:\n")
        self.commit("a broken script was committed")
        self.assertIn("REPAIRED JUST NOW", self.start())
        self.assertEqual(self.get("scripts/lib.py"), good)

    def test_a_guard_that_does_nothing_is_noticed(self):
        good = self.get(".claude/hooks/guard.py")
        self.put(".claude/hooks/guard.py", "print('')\n")
        self.commit("the guard was hollowed out")
        self.assertIn("let through something it must refuse", self.start())
        self.assertEqual(self.get(".claude/hooks/guard.py"), good)

    def test_a_working_change_is_left_alone(self):
        changed = self.get("scripts/status.py") + "\n# the owner's own addition\n"
        self.put("scripts/status.py", changed)
        self.start()
        self.assertEqual(self.get("scripts/status.py"), changed)

    def test_the_gate_is_switched_back_on(self):
        self.origin()
        self.git("config", "--unset", "core.hooksPath")
        self.assertIn("Switched on the gate on main", self.start())

    def test_a_copy_that_fell_behind_catches_up(self):
        self.origin()
        other = os.path.join(self.top, "laptop")
        self.git("clone", "-q", os.path.join(self.top, "origin.git"), other, cwd=self.top)
        with open(os.path.join(other, "active", "_inbox", "from-laptop.md"), "w") as f:
            f.write("a note\n")
        self.git("add", "-A", cwd=other)
        self.git("commit", "-qm", "note", cwd=other)
        self.git("push", "-q", "origin", "HEAD:main", cwd=other)
        self.assertIn("Brought in 1 newer commits", self.start())
        self.assertTrue(os.path.isfile(os.path.join(self.base, "active", "_inbox", "from-laptop.md")))

    def test_unsaved_work_is_never_overwritten_by_catching_up(self):
        self.origin()
        self.put("active/_inbox/mine.md", "not committed yet\n")
        self.start()
        self.assertEqual(self.get("active/_inbox/mine.md"), "not committed yet\n")

    def test_a_folder_inside_another_repository_leaves_that_one_alone(self):
        os.rename(os.path.join(self.base, ".git"), os.path.join(self.top, "gone"))
        self.git("init", "-q", cwd=self.top)
        self.assertIn("not its own git repository", self.start())
        self.assertNotEqual(self.git("config", "core.hooksPath", cwd=self.top, ok=False).returncode, 0)

    def test_a_crashing_start_says_so(self):
        self.put(".claude/hooks/session_start.py", "raise RuntimeError('no')\n")
        self.assertIn("doctor --fix", self.start())

    def test_missing_start_and_stop_hooks_are_put_back_by_the_doctor(self):
        good = self.get(".claude/hooks/session_start.py")
        os.remove(os.path.join(self.base, ".claude/hooks/session_start.py"))
        self.run_base("doctor", "--fix")
        self.assertEqual(self.get(".claude/hooks/session_start.py"), good)
