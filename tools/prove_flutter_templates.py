#!/usr/bin/env python3
"""Prove the signal-flutter templates on a throwaway Flutter app, including that every guard refuses.

  python3 tools/prove_flutter_templates.py <empty folder OUTSIDE this repo>

Needs Flutter, the Android SDK and a JDK (keytool). Creates the app, a throwaway upload key outside
the app, applies every template, then:
  1. ./verify passes on the clean app
  2. falsifies each guard (release.sh for the three main ones, a direct release build or a push for
     the rest) and checks it refuses FOR THE RIGHT REASON and leaves no bundle behind
  3. the clean release passes and archives the bundle, symbols and checksum
Prints one PASS/FAIL line per case. Exit 0 only if every case behaves as expected.
Takes 10-20 minutes (about ten release builds). Never touches this repo or any app repo.
"""
from __future__ import annotations

import os
import re
import secrets
import shutil
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(REPO, "skills", "signal-flutter", "templates")
AAB_REL = "build/app/outputs/bundle/release/app-release.aab"
TEST_AD = "ca-app-pub-3940256099942544/1033173712"  # Google's public demo interstitial unit

MAIN_DART = """import 'package:flutter/material.dart';

import 'build_stamp.dart';

void main() => runApp(const ThrowawayApp());

class ThrowawayApp extends StatelessWidget {
  const ThrowawayApp({super.key});

  @override
  Widget build(BuildContext context) {
    return const MaterialApp(
      home: Scaffold(body: Center(child: Text('Build: $buildStamp'))),
    );
  }
}
"""
TEST_DART = """import 'package:flutter_test/flutter_test.dart';
import 'package:throwaway_app/main.dart';

void main() {
  testWidgets('shows the build stamp', (tester) async {
    await tester.pumpWidget(const ThrowawayApp());
    expect(find.textContaining('Build: SIGNAL_STAMP_'), findsOneWidget);
  });
}
"""
SIGNING_HEADER = """import java.io.FileInputStream
import java.util.Properties

// The upload key lives outside the repo; android/key.properties (gitignored) points at it.
val keystoreProperties = Properties().apply {
    val file = rootProject.file("key.properties")
    if (file.exists()) FileInputStream(file).use { load(it) }
}

"""
SIGNING_BLOCK = """    signingConfigs {
        create("release") {
            keyAlias = keystoreProperties.getProperty("keyAlias")
            keyPassword = keystoreProperties.getProperty("keyPassword")
            storeFile = keystoreProperties.getProperty("storeFile")?.let { file(it) }
            storePassword = keystoreProperties.getProperty("storePassword")
        }
    }

    buildTypes {
        release {
            signingConfig = if (keystoreProperties.getProperty("storeFile") != null) {
                signingConfigs.getByName("release")
            } else {
                null
            }
        }
    }
"""

results = []


def sh(cmd, cwd, log=None, env=None):
    r = subprocess.run(cmd, cwd=cwd, shell=isinstance(cmd, str), capture_output=True, text=True,
                       env={**os.environ, **(env or {})})
    out = r.stdout + r.stderr
    if log:
        with open(log, "w", encoding="utf-8") as fh:
            fh.write(out)
    return r.returncode, out


def must(cmd, cwd):
    code, out = sh(cmd, cwd)
    if code != 0:
        print(out[-3000:])
        raise SystemExit(f"setup step failed: {cmd}")
    return out


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def guard_lines(out):
    keep = [l for l in out.splitlines()
            if re.search(r"Signal release guard|^\s+- |BUILD REFUSED|^\s+x |push blocked|verify: (PASSED|FAILED)", l)]
    return "\n".join("      " + l.strip() for l in keep[:12])


