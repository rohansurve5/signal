# Phone testing

A widget test proves the code. A phone proves the app. Claude drives the connected phone or
emulator itself with `adb` and `flutter`, and shows screenshots as proof.

## Before you start

```sh
adb devices -l                    # list phones and emulators; pick one by its serial
flutter devices                   # the same, as Flutter sees them
adb -s <serial> shell getprop ro.build.version.release   # Android version
adb -s <serial> shell wm size     # screen size;  wm density  for the density
```

- If more than one device is connected, always pass `-s <serial>` (adb) or `-d <id>` (flutter).
- **Emulator or real phone.** An emulator is fine for setup and UI steps, including a new app's
  routine first run (which needs no extra file: this one is for device checks). A **real phone is
  required** for phone checks (Play install, billing, real notifications, camera, phone-only bugs)
  and **before any release**.
- If the check needs a real phone and only an emulator is attached (or nothing), ask: one
  instruction, such as "Plug in your phone and tap Allow on the USB debugging prompt". Don't report
  an emulator run as the phone check.

### No phone: the emulator, automatically

For a build step, a UI check or a screenshot, when `adb devices -l` shows no real phone, use the
emulator without asking (say so in one line: "No phone connected, so I'm using the emulator"):

1. Already running (a `emulator-5554`-style serial in `adb devices -l`): use it.
2. Off: `flutter emulators` lists them; start one with `flutter emulators --launch <id>` (Signal
   setup makes `student_phone`). Wait until `adb -s <serial> shell getprop sys.boot_completed`
   prints `1` (first start 1–5 minutes).
3. None exists: run the setup skill's `scripts/setup_device.py emulator` (it downloads the arm64 /
   x86_64 image for the newest installed Android, makes `student_phone`, starts it and waits).
4. Then `flutter run -d <serial>` (or `adb -s <serial> install -r <apk>`), and name the device in the
   report: "Pixel 7 emulator, Android <version>".
- Say which device was used in every report: model, Android version, emulator or real phone.

## Install and run

| Goal                      | Command                                                                                                                                         |
| ------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| Debug run with hot reload | `flutter run -d <id>`                                                                                                                           |
| Measure speed             | `flutter run --profile -d <id>` (`performance.md`)                                                                                              |
| Install the release build | `flutter build apk --release --dart-define=APP_ENV=production`, then `adb -s <serial> install -r build/app/outputs/flutter-apk/app-release.apk` |
| Integration tests         | `flutter test integration_test/<file>.dart -d <id>`                                                                                             |
| Start the app             | `adb -s <serial> shell monkey -p <package> -c android.intent.category.LAUNCHER 1`                                                               |
| Fresh start               | `adb -s <serial> shell pm clear <package>` (wipes **app** data only; say so in the report)                                                      |

The debug build has the `.dev` suffix (`android-build-and-signing.md`), so it installs beside the
store build and never touches its data. Use the `.dev` package in commands unless the check is
about the release build.

## Screenshots as proof

```sh
adb -s <serial> exec-out screencap -p > proof/<screen>-<state>-<device>.png
```

- Name the file after what it proves (`invoice-empty-state-pixel6.png`), and show it in the report.
- One screenshot per claim about how something looks: the fixed layout, the empty state, the
  error state, dark mode, a large font.
- Keep proof images out of git unless the owner wants them (a gitignored `proof/` folder), and
  never capture personal data. Use test accounts and fake data.
- For a flow, a short recording: `adb -s <serial> shell screenrecord /sdcard/flow.mp4` (stop it
  with Ctrl-C), then `adb pull`.

## Reading what happened

```sh
adb -s <serial> logcat -c                       # clear, then reproduce
adb -s <serial> logcat --pid=$(adb -s <serial> shell pidof -s <package>) | grep -iE "flutter|error|exception"
```

Flutter's `print`/`debugPrint` output appears under the `flutter` tag. Firestore listener errors
don't reach logcat (`firebase.md`), so check the screen's error state too.

## Phone settings: change only when needed, report in the same message

Some checks need a setting changed: a large font, dark mode, airplane mode, a different
language, animations off for an integration test. Rules:

1. Change a setting only when the check needs it. Prefer the emulator for anything you can test
   there.
2. **Report every change in the same message as the change**: what, the command, the old value
   and the new value. For example: "Changed font scale from 1.0 to 1.3 on the Pixel emulator
   (`adb shell settings put system font_scale 1.3`)."
3. Put it back when the check is done and report that too. If you can't (the owner must do it),
   list it under "Phone settings changed" in the Signal report and under "Waiting on you".
4. Never change on the owner's real phone: accounts, security settings (screen lock, developer
   options other than what is already on), Play Store settings, or anything that deletes data
   outside the test app.

Common settings through adb (read the old value first with `get`, so you can put it back):

| Setting                       | Read                                                    | Change                                                                                        |
| ----------------------------- | ------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| Font scale                    | `adb shell settings get system font_scale`              | `adb shell settings put system font_scale 1.3`                                                |
| Dark mode                     | `adb shell cmd uimode night`                            | `adb shell cmd uimode night yes`                                                              |
| Animations (for tests)        | `adb shell settings get global animator_duration_scale` | `adb shell settings put global animator_duration_scale 0` (also window and transition scales) |
| Wi-Fi / data (offline checks) | `adb shell cmd connectivity airplane-mode`              | `adb shell cmd connectivity airplane-mode enable`                                             |
| Language                      | (emulator) Settings app                                 | Prefer a widget test with a `locale`, or the emulator's settings                              |

**Not verified** on every Android version: some `cmd` subcommands differ by version and maker.
If a command fails, say so and use the Settings app on the emulator instead.

## What a phone check can't prove

- An emulator without Google Play can't test Play Billing, Play Integrity or a Play-delivered
  install. Say "Not proven on a Play install".
- One phone is one phone. Name the device, and don't claim "works on Android" from one model.
- A sideloaded release build is signed with the upload key, not Play's key. Google sign-in and App
  Links can behave differently after a Play install (`firebase.md`).
