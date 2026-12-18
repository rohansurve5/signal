// Signal dashboard data, read by dashboard.html. Update it with update_dashboard.py.
// The data object below is JSON, written by that script. The prettier-ignore
// line stops code formatters from rewriting it. If a formatter rewrites it anyway (unquoted
// keys, single quotes, trailing commas), the script still reads it and writes JSON back.
// prettier-ignore
window.SIGNAL_DATA = {
  "schema": 1,
  "project": "Signal (Builder)",
  "updated": "2026-12-18T11:06:38+05:30",
  "journey": {
    "stages": [
      {
        "name": "Idea",
        "state": "done"
      },
      {
        "name": "Plan",
        "state": "done"
      },
      {
        "name": "Design",
        "state": "done"
      },
      {
        "name": "Build",
        "state": "current"
      },
      {
        "name": "Test",
        "state": "todo"
      },
      {
        "name": "Play Store",
        "state": "n/a"
      }
    ]
  },
  "now": [],
  "next": [
    "27 Nov: make the GitHub repo public (the README ZIP link works from then)",
    "Owner's real run on a fresh macOS user account (docs/setup/FRESH-ACCOUNT-TEST.md)",
    "Later: Windows"
  ],
  "waitingOnYou": [
    "Remove gh's extra delete_repo permission: gh auth refresh -h github.com --remove-scopes delete_repo (approve in the browser)",
    "OK to merge the resume-download branch into main",
    "Do the fresh-account run with docs/setup/FRESH-ACCOUNT-TEST.md and paste the results back"
  ],
  "features": [
    {
      "name": "Claude Code finds out what kind of project it is in, and stops to ask when it is unclear",
      "status": "proven",
      "proof": "detect_project tests pass on 8 fixture projects + 10 edge cases"
    },
    {
      "name": "Shortcuts (skipped tests, removed assertions, silenced lint, lowered thresholds) are caught before anything is called done",
      "status": "proven",
      "proof": "check_diff tests: every rule fires on a real git diff, clean work passes"
    },
    {
      "name": "A push is blocked unless every check passes",
      "status": "proven",
      "proof": "pre-push gate tests (pass, fail, missing verify) + this repo's own push"
    },
    {
      "name": "No private data can leave the repo unnoticed",
      "status": "proven",
      "proof": "privacy scan clean; tests show it catches paths, emails, phones, keys and private names"
    },
    {
      "name": "You see progress by double-clicking one file, no internet needed",
      "status": "proven",
      "proof": "opened from file:// in Google Chrome (headless): 6 journey stages, 9 features, live alerts; without its data file it shows the 'No data yet' box"
    },
    {
      "name": "Claude picks the right mode (quick fix, build step, debug, release, audit) for a request",
      "status": "proven",
      "proof": "blind model check with only SKILL.md: 20 of 20 modes in runs 2 and 3 (run 1: 19 of 20)"
    },
    {
      "name": "Every task ends with a Signal report in one fixed format",
      "status": "claude-says",
      "proof": "template and rules exist; not yet used on a real app"
    },
    {
      "name": "Claude follows each Flutter app's own structure and state management, and loads only the Flutter rules a task needs",
      "status": "proven",
      "proof": "blind check with only the two routers, run 4 (fresh agent): 20 of 20 modes, 20 of 20 exact rule sets, 17 of 20 key rules (the 3 misses live in references the blind run doesn't read)"
    },
    {
      "name": "A Play release with a test ad, the debug key, missing signing or a sandbox build is refused before it can be uploaded",
      "status": "proven",
      "proof": "throwaway app: 14 of 14 cases (each guard refuses for the right reason and deletes the bundle; the clean release archives the AAB, symbols and SHA-256)"
    },
    {
      "name": "Every push of a Flutter app runs format, analyze, tests and a real release build first",
      "status": "proven",
      "proof": "verify and pre-push templates: 19 unit tests show each check failing, plus the throwaway app's push being blocked"
    },
    {
      "name": "Flutter rules for storage, Firebase, APIs, security, notifications and background work, speed, tests, languages, crash reporting and Play release",
      "status": "claude-says",
      "proof": "14 references written and checked by the validator; not yet used on a real app"
    },
    {
      "name": "A routing answer key can't change without a written reason",
      "status": "proven",
      "proof": "test_answer_keys: fingerprint of each answer table must match the newest row of tests/answer-key-log.md; a changed answer fails it"
    },
    {
      "name": "Signal installs into Claude Code from one pasted message, from its own marketplace",
      "status": "proven",
      "proof": "test_marketplace checks the README message against marketplace.json, plugin.json and the git remote; steps 1-3 of the message, run against the private GitHub repo in a throwaway config, installed signal-by-rohan@signal-by-rohan 0.4.7 with skills/setup/SKILL.md at its installPath"
    },
    {
      "name": "The dashboard's unpushed count stays right after its own commit, and code formatters leave its data file alone",
      "status": "proven",
      "proof": "test_dashboard: push, refresh, data-only commit keeps the count at 0; real work still counts; template equals the updater's output; Prettier 3.9.10 leaves it unchanged"
    },
    {
      "name": "Web building rules",
      "status": "planned",
      "proof": ""
    },
    {
      "name": "Setup check: one command shows a true ✓ / ✗ list of a student's Mac (14 rows, Marathi reasons)",
      "status": "proven",
      "proof": "real run matches 14 manual checks on this Mac; fake missing-Flutter case shows ✗ with the Marathi reason; tests/test_check_laptop.py in ./verify"
    },
    {
      "name": "A student needs one message only: it installs Signal and runs the check in the same chat",
      "status": "proven",
      "proof": "one fresh claude -p chat: installed, checked, screen opened, Marathi summary; 6 turns, 0 denials (docs/setup/screens/one-message-test.txt)"
    },
    {
      "name": "Android licences card: accepted only after the student's click and हो in chat",
      "status": "proven",
      "proof": "owner's Mac: 7/8 → all accepted, flutter doctor Android toolchain ✓; tests/test_licences.py (no y without consent)"
    },
    {
      "name": "Flutter install on a Mac: download, checksum, unzip, one PATH block (backup, markers, undo), row ✓",
      "status": "proven",
      "proof": "fake home with the real 3.50.1 download: checksum match, fresh shell finds it, row ✓, second run stops, undo exact; tests/test_install_flutter.py"
    },
    {
      "name": "Android Studio install on a Mac: terms card, official .dmg with checksum, copy, signature check, command-line tools",
      "status": "proven",
      "proof": "fake home with the real 1.5 GB .dmg and 156 MB command-line tools: checksum, copy, codesign, rows ✓; tests/test_install_studio.py"
    },
    {
      "name": "Android Studio Setup Wizard with one-click-at-a-time cards, on a real student Mac",
      "status": "planned",
      "proof": "needs the fresh macOS user account"
    },
    {
      "name": "Virtual phone (emulator path): image from sdkmanager --list, student_phone created and fully started",
      "status": "proven",
      "proof": "fake home: android-36 google_apis_playstore arm64-v8a, booted in 40 s; 4.3 GB measured; tests/test_setup_device.py"
    },
    {
      "name": "Phone path: cards one at a time and a Phone connected row from adb",
      "status": "claude-says",
      "proof": "fake adb output only; no phone connected on the owner's Mac"
    },
    {
      "name": "Final screen 'सगळं तयार आहे' with flutter doctor Android lines",
      "status": "proven",
      "proof": "owner's Mac (read-only check): ready, Flutter ✓, Android toolchain ✓"
    },
    {
      "name": "Setup check on Windows",
      "status": "planned",
      "proof": "written, not tested: no Windows laptop yet"
    },
    {
      "name": "Every new project gets development, UAT and production branches, and work can only move up one step at a time",
      "status": "proven",
      "proof": "tests/test_setup_branches.py (15 tests, real pushes to a bare remote, fake gh) + a real public throwaway repo: as admin with the guard off, GitHub refused force push, delete and a PR merge commit on uat and production; the fast-forward push went through; a second run changed nothing"
    },
    {
      "name": "The Planner ships as a ZIP that Claude.ai accepts (skill folder at the top, name = folder)",
      "status": "proven",
      "proof": "tools/build_planner_zip.py + 10 tests; Claude.ai (owner's account, 2026-11-22): the same ZIP bytes as .skill replaced Signal planner v1 → v2 ('Replaced Signal planner'), on, new description and lines shown. The Add → Upload plugin page lists .zip for skills; 'Upload new version' takes only .skill or SKILL.md"
    },
    {
      "name": "Setup downloads survive slow, broken internet: resume from saved bytes, 6 tries, rerun continues, Mac kept awake, real error logged",
      "status": "proven",
      "proof": "tests/test_downloads.py: fake server cuts at 30% and 70%, each byte sent once; a downloader that restarts from 0 fails 6 tests. Real Google download killed and rerun: continued from byte 41943040 (HTTP 206). Real sandbox Flutter install: 2.1 GB, Flutter row ✓"
    }
  ],
  "playStore": [
    {
      "item": "Signal is a set of Claude Code skills, not a phone app",
      "state": "n/a",
      "note": "This section is for app projects"
    }
  ],
  "alerts": {
    "unpushedCommits": 0,
    "lastFullCheck": {
      "when": "2026-12-18T11:06:38+05:30",
      "result": "passed",
      "summary": "verify: PASSED (validator 27/27, 344 tests OK, quality bar 0 violations); v1.1.0 adds /signal:design"
    },
    "other": [
      "Kotlin template setup (guard, release script, pre-push adapted to Gradle) is Not proven: the proof runner covers Flutter only",
      "The Claude in Chrome extension can't open file:// pages, so dashboard screenshots use headless Chrome",
      "PR Rebase/Squash into uat or production can still add new commits on GitHub (no free setting stops it); the rule says never use them"
    ],
    "branch": "development",
    "remote": "origin/development",
    "uncommittedFiles": 16,
    "gitFactsAt": "2026-12-18T11:06:38+05:30"
  },
  "decisions": [
    {
      "id": "D-001",
      "decision": "Name is Signal; install name and command prefix is signal-by-rohan",
      "date": "2026-11-08"
    },
    {
      "id": "D-002",
      "decision": "Main track is Flutter, Android first. Kotlin apps get core rules + Android release only",
      "date": "2026-11-08"
    },
    {
      "id": "D-003",
      "decision": "No paid CI: the gate is a local ./verify plus a git pre-push hook",
      "date": "2026-11-08"
    },
    {
      "id": "D-004",
      "decision": "Planning (interview, research, feature list) lives in the Planner, not the Builder",
      "date": "2026-11-08"
    },
    {
      "id": "D-005",
      "decision": "The repo is a Claude Code plugin; skills carry their own scripts",
      "date": "2026-11-08"
    },
    {
      "id": "D-006",
      "decision": "The dashboard reads signal-data.js through a script tag (works from file://)",
      "date": "2026-11-08"
    },
    {
      "id": "D-007",
      "decision": "Crashlytics for Flutter, Sentry free for web; privacy policy and Data safety in the same step",
      "date": "2026-11-08"
    },
    {
      "id": "D-008",
      "decision": "Kotlin apps: core + Android build/signing + Play release only, no Kotlin coding guide",
      "date": "2026-11-08"
    },
    {
      "id": "D-009",
      "decision": "Plugin marketplace install, public repo on launch day, Planner as ZIP, landing page in Step 6, no MCP",
      "date": "2026-11-08"
    },
    {
      "id": "D-011",
      "decision": "Student setup: one pasted message installs the plugin and has Claude read skills/setup/SKILL.md in the same chat (no /reload-plugins)",
      "date": "2026-11-20"
    },
    {
      "id": "D-012",
      "decision": "Licence click reaches Claude by one chat question (card वर accept केलं का?), no server",
      "date": "2026-11-20"
    },
    {
      "id": "D-013",
      "decision": "Flutter PATH: one marked block in the shell settings file (~/.zprofile), backup first, never twice, one-line undo (setup D6)",
      "date": "2026-11-20"
    },
    {
      "id": "D-014",
      "decision": "Disk gate asks about the student's Android phone: 14 GB with a phone, 22 GB with the emulator (setup D8)",
      "date": "2026-11-20"
    },
    {
      "id": "D-015",
      "decision": "Last step: phone path skips the emulator (cards + adb row); emulator path creates one student_phone; final screen 'सगळं तयार आहे'",
      "date": "2026-11-20"
    }
  ],
  "openQuestions": [
    "Keep the Phase 1 audit (docs/01-audit-report.md) private and out of git? It is gitignored for now."
  ]
};
