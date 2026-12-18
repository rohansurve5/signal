#!/usr/bin/env python3
"""Detect what kind of project a folder is, so Signal picks the right track.

Reads manifests only (pubspec.yaml, package.json, pyproject.toml, requirements.txt,
Gradle files, wrangler.toml, vercel.json), plus .html files to spot Claude apps. Never runs project code.
Python standard library only.

Usage:  python3 detect_project.py [PROJECT_ROOT]      (default: current folder)
Output: JSON on stdout. Exit 0 always when the folder exists; exit 2 if it does not.

type is one of:
  flutter         Flutter app or Flutter workspace (its own android/ and ios/ folders do not count separately)
  web             JS/TS or Python web project (frontend, backend or both)
  android-native  Android app built with Gradle (Kotlin or Java), no Flutter
  claude-app      an HTML page that runs inside Claude: it calls claude.use("<capability>"), with or
                  without a capabilities.json declaration next to it (artifact or desktop install)
  mixed           separate folders of different kinds, e.g. a Flutter app plus a Node server
  empty           nothing but hidden files
  unclear         files but no known manifest, a manifest that cannot be read, a project with no
                  recognised framework, or one folder claiming two kinds at once (conflict)
When type is unclear or mixed, "ask_owner" is true and "questions" says what to ask.
"""
from __future__ import annotations

import json
import os
import re
import sys

MAX_DEPTH = 3
SKIP_DIRS = {
    "node_modules", "build", "dist", "out", "coverage", "Pods", "DerivedData", "venv", "env",
    "__pycache__", "fixtures", "__fixtures__", "testdata", "example", "examples",
}
# A Claude app reaches Claude's features only through claude.use("<name>").
CLAUDE_USE = re.compile(r"claude\s*\.\s*use\s*\(\s*[\"'`]([a-z-]+)[\"'`]\s*\)")
HTML_MAX_BYTES = 5_000_000
# Folders a Flutter project owns: never a separate component.
FLUTTER_PLATFORM_DIRS = {"android", "ios", "web", "macos", "linux", "windows"}

FLUTTER_PACKAGES = {
    "state_management": [("flutter_riverpod", "riverpod"), ("hooks_riverpod", "riverpod"),
                         ("riverpod", "riverpod"), ("flutter_bloc", "bloc"), ("bloc", "bloc"),
                         ("provider", "provider"), ("get", "getx"), ("mobx", "mobx"),
                         ("signals", "signals")],
    "navigation": [("go_router", "go_router"), ("auto_route", "auto_route"), ("beamer", "beamer")],
    "storage": [("drift", "drift"), ("sqflite", "sqflite"), ("hive", "hive"), ("isar", "isar"),
                ("objectbox", "objectbox"), ("shared_preferences", "shared_preferences"),
                ("flutter_secure_storage", "flutter_secure_storage")],
    "backend": [("cloud_firestore", "firestore"), ("firebase_auth", "firebase_auth"),
                ("firebase_core", "firebase"), ("supabase_flutter", "supabase"),
                ("dio", "dio"), ("http", "http")],
    "monitoring": [("firebase_crashlytics", "crashlytics"), ("sentry_flutter", "sentry"),
                   ("posthog_flutter", "posthog"), ("firebase_analytics", "firebase_analytics")],
    "monetisation": [("google_mobile_ads", "admob"), ("in_app_purchase", "in_app_purchase"),
                     ("purchases_flutter", "revenuecat")],
    "testing": [("integration_test", "integration_test"), ("mocktail", "mocktail"),
                ("mockito", "mockito"), ("golden_toolkit", "golden_toolkit")],
}
NODE_FRAMEWORKS = [("next", "nextjs"), ("@remix-run/react", "remix"), ("nuxt", "nuxt"),
                   ("@sveltejs/kit", "sveltekit"), ("astro", "astro"), ("hono", "hono"),
                   ("express", "express"), ("fastify", "fastify"), ("@nestjs/core", "nestjs"),
                   ("koa", "koa"), ("react", "react"), ("vue", "vue"), ("svelte", "svelte")]
