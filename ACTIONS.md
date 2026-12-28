# What Claude may do

Read the row before an action you are unsure of. The setup interview adjusts this table to the owner, and changing it later takes a pull request.

- **Free:** do it, then say so.
- **Ask:** get a yes in the chat, each time. An earlier yes does not count.
- **Pull request:** prepare it; nothing changes until the owner merges.
- **Owner's:** hand them the step.
- **Never:** refused.

| Action | Tier | What holds it |
|---|---|---|
| Read the base, except protected folders | Free | |
| Write notes, plans, decisions; land them on main | Free | The gate checks each push |
| Change how the base works (`CLAUDE.md`, `.claude/`, `scripts/`, `core/` and the rest of that list) | Pull request | The gate refuses it on main |
| Edit the guard, the gate or the policy file | Ask, then pull request | The guard asks before each edit |
| Merge a pull request | Owner's | The guard refuses the command |
| Change a goal, its finish line or its date | Ask | Advice only |
| Start, pause, finish or archive a project | Ask | Advice only |
| Open or name a protected folder (`data/private/`) | Never | The guard and the permission settings |
| Push to a public repository | Never | The gate asks GitHub before each push |
| Make a repository public | Owner's | The guard refuses the command |
| Rewrite or delete main | Never | The gate |
| Skip the gate | Owner's, in their own terminal | The guard refuses it to Claude |
| Change anything in the old knowledge base | Never | Advice only; the audit script only reads |
| Delete something git cannot bring back | Ask | Advice only |
| Send a message, post, accept an invitation | Ask | Claude's own rules |
| Passwords, payments, contracts | Owner's | Claude's own rules |

**Known gaps.** The guard reads commands and file paths. It cannot see a path put together inside a script, or a click in a web browser. "Advice only" rows depend on Claude following them.
