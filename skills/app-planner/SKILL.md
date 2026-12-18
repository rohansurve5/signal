---
name: app-planner
description: Turns an app recipe (and a DESIGN.md, if any) into one plan file: every screen by phase, the MVP (the count the owner asked for, or 15-25 screens), a roadmap, and each MVP screen's modules.
argument-hint: <recipe.md> [DESIGN.md] [registry.json] [output folder]
license: MIT
---

# App Planner

This skill writes **one plan file** for one app: the full screen list, then what to launch first
and what comes later. It writes no code. It runs inside the owner's own Claude Code, so **no AI
runs on any server**: no API calls, no hosted model, nothing sent anywhere (Signal decision D-010).

Signal Core still applies. This skill only plans; building any screen is a later Build step.

## Hard rules (never break)

1. **The recipe is the truth.** Use only the facts in the recipe file. Anything the recipe does not
   decide goes in the plan's **Open questions** list, marked `OPEN`. Never decide it quietly.
2. **Design comes from the owner's DESIGN.md, or waits for the design step.** With a DESIGN.md, copy
   its colour tokens, font and shapes. Without one, the design section says only
   `OPEN — set by /signal:design` (no hex, no font). Never a `npx getdesign` command in the plan and no
   brand names that are not in the DESIGN.md.
3. **Never invent a kit slug.** A screen kit slug may appear only if it is in the kit's
   `registry.json` exactly, byte for byte. With no registry, every kit cell is `—`.
4. **MVP size.** If the owner's brief names a screen count ("8 screens"), the MVP is exactly those
   screens: write `**Screens asked for:** N` under `## Recipe facts` and mark exactly N `[MVP]`. With
   no count in the brief, the MVP is 15 to 25 screens: only what is needed to launch on Google Play.
   Each MVP screen's spec ends with `States: empty …; loading …; error …`.
5. **Respect Play policy.** Follow `references/play-policy.md` for every module the plan uses.
6. **Plain, simple words.** Talk to the owner in the language they write in (Marathi, Hindi or
   English; Marathi and Hindi keep the English tech words people say). The plan file stays in
   English so the checker and the build can read it. Short lines. Say what the owner and their
   customer do and see.
7. **One file out.** Write only the plan file (and nothing in any app repo). Then run the checker.

## Files in this skill

| File                        | Read it when                                                     |
| --------------------------- | ---------------------------------------------------------------- |
| `references/plan-format.md` | Always, before writing: the exact section order and line formats |
| `references/play-policy.md` | Always, before choosing the MVP and the modules                  |

| Template or script      | Use                                                                           |
| ----------------------- | ----------------------------------------------------------------------------- |
| `templates/recipe.md`   | The owner has no recipe yet: copy it, fill in known facts, mark the rest OPEN |
| `scripts/check_plan.py` | Step 6: proves the plan follows the rules above                               |

## Inputs

| Input           | Required | What it is                                                                    |
| --------------- | -------- | ----------------------------------------------------------------------------- |
| Recipe file     | Yes      | App type, market, money, modules (format: `templates/recipe.md`)              |
| DESIGN.md       | No       | The design the owner chose. Without one, `/signal:design` sets it after the plan |
| `registry.json` | No       | The screen kit's registry (`{"screens": [{"slug": ...}]}`). Enables kit slugs |
| Example plans   | No       | A folder of earlier plans. If given, read its README and 2 plans for tone     |
| Output folder   | No       | Where the plan goes. Default: `app-plans/` in the current folder              |

If the recipe is missing, **stop and ask**. Do not guess an app from its name. A missing DESIGN.md is
not a stop: the design step comes after the plan.

## Step 1: Read

1. Read the recipe. List its facts and its `OPEN` items. If it names a screen count, that count and
   those screens are the MVP (rule 4).
2. If there is a DESIGN.md, read it: colour tokens, typography, rounded corners, spacing, the do's and
   don'ts.
3. Read `references/plan-format.md` and `references/play-policy.md`.
4. If a registry is given, load the slugs with
   `python3 <this skill's folder>/scripts/check_plan.py --list-slugs <registry.json>`.
   Search that list by flow words (`passcode`, `transaction`, `settings`...). Open a candidate
   screen's source file and read its top comment before saying it covers a UI.

## Step 2: Design block

