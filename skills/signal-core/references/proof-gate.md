# Proof gate

No claim of "done" without fresh proof. **Fresh** means it ran in this session, after the last change to the code it covers. An old run, a run on another branch, or a run from memory doesn't count.

## Two labels only

| Label                                            | Meaning                                                                                    |
| ------------------------------------------------ | ------------------------------------------------------------------------------------------ |
| **Proven**                                       | A command, test or the owner's own check showed it. The proof is written beside the claim. |
| **Not proven** (on the dashboard: _Claude says_) | Built or believed, but not shown. Say what proof is missing and how to get it.             |

There is no "mostly proven". If part of a claim is proven, split it into two claims.

## Claim → proof needed

| Claim                               | Proof that counts                                                                                          |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| "Tests pass"                        | The full test command, run after the last edit, with the pass/fail counts                                  |
| "Bug fixed"                         | A check that **failed before** the fix and **passes after** it. Show both outputs.                         |
| "Feature works"                     | A test that walks the user's path (widget, integration or end-to-end), or the owner confirming on a device |
| "It builds"                         | The build command's output with exit code 0                                                                |
| "Lint / analyzer clean"             | The analyzer's output showing zero issues                                                                  |
| "No regressions"                    | The **whole** suite, not a subset                                                                          |
| "Migration is safe"                 | A test that upgrades a database with data from the previous schema, and checks the data afterwards         |
| "Faster / smaller"                  | A before-and-after measurement made the same way both times                                                |
| "Secure" / "only owners can see it" | A test that tries the forbidden thing and is refused (e.g. user A reads user B's data → denied)            |
| "Deployed"                          | The live URL or health check answering after the deploy, with the version shown                            |
| "Release ready"                     | Each release checklist item with its own proof (`references/release-basics.md`)                            |
| "Works on the phone"                | The owner's confirmation, in their words, with the date, written as "Proven by owner"                      |
| "Docs updated"                      | The file and section names                                                                                 |

## Things that are NOT proof

- "It compiles." That proves the syntax, not the behaviour.
- A test you wrote that has never been seen failing. For bug fixes it must fail first.
- Reading the code and judging it correct.
- A passing run of a few tests when the claim is about the whole app.
- Output from before your last edit.
- Another tool's or session's summary. HANDOFF.md claims count as _Claude says_ until re-checked.

## Red-flag words

If your draft says **should, probably, seems, likely, I think, I believe, appears to, ought to** or **in theory**, you have not proven it. Do one of these:

- run the check and replace the word with the result; or
- write the claim as **Not proven**, with what is missing.

## When a check fails

- Say it failed, in the first line about that claim.
- Show the key lines of output, not a paraphrase.
- Don't re-run until it goes green without changing anything. A test that passes on retry is flaky and needs fixing (see `debugging.md`).
- Never mark the step done on the dashboard.

## Proof that needs the owner

Some proof only a person can give: how it looks and feels on a real phone, a store console screen, a payment with real money.

1. Set it up as a human step, with exactly what to check and what they should see.
2. Until they reply, the claim is **Not proven**, waiting on the owner.
3. When they confirm, record "Proven by owner, <date>".
