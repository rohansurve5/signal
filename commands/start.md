---
description: Start with Signal. Turns your rough idea into a Signal brief, shows it, then routes it - plan (app-planner), design (/signal:design), build (signal-core + signal-flutter), check (/signal:scan).
argument-hint: <your rough idea, in your own words>
---

# Signal start

The owner's rough message:

<rough-message>
$ARGUMENTS
</rough-message>

Talk to the owner in the language they write in: Marathi, Hindi or English (Marathi and Hindi keep the English tech words people say: स्टेप, लाइन, permission, accept). Files you write (brief, recipe, plan) stay in English.

If the rough message above is empty, ask: "What do you want to build or change? Write it in your own words." Then stop.

## 1. Read the project (read-only)

Use the `signal-core` skill of this plugin for its Step 1 only: run its `detect_project.py` on the current folder and note the `type`. Change nothing yet. For `empty`, don't ask its question about a plan: this command makes the plan (Mode: Plan).

## 2. Rewrite the message as a Signal brief

Use only what the owner wrote. **Never guess.** Anything the message does not say goes under OPEN.

```
## Signal brief
- What: <one sentence>
- For whom: <who uses it, or OPEN>
- Project: <new app | existing <type from step 1>>
- Mode: <Plan (new app) | Quick fix | Build step | Debug | Release | Audit>
- Must have: <the few things the owner named>
- Screens: <the count and names the owner gave, e.g. "8: Welcome, Home, ...", or "not named">
- Not now: <what the owner left out, or "nothing named">
- Done when: <how it will be proven: tests, ./verify, the basic scan, a check on the phone>
- OPEN: <each question the message leaves open, one line each>
```

For a **new app** (type `empty`, or no app yet), also fill the app-planner recipe in the format of its `templates/recipe.md`, with every undecided field `OPEN`.

Show the brief (and the recipe) to the owner, then the route you will take in one line, for example
`Route: app-planner → /signal:design → signal-core + signal-flutter → /signal:scan`. Ask: **"Is this right? (yes / change something)"** and **stop until the owner says yes.**

## 3. Route (only after the owner's yes)

| Mode                           | Next                                                                                                                                                                                         |
| ------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Plan (new app)                 | Save the recipe as `app-plans/recipe.md`, then use the `app-planner` skill (the plan goes in `app-plans/` too). If the brief names a screen count, the recipe's `Screens asked for` line carries it, and the plan's MVP is exactly those screens (`check_plan.py --screens N`). No DESIGN.md is needed yet: without one, the plan's design section says `OPEN — set by /signal:design`. After the plan: tell the owner to run `/signal:design` (the `app-designer` skill) and stop. Build step 1 starts only after the design step. |
| Quick fix, Build step, Debug   | Use the `signal-core` skill (and `signal-flutter` when the type is `flutter`) for this one step, with its scope card and its Signal report.                                                    |
| Release, Audit                 | Use the `signal-core` skill in that mode.                                                                                                                                                    |

The full order for a new app: plan → `/signal:design` → build, one step at a time → `/signal:scan`.

After every build step, run the `basic-scan` skill of this plugin on the project and put its table in the Signal report. One step at a time: wait for the owner before the next step.
