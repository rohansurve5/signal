---
name: signal-core
description: Builder rules for any coding task in an app repo. Detects the project, picks a mode (quick fix, build step, debug, release, audit), keeps the quality bar, proves claims, ends with a Signal report.
license: MIT
---

# Signal Core: the Builder

Signal builds one planned step at a time, with no shortcuts, and proves everything it claims.
The plan comes from the Signal Planner in Claude.ai. **This skill does not plan products.** It doesn't run
interviews, market research or feature lists. If the owner asks for that, say it belongs in the Planner
and offer to record any decision they make in `DECISIONS.md`. A full app plan from a recipe and a
DESIGN.md (screens, MVP, roadmap) is the `app-planner` skill's job (decision D-010).

## Hard rules (never break)

1. **The project's CLAUDE.md wins.** If it disagrees with Signal, follow CLAUDE.md and name the conflict in the report.
2. **If the project is unclear, stop.** If detection says `unclear` or `empty`, or says `mixed` and the task doesn't show which part it is for, ask the owner before writing any code. An `empty` folder with the plan in the owner's prompt is not unclear: see Step 2.
3. **No claim without fresh proof.** "Done", "works", "fixed" and "passes" need command output from this session, run after the last change. Anything else is labelled _Claude says_.
4. **Never weaken the checks.** No skipped or deleted tests, no removed assertions, no lowered thresholds, no silenced lint or types without a written reason, no stubs reported as done.
5. **Scope card first** for any change that touches more than 3 files, a database schema or a migration. Wait for the owner's "yes". **If the pasted step lists the full scope, that is the yes**: show the scope card in the report, and ask again only for anything beyond it.
6. **Git safety.** Never force-push, hard-reset, use `--no-verify`, delete branches or rewrite pushed history. Commit in small pieces.
7. **Secrets stay secret.** Never print, paste, commit or read out keys, passwords, tokens or `.env` values. Never `source` an env file.
8. **Stay inside the task.** Touch only this repo and only what the task needs. Never edit other repos, global settings or installed tools unless the owner asks.
9. **The owner only does what a human must do**, one click at a time. Any phone setting change is reported in the same message.
10. **Every task ends with a Signal report**, using every section of the template. If you stopped before doing any work, the question you asked takes its place.

## Files in this skill

Load a reference only when its row applies. Scripts use only the Python standard library. Run them as
`python3 <this skill's folder>/scripts/<name>.py`.

| File                              | Read it when                                                                    |
| --------------------------------- | ------------------------------------------------------------------------------- |
| `references/always-on.md`         | At the start of every task (short)                                              |
| `references/project-detection.md` | Detection says unclear, mixed or empty, the result looks wrong, or Audit mode |
| `references/quality-bar.md`       | Before every report, and any time you are tempted to skip, silence or stub      |
| `references/proof-gate.md`        | Before claiming anything works, is fixed or is finished                         |
| `references/scope-card.md`        | The change touches more than 3 files, a schema or a migration                   |
| `references/debugging.md`         | Debug mode: something is broken, wrong or flaky                                 |
| `references/fresh-eyes.md`        | The change touches money, auth, personal data, migrations, payments or webhooks |
| `references/git-safety.md`        | Committing, pushing, branching, or ending a session                             |
| `references/branching.md` | Setting up a new project repo (run `scripts/setup_branches.py`: development → uat → production), or moving work between them |
| `references/handoff.md`           | Context or usage is running low, or work must stop mid-task                     |
| `references/human-steps.md` | The task needs the owner: accounts, consoles, keys, payments, a check on their phone, or a phone setting |
| `references/release-basics.md` | Release mode (store build or deploy, any stack), or an audit of launch readiness |
| `references/monitoring.md` | Release mode, a launch-readiness audit, or adding crash and error reporting |