def case(name, expect_ok, cmd, cwd, pattern, log_dir):
    log = os.path.join(log_dir, re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") + ".log")
    code, out = sh(cmd, cwd, log)
    found = re.search(pattern, out, re.M) is not None
    no_bundle = not os.path.exists(os.path.join(cwd, AAB_REL))
    if expect_ok:
        ok = code == 0 and found
        detail = f"exit {code}"
    else:
        ok = code != 0 and found and no_bundle
        detail = f"exit {code}, reason {'matched' if found else 'NOT matched'}, " \
                 f"{'no bundle left' if no_bundle else 'BUNDLE LEFT BEHIND'}"
    results.append((ok, name))
    print(f"{'PASS' if ok else 'FAIL'}  {name} ({detail})\n{guard_lines(out)}\n      log: {log}")
    return ok


# Inside this throwaway repo only, plants are pushed with the app's hook switched off. That stands
# in for someone who got a bad commit onto the remote, so the release script's own refusal is
# tested too. The hook itself is proven by its own cases. Never do this in a real app.
NO_HOOK = ["git", "-c", "core.hooksPath=/dev/null", "push", "-q"]


def commit(app, message):
    must(["dart", "format", "lib"], app)  # a plant must fail the guard, not the format check
    must(["git", "add", "-A"], app)
    must(["git", "commit", "-qm", message], app)


def undo_last(app):
    must(["git", "revert", "--no-edit", "HEAD"], app)
    must(NO_HOOK, app)


def setup(work):
    app = os.path.join(work, "throwaway_app")
    keys = os.path.join(work, "keys")
    must(["flutter", "create", "--suppress-analytics", "--platforms=android", "--org", "dev.example",
          "--project-name", "throwaway_app", app], work)
    # Throwaway upload key, outside the app. The password is random and never printed.
    os.makedirs(keys, exist_ok=True)
    pw = secrets.token_urlsafe(18)
    must(["keytool", "-genkeypair", "-keystore", os.path.join(keys, "upload.jks"), "-storepass", pw,
          "-keypass", pw, "-alias", "upload", "-keyalg", "RSA", "-keysize", "2048", "-validity", "1000",
          "-dname", "CN=Throwaway"], work)
    write(os.path.join(app, "android", "key.properties"),
          f"storePassword={pw}\nkeyPassword={pw}\nkeyAlias=upload\nstoreFile={os.path.join(keys, 'upload.jks')}\n")
    # Gradle: real signing from key.properties, and the guard as the last line.
    gradle = os.path.join(app, "android", "app", "build.gradle.kts")
    text = read(gradle)
    text = SIGNING_HEADER + text
    text = re.sub(r"    buildTypes \{.*?\n    \}\n", SIGNING_BLOCK, text, flags=re.S)
    text += '\napply(from = "signal_release_guard.gradle")\n'
    write(gradle, text)
    # Templates
    shutil.copy(os.path.join(T, "signal_release_guard.gradle"), os.path.join(app, "android", "app"))
    shutil.copy(os.path.join(T, "analysis_options.yaml"), app)
    shutil.copy(os.path.join(T, "build_stamp.dart"), os.path.join(app, "lib"))
    for src, dst in (("verify", "verify"), ("release.sh", "tool/release.sh"), ("pre-push", ".githooks/pre-push")):
        os.makedirs(os.path.dirname(os.path.join(app, dst)) or app, exist_ok=True)
        shutil.copy(os.path.join(T, src), os.path.join(app, dst))
        os.chmod(os.path.join(app, dst), 0o755)
    write(os.path.join(app, "lib", "main.dart"), MAIN_DART)
    write(os.path.join(app, "test", "widget_test.dart"), TEST_DART)
    write(os.path.join(app, "docs", "release", "1.0.0+1.md"),
          "# 1.0.0 (build 1)\n\nWhat's new: the first release.\n\nRollback: halt the rollout, ship 1.0.1+2.\n")
    with open(os.path.join(app, ".gitignore"), "a", encoding="utf-8") as fh:
        fh.write("\n# Signal: secrets and release files never go in git\n/android/key.properties\n*.jks\n"
                 "*.keystore\n/release/\n/coverage/\n")
    # Git with a local bare remote, so "pushed" can be checked.
    remote = os.path.join(work, "remote.git")
    must(["dart", "format", "lib", "test"], app)
    must(["git", "init", "-q", "--bare", remote], work)
    must(["git", "init", "-q", "-b", "main"], app)
    must(["git", "config", "user.email", "proof@example.com"], app)
    must(["git", "config", "user.name", "Signal proof"], app)
    must(["git", "config", "core.hooksPath", ".githooks"], app)
    must(["git", "remote", "add", "origin", remote], app)
    must(["git", "add", "-A"], app)
    must(["git", "commit", "-qm", "Throwaway app with the Signal templates"], app)
    must(["git", "-c", "core.hooksPath=/dev/null", "push", "-q", "-u", "origin", "main"], app)  # setup only
    return app, keys


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    work = os.path.abspath(argv[1])
    if work == REPO or work.startswith(REPO + os.sep):
        raise SystemExit("The work folder must be outside this repo.")
    if os.path.exists(work) and os.listdir(work):
        raise SystemExit("The work folder must be empty.")
    os.makedirs(work, exist_ok=True)
    logs = os.path.join(work, "logs")
    os.makedirs(logs)
    app, keys = setup(work)
    print(f"App: {app}\n")
    release = ["bash", "tool/release.sh"]
    build = ["flutter", "build", "appbundle", "--release", "--dart-define=APP_ENV=production"]
    main_dart = os.path.join(app, "lib", "main.dart")
    gradle = os.path.join(app, "android", "app", "build.gradle.kts")

    case("verify passes on the clean app", True, ["./verify"], app, r"^verify: PASSED", logs)

    # The three main refusals, through the release script.
    write(main_dart, read(main_dart).replace("'Build: $buildStamp'", f"'Build: $buildStamp {TEST_AD}'"))
    commit(app, "Plant a test ad unit")
    case("pre-push blocks a push carrying a test ad ID", False, ["git", "push"], app,
         r"test ad ID is in the release build[\s\S]*push blocked", logs)
    must(NO_HOOK, app)
    case("release.sh refuses a test ad ID", False, release, app, r"test ad ID is in the release build", logs)
    undo_last(app)

    kp = os.path.join(app, "android", "key.properties")
    away = os.path.join(keys, "key.properties.away")  # outside the app, so the tree stays clean
    os.rename(kp, away)
    case("release.sh refuses missing signing", False, release, app, r"release has no signing config", logs)
    os.rename(away, kp)

    stamp = os.path.join(app, "lib", "build_stamp.dart")
    write(stamp, read(stamp).replace("appEnv == 'production'", "false"))
    commit(app, "Set the sandbox stamp")
    must(NO_HOOK, app)
    case("release.sh refuses the sandbox stamp", False, release, app, r"build stamp is SANDBOX", logs)
    undo_last(app)

    # The other guard checks, through a direct release build.
    case("bare 'flutter build appbundle' (no APP_ENV) is refused", False,
         ["flutter", "build", "appbundle", "--release"], app, r"build stamp is SANDBOX", logs)

    write(main_dart, read(main_dart).replace("'Build: $buildStamp'", "'Build: $buildStamp SIGNAL_DEBUG_MENU'"))
    case("debug marker in the build is refused", False, build, app, r"SIGNAL_DEBUG_ marker", logs)
    sh(["git", "checkout", "--", "lib/main.dart"], app)

    write(main_dart, read(main_dart).replace("Text('Build: $buildStamp')", "Text('Build')"))
    case("build with no stamp is refused", False, build, app, r"no build stamp found", logs)
    sh(["git", "checkout", "--", "lib/main.dart"], app)

    original = read(gradle)
    write(gradle, original.replace('signingConfigs.getByName("release")\n', 'signingConfigs.getByName("debug")\n', 1))
    case("debug-key signing is refused", False, build, app, r"signed with the debug key", logs)

    write(gradle, original.replace("        release {\n", "        release {\n            isDebuggable = true\n", 1))
    case("debuggable release is refused", False, build, app, r"release build type is debuggable", logs)

    write(gradle, original.replace("        release {\n", "        release {\n            isMinifyEnabled = false\n"
                                   "            isShrinkResources = false\n", 1))
    case("R8 switched off is refused", False, build, app, r"R8 is off for release", logs)
    write(gradle, original)

    inside = os.path.join(app, "android", "upload.jks")
    shutil.copy(os.path.join(keys, "upload.jks"), inside)
    kp_text = read(kp)
    write(kp, re.sub(r"storeFile=.*", "storeFile=" + inside, kp_text))
    case("keystore inside the repo is refused", False, build, app, r"keystore is inside the repository", logs)
    write(kp, kp_text)
    os.remove(inside)

    write(os.path.join(app, ".env"), "PLACEHOLDER=1\n")
    must(["git", "add", "-f", ".env"], app)
    must(["git", "commit", "-qm", "Track a secret file by mistake"], app)
    case("pre-push blocks a tracked secret file", False, ["git", "push"], app, r"push blocked", logs)
    must(["git", "reset", "-q", "--soft", "HEAD~1"], app)  # never pushed, so this rewrites nothing shared
    must(["git", "rm", "-q", "--cached", ".env"], app)
    os.remove(os.path.join(app, ".env"))

    # Clean pass at the end.
    case("release.sh builds and archives the clean app", True, release, app, r"^RELEASE BUILT: 1\.0\.0\+1", logs)
    archive = os.path.join(app, "release", "1.0.0+1")
    if os.path.isdir(archive):
        print("      archive: " + ", ".join(sorted(os.listdir(archive))))
        print("      " + read(os.path.join(archive, "SHA256SUMS")).replace("\n", "\n      "))

    passed = sum(ok for ok, _ in results)
    print(f"\nTemplate proof: {passed}/{len(results)} cases behaved as expected")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
