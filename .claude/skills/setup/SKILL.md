---
name: setup
description: "First run of this knowledge base. Audits the owner's existing knowledge base and proposes what to bring over, then interviews them and adjusts the base to how they work. Use when setup/progress.md has open steps, or when the owner says 'set up my base', 'start setup' or 'continue setup'."
---

# Setup

Two jobs, in this order: **audit their current base and propose what transfers**, then **interview them and fit this base to the answers**. `setup/progress.md` holds the steps. It can take several conversations.

**How to run it**

- Start by saying what is about to happen in three sentences, and which step you are on.
- One question at a time. Offer likely answers when you have them; accept "skip".
- After each step: tick it in `setup/progress.md`, note anything the next session needs, commit, push. A conversation that ends early must lose nothing.
- Match their comfort with git. If they are new to it, do the git work yourself and explain only the pull request.

---

## Step 1. A private copy

Run `git remote get-url origin`, then `sh scripts/run.sh doctor --fix`.

- **Origin is their own repository:** ask GitHub whether it is private, with `gh repo view --json visibility,viewerPermission` if `gh` is there. Otherwise ask them to look for the word "Private" beside the repository's name. If it is public, give them the way to change it: Settings, General, Danger Zone, Change visibility.
- **Origin is the starter they copied from, or there is none:** they need a repository of their own. With their yes: `git remote remove origin`, then `gh repo create <name> --private --source . --push`. Without `gh`, walk them through creating an empty private one on github.com and add it as origin.

Go no further until it is private. Everything after this writes personal notes.

## Step 2. Audit the old base

Ask two things first: **where is it**, and **is there anything in it I must not open**. Then follow [audit.md](audit.md).

## Step 3. The transfer proposal

Write `setup/transfer-proposal.md` as [audit.md](audit.md) describes, and show it in the chat. They answer by number. Copy nothing yet: the interview often changes what matters.

## Step 4. The interview

Follow [interview.md](interview.md). Save each answer to `setup/interview.md` as soon as it is given.

## Step 5. Goals and projects

1. Write their goals in `GOALS.md`, in their words. Read them back and get a yes.
2. Go over the proposal once more in the light of the interview. Settle what changed.
3. Use the `project` skill for each approved project, up to the limit. Others become seeds.
4. Copy the approved files. Copy, never move, and leave the old base as it is. Take the summary line and links with you.
5. Run `sh scripts/run.sh check`, then land it.

## Step 6. Fit the base to them

On a branch of its own, using the table in [interview.md](interview.md):

1. Write `core/how-i-work.md` (one page, with a `summary:` at the top) and the approved lasting knowledge.
2. Ask what to call them; do not take a name from the computer. Set it and their numbers in `scripts/policy.json`. Add the folders they protected, then run `sh scripts/run.sh doctor --fix`, which adds the matching rules.
3. Adjust `ACTIONS.md` and, only where an answer contradicts it, `CLAUDE.md`. The guard will ask them before some of these edits; tell them that is expected.
4. Run `sh scripts/run.sh test`. Push the branch and give them the link.

This is their first pull request, so explain it: what it changes, that nothing is in force until they press Merge, and how to undo it later. Wait for the merge, then `git switch main` and `git pull --rebase origin main`.

`README.md` still describes the starter. Rewrite it as their front page: what this base is for, their goals, what to type, how to undo.

## Step 7. Prove it

Ask them to open a **new** conversation and type only: *Where was I with <project>?* It passes if the answer has the right next step and they had to explain nothing. If it fails, find which file lacked the fact, fix that file, and try again.

Then write today's date after `Finished:` in `setup/progress.md`, land it, and tell them what happens now: a reminder when a review is due, and a check at 30 days.
