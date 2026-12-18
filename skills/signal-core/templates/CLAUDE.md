# <App name>: rules for Claude Code

<!-- Signal template. Keep this file under 150 lines. Rules, map, commands, definition of done and links only.
     Progress and status never go here: they live in signal/signal-data.js (the dashboard) and in CHANGELOG.md. -->

**Project type:** <Flutter app | Flutter app + Node server in `server/` | Next.js web app | …>
**Built with Signal.** Signal's core rules apply. Where this file disagrees with Signal, this file wins.
**Plan:** <link to the Planner's plan or docs/PLAN.md> · **Decisions:** `DECISIONS.md` · **Dashboard:** `signal/dashboard.html`

## Rules for this project

1. <Rule that protects users or money, e.g. "All money is whole paise (int). Never use double for money.">
2. <Rule about data, e.g. "Offline first: every write goes to the local database before any network call.">
3. <Rule about privacy, e.g. "No personal data in analytics events. The allowed events are listed in lib/analytics/events.dart.">
4. <Rule about design, e.g. "Use only the app's own widgets from lib/core/widgets. No raw colours or font sizes.">
5. Never print or commit secrets. Keys live in <where>, never in git.
6. <Anything that has bitten this project before, written as a rule.>
7. Never guess. Research and verify before proposing. Mark verified vs guess.

## Map

| Folder                 | What lives there                                       |
| ---------------------- | ------------------------------------------------------ |
| `<lib/features/…>`     | <one feature per folder: data / domain / presentation> |
| `<lib/core/…>`         | <shared engines, theme, widgets>                       |
| `<test/…>`             | <unit and widget tests, mirroring lib/>                |
| `<integration_test/…>` | <on-device journeys>                                   |
| `<docs/>`              | <plan, design, release notes>                          |
| `signal/`              | Dashboard (open `dashboard.html` by double-click)      |

## Commands

| Task                  | Command                                                      |
| --------------------- | ------------------------------------------------------------ |
| Full check (the gate) | `./verify`                                                   |
| Run the app           | `<flutter run --flavor dev>`                                 |
| Tests only            | `<flutter test>`                                             |
| Analyzer / lint       | `<flutter analyze>`                                          |
| Code generation       | `<dart run build_runner build --delete-conflicting-outputs>` |
| Release build         | `<tool/release.sh>` (see docs/release/)                      |

The pre-push hook runs `./verify`. Never bypass it.

## Definition of done

A step is done only when **all** of these are true:

- [ ] `./verify` passes, run after the last change (paste the summary).
- [ ] New behaviour has tests. Money, auth, data and migrations got their tests first.
- [ ] The quality bar check shows 0 violations: no skipped tests, removed assertions or silenced lint without a reason.
- [ ] Anything only a phone can show was checked by the owner, or is listed as Not proven.
- [ ] The dashboard is updated and every feature has an honest status.
- [ ] Commits are small, with plain-English messages. Unpushed commits are reported.
- [ ] A Signal report was given, with every section filled.

## Ask the owner before

- changing what users see, pay or store beyond the current step;
- adding a package, service, permission or paid plan;
- changing the database schema or any stored format (show a scope card);
- anything that conflicts with `DECISIONS.md`.

## Links

- Plan: <path or URL>
- Design system: <path>
- Decisions: `DECISIONS.md`
- Release notes: `docs/release/`
- Privacy policy: <URL>
