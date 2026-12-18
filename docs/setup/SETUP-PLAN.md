# Signal setup: plan (no install code yet)

Status: **0.4.5: the whole Mac flow is built: check, licences, Flutter, Android Studio, phone or virtual phone, "सगळं तयार आहे". Next: the fresh-account run (docs/setup/FRESH-ACCOUNT-TEST.md).** (`skills/setup/`: read-only check + real ✓ / ✗ screen, proven on macOS;
Windows written, not tested). Nothing installs yet. Install code waits for the owner's approval.
Screenshots: `docs/setup/screens/` (`mockup-*.png`, `real-check-mac.png`).
Mockup: `docs/setup/setup-mockup.html` (open by double-click; `?state=checking|results|installing|waiting|done` shows one state).

## 1. Goal

A student who has never coded pastes **one message** into Claude Code. Signal checks the laptop, opens a
screen with ✓ for what is installed and ✗ for what is missing, then installs the missing tools one at a
time by itself. The student only clicks when the computer itself insists on a human (an OS dialog, a
licence, a restart). Each of those clicks is one card on the screen, in simple Marathi, one at a time.
The end screen says **"सगळं तयार आहे"** and shows the Flutter and Android rows of `flutter doctor` green.

## 2. Where it lives

- New skill in this repo: `skills/setup/SKILL.md` (+ `references/mac.md`, `references/windows.md`,
  `templates/setup-screen.html`, `scripts/check_laptop.py`). Python standard library only (rule 3).
- In a plugin, skills are called `/<plugin>:<skill>`, so the command is **`/signal-by-rohan:setup`**.
  Getting the shorter **`/signal:setup`** would mean renaming the plugin to `signal`. That is the
  owner's decision (open question Q1).
- The student's screen and state file live in the student's home folder, at `~/signal-setup/` on Mac
  and `%USERPROFILE%\signal-setup\` on Windows. No project exists yet, so it can't go inside one.

## 3. The full flow

```
Student pastes the one message into Claude Code
  └─ Claude runs the shell install of Signal (claude plugin install … --marketplace …)
  └─ Student types /reload-plugins            (human step 0, see Q2)
  └─ /signal-by-rohan:setup runs
       1. Write ~/signal-setup/setup-screen.html + setup-data.js; open it in the browser
       2. State "Checking…": run every check (read-only), fill rows
       3. State "Results": ✓ rows with version, ✗ rows with what is missing; disk/RAM/OS gate first
       4. For each ✗ row, in the fixed order below:
            "Installing" (progress on that row) → if a human is needed: "Waiting for you" (one card)
            → re-check that row → ✓ or a plain-language error card
       5. Final check: flutter doctor -v + a test emulator boot
       6. State "All done": सगळं तयार आहे
```

The screen is a static page with no server. Claude rewrites `setup-data.js` after every step. The
page reloads that one script every 2 seconds (a `<script>` tag works on `file://`, `fetch` does
not). The page never runs commands itself; only Claude does.

### Fixed order (each step needs the one before it)

| #   | Step                                                                                                     | Needs                                      |
| --- | -------------------------------------------------------------------------------------------------------- | ------------------------------------------ |
| 0   | Gate: OS version, CPU type, free disk ≥ 22 GB since 0.4.3 (Android 16 + Flutter SDK 4 + Flutter zip 2 while installing; ≥ 32 GB recommended), RAM ≥ 8 GB (16 GB for the emulator) | –                                          |
| 1   | Git                                                                                                      | –                                          |
| 2   | Flutter SDK (+ PATH)                                                                                     | Git (Flutter uses git)                     |
| 3   | Android Studio (brings Java: the bundled JetBrains Runtime)                                              | –                                          |
| 4   | Android Studio first-run Setup Wizard → Android SDK                                                      | 3                                          |
| 5   | Android SDK Command-line Tools                                                                           | 4 (SDK folder exists)                      |
| 6   | Android licences                                                                                         | 2 + 5                                      |
| 7   | Windows only: emulator acceleration (Windows Hypervisor Platform) + restart                              | – (do early, the restart is the slow part) |
| 8   | Emulator system image + one virtual phone                                                                | 5, 6, (7)                                  |
| 9   | Final: `flutter doctor -v`, boot the virtual phone once                                                  | all                                        |

