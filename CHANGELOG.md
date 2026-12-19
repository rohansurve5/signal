# Changelog

All notable changes to Signal. Versions follow [semver](https://semver.org). The top version must match `.claude-plugin/plugin.json` (the validator checks this).

## [1.2.1] - 2026-12-19

### Changed

- **No phone connected: the emulator, automatically.** For a build step, a UI check or a screenshot,
  `signal-flutter` now uses the emulator without asking when `adb devices -l` shows no real phone:
  use a running one, else start one (`flutter emulators --launch`, wait for `sys.boot_completed`),
  else make one with setup's `setup_device.py emulator`. Real-phone checks (Play install, billing,
  real notifications) and releases still ask for the phone.

## [1.2.0] - 2026-12-18

Fixes from a full off-camera dry run (an 8-screen cash book: brief → plan → design → theme + Home → scan).

### Changed

- **The plan checker takes the screen count the owner asked for.** A brief that says "8 screens" puts
  `**Screens asked for:** 8` in the recipe and the plan (or `check_plan.py --screens 8`), and the MVP must be
  exactly 8. With no count it is still 15–25. It fails on 0 screens, on a count that differs from the brief,
  and on any MVP screen whose spec does not name its empty, loading and error states. The tab map takes
  3–5 tabs (none for a 1–2 screen app), and a plan with every screen in the MVP needs no roadmap groups.
- **Setup speaks the student's language: Marathi, Hindi or English.** Claude passes the language of the
  student's message once (`check_laptop.py --lang hi`); `scripts/lang.py` saves it, and every setup script
  message and the setup screen follow it. No hard-coded Marathi. Marathi and Hindi keep the English tech
  words people say (स्टेप, लाइन, permission, accept). `/signal:start`, the planner and the designer also
  answer in the owner's language; the files they write stay in English.
- `design_tools.py rupee` also takes a font folder, so no one types a bracketed variable-font file name.
- `/signal:start`: the recipe is saved as `app-plans/recipe.md`, and an empty folder is never asked "do you
  have a plan?" (this command makes it).
- The Flutter undo copy in `~/signal-setup` brings the scripts it imports.

### Added

- **Node in setup.** A **Node.js** row (✓ at 18 or newer, which the design list needs) and
  `scripts/install_node.py`: the newest LTS `.tar.gz` from nodejs.org, SHA-256 checked against its
  `SHASUMS256.txt`, unpacked into `~/develop/node`, one marked PATH block with an undo, the same way as
  Flutter. No Homebrew, no `.pkg`, no sudo. Tests use a fake release and a fake PATH only.

## [1.1.0] - 2026-12-18

A design step between the plan and the build.

### Added

