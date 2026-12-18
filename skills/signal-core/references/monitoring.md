# Monitoring

If nobody is told when the app breaks, users find out first. Every app has crash and error reporting **before its first public release**.

## Choose once per project

- Pick one crash and error service for the project, using its free tier unless the owner decides otherwise.
  Signal's defaults (Signal decision D-007): **Firebase Crashlytics** for Flutter apps, the **Sentry free plan** for web apps.
- Whenever crash reporting is added, update the privacy policy and the store's data declarations (Play Data safety) **in the same step**, never later.
- Record the choice in `DECISIONS.md` with the reason.
- Adding a new service is the owner's decision: an account, data sharing and maybe cost. Ask first.

## Minimum setup

| Need                                              | What it means                                                                                                                                                       |
| ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **All crashes are caught**                        | Every entry point reports unhandled errors: app start, UI framework errors, background isolates or workers, server request handlers, scheduled jobs                 |
| **Readable stack traces**                         | Symbols and mapping files are uploaded, or kept per version so traces can be decoded later (`release-basics.md`)                                                    |
| **Version on every report**                       | Each report carries the app version and build number, so you know which release broke                                                                               |
| **Release builds only, or tagged by environment** | Debug noise doesn't flood the real reports                                                                                                                          |
| **Privacy**                                       | No personal data, tokens, passwords, OTPs or message contents in reports or logs. The service is disclosed in the privacy policy and the store's data declarations. |
| **Someone gets told**                             | New issues send an alert (usually an email) to the owner                                                                                                            |
| **Sensible sampling**                             | Error capture stays at 100%. Performance tracing is kept low (e.g. 10% or less) to stay inside the free tier.                                                       |

## Silent failures

Crashes are loud. These failures are quiet, so watch them on purpose:

- **Scheduled jobs** (nightly sync, reminders, backups) should check in when they finish ("heartbeat"). Raise an alert if a check-in is missing.
- **Background work on the phone** (sync queues, uploads) should record the last success time, and show it somewhere the owner can see.
- **Webhooks and payments** should log every failure with an ID that can be looked up, and never answer "OK" when the work failed.

## Logging rules

- Use structured logs (key = value or JSON) with a level: debug, info, warn or error.
- Log IDs, not people: user ID yes; name, phone or email no.
- Never log secrets, tokens, OTPs, card data or full request bodies that contain personal data.
- Errors shown to users are friendly. Technical details go to the log or the crash report, never to the screen.

## After every release

Within 24 hours, check the crash and error service and report:

- the crash-free rate, or the error count, compared with the last release;
- any new issue that appeared after this release;
- what action is proposed (fix now, watch, ignore with a reason).

Put this under Risks in the next Signal report, and update the dashboard alerts.
