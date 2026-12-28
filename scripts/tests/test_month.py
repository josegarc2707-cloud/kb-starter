"""Does it hold clear projects and goals for more than a month?

These live through 45 days with a changed calendar and backdated commits. They show that the
mechanism holds: status stays right, neglect is named, files do not grow. They cannot show
that a person keeps using it. `status --month` measures that on the real base.
"""

import datetime
import json

import check
from sandbox import PLAN, Sandbox

START = datetime.date(2030, 1, 1)


def day(n):
    return str(START + datetime.timedelta(days=n))


class Month(Sandbox):
    def session(self, n, **extra):
        return self.hook("session_start", source="startup", session_id=f"day{n}", env={"KB_TODAY": day(n)}, **extra).out

    def work(self, n, total=30):
        steps = "\n".join(f"- [{'x' if i <= n // 2 else ' '}] Step {i}" for i in range(1, total + 1))
        self.put("active/guide/plan.md", PLAN.format(steps=steps, stopped=f"Finished step {n // 2} on day {n}."))
        self.commit(f"day {n}", date=day(n))

    def review(self, n, kind="weekly"):
        self.put("reviews.md", self.get("reviews.md") + f"\n## {day(n)}: {kind}\n\n- Fine.\n")
        self.commit("review", date=day(n))

    def begin(self, by=60):
        self.origin()
        self.project(by=day(by))
        self.setup_done(day(0))
        self.commit("setup done", date=day(0))

    def test_forty_five_days_of_use(self):
        self.begin()
        sizes = []
        for n in range(2, 46, 2):
            self.work(n)
            if n % 7 in (0, 1):
                self.review(n, "monthly" if n >= 30 else "weekly")
            said = self.session(n + 1)
            # A new session gets the right next step and the last stopping point, unasked.
            self.assertIn(f"Next: Step {n // 2 + 1}\n", said)
            self.assertIn(f"Finished step {n // 2} on day {n}.", said)
            self.assertIn("BASE HEALTH: good.", said)
            sizes.append(len(said))
        self.assertLess(max(sizes), min(sizes) + 600, "what a session has to read keeps growing")
        r = self.run_base("status", "--month", KB_TODAY=day(45))
        self.assertIn("HOLDING", r.out)
        self.assertEqual(r.returncode, 0)

    def test_neglect_is_named_and_the_month_fails(self):
        self.begin(by=20)
        self.assertNotIn("quiet", self.session(9))
        said = self.session(33)
        for part in ("quiet since", "was due", "review is due", "30-day check"):
            self.assertIn(part, said)
        r = self.run_base("status", "--month", KB_TODAY=day(33))
        self.assertIn("SLIPPING", r.out)
        self.assertEqual(r.returncode, 1)

    def test_a_paused_project_is_left_in_peace(self):
        self.begin()
        self.project(status="paused", more="resume_when: spring\n", by=day(60))
        self.commit("paused", date=day(1))
        self.assertNotIn("quiet since", self.session(33))

    def test_the_plan_must_say_where_it_stopped(self):
        self.project()
        self.commit()
        self.hook("session_start", source="startup", session_id="s")
        self.assertEqual(self.hook("stop_check", session_id="s").stdout, b"")
        self.put("active/guide/draft.md", "---\nsummary: page one\n---\n")
        self.assertEqual(json.loads(self.hook("stop_check", session_id="s").stdout)["decision"], "block")
        self.assertEqual(self.hook("stop_check", session_id="s").stdout, b"", "it speaks up once, not every turn")

    def test_no_reminder_when_the_plan_was_updated(self):
        self.project()
        self.commit()
        self.hook("session_start", source="startup", session_id="s")
        self.put("active/guide/draft.md", "---\nsummary: page one\n---\n")
        self.put("active/guide/plan.md", PLAN.format(steps="- [ ] Page two", stopped="Page one is drafted."))
        self.assertEqual(self.hook("stop_check", session_id="s").stdout, b"")


class Check(Sandbox):
    def errors(self):
        self.run_base("build")
        return [f"{path} {message}" for level, path, message in check.problems(self.base) if level == "error"]

    def test_what_a_growing_project_must_have(self):
        self.project()
        self.assertEqual(self.errors(), [])
        for broken, expected in (
                (dict(steps="- [x] Everything"), "no open step"),
                (dict(steps="- [ ] <The next step>"), "no open step"),
                (dict(stopped=""), "Where it stopped"),
                (dict(status="paused"), "resume_when"),
                (dict(status="someday"), "needs a status"),
                (dict(by="soon"), "needs 'By'")):
            self.project(**broken)
            self.assertIn(expected, " ".join(self.errors()), broken)
        self.project()
        self.put("GOALS.md", "# Goals\n")
        self.assertIn("needs goal", " ".join(self.errors()))

    def test_a_plan_cannot_swell(self):
        self.project(stopped="Another dated paragraph. " * 600)
        self.assertIn("plan-history.md", " ".join(self.errors()))
