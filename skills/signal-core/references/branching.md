# The 3-branch rule

Every new project repo that Signal creates or sets up for a student has three branches:

| Branch        | Say it as   | What it holds                                |
| ------------- | ----------- | -------------------------------------------- |
| `development` | development | Daily work. The default and working branch.  |
| `uat`         | UAT         | What the owner is testing before release.    |
| `production`  | production  | What users have. Only tested work goes here. |

Branch names are lowercase. Say "UAT" to people.

## One way only

Work moves **development → uat → production**, never back and never skipping a step.

- `uat` only takes commits that are already on `development`.
- `production` only takes commits that are already on `uat`.
- `uat` and `production` are never force-pushed and never deleted.
- `main`, if the repo had one, is left as it is. Nothing is deleted.

## Set it up

At project setup (a new repo, or the first time Signal sets up an existing one), run:

```sh
python3 <skill>/scripts/setup_branches.py <project root>
```

It makes the three branches from the current branch, switches to `development`, installs the guard,
pushes all three, and makes `development` the default branch on GitHub with `gh` (when signed in).
Running it again changes nothing. If there is no GitHub repo yet, or `gh` isn't signed in, it prints one
simple step for the student. Pass it on as a human step, word for word.

## The local guard (free)

`templates/hooks/branch-guard` is copied into the project's hooks folder (`.githooks/`), and the
project's `pre-push` calls it before anything else. Both Signal `pre-push` templates already have the call.
It blocks, with a short message saying what to do instead:

- a push to `production` that is not already on `uat`
- a push to `uat` that is not already on `development`
- a force push or delete of `uat` or `production`

Other branches push freely. Never bypass it with `--no-verify`.

## GitHub protection

- **Public repo:** the script also turns on GitHub branch protection for `uat` and `production`:
  no force push, no delete, no merge commits (linear history), and the rules hold for admins too.
  No pull request is required, so the owner moves work up with the fast-forward pushes below.
- **Never press Rebase or Squash** on a pull request into `uat` or `production`. They make new commits
  that aren't on the branch below, and no free GitHub setting stops them. The local guard then blocks
  the next step until the owner fixes it.
- **Private repo:** it skips this and prints one line:
  "Local guard is on. GitHub protection needs a public repo or GitHub Pro."
  Never ask the student to pay. The local guard is enough.

## Moving work up

```sh
git checkout uat && git merge --ff-only development && git push
git checkout production && git merge --ff-only uat && git push
git checkout development
```

If `--ff-only` refuses, `uat` or `production` got a change that isn't on the branch below it. Stop and
tell the owner; don't force anything.
