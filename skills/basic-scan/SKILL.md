---
name: basic-scan
description: Signal basic scan, free and read-only. Runs flutter analyze, flutter test, the quality bar and a secrets/privacy check on an app project, then shows PASS / FAIL / SKIP for each.
argument-hint: "[project folder]"
license: MIT
---

# Signal basic scan

A free, read-only health check for an app project. It changes nothing in the project.

## Hard rules

1. **Read-only.** Never edit, delete, commit or install anything while scanning. Fixes come later, as a
   separate task the owner says yes to.
2. **Report only what the script printed.** Never turn a FAIL or SKIP into a PASS. Never guess a result.
3. **Never show a secret.** The script prints file, line and rule only. Never open a flagged line and
   repeat its value in chat.

## Files in this skill

| Script                  | Use                                                      |
| ----------------------- | -------------------------------------------------------- |
| `scripts/basic_scan.py` | Step 2: runs the four checks and prints PASS / FAIL / SKIP |

## Steps

1. Pick the project folder: the argument if one was given, otherwise the current folder.
2. Run `python3 <skill>/scripts/basic_scan.py <project folder>`. `<skill>` is this skill's folder.
   It can take a few minutes on a big app (`flutter test`).
3. Show the owner a table: check | PASS / FAIL / SKIP | one-line detail. Then the verdict line exactly as
   printed (`basic scan: PASSED` or `basic scan: FAILED`).
4. For each FAIL, add one plain line on what it means and the smallest next step. For example: a key file in
   the project means "move it out of the project folder and add it to .gitignore"; a failing test means "run
   the Debug mode on it". Don't fix anything now.
5. For each SKIP, give the reason as printed. "Flutter is not installed" means: run `/signal:setup`.

## What the four checks cover

| Check               | What it runs                                                                                                                                            | SKIP when                        |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------- |
| flutter analyze     | `flutter analyze` in the project                                                                                                                        | no `pubspec.yaml`, or no Flutter |
| flutter test        | `flutter test` (FAIL if there is no `test/` folder)                                                                                                     | no `pubspec.yaml`, or no Flutter |
| quality bar         | signal-core's `check_diff.py --base auto` (skipped/focused tests, suppressions with no reason, deleted tests)                                           | not a git repository             |
| secrets and privacy | API keys, tokens, private keys, passwords in database URLs, secret assignments, and `.env`, `key.properties`, `.jks`, `.keystore`, `.p12`, `.pem` files | never                            |

Firebase config files (`google-services.json`, `GoogleService-Info.plist`, `firebase_options.dart`) are
skipped by the secrets check: their key is a public client key by design.

This is the free basic scan. It is not a full security audit.