**No DESIGN.md:** write `OPEN — set by /signal:design` under `## Design system`, then only the
**Painters** bullets below. Skip tokens, font and shapes. **With a DESIGN.md:**

- **Tokens.** Map the DESIGN.md colours onto the plan's token table (`bg`, `surface`, `surfaceAlt`,
  `brand`, `brandDeep`, `accent`, `success`, `warning`, `danger`, `info`, `muted`, `ink`,
  `hairline`). Show the source token name next to each hex. If the file has no colour for a role,
  write the closest token and say "nearest match". Never make up a hex.
- **Font.** Use the DESIGN.md font. Say if its licence lets the app bundle it (OFL is fine). If the
  market uses a currency sign such as ₹, Phase 0 must prove the bundled font draws it.
- **Painters.** List the `CustomPainter`s the screens need (charts, marks, badges). No chart package.
- **Shapes and motifs.** Copy corner radius, borders and button shapes from the DESIGN.md.

## Step 3: Full screen list

- Pick a short slug prefix for the app (`cash-`, `inv-`...). Slug: `<prefix>-<flow>-<name>`,
  lowercase, hyphens only.
- Write the bottom-nav map first: 3 to 5 tabs (a 1-2 screen app has none: write `None.`). Every tab
  shell is a screen in the list.
- List **every** screen the app will need over time, grouped in numbered phases, one line each:
  ``- `slug` — Screen Name — one-line spec``. Keep a running total after each phase.
- A real app plan lists what the app needs. It does not pad to a target count.

## Step 4: MVP and roadmap

- **MVP (the count the brief asked for, else 15–25 screens).** With a count, those are the MVP; put
  any extra screen the owner named for later into the roadmap. Without one, keep a screen only if launch fails without it: the core loop, the
  recipe's money model, what Play requires (privacy policy link, ad consent entry, data deletion
  path where it applies), and the recipe's security modules. Mark each one `[MVP]` in its phase line.
- **Roadmap.** Group every other screen as `Roadmap Phase 2`, `Roadmap Phase 3`... Each group gets a
  title, its slugs, and a one-line `Why later:` reason. Things marked OPEN in the recipe go here,
  never in the MVP. Every non-MVP screen appears in exactly one roadmap phase.

## Step 5: Modules needed

One table row per MVP screen: the screen slug, the modules it uses, the kit slug(s) that already
cover its UI, and how well (`Yes`, `Partly`, `No`). Modules come only from this list:

`CRUD` · `offline` · `PIN` · `biometric` · `AdMob+consent` · `billing` · `export` · `backup` ·
`reminders` · `charts` · `login` · `none`

`billing` is Google Play Billing, needed for any paid upgrade. `backup` is a file the user saves and
imports back; `export` is a report file (Excel, PDF) that only goes out. `Partly` means the kit layout fits
but the screen must be restyled to the chosen DESIGN.md or changed in behaviour; say what.

## Step 6: Check, then report

1. Run: `python3 <this skill's folder>/scripts/check_plan.py <plan.md> --registry <registry.json>`
   (leave out `--registry` if there is none; add `--screens N` when the brief named a count). Fix the plan until it prints `check_plan: PASSED`.
2. Report to the owner: the plan's path, the MVP screen names, the roadmap phase titles, the
   modules table, the open questions, and the checker output. Paste the output; never summarise
   it as "passed" without it.
3. Stop. The owner reviews the plan. Next is the design step (`/signal:design`), then building.

## Red flags (stop and fix)

- A hex, font or brand name that is not in the DESIGN.md (with no DESIGN.md: any hex or font at all).
- A kit slug you did not see in the registry output.
- An OPEN recipe item placed in the MVP.
- Login, a server or cloud sync in the MVP of an offline-first recipe.
- Full-screen intent (`USE_FULL_SCREEN_INTENT`) or `USE_EXACT_ALARM` anywhere in the plan.
- `SCHEDULE_EXACT_ALARM` without the user's grant and an in-app reason screen (see
  `references/play-policy.md`). A simple daily reminder stays inexact.
- A health or fitness app with no Health apps declaration note.
- More than 25 MVP screens with no count in the brief. Cut until launch still works; move the rest to
  the roadmap.
- An MVP count that differs from the count the owner asked for. Ask; never change it quietly.
- An MVP screen without its empty, loading and error states.
