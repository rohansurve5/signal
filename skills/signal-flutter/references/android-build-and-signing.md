# Android build and signing

Used by Flutter apps **and Kotlin (native Android) apps** (D-008). For a Kotlin app, read
"the app module" as `app/` and skip the Flutter-only lines, which are marked.

## The upload key

- Play App Signing is on. Google holds the app-signing key, and you hold the **upload key**. A
  lost upload key can be reset through Play Console support. A lost app-signing key can't, which
  is why Google holds it.
- The upload keystore lives **outside the repo** (for example in a `keys/` folder in the owner's
  home folder) and is backed up in two places the owner controls. The release guard refuses a
  keystore inside the repository.
- `android/key.properties` (Kotlin: `keystore.properties`) holds `storeFile`, `storePassword`,
  `keyAlias` and `keyPassword`. It is gitignored, and `./verify` refuses it if git tracks it.
- Never print, paste or commit the passwords. Claude reads `key.properties` only to check that the
  keys are present, never to show the values.
- **On a new app, the setup step creates the upload key** as an item on its scope card ("create
  the upload key at `<outside repo>/upload.jks` and `key.properties`"). The owner approves it with
  the card. Without a key, `./verify` can't pass on day 1, because it ends in a signed release
  build that the guard checks. The backup of the keystore stays a human step.
- Creating a key is a human step if the owner wants to choose the password. Otherwise use
  `keytool -genkeypair -keystore <outside repo>/upload.jks -alias upload -keyalg RSA -keysize 2048 -validity 10000`,
  and the owner stores the password in their password manager.

The app module reads `key.properties` and uses it for release. With no file, there is **no**
signing config, never the debug one:

```kotlin
val keystoreProperties = Properties().apply {
    val file = rootProject.file("key.properties")
    if (file.exists()) FileInputStream(file).use { load(it) }
}
android {
    signingConfigs {
        create("release") {
            keyAlias = keystoreProperties.getProperty("keyAlias")
            keyPassword = keystoreProperties.getProperty("keyPassword")
            storeFile = keystoreProperties.getProperty("storeFile")?.let { file(it) }
            storePassword = keystoreProperties.getProperty("storePassword")
        }
    }
    buildTypes {
        release {
            signingConfig = if (keystoreProperties.getProperty("storeFile") != null)
                signingConfigs.getByName("release") else null
        }
    }
}
apply(from = "signal_release_guard.gradle")   // last line
```

A new Flutter project signs release with the debug key by default. Replace that before the first
release. The guard refuses the debug key.

## The release guard (`templates/signal_release_guard.gradle`)

Copied into the app module and applied on the last line. It turns every release bundle or APK
into "proven clean, or not built at all". Before the build it refuses:

- no release signing config, the debug key, a missing keystore, or a keystore inside the repo;
- a debuggable release build type;
- R8 switched off.

After the build it reads the **artifact** (`libapp.so` and the manifest inside the AAB/APK) and
refuses, deleting the artifact:

- Google's test ad publisher ID (`ca-app-pub-3940256099942544`, from Google's AdMob test-ads page)
  in the compiled code or manifest;
- any `SIGNAL_DEBUG_` marker. Put one in every debug-only screen, so a leak is found;
- (Flutter) a sandbox build stamp, or no stamp at all.

**Why read the binary.** A source search can't see what the compiler kept, and a bare
`flutter build appbundle` skips any script. Because the guard runs inside Gradle, even a release
built by hand is checked.

**Why a build stamp** (`templates/build_stamp.dart`, Flutter only). Searching for the words
"sandbox" and "production" can't tell the two builds apart, because both words are usually in
both binaries. A `const` condition on `APP_ENV` is folded by the compiler, so only one of the two
stamp strings survives in the binary. The guard needs the production stamp. A build without
`--dart-define=APP_ENV=production` is refused. If neither stamp is found, the search itself
can't be trusted (the stamp was tree-shaken or the format changed), so that is refused too. This
works as the guard's control string.

For a Kotlin app, the stamp check doesn't apply (there is no `libapp.so`). Environment checks
there use a `BuildConfig` field that the release build type sets, plus a unit test. **Not
verified**: whether the Google Mobile Ads SDK's own `classes.dex` contains the test publisher ID.
The guard scans only the manifest for Kotlin apps for that reason.

Never weaken the guard to get a build out. A refusal is a finding: fix the cause.

## versionCode and versionName

- **Flutter**: one source, `version: x.y.z+N` in `pubspec.yaml`. `versionName` = `x.y.z` and
  `versionCode` = `N` (`flutter.versionCode` in Gradle, the template default). Never hard-code
  `versionCode` in Gradle.
- **Kotlin**: one Gradle property or version-catalog entry for each, never two places.
- `N` goes up on **every** upload, even after a failed or rejected one. `release.sh` refuses a
  build number that isn't higher than every earlier release note in `docs/release/`.

## Debug and release side by side

Give debug and profile builds `applicationIdSuffix = ".dev"` and a different app name
(`manifestPlaceholders["appLabel"] = "<App> Dev"`), so the test build installs next to the store
build and never touches its data. Firebase and Google sign-in then need the `.dev` package
registered as its own Android app (`firebase.md`).

## Shrinking and symbols

- R8 is on for release (the guard refuses otherwise). When R8 removes something that is needed
  through reflection, add a targeted keep rule in `proguard-rules.pro` with a comment saying why,
  never `-dontobfuscate` or a blanket keep.
- Flutter release builds use `--obfuscate --split-debug-info=<dir>` (official command:
  docs.flutter.dev/deployment/obfuscate). `release.sh` archives per version, in gitignored
  `release/<version>/`:
  - `app-release.aab`, and its SHA-256 in `SHA256SUMS`;
  - `dart-symbols/` (Flutter), needed to read Dart crash traces;
  - `mapping.txt` (R8), needed to read Java/Kotlin traces;
  - `COMMIT`, the exact commit it was built from.
- Native symbols: `ndk { debugSymbolLevel = "FULL" }` in the release build type puts native debug
  symbols in the AAB, so Play Console shows readable native traces.

## Gitignore lines every Android app needs

```
/android/key.properties
*.jks
*.keystore
/release/
/coverage/
.env*
!.env.example
```

## Building

- **Never build an upload by hand.** `tool/release.sh` (`templates/release.sh`) is the only way. It
  runs pre-flight checks, `./verify`, the obfuscated build with the guard, and the archive.
- `./verify` (`templates/verify`) also builds a release bundle on every run, so a broken release
  build is found on the day it breaks, not on release day. A green `flutter analyze` with a red
  `flutter build` is a real failure.
- Pin the Gradle, AGP, Kotlin and NDK versions the project uses. Upgrade them as their own build
  step, then run the full release build.
