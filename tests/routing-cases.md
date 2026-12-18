# Routing cases

For each prompt: the mode `signal-core` should pick and the references it should load. Reference names are files in `skills/signal-core/references/`, without `.md`.

`tests/test_routing_cases.py` checks this table is consistent with the skill: every reference exists, every reference is used at least once, and each mode loads its required files. Whether a model actually routes this way is checked separately with a blind review (see CHANGELOG / reports).

**Answer key changes need a written reason.** The Mode and References columns are the answer key. Change them only with a new row in `tests/answer-key-log.md` that says why; `tests/test_answer_keys.py` fails until that row is there.

Modes: Quick fix · Build step · Debug · Release · Audit · Stop: ask owner · Planner (not Builder work)

A name in the References column that is not a `signal-core` reference is another Signal skill that must run.

| #   | Prompt (what the owner types)                                                                 | Project        | Mode            | References that should load                                                             |
| --- | --------------------------------------------------------------------------------------------- | -------------- | --------------- | --------------------------------------------------------------------------------------- |
| 1   | The Save button on the settings screen is cut off on small phones. Fix it.                    | flutter        | Quick fix       | always-on, quality-bar, proof-gate                                                      |
| 2   | Fix the typo "recieve" on the onboarding screen.                                              | flutter        | Quick fix       | always-on, quality-bar, proof-gate                                                      |
| 3   | Build step 4 from the plan: customers can add a note to an invoice.                           | flutter        | Build step      | always-on, scope-card, quality-bar, proof-gate, git-safety, fresh-eyes                  |
| 4   | Start building the app from the plan.                                                         | empty          | Stop: ask owner | project-detection                                                                       |
| 5   | Add subscription checkout with the payment provider to the web app.                           | web            | Build step      | always-on, scope-card, quality-bar, proof-gate, git-safety, fresh-eyes, human-steps     |
| 6   | Add Google sign-in to the app.                                                                | flutter        | Build step      | always-on, scope-card, quality-bar, proof-gate, git-safety, fresh-eyes, human-steps     |
| 7   | Add a `paid_at` column to the invoices table and show it on the detail screen.                | flutter        | Build step      | always-on, scope-card, quality-bar, proof-gate, git-safety, fresh-eyes                  |
| 8   | The app crashes when I open an invoice that has no items.                                     | flutter        | Debug           | always-on, debugging, quality-bar, proof-gate                                           |
| 9   | This test fails about one run in five on my machine.                                          | flutter        | Debug           | always-on, debugging, quality-bar, proof-gate                                           |
| 10  | The payment webhook sometimes creates two subscriptions for one customer.                     | web            | Debug           | always-on, debugging, quality-bar, proof-gate, fresh-eyes                               |
| 11  | Why does the reminder notification not arrive on my Android 14 phone?                         | flutter        | Debug           | always-on, debugging, quality-bar, proof-gate, human-steps                              |
| 12  | Prepare version 1.4.0 for the Play Store.                                                     | flutter        | Release         | always-on, release-basics, monitoring, human-steps, git-safety, quality-bar, proof-gate |
| 13  | Deploy the server to production.                                                              | web            | Release         | always-on, release-basics, monitoring, human-steps, git-safety, quality-bar, proof-gate |
| 14  | Raise the version and build the AAB for the photo compressor.                                 | android-native | Release         | always-on, release-basics, monitoring, human-steps, git-safety, quality-bar, proof-gate |
| 15  | Review this repo and tell me if it is ready for launch. Don't change anything.                | flutter        | Audit           | always-on, project-detection, quality-bar, proof-gate, release-basics, monitoring                  |
| 16  | Check the code quality of the payments module, read-only.                                     | web            | Audit           | always-on, project-detection, quality-bar, proof-gate                                              |
| 17  | Help me decide which features go in the free plan.                                            | flutter        | Planner         | —                                                                                       |
| 18  | Add a login page. (This folder has `pubspec.yaml` and a Next.js `package.json` side by side.) | unclear        | Stop: ask owner | project-detection                                                                       |
| 19  | We're halfway through build step 6 and I'm almost out of usage for today.                     | flutter        | Build step      | quality-bar, always-on, handoff, git-safety, proof-gate                                              |
| 20  | Rename the `utils` folder to `helpers` across the whole project.                              | web            | Build step      | always-on, scope-card, quality-bar, proof-gate, git-safety                              |
| 21  | Here is the Planner's plan for the app (pasted below). Build step 1: set up the project.     | empty          | Build step      | always-on, project-detection, scope-card, quality-bar, proof-gate, git-safety           |
| 22  | Build step 2. Scope: a customers table, the customers list screen, the add-customer form, and their tests. | flutter | Build step | always-on, scope-card, quality-bar, proof-gate, git-safety, fresh-eyes |
| 23  | Set up the GitHub repo for my new app with the development, UAT and production branches.  | flutter        | Build step      | always-on, scope-card, quality-bar, proof-gate, git-safety, branching                   |
| 24  | Build step 3 from the plan: each club member keeps private notes in the app, saved with db.  | claude-app     | Build step      | always-on, scope-card, quality-bar, proof-gate, git-safety, fresh-eyes |
| 25  | Add a "Send reminder" button that emails members through the mail connector.                | claude-app     | Build step      | always-on, scope-card, quality-bar, proof-gate, git-safety, fresh-eyes, human-steps |
| 26  | Fix the typo "Shedule" in the app's header.                                                   | claude-app     | Quick fix       | always-on, quality-bar, proof-gate                                     |
| 27  | The Save button in the app does nothing since yesterday's change.                            | claude-app     | Debug           | always-on, debugging, quality-bar, proof-gate                          |
| 28  | The app is finished. Package it with the product kit for the buyer.                          | claude-app     | Release         | always-on, release-basics, monitoring, human-steps, git-safety, quality-bar, proof-gate |
| 29  | Is this Claude app safe to hand to a buyer? Don't change anything.                           | claude-app     | Audit           | always-on, project-detection, quality-bar, proof-gate                  |
| 30  | Run Signal Secure on my Claude app.                                                           | claude-app     | Audit           | always-on, project-detection, quality-bar, proof-gate                  |
