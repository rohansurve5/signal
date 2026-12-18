# Git safety

Git is the owner's backup and history. Keep it small, readable and recoverable.

## Small commits

- Aim for **100–300 changed lines per commit**, each about one idea. Generated files and lock files may push a commit over; say so in the message.
- Commit when one slice works and its tests pass, not at the end of the day.
- Never mix a refactor and a behaviour change in one commit.

## Messages in plain English

- **Subject:** what is now true, in 72 characters or less. Example: "Paid invoices show the date they were paid", not "update invoice stuff".
- **Body:** why, and anything a reviewer needs (a decision ID, a migration, a known limit).
- Add any attribution lines the project or session requires.

## Never

| Command                                               | Why it's banned                                     |
| ----------------------------------------------------- | --------------------------------------------------- |
| `git push --force` / `-f` / `--force-with-lease`      | Can destroy history on the remote                   |
| `git reset --hard`                                    | Throws away uncommitted work for good               |
| `git clean -f` / `-fd` / `-x`                         | Deletes untracked files, including ones git ignores |
| `git checkout -- .` / `git restore .`                 | Throws away all local changes                       |
| `git branch -D`                                       | Deletes a branch even when it has unmerged work     |
| `git rebase` / `git commit --amend` on pushed commits | Rewrites history others may have                    |
| `--no-verify` on commit or push                       | Skips the gate. Fix the failure instead.            |
| `git stash drop` / `git stash clear`                  | Deletes saved work                                  |

If one of these really is needed, explain why and ask the owner. Let them run it.

Optional extra safety: `templates/hooks/git_safety_guard.py` with `templates/hooks/claude-settings.git-safety.json` blocks these commands inside Claude Code for one project. Install it only with the owner's yes, and only in that project's `.claude/` folder, never globally.

## The local gate (no paid CI)

The project's `./verify` script runs everything: analyzer or lint, tests, and any project checks. The pre-push hook (`templates/pre-push`) runs `./verify` and blocks the push if it fails.

To install it in a project:

```sh
mkdir -p .githooks && cp <skill>/templates/pre-push .githooks/pre-push && chmod +x .githooks/pre-push
git config core.hooksPath .githooks
```

`core.hooksPath` is stored in that repo only, so nothing changes globally.

In a project with the 3-branch rule, the same `pre-push` also runs the branch guard first (`references/branching.md`).

## Pushing

- Push only when the project's CLAUDE.md or the owner allows it. Otherwise leave it to the owner and report the count.
- Push only after `./verify` passes (the hook enforces this).
- Never push to a different remote or branch than the one already set up, unless the owner asks.

## At the end of every session

Run these and put the results in the report:

```sh
git status --short                       # uncommitted files
git log --oneline @{u}..HEAD             # unpushed commits (when an upstream exists)
git log --oneline HEAD --not --remotes   # unpushed commits (when there is no upstream)
git remote -v                            # is there a remote at all?
```

- **No remote** means the code exists on one computer only. Put it under Risks in every report until it is fixed. Adding a remote is the owner's call: it is a human step.
- Unpushed commits are listed under Risks, with their count.
- Releases are tagged (`vX.Y.Z+build`) once the owner confirms the upload.
