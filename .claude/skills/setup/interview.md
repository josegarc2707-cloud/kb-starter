# The interview

Ten questions, one at a time, about 20 minutes. Use the audit: a question that quotes their own base gets a better answer than a general one. If the audit already answered one, state it and ask whether it is right.

Ask a follow-up when an answer is vague ("be more organized": what would you see that you do not see now?). Do not argue with an answer. Save each to `setup/interview.md` in their words before asking the next.

## The questions

1. **What do you want to be true three months from now that is not true today?** Up to three things. For each: how would we both know it happened, and by when?
2. **Which two or three projects come first, and what does finished look like for each?** Offer the live ones from the audit.
3. **Think of the last project that stalled. What happened?** Too many at once, lost the thread, no clear next step, lost interest, waiting on someone?
4. **How often do you want to be told where things stand?** Every conversation, weekly, or only when you ask? After how many quiet days should I bring a project up?
5. **What may I do without asking, and what must I always ask about?** Read out the "Free" rows of `ACTIONS.md` and ask which are wrong for them.
6. **Is there anything I should never open, or that must never reach GitHub?** Money, health, work under a contract, other people's details.
7. **Where will you use this?** Terminal, desktop app, web, phone? One computer or several?
8. **How comfortable are you with git and pull requests?** Often, a little, never?
9. **How should I talk to you?** The default is neutral, direct and without praise. Short or detailed? Text, lists, pictures? Should I explain as I go, or only when asked?
10. **What has annoyed you about AI assistants, or about your current base?** What did it get wrong more than once?

Close with: **What should I have asked?**

## What each answer changes

| Answer | Where it goes |
|---|---|
| 1 | `GOALS.md` |
| 2 | `active/<project>/`; more than the limit become seeds |
| 3 | Too many at once: lower `max_growing_projects`. Lost the thread: ask for a fuller "Where it stopped". No next step: smaller steps. Waiting on people: use "Waiting on" and raise it at reviews. Lost interest: a shorter `quiet_after_days`, and pausing without guilt |
| 4 | `review_every_days` and `quiet_after_days` in `scripts/policy.json` |
| 5 | The tiers in `ACTIONS.md`. A row that must hold whatever happens needs a rule in the guard, not a sentence |
| 6 | `protected_folders` (inside this base) and `protected_paths` (anywhere on the computer) in `scripts/policy.json` |
| 7 | Several computers: note in `CLAUDE.md` that a session ends with a push. Web or phone: test the start-up check there before relying on it |
| 8 | `core/how-i-work.md`: how much git to explain |
| 9 | `core/how-i-work.md`, and the tone line in `CLAUDE.md` if they want another tone |
| 10 | A rule in `core/how-i-work.md`, each with the example they gave |

`core/how-i-work.md` is one page about them: what they want, how they work, how to talk to them, what to avoid. Show it to them and ask what is wrong with it before it goes in the pull request.
