/// The release build stamp, read by Signal's release guard.
///
/// The compiler folds the condition below, so a compiled app holds exactly one
/// of the two stamp strings. The guard (`signal_release_guard.gradle`) reads
/// the compiled Dart code and refuses a release that holds the sandbox stamp,
/// or neither stamp.
///
/// Build releases with `--dart-define=APP_ENV=production`. Any other value,
/// or none, compiles the sandbox stamp, so a release built by hand without the
/// define is refused instead of shipping sandbox behaviour.
///
/// Use [buildStamp] in live code (the About screen, or a crash-report key) so
/// the compiler keeps it. Branch real behaviour (payment mode, API base URL)
/// on [isProduction], never on a separate flag.
library;

/// The environment this build was compiled for.
const String appEnv = String.fromEnvironment(
  'APP_ENV',
  defaultValue: 'sandbox',
);

/// True only for a build made with `--dart-define=APP_ENV=production`.
const bool isProduction = appEnv == 'production';

/// Exactly one of these strings ends up in the compiled app.
const String buildStamp = isProduction
    ? 'SIGNAL_STAMP_PRODUCTION'
    : 'SIGNAL_STAMP_SANDBOX';
