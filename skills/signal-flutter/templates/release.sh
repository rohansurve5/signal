#!/usr/bin/env bash
# Signal release script for a Flutter app (Android). The ONLY way to build an upload.
#
# It produces an uploadable AAB with its symbols archived, or produces nothing and says why.
# There are no flags to skip a check. On any failure after the build starts, the AAB is deleted,
# so there is never an unchecked bundle lying in build/ to upload later.
#
#   tool/release.sh
#
# Stages
#   1. Pre-flight (all checks run, one run lists everything wrong):
#      clean tree, release branch, pushed, version x.y.z+N, release notes for this version in
#      docs/release/, build number higher than every earlier release note, release guard applied,
#      build stamp present, nothing tracked that is secret, release/ folder gitignored.
#   2. ./verify (format, analyze, tests, release build with the Gradle guard).
#   3. The real bundle: obfuscated, Dart symbols split off, APP_ENV=production. The Gradle guard
#      refuses test ad IDs, debug markers, a sandbox stamp, missing signing and missing R8.
#   4. Archive into release/<version>/ (gitignored): the AAB, Dart symbols, R8 mapping, SHA-256.
#   5. Crash symbols upload when the app uses Firebase Crashlytics.
#
# What it cannot prove: that the app installs and works when Google Play delivers it. That is
# the closed-test install on a real phone (see play-store-release.md).

set -euo pipefail

readonly RELEASE_BRANCH="main"
readonly ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

readonly AAB="build/app/outputs/bundle/release/app-release.aab"
readonly SYMBOLS="build/app/outputs/symbols"
readonly MAPPING="build/app/outputs/mapping/release/mapping.txt"
FAILURES=()
fail() { FAILURES+=("$1"); printf '  x %s\n' "$1"; }
pass() { printf '  ok %s\n' "$1"; }
refuse() {
  printf '\n== BUILD REFUSED (%s)\n' "$1"
  for f in "${FAILURES[@]}"; do printf '  - %s\n' "$f"; done
  printf 'No artifact was produced.\n'
  exit 1
}

for tool in git flutter shasum unzip; do
  command -v "$tool" >/dev/null 2>&1 || { echo "Missing tool: $tool"; exit 2; }
done

echo "== 1/5 Pre-flight"
if [[ -n "$(git status --porcelain)" ]]; then
  fail "working tree is not clean. A release must be built from a commit."
else
  pass "working tree is clean"
fi

BRANCH="$(git symbolic-ref --short -q HEAD || echo 'a detached HEAD')"
if [[ "$BRANCH" != "$RELEASE_BRANCH" ]]; then
  fail "on branch '$BRANCH'. Releases are cut from $RELEASE_BRANCH."
else
  pass "on $RELEASE_BRANCH"
fi

if ! git rev-parse --abbrev-ref '@{u}' >/dev/null 2>&1; then
  fail "the branch has no upstream. Push it first, so the shipped commit can be found again."
else
  git fetch --quiet 2>/dev/null || true
  read -r AHEAD BEHIND <<<"$(git rev-list --left-right --count 'HEAD...@{u}')"
  if [[ "$AHEAD" != "0" || "$BEHIND" != "0" ]]; then
    fail "HEAD and its upstream differ ($AHEAD ahead, $BEHIND behind). Push or pull first."
  else
    pass "commit $(git rev-parse --short HEAD) is pushed"
  fi
fi

