# Debugging

First prove the bug, then find the cause, then fix it, then keep the proof. Never fix something you can't see failing.

## 1. Build a check that shows the bug

Make something that **fails now** and will pass when the bug is gone. In order of preference:

1. an automated test (unit, widget, integration);
2. a small script or command with a clear pass/fail output;
3. exact steps for the owner, with the expected result and the actual result (a human step), when only a device shows it.

Run it and confirm it fails **for the reason in the report**, not for a setup mistake. Keep that output; it goes in the Signal report.

If you can't make it fail, say so. Write down what you tried and ask the owner for the missing detail (device, account, data, steps). Don't fix blind.

## 2. Find the cause

- Read the whole error and stack trace. The first line is often not the cause.
- Follow the bad value backwards to where it first goes wrong.
- Compare with a case that works: other input, an older commit (`git log`, `git bisect`), another device.
- Change one thing at a time. Undo each experiment that didn't help.
- Temporary logging is fine. Remove all of it before you report.
- Write the cause in one sentence before writing the fix. If you can't, you haven't found it yet.

## 3. Fix the cause, not the symptom

- Fix it where the cause is, not where the error shows up.
- These are **not** fixes: retries, longer timeouts, catch-and-ignore, null checks that hide bad data, or special cases for the one failing input. Use them only if the cause is outside your control, and then write down why.
- Look for the same mistake elsewhere: other callers, similar screens. Mention them. Fix them only if they're inside the task.

## 4. Keep the check

- The check from step 1 becomes a permanent regression test, named after the behaviour, e.g. `paid invoice keeps its total after app restart`.
- Run it: it must now pass. Then run the full suite.
- In the report, show the failing output from before and the passing output from after.

## The three-attempt limit

If three fix attempts in a row fail, stop. Don't try a fourth guess. Report:

- what the bug is and how to reproduce it;
- what you have ruled out, with evidence;
- your best theory, marked **Not proven**;
- what you need from the owner, or a proposed next experiment.

## Flaky tests

A test that sometimes passes and sometimes fails has a real cause: timing, shared state, order, dates, randomness or the network.

- Run it several times to measure how often it fails. Then find the cause, using the same steps as above.
- Never re-run until green, and never add a retry to make it pass.
- Quarantining a flaky test (skipping it temporarily) needs the owner's yes and a written reason with a date. It counts as a risk in every report until it is fixed.
