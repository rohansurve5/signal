# Auth and security

Anything inside the app can be read by whoever downloads it. Security on a phone is about what
the app keeps, where it keeps it, and what it trusts. Sign-in, payments and personal data always
get the fresh-eyes review (signal-core).

## Secrets

- **No secret keys in the app.** API secrets, payment secret keys and admin credentials live on a
  server. The app has public identifiers only (Firebase config, a publishable key, ad unit IDs).
- `--dart-define` values are compiled into the binary and can be read. They are for settings
  such as the environment, not secrets.
- **Obfuscation is not protection.** Flutter's docs say it only renames symbols and doesn't
  encrypt resources or stop reverse engineering (docs.flutter.dev/deployment/obfuscate). Use
  it for size and to make reading harder, never as a reason to ship a secret.
- Signing files (`key.properties`, `*.jks`, `*.keystore`) and `.env` files are gitignored. The
  template `verify`, `release.sh` and `pre-push` all refuse when git tracks one.

## Storing sensitive data on the phone

| Data                           | Where                                                                                                                              |
| ------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------- |
| Session tokens, refresh tokens | `flutter_secure_storage` (Android Keystore-backed)                                                                                 |
| A PIN or passcode              | Store only a salted, slow hash (PBKDF2 or similar, run in an isolate, `performance.md`), never the PIN itself                      |
| Biometric unlock               | `local_auth`, as a gate in front of a key in secure storage. Biometrics confirm the person; they don't encrypt anything themselves |
| Personal records               | The app database, in app-private storage, never on shared or external storage                                                      |

- Clear tokens and cached personal data on sign-out.
- Don't put personal data in logs, crash reports, analytics events or notification text that
  shows on the lock screen.

## Android backup rules

Android backs up app data to the user's Google Drive by default. `android:allowBackup` defaults to
`true`, and shared preferences, databases and files are included (developer.android.com/identity/data/autobackup).
Decide on purpose, and write the decision in `DECISIONS.md`:

- **Back up** user records the user would want back on a new phone (usually the database).
- **Exclude** tokens, secure-storage files, device IDs, push tokens and caches. A restored
  token or device ID on a new phone causes strange bugs and can be a security issue.
- Apps targeting Android 12+ use `android:dataExtractionRules` (with `<cloud-backup>` and
  `<device-transfer>` sections). Devices on Android 11 and lower still read
  `android:fullBackupContent`, so provide both files.
- If the app keeps sensitive data and can rebuild state from the server, `allowBackup="false"`
  is acceptable. Write down the reason.
- Test a restore once per release that changes storage: `adb shell bmgr backupnow <package>`, then
  uninstall, reinstall and check (see the Android "test backup and restore" guide).

## Sign-in

- Use the platform's sign-in (Google sign-in, Firebase Auth, or the server's own OAuth) rather
  than collecting passwords where possible.
- Register the SHA-1 and SHA-256 of the **Play App Signing** key, not only the upload key
  (`firebase.md`). Otherwise sign-in fails only for Play installs.
- The server checks every request's token. The client hiding a button is not access control.
- Sign-out on one device doesn't need to sign out others, unless the owner decides it should.
  Record it either way.

## Test logins never send a real OTP

Phone-number sign-in costs money per SMS, can reach a real stranger's phone, and is rate limited.

- Automated tests and Claude's own runs use **test phone numbers with fixed codes** (Firebase Auth
  supports test numbers in the console), or a fake auth repository.
- A test login for Play review (App access) uses a test number or a demo account that needs no
  real OTP. Put the steps in Play Console's App access section (`play-store-release.md`).
- Never type a real person's number into an app under test. If a flow can only be checked with a
  real SMS, it is a human step for the owner on their own number.
- Test credentials live in a gitignored file or the owner's password manager, never in the repo.

## Before every release: the security pass

- [ ] `git ls-files` shows no keystore, `key.properties`, `.env` or service-account JSON
      (`./verify` checks this).
- [ ] Search the tracked files for anything that looks like a secret:
      `git grep -nIE "(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"]{12,}"`. Check every
      hit, and move real secrets to the server.
- [ ] Release is obfuscated, with Dart symbols archived (`release.sh` does both).
- [ ] R8 is on (the release guard refuses otherwise).
- [ ] Backup rules match the decision in `DECISIONS.md`.
- [ ] Debug-only screens are behind `kDebugMode` and carry a `SIGNAL_DEBUG_` marker (the guard
      refuses if one ships).
- [ ] `AndroidManifest.xml` asks only for the permissions the app uses. Each new permission
      appears in the release notes and the Data safety answers.
- [ ] Network: HTTPS only. No `usesCleartextTraffic="true"` in release.

## Permissions and privacy by design

- Prefer the system pickers that need no permission: the Photo Picker for images, the document
  picker for files.
- Ask for a permission at the moment it is needed, with a sentence that explains why, never at
  first launch.
- Collect the least data that does the job. Each piece of data collected appears in the privacy
  policy and the Data safety form.
