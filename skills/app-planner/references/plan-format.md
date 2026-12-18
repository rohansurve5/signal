# Plan format

One Markdown file per app, named `<app-slug>.md` (for example `business-cashbook.md`). The sections
come in this order. Headings marked **(checked)** are found by `scripts/check_plan.py` by their
exact text, so keep them as written.

## 1. Title and product concept

```
# App Plan: <App Name> (<one-line what it is>)

**Product concept.** Who it is for, the one job it does, the promise in one sentence,
and what is in the full plan. 5 to 10 lines.
```

## 2. Recipe facts and Open questions — `## Open questions` (checked)

Start with a short `## Recipe facts` list (copied from the recipe). If the brief named a screen count,
add the line `**Screens asked for:** N` (the checker holds the MVP to exactly N). Then `## Open questions`: one
line per item the recipe left open, each starting with `OPEN:`. Write "None" if there are none.

## 3. Scope, data and money (only what applies)

- `## Scope & Play policy`: the Play rules that touch this app (from `play-policy.md`).
- `## Data architecture`: for offline-first apps. Where data lives, money as integer paise (or the
  smallest unit), client-made IDs, soft delete where records matter.
- `## Ads and upgrade`: banner slots (list screens only), the one interstitial point if any, where
  ads never go, consent, and what the paid upgrade removes or adds.

## 4. Design system — `## Design system` (checked)

- `**Source:** <path or name of the DESIGN.md>`. No getdesign commands.
- **No DESIGN.md yet:** the section holds the line `OPEN — set by /signal:design` and the painters
  list only (no token table, no hex, no font). The design step replaces the line with `**Source:**`.
- `**Font:**` the family and weights from the DESIGN.md, the licence, and the currency-sign check.
- The token table:

```
| Token | Hex | From DESIGN.md | Use |
|-------|-----|----------------|-----|
| `bg` | `#FAFAFA` | `canvas` | app background |
```

- Status → colour map, number and date formats for the market, shared UI motifs.
- `**CustomPainters the app needs:**` one bullet each: ``- `NamePainter`: what it draws.``

## 5. Naming

Slug prefix, folder pattern, class pattern, category.

## 6. Bottom-nav tab map — `## Bottom-nav tab map` (checked)

A table with 3 to 5 rows: tab name, painted icon, shell screen slug in backticks. A brief of 1 or 2
screens has no tab bar: write `None.`

## 7. UX commitments

Short bullets: value before sign-up, smart defaults, error prevention, undo, honest ads and prices,
every screen handles loading, empty, error and success.

## 8. Phases — `## Phase 0: ...`, `## Phase 1: ...` (checked)

Phase 0 is the scaffold (no slugs). Every later phase lists its screens, one per line:

```
- [MVP] `cash-home-dashboard` — Home — today's cash in, cash out and balance, recent entries. States: empty (no entries yet, one Add button); loading (skeleton rows); error (could not read the book, Retry).
- `cash-parties-list` — Parties — customers and suppliers with what each owes.
```

- Em dash (—) with a space each side, exactly as above. `[MVP]` goes right after the dash bullet.
- Every `[MVP]` spec ends with `States:` naming its empty, loading and error states (checked).
- End each phase with `*Running total: N.*`

## 9. MVP — `## MVP` (checked)

`Roadmap Phase 1 (launch on Play): N screens.` (N = the count asked for, or 15-25.) Then the MVP screens as a numbered list in build
order: ``1. `slug` — Screen Name``. Then 2 or 3 lines on what a user can do at launch.

## 10. Roadmap — `## Roadmap` (checked)

One sub-heading per later phase, then its why-later line and its slugs (every screen in the MVP: write
`None.`):

```
### Roadmap Phase 2 — Safety and habits
Why later: reminders are OPEN in the recipe; the launch app works without them.
- `cash-reminders-daily`, `cash-reports-pdf`, `cash-entries-bill-photo`
```

## 11. Modules needed — `## Modules needed` (checked)

One row per MVP screen, in MVP order:

```
| Screen | Modules | Kit screen | Covers UI? | Notes |
|--------|---------|------------|------------|-------|
| `cash-security-pin-set` | PIN, biometric | `fintech-create-passcode`, `fintech-confirm-passcode` | Partly | Dark theme; restyle to light tokens |
| `cash-books-edit` | CRUD, offline | — | No | New build |
```

Modules: `CRUD`, `offline`, `PIN`, `biometric`, `AdMob+consent`, `billing`, `export`, `backup`,
`reminders`, `charts`, `login`, `none`. Kit screen: backticked slugs from the registry, or `—`.
Covers UI: `Yes`, `Partly` or `No`. With `—`, it is always `No`.

## 12. Sample data and Asset notes — `## Asset notes` (checked)

Sample data that stays the same on every screen (no real people or businesses). Asset notes: what
is bundled (never loaded from the network), what is painted, which fonts.

## 13. Tally (checked)

The last line of the file:

```
**Total: 54 screens across 9 phases. MVP: 23 screens.**
```

The checker counts the screen lines and the `[MVP]` marks, and both numbers must match.
