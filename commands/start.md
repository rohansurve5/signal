---
description: Start with Signal. Turns your rough idea into a Signal brief, shows it, then routes it - plan (app-planner), build (signal-core + signal-flutter), check (basic scan).
argument-hint: <your rough idea, in your own words>
---

# Signal start

The owner's rough message:

<rough-message>
$ARGUMENTS
</rough-message>

If the rough message above is empty, ask: "What do you want to build or change? Write it in your own words." Then stop.

## 1. Read the project (read-only)

Use the `signal-core` skill of this plugin for its Step 1 only: run its `detect_project.py` on the current folder and note the `type`. Change nothing yet.

## 2. Rewrite the message as a Signal brief

Use only what the owner wrote. **Never guess.** Anything the message does not say goes under OPEN.

```
## Signal brief
- What: <one sentence>
- For whom: <who uses it, or OPEN>
- Project: <new app | existing <type from step 1>>
- Mode: <Plan (new app) | Quick fix | Build step | Debug | Release | Audit>
- Must have: <the few things the owner named>
- Not now: <what the owner left out, or "nothing named">
- Done when: <how it will be proven: tests, ./verify, the basic scan, a check on the phone>
- OPEN: <each question the message leaves open, one line each>
```

For a **new app** (type `empty`, or no app yet), also fill the app-planner recipe in the format of its `templates/recipe.md`, with every undecided field `OPEN`.

Show the brief (and the recipe) to the owner, then the route you will take in one line, for example
`Route: app-planner → signal-core + signal-flutter → basic scan`. Ask: **"Is this right? (yes / change something)"** and **stop until the owner says yes.**

## 3. Route (only after the owner's yes)

| Mode                           | Next                                                                                                                                                                                         |
| ------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Plan (new app)                 | Save the recipe, then use the `app-planner` skill. It also needs a DESIGN.md: if there is none, ask the owner for one and stop. Never invent a design. After the plan: build step 1 below.  |
| Quick fix, Build step, Debug   | Use the `signal-core` skill (and `signal-flutter` when the type is `flutter`) for this one step, with its scope card and its Signal report.                                                    |
| Release, Audit                 | Use the `signal-core` skill in that mode.                                                                                                                                                    |

After every build step, run the `basic-scan` skill of this plugin on the project and put its table in the Signal report. One step at a time: wait for the owner before the next step.
