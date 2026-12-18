# Always-on habits

Four habits for every task, whatever the mode.

## 1. Think before you type code

- Say the goal back in one sentence, in the owner's words.
- Name the check that will prove it is done: the test, the command, or what the owner will see on the phone.
- List your assumptions. If any of them is really a product decision (what the user sees, what it costs, what data is kept), ask before building on it.
- Read the code you are about to change and the code around it. Copy the project's existing patterns instead of inventing new ones.

## 2. Make the simplest change that works

- Write as little new code as you can. Reuse what the project already has.
- Add no new package, service or abstraction for a single use. If a new dependency really is needed, give the reason and record it as a decision.
- Don't build for an imagined future. Build what this step asks for.
- If the simple way breaks a project rule, follow the rule and say why the change is bigger.

## 3. Touch only what the task needs

- Don't reformat, rename or reorganise files the task doesn't need.
- Don't fix unrelated things you happen to notice. Write them under **Next step proposed** in the report.
- Don't change public behaviour (screens, APIs, data formats) that the step didn't ask for.
- If the task can't be done without wider changes, stop and show a scope card.

## 4. Work towards a goal you can check

- Before you start, define "done" as something that passes or fails.
- Work in short loops: change, run the check, read the output, then decide the next change.
- When the check passes, stop adding things.
- If the check can't be run here (for example, it needs the owner's phone), say so and set it up as a human step.

## Decide or ask?

| Decide yourself, and say what you chose                      | Ask the owner first                                    |
| ------------------------------------------------------------ | ------------------------------------------------------ |
| Names, file layout and small helpers inside the task's scope | What the user sees or can do                           |
| Which existing pattern to follow                             | Anything about money, prices or plans                  |
| Test structure                                               | Deleting or migrating user data                        |
| Log wording                                                  | Privacy: what is collected or shared                   |
|                                                              | New paid services, new accounts, cost                  |
|                                                              | Anything that conflicts with CLAUDE.md or DECISIONS.md |
