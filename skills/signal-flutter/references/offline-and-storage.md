# Offline and storage

Users' data lives on their phones. A storage mistake loses data that can't be recovered, so any
schema change is a **migration**: scope card first, fresh-eyes review before reporting
(signal-core).

## Pick the store that fits (new code)

| Data                                                    | Store                                                                                                                |
| ------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| Records the user creates (invoices, customers, entries) | A real database: Drift (SQLite) when the app is local-first, Firestore when the data syncs between people or devices |
| Small settings (theme, last tab, onboarding done)       | `shared_preferences`                                                                                                 |
| Tokens, PINs, keys                                      | `flutter_secure_storage` (see `auth-and-security.md`), never prefs                                                   |
| Files (PDFs, photos)                                    | The app's documents folder via `path_provider`; store the path in the database, not the bytes                        |
| Caches that can be rebuilt                              | The cache folder (it is excluded from backups and may be cleared by the system)                                      |

Follow what the app already uses. Don't add a second database for one feature.

## Drift: the migration procedure

Every step, in order, for every change to tables, columns, indexes or views:

1. **Snapshot first.** Before editing any table, make sure the current schema is saved
   (`drift_schemas/drift_schema_vN.json`). If it is missing, save it now from the unchanged code.
   - Newer drift: `dart run drift_dev make-migrations` (configure the database in `build.yaml`
     under `drift_dev` options). It saves snapshots, writes step-by-step helpers and generates
     migration tests.
   - Older setup: `dart run drift_dev schema dump <database.dart> drift_schemas/` and
     `dart run drift_dev schema generate drift_schemas/ test/generated_migrations/`.
   - Use the one the app already uses. Commands are from the drift docs
     (drift.simonbinder.eu/migrations). Check them against the drift version in `pubspec.lock`.
2. **Change the tables**, then raise `schemaVersion` by exactly 1.
3. **Write the migration step** for `from N to N+1` in `onUpgrade` (or the generated step-by-step
   helper). Never edit an old step that has already shipped.
4. **Regenerate**: run the code generator, then save the new snapshot (step 1 again).
5. **Migration test** (in `testing.md`): migrate from **every** earlier shipped version to the
   new one, and check that the schema matches and that existing rows survive with correct values.
   Drift's `SchemaVerifier` compares the migrated schema with the snapshot.
6. **Open a real old database file.** Keep a small `.sqlite` file from each shipped version in
   `test/fixtures/db/` (fake data only, never a user's file). A test copies it, opens it with the
   new code, and checks the rows. Generated schemas can match while real data still breaks:
   NULLs, odd dates, values from an old bug.
7. **Backups**: if the app exports or restores backups, test restoring an old backup into the new
   schema.
8. Commit the snapshot, migration, tests and fixture together.

Rules:

- A migration never drops a column or table that holds user data in the same release that stops
  using it. Stop writing to it first, and remove it in a later release.
- Adding a NOT NULL column needs a default, or a backfill inside the migration.
- Migrations run in a transaction. A failed migration leaves the old database untouched and
  reports to crash reporting.
- Heavy backfills (thousands of rows) run in batches. For work done outside the migration, use an
  isolate (`performance.md`).

## Firestore offline

- Offline persistence is on by default on Android and iOS. Note the app's `Settings` choice in
  `DECISIONS.md` if it changes the cache size.
- **Writes queue while offline.** The UI shows a saved-on-this-phone state, not "sent", until the
  server confirms (`hasPendingWrites` in snapshot metadata).
- Listeners return cached data first (`isFromCache`). A screen that must be fresh says so when the
  data is from the cache.
- Use transactions only when online is guaranteed: they fail offline. Use batched writes or
  `FieldValue.increment` for counters.
- Every query needs its index deployed (`firebase.md`). A missing index looks like a network error.
- Test offline behaviour against the emulator, or by turning off networking on a test phone, and
  report that as a phone check (`phone-testing.md`).

## shared_preferences

- Keep the keys in one file as constants, never as string literals scattered around the code.
- Store simple values. For structured settings, store versioned JSON
  (`{"v": 2, ...}`) and migrate in code when `v` is old. Test the migration from each old shape.
- Never store anything secret, and never store data the user would miss if it vanished.
- The newer `SharedPreferencesAsync` / `SharedPreferencesWithCache` APIs exist alongside the
  classic one. Follow what the app uses. **Not verified** whether either is the default in the
  current package version: check `pub.dev/packages/shared_preferences` before choosing for a new app.

## Sync and offline queues

If the app sends local changes to a server, see `api-and-integrations.md` (offline queue). The
storage side:

- Every queued change has an ID created on the phone, so a retry can't create a duplicate.
- The queue lives in the database, not in memory, so it survives the app being killed.
- Show the last successful sync time somewhere the owner can see it.

## Proof for a storage change

| Claim           | Proof                                                                                    |
| --------------- | ---------------------------------------------------------------------------------------- |
| Migration works | The migration test from every shipped version passes, and the old-file test passes       |
| No data lost    | A test with real rows before and after, values compared field by field                   |
| Works offline   | A test against a fake that throws network errors, plus a phone check with networking off |
