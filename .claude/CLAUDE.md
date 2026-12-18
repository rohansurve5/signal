# Signal (Builder): rules for Claude Code

**Project type:** Claude Code plugin (`signal`) made of skills, Python standard-library scripts and tests. It is not an app, so detection says `unclear` here. That is expected, and this line wins.
**Signal builds Signal.** The `signal-core` rules apply to work in this repo. Where this file disagrees, this file wins.
**Decisions:** `DECISIONS.md` · **Dashboard:** `signal/dashboard.html` · **Changes:** `CHANGELOG.md`

## Rules for this repo

1. **Original words only.** Ideas may come from public skill collections. Never copy their text.
2. **No private data**: no real app or client names, home-folder paths, emails, phone numbers or keys. `./verify` runs the privacy scan. Private notes go in gitignored files (e.g. `docs/01-audit-report.md`).
3. **Python standard library only**, compatible with Python 3.9. No pip installs, no new services.
4. **Skills stay short.** SKILL.md stays under 300 lines and each reference at 200 or under. The template CLAUDE.md stays at 150 or under. The validator enforces all three.
5. **Every file a skill names exists, and every file in a skill is named.** No orphans.
6. **Don't install** into `~/.claude/skills` or change global settings. Don't touch any app repo.
7. **Planning has two homes (D-010).** App plans (full screen list, MVP, roadmap) come from the `app-planner` skill in this repo, run in the user's own Claude Code with no AI on any server. Research, pricing and feature talks stay in the Planner (Claude.ai). All other skills here are Builder rules.
8. **Never change a routing answer key without a written reason.** Add a row to `tests/answer-key-log.md` (cases, reason, new key). `tests/test_answer_keys.py` enforces it.
9. **Never guess.** Research and verify before proposing. Mark verified vs guess.

## Map

| Path                             | What lives there                                                        |
| -------------------------------- | ----------------------------------------------------------------------- |
| `.claude-plugin/plugin.json`     | Plugin name and version (must match the CHANGELOG top version)          |
| `skills/signal-core/SKILL.md`    | The router                                                              |
| `skills/signal-core/references/` | Rules loaded only when needed                                           |
| `skills/signal-core/templates/`  | Files copied into projects                                              |
| `skills/signal-core/scripts/`    | detect_project, check_diff, update_dashboard                            |
| `skills/signal-flutter/`         | Flutter router, references, app templates (verify, guard, release.sh)   |
| `skills/app-planner/`           | Recipe (+ DESIGN.md if any) → one app plan (MVP, roadmap, modules); `check_plan` |
| `skills/app-designer/`          | Plan → Flutter `design/DESIGN.md` + `design/screens.md` in the owner's app; `design_tools`, `check_design` |
| `skills/setup/`                 | Read-only student laptop check (`check_laptop`) + ✓ / ✗ screen in Marathi, Hindi or English (`lang.py`); Flutter + Node installs |
| `tools/`                         | validate, privacy_scan, verify runner, prove_flutter_templates          |
| `tests/`                         | unit tests, `fixtures/`, `routing-cases.md`, `routing-cases-flutter.md` |
| `signal/`                        | This repo's dashboard (dashboard.html is an exact copy of the template) |
| `.githooks/pre-push`             | Exact copy of `templates/pre-push`                                      |

## Commands

| Task                             | Command                                                                                                                    |
| -------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| Full check (the gate)            | `./verify`                                                                                                                 |
| Validator only                   | `python3 tools/validate.py`                                                                                                |
| Privacy scan only                | `python3 tools/privacy_scan.py`                                                                                            |
| Tests only                       | `python3 -m unittest discover -s tests -p "test_*.py"`                                                                     |
| Detect a folder                  | `python3 skills/signal-core/scripts/detect_project.py <folder>`                                                            |
| Refresh dashboard                | `python3 skills/signal-core/scripts/update_dashboard.py signal/signal-data.js --check passed --summary "<verify summary>"` |
| Prove the Flutter templates     | `python3 tools/prove_flutter_templates.py <empty folder outside the repo>` (10–20 min, needs Flutter + Android SDK) |
| Enable the gate (once per clone) | `git config core.hooksPath .githooks`                                                                                      |

## Definition of done

- [ ] `./verify` passes, run after the last change, with the summary pasted.
- [ ] New rules have a test or a routing case. New scripts have tests that show each check failing on bad input.
- [ ] The quality bar shows 0 violations.
- [ ] The CHANGELOG is updated, and the version is raised when the behaviour changes.
- [ ] The dashboard data is updated.
- [ ] Commits are small, with plain-English messages. Unpushed commits are reported.
- [ ] A Signal report was given.

## Links

- Skill router: `skills/signal-core/SKILL.md`
- Report format: `skills/signal-core/templates/signal-report.md`
- Phase 1 audit (private, not in git): `docs/01-audit-report.md`