- **`/signal:design`** and the **`app-designer`** skill. After the plan, it offers 2–3 looks from the getdesign.md catalog (or uses the owner's own DESIGN.md), downloads the pick into the owner's app folder at run time, and turns it into a Flutter `design/DESIGN.md`: `ColorScheme` roles for light and dark with 4.5:1 text contrast, a `TextTheme` in sp, spacing and radius constants, 48 dp touch targets, Flutter widgets for each component, and a free font proven to draw ₹. It also writes `design/screens.md`: layout, tokens and the empty / loading / error states for every MVP screen.
- `scripts/design_tools.py` (`list`, `get`, `font`, `rupee`) and `scripts/check_design.py`, with tests for every check.
- `tests/test_no_getdesign_files.py`: fails the gate if a getdesign.md file, or one made from it, is ever stored in this plugin (D-022).

### Changed

- **The flow is now plan → `/signal:design` → build → `/signal:scan`.** `/signal:start` routes a new app that way.
- **app-planner no longer needs a DESIGN.md.** Without one, the plan's design section says `OPEN — set by /signal:design`; `check_plan.py` accepts that line and fails it if a hex colour sneaks in. A design section with neither `**Source:**` nor the OPEN line now fails. The ban on `getdesign` commands inside a plan stays: the design step downloads the file, the plan never carries the command.
- README: the 4 commands, and the install message asks for simple Hindi.

## [1.0.0] - 2026-12-18

The first public release.

### Added

- **3 commands.** `/signal:start <idea>` rewrites a rough idea as a Signal brief, shows it, and after the owner's yes routes it: app-planner → signal-core + signal-flutter → basic scan. `/signal:setup` runs the laptop check. `/signal:scan` runs the free basic scan.
- **The basic-scan skill**: free and read-only. flutter analyze, flutter test, the quality bar and a secrets/privacy check, each PASS / FAIL / SKIP. 11 tests.
- Rule in this repo's CLAUDE.md and the app template: "Never guess. Research and verify before proposing. Mark verified vs guess."

### Changed

- **The plugin is now called `signal`** (it was `signal-by-rohan`). Commands are `/signal:<name>`. Install: `claude plugin install signal@signal`.
- README: one-message install for the public repo, the 3 commands, "Tested on macOS. Windows: not tested yet."

### Removed

- The Claude-app security skill is not part of the public plugin. Claude-app projects get the core rules only, and the report says their security was not checked by Signal.

## [0.5.0] to [0.6.1] - 2026-11-29 to 2026-12-02

Private work on a check that is not part of the public plugin.

## [0.4.9] - 2026-11-23

Big setup downloads survive slow, broken internet.

### Added

- `skills/setup/scripts/downloads.py`, used for the Flutter zip (2.1 GB), the Android Studio .dmg (~1.4 GB) and the Command-line Tools zip (~150 MB):
  - Resume: a cut connection continues from the saved bytes (HTTP Range). It never starts again from 0%. If a server ignores Range, the log says so and that try starts from 0.
  - Retries: 6 tries, with waits of 5, 15, 30, 60 and 120 s. The screen shows "… (try 2 of 6)".
  - Rerun: the saved part (`<file>.part`) and a note of which URL and SHA-256 it belongs to stay on disk. Running setup again later continues from there. A part from another file or version is never mixed in.
  - Checksum: SHA-256 is still checked after the last byte. A wrong file is deleted and downloaded clean once.
  - Log: every failure goes to `~/signal-setup/logs/downloads.log` with the real error (HTTP code, connection closed or reset, timeout), the bytes saved so far and the URL without its query string. No tokens and no home-folder paths.
- A new student message when every try fails: "इंटरनेट सारखं तुटत होतं, म्हणून Flutter चं download 6 वेळा try करूनही पूर्ण झालं नाही (64% download झालं आहे). Wi-Fi check करा किंवा mobile hotspot लावा, मग setup पुन्हा run करा. Download जिथे थांबलं तिथूनच पुढे सुरू होईल."
- Keep awake: on a Mac, every big download (and the virtual phone image install) runs with `caffeinate -i -w <setup's process>`, so idle sleep can't cut it. It ends with the download, or by itself if setup is closed. No setting is changed. In 0.4.8 a real download failed while the Mac slept. Tests: caffeinate runs during every step and is gone right after; it ends when setup is killed with `kill -9`; nothing runs off a Mac; a downloader without keep-awake fails the test.
- The virtual phone image is downloaded by Google's `sdkmanager`, so Signal cannot resume its bytes. Signal now retries it with the same 6 tries and waits and logs each failure. A licence prompt is never retried.
- `tests/test_downloads.py` (21 tests). A fake slow server cuts the connection at chosen bytes. The tests show:
  - cuts at 30% and 70% resume, with each byte sent once
  - success on the 6th try
  - all tries failing keeps the part and shows the message
  - a rerun with a new server continues from 70%
  - a wrong checksum restarts clean once, and a second wrong one gives up
  - a server without resume falls back
  - the log has the HTTP code, the cut and the bytes, with no secrets
  - `install_flutter.py` resumes end to end
  - the virtual phone retries

  Swapping in a downloader that restarts from 0 makes the resume tests fail (in-test check). Breaking the real code by hand failed 6 tests.

### Changed

- `install_flutter.py` and `install_studio.py` use `downloads.py`. The old one-retry code that restarted from 0 is gone.
- Real check on the owner's Mac, in a sandbox (temporary home, Flutter and Android hidden, real setup untouched): the new installer downloaded the real Flutter 3.50.1 zip (2.1 GB, one try, no cut that time), checksum OK, and the Flutter row went ✓. A real Google download killed after 15 s and run again continued from byte 41,943,040 (Google answers Range with 206).
- Real check: the 0.4.8 installer failed twice on the owner's slow connection. The connection was reset after 64 MB and after 117 MB, and each retry started from 0%.

Ready for the public launch: a README for non-coders and the Planner as a Claude.ai ZIP.

### Added

- `planner/signal-planner/SKILL.md`: the Planner skill from the owner's Claude.ai skills, made ready for the public. The description is now 195 characters (under the help article's 200 limit). The phone line now says to test on a real phone if one is connected and use the virtual phone if not. The fixed default model is now "the strongest model your Claude plan offers". Privacy scan clean.
- `planner/signal-planner.zip`, built by `tools/build_planner_zip.py`. The ZIP holds the skill folder at its top (`signal-planner/SKILL.md`), as Claude.ai requires (https://claude.com/docs/skills/how-to). Descriptions over 200 characters are refused, the stricter of the two published limits. The build is repeatable byte for byte, and `--check` fails when the ZIP is out of date.
- Proven in Claude.ai (owner's account): the same ZIP bytes, named `.skill`, replaced the Signal planner skill (v1 → v2, on, new text shown). The Add → Upload plugin page takes a skill as `.skill`, `.zip` or `.md`. "Upload new version" on an existing skill takes only `.skill` or `SKILL.md`, so the README's step for new users uses Add → Upload plugin.
- `tests/test_planner_zip.py`: the committed ZIP is current and folder-rooted. A missing SKILL.md, missing frontmatter, a name that doesn't match the folder, a bad folder name, an empty or 201-character description and a stale ZIP each fail.

### Changed

- `README.md` rewritten for launch day: what Signal is, the one-message install, what setup does, what's inside, Signal Secure, the Planner in Claude.ai in 3 steps, and Mac only for now. It drops the old "private repo" and "check only" lines.
- `tests/test_marketplace.py` now checks the README's one message (not the old two `/plugin` lines) against `marketplace.json`, `plugin.json` and the git remote.
- This repo's rules moved from `CLAUDE.md` to `.claude/CLAUDE.md`. The repo root is also the plugin root, and `claude plugin validate --strict` warned that a root CLAUDE.md is not loaded by plugins. Claude Code still reads `.claude/CLAUDE.md` as project instructions. `--strict` now passes. The validator refuses a CLAUDE.md at the plugin root and checks the new file's line limit and status rule (2 new tests). `.claude/settings.local.json` is gitignored.

## [0.4.7] - 2026-11-22

The 3-branch rule for every new project repo: development → uat → production, one way only.

### Added

- `skills/signal-core/scripts/setup_branches.py`: makes `development`, `uat` and `production` (from the current branch; `main` stays), switches to `development`, pushes all 3, and makes `development` the default branch on GitHub with `gh`. Without a GitHub repo or a `gh` sign-in it prints one simple step. Running it twice changes nothing.
- `skills/signal-core/templates/hooks/branch-guard`: a local pre-push guard (free GitHub, no cost). It blocks a push to `production` that isn't on `uat` yet, a push to `uat` that isn't on `development` yet, and any force push or delete of `uat` or `production`, with a short message saying what to do instead.
- Public repos also get GitHub branch protection on `uat` and `production`: no force push, no delete, linear history (no PR merge commits), and the rules hold for admins too. No pull request is required, so the owner's fast-forward push still works. Proven on a real throwaway public repo: as admin, with the local guard off, GitHub refused the force push, the delete and the PR merge commit, and took the fast-forward push. With admins exempt (the first setting), GitHub had let the admin make a merge commit, and requiring a PR would have blocked the owner's own push. Known gap: the PR Rebase and Squash buttons still make new commits; no free setting stops them (GitHub refuses linear history with both turned off), so the rule says never to use them for `uat` or `production`. Private repos skip it with one line: "Local guard is on. GitHub protection needs a public repo or GitHub Pro."
- `skills/signal-core/references/branching.md`, named in signal-core's file table; routing case #23.
- `tests/test_setup_branches.py`: new folder, repo with `main`, running twice, an existing pre-push hook, public vs private vs not signed in (fake `gh`), and real pushes to a bare remote: blocked to production, blocked to uat, allowed after uat, force push and delete blocked, other branches free.

### Changed

- Both Signal `pre-push` templates (core and Flutter) call `branch-guard` first when it is installed. This repo's own `.githooks/pre-push` matches; this repo's branches are unchanged.

### Fixed

- `tests/test_check_laptop.py`: the disk-gate test forces a too-small disk again (it patched a constant `check_disk` stopped using in 0.4.4, so it only passed on a nearly full disk).

## [0.4.6] - 2026-11-20

Two fixes before the owner's fresh-account run.

### Fixed

- **"Ready" needs the right device row.** "सगळं तयार आहे" now requires nothing ✗ **and** a ✓ on **Phone connected** (phone path) or **Virtual phone** (emulator path). `flutter doctor`'s "Connected device" line is never used for this (it also counts macOS and Chrome). Tests in `tests/test_setup_device.py`.

### Changed

- **Signal in a new Standard account while the repo is private:** a read-only copy of the plugin in `/Users/Shared/signal-by-rohan` (made with `git archive` from the committed branch, readable by every user). `FRESH-ACCOUNT-TEST.md` has the steps and the exact message for that account.
- Privacy scan: `/Users/Shared/` (macOS's public shared folder) is not a home-folder path. Test in `tests/test_validate.py`.

## [0.4.5] - 2026-11-20

The last setup step: a real phone or a virtual phone, then "सगळं तयार आहे".

### Added

- **Phone path:** with an Android phone the emulator rows show "गरज नाही", the screen shows 7 cards one at a time (Settings → About phone → Build number 7 taps → Developer options → USB debugging → cable → Allow), and a **Phone connected** row reads `adb devices -l` (with a Marathi fix line for "unauthorized" or "not found").
- `skills/setup/scripts/setup_device.py emulator`: picks the system image from `sdkmanager --list` (installed platform + chip, exact names only), installs it with the emulator, creates `student_phone` (never overwrites one), starts it and waits until Android has fully started. A licence prompt stops it (exit 7); nothing is ever typed into it.
- **Final screen:** "सगळं तयार आहे" when nothing is ✗, with the Flutter / Android toolchain / Connected device lines of `flutter doctor` (`check_laptop.py --doctor`).
- `docs/setup/FRESH-ACCOUNT-TEST.md`: the owner's checklist for the real run on a new Mac user account.
- `tests/test_setup_device.py`: image choice (exact names, right chip, fallback), adb parsing, the phone row with a fake adb, skipped rows, the licence stop, never recreating a virtual phone, the virtual-phone folder following `$HOME`, and the doctor-line filter.

### Fixed

- Virtual phones are created where the checker looks: `ANDROID_AVD_HOME` / `ANDROID_USER_HOME` / `ANDROID_EMULATOR_HOME` are always set (avdmanager otherwise used the real home folder).

## [0.4.4] - 2026-11-20

Android Studio install step for Mac, and a disk gate that depends on the student's phone.

### Added

- **Phone question** (screen card + one chat question): "तुमच्याकडे Android phone आहे का?". Yes: disk gate 14 GB (Android 8 + Flutter 4 + download 2); no: 22 GB (emulator). Saved in `choices.json`, asked once. `check_laptop.py --phone yes|no`.
- `skills/setup/scripts/install_studio.py`:
  - `install --student-accepted-terms`: refuses without the terms click. Reads developer.android.com/studio for the .dmg for the Mac's chip and its SHA-256, downloads and checks it (a broken download is deleted and fetched once more), copies Android Studio into `/Applications` (or `~/Applications` when this user can't write there, so never a password), verifies the code signature, then deletes the .dmg. Never overwrites an existing Android Studio.
  - `open-wizard`: opens Android Studio so the Setup Wizard starts.
  - `after-wizard`: waits for the SDK; adds the official command-line tools (SHA-256 from the same page) into `cmdline-tools/latest` if missing; never overwrites; re-checks.
- Screen: Android Studio terms card ("मी accept करतो" + link to the terms), install progress (download, checksum, copy, verify, wizard, command-line tools, done), and a Setup Wizard card that shows one click at a time.
- `tests/test_install_studio.py` (fake app in a real .dmg, fake page, fake Applications): no terms click → nothing runs; copy + signature + .dmg removed; existing app untouched; checksum mismatch; after-wizard waits, adds the command-line tools, never overwrites. Phone-gate tests in `tests/test_check_laptop.py`.

### Changed

- Test-only switch `SIGNAL_TEST_APPS_DIR` (the checker looks at a fake Applications folder); students never set it.

## [0.4.3] - 2026-11-20

Four small fixes to the Flutter install step, and a Rosetta recheck.

### Changed

- **Zip cleanup:** after a good install (checksum OK and `flutter --version` works), the downloaded Flutter zip (~2 GB) is deleted from `~/signal-setup/downloads`. If the first run fails, the zip is kept and the install stops with a Marathi message.
- **Undo path:** `install_flutter.py` copies itself to `~/signal-setup/` at install time, and the PATH block's comment points there (`python3 ~/signal-setup/install_flutter.py --undo`), so the undo line still works after a plugin update.
- **Disk gate: 22 GB** (Android 16 + Flutter SDK 4 + the Flutter zip 2 while installing). The row shows the breakdown on screen.
- **Rosetta recheck:** the full text of 11 docs.flutter.dev install and platform pages has no mention of Rosetta (the old macOS Android page is a 404). Not needed per the docs; nothing built. SETUP-PLAN has a plan-only section for the macOS pop-up way, with no password typed by Claude.

### Added

- Tests: the zip is gone after a good install and kept when the first run fails; the undo copy exists, the block points to it, and undo through the copy restores the file exactly.

## [0.4.2] - 2026-11-20

Flutter install on a Mac: when the Flutter row is ✗, the student sees "Flutter install करतोय…" and a few minutes later the row turns ✓. No typing, no password.

### Added

- `skills/setup/scripts/install_flutter.py`: downloads the official stable zip for the Mac's chip (arm64 / x64) from Flutter's own release list, checks its SHA-256 (a broken download is deleted and fetched once more, then it stops), unzips into `~/develop/flutter`, adds Flutter to PATH (D6), runs `flutter --version` once, and re-runs the check. Stops with a Marathi message on a space in the home path, an unknown shell, or an existing `~/develop/flutter` (never overwritten). `--undo` restores the shell settings file exactly.
- **D6 (PATH):** one block in `~/.zprofile` (zsh; `~/.bash_profile` for bash), backup first, never twice, start/end markers; the student is told in Marathi with the one-line undo.
- Screen: an "Install स्टेप" card with Download (%), checksum, Unzip, PATH, first run ("थोडा वेळ लागेल") and done.
- The Flutter row now also looks where a new Terminal looks (the login shell), so it turns ✓ right after the PATH block is added.
- `tests/test_install_flutter.py` (fake release, fake home): full flow, second run doesn't add the block twice, a fresh login shell finds the new flutter, the row is ✓, undo restores the file exactly (4 file shapes), checksum mismatch stops and deletes only the download, a space in the path stops, an existing folder is untouched.

### Changed

- Word rule: install instead of बसव… (check rows, screen, SKILL.md, mockup). Earlier "D6" for the licence click is now D7.

## [0.4.1] - 2026-11-20

The first real install step: the Android licences card.

### Added

- **Licence card** on the setup screen: the licences not yet accepted, each with a link to its full text, and one button **"मी accept करतो"**. Claude then asks once in chat "card वर accept केलं का?"; only a हो runs the accept step. No click, nothing happens.
- `skills/setup/scripts/licences.py`: `list` (read-only; answers "n" to every Accept prompt) and `accept --student-accepted --ids …` (runs `flutter doctor --android-licenses`, answers "y" only to the ids on the card). It refuses without the flag or for an id not on the card. Proven on a Mac: licences 7/8 → all accepted, `flutter doctor` Android toolchain ✓.
- **First card** (always first, on screen and in chat): "Claude काही वेळा permission मागेल. प्रत्येक वेळी Yes दाबा."
- **Fresh-Mac line** (screen and chat): "Mac वर popup आला तर Install दाबा. मग इथे परत या." Not tested yet (no fresh Mac).
- `tests/test_licences.py`: a fake licence tool proves no "y" reaches an Accept prompt without consent, only card ids get "y", each prompt is answered once (including the stray-newline case), and the CLI refuses without the click.

### Fixed

- A licence-driver bug found before release: a newline after the review prompt made it answer twice, so the second "y" accepted a licence without a click. Each prompt is now answered exactly once, by position.

### Changed

- Marathi word rule: the English word people say (स्टेप, लाइन, permission, accept). Fixed in the check rows, the mockup and SETUP-PLAN (D4: "मी accept करतो").

## [0.4.0] - 2026-11-20

A new skill, `setup`: a student pastes one message and sees a true ✓ / ✗ list of their laptop. Check only: nothing is installed yet.

### Added

- **`skills/setup/`** (`/signal-by-rohan:setup`). `scripts/check_laptop.py` checks 14 rows read-only: OS, processor, free disk, RAM, Git, Flutter SDK, Android Studio, Android SDK, command-line tools, Android licences, Java (bundled with Android Studio), emulator acceleration, a virtual phone, and Signal itself. Each row has a status (ok / warning / missing), the version found and a one-line reason in Marathi. It writes `setup-check.json` (+ `setup-check.js`) and opens `templates/setup-screen.html`, which shows the rows. It never installs, deletes, changes PATH or settings, accepts a licence or uses sudo. The 16 GB disk gate is a stop for students and a warning on the owner's laptop (`owner`).
- **macOS: proven** (14 rows match manual checks on a real Mac). **Windows: written, not tested** (every Windows row says so on screen).
- **One message, same chat** (decision D2): the student's message installs the plugin, finds its `installPath` and has Claude read `skills/setup/SKILL.md` from there, so no `/reload-plugins` or new chat is needed. Tested in one fresh chat. The message is in the README.
- `tests/test_check_laptop.py`: a fake missing-Flutter case shows ✗ with the Marathi reason, the licence parser, the disk gate, and guards that the script never runs a changing command.
- `docs/setup/`: the setup plan with locked decisions D1–D5, the screen mockup, screenshots and the one-message test transcript.

## [0.3.0] - 2026-11-18

A new skill, `app-planner`: the first planning skill that runs inside the user's own Claude Code.

### Added

- **`skills/app-planner/`.** Input: a recipe file and the chosen DESIGN.md (plus, optionally, a screen kit's `registry.json`). Output: one plan file with the product concept, the design block (tokens copied from the DESIGN.md, no getdesign commands), font, painters, the 5-tab map, every screen by phase, asset notes and a tally. Three new sections: **MVP** (15–25 screens, each marked `[MVP]`), **Roadmap** (`Roadmap Phase 2`, `3`… each with a "Why later" line) and **Modules needed** (per MVP screen: modules and the kit screen that already covers its UI). Modules include `backup` (a file saved and imported back), separate from `export` (a report that only goes out).
- `references/plan-format.md` (section order and line formats), `references/play-policy.md` (Play rules per module: never full-screen intent or `USE_EXACT_ALARM`; `SCHEDULE_EXACT_ALARM` only with the user's grant and an in-app reason screen, for reminders where the time matters; Play Billing for upgrades; ad consent; Health apps declaration), `templates/recipe.md` (facts only, the rest OPEN).
- `scripts/check_plan.py`: proves a plan keeps the rules. MVP size, one modules row per MVP screen, every kit slug exists in the registry, every later screen is in exactly one roadmap phase, 5 tabs, no getdesign command, no full-screen intent or `USE_EXACT_ALARM`, `SCHEDULE_EXACT_ALARM` only with a listed reason screen, the health declaration note, and a matching tally. `--list-slugs` prints a registry's slugs.
- `tests/test_check_plan.py`: a good plan passes, and each check fails on a plan that breaks it.

### Changed

- **D-010** supersedes D-004 for in-Claude-Code planning. Repo rule 7 now names the two planning homes. `signal-core` points full app plans to `app-planner`. No routing answer key changed.

## [0.2.3] - 2026-11-08

Fixes for the 7 unclear points from Signal's first real test (Step 1 of a Flutter app). Each is now a rule, with a test or a routing case.

### Changed

- **A pasted plan is the Planner's plan.** When the owner's prompt contains the plan, the Builder writes it to `docs/PLAN.md` as given, with no "DRAFT" label. An `empty` folder with the plan in the prompt goes ahead as a build step. Core routing case #21.
- **A pasted full scope is the yes.** The scope card goes in the report, and Claude asks again only for anything beyond it (`signal-core` hard rule 5, `scope-card.md`). Core routing case #22.
- **The setup step creates the upload key** outside the repo, as a scope-card item the owner approves, so `./verify` (which ends in a signed release build) passes on day 1. Flutter routing case #21.
- **Emulator vs real phone.** An emulator is fine for setup and UI steps. A real phone is required for phone checks and before any release; if only an emulator is attached for those, ask. Flutter routing cases #22 and #23.
- **phone-testing is not loaded for a routine first run** on the emulator (written into the router row). Flutter routing case #23.
- **Dashboard vs push: the stale-count loop is broken.** The unpushed count leaves out commits that change only the dashboard data file. Commit the work, refresh, then commit the data file on its own. The report states the live count from git.
- **signal-data.js format.** The header no longer claims "valid JSON between the first '{' and the last '}'" (the header itself held braces). The template is now in exactly the form the updater writes: JSON, with a `prettier-ignore` line so formatters leave it alone. The updater still reads a formatter's rewrite and writes JSON back.
- The uncommitted count also leaves out the data file itself (it was counting its own refresh).

### Checked

- Tests: the stale-count loop (push, refresh, data-only commit: count stays 0; real work still counts), the template equals the updater's own output, and its header has no braces and ends with `prettier-ignore`. Prettier 3.9.10 leaves the template and this repo's data file unchanged; without the line, it unquotes the keys.
- The answer-key log has a row for every new case (new cases only; no old answer changed).

## [0.2.2] - 2026-11-08

### Added

- `.claude-plugin/marketplace.json`: the repo is now a plugin marketplace named `signal-by-rohan` with one plugin, `signal-by-rohan`. README has the two install lines.
- `tests/answer-key-log.md` and `tests/test_answer_keys.py`: a routing answer key changes only with a written reason. Each cases file has a fingerprint of its answer columns, and the newest log row must carry it. Repo rule 8 in CLAUDE.md.
- Router tests for the four rules below.

### Changed

- New code uses current APIs; old code stays unless the owner asks. This hard rule wins over Rule #1 for new code (Rule #1 is about structure and patterns, not old APIs). Two new red flags.
- A golden lock changes only after the owner's explicit "yes" in the chat, and the commit message records it (lock name, the owner's words, date). Replaces the "approval flag" wording. Routing case #10's key rule changed to match (logged).
- Detection is re-run right after an app is created (`signal-core` and `signal-flutter`).
- Kotlin apps get only three templates: the release guard, the release script and pre-push, adapted to Gradle. D-008 updated. A Kotlin setup is "Not proven" until each refusal is shown in that app.

### Checked

- `claude plugin validate` (Claude Code 2.1.309) passes on the marketplace file, also with `--strict`. A local install into a throwaway config folder listed both skills at 0.2.2.
- Detection on a scratch folder: `empty` before `flutter create`, `flutter` after.

## [0.2.1] - 2026-11-08

### Added

- `signal-flutter/references/notifications-and-background.md`: the notification permission (Android 13+), channels, exact vs inexact alarms (Android 14 denies exact alarms by default; `USE_EXACT_ALARM` is for calendar and alarm apps only), WorkManager's 15-minute minimum, background entry points, push tokens, phone makers' battery limits, and a debug order for "works on the emulator, not on my phone". Facts checked on developer.android.com today; the rest is marked "Not verified".
- Routing tests: `auth-and-security` loads only on a release, an audit or an auth/sensitive-storage/secrets task; notification tasks load the new reference; the router has one loading rule; the closed test is treated as per app.

### Changed

- Router rows tightened after blind run 3: `localisation`, `phone-testing`, `firebase` (Firebase Auth setup), and `testing` for quick fixes.
- Router: one loading rule. Load the mode's "always add" files plus every row that matches the task, and only those. "Most tasks need one to three" is gone.
- Router: `auth-and-security` is in every Flutter release's "always add" set. Otherwise it loads only for auth, sensitive-data storage or secrets changes. A new Android permission now routes to `play-store-release` (Data safety).
- New topic row and red flag for notifications and background work. Routing case #18 loads it.
- `play-store-release.md`: whether the closed test is per app stays "Not verified", but the rule is to treat it as per app, to be safe.

### Checked

- Blind Flutter routing, run 3 (a fresh agent, both routers only): mode 20 of 20, but reference sets 13 of 20. Nothing was missing; every miss was an extra file. The new "every matching row" rule made broad rows match too often: `localisation` (any label), `phone-testing` (any screenshot), `testing` on a quick fix, `auth-and-security` for signing files.
- Those rows were tightened: `localisation` only when detection shows l10n, a new language or a formatting change; `phone-testing` only for device-only bugs and checks, not the routine screenshot; quick fixes add `testing` only for an existing test or golden; release signing stays in `android-build-and-signing`. The `firebase` row now names Firebase Auth setup, and case #8 expects `firebase` (runs 2 and 3 both loaded it).
- Run 4 (another fresh agent): mode 20 of 20, reference sets 20 of 20 (19 of 20 against the old #8), key rules 17 of 20. The 3 key-rule misses (#6 undeployed index, #7 idempotency key, #11 partial translations) are rules that live in the references, which the blind runs don't read.

## [0.2.0] - 2026-11-08

### Added

- `signal-flutter` skill (Step 2, Android first): a router that sits on top of `signal-core`. Rule #1 is to follow the app's existing structure and state management. Signal's defaults (feature-first, Riverpod without codegen, go_router) apply to new apps only, and an app is never migrated unless the owner asks.
- 13 Flutter references: architecture and state, UI and responsive layout, offline and storage (Drift migration procedure), Firebase, APIs, auth and security, performance, testing (golden locks, flaky-test quarantine), localisation, crash reporting, Android build and signing, Play Store release, phone testing. Version-specific Play and SDK facts cite the official page; anything not checked says "Not verified".
- Flutter app templates: strict `analysis_options.yaml`, `verify` (secrets, format, analyze, tests with coverage reported, release build), `signal_release_guard.gradle`, `build_stamp.dart`, `release.sh`, `pre-push`.
- The release guard runs inside Gradle, so even a hand-run `flutter build appbundle` is checked. It refuses a release with: missing or debug signing, a keystore inside the repo, a debuggable build, R8 off, Google's test ad ID or a `SIGNAL_DEBUG_` marker in the compiled app, or a sandbox or missing build stamp. After a refusal, the bundle is deleted.
- `tools/prove_flutter_templates.py`: builds a throwaway Flutter app outside the repo, applies the templates, and proves 14 cases. `verify` passes on the clean app; pre-push blocks a test ad ID and a tracked secret; `release.sh` refuses a test ad ID, missing signing and the sandbox stamp; the guard refuses a hand build without `APP_ENV`, a debug marker, a missing stamp, the debug key, a debuggable build, R8 off and a keystore in the repo; then the clean release archives the AAB, symbols, mapping and SHA-256. Result: 14 of 14.
- Tests: `test_flutter_templates.py` (each verify, release.sh and pre-push check fails on bad input, using stub `flutter` and `dart`); `test_flutter_routing_cases.py` with 20 Flutter routing cases.
- Decisions D-007 (crash reporting: Crashlytics for Flutter, Sentry free for web; disclosures in the same step), D-008 (Kotlin apps: Android build and Play release only), D-009 (distribution).

### Changed

- `signal-core` points `flutter` and `android-native` projects at `signal-flutter`. `monitoring.md` names the D-007 defaults, and `release-basics.md` names where the Android detail now lives.
- The validator requires every skill template that starts with `#!` to be executable.

### Checked

- Third blind routing check of `signal-core` (SKILL.md only, 20 cases): the expected mode in 20 of 20. The exact reference sets matched in 16 of 20; the 4 others added a file (`always-on` three times, `scope-card` once) and missed none.
- Blind Flutter routing check, both routers only. Run 1: mode 19 of 20, reference sets 15 of 20. The router wording was then tightened (when `architecture-and-state` loads, golden locks, Play-only bugs, permissions), and 5 expected rows were settled by the clarified rules (#4, #6, #7, #8, #10). Run 2, a fresh agent: mode 20 of 20, reference sets 19 of 20 (#8 also loaded `firebase`, nothing missing), and key rules 20 of 20.

## [0.1.0] - 2026-11-08

### Added

- `signal-core` skill: a router that covers project detection, the project's CLAUDE.md, mode choice, hard rules, the proof gate, the dashboard and the Signal report.
- 12 reference files: detection, quality bar, proof gate, scope card, always-on habits, debugging, fresh eyes, git safety, handoff, human steps, release basics, monitoring.
- Templates: project CLAUDE.md, DECISIONS.md, scope card, Signal report, pre-push hook, git-safety hook for Claude Code, offline dashboard plus its data file.
- Scripts: `detect_project.py`, `check_diff.py` (quality-bar diff check), `update_dashboard.py`.
- `tools/validate.py` (skill validator adapted from an earlier skill packager) and `tools/privacy_scan.py`.
- `./verify` command, used as the git pre-push hook.
- Tests with fixture projects for every detection type, plus 20 routing cases.
- Router wording checked by two blind model runs: the first chose the expected mode in 19 of 20 cases, and after the wording was tightened the second chose it in 20 of 20.
