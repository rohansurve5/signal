# Web DESIGN.md → Flutter DESIGN.md

A web DESIGN.md describes a website: pixels, hover, wide grids, a brand's own fonts. A phone app needs
roles, sp, dp, touch targets and two themes. This file says how to turn one into the other. Keep what
gives the look (colour mood, type rhythm, corner shape, density). Change what does not fit a phone.

## 1. Colours → `colorScheme`

Map the source tokens onto Flutter's `ColorScheme` roles. Show where each came from in the body table.

| Role               | Take it from (source token names vary)                    | Note                                  |
| ------------------ | --------------------------------------------------------- | ------------------------------------- |
| `primary`          | the one brand / CTA colour                                | filled buttons, selected tab, links   |
| `onPrimary`        | the text colour used on that CTA                          | must reach 4.5:1 on `primary`         |
| `secondary`        | a second accent, else a darker or lighter `primary`       | chips, small highlights               |
| `onSecondary`      | text on it                                                | 4.5:1                                 |
| `surface`          | the canvas / page background                              | Material 3 has no separate background |
| `onSurface`        | the main ink / heading colour                             | 4.5:1 on `surface`                    |
| `onSurfaceVariant` | the body or muted text colour that still passes 4.5:1     | never a "faint" grey that fails       |
| `outline`          | the strong border                                         | inputs                                |
| `outlineVariant`   | the hairline / divider                                    | cards, lists                          |
| `error`            | the error / danger colour (the deep one if there are two) | delete, failed                        |
| `onError`          | text on it                                                | 4.5:1                                 |

- Never invent a hex. If the source has no colour for a role, use the nearest source colour and write
  "nearest match" in the table.
- Colours the app needs beyond these (success, warning, money in / out) go in `extraColors`. The build
  puts them in a `ThemeExtension`.
- A colour that fails 4.5:1 for text may stay for icons, fills and large display numbers only. Say so.
- Status is never colour alone: a word or a sign goes with it ("Paid", "+", "−").

## 2. Light and dark

Ask the owner: light only, or light and dark. Write `themes: [light]` or `themes: [light, dark]`.

- The theme the source has: copy it.
- The theme it lacks: build it from the same hues. Dark: `surface` near `#121212`–`#1A1A1A` (not pure
  black), `onSurface` near white, `primary` lightened until `onPrimary` (usually dark) passes 4.5:1.
  Light from a dark source: the reverse.
- Run `check_design.py`: it computes every text pair for every theme.

## 3. Type → `textTheme` (sp)