Signal itself is step "-1": it is installed by the pasted message before any of this runs.

### If the internet drops halfway

Can it resume? **Partly; not proven.**

- Every step is **check-first**: on any re-run, rows that are already ✓ are skipped. The student just
  pastes `/signal-by-rohan:setup` again and it carries on from the first ✗.
- Direct downloads (Flutter zip, Android Studio, command-line tools) go to `~/signal-setup/downloads/`
  with `curl -C -`, which resumes a partial file (curl option verified locally). Before unpacking, the
  file is checked: the size and checksum against the Flutter release list, or `unzip -t`. A broken file is
  downloaded again. It is never unpacked.
- SDK Manager / `sdkmanager` downloads: the docs say nothing about resuming (**Not verified**). The plan
  is to re-run the same install. Whether a half-written package is repaired or must be removed is
  unknown. Removing means deleting, which is forbidden without asking, so it becomes a card.
- The state file `setup-data.js` records the last step and error, so the screen shows "इंटरनेट बंद
  झालं. इंटरनेट सुरू झालं की पुन्हा चालू करा" ("The internet went off. Start again when it is back.")
  with the one command to paste.

## 4. The one message (final, tested: D2)

The student pastes this once, into one Claude Code chat. The exact text with the real GitHub owner is in
the repo README ("Set up a student laptop"); here the owner is written `<owner>` (privacy rule).

```
Set up my laptop with Signal. Do all of this in this chat, one step at a time:
1. Run: claude plugin marketplace add <owner>/signal-by-rohan
   (if it says the marketplace is already added, carry on)
2. Run: claude plugin install signal-by-rohan@signal-by-rohan
3. Run: claude plugin list --json and find the "installPath" of signal-by-rohan@signal-by-rohan.
4. Read skills/setup/SKILL.md inside that folder and follow it now, in this same chat. Do not ask me to type /reload-plugins or to open a new chat.
Talk to me in simple Marathi.
```

Why it works in the same chat: a skill installed during a chat can't be *called* in that chat
(D2), but the chat can still **read** the installed `SKILL.md` and follow it. Proof:
`docs/setup/screens/one-message-test.txt`.

**Blocker until launch day:** the repo is private, so step 1 fails for a student. It goes public on
course launch day (D3).

## 5. Tools: check / install / human clicks

Legend: **V** = Verified on an official page (link). **L** = checked on this Mac only (macOS 26.5,
Apple Silicon). **NV** = Not verified. Times and sizes are NV unless a link is given.

### macOS

