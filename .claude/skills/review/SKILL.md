---
name: review
description: "The weekly review of goals and projects, with a monthly part that tests whether the base is still doing its job. Use when the start-up check says a review is due, or when the owner asks for a review, a check-in, or what they should work on."
---

# Review

About ten minutes. The owner decides; you bring the facts and a recommendation. Ask about one thing at a time.

## Weekly

1. Run `sh scripts/run.sh status`. Give the picture in a few lines: what moved, what did not, what is due.
2. **Check two plans against reality.** Pick two steps marked done and look at the thing itself. Plans drift towards sounding finished.
3. **For each quiet project, one question:** do the next step, make it smaller, or pause it? "I'll get to it" means the step is too big.
4. **Look at each goal's date.** If it will not be met, move the date or cut the work now, not on the day.
5. **Sort the inbox.** Each note goes into a project, becomes a seed, goes to `core/` by pull request, or goes to `archive/`.
6. **Waiting pull requests:** name each one, say what it does, and ask them to merge or close it.
7. Agree on the one thing that matters most this week. Make it the next step of its project.

Then add an entry to `reviews.md`, under the exact heading `## <date>: weekly`:

- What moved, and what did not
- What was decided
- The one thing for this week

Run build and check, then land it.

## Monthly: is the base doing its job?

Its job is to hold clear projects and goals for more than a month. When the 30-day check is due, do the weekly review and also:

1. Run `sh scripts/run.sh status --month`. It ends in HOLDING or SLIPPING, with reasons.
2. Ask: **in the last month, when did you have to explain something again that the base should have known?** Each answer is a file that was missing a fact. Fix it.
3. Ask: **what do you skip or work around?** Remove a rule nobody uses before adding a new one.
4. If it is slipping, choose one cause and one change. A change to how the base works goes by pull request. Write it in `decisions/log.md` with a date to look again.

Use the heading `## <date>: monthly`, and put the verdict on the first line.
