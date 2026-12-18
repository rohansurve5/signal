# Quality bar

These are the shortcuts Signal never takes. Check the diff for them before every report.

## Never do these

1. **Skip, focus or delete a test.** No `.skip`, `xit`, `.only`, `skip: true`, `@Ignore`, `pytest.mark.skip`, and no commenting a test out.
2. **Remove or weaken an assertion.** That includes swapping an exact check for a looser one, such as checking "not null" where the test used to check the value.
3. **Silence a tool without a written reason.** This covers `@ts-ignore`, `eslint-disable`, `as any` and `: any`, `# noqa`, `# type: ignore`, `// ignore:`, `@Suppress`, coverage-ignore comments, and lint rules switched off in config.
4. **Lower a threshold.** Coverage minimums, lint severity, performance budgets, timeouts made longer just to get a pass.
5. **Report a stub as done.** `TODO`, `UnimplementedError`, `NotImplementedError`, "not implemented", hard-coded fake data or an empty handler is _Not proven_ until it is real.
6. **Change a test so it agrees with wrong behaviour.** If the test is right, fix the code. If the test is wrong, say why in the report.
7. **Update golden or snapshot files** (screenshots, PDFs, output checksums) without the owner's OK. They exist to catch unintended change.
8. **Add test-only paths in app code**, such as `if (isTest)` or `if (kDebugMode) return fake`, unless the project already uses that pattern on purpose.
9. **Swallow errors** with a catch-all that hides the failure (`catch (_) {}`, `except: pass`) unless the reason is written down.

## A written reason

A suppression or skip is allowed only with a reason the owner can read, on the same line or the line just above it:

```dart
// reason: generated code from build_runner trips this lint; fixed upstream in v3
// ignore: invalid_annotation_target
```

```ts
// eslint-disable-next-line no-console -- startup banner is meant to print once
```

The reason says why it is safe, not just what the rule is. Every allowed item still goes into the report.

## Check the diff before you report

Run this from the project root:

```sh
python3 <skill>/scripts/check_diff.py --base <commit before this task>
```

- Leave out `--base` to check uncommitted work only. `--base auto` checks everything since the upstream branch.
- New files that aren't committed yet are included.
- **Violations** must be 0 before you claim the work is done.
- **Allowed with a reason** and **warnings** (stubs, TODOs) are listed in the report under Risks.

## What the script cannot see

Read your own diff for these as well:

- An assertion changed to something weaker, though the count stayed the same.
- A mock that replaces the very thing under test.
- A test whose input was changed so the bug no longer shows.
- An error caught and logged, but never shown to the user and never re-thrown.
- A retry loop or a longer timeout hiding a real failure.
- A feature flag left on (or off) in a release build.

## When the bar blocks you

If the work can't be finished without breaking one of these rules:

1. Stop.
2. Report it as **Not proven**, and say what is stopping it.
3. Offer two or three ways forward, with your recommendation.

Leaving it unfinished and saying so is always acceptable. Hiding it never is.
