---
name: app-designer
description: The design step after the plan. Picks a DESIGN.md (the owner's own, or one from getdesign.md), turns it into a Flutter DESIGN.md and writes per-screen design notes for the MVP.
license: MIT
---

# App Designer

This skill runs **after the plan and before the first build step**:
`/signal:start` → plan (`app-planner`) → **design (this skill)** → build → `/signal:scan`.

It writes design files into the **owner's app folder** and no code. It runs in the owner's own Claude
Code. Nothing is sent to any server except the downloads named below.

Signal Core still applies. This skill only designs. Building the theme is build step 1.

## Hard rules (never break)

1. **Never store a getdesign.md file in the Signal plugin.** Download only at run time, only into the
   owner's app folder. `scripts/design_tools.py` refuses a target inside a plugin.
2. **Keep the attribution.** A file from getdesign.md keeps its `analyzedBy`, `source` and `license`
   lines and the "Third-party analysis, not affiliated with ..." comment, in the downloaded copy and
   in the converted `design/DESIGN.md`. If the download has none, `design_tools.py get` adds them.
3. **Never present a file as a brand's design system.** Say "a third-party analysis of <brand>'s
   website", never "<brand>'s design system" and never "official". After the pick, call it "the
   source file". No brand name, logo or brand font in the app, its DESIGN.md name or screens.md.
4. **Never invent a hex or a font.** Every colour comes from the source file, or is a lighter or
   darker version of one for the missing theme, and the body table says which.
5. **Free fonts only.** OFL or Apache-2.0 from Google Fonts, bundled in the app, and proven to draw
   ₹. A paid or brand font is replaced by the source file's own suggested substitute.
6. **Plain, simple words.** Talk to the owner in the language they write in (Marathi, Hindi or
   English; Marathi and Hindi keep the English tech words people say). `DESIGN.md` and `screens.md`
   stay in English so the checker and the build can read them. Short lines. Say what the owner will see.

## Files in this skill

| File                           | Read it when                                                            |
| ------------------------------ | ----------------------------------------------------------------------- |
| `references/web-to-flutter.md` | Always, before converting: the mapping and the Flutter DESIGN.md format |

| Template or script        | Use                                                    |
| ------------------------- | ------------------------------------------------------ |
| `templates/screens.md`    | Step 5: the per-screen notes format                    |
| `scripts/design_tools.py` | Steps 2–4: `list`, `get`, `font`, `rupee`              |
| `scripts/check_design.py` | Step 6: proves the design files follow the rules above |

Run a script as `python3 <this skill's folder>/scripts/<name>.py ...`.

## Inputs

| Input         | Required | What it is                                                                     |
| ------------- | -------- | ------------------------------------------------------------------------------ |
| Plan file     | Yes      | The app-planner plan: the app idea, every screen, the `[MVP]` marks            |
| App folder    | Yes      | The owner's app (or the empty folder it will live in). Default: current folder |
| Own DESIGN.md | No       | If the owner already has one, it is used instead of a getdesign.md file        |

If there is no plan, **stop** and say: "First make the plan with /signal:start."
If the app folder is a plugin (it has `.claude-plugin/plugin.json`), **stop**.

## Step 1: Read the plan

Read the plan's product concept, the open questions and every `[MVP]` line. Write down in one line
each: who uses the app, the mood it needs (calm, playful, serious, fast), light or dark use (shop
counter in daylight, night use), and any market facts (₹, Hindi screens).

## Step 2: Pick the source design

Ask first: **"Do you already have a DESIGN.md you want to use? (path / no)"**

- **Yes:** copy it to `<app>/design/source-DESIGN.md` and go to Step 4. If it carries getdesign.md
  attribution lines, rule 2 applies to it too.
- **No:** run `design_tools.py list`. It prints the free catalog, one `<ref> - <look>` line each
  (it needs Node; without Node it says how to pick on the website instead).
  Choose **2 or 3** whose look fits Step 1. Show them as:

```
A. <ref>: <the look, in 6–10 plain words>
   Why it fits: <one line tied to the plan's user and mood>
B. ...
These are third-party analyses of public websites, not those brands' own design systems.
Which one? (A / B / C, or another name from the list)
```

**Stop until the owner picks.** Never pick for them.

## Step 3: Download into the app folder

Run `design_tools.py get <ref> <app folder>`. It saves `<app>/design/source-DESIGN.md` and prints
whether the attribution lines were kept or added. Paste its output. If it says the name is not a free
file, go back to Step 2.

## Step 4: Convert to a Flutter DESIGN.md

Read `references/web-to-flutter.md` and the whole source file. Then ask the owner, one at a time:

1. **"Light only, or light and dark?"**
2. **"Keep this colour as the main colour, or do you have a brand colour?"** (show the hex). A new
   brand colour replaces `primary` only, and `onPrimary` must still pass 4.5:1.

Then:

1. Fonts: run `design_tools.py font "<Family>" <app folder>`, then `design_tools.py rupee <app folder>/assets/fonts/<dir>`
   (the folder the font step printed: it checks every file, so no bracketed file name to type).
   Follow section 4 of the reference until a family passes both. Paste both outputs.
2. Write `<app>/design/DESIGN.md` in the format of reference section 7: copy the 4 attribution lines
   from the source unchanged, map colours (section 1), build the missing theme (section 2), the type
   scale in sp (section 3), spacing, radius and `touch: {min: 48}` (section 5), and the components
   table (section 6). Name it after the app, never after the brand.
3. Keep `source-DESIGN.md` next to it, unchanged. It is the owner's private copy; it is never
   committed to a public repo without its attribution lines.

## Step 5: Per-screen notes

Copy `templates/screens.md` to `<app>/design/screens.md`. One row per `[MVP]` screen, in the plan's
build order:

- **Layout:** top to bottom, in plain words (app bar, the one main thing, list, the one main button).
- **Tokens used:** the Flutter token names from DESIGN.md only.
- **States:** `empty`, `loading` and `error`, each with what the owner's customer sees. Add `success`
  or `offline` when the screen has one.
- **Widgets:** the Flutter widgets from the components table.

A screen whose look the design does not settle gets an `OPEN` line under Notes. Never invent it.

## Step 6: Check, then hand over

1. Run `check_design.py <app folder> --plan <plan file>`. Fix until it prints `check_design: PASSED`.
   Paste the output; never summarise it as "passed" without it.
2. In the plan's `## Design system` section, replace `OPEN — set by /signal:design` with
   `**Source:** design/DESIGN.md` and a `**Font:**` line (family, licence, ₹ checked). Run the
   app-planner's `check_plan.py` on the plan again and paste its last line.
3. Report to the owner: the pick and why, the two themes' main colours, the font and its ₹ result,
   the screens.md rows count, anything `OPEN`, and both checker outputs.
4. Say the next step in one line: **"Next: build step 1 makes the app theme from design/DESIGN.md."**
   Then stop. Building starts only on the owner's yes.

## Red flags (stop and fix)

- A file from getdesign.md anywhere inside a plugin or this skill's folder.
- Attribution lines missing or edited in `source-DESIGN.md` or `design/DESIGN.md`.
- "<brand> design system", "official", a brand logo or a brand font name in the app's files.
- A hex that is not in the source file and is not a stated lighter or darker version of one.
- A font with no OFL / Apache-2.0 result, or no YES from the ₹ check.
- A tap target under 48 dp, or body text under 14 sp.
- An MVP screen with no row, or a row without empty, loading and error.