NODE_EXTRAS = {
    "database": [("drizzle-orm", "drizzle"), ("prisma", "prisma"), ("@prisma/client", "prisma"),
                 ("@neondatabase/serverless", "neon"), ("pg", "postgres"), ("postgres", "postgres"),
                 ("mongoose", "mongodb"), ("firebase-admin", "firebase-admin"), ("firebase", "firebase"),
                 ("@supabase/supabase-js", "supabase")],
    "auth": [("next-auth", "authjs"), ("@auth/core", "authjs"), ("@clerk/nextjs", "clerk"),
             ("better-auth", "better-auth"), ("@workos-inc/node", "workos")],
    "validation": [("zod", "zod"), ("valibot", "valibot"), ("yup", "yup")],
    "testing": [("jest", "jest"), ("vitest", "vitest"), ("@playwright/test", "playwright"),
                ("cypress", "cypress")],
    "monitoring": [("@sentry/nextjs", "sentry"), ("@sentry/node", "sentry"), ("@sentry/react", "sentry")],
}
PY_FRAMEWORKS = [("fastapi", "fastapi"), ("django", "django"), ("flask", "flask"),
                 ("starlette", "starlette"), ("litestar", "litestar")]
PY_EXTRAS = {
    "database": [("psycopg", "postgres"), ("psycopg2", "postgres"), ("sqlalchemy", "sqlalchemy"),
                 ("asyncpg", "postgres"), ("sqlmodel", "sqlmodel")],
    "validation": [("pydantic", "pydantic")],
    "testing": [("pytest", "pytest")],
    "monitoring": [("sentry-sdk", "sentry")],
}


# ---------- small readers (no third-party YAML/TOML parser needed) ----------

