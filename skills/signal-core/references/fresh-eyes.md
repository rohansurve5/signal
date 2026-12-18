# Fresh eyes

Whoever wrote a change is the worst person to judge it. For risky changes, a separate reviewer with **no context** tries to break the change before you report it as done.

## When it is required

The change touches any of these:

- **money**: prices, totals, tax, currency, rounding, discounts;
- **auth**: login, sessions, tokens, roles, who can see or change what;
- **personal data**: collecting, storing, sharing or deleting it, backups, exports;
- **migrations**: database schema, stored formats, data moved between versions;
- **payments**: checkout, subscriptions, in-app purchases, refunds;
- **webhooks**: signature checks, duplicate deliveries, retries, ordering.

For other changes it is optional. Use it when you're unsure, or when the owner asks.

## How to run it

1. Finish the change and get your own proof gate green first.
2. Start a **separate subagent** (the Agent tool) with a fresh context. Give it only:
   - the diff (`git diff <base>`) or the list of changed files;
   - one sentence on what the change is meant to do;
   - which risky areas it touches (from the list above);
   - the project's relevant rules from CLAUDE.md and DECISIONS.md.
3. **Don't** give it your reasoning, your doubts, or your opinion that it's fine. That anchors it.
4. Ask it to find concrete ways the change breaks. For each one: the input or steps, what happens, and what should happen.
5. **Check every finding yourself.** Write a test or a reproduction:
   - **Confirmed**: fix it, keep the test, and re-run the proof gate.
   - **Not reproducible**: say what you tried.
   - **Out of scope**: list it under Next step proposed.
6. In the Signal report, list each finding with its result.

## Brief to give the reviewer

> You are reviewing a code change you did not write. Your only job is to find ways it is wrong.
> What it should do: <one sentence>. Risky areas: <list>. Project rules that apply: <short list>.
> Read the diff and the code around it. Look for wrong results, missing checks, data loss, money errors, people seeing data that isn't theirs, failures that repeat, and edge cases (empty, zero, negative, very large, duplicate, out of order, offline, two devices).
> For each problem give: file and line, the input or steps, what happens, what should happen, and how sure you are (sure / likely / possible).
> Don't fix anything. Don't praise the code. If you find nothing, say what you checked.

## Things a reviewer often catches

- Rounding done on each line instead of on the total, or floating-point money.
- A webhook that is marked handled before the handling succeeds, so a failure is lost.
- An access check that tests "logged in" but not "owns this record".
- A migration that works on an empty database but not on one with old data.
- Duplicate events (two taps, two deliveries) creating two records.
- Errors swallowed on the way to the user, so the screen says "saved" when nothing was saved.

## If no subagent is available

Ask the owner to open a new Claude Code session and paste the brief above with the diff. Their findings come back as a human step. Until then, the risky claim stays **Not proven**.