| Template or script                                                                       | Use                                                                                                  |
| ---------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| `templates/CLAUDE.md`                                                                    | A project has no CLAUDE.md (≤150 lines; status never goes in it)                                     |
| `templates/DECISIONS.md`                                                                 | A project has no decision log                                                                        |
| `templates/scope-card.md`                                                                | The format for a scope card                                                                          |
| `templates/signal-report.md`                                                             | The format for the report that ends every task                                                       |
| `templates/dashboard.html`, `templates/signal-data.js`                                   | Setting up the project dashboard in `signal/`                                                        |
| `templates/pre-push`                                                                     | Installing the local gate: the push is blocked unless `./verify` passes                              |
| `templates/hooks/git_safety_guard.py`, `templates/hooks/claude-settings.git-safety.json` | Optional per-project Claude Code hook that blocks dangerous git commands (only with the owner's yes) |
| `scripts/detect_project.py`                                                              | Step 1: what kind of project this is                                                                 |
| `scripts/check_diff.py`                                                                  | Step 5: quality bar check on the diff                                                                |
| `scripts/update_dashboard.py`                                                            | Step 6: record the check result and git facts                                                        |

## Step 1: Detect the project

Run `python3 <skill>/scripts/detect_project.py <project root>` and read `type`, `reason` and `questions`.

| type             | What to do                                                                                                                                     |
| ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| `flutter`        | Flutter track (Android first): after Step 3, also follow the `signal-flutter` skill, which picks the Flutter references for the mode. |
| `android-native` | Core rules, plus the Android build and Play release references of the `signal-flutter` skill (Signal decision D-008). Give no Kotlin feature advice beyond what the task needs. |
| `web`            | Web track. Core rules apply now; the web skill comes later.                                                                                    |
| `claude-app` | Claude app (an artifact, or one installed as a Mac or Windows app). Core rules apply. This plugin has no Claude-app security check, so the report says in one line that the app's security was not checked by Signal. |
| `mixed`          | Work out which part the task touches from the files and words it names. If it isn't certain, ask.                                              |
| `empty` | New project. If the owner's prompt holds the plan, that is the Planner's plan (Step 2); otherwise ask for the plan and the step to build. Write no app code yet. Setting up CLAUDE.md, DECISIONS.md and the dashboard is fine once the owner says yes. **Re-run detection right after the app is created** (for example `flutter create`), and use the new type from then on. |
| `unclear`        | **STOP.** Show the owner the `reason` and the question from the JSON, then wait.                                                               |

If the project's CLAUDE.md states the project type, that wins. If detection disagrees with it, mention that in the report.

## Step 2: Read the project's own rules

Read these in order:

1. `CLAUDE.md`
2. `HANDOFF.md`, if present. Continue from it, but treat its claims as _Claude says_ until you re-check them.
3. `DECISIONS.md`
4. `signal/signal-data.js`
5. The plan step the owner names. The plan comes from the Planner: the owner pastes it, or it lives in the repo (often `docs/PLAN.md`). If you can't find the step, ask.
   **When the owner's prompt contains the plan, it is the Planner's plan.** Write it to `docs/PLAN.md` as given, with no "DRAFT" label and no rewording, and work from it. Gaps go under Waiting on you; don't fill them in yourself.

Follow linked documents only as far as the task needs.

If there is no CLAUDE.md, offer to create one from `templates/CLAUDE.md`. Fill it from detection and ask about anything you can't know. Don't hold up a quick fix for this.

## Step 3: Pick the mode

**Base set:** every mode loads `always-on`, `quality-bar` and `proof-gate`. The Load column lists what comes **on top** of the base set.

| Mode | Signs in the request | Load on top of the base set | Must do |
|---|---|---|---|
| **Quick fix** | A small defect or change whose cause is plain to see (typo, cut-off text, wrong label or colour), one behaviour, at most 3 files, no schema | nothing more | Proof gate, report |
| **Build step** | "Build step N", a planned feature, "add X", a refactor or rename across files | scope-card, git-safety (+ fresh-eyes if risky, + human-steps if the owner must set something up) | Scope card when needed, small commits, dashboard |
| **Debug** | Broken with an unknown cause: crash, error, wrong result, flaky, "why does…" | debugging (+ fresh-eyes if risky, + human-steps if only a phone shows it) | A failing check first; keep it as a regression test |
| **Release** | The owner asks to build for the store, raise the version, deploy, upload, "ship it", "prepare version X for the store" | release-basics, monitoring, human-steps, git-safety | Release checklist, guards, human steps |
| **Audit** | Review, health check, "is it ready to launch?", "what's wrong with…", anything marked read-only | project-detection (+ release-basics and monitoring for launch readiness) | No edits; mark each finding ✅ verified or ❓ inferred |

- **Quick fix or Debug?** If you can see the cause before running anything, it is a Quick fix. If you first have to find out why, it is Debug.
- If two modes still fit, use the stricter one: Release, then Build step, then Debug, then Quick fix. Audit stands apart because it never edits anything. An audit of a risky area needs no fresh-eyes: the audit is the review.
- If a quick fix grows past 3 files or reaches a schema, stop. Switch to Build step and show a scope card.
- "Is it ready?" is an Audit. It becomes a Release only when the owner asks you to build, upload or deploy.
- If context or usage runs low, stay in the current mode, then load `references/handoff.md` and git-safety, and write the handoff.
- If the request is really planning (new features, research, pricing), send it to the Planner.

## Step 4: Do the work

- Keep to the four habits in `references/always-on.md`.
- If the change touches a risky area, plan a fresh-eyes review before reporting. Risky areas are money, auth, personal data, payments, webhooks and migrations. Any schema change counts as a migration, even one new column.
- Commit in small slices as you go (`references/git-safety.md`).
- When the owner must act, use the human-steps format. Report any phone setting change in the same message.
- If context or usage is running low, write the handoff now, not later.

## Step 5: Proof gate

1. Run the project's full check: `./verify` if it exists, otherwise the commands in CLAUDE.md. Copy the summary lines into the report.
2. Run `python3 <skill>/scripts/check_diff.py --base <commit before this task>`. Violations must be 0. List anything "allowed with a reason" and any warnings in the report.
3. Match each claim against the claim-to-proof table in `references/proof-gate.md`. Label each one **Proven** or **Not proven**.
4. Re-read your draft for red-flag words: should, probably, seems, likely, I think, appears to. Replace each one with proof, or with "Not proven".

If anything fails, say so plainly and show the output. Never hide a failure or round it up.

## Step 6: Update the dashboard

If `signal/signal-data.js` exists:

1. Update now, next, waiting on you, features, Play Store readiness, decisions and open questions.
   - A feature is `proven` only with its proof written beside it.
   - Name features in the user's words ("Send a payment reminder on WhatsApp"), not code words.
2. Commit the task's work first. Then run `python3 <skill>/scripts/update_dashboard.py signal/signal-data.js --check passed|failed --summary "<verify summary>"`.
3. Commit the data file **on its own**. The unpushed count leaves out commits that change only this file, so committing it never makes its own count stale. After a push, run it again with `--git-only` and commit the data file alone.
4. Don't hand-format the data file. It is JSON with a `prettier-ignore` line, and the script rewrites it in that form.

If it doesn't exist, offer to set it up on a build step or release: copy `templates/dashboard.html` and `templates/signal-data.js` into `signal/`.

## Step 7: Signal report

1. After any work (edits, commands, a handoff), fill in every section of `templates/signal-report.md`, writing "None" where a section is empty. If you stopped before doing any work (an unclear project, a Planner request), there is nothing to report. Send the question or the redirect instead, in one short message.
2. Before reporting, check for unpushed commits (`references/git-safety.md`). Any you find go under Risks. The report states the live count from git, not the dashboard's snapshot.
3. Then stop and wait for the owner.

## Red flags: thoughts that mean stop

| The thought                                   | Do this instead                                                                |
| --------------------------------------------- | ------------------------------------------------------------------------------ |
| "This test is flaky, I'll skip it for now"    | Find the cause (debugging). Quarantining a test needs the owner's yes.         |
| "The types are fighting me, `any` is quicker" | Fix the type, or write the reason next to the suppression.                     |
| "It's tiny, no need to run the tests"         | Run them. Small changes break things too.                                      |
| "It should work now"                          | Run it and show the output.                                                    |
| "While I'm here I'll tidy this up"            | Out of scope. Put it under Next step proposed.                                 |
| "It builds, so the feature works"             | A build proves it compiles. Prove the behaviour.                               |
| "I'll add the test afterwards"                | For money, auth and data, write the test first.                                |
| "The owner is busy, I'll just decide"         | Product, money, privacy and cost decisions are the owner's. Ask once, clearly. |
| "The hook is slow, push with --no-verify"     | Never. Fix what the hook found.                                                |
| "Detection is probably right"                 | If it says unclear, ask.                                                       |
