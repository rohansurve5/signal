# Play Store release

Used by Flutter apps and Kotlin apps (D-008). It works with signal-core's `release-basics.md`
(versions, rollback, staged rollout) and adds the Play Console detail.

**Who does what.** Claude builds, checks, writes the listing text and release notes, and drives
Play Console in the browser while the owner watches. The owner presses **"Send for review"**
(or "Start rollout") themselves, every time. Claude stops on the final review screen and says
what will be sent.

## Rules that change: check them on the day

These were checked on 2026-11-08. Check the official page again before each release, because
Google changes them.

| Rule                                  | As checked                                                                                                                                                                                                                    | Source                                                                                              |
| ------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| Target API level                      | New apps and app updates must target **Android 16 (API 36)** from 31 Aug 2026. Existing apps must target API 35+ to stay available to new users. An extension to 1 Nov 2026 could be requested                                | Play Console Help, "Target API level requirements" (answer 11926878)                                |
| Closed test for new personal accounts | Personal developer accounts created after 13 Nov 2023 need a closed test with **at least 12 testers opted in for 14 days in a row** before applying for production                                                            | Play Console Help, "App testing requirements for new personal developer accounts" (answer 14151465) |
| Per app?                              | The page says each developer "must run a closed test for their app", and production access is applied for from each app's dashboard. Whether it is per app is **Not verified** as an explicit statement. **Rule: treat it as per app, to be safe.** Plan a new 12-tester, 14-day closed test for every new app on such an account | Same page                                                                                           |

Check `targetSdk` with `grep -rn targetSdk android/app/build.gradle*`. Flutter apps usually take
it from `flutter.targetSdkVersion`, which depends on the Flutter version, so confirm the
merged value with `aapt2 dump badging` on the built APK, or in Play Console after upload.

## Before the first release (once per app)

- [ ] **Closed test**: create the track, add at least 12 testers (an email list or a Google
      Group), share the opt-in link, and upload a build. Write the start date in the dashboard.
      The 14 days count only while testers stay opted in. Tell testers not to leave.
- [ ] **Privacy policy URL**: a public page that names every SDK that collects data (ads, crash
      reporting, analytics, payments). It is linked in the store listing and inside the app.
- [ ] **Data safety form**: answer for every SDK, not only your own code. Keep the answers as a
      CSV or Markdown file in the repo (`docs/store/data-safety.md`), so a change shows in git.
- [ ] **App access**: if anything is behind sign-in, give reviewers a working test login that
      needs **no real OTP** (`auth-and-security.md`), with step-by-step instructions.
- [ ] **Content rating** questionnaire, **target audience**, **ads declaration** ("contains
      ads"), and the **government apps / financial features** declarations where they apply.
- [ ] **Store listing**: app name, short description, full description, icon 512×512, feature
      graphic 1024×500, at least 2 phone screenshots. Keep the text in the repo
      (`docs/store/listing.md`) and the images in `docs/store/` or the store-assets folder.
- [ ] **Developer website** in the store listing contact details (needed for `app-ads.txt`).

## Ads: AdMob, UMP and app-ads.txt

- **Test ads in development, real units in release.** Debug builds use Google's demo ad units. The
  release guard refuses any release that contains the test publisher ID. Real unit IDs live in one
  Dart file, and release builds select them through `isProduction`.
- Never click your own live ads. Add your phone as a test device in AdMob.
- **Consent (UMP)**: before requesting ads, call `ConsentInformation.instance.requestConsentInfoUpdate(...)`,
  then `ConsentForm.loadAndShowConsentFormIfRequired(...)`, and request ads only when
  `ConsentInformation.instance.canRequestAds()` is true. It returns false until the update has run
  (developers.google.com/admob/flutter/privacy). Give users a way to reopen the privacy options from
  settings when they are required.
- Test consent with `debugGeography` set to the EEA on a test device, then remove that setting for
  release.
- **app-ads.txt**: host it at the root of the developer website exactly as written in the store
  listing (`https://<domain>/app-ads.txt`), with the line AdMob shows for your account. AdMob can
  take up to 24 hours to see a new listing website (AdMob Help, answer 9363762). Until it is
  verified, ad serving can be limited.
- Ads change the Data safety answers (device or other IDs, app interactions, for advertising).
  Update the form in the same step as adding or changing an ads SDK.

## Every release

1. **Release notes in the repo**: `docs/release/<x.y.z+N>.md`, written before the build. It holds:
   - "What's new" in users' words (under 500 characters for Play);
   - what changed for data collection (or "no change");
   - Firebase rules, indexes or functions deployed (`firebase.md`);
   - the rollback plan;
   - after the build, the SHA-256 from `release.sh`.
2. `tool/release.sh`. It refuses anything wrong. Paste its summary in the report.
3. **Data safety and privacy policy** still match. Any new SDK, permission or data type means
   updating both in this release (D-007 for crash reporting).
4. **Upload** the AAB from `release/<version>/` to the right track: closed testing first, then
   production. Claude drives the browser; the owner presses the final button.
5. **Install from Play** on a real phone (a closed tester's phone, or the owner's), open the app,
   do the main action, and check that sign-in and purchases work. A local build can't prove the
   Play-delivered app works. Play re-signs it, and billing works only for Play installs.
6. **Staged rollout** for production (for example 20%). Check crash reports within 24 hours
   (signal-core `monitoring.md`) before going to 100%.
7. Tag the commit `vX.Y.Z+N` and push the tag (with the owner's OK). Update the dashboard's Play
   Store section.

## Driving Play Console in the browser

- Use the owner's own signed-in browser session. Never ask for their password.
- Before each form: say which page, what will be entered and why. After each form: a screenshot of
  the saved state.
- Stop and hand over to the owner for anything that costs money, signs an agreement, accepts a
  policy declaration on their behalf, or is final (**Send for review**, **Start rollout**, delete,
  unpublish).
- If a page looks different from these notes, describe what you see and ask. Don't guess where a
  setting moved.

## Rejections

Copy the rejection text into `docs/release/<version>.md`, find the policy it cites, fix the cause
(not only the wording), raise the build number, and resubmit. Record repeated rejection causes in
`DECISIONS.md`.
