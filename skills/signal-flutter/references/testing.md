# Testing

Tests are the proof behind "it works". Each kind of test proves a different thing. Use the
cheapest kind that can actually catch the bug.

| Kind        | Proves                                                                    | Where                         | Runs in `./verify`                       |
| ----------- | ------------------------------------------------------------------------- | ----------------------------- | ---------------------------------------- |
| Unit        | Logic: money, dates, rules, parsing, state changes                        | `test/`                       | Yes                                      |
| Widget      | A screen shows the right thing in each state, and taps do the right thing | `test/`                       | Yes                                      |
| Golden lock | A shipped output (PDF, receipt, key screen) is exactly what it was        | `test/goldens/`               | Yes                                      |
| Migration   | Old databases open and keep their data                                    | `test/` + `test/fixtures/db/` | Yes                                      |
| Integration | The real app works end to end on a real phone or emulator                 | `integration_test/`           | No: run on a device (`phone-testing.md`) |

## Unit tests

- Money and tax: **table tests** with hand-checked expected values, including zero, rounding
  edges, the largest realistic amount and negative cases. The table is the oracle: never fill it
  in from the code's own output.
- Every bug fix starts with a test that fails for that bug, which stays as a regression test
  (signal-core debugging).
- Fake the clock (pass a `DateTime Function()` or use a clock package), so dates never depend on
  when the test runs. Time-zone-sensitive code gets a test in a different zone.

## Widget tests

- Give the screen fake repositories, never real network or disk.
- Cover loading, empty, error and data (`ui-and-responsive.md`), plus the small-phone sizes for
  a new layout.
- Find widgets by what the user sees (`find.text`, `find.bySemanticsLabel`) or by a `Key` on
  important parts, not by widget type deep in the tree.
- `pumpAndSettle` hangs on endless animations, so use `pump(duration)` for those.

## Golden locks: freeze what has shipped

When a release ships an output that users rely on (an invoice PDF, a receipt, a printed report,
the layout of a key screen), lock it. Changing it later must be a decision, never an accident.

How a lock works:

1. Golden files are kept in `test/goldens/<lock-name>/`: images from `matchesGoldenFile`, PDF
   bytes, or extracted text plus a SHA-256 of the bytes.
2. A lock script, `tool/<lock-name>_lock.sh`, runs those tests **and** compares the golden files
   with the main branch: `git diff --name-only --diff-filter=MDR main -- test/goldens/<lock-name>`.
   A changed or deleted golden fails the lock. A new golden adds coverage and is fine.
3. The only way past a changed golden is the **owner's explicit "yes" in the chat** for that
   output, after Claude shows what changed (the diff image or the text diff). Only then is the
   run's flag set, for example `<LOCK>_GOLDENS_CHANGED_OK=1 sh tool/<lock-name>_lock.sh`. A yes to
   something else, or "looks fine" about another screen, is not a yes. The **commit message
   records it**: the lock name, the owner's words, the date and the reason. For example
   `Approved golden change (invoice-pdf): owner said "yes, new font is right" on 2026-11-08`.
4. The lock runs in `./verify` (or the pre-merge check) once the output has shipped.

Rules:

- Regenerate goldens (`flutter test --update-goldens`) **only** after that "yes" for that
  output. Otherwise a changed golden is a bug to fix.
- Goldens depend on fonts and the renderer. Bundle the fonts the output uses, generate the goldens
  on the same machine type that checks them, and note the Flutter version in the lock script's
  header.
- For PDFs, also compare extracted text, so a font or layout change shows where it is.

## Migration tests

See the procedure in `offline-and-storage.md`. In short: migrate from every shipped schema
version, validate it against the snapshot, and open a real old database file (fake data) with
the new code.

## Integration tests on the real phone

- Use the `integration_test` package and `flutter test integration_test/<file>.dart -d <device>`.
- Cover the main journeys: first launch and onboarding, the primary action, sign-in (with test
  credentials, `auth-and-security.md`), and offline then back online.
- They need a phone or emulator, so they don't run in `./verify`. Run them before a release and
  after changes to a journey, and paste the result and a screenshot in the report.
- Plugins that need Play services (billing, Play Integrity, sign-in) may only work on a phone
  with Play installed. Say so when an emulator can't prove it.

## Coverage: reported, never gated

`./verify` runs `flutter test --coverage` and prints the line coverage. It is a signal, not a
pass mark:

- Report it in the Signal report, together with the change since the last report.
- Don't add a coverage threshold to `./verify`. A gate on a number invites tests that touch lines
  without checking anything.
- What counts is that the risky code is tested: money, auth, migrations, sync. Name those tests
  in the report.

## Flaky tests: quarantine with the owner's yes

A flaky test (passes and fails with no code change) is a bug, in the test or in the app.

1. Prove it is flaky: run it 20 times (`for i in $(seq 20); do flutter test <file> || echo FAIL $i; done`).
2. Look for the cause first (signal-core debugging): time, order between tests, real network,
   animations, shared state, async work that was never awaited.
3. If it can't be fixed now, **quarantine** it only with the owner's yes:
   - Mark it with `skip:` and a reason on the same line: what is flaky, how often, and a date.
     The quality-bar check refuses a skip with no reason.
   - List it in `test/QUARANTINE.md`: test name, date, failure rate, suspected cause, owner.
   - Report it under Risks in every Signal report until it is fixed.
4. A quarantined test is fixed or deleted within two weeks. Deleting one needs the owner's yes too.

Never retry a flaky test automatically until it passes. That hides real failures.

## Before calling tests done

- [ ] `./verify` passes, with the test count and coverage line pasted.
- [ ] The new behaviour has a test that would fail without the change (break the code briefly and
      watch the test fail, then restore it).
- [ ] No test was skipped, deleted or weakened (`check_diff.py` from signal-core).
