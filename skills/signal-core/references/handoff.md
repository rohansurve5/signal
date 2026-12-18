# Handoff

When a session can't finish, the next one should continue without the owner explaining anything again.

## When to write it

- The context window is getting full, or the session has been summarised once already.
- A usage or rate limit warning appears.
- The owner says they are stopping for now.
- Work must pause midway through a step (waiting on the owner, a failing check you can't solve yet).

Write it **before** you run out, while you still remember the details. Late handoffs miss the important parts.

## Where

`HANDOFF.md` in the project root. Add `/HANDOFF.md` (with the leading slash) to `.gitignore`: it is session state, not project history. Without the slash, Macs (which ignore letter case) also hide any `handoff.md` deeper in the repo. Each session that ends mid-task replaces it.

## What goes in it (keep it under about 80 lines)

```markdown
# Handoff: <date and time>

## Goal

<the step being built, in one sentence, and where the plan for it lives>

## Done and proven

- <claim> | proof: <command and result>

## Done but not proven

- <claim> | missing proof: <what to run or check>

## In progress

- <file and function/screen> | <what was being changed and why> | <state: compiles? tests?>

## Next 3 actions

1. <exact action>
2. ...
3. ...

## Decisions made this session

- <decision> | <reason> | recorded in DECISIONS.md? yes/no

## Waiting on the owner

- <question or human step>

## Git state

- branch: <name> · uncommitted files: <n> · unpushed commits: <n> · last commit: <hash subject>

## Watch out

- <traps found: flaky test, slow command, odd config>

## How to resume

- Read this file, then CLAUDE.md. Run `./verify` and `git status` first.
```

## Tell the owner

In plain words, in the same message:

> I've saved where we are in HANDOFF.md. Start a new Claude Code session in this project and say: **"continue from HANDOFF.md"**.

## The next session

1. Read `HANDOFF.md` and CLAUDE.md.
2. Treat everything in the handoff as _Claude says_. Re-check git state and run `./verify` before you trust it.
3. If the facts don't match (other commits, failing tests), tell the owner before continuing.
4. When the step is finished, delete the handoff content or replace it with the next one, so an old handoff never misleads a later session.