Write each style as `size/weight/height`. 1 web px = 1 logical pixel, and Flutter font sizes are in
sp (they grow with the phone's text size setting).

| Flutter style    | From the source             | Phone range |
| ---------------- | --------------------------- | ----------- |
| `displaySmall`   | the hero / big-number style | 28–36       |
| `headlineMedium` | page title                  | 24–28       |
| `titleLarge`     | section heading             | 20–22       |
| `titleMedium`    | card title, list title      | 16–18       |
| `bodyLarge`      | main body text              | 16          |
| `bodyMedium`     | secondary body text         | 14–15       |
| `labelLarge`     | button text                 | 14–16       |

- Web hero sizes (48–96 px) are too big for a phone. Scale them down into the range above and keep
  the weight and tracking.
- `height` = line height ÷ font size (a `1.5` ratio stays `1.5`; `24px` on `16px` is `1.5`).
- Letter spacing in px stays the same number in Flutter. Spacing in `em` = em × font size.
- Body text never below 14 sp.

## 4. Font

1. The source names a font. If it is a brand's own font (paid or not public), do not use it. Use the
   free substitute the source file suggests.
2. Run `design_tools.py font "<Family>" <app folder>`. FOUND with OFL or Apache-2.0 → the app may
   bundle it. NOT FOUND → it is not a free Google font: pick the next substitute and run it again.
3. Run `design_tools.py rupee <the Regular .ttf>`. NO → pick a family that draws ₹ and run step 2
   again. Write `rupee: yes` only after a YES.
4. Bundle the files under `assets/fonts/`. Never load fonts from the network at run time.
5. A Hindi or other Indian-script screen needs a font with that script too (for example a Noto Sans
   family). Say which in the body.

## 5. Spacing, radius, touch

- `spacing`: the source steps that fit a phone, as dp, e.g. `[4, 8, 12, 16, 24, 32]`. Drop steps above
  48; page gutters are 16–24 dp.
- `radius`: the source corner sizes as dp, e.g. `{sm: 6, md: 12, lg: 16, pill: 999}`.
- `touch: {min: 48}`. Every tap target is at least 48×48 dp, even when the web button was 32 px tall.
  Keep the look by padding the hit area, not by shrinking the target.

## 6. Components → Flutter widgets

| Web component        | Flutter                                               | Phone change                           |
| -------------------- | ----------------------------------------------------- | -------------------------------------- |
| primary button / CTA | `FilledButton` (`filledButtonTheme`)                  | min 48 dp tall; full width on forms    |
| secondary / ghost    | `OutlinedButton`, `TextButton`                        | one filled button per screen           |
| text input           | `TextField` + `inputDecorationTheme`                  | label above or floating; error text    |
| card                 | `Card` (`cardTheme`)                                  | border or flat; shadow only if source  |
| pill / tag / badge   | `Chip` (`chipTheme`) or a small `Container` with text | text inside, not colour only           |
| top nav bar          | `AppBar`                                              | title + up to 2 actions                |
| site menu / sidebar  | `NavigationBar` (bottom, 3–5 tabs)                    | labels under every icon                |
| modal / dialog       | `showModalBottomSheet` or `AlertDialog`               | sheets for choices, dialogs to confirm |
| table                | `ListView` of rows, or a 2-column summary             | no sideways scrolling                  |
| toast                | `SnackBar` with Undo when it applies                  |                                        |
| hover state          | pressed state (`overlayColor`)                        | phones have no hover                   |

## 7. The Flutter DESIGN.md format

Write `design/DESIGN.md` in the owner's app folder in this shape (the checker reads the front matter):

```yaml
---
name: <app name> look # never the source brand's name
version: 1
platform: flutter
analyzedBy: getdesign.md # these 4 lines: copy from source-DESIGN.md unchanged
source: "https://getdesign.md/design-md/<ref>"
license: "getdesign.md License — https://getdesign.md/license"
# Third-party analysis, not affiliated with <Brand>. Keep the analyzedBy, source and license lines ...
themes: [light, dark]
colorScheme:
  light:
    primary: "#RRGGBB"
    onPrimary: "#RRGGBB"
    # ... all 11 roles from section 1
  dark:
    primary: "#RRGGBB"
    # ... all 11 roles
extraColors:
  light: { success: "#RRGGBB", warning: "#RRGGBB" }
textTheme:
  displaySmall: 32/700/1.2
  # ... the 7 styles from section 3
font: { family: <Family>, licence: OFL, rupee: yes }
spacing: [4, 8, 12, 16, 24, 32]
radius: { sm: 6, md: 12, lg: 16, pill: 999 }
touch: { min: 48 }
---
```

When the owner brought their own DESIGN.md (not from getdesign.md), leave out the 4 attribution lines.

The body, in plain words:

1. `## The look`: 2–3 lines on the mood, written as the app's own look.
2. `## Where each token came from`: a table: Flutter token | hex | source token | use.
3. `## What changed for a phone`: each change and why (sizes, touch, dark theme, font swap).
4. `## Components`: the section 6 table, filled in for this app's widgets.
5. `## Rules`: one main action per screen, status never by colour alone, money format, 4 states.

Call the source "the source file". Its brand name may appear only in the attribution lines.

## 8. What the build makes from it (build step 1)

The first build step turns `design/DESIGN.md` into Dart, once, and every screen uses it:

- `lib/core/theme/app_colors.dart`: the colours and `extraColors` as `static const Color`.
- `lib/core/theme/app_theme.dart`: `ThemeData` for each theme with `ColorScheme(...)`, the `TextTheme`,
  `fontFamily`, and the button, input, card, chip and navigation themes from section 6. Buttons get
  `minimumSize: Size(48, 48)` or taller.
- `lib/core/theme/app_spacing.dart`: spacing and radius constants.
- `pubspec.yaml`: the bundled font files under `fonts:`.
