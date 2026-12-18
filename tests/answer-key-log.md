# Answer key log

The routing cases files hold answer keys: what a model should pick for each prompt. Changing an answer to match
what a model did makes a blind run look better without making the router better. So **an answer changes only with
a written reason**, recorded here as a new row at the bottom. The `Key` is a fingerprint of the file's answer
columns; `tests/test_answer_keys.py` prints the new one when the answers change.

Earlier changes (before this log) are described in `CHANGELOG.md`: 0.2.0 settled Flutter cases #4, #6, #7, #8
and #10 after run 1, and 0.2.1 changed #8 (adds `firebase`) and #18 (adds `notifications-and-background`).

| File                       | Date       | Cases    | Reason                                                                                                                                                                            | Key                |
| -------------------------- | ---------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------ |
| `routing-cases.md`         | 2026-11-08 | baseline | Starting point for this log: the answers as of version 0.2.1, checked by three blind runs                                                                                         | `11f9608c65a62909` |
| `routing-cases-flutter.md` | 2026-11-08 | baseline | Starting point for this log: the answers as of version 0.2.1, after blind run 4                                                                                                   | `57b1126dda6a956f` |
| `routing-cases-flutter.md` | 2026-11-08 | #10      | Key rule only, mode and references unchanged. The owner set the golden rule in Step 3 prep: the approval is an explicit "yes" in chat, recorded in the commit message, not a flag | `24cf35a56642ffd0` |
| `routing-cases.md`         | 2026-11-08 | #21, #22  | New cases only, no old answer changed. From the first real test (a Flutter app's Step 1): a pasted plan is the Planner's plan (#21), and a pasted full scope is the yes (#22) | `adab0fc21e315fe8` |
| `routing-cases-flutter.md` | 2026-11-08 | #21–#23   | New cases only, no old answer changed. From the first real test: the setup step makes the upload key (#21), a release needs a real phone (#22), a routine emulator run needs no phone-testing (#23) | `954a1700633b1be9` |
| `routing-cases.md`         | 2026-11-22 | #23       | New case only, no old answer changed. 0.4.7 adds the 3-branch rule: setting up a new repo with development, UAT and production loads `branching` | `65d51a53523b58e5` |
| `routing-cases.md`         | 2026-11-29 | #24–#30   | New cases only, no old answer changed. 0.5.0 adds the claude-app project type (#24–#30) | `5ce66d8ff580d33c` |
| `routing-cases.md`         | 2026-12-18 | #24–#30   | Public release: the Claude-app security skill is not shipped in the public plugin (owner decision D3, 18 Dec 2026), so no case can require it. Modes unchanged; only that one name is removed from #24–#30 | `24ad0e747f84cd9e` |