| Tool               | Check                                                                                                                                                                                                                               | Install with no typing by the student                                                                                                                                                                                                                                                                                           | Human click                                                                                                                                                                                                                                             | Time         | Disk                                                                                                                                                                      |
| ------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Git                | `xcode-select -p` exits 0 (L); then `git --version` (L). Don't run `git` first: on a fresh Mac it pops the install dialog (NV)                                                                                                      | `xcode-select --install` (V [flutter manual](https://docs.flutter.dev/install/manual))                                                                                                                                                                                                                                          | macOS dialog: **Install**, licence **Agree** (NV), then **Done** (V, same link)                                                                                                                                                                         | 5–20 min NV  | NV                                                                                                                                                                        |
| Flutter SDK        | `flutter --version`, or `~/develop/flutter/bin/flutter --version` (L)                                                                                                                                                               | Download the stable zip from the [archive](https://docs.flutter.dev/install/archive), unzip to `~/develop/flutter` (no spaces, no admin, V [manual](https://docs.flutter.dev/install/manual)), add `export PATH="$HOME/develop/flutter/bin:$PATH"` to `~/.zprofile` (V, same link). No Homebrew: it asks for the admin password | none                                                                                                                                                                                                                                                    | 5–15 min NV  | NV (zip ≈ 1 GB+, NV)                                                                                                                                                      |
| Android Studio     | `/Applications/Android Studio.app` exists (L)                                                                                                                                                                                       | Pick `mac_arm.dmg` or `mac.dmg` by `uname -m` ([install](https://developer.android.com/studio/install), V), then `hdiutil attach`, copy to /Applications, detach (NV)                                                                                                                                                           | **Terms card first:** the download page makes you agree to the terms (V [install](https://developer.android.com/studio/install)), so the student ticks "I agree" on our card before Claude downloads. Possibly a Gatekeeper "Open" on first launch (NV) | 10–30 min NV | 1.5 GB download (V [studio](https://developer.android.com/studio)); 8 GB free for Studio, 16 GB with emulator (V [install](https://developer.android.com/studio/install)) |
| Android SDK        | `~/Library/Android/sdk/platforms` has `android-36` (L; path from [variables](https://developer.android.com/tools/variables), V)                                                                                                     | Open Android Studio once, then follow the Setup Wizard, which downloads the SDK (V [install](https://developer.android.com/studio/install))                                                                                                                                                                                     | Wizard: **Don't import → OK**, **Next**, **Standard**, **Next**, **Accept** on each licence (NV, the docs don't describe the screens), **Finish**, wait, **Finish**                                                                                     | 10–30 min NV | NV                                                                                                                                                                        |
| Command-line tools | `~/Library/Android/sdk/cmdline-tools/latest/bin/sdkmanager` exists (L)                                                                                                                                                              | Download the cmdline-tools zip (V [studio](https://developer.android.com/studio), 156 MB) into `sdk/cmdline-tools/latest/` (layout V [sdkmanager](https://developer.android.com/tools/sdkmanager))                                                                                                                              | none                                                                                                                                                                                                                                                    | 2 min NV     | ≈ 160 MB                                                                                                                                                                  |
| Android licences   | `flutter doctor` has no "licenses not accepted" line (L: this Mac still shows it)                                                                                                                                                   | `flutter doctor --android-licenses` (V [android setup](https://docs.flutter.dev/platform-integration/android/setup))                                                                                                                                                                                                            | **Licence card:** the student reads the summary and the link, then clicks "मी accept करतो" on the card. Only then does Claude answer the prompts (Q4)                                                                                                            | 1 min        | –                                                                                                                                                                         |
| Java               | `flutter doctor -v` Java line; the JetBrains Runtime is inside the app at `Contents/jbr` (L)                                                                                                                                        | none: comes with Android Studio (V [jdks](https://developer.android.com/build/jdks): "We recommend that you use the JBR")                                                                                                                                                                                                       | none                                                                                                                                                                                                                                                    | –            | –                                                                                                                                                                         |
| Emulator + phone   | `emulator -accel-check` says Hypervisor.Framework (L; V [accel](https://developer.android.com/studio/run/emulator-acceleration)); `~/.android/avd/*.avd` exists (L; V [avdmanager](https://developer.android.com/tools/avdmanager)) | `sdkmanager` the emulator + an arm64-v8a image (Apple Silicon) or x86_64 (Intel); the image name is NV. Then `avdmanager create avd` (V, deprecated in favour of `android emulator`)                                                                                                                                            | none                                                                                                                                                                                                                                                    | 10–20 min NV | NV (≈ 2–4 GB NV)                                                                                                                                                          |
| Signal             | `claude plugin list` shows signal-by-rohan (NV)                                                                                                                                                                                     | `claude plugin marketplace add` + `claude plugin install` (V [marketplaces](https://code.claude.com/docs/en/plugin-marketplaces))                                                                                                                                                                                               | type `/reload-plugins` (V [discover](https://code.claude.com/docs/en/discover-plugins))                                                                                                                                                                 | 1 min        | < 1 MB                                                                                                                                                                    |

### Windows (untested: no Windows machine here)

| Tool                  | Check                                                                                                                                                                                    | Install with no typing by the student                                                                                                                                                                                    | Human click                                                                                                                                                                                                                                                                            | Time            | Disk               |
| --------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------- | ------------------ |
| Gate                  | `wmic`/PowerShell for OS, CPU, RAM, disk; **stop** on ARM: "Windows machines with ARM-based CPUs aren't currently supported" (V [install](https://developer.android.com/studio/install)) | –                                                                                                                                                                                                                        | –                                                                                                                                                                                                                                                                                      | –               | –                  |
| Git                   | `git --version`                                                                                                                                                                          | `winget install --id Git.Git -e` (NV: winget is not on the allowed doc sites; Flutter links to [Git for Windows](https://docs.flutter.dev/install/manual), V)                                                            | **UAC "Yes"** (NV)                                                                                                                                                                                                                                                                     | 5 min NV        | NV                 |
| Flutter SDK           | `flutter --version`, or `%USERPROFILE%\develop\flutter\bin\flutter.bat`                                                                                                                  | Zip → `%USERPROFILE%\develop` (V [manual](https://docs.flutter.dev/install/manual)); user PATH set by PowerShell, no admin (NV). Check that `flutter.bat` exists after unzip: antivirus may quarantine it (V, same link) | If the antivirus took `flutter.bat`: card "हा फोल्डर विश्वासार्ह करा" ("Mark this folder as trusted"), with a picture (V, same link)                                                                                                                                                   | 5–15 min NV     | NV                 |
| Android Studio        | `%ProgramFiles%\Android\Android Studio\bin\studio64.exe` (NV path)                                                                                                                       | Download the .exe (1.5 GB, V [studio](https://developer.android.com/studio)) and run it                                                                                                                                  | Terms card; **UAC "Yes"**; installer **Next → Next → Install → Finish** (NV)                                                                                                                                                                                                           | 10–30 min NV    | 8 / 16 GB free (V) |
| Android SDK           | `%LOCALAPPDATA%\Android\Sdk` (default V [accel](https://developer.android.com/studio/run/emulator-acceleration) as the user's AppData\Local\Android\Sdk)                            | Setup Wizard, as on Mac                                                                                                                                                                                                  | Same wizard clicks (NV)                                                                                                                                                                                                                                                                | NV              | NV                 |
| Command-line tools    | `…\Sdk\cmdline-tools\latest\bin\sdkmanager.bat`                                                                                                                                          | cmdline-tools zip (155.7 MB, V [studio](https://developer.android.com/studio))                                                                                                                                           | none                                                                                                                                                                                                                                                                                   | 2 min           | ≈ 160 MB           |
| Android licences      | as Mac                                                                                                                                                                                   | as Mac                                                                                                                                                                                                                   | Licence card                                                                                                                                                                                                                                                                           | 1 min           | –                  |
| Java                  | as Mac (JetBrains Runtime)                                                                                                                                                               | none                                                                                                                                                                                                                     | none                                                                                                                                                                                                                                                                                   | –               | –                  |
| Emulator acceleration | `emulator -accel-check` says "WHPX … is installed and usable" (V [accel](https://developer.android.com/studio/run/emulator-acceleration))                                                | Can't be done without admin. The student does it via cards                                                                                                                                                               | **Turn Windows features on or off → tick Windows Hypervisor Platform → OK → restart** (V, same link). If virtualization is off in BIOS (VT-x / SVM, V): a card that says "हे Claude करू शकत नाही" ("Claude can't do this") and links to the laptop maker's help. No BIOS steps from us | 5 min + restart | –                  |
| Emulator + phone      | `…\.android\avd`                                                                                                                                                                         | x86_64 image + avdmanager                                                                                                                                                                                                | none                                                                                                                                                                                                                                                                                   | 10–20 min NV    | NV                 |
| Signal                | as Mac                                                                                                                                                                                   | as Mac. Windows needs Git for Windows for the Bash tool (V [setup](https://code.claude.com/docs/en/setup))                                                                                                               | `/reload-plugins`                                                                                                                                                                                                                                                                      | 1 min           | < 1 MB             |

## 6. Every human click (one card each, one at a time)

Each card has: a big title, one sentence, a drawn picture of the dialog with the button circled, and
"झालं" ("Done") for the student to click, after which Claude re-checks. Real screenshots of each dialog
replace the drawn ones after the first real run on each OS.

| #   | When                               | Card text (Marathi)                                                                                                                    | What to click                                                                                                                                                           |
| --- | ---------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0   | After the message                  | "Claude विचारेल 'Allow?'. **Yes** दाबा." ("Claude will ask 'Allow?'. Press **Yes**.")                                                  | Claude Code permission prompts: **Yes** (or "don't ask again" for that command). Real cost: many prompts (V [permissions](https://code.claude.com/docs/en/permissions)) |
| 1   | Signal installed                   | "हे टाइप करा: /reload-plugins" ("Type this: /reload-plugins")                                                                          | type it, Enter                                                                                                                                                          |
| 2   | Git (Mac)                          | "एक खिडकी येईल. **Install** दाबा." ("A window will appear. Press **Install**.")                                                        | Install → Agree → Done                                                                                                                                                  |
| 2w  | Git (Win)                          | "**Yes** दाबा." ("Press **Yes**.")                                                                                                     | UAC Yes                                                                                                                                                                 |
| 3   | Before the Android Studio download | "Google च्या अटी वाचा आणि **मी सहमत आहे** दाबा." ("Read Google's terms and press **I agree**.")                                        | our card's checkbox                                                                                                                                                     |
| 3w  | Android Studio installer (Win)     | "**Next** दाबत राहा, शेवटी **Finish**." ("Keep pressing **Next**, then **Finish** at the end.")                                        | UAC Yes, Next, Next, Install, Finish                                                                                                                                    |
| 4   | First launch                       | "Android Studio उघडेल. **Next** दाबा." ("Android Studio will open. Press **Next**.")                                                   | Don't import → OK → Next → Standard → Next                                                                                                                              |
| 5   | Wizard licences                    | "**Accept** निवडा, मग **Finish**." ("Choose **Accept**, then **Finish**.")                                                             | Accept (each licence) → Finish → wait → Finish                                                                                                                          |
| 6   | SDK licences                       | "Android च्या licences वाचा आणि **मी accept करतो** दाबा." ("Do you accept Android's terms? Press **Accept**.")                                 | our card's button                                                                                                                                                       |
| 7w  | Windows acceleration               | "**Windows Hypervisor Platform** वर टिक करा, **OK**, मग restart." ("Tick **Windows Hypervisor Platform**, then **OK**, then restart.") | 3 clicks + restart. Then paste `/signal-by-rohan:setup` again                                                                                                           |
| 8w  | BIOS off                           | "हे Claude करू शकत नाही. शिक्षकांना विचारा." ("Claude can't do this. Ask your teacher.")                                               | none: stop                                                                                                                                                              |

## 7. Never

- Never type, ask for, or store an admin password. No `sudo` and no Homebrew (its installer needs
  sudo). If the OS asks for a password, the student types it into the OS dialog, never into chat.
- Never accept a licence or terms without the student's own click on a card.
- Never use a paid service or a trial; only free official downloads.
- Never delete, move or overwrite existing files. If `~/develop/flutter` or the SDK already exists but
  is broken, show a card and stop.
- Never change BIOS, antivirus, firewall, or system-wide settings. The only edits: the user PATH
  (`~/.zprofile` / user env var) and `~/signal-setup/`.
- Never install outside the user's home folder, except Android Studio into /Applications (Mac) and
  its own installer's choice (Windows).
- Never call a ✗ row ✓ without a fresh re-check.

## 8. "All done" means

The docs say you only need ✓ for Flutter and the platforms you target ([with-vs-code](https://docs.flutter.dev/install/with-vs-code), V).
On this Mac `flutter doctor` shows ✗ for Xcode even when Android is fully set up (L). So "all green" is:
**Flutter ✓, Android toolchain ✓, Connected device ✓, the virtual phone boots.** Xcode and Visual
Studio rows are shown greyed with "या कोर्ससाठी लागत नाही" ("Not needed for this course"). They are not ✗.

## 8b. Flutter install facts (researched 2026-11-20)

| Fact | Status |
| --- | --- |
| Download: Flutter's release list `releases_macos.json` names the current stable and, per release, `archive`, `sha256` and `dart_sdk_arch`. 3.50.1: `flutter_macos_arm64_3.50.1-stable.zip` (Apple chip, arm64) and `flutter_macos_3.50.1-stable.zip` (Intel, x64), each ~2.1 GB | Verified: Flutter's own release list (storage.googleapis.com/flutter_infra_release/releases/releases_macos.json), fetched 2026-11-20 |
| Check the file: SHA-256 from the same list | Verified (release list). The docs' archive page does not describe checksums: Not verified on docs.flutter.dev |
| Folder `~/develop/`, `unzip … -d ~/develop/`, zsh: `export PATH="$HOME/develop/flutter/bin:$PATH"` in `~/.zprofile`, then reopen terminals | Verified: https://docs.flutter.dev/install/manual |
| macOS default shell is zsh; check with `echo $SHELL` | Verified: https://docs.flutter.dev/install/manual (this Mac: `/bin/zsh`) |
| Pick the bundle by processor (Apple Silicon / Intel); Intel Mac support is being deprecated | Verified: https://docs.flutter.dev/install/manual |
| Rosetta 2 needed for Android-only work on an Apple chip | **Rechecked 2026-11-20 (0.4.3): not needed per the docs.** The full raw text of 11 docs.flutter.dev pages has no "Rosetta" at all: get-started/install/macos, install, install/manual, install/with-vs-code, install/troubleshoot, install/archive, platform-integration/macos/setup, platform-integration/ios/setup, platform-integration/android/setup, reference/supported-platforms, get-started/install/help. The old page get-started/install/macos/mobile-android returns 404. No line to quote. Not built. |
| First `flutter` run downloads more and takes minutes | Not verified on the docs (they only say run `flutter --version`). Measured in the fake-home test. |
| bash: `~/.bash_profile` on macOS | Not verified (the docs' macOS section covers zsh only) |

## 8c. Rosetta 2: plan only (not built, not needed today)

The 2026 Flutter docs don't ask for Rosetta 2 (section 8b). If a future tool ever needs it:
- Never `sudo softwareupdate --install-rosetta`. Claude never types a password.
- Instead the student lets macOS do it: when an Intel-only app first opens, macOS shows its own
  "Install Rosetta" pop-up; the student clicks **Install** and types **their own** password into that
  macOS window (Apple behaviour: Not verified on an official page here).
- Screen card: "Mac वर Rosetta चा popup आला तर Install दाबा, आणि तुमचा Mac चा password त्या window मध्ये
  टाका. Claude ला password कधीच सांगू नका." Then Claude re-checks (`/usr/bin/pgrep oahd` or
  `/usr/bin/arch -x86_64 /usr/bin/true`).
- Build it only if a docs.flutter.dev or developer.android.com page says Rosetta is needed.

## 8d. Android Studio install (0.4.4)

| Fact | Status |
| --- | --- |
| Download page lists, per file, the name, size and SHA-256: `android-studio-rabbit2-patch2-mac_arm.dmg` (Apple chip) and `…-mac.dmg` (Intel), 1.5 GB each; Mac command-line tools zips (156 MB) with their SHA-256 | Verified: https://developer.android.com/studio (fetched 2026-11-20; the script reads the page each time) |
| Terms to accept before downloading: the Android SDK License Agreement | Verified: https://developer.android.com/studio/terms ("Before downloading, you must agree to the following terms and conditions", https://developer.android.com/studio/install) |
| Mac steps: open the DMG → drag Android Studio into Applications → launch → import settings? OK → Setup Wizard downloads the SDK | Verified: https://developer.android.com/studio/install |
| Studio needs 8 GB free; Studio + emulator 16 GB | Verified: https://developer.android.com/studio/install |
| Command-line tools layout `cmdline-tools/latest/` | Verified: https://developer.android.com/tools/sdkmanager |
| The exact Setup Wizard screens (data-sharing question, Standard, Verify Settings, License Agreement, Finish) | **Not verified**: the docs don't list them. The 8 cards are from memory of the usual wizard; replace with real screenshots from the fresh account. |
| Whether "Standard" installs the command-line tools | Not verified. `after-wizard` adds them if missing (official zip + SHA-256). |
| No "Open?" prompt on first launch | Not verified. The copied app had no quarantine flag in the fake-home run (downloaded by Python, not a browser). |

**Proven in a fake home (2026-11-20, real files):** real 1.5 GB DMG download, SHA-256 match, mount, copy into a fake Applications folder (3.3 GB), `codesign --verify --deep --strict` OK (Google's team ID), DMG deleted, nothing left mounted; then real command-line tools (156 MB) download, SHA-256, `cmdline-tools/latest` (22.0), zip deleted; rows Studio 2026.2 ✓, SDK ✓, Command-line Tools 22.0 ✓, Java 25.0.4 ✓. The SDK folders for that run were **made by hand** to stand in for the wizard.

**Only provable on the fresh Mac user account:** the Setup Wizard itself (its screens, the student's clicks, the SDK it downloads, whether licences come pre-accepted), copying into the real `/Applications` (and any macOS password or "Open?" prompt, especially for a non-admin user, who gets `~/Applications`), the first launch of Android Studio, and the whole flow in one chat.

**D8 (owner, 2026-11-20): phone-aware disk gate.** The screen and the chat ask once "तुमच्याकडे Android phone आहे का?". Yes (real phone, no emulator): 14 GB (Android 8 + Flutter 4 + download 2). No (emulator): 22 GB. Not answered yet: 22 GB. The answer is saved in `~/signal-setup/choices.json`.

## 8e. Last step: phone or virtual phone (0.4.5)

- **Phone path** (student said yes): emulator rows show "गरज नाही". Seven cards, one at a time: Settings →
  About phone → Build number 7 taps → Developer options → USB debugging → cable → Allow. Claude runs the
  check; the **Phone connected** row reads `adb devices -l` (`device` = ✓; `unauthorized` = tap Allow;
  nothing = another cable / unlock / USB debugging). Tested with fake adb output only: no phone was
  connected to the owner's Mac.
- **Emulator path:** `setup_device.py emulator` picks the image from `sdkmanager --list` for the newest
  installed platform and the chip (exact names only, never `-extNN`; tag order Play Store, Google APIs,
  default), installs it with the emulator, creates `student_phone` (Pixel 7, never overwrites), starts it
  and waits for `sys.boot_completed = 1`. Proven in a fake home: `system-images;android-36;
  google_apis_playstore;arm64-v8a`, booted in 40 s.
- **Disk measured** (fake home, Apple chip): image 2.3 GB + emulator 1.2 GB + student_phone 0.85 GB =
  4.3 GB; with Android Studio 3.3 GB and the base SDK ~0.5 GB, about 8.1 GB. The 16 GB Android part of
  the gate stays (official number; also covers the temporary image download and later Gradle builds,
  not measured).
- **Bug found and fixed:** avdmanager (Java) used the real home folder, not `$HOME`, and wrote
  `student_phone` into the owner's real `~/.android/avd` during the first fake-home run. Removed (3 files,
  all from that run) and fixed: `setup_device.py` always passes `ANDROID_AVD_HOME`,
  `ANDROID_USER_HOME` and `ANDROID_EMULATOR_HOME`.
- **Final screen:** `check_laptop.py --doctor` adds the Flutter / Android toolchain / Connected device
  lines; when nothing is ✗ the screen shows "सगळं तयार आहे".

## 9. Locked decisions (owner, 2026-11-20)

- **D1 (Q1):** the command stays `/signal-by-rohan:setup`. The student never types it: the one message runs it.
- **D2 (Q2): one message, same chat. Tested 2026-11-20, works.** Calling `/signal-by-rohan:setup` in the
  chat that installed the plugin gives "Unknown skill" (needs `/reload-plugins` or a new chat). So the one
  message (section 4) makes Claude install the plugin, find its `installPath` with
  `claude plugin list --json`, then **read** `skills/setup/SKILL.md` from there and follow it in the
  same chat. Real test in one fresh chat (`claude -p`, local repo as the marketplace source): plugin
  installed, check ran, screen opened, Marathi summary given; 6 turns, 0 permission denials, no
  `/reload-plugins`, no new chat (`docs/setup/screens/one-message-test.txt`). Not yet tested from GitHub
  (repo is private) or on a Mac without the Xcode command-line tools.
- **D3 (Q3):** the `signal-by-rohan` repo goes public on course launch day. No separate public repo.
- **D4 (Q4):** Claude answers "y" to Android licences only after the student clicks **"मी accept करतो"** on a
  card that shows the licence names and a link to the full text.
- **D5 (Q5):** the free-disk gate stays for students (✗, stop): 16 GB at first, **22 GB since 0.4.3** (owner: include Flutter; Android 16 + Flutter SDK 4 measured + 2 for the zip while installing). On the owner's laptop
  (`--owner`, or the skill argument `owner`) it is a warning, not a stop.
- **D6 (owner, 2026-11-20): PATH for Flutter.** Add Flutter to PATH with ONE block in the student's
  shell settings file, the way the Flutter docs' manual install does it (zsh, the macOS default:
  `~/.zprofile`; bash: `~/.bash_profile`, not verified on the docs). Back up the file first
  (`<file>.signal-backup`), never add the block twice, wrap it in start/end marker comments so it can be
  removed cleanly. Tell the student in the same message, in Marathi, with the one-line undo
  (`install_flutter.py --undo`, which restores the file exactly). The block:

  ```
  # >>> Signal setup: Flutter PATH >>>
  # Added by Signal setup. Undo: python3 "<skill folder>/scripts/install_flutter.py" --undo
  export PATH="$HOME/develop/flutter/bin:$PATH"
  # <<< Signal setup: Flutter PATH <<<
  ```
- **D7: how the accept click reaches Claude Code (0.4.1; was written as D6 before the owner locked D6 for PATH).** A page opened from a file can't send
  anything to Claude Code without a server, and we don't run one. So: the card's **"मी accept करतो"** button
  records the click on the page (and shows "आता chat मध्ये परत जा… हो लिहा"), then Claude asks **once** in
  chat "card वर accept केलं का? (हो / नाही)". Only a हो runs `licences.py accept --student-accepted --ids
  <ids on the card>`; it answers "y" only to those ids and "n" to every other prompt, and it refuses
  without the flag or for an id not on the card. Proven on the owner's Mac: licences 7/8 → all accepted,
  `flutter doctor` Android toolchain [!] → [✓] (`docs/setup/screens/flutter-doctor-before-after.txt`).
- **Incident (2026-11-20, fixed):** the first version of the licence driver answered the "Review
  licenses?" prompt twice when the tool printed a newline after it; the second "y" accepted
  `microxr-sysimage-license` without a click. Undone by moving that one file to a backup folder (not
  deleted), then fixed: each prompt is answered once, by position. `tests/test_licences.py` reproduces the
  stray newline and fails on the old code.
- **Fresh-Mac line (not tested):** "Mac वर popup आला तर Install दाबा. मग इथे परत या." is on the screen and
  in the chat; no fresh Mac to test it yet.
