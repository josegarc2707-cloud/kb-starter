# Knowledge base starter

A blank knowledge base that Claude Code runs with you. It is built for one job: **keeping your projects and goals clear for months**, so that any new conversation knows what you are doing, why, and what comes next.

It starts without any notes, only four short working lessons in `core/lessons/`. The first time you open it, Claude looks through the knowledge base you already have, proposes what is worth bringing over, interviews you about how you work, and adjusts itself to the answers.

---

## Set it up

**You need:** [Claude Code](https://code.claude.com) (terminal or desktop app), [Git](https://git-scm.com/downloads), [Python 3.9 or newer](https://www.python.org/downloads/), and a free GitHub account. It does not run in the ordinary Claude chat.

1. On this page, press **Use this template**, then **Create a new repository**. Choose **Private**: your notes will live there.
2. Copy your new repository to your computer, and open that folder in Claude Code.
   ```
   git clone https://github.com/YOUR-NAME/YOUR-REPO
   ```
3. Type: **Set up my base**

Setup can stop at any point. The next conversation carries on from the same step.

## What happens the first time

1. **It checks your copy is private.**
2. **It audits your current knowledge base.** Read-only: nothing in it is changed, moved or deleted. You name anything it must not open.
3. **It proposes what to bring over,** as a numbered list with reasons. You answer by number. Whatever stays behind is still in your old base.
4. **It interviews you,** one question at a time: what you want, where your projects stall, what it may do without asking.
5. **It adjusts itself,** and shows you the changes as your first pull request, which you approve on GitHub.
6. **It proves it works:** a fresh conversation has to pick up your project without you explaining it.

---

## Day to day

- **Open a conversation and say what you want to do.** It already knows where each project stopped.
- **"Where am I?"** shows every goal and project, with the next step of each.
- **"Start a project"**, **"pause this"** and **"this is done"** each have a short procedure.
- **"Review"** once a week, about ten minutes. It reminds you when one is due.
- **`STATUS.md`** shows the same picture on GitHub, from any phone or computer.

## What keeps projects clear

Every project being worked on must have a goal, a finish line, a next step and a note of where it stopped. A push that breaks this is refused. Projects that go quiet are named at the start of a conversation until you do the next step, make it smaller or pause them. After 30 days, a check tells you whether it held.

## What protects you

- **The guard** runs before every command and file action. It refuses to open `data/private/`, to merge for you, to publish, or to switch off the gate.
- **The gate** runs before every push. Notes land directly. Changes to how the base works wait in a pull request until you approve them. It refuses to push to a public repository.
- **Everything can be undone.** Finished work is archived, not deleted, and git keeps every version.

They stop mistakes. They are not a wall against someone who already controls your computer, and the gaps are listed in `ACTIONS.md`.

## When something breaks

It looks after itself. Each conversation starts with a check that puts back missing or damaged parts from history. What a script cannot fix, Claude repairs with a written procedure, and you approve the result. If a conversation ever starts without that check, type: **run the doctor**.

## Good to know

- **This is a one-time copy.** Your base does not receive later changes made here, and nothing you do is sent back.
- **It uses your Claude plan** like any other conversation. Setup is the largest single use.
- Licence: MIT.
