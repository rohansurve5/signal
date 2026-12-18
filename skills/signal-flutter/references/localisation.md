# Localisation

Translate words, and format numbers, dates and money for the user's language. Never ship a
language that is only partly translated without the owner knowing.

## Setup (Flutter gen-l10n)

- Strings live in ARB files: `lib/l10n/app_en.arb` (the template), then `app_hi.arb`, `app_mr.arb`
  and so on. `l10n.yaml` points at them.
- Turn on `generate: true` under `flutter:` in `pubspec.yaml`, depend on `flutter_localizations`
  and `intl`, and run `flutter gen-l10n` (it also runs on `flutter pub get` and on build).
- The app passes `AppLocalizations.localizationsDelegates` and `supportedLocales` to
  `MaterialApp`.
- **Not verified**: the default output folder of generated files changed across Flutter versions
  (synthetic package versus a folder in `lib/`). Follow what the app's `l10n.yaml` sets, and check
  the current internationalisation page on docs.flutter.dev before setting up a new app.

## Rules for strings

1. **No user-visible text in widgets.** Every string goes through `AppLocalizations.of(context)`.
   Debug-only screens are the only exception.
2. **Whole sentences with placeholders**, never pieces glued together:
   `"invoiceDue": "Invoice {number} is due on {date}"`. Word order differs between languages.
3. **Plurals and gender use ICU syntax**:
   `"{count, plural, =0{No invoices} =1{1 invoice} other{{count} invoices}}"`.
4. Every key in the template has a `@key` entry with a `description` for the translator, plus
   placeholder types (`int`, `DateTime`, `String`).
5. Keys describe the meaning (`saveInvoiceButton`), not the English words (`save`).
6. Don't reuse one key for two places because the English happens to match.

## Numbers, dates and money

- Format with `intl` (`NumberFormat`, `DateFormat`) for the current locale. Never build them by hand.
- Money: integer minor units in the code (`architecture-and-state.md`), formatted at the edge with
  `NumberFormat.currency(locale: ..., symbol: ...)`. The currency comes from the data, not from
  the phone's language.
- Indian grouping (12,34,567) comes from the locale (`en_IN`, `hi_IN`). Test it.
- Dates shown to users use the locale's format. Dates stored or sent use ISO 8601 in UTC.

## Missing-translation report

A partly translated language shows English in the middle of Hindi. Make the gap visible:

- Set `untranslated-messages-file: build/untranslated.json` in `l10n.yaml`. `flutter gen-l10n`
  then lists every key that is missing per language.
- Each release that touches strings reports: per language, translated keys / total keys and the
  missing count. Put it in the Signal report and the release notes.
- A language below 100% is shipped only with the owner's yes, recorded in `DECISIONS.md`. The
  other choice is to remove it from `supportedLocales` until it is complete.
- When a project merges translations from separate files (for example, one fragment per feature),
  the merge script is the single way to change ARB files. Use it.

## Layout in other languages

- Hindi, Marathi and many other languages run longer than English, and Devanagari script needs
  more line height. Test the small-phone sizes (`ui-and-responsive.md`) in the longest language.
- Bundle a font that covers the scripts you ship, so the text never falls back to boxes.
- If a right-to-left language is ever added, test with `Directionality` set to RTL, and use
  `EdgeInsetsDirectional` and `AlignmentDirectional` from the start.

## Proof

| Claim                                     | Proof                                                                            |
| ----------------------------------------- | -------------------------------------------------------------------------------- |
| Strings are translated                    | The untranslated report shows 0 missing for that language                        |
| Layout holds                              | Small-phone widget tests in the longest language, plus a screenshot on the phone |
| Numbers and money are formatted correctly | Unit tests per locale (`en_IN`, `hi_IN`, and the others shipped)                 |