def read(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def pubspec_info(text):
    """Return (deps, dev_deps, is_flutter, flags) from pubspec.yaml text."""
    deps, dev, section, flags = {}, {}, None, {}
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        if indent == 0:
            key = line.split(":", 1)[0].strip()
            section = key
            if key == "workspace":
                flags["workspace"] = True
            if key == "name":
                flags["name"] = line.split(":", 1)[1].strip()
            if key == "version":
                flags["version"] = line.split(":", 1)[1].strip()
            continue
        if section in ("dependencies", "dev_dependencies") and indent == 2 and ":" in line:
            name, _, value = line.strip().partition(":")
            (deps if section == "dependencies" else dev)[name.strip()] = value.strip()
        if section == "environment" and indent == 2 and line.strip().startswith("sdk:"):
            flags["dart_sdk"] = line.split(":", 1)[1].strip().strip("'\"")
        if section == "flutter" and indent == 2 and line.strip().startswith("generate:"):
            flags["l10n_generate"] = "true" in line
        if "sdk: flutter" in line and section in ("dependencies", "dev_dependencies"):
            flags["flutter_sdk"] = True
    is_flutter = "flutter" in deps or flags.get("flutter_sdk", False)
    return deps, dev, is_flutter, flags


def toml_deps(text):
    """Very small pyproject reader: dependency names from [project] dependencies and any
    [*.dependencies] / [*dev*] tables. Good enough for detection, not a TOML parser."""
    names = set()
    for m in re.finditer(r"dependencies\s*=\s*\[(.*?)\]", text, re.S):
        names.update(re.findall(r"[\"']\s*([A-Za-z0-9_.\-\[\]]+)", m.group(1)))
    table = None
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("["):
            table = s.strip("[]").strip()
            continue
        if table and "depend" in table and not s.startswith("#"):
            if "=" in s:
                names.add(s.split("=", 1)[0].strip().strip("\"'"))
            names.update(re.findall(r"[\"']\s*([A-Za-z0-9_.\-]+)", s.split("=", 1)[-1]))
    return {re.split(r"[\[<>=~!; ]", n)[0].lower() for n in names if n}


def requirements_deps(text):
    out = set()
    for line in text.splitlines():
        s = line.split("#", 1)[0].strip()
        if s and not s.startswith("-"):
            out.add(re.split(r"[\[<>=~!; ]", s)[0].lower())
    return out


def pick(found_names, table):
    return sorted({label for pkg, label in table if pkg in found_names})


# ---------- component detectors ----------

def detect_flutter(folder, rel):
    text = read(os.path.join(folder, "pubspec.yaml"))
    deps, dev, is_flutter, flags = pubspec_info(text)
    if not is_flutter:
        return {"kind": "dart-package", "path": rel, "details": {"name": flags.get("name")}}
    names = set(deps) | set(dev)
    details = {"name": flags.get("name"), "version": flags.get("version"), "dart_sdk": flags.get("dart_sdk")}
    for key, table in FLUTTER_PACKAGES.items():
        details[key] = pick(names, table) or ["none detected"]
    details["localisation"] = bool(flags.get("l10n_generate") or "flutter_localizations" in names)
    details["workspace"] = bool(flags.get("workspace") or os.path.exists(os.path.join(folder, "melos.yaml")))
    details["platforms"] = sorted(d for d in FLUTTER_PLATFORM_DIRS if os.path.isdir(os.path.join(folder, d)))
    details["lint_config"] = os.path.exists(os.path.join(folder, "analysis_options.yaml"))
    return {"kind": "flutter", "path": rel, "details": details}


def detect_node(folder, rel):
    try:
        pkg = json.loads(read(os.path.join(folder, "package.json")))
    except ValueError as exc:
        return {"kind": "invalid", "path": rel, "details": {"file": "package.json", "error": str(exc)[:80]}}
    names = set(pkg.get("dependencies", {})) | set(pkg.get("devDependencies", {}))
    frameworks = pick(names, NODE_FRAMEWORKS)
    versions = {label: (pkg.get("dependencies", {}).get(p) or pkg.get("devDependencies", {}).get(p))
                for p, label in NODE_FRAMEWORKS if p in names}
    details = {"name": pkg.get("name"), "language": "typescript" if (
        "typescript" in names or os.path.exists(os.path.join(folder, "tsconfig.json"))) else "javascript",
        "frameworks": frameworks, "framework_versions": versions}
    for key, table in NODE_EXTRAS.items():
        details[key] = pick(names, table)
    details["package_manager"] = next((pm for f, pm in [("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn"),
                                       ("bun.lockb", "bun"), ("bun.lock", "bun"), ("package-lock.json", "npm")]
                                       if os.path.exists(os.path.join(folder, f))), "unknown")
    details["deploy"] = deploy_targets(folder)
    details["runtime"] = "nodejs"
    kind = "web" if (frameworks or "cloudflare-workers" in details["deploy"]) else "node-other"
    return {"kind": kind, "path": rel, "details": details}


def detect_python(folder, rel, files):
    names = set()
    if "pyproject.toml" in files:
        names |= toml_deps(read(os.path.join(folder, "pyproject.toml")))
    if "requirements.txt" in files:
        names |= requirements_deps(read(os.path.join(folder, "requirements.txt")))
    if "Pipfile" in files:
        names |= toml_deps(read(os.path.join(folder, "Pipfile")))
    frameworks = pick(names, PY_FRAMEWORKS)
    details = {"language": "python", "frameworks": frameworks,
               "package_manager": "uv" if "uv.lock" in files else ("poetry" if "poetry.lock" in files else "pip"),
               "deploy": deploy_targets(folder)}
    for key, table in PY_EXTRAS.items():
        details[key] = pick(names, table)
    details["runtime"] = "python"
    return {"kind": "web" if frameworks else "python-other", "path": rel, "details": details}


def detect_android(folder, rel, files):
    texts = []
    for base in ("build.gradle.kts", "build.gradle", "settings.gradle.kts", "settings.gradle"):
        if base in files:
            texts.append(read(os.path.join(folder, base)))
    for sub in ("app",):
        for base in ("build.gradle.kts", "build.gradle"):
            p = os.path.join(folder, sub, base)
            if os.path.exists(p):
                texts.append(read(p))
    catalog = os.path.join(folder, "gradle", "libs.versions.toml")
    if os.path.exists(catalog):
        texts.append(read(catalog))
    blob = "\n".join(texts)
    is_app = bool(re.search(r"com\.android\.application|android[.-]application", blob))
    if not is_app:
        return None
    details = {
        "language": "kotlin" if re.search(r"kotlin", blob, re.I) else "java",
        "ui": "compose" if re.search(r"compose\s*=\s*true|kotlin[.-]plugin[.-]compose|compose-bom|androidx\.compose", blob)
              else "views or unknown",
        "version_catalog": os.path.exists(catalog),
        "gradle_dsl": "kotlin" if any(f.endswith(".kts") for f in files) else "groovy",
    }
    for key in ("minSdk", "targetSdk", "compileSdk"):
        m = re.search(key + r"\s*=?\s*(\d+)", blob)
        details[key] = int(m.group(1)) if m else None
    return {"kind": "android-native", "path": rel, "details": details}


def detect_claude_app(folder, rel, files):
    """One component per folder whose .html pages call claude.use(...). None if no page does."""
    pages, caps, desktop_manifest = [], set(), False
    for name in sorted(f for f in files if f.lower().endswith((".html", ".htm"))):
        path = os.path.join(folder, name)
        if os.path.getsize(path) > HTML_MAX_BYTES:
            continue
        text = re.sub(r"<!--.*?-->", " ", read(path), flags=re.S)
        found = set(CLAUDE_USE.findall(text))
        if found:
            pages.append(name)
            caps |= found
            desktop_manifest |= "claude-artifacts-manifest" in text
    if not pages:
        return None
    details = {"pages": pages, "capabilities": sorted(caps),
               "declaration": "capabilities.json" if "capabilities.json" in files else None,
               "desktop": "desktop" in caps or desktop_manifest}
    return {"kind": "claude-app", "path": rel, "details": details}


def deploy_targets(folder):
    out = []
    if any(os.path.exists(os.path.join(folder, f)) for f in ("wrangler.toml", "wrangler.json", "wrangler.jsonc")):
        out.append("cloudflare-workers")
    if os.path.exists(os.path.join(folder, "vercel.json")) or os.path.isdir(os.path.join(folder, ".vercel")):
        out.append("vercel")
    if os.path.exists(os.path.join(folder, "firebase.json")):
        out.append("firebase")
    if os.path.exists(os.path.join(folder, "Dockerfile")):
        out.append("docker")
    return out


# ---------- walk + decide ----------

def scan(root):
    components, has_visible_files = [], False
    flutter_roots = []
    for base, dirs, files in os.walk(root):
        rel = os.path.relpath(base, root)
        depth = 0 if rel == "." else rel.count(os.sep) + 1
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in SKIP_DIRS)
        visible = [f for f in files if not f.startswith(".")]
        if visible:
            has_visible_files = True
        if any(rel == fr or rel.startswith(fr + os.sep) for fr in flutter_roots if fr != "."):
            continue  # inside a Flutter project's platform folders: owned by that project
        if depth > MAX_DEPTH:
            dirs[:] = []
            continue
        found = []
        fs = set(visible)
        if "pubspec.yaml" in fs:
            comp = detect_flutter(base, rel)
            found.append(comp)
            if comp["kind"] == "flutter":
                flutter_roots.append(rel)
                dirs[:] = [d for d in dirs if d not in FLUTTER_PLATFORM_DIRS]
        if "package.json" in fs:
            found.append(detect_node(base, rel))
        if fs & {"pyproject.toml", "requirements.txt", "Pipfile"}:
            found.append(detect_python(base, rel, fs))
        if fs & {"build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts"}:
            comp = detect_android(base, rel, fs)
            if comp:
                found.append(comp)
                dirs[:] = [d for d in dirs if d != "app"]  # the app module belongs to this project
        if any(f.lower().endswith((".html", ".htm")) for f in fs):
            comp = detect_claude_app(base, rel, fs)
            if comp:
                found.append(comp)
        components.extend(found)
    return components, has_visible_files


