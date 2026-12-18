# Crash reporting (Flutter)

Signal's default for Flutter apps is **Firebase Crashlytics**, which has no cost (D-007 in Signal's
decisions). Follow signal-core's `monitoring.md` for the general rules. This file is the Flutter
setup.

## The same-step rule

Adding crash reporting changes what the app collects. In the **same step** that adds it:

1. Update the privacy policy: name the service (Firebase Crashlytics, run by Google), what it
   collects (crash traces, device model, OS version, app version, an installation ID), why
   (fixing crashes), and how long it is kept.
2. Update the Play Console Data safety answers (`play-store-release.md`): crash logs and
   diagnostics are collected, for app functionality or analytics, not shared or sold. Check the
   current Crashlytics data disclosure page in the Firebase docs before answering. This is
   **Not verified** here, because the wording can change.
3. Note both changes in the release notes, and add a row to `DECISIONS.md`.

Changing the Play Console form is a human step for the owner, or for Claude driving the browser
with the owner watching. It is not done until the form is saved.

## Setup

From the official guide (firebase.google.com/docs/crashlytics/flutter/get-started):

1. `flutter pub add firebase_core firebase_crashlytics`
2. `flutterfire configure` from the project root. This writes the Firebase options and, for
   Android, adds the Crashlytics Gradle plugin.
3. In `main()`, initialise Firebase, then route every error source to Crashlytics:

```dart
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Firebase.initializeApp(options: DefaultFirebaseOptions.currentPlatform);

  // Errors inside the Flutter framework (build, layout, paint).
  FlutterError.onError = FirebaseCrashlytics.instance.recordFlutterFatalError;
  // Errors outside the framework (async gaps, platform channels).
  PlatformDispatcher.instance.onError = (error, stack) {
    FirebaseCrashlytics.instance.recordError(error, stack, fatal: true);
    return true;
  };
  // No debug noise in the real dashboard.
  await FirebaseCrashlytics.instance.setCrashlyticsCollectionEnabled(!kDebugMode);
  await FirebaseCrashlytics.instance.setCustomKey('build_stamp', buildStamp);

  runApp(const App());
}
```

Hooks the official page doesn't cover, so they are **Not verified** against it:

- **Isolates you start yourself**: `Isolate.run` passes errors back to the caller, where the
  handlers above see them. For long-lived isolates made with `Isolate.spawn`, add an
  `onError` port and record what arrives on it.
- **Background work** (`workmanager` callbacks, notification handlers) runs in its own entry
  point. Initialise Firebase and set the handlers there too.
- **Handled errors** that still matter (sync gave up, payment check failed): record them as
  non-fatal, `recordError(e, s, fatal: false, reason: 'sync gave up')`.

Initialisation must never take the app down. Wrap the setup in `try/catch`, so that a missing
config means "no crash reporting", not "app won't start".

## Readable stack traces: symbols

Release builds are obfuscated with the Dart symbols split off (`release.sh`), so a raw trace is
unreadable without them.

- The symbols folder for each version is archived by `release.sh` in `release/<version>/dart-symbols`
  (gitignored). Back it up. Without it, that version's traces can never be read.
- Upload the Dart symbols to Crashlytics for each release:
  `firebase crashlytics:symbols:upload --app=<Firebase Android app ID> release/<version>/dart-symbols`.
  The app ID is the `mobilesdk_app_id` in `google-services.json`, not the package name. The path
  must be the same folder that `--split-debug-info` wrote. `release.sh` runs this when the app uses
  Crashlytics and the Firebase CLI is installed. Otherwise it prints the command as NOT DONE.
- Native (Java/Kotlin) traces use the R8 mapping file, which the Crashlytics Gradle plugin uploads
  during the release build. **Not verified** for every plugin version, so check that a test crash
  shows readable native frames once per new setup.
- To read a trace by hand: `flutter symbolize -i <trace.txt> -d release/<version>/dart-symbols/app.android-arm64.symbols`.

## Privacy in reports

- Never put names, phone numbers, emails, tokens, OTPs or message text in custom keys, logs or
  error messages that reach Crashlytics.
- Use the app's own user ID (not an email) with `setUserIdentifier`, and only if the privacy
  policy says so.

## Proof that it works

1. Run a profile build on the phone (`flutter run --profile`). Collection is on there, because
   `kDebugMode` is false. Trigger a test crash from a button shown only when `kProfileMode` is
   true (`FirebaseCrashlytics.instance.crash()`). The compiler removes it from release builds.
2. Reopen the app (reports are sent on the next launch), then confirm the crash shows in the
   Firebase console with readable Dart frames and the right version.
3. Put the screenshot in the report. Until then, crash reporting is **Not proven**.

## Web apps

Web apps use the Sentry free plan (D-007). The web skill covers that setup. The same-step rule
for the privacy policy applies.
