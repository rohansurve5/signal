# Project detection

Work out what the project is before choosing how to build it. Never guess.

## How to run

`python3 <skill>/scripts/detect_project.py <project root>` reads manifest files, and `.html` pages to spot Claude apps. It never runs project code. It looks up to 3 folders deep, and skips hidden folders, dependencies, build output, `fixtures` and `example` folders.

| File it reads                                                 | What it tells                                                                                                         |
| ------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| `pubspec.yaml` with `sdk: flutter`                            | A Flutter app or package: state management, navigation, storage, Firebase, ads, tests, l10n                           |
| `pubspec.yaml` without Flutter                                | A Dart package (CLI or library), which is not an app                                                                  |
| `package.json`                                                | A JS/TS project: framework (Next.js, React, Express, Hono, …) and its version, database, auth, tests, package manager |
| `pyproject.toml`, `requirements.txt`, `Pipfile`               | A Python project: framework (FastAPI, Django, Flask), database, tests, uv/poetry/pip                                  |
| `build.gradle(.kts)` with the Android application plugin      | A native Android app: Kotlin/Java, Compose or Views, SDK levels                                                       |
| `wrangler.toml`, `vercel.json`, `firebase.json`, `Dockerfile` | Where it deploys                                                                                                      |
| `.html` that calls `claude.use("…")`                          | A Claude app (artifact or desktop install): its pages, the capabilities it uses, and whether `capabilities.json` sits next to it |

A Flutter app's own `android/`, `ios/` and `web/` folders belong to the Flutter app. They are not counted as separate projects.

## The seven types

| type             | Meaning                                                                    | What Signal does                                      |
| ---------------- | -------------------------------------------------------------------------- | ----------------------------------------------------- |
| `flutter`        | One or more Flutter apps or packages, nothing else that runs               | Flutter track                                         |
| `web`            | A web framework in JS/TS or Python                                         | Web track                                             |
| `android-native` | A Gradle Android app, no Flutter                                           | Core rules + Android release basics only              |
| `claude-app`     | An HTML page that runs inside Claude (`claude.use`), declaration optional  | Core rules; security not checked by this plugin        |
| `mixed`          | Separate folders of different kinds (e.g. `app/` Flutter + `server/` Node) | Work only in the part the task touches; ask if unsure |
| `empty`          | Only hidden files                                                          | New project: ask for the Planner's plan               |
| `unclear`        | See below                                                                  | **Stop and ask**                                      |

The result is `unclear` when:

- there are files but no known manifest;
- a manifest is broken (for example, invalid JSON);
- there is code but no app framework (a plain Node or Python script, a Dart CLI);
- **one folder claims two kinds at once**, such as `pubspec.yaml` and a Next.js `package.json` side by side, or a Next.js app and a Claude app page in the same folder. That is a conflict, not a monorepo.

A `package.json` that holds only tooling (Prettier, Husky) next to a Flutter app doesn't count as web.

## Asking the owner

Ask one short question, offer the likely options, and say what you found:

> I found a Flutter app in `app/` and a Node server in `server/`. Which part is this task for?
>
> 1. The app 2. The server 3. Both

Don't write project code until the owner answers. Reading files is fine.

## When CLAUDE.md says otherwise

If the project's CLAUDE.md states the type (for example "Project type: Flutter app with a Node server in `api/`"), follow CLAUDE.md. If detection disagrees, mention it once under Risks in the report, so the owner can fix whichever one is wrong.

## Re-run detection when

- you start a session in a project for the first time;
- a folder with its own manifest has been added or removed;
- the task names a folder you have not worked in before.

## Limits (say these if they matter)

- Detection reads names in manifests. It doesn't prove the code actually uses a package.
- A Claude app is spotted by `claude.use(` in a page (HTML comments don't count). A page that only quotes the call in its text would be counted too.
- Projects nested deeper than 3 folders are not seen.
- A project type it doesn't know (Swift-only iOS, Go, Rust) comes out as `unclear`. That is intended.
