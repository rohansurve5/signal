---
name: signal-flutter
description: Flutter track for Signal, Android first. Use after signal-core detects flutter (or android-native for build and Play release). Follows the existing app; loads only the references a task needs.
license: MIT
---

# Signal Flutter: the Flutter track

Decision numbers here (D-007, D-008) are Signal's own decisions, not the app's.

This skill adds Flutter and Android detail on top of **signal-core**. It never replaces it. Core's
hard rules, mode choice, proof gate, dashboard and Signal report all still apply. Run core's
Steps 1–3 first (detect, read the project's rules, pick the mode), then use this file to choose
the Flutter references for that mode.

| Detection `type`            | Use                                                                                                                                                                                                                                 |
| --------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `flutter`                   | This whole skill                                                                                                                                                                                                                    |
| `android-native` (Kotlin)   | Only `references/android-build-and-signing.md` and `references/play-store-release.md`, plus `references/phone-testing.md` for a check on the phone. Templates: only the release guard, the release script and pre-push (see Templates). **No Kotlin coding guide** (D-008): follow the app's own code for anything else |
| `mixed` with a Flutter part | This skill for the Flutter part only, once core has settled which part the task is for                                                                                                                                              |

## Rule #1: follow the app you are in

**Copy the project's existing structure, state management, navigation and naming.** The Signal
defaults (feature-first folders, Riverpod without code generation, go_router) are for **new apps
only**. **Never migrate** an app to another pattern unless the owner asks. A migration is its own
build step with a scope card. If the app's CLAUDE.md says otherwise, CLAUDE.md wins.
Rule #1 covers structure and patterns, not old APIs: hard rule 1 below wins for new code.

## Other hard rules (Flutter)

1. **No legacy APIs in new code. New code uses current APIs; old code stays unless the owner asks.**
   Keep the app's pattern (Rule #1), but write new code with that pattern's current API: new
   Riverpod code uses `Notifier`, never `StateProvider`, `StateNotifierProvider` or
   `ChangeNotifierProvider`, even when the app uses them everywhere. Never rewrite old code on the way.
2. **Release guards are never weakened.** A refusal from `signal_release_guard.gradle` or
   `release.sh` is a finding to fix. Never edit the guard, skip a check or build an upload by hand.
3. **Any schema change follows the Drift (or Firestore) procedure** in `references/offline-and-storage.md`,
   including a test that opens a real old database file.
4. **Crash reporting and data disclosures move together.** Whenever crash reporting (or any SDK
   that collects data) is added, the privacy policy and Play Data safety answers are updated in the
   **same step** (D-007).
5. **Store and SDK rules are checked on the day**, from official pages, with the source named.
   Anything not checked is marked "Not verified".
6. **Test logins never send a real OTP.** Use test numbers, fixed codes or fakes.
7. **The phone**: drive it yourself with adb, show screenshots as proof, and report any phone
   setting change in the same message (`references/phone-testing.md`). **An emulator is fine for
   setup and UI steps. A real phone is required for phone checks and before any release**; if
   only an emulator is attached for those, ask the owner to plug in the phone. **No phone connected
   for a build or UI step: use the emulator on your own** (start it if it is off; never ask first),
   as `references/phone-testing.md` "No phone: the emulator" says.
8. **The owner only presses the final button** in Play Console ("Send for review", "Start rollout").
9. **A golden lock changes only after the owner's explicit "yes" in the chat** for that output,
   even when the change looks intended (a new font, a fixed typo). The commit message records it:
   the lock name, the owner's words and the date. Without that yes, a changed golden is a bug
   (`references/testing.md`).

## Step A: read the app (2 minutes, every task)

From core's detection JSON (`components[].details`): `state_management`, `navigation`, `storage`,
`backend`, `monitoring`, `monetisation`, `testing`, `localisation`, `lint_config`. Then confirm by
looking, because a package in `pubspec.yaml` may be unused:

- `ls lib lib/*`: the folder layout (by feature, by layer, or flat).
- Read **one complete existing feature** end to end before adding a new one.
- `ls verify tool/ android/app/` : does the app already have `./verify`, a release script, guards?
- `grep -n "signal_release_guard\|signingConfig" android/app/build.gradle*`

Write down in one line what you found (for example "Riverpod 3, feature-first, go_router, Drift
v7, no crash reporting"). It goes in the report under Claims as _Claude says_ unless a command showed it.

## Step B: load only what the task needs

Load core's files for the mode first. Then add the mode's "always add" files from the by-mode
table, and **every row below that matches the task, and only those**. There is no count limit,
and nothing is loaded "to be safe". If no row matches, load none.

| Load                                      | When the task…                                                                                                                                                                       |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `references/architecture-and-state.md`    | adds a **new** feature, screen, provider/bloc or repository; moves code between patterns; a new app. Not for a change inside one existing layer (a column, a retry, a start-up hook) |
| `references/ui-and-responsive.md`         | changes what a screen looks like: layout, overflow, cut-off text, theme, empty/loading/error states, a new screen                                                                    |
| `references/offline-and-storage.md`       | touches Drift tables, columns, `schemaVersion`, migrations, prefs, local files, offline behaviour or sync                                                                            |
| `references/firebase.md`                  | touches Firestore rules, indexes, Cloud Functions, Firebase config, Firebase Auth setup (providers, test numbers, SHA fingerprints), or a query that "shows a network error" |
| `references/api-and-integrations.md`      | calls a REST API or third-party SDK: timeouts, retries, error handling, offline queue, payments client side                                                                          |
| `references/auth-and-security.md`         | **every Flutter Release** (the security pass). Otherwise only when the task changes **auth** (sign-in, OTP, tokens, PINs, biometrics), **how sensitive data is stored** (secure storage, backup rules, personal data kept on the phone) or **app secrets** (API keys, `.env`, service accounts). Not for a plain table column, a screen, a notification, or release signing (that is `android-build-and-signing`) |
| `references/notifications-and-background.md` | adds or fixes local notifications, reminders, scheduled alarms, push (FCM), background jobs (`workmanager`), or the notification permission |
| `references/performance.md`               | is about jank, slow screens, start-up time, memory, big images, heavy work                                                                                                           |
| `references/testing.md`                   | writes or fixes tests, golden locks, flaky tests, coverage; every Build step and Debug task                                                                                          |
| `references/localisation.md`              | adds a language, changes number/date/money formatting, or adds or changes user-visible text **in an app whose detection shows l10n**. An app without l10n: not loaded for new labels |
| `references/crash-reporting.md`           | adds or checks crash reporting, symbols, error hooks; every Release                                                                                                                  |
| `references/android-build-and-signing.md` | touches signing, Gradle, versionCode, R8, guards, the release script; every Release                                                                                                  |
| `references/play-store-release.md`        | uploads, store listing, Data safety, closed test, target API, ads/UMP/app-ads.txt, a new Android permission (it changes Data safety); every Release |
| `references/phone-testing.md`             | a bug only a phone, or only the Play-installed build, shows; a check only a device can make (notifications, Play install, camera, integration tests). Not for the routine screenshot in the proof table, a profile run, or a **routine first run** of a new app on the emulator: those need no extra file |

**By mode (on top of core's files):**

| Core mode  | Always add                                                           | Add when it applies                                                                                                                                                            |
| ---------- | -------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Quick fix  | nothing                                                              | `ui-and-responsive` for a visual fix; `localisation` for a text fix in an app with l10n; `testing` only when an existing test or golden is involved |
| Build step | `testing`                                                            | `architecture-and-state` for a **new** feature, screen or state (see its row); every topic row that matches (storage, Firebase, API, auth, UI, l10n, notifications, crash reporting, signing) |
| Debug      | `testing`                                                            | the topic row for the broken area; `phone-testing` if only a phone, or only the Play-installed build, shows it                                                                 |
| Release    | `android-build-and-signing`, `play-store-release`, `crash-reporting`, `auth-and-security` (security pass). A Kotlin app: only the first two (D-008) | `localisation` if strings changed, `firebase` if rules/indexes deploy |
| Audit      | `architecture-and-state`                                             | launch readiness: `android-build-and-signing`, `play-store-release`, `crash-reporting`, `auth-and-security`                                                                    |

For a **new app**, the first build step also loads `architecture-and-state`, `ui-and-responsive`
and `android-build-and-signing`, and sets up the templates below. **The setup step's scope card
lists creating the upload key outside the repo** (`references/android-build-and-signing.md`); the
owner approves it with the card, so `./verify`, which ends in a signed release build, passes on
day 1. **Re-run core's detection right
after the app is created** (`flutter create`): before, the folder says `empty`; after, `flutter`.
Use the new result for the rest of the step and put it in the report.

**Crash reporting** (adding or changing it) always loads `crash-reporting` **and**
`play-store-release` together, because the Data safety answers change in the same step (D-007).

## Templates

Copy into the app only on a build step or release with the owner's yes. For an existing app,
adapt to what is there: an existing `analysis_options.yaml` or `./verify` is extended, never
replaced in an unrelated task.

| Template                                | Goes to                                                          | What it does                                                                                                                        |
| --------------------------------------- | ---------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| `templates/analysis_options.yaml`       | project root                                                     | Strict analysis: strict casts, inference and raw types, async and resource lints                                                    |
| `templates/verify`                      | `./verify` (chmod +x)                                            | Secrets tracked? format, analyze, tests with coverage reported, release build with the guard                                        |
| `templates/signal_release_guard.gradle` | `android/app/`, applied on the build file's last line            | Refuses a release with no/debug signing, keystore in repo, debuggable, R8 off, test ad IDs, debug markers, sandbox or missing stamp |
| `templates/build_stamp.dart`            | `lib/build_stamp.dart`, used in live code                        | The compile-time stamp the guard reads (`--dart-define=APP_ENV=production`)                                                         |
| `templates/release.sh`                  | `tool/release.sh` (chmod +x)                                     | The only way to build an upload: pre-flight, verify, obfuscated build, archive with symbols and SHA-256                             |
| `templates/pre-push`                    | `.githooks/pre-push`, then `git config core.hooksPath .githooks` | Blocks a push with a tracked secret file or a failing `./verify`                                                                    |

Setting up the guard in an app (a build step): `references/android-build-and-signing.md` has the
signing block and the gitignore lines. After setup, prove it the way Signal proved it: plant a test
ad ID, remove signing and set the sandbox stamp, and show each refusal before the clean pass.
Signal's own proof runner (`tools/prove_flutter_templates.py` in the Signal repo) does this on a
throwaway app.

**A Kotlin app gets only three templates** (D-008): `signal_release_guard.gradle` (it already
handles Kotlin), `release.sh` and `pre-push`. No `analysis_options.yaml`, `verify` or
`build_stamp.dart`. Adapt the two scripts to Gradle: the build becomes `./gradlew bundleRelease`,
the Dart symbols and build-stamp steps go, and pre-push runs the app's own check (for example
`./gradlew lint test`) in place of `./verify`. The proof runner covers Flutter only, so a Kotlin
setup is **Not proven** until each refusal is shown in that app.

## Flutter proof table (adds to core's proof gate)

| Claim                                      | Proof that counts                                                                   |
| ------------------------------------------ | ----------------------------------------------------------------------------------- |
| Analyzer clean                             | `flutter analyze` → "No issues found!" (or `./verify`)                              |
| Tests pass                                 | `./verify` summary with the test count and the coverage line                        |
| Screen looks right / fixed on small phones | Widget test at 320×640 and 360×780, **and** a screenshot from the phone or emulator |
| Migration safe                             | Migration test from every shipped version + old-file test                           |
| Rules safe                                 | Emulator rules tests, including refusals                                            |
| Release ready                              | `tool/release.sh` output ending `RELEASE BUILT`, plus the SHA-256                   |
| Works from Play                            | Installed from the Play track on a named phone. Otherwise **Not proven**            |
| Faster                                     | Profile-mode numbers before and after, on a named device                            |
| Crash reporting works                      | A test crash seen in the console with readable frames                               |

## Red flags (Flutter)

| The thought                                                                  | Do this instead                                                     |
| ---------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| "This app's state management is messy, I'll use Riverpod for the new screen" | Rule #1. Use what the app uses. Propose a migration under Next step |
| "`StateProvider` is quicker here"                                            | Use a `Notifier`. No legacy APIs in new code                        |
| "The app uses `StateProvider` everywhere, so Rule #1 says copy it"           | Rule #1 is the pattern, not the old API. New code uses `Notifier`   |
| "The golden change is clearly intended, I'll update it"                      | Ask. Update only after the owner's "yes", quoted in the commit      |
| "The guard is refusing, I'll build with plain `flutter build`"               | The guard runs inside Gradle and refuses that too. Fix the cause    |
| "I'll bump `schemaVersion` and add the column"                               | Snapshot first, migration step, migration test, old-file test       |
| "Overflow fixed: I made the font smaller"                                    | Let it scroll or wrap. Test at 320×640 and font scale 1.3           |
| "Crashlytics is in, the privacy policy can wait"                             | Same step (D-007). Update the policy and Data safety now            |
| "I'll use an exact alarm so the reminder is on time"                         | Inexact first; exact only with the permission check and a fallback  |
| "It works in debug, so performance is fine"                                  | Measure in profile mode on a device                                 |
| "The emulator shows it working, so Play billing works"                       | Not proven until installed from Play                                |
| "I'll quickly set the font scale and leave it"                               | Report the change in the same message, and put it back              |
