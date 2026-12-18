# Release basics

These rules apply to any stack. For Android apps, the `signal-flutter` skill adds the detail: its
android-build-and-signing and play-store-release references (with the release guard and release script) apply to
Flutter apps **and** Kotlin (native Android) apps (Signal decision D-008).

## Before you build

- [ ] Working tree is clean and on the right branch (`git status --short` prints nothing).
- [ ] `./verify` passes. Paste the summary.
- [ ] Version raised: the visible version (`x.y.z`) follows the change, and the **build number always goes up**, even after a failed upload.
- [ ] Release notes written in user words, in the repo (for example `docs/release/<version>.md`).
- [ ] Decisions made for this release are recorded in `DECISIONS.md`.
- [ ] Crash and error reporting is on for release builds (`monitoring.md`).
- [ ] Privacy policy and store data declarations still match what the app collects, including any new SDK.

## Release guards: the build must refuse bad releases

A release build or script should **fail** (not warn) when:

- test keys, test ad unit IDs, sandbox payment keys or staging URLs are present;
- signing config or keys are missing;
- debug-only screens or flags are on;
- the version or build number was not raised.

Check the **built artifact**, not only the source. For example, search the compiled bundle or binary for known test IDs and debug markers. If the project has no guards yet, propose adding them as a build step. Don't add them silently during a release.

## Building

- Build from a script, never by hand: the same command every time.
- Keep the files needed to read crash reports: symbols and mapping files, such as an R8 `mapping.txt` or Flutter `--split-debug-info` output. Store them **outside git**, keyed by version. Record their location and a checksum in the release notes.
- Record a checksum (SHA-256) of the file you upload.

## After the release

- [ ] Smoke check on a real device or the live URL: install or open, sign in, do the main action. This is a human step if it needs the owner's phone.
- [ ] Tag the release commit `vX.Y.Z+build` and push the tag (with the owner's OK).
- [ ] Check crash and error reports within 24 hours, and report what you find.
- [ ] Update the dashboard's Play Store readiness and journey.

## Rollback: know it before you need it

Write the rollback in the release notes **before** releasing:

- **Store app:** halt the staged rollout, then ship a fixed build with a higher build number. A store build can't be "un-released".
- **Web or server:** redeploy the previous version, and know whether the database migration can be reversed.
- **Migrations that can't be reversed** need a backup step and the owner's explicit yes.

## Android specifics (Flutter and Kotlin)

- **Upload key**:
  - Keep it outside the repo.
  - Back it up in two places the owner controls.
  - Keep its password out of git: `key.properties` stays gitignored.
- **Play App Signing**: on. The upload key can then be reset if it is lost.
- **Release format**: upload an AAB, not an APK.
- **versionCode**:
  - It must increase on every upload.
  - Derive it from one place: the `+build` part of the version, or a single Gradle property.
- **Shrinking**: R8 is on for release builds, and the mapping file is kept for each version.
- **Debug and release on one phone**: the debug build uses an `applicationIdSuffix` such as `.dev`, so both can be installed side by side.
- **Target API level**: check the current Google Play requirement before every release. Don't trust memory.
- **Data safety form**: it must match every SDK, including analytics, ads, crash reporting and payments.
- **Closed testing**: new personal developer accounts must run a closed test with a set number of testers for a set number of days before production. Check the current rule in Play Console; it changes.
- **Production rollout**: start with a staged rollout (e.g. 20%) and watch crash reports before going to 100%.
- **The owner does these by hand in Play Console**, as human steps:
  - store listing;
  - content rating;
  - ads declaration;
  - app access (test login) for review;
  - the closed test.
