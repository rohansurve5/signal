# Firebase

Firebase moves app data and rules to a server Google runs. The rules file is the only thing
between the internet and the data, so rules get the same care as payment code: fresh-eyes review
on every change (signal-core).

## Setup facts

- Config files (`google-services.json`, `firebase_options.dart`) identify the project. They are
  not secrets and are normally committed. Real secrets (service-account keys, admin SDK JSON) are
  never in the app repo. `./verify` refuses tracked `*service*account*.json` files.
- Use separate Firebase projects for development and production when the app writes real user
  data. The debug build (`.dev` application ID suffix, `android-build-and-signing.md`) is a
  separate Android app in the dev project.
- Register **both** SHA-1 and SHA-256 fingerprints for every signing key that matters: debug,
  upload, and the **Play App Signing key** (shown in Play Console). Without the Play key,
  Google sign-in works on local builds and fails for every user who installed from Play.

## Firestore security rules: deny by default

Start from a file that refuses everything, then open exactly what each screen needs:

```
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    match /{document=**} { allow read, write: if false; }   // nothing is open by accident

    match /users/{uid} {
      allow read: if isOwner(uid);
      allow create: if isOwner(uid) && validUser(request.resource.data);
      allow update: if isOwner(uid) && validUser(request.resource.data)
                    && request.resource.data.diff(resource.data).affectedKeys()
                       .hasOnly(['name', 'updatedAt']);
      allow delete: if false;
    }
  }
  function isOwner(uid) { return request.auth != null && request.auth.uid == uid; }
  function validUser(d) { return d.keys().hasOnly(['name', 'createdAt', 'updatedAt'])
                              && d.name is string && d.name.size() <= 80; }
}
```

Rules for writing rules:

- Every `allow` names who (`request.auth.uid`), what shape (`keys().hasOnly`, types, sizes)
  and which fields may change (`diff().affectedKeys()`).
- Never `allow read, write: if request.auth != null;`. Being signed in is not permission to read
  everyone's data.
- Fields the server owns (plan, credits, role, payment status) are never writable by the client.
  Cloud Functions with the Admin SDK change them.
- Lists: rules are not filters. A query must ask only for documents the rules allow, or the
  whole query fails.

## Emulator tests for rules

Every rule has tests that prove it allows the right request **and refuses the wrong ones**. A
rules file without refusal tests is not proven.

- Run them with the Firebase emulator suite and the official rules unit-testing library
  (`@firebase/rules-unit-testing`, in a small Node test folder such as `test/rules/`).
- For each collection, test: the owner can do the allowed action; another signed-in user can't;
  signed-out can't; extra fields are refused; changing a server-owned field is refused.
- Add the rules tests to `./verify` when the emulator is available on the machine
  (`firebase emulators:exec --only firestore "npm --prefix test/rules test"`). If it isn't, say
  in the report that the rules are **Not proven** on this run.
- The emulator serves any query without an index. Passing rules tests say nothing about indexes.

## Indexes: check before every deploy and release

`firestore.indexes.json` is a declaration, not a deployment. Committing an index does nothing
until it is deployed, and a query with no index fails with `FAILED_PRECONDITION`. The app shows
its error state, which looks like a network problem, and nothing appears in logcat.

Before each deploy and each app release:

1. List the indexes the project actually has:
   `gcloud firestore indexes composite list --project <id> --format=json`, or
   `firebase firestore:indexes --project <id>`.
2. Compare them with `firestore.indexes.json`. Declared but missing: **error**. Declared but
   still building: **error**. Present but not declared: a note only. Deleting an index is the
   owner's decision.
3. Deploy with `firebase deploy --only firestore:indexes` and wait until each index is ready.
4. A declared index can still be wrong: for example, an aggregation (`sum`, `average`) needs the
   aggregated field in the index. Only running the real query against the real project proves
   it. Run each new query once against the dev project before release.

A small script (`tool/check_indexes.sh` or `.py`) that does steps 1 and 2 and exits non-zero on an
error belongs in the release script's pre-flight. **Not verified**: the exact JSON fields printed
by each CLI version. Read the output once and match the script to it.

## Cloud Functions

- Deploy through a script, never by hand from a dirty tree.
- Every function that takes money or changes server-owned fields checks the caller
  (`context.auth` or App Check) and validates the input.
- Webhooks verify the signature, are idempotent (same event twice changes nothing twice), and
  return an error when the work failed, never "OK".
- Scheduled functions check in when they finish (heartbeat, `monitoring.md` in signal-core).

## Deploy order

Rules and indexes go **before** the app release that needs them, and functions go before the app
that calls them. The release notes say what was deployed, when, and from which commit.