VERSION="$(sed -n 's/^version:[[:space:]]*//p' pubspec.yaml | tr -d '[:space:]')"
if [[ ! "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+\+[0-9]+$ ]]; then
  fail "pubspec.yaml version '$VERSION' is not x.y.z+N. versionCode comes from N."
  BUILD=0
else
  BUILD="${VERSION##*+}"
  pass "version $VERSION (versionCode $BUILD)"
fi

NOTES="docs/release/$VERSION.md"
if [[ ! -f "$NOTES" ]]; then
  fail "no release notes at $NOTES. Write them in users' words before building."
else
  pass "release notes: $NOTES"
fi

HIGHEST=0
for f in docs/release/*+*.md; do
  [[ -e "$f" ]] || continue
  n="$(basename "$f" .md)"; n="${n##*+}"
  [[ "$n" =~ ^[0-9]+$ ]] || continue
  [[ "$(basename "$f" .md)" == "$VERSION" ]] && continue
  (( n > HIGHEST )) && HIGHEST="$n"
done
if (( BUILD <= HIGHEST )); then
  fail "build number $BUILD is not higher than an earlier release ($HIGHEST). Raise the +N in pubspec.yaml."
else
  pass "build number $BUILD is higher than every earlier release ($HIGHEST)"
fi

GRADLE_FILE="$(ls android/app/build.gradle.kts android/app/build.gradle 2>/dev/null | head -1 || true)"
if [[ -z "$GRADLE_FILE" ]] || ! grep -q 'signal_release_guard.gradle' "$GRADLE_FILE" \
   || [[ ! -f android/app/signal_release_guard.gradle ]]; then
  fail "the Signal release guard is not applied in android/app (see android-build-and-signing.md)."
else
  pass "release guard applied in $GRADLE_FILE"
fi

if ! grep -rqs 'SIGNAL_STAMP_PRODUCTION' lib/; then
  fail "no build stamp in lib/ (copy build_stamp.dart and use buildStamp in live code)."
else
  pass "build stamp present in lib/"
fi

SECRETS="$(git ls-files | grep -E '(^|/)(key\.properties|[^/]*\.(jks|keystore|p12|pem)|\.env(\.[^/]*)?|[^/]*service[-_]?account[^/]*\.json)$' | grep -vE '\.example$' || true)"
if [[ -n "$SECRETS" ]]; then
  fail "secret files are tracked by git: $(echo "$SECRETS" | tr '\n' ' ')"
else
  pass "no secret files tracked"
fi

OUT="release/$VERSION"
if ! git check-ignore -q "$OUT/app.aab"; then
  fail "release/ is not gitignored. Bundles and symbols must never be committed."
elif [[ -e "$OUT/app-release.aab" ]]; then
  fail "$OUT/app-release.aab already exists. Never rebuild a version: raise +N instead."
else
  pass "archive folder $OUT is free and gitignored"
fi

(( ${#FAILURES[@]} == 0 )) || refuse "pre-flight"

cleanup() { rm -f "$AAB"; }
trap 'cleanup' ERR

echo "== 2/5 ./verify"
if ! ./verify; then
  FAILURES+=("./verify failed (output above)")
  cleanup
  refuse "verify"
fi

echo "== 3/5 Release bundle (obfuscated, symbols split, production)"
rm -rf "$SYMBOLS"
if ! flutter build appbundle --release --obfuscate --split-debug-info="$SYMBOLS" \
     --dart-define=APP_ENV=production; then
  FAILURES+=("the release build failed or the Gradle guard refused it (output above)")
  cleanup
  refuse "build"
fi
[[ -f "$AAB" ]] || { FAILURES+=("no AAB at $AAB"); refuse "build"; }
[[ -f "$MAPPING" ]] || { FAILURES+=("no R8 mapping at $MAPPING"); cleanup; refuse "build"; }
[[ -n "$(ls "$SYMBOLS" 2>/dev/null)" ]] || { FAILURES+=("no Dart symbols in $SYMBOLS"); cleanup; refuse "build"; }

echo "== 4/5 Archive"
mkdir -p "$OUT"
cp "$AAB" "$OUT/app-release.aab"
cp -R "$SYMBOLS" "$OUT/dart-symbols"
cp "$MAPPING" "$OUT/mapping.txt"
(cd "$OUT" && shasum -a 256 app-release.aab mapping.txt > SHA256SUMS)
git rev-parse HEAD > "$OUT/COMMIT"
cat "$OUT/SHA256SUMS"
echo "Archived in $OUT (gitignored). Back this folder up: the symbols are the only way to read crash traces."

echo "== 5/5 Crash symbols"
if grep -qE '^[[:space:]]+firebase_crashlytics:' pubspec.yaml; then
  APP_ID="$(python3 -c 'import json,sys; c=json.load(open("android/app/google-services.json"))["client"]; print(c[0]["client_info"]["mobilesdk_app_id"])' 2>/dev/null || true)"
  if [[ -n "$APP_ID" ]] && command -v firebase >/dev/null 2>&1 \
     && firebase crashlytics:symbols:upload --app="$APP_ID" "$OUT/dart-symbols"; then
    echo "  ok Dart symbols uploaded to Crashlytics"
  else
    echo "  NOT DONE: symbols upload. Run: firebase crashlytics:symbols:upload --app=<Firebase app id> $OUT/dart-symbols"
  fi
else
  echo "  n/a: the app does not use firebase_crashlytics"
fi

echo
echo "RELEASE BUILT: $VERSION"
echo "Not proven by this script: install and run from Google Play. Next: upload $OUT/app-release.aab"
echo "to the closed (or internal) testing track, then install it from Play on a real phone."
