# Architecture and state

**Rule #1: follow the app you are in.** Copy its folder layout, state management, navigation and
naming, even when Signal's defaults differ. The defaults below are for **new apps only**. Never
migrate an app to another pattern unless the owner asks. A migration is its own build step with a
scope card.

## Step 1: read what the app already does

Detection (`details` in the JSON) lists `state_management`, `navigation` and `storage`. Confirm
it by looking, because a package can be in `pubspec.yaml` without being used:

| Check                             | Command or place                                                                                |
| --------------------------------- | ----------------------------------------------------------------------------------------------- |
| State package actually used       | `grep -rlE "ConsumerWidget\|Notifier\|BlocBuilder\|ChangeNotifier\|context.watch" lib \| head`  |
| Folder layout                     | `ls lib lib/*` : by feature (`features/<name>/...`), by layer (`screens/`, `services/`) or flat |
| Navigation                        | `GoRouter(`, `MaterialApp.router`, or `Navigator.push` with callbacks                           |
| How one existing feature is built | Read one complete feature end to end before adding a new one                                    |

Then write new code **the way that one feature is written**: same layers, same file names, same
way of reading and changing state.

## Step 2: what each state approach means for new code

| Detected                         | New code uses                                                                                                                                                | Never in new code                                                                                         |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------- |
| Riverpod 3                       | `Notifier` / `AsyncNotifier` with `NotifierProvider` / `AsyncNotifierProvider`; `Provider` for derived values; `ref.watch` in build, `ref.read` in callbacks | `StateProvider`, `StateNotifierProvider`, `ChangeNotifierProvider` (moved to `legacy.dart` in Riverpod 3) |
| Riverpod 2                       | The same `Notifier` style (it exists in 2.x too), so a later upgrade costs less                                                                              | The same legacy providers                                                                                 |
| Bloc                             | `Cubit` for simple state and `Bloc` for event-driven flows, written the way the app already does it; one state class per screen or flow                      | Mixing in another state package for "just this screen"                                                    |
| Provider                         | `ChangeNotifier` + `context.watch` / `context.read` as the app does                                                                                          | Adding Riverpod or Bloc alongside it                                                                      |
| None (StatefulWidget + services) | `StatefulWidget` and the app's existing service classes; keep logic out of widgets                                                                           | Introducing a state package without the owner's yes                                                       |

Riverpod 3 facts are from the official migration guide (riverpod.dev/docs/3.0_migration): the
three legacy providers still work, but only through `package:flutter_riverpod/legacy.dart`, and
the guide steers new code to `Notifier`.

**Existing legacy code stays as it is** unless the task is about it. Don't rewrite a
`StateProvider` you merely pass by. List it under "Next step proposed".

## Rules that hold for every approach

1. **Logic out of widgets.** Calculations, money, validation and parsing live in plain Dart classes
   or functions that have no Flutter import, so they can be unit-tested without a device.
2. **One owner per piece of state.** Each value has one place that changes it. Screens ask that place;
   they don't keep their own copy.
3. **Money is an integer** in the smallest unit (paise, cents), and rates are basis points. Rounding
   happens in one function that has table tests. Never use `double` for money.
4. **Data access goes through one class per source** (a repository). Screens never call the database,
   HTTP client or Firestore directly. In tests the repository is replaced with a fake.
5. **No global singletons for new code** when the app has a state package. Use what it provides
   for dependency injection (a Riverpod provider, a `RepositoryProvider`).
6. **Async results show all three states**: loading, data and error (see `ui-and-responsive.md`).
7. **Don't mix paradigms in one feature.** A feature written with Bloc doesn't get a Riverpod provider.

## Defaults for a NEW app (only when there is no app yet)

Record each choice in `DECISIONS.md` on the first build step.

| Area       | Default                                                                                                          | Why                                                                  |
| ---------- | ---------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| Folders    | Feature-first: `lib/features/<feature>/{data,domain,application,presentation}`, plus `lib/core/` for shared code | One feature can be read, tested and deleted as one folder            |
| State      | Riverpod 3 **without code generation** (`flutter_riverpod`, hand-written `Notifier`s)                            | No build_runner step in the daily loop; current API only             |
| Navigation | `go_router`, with routes in one file and typed path parameters                                                   | Declarative routes, deep links and Android back handled in one place |
| Models     | Plain immutable classes with `copyWith` and `==`; add a code generator only when there are many models           | Fewer generated files to keep in sync                                |
| Lints      | `analysis_options.yaml` from this skill's templates                                                              | Strict from the first commit is cheaper than strict later            |

A typical new feature:

```
lib/features/reminders/
  domain/reminder.dart              plain model + rules, no Flutter import
  data/reminder_repository.dart     the only place that touches storage or the network
  application/reminders_notifier.dart   state and actions (Notifier)
  presentation/reminders_screen.dart    widgets only: read state, call actions
test/features/reminders/...         the same shape
```

## When the owner asks for a migration

- It is a **build step** with a scope card. Never fold it into feature work.
- Move one feature at a time. The app runs and `./verify` passes after each one.
- The old and new patterns may live side by side during the move. Write down in `DECISIONS.md`
  which one is the target, so new code stops using the old one.
- For a Riverpod 2 → 3 upgrade, check the official migration guide on the day and run its
  automated fixes first. Then fix by hand whatever is left.