TRACK_KINDS = {"flutter", "web", "android-native", "claude-app"}


def decide(root):
    components, has_files = scan(root)
    result = {"path": os.path.abspath(root), "type": None, "reason": "", "components": components,
              "ask_owner": False, "questions": []}
    invalid = [c for c in components if c["kind"] == "invalid"]
    tracks = [c for c in components if c["kind"] in TRACK_KINDS]
    others = [c for c in components if c["kind"] in ("node-other", "python-other", "dart-package")]

    # The same folder claiming two different tracks is a conflict, not a monorepo.
    by_path = {}
    for c in tracks:
        by_path.setdefault(c["path"], set()).add(c["kind"])
    conflicts = {p: sorted(k) for p, k in by_path.items() if len(k) > 1}

    if invalid:
        result.update(type="unclear", reason="a manifest could not be read: " +
                      ", ".join(f'{c["path"]}/{c["details"]["file"]}' for c in invalid))
        result["questions"].append("A manifest file is broken. Should I fix it, or is this folder not a project?")
    elif conflicts:
        where = "; ".join(f"'{p}' looks like {' and '.join(k)}" for p, k in conflicts.items())
        result.update(type="unclear", reason="conflicting signals in one folder: " + where)
        result["questions"].append(f"Conflicting signals ({where}). Which one is the real project here?")
    elif not components:
        if has_files:
            result.update(type="unclear", reason="files present but no known project manifest")
            result["questions"].append("I can't find a pubspec.yaml, package.json, pyproject.toml or Gradle "
                                       "build file. What kind of project is this?")
        else:
            result.update(type="empty", reason="no files except hidden ones")
            result["questions"].append("This folder is empty. Do you have the Planner's plan for this app?")
    elif not tracks:
        kinds = sorted({c["kind"] for c in others})
        result.update(type="unclear", reason="no recognised app framework (found: " + ", ".join(kinds) + ")")
        result["questions"].append("I found code but no Flutter app, web framework, Android app or Claude app. "
                                   "What does this project run as?")
    else:
        kinds = sorted({c["kind"] for c in tracks})
        if len(kinds) == 1:
            result.update(type=kinds[0], reason=f"{len(tracks)} {kinds[0]} component(s) found")
        else:
            result.update(type="mixed", reason="separate folders of different kinds: " +
                          ", ".join(f'{c["path"]}={c["kind"]}' for c in tracks))
            result["questions"].append("This repo has several parts (" + ", ".join(
                f'{c["path"]}: {c["kind"]}' for c in tracks) + "). Which part does this task touch?")
    result["ask_owner"] = result["type"] in ("unclear", "mixed", "empty")
    result["stack"] = summarise(tracks)
    return result


def summarise(tracks):
    stack = {}
    for c in tracks:
        d = c["details"]
        if c["kind"] == "flutter":
            stack.setdefault("flutter", []).append({"path": c["path"], "state": d["state_management"],
                                                    "storage": d["storage"], "backend": d["backend"]})
        elif c["kind"] == "web":
            stack.setdefault("web", []).append({"path": c["path"], "runtime": d["runtime"],
                                                "frameworks": d["frameworks"], "database": d.get("database", []),
                                                "deploy": d.get("deploy", [])})
        elif c["kind"] == "claude-app":
            stack.setdefault("claude-app", []).append({"path": c["path"], "pages": d["pages"],
                                                       "capabilities": d["capabilities"],
                                                       "declaration": d["declaration"]})
        else:
            stack.setdefault("android-native", []).append({"path": c["path"], "language": d["language"],
                                                           "ui": d["ui"]})
    return stack


def main(argv):
    root = argv[1] if len(argv) > 1 else "."
    if not os.path.isdir(root):
        print(json.dumps({"error": f"not a folder: {root}"}))
        return 2
    print(json.dumps(decide(root), indent=2, sort_keys=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
