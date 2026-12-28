---
summary: Confirm that a setting, rule or script works by running it and looking at the result, because one that reads as correct can silently do nothing.
---

# Verify by running, not by reading

A permission rule, a hook or a setting can look right and have no effect. Reading it again will not show that. Running it will.

A safeguard that only seems to work is worse than a gap you know about, because nobody makes up for it.

## What to do

1. **Treat every new rule as unproven until you have seen it act.** For something that should refuse, try the thing it should refuse.
2. **Test on a stand-in.** Use a dummy file or a copy, never the thing you are protecting.
3. **Try the other routes.** A rule can block one tool from a folder while another tool still reaches it.
4. **Test again after an update.** The program that reads your settings can change what they mean.
5. **If you cannot test it, write "not tested".** Do not fill the gap with what probably happens.
6. **When two documents disagree about how something behaves, run it** instead of choosing the more convincing one.

## Example

A settings file says a private folder is blocked. Put a dummy file in a test folder with the same kind of rule, then ask for it by each route: open it, search it, print it from the command line. The rule covers the routes that refuse, and no others.
