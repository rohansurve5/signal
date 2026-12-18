# Play policy checks for a plan

Check each module the plan uses against this list. Put the rules that apply in the plan's
`## Scope & Play policy` section, in plain words. Policies change: in the plan, say "check the
current Play policy before release" next to anything about dates or target API levels.

## Every app

- **Privacy policy.** A link in the store listing **and** inside the app (Settings or About). The
  MVP needs a screen that shows it.
- **Data safety form.** Every SDK that collects data (ads, crash reports, analytics, billing) is
  listed in Play Console. Adding an SDK later means updating the form in the same step.
- **Account deletion.** Only if the app has accounts: an in-app path to delete the account and its
  data, plus a web link. An app with no login has no account to delete; say so.
- **Permissions.** Ask only when the feature is used, with a one-line reason shown first. No
  broad storage permission: save exports through the system share sheet or file picker.

## AdMob + consent

- Show Google's consent form (the UMP SDK) before ads load where the law needs it (EEA, UK and
  others). The form is Google's own; the plan needs no custom consent screen.
- Settings must have a "Privacy & ads" entry that opens the consent options again.
- Ads are labelled, stay off forms, PIN and money actions, and are never placed where a tap on
  "Save" could hit an ad. No ad on app open before the first screen.
- If the app could appeal to children, the Families policy applies: flag it as `OPEN`.

## Billing (paid upgrade)

- Any digital unlock inside the app (remove ads, pro features) uses **Google Play Billing**. No UPI,
  card form or payment link for in-app digital goods.
- A one-time unlock is a non-consumable in-app product. The plan needs a **Restore purchase** action.
- Show the price from Play (it adds local tax); never hard-code a "₹99 incl. GST" claim.

## PIN and biometric

- The PIN stays on the device, stored as a salted hash, never in plain text.
- Fingerprint uses the system prompt (BiometricPrompt). The app never sees or stores fingerprints.
- **Forgot PIN** must not lock the owner out of their own data. Offline options: unlock with the
  fingerprint, or reset the PIN after a clear warning. Any choice that wipes data is `OPEN`.

## Reminders and notifications

- **Never full-screen intent.** Do not request `USE_FULL_SCREEN_INTENT`; Play allows it only for
  calling and alarm-clock apps. A reminder is a normal notification.
- **Never `USE_EXACT_ALARM`.** Play keeps it for alarm-clock and calendar apps only.
- **Default: inexact.** A simple daily reminder uses an inexact schedule (it may arrive a few
  minutes late; say so in the UI).
- **`SCHEDULE_EXACT_ALARM` only when the user grants it.** Allowed when the time really matters
  (a medicine or appointment reminder). The plan must have an in-app reason screen, listed as a
  screen whose spec names `SCHEDULE_EXACT_ALARM`: it says why in one line, then opens the system
  "Alarms & reminders" setting. If the user says no, reminders still work, inexact.
- Ask for the notification permission (Android 13+) only when the user turns a reminder on.

## Export and backup

- Files are made on the device and shared by the user (share sheet or save picker).
- A backup file holds the user's financial data: say in the UI where it goes and that the user
  controls it.

## Login and cloud

- Offline-first recipes keep login and cloud sync out of the MVP unless the recipe says otherwise.
- If login comes later: Data safety update, account deletion path, and a privacy policy update.

## Health and fitness apps

- Any app about health, fitness, medical, period, sleep or mental health must fill in the
  **Health apps declaration** in Play Console. Write this note in the plan's policy section.
- Health Connect data needs its own permission declaration. No medical claims the app cannot back.

## Finance apps

- A cash book or expense tracker is a record-keeping tool, not a lender. If the plan ever adds
  loans, credit or investing, the Financial services declaration applies: flag it as `OPEN`.
