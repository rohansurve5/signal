# Notifications and background work

A reminder that fires on the emulator often never fires on a real phone. Android limits what an
app may do when it is not on screen, and phone makers add their own limits on top. Plan for
"late or missing" from the start, and prove it on a real phone.

## Step 1: find what the app already uses

```sh
grep -nE "flutter_local_notifications|firebase_messaging|workmanager|android_alarm_manager|awesome_notifications" pubspec.yaml
grep -nE "POST_NOTIFICATIONS|SCHEDULE_EXACT_ALARM|USE_EXACT_ALARM|RECEIVE_BOOT_COMPLETED" android/app/src/main/AndroidManifest.xml
```

Use what is there (Rule #1). For a new app: `flutter_local_notifications` for local reminders,
`firebase_messaging` for push, `workmanager` for background jobs. Put each behind a small
interface (`NotificationService`, `BackgroundJobs`) so tests can use a fake.

## The notification permission (Android 13+)

Checked on 2026-11-08 (developer.android.com, "Notification runtime permission"):

- Android 13 (API 33) added the runtime permission `POST_NOTIFICATIONS`. On a **new install on
  Android 13 or higher, notifications are off** until the user grants it.
- An app that targets 13+ chooses when to ask. Ask **in context**: when the user turns a reminder
  on, not at first launch. Explain why in one sentence before the system prompt.
- Before relying on a notification, check that notifications are enabled (the plugin's
  `areNotificationsEnabled` / permission check). When they are off, the screen says so and
  offers a button to the app's settings. Never fail silently.
- Test the "new install" state with `adb shell pm revoke <package> android.permission.POST_NOTIFICATIONS`.
  That changes app permission state on the phone: report it in the same message.

## Channels

Every notification goes in a channel (Android 8+). Name channels for what the user controls
("Payment reminders", "Sync problems"). Once a channel exists, the user owns its settings; the app
cannot turn its importance back up. To change importance, create a new channel ID.
**Not verified** today against the channels page. Check it before relying on it.

## Reminders at a time: exact vs inexact alarms

Checked on 2026-11-08 (developer.android.com, "Schedule exact alarms are denied by default", Android 14):

- `SCHEDULE_EXACT_ALARM` is **denied by default** for most new installs that target Android 13+
  on Android 14+ devices. Without it, exact scheduling throws a `SecurityException`.
- `USE_EXACT_ALARM` is granted on install but is for **calendar and alarm-clock apps only**.
  Google Play blocks publishing it otherwise. Don't add it to other apps.
- **Default: inexact.** A bill reminder at "around 9 am" does not need an exact alarm. Use the
  plugin's inexact, allow-while-idle mode (`AndroidScheduleMode.inexactAllowWhileIdle` in
  `flutter_local_notifications`; the name is **Not verified** for every plugin version).
- If an exact time truly matters, check `canScheduleExactAlarms` first, send the user to the
  system page to allow it, and fall back to inexact when they say no.
- Scheduled alarms are lost on reboot. The plugin reschedules them with a boot receiver when it is
  set up as its README says (`RECEIVE_BOOT_COMPLETED`). Check this on the phone after a restart.

## Background jobs

- `workmanager` (Android WorkManager) runs deferrable work: sync, clean-up, a daily check.
  The **minimum repeat interval is 15 minutes**, and the system picks the real time inside the
  constraints (network, charging, battery not low). Checked on 2026-11-08 (developer.android.com,
  "Define work requests").
- WorkManager is not a clock. "Every 15 minutes" means "no more often than". Never promise the
  user a time based on it.
- The callback runs in a **separate entry point** with no UI and no app state. Mark it
  `@pragma('vm:entry-point')`, initialise what it needs there (database, Firebase, crash
  reporting: `crash-reporting.md`), and keep the work short and safe to run twice.
- Sync jobs follow the offline queue in `api-and-integrations.md`.

## Push (Firebase Cloud Messaging)

- Store the push token on the server against the signed-in user. Refresh it on token change and
  remove it on sign-out. Exclude it from backups (`auth-and-security.md`).
- Lock-screen text shows to anyone holding the phone. No amounts, names or codes in it unless the
  owner decides otherwise and the decision is in `DECISIONS.md`.
- Data safety: adding push or a new notification SDK is a disclosure check in the same step
  (`play-store-release.md`).

## Phone makers' battery limits

Some phone makers stop background work and alarms for apps the user hasn't opened lately, beyond
what stock Android does. How much varies by brand and version: **Not verified** for any one
brand. Rules:

- Test on the real phone the owner uses (`phone-testing.md`), not only the emulator.
- Don't ask users to turn off battery optimisation unless reminders are the app's core job. Google
  Play limits that request (**Not verified** today: check the policy page first).
- When a reminder can't be guaranteed, the app says so in settings ("Reminders may be late if
  battery saver is on").

## Debug: "it works on the emulator but not on my phone"

Check in this order, and write down each answer:

1. Permission: `adb -s <serial> shell dumpsys package <package> | grep POST_NOTIFICATIONS`.
2. Channel or app notifications turned off: `adb -s <serial> shell dumpsys notification | grep -A3 <package>`.
3. Is the alarm scheduled at all: `adb -s <serial> shell dumpsys alarm | grep -B2 -A6 <package>`.
4. Exact-alarm permission refused (look for `SecurityException` in `adb logcat`).
5. Doze: `adb shell dumpsys deviceidle force-idle`, wait, then `adb shell dumpsys deviceidle unforce`.
   This changes a phone setting: report it and put it back in the same message.
6. The phone maker's battery setting for the app (a human step: one instruction to the owner).

## Tests

- Unit test the scheduling rules with a fake clock: next reminder time, time zones, a past date
  is skipped, reschedule after the user edits the item.
- Widget test the "notifications are off" state and its settings button.
- A phone check proves delivery: schedule one a few minutes ahead, lock the phone, screenshot it.
  Without that, "the reminder fires" is **Not proven**.
