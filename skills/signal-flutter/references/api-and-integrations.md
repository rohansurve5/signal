# APIs and integrations

Phones lose signal in lifts, trains and basements. Every network call is written for the case
where it hangs, fails halfway, or runs twice.

## One client per backend

All calls to a backend go through **one client class** (for example `ApiClient`), wrapped by
repositories. Screens never build URLs or parse JSON. The client owns:

| Concern  | Rule                                                                                                                                                                                 |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Base URL | Comes from the build stamp's environment (`isProduction` in `build_stamp.dart`), never a separate flag that can disagree with it. Log the base URL once at start-up in debug builds. |
| Timeouts | Every request has one: connect about 10 s, the whole request 15–30 s. A request with no timeout can hang the screen forever.                                                         |
| Headers  | Auth token, app version and build number, and the platform, added in one place.                                                                                                      |
| JSON     | Parsed into typed models in the client or repository. Nothing above the repository sees a `Map<String, dynamic>`.                                                                    |
| Logging  | Method, path, status and duration. Never bodies that hold personal data, and never tokens.                                                                                           |

Use whichever HTTP package the app already uses (`http` or `dio`). For a new app, `http` with a
small wrapper is enough until interceptors are really needed.

## Typed errors

Map every failure to a small set of error types **once**, in the client. Screens switch on the
type, never on status codes or exception text:

```dart
sealed class ApiError implements Exception {
  const ApiError();
}
class Offline extends ApiError { const Offline(); }            // no connection, DNS failure
class TimedOut extends ApiError { const TimedOut(); }          // timeout hit
class Unauthorised extends ApiError { const Unauthorised(); }  // 401: sign in again
class Rejected extends ApiError {                               // 4xx: the request is wrong
  const Rejected(this.code, this.message);
  final String code;      // a stable code from the server, for the UI to map to words
  final String message;   // for logs, never shown raw
}
class ServerFault extends ApiError { const ServerFault(this.status); final int status; } // 5xx
```

- `SocketException` and `ClientException` become `Offline`, and `TimeoutException` becomes
  `TimedOut`.
- The UI maps each type to friendly words plus an action: Offline and TimedOut → "Try again";
  Unauthorised → the sign-in screen; Rejected → the field-level message.
- Unknown errors go to crash reporting with the request path (no body) and show a generic message.

## Retries

| Retry                                                          | Don't retry                                        |
| -------------------------------------------------------------- | -------------------------------------------------- |
| `Offline`, `TimedOut`, 502/503/504, 429 (honour `Retry-After`) | Other 4xx: the same request will fail the same way |
| GET and other reads                                            | Writes, **unless** they carry an idempotency key   |

- Back off exponentially with jitter (for example 1 s, 2 s, 4 s, plus or minus 20%), with at most
  3 attempts for a request the user is waiting on.
- **Idempotency key**: every write that creates something (an order, a payment, a message) sends
  a key made on the phone (a UUID), and the server returns the same result for the same key. With
  it, a retry after a timeout can't create a second order.
- Never retry in a tight loop, and never retry forever.

## Offline queue (for apps that must work offline)

When a change must reach the server but the phone is offline:

1. Save the change locally **and** add it to a queue table in the same database transaction:
   ID, type, payload, idempotency key, attempt count, next attempt time, last error.
2. The UI shows the change straight away, marked as waiting to sync.
3. A worker sends queued items in order when the network is back, on app start, and on a
   schedule (`workmanager` or similar for background work on Android).
4. On success, remove the item and update the local record from the server's reply.
5. On `Rejected`, stop retrying that item, mark it as needing the user, and show it. Never drop
   it silently.
6. After many failures (for example 10), stop and show a visible "couldn't sync" state. Report
   it to crash reporting as a non-fatal error.
7. Record the last successful sync time, and show it in settings.

Tests: the queue survives a restart; a retry after a timeout doesn't duplicate (the fake server
checks the key); `Rejected` stops retries; order is kept.

## Third-party integrations (payments, messaging, maps, AI)

- Secret keys for these services **never** go in the app. The app calls your own server, and the
  server holds the key. Anything compiled into the app can be read by anyone who downloads it.
- Payment results are trusted only from the server (a webhook or a server-side verification),
  never from the app saying "it worked".
- Sandbox and production keys are separated by environment on the server, and the app's build
  stamp says which environment it talks to. The release guard refuses a sandbox build.
- Pin the SDK version, and read its changelog before upgrading: SDKs add data collection, which
  changes the Data safety answers (`play-store-release.md`).
- Wrap each SDK in a small class of your own, so tests use a fake and a later swap touches one file.

## Proof

| Claim                             | Proof                                                                                                 |
| --------------------------------- | ----------------------------------------------------------------------------------------------------- |
| Handles offline, timeouts, errors | Unit tests with a fake client that throws each error type, plus a widget test for each error state    |
| No duplicate writes               | A test that times out the first attempt, retries, and checks the fake server got one create           |
| Works against the real server     | A smoke run on the phone or emulator against the dev server, with the screenshot or log in the report |
