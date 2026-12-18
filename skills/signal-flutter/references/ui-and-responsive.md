# UI and responsive layout

Screens look consistent when they are built from one small set of parts, and they survive real
phones when they are tested at real phone sizes.

## 1. Design system first

Before building a new screen, find the app's design system: theme, colours, text styles,
spacing, and its own widgets (often in `lib/core/ui/`, `lib/design/` or `lib/widgets/`).

- Use the app's widgets and theme tokens. Never hard-code a colour, font size or spacing value
  that the theme already has.
- If the screen needs a part that doesn't exist yet, add it **to the design system** (one widget,
  themed), then use it. Don't style a one-off inside the screen.
- A new app starts with a design system of a theme (`ThemeData` with `ColorScheme` and
  `TextTheme`), a spacing scale, and the first widgets it needs: primary button, secondary
  button, text field, card, empty state, error state and loading state.

## 2. One showcase screen

Keep one debug-only screen that shows every design-system widget in every state: enabled,
disabled, loading, error, long text, dark mode. It is the fastest way to see a theme change
everywhere at once, and it gives screenshots something to compare against.

- Reach it only in debug builds, behind `kDebugMode`, so the compiler removes it from releases.
- Put a `SIGNAL_DEBUG_` marker string in it (for example `'SIGNAL_DEBUG_SHOWCASE'`). If the
  showcase ever leaks into a release, the release guard finds the marker and refuses the build.
- If the app already has a gallery or preview entry point, use that instead of adding another.

## 3. Screen rules

| Rule                                 | What it means                                                                                                                                           |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **One primary action per screen**    | One filled button for the main job. Everything else is secondary (outlined, text, or in a menu).                                                        |
| **Big tap targets**                  | At least 48×48 dp for anything tappable (Material's minimum). Icon buttons keep their padding.                                                          |
| **Text can grow**                    | Test with the system font scale at 1.3 or more. Text wraps or scrolls and is never clipped. Never fix overflow by shrinking text below the theme sizes. |
| **Content scrolls**                  | Any screen with a form or a list scrolls. Fixed-height `Column`s are only for content known to fit at 320×640.                                          |
| **Keyboard doesn't hide the action** | With the keyboard up, the focused field and the primary button stay reachable.                                                                          |
| **Words, not codes**                 | Labels and errors are in the user's words. No exception text, no "Error 500".                                                                           |
| **Back always works**                | Android back and the app bar back go to the same place. Unsaved changes ask before leaving.                                                             |

## 4. Every async screen has four states

| State   | Must show                                                                              |
| ------- | -------------------------------------------------------------------------------------- |
| Loading | A skeleton or spinner where the content will be. No blank screen.                      |
| Empty   | What this screen is for, and the one action that fills it ("Add your first customer"). |
| Error   | What went wrong in plain words, plus **Try again**. Offline is said as offline.        |
| Data    | The content.                                                                           |

A widget test covers each state for a new screen: give the screen a fake repository that returns
loading, empty, error and data, and check what is on screen.

## 5. Small-phone checks

Test at the sizes that break layouts, not the size of the development phone:

| Size (logical px)           | Why                                                                                     |
| --------------------------- | --------------------------------------------------------------------------------------- |
| 320 × 640                   | The narrowest and shortest phone to support. If it survives here, it survives anywhere. |
| 360 × 780                   | A very common Android size.                                                             |
| Font scale 1.3 on 360 × 780 | Large-text users.                                                                       |

A widget test can render a screen at a set size:

```dart
Future<void> pumpAt(WidgetTester tester, Size size, Widget screen, {double textScale = 1}) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(MediaQuery(
    data: MediaQueryData(size: size, textScaler: TextScaler.linear(textScale)),
    child: MaterialApp(home: screen),
  ));
  await tester.pumpAndSettle();
}
```

A layout overflow throws during the test, so the test fails on its own: the overflow error is
the assertion. Run every new screen through each size. When the app has a registry of screens
(a gallery), loop over the registry so new screens are checked automatically.

**Scrolling is a pass.** The bar is "nothing clipped, nothing unreachable", not "everything fits
above the fold".

## 6. Proof for a UI change

- A widget test for the behaviour, plus the small-phone sizes for a new or changed layout.
- A screenshot from the phone or emulator (`phone-testing.md`), named after the screen and
  size, shown in the report. A widget test proves the layout holds together, but not that it
  looks right.
- Dark mode, if the app supports it: one screenshot in dark mode.
- For an output that must never change once shipped (an invoice PDF, a receipt), see the golden
  locks in `testing.md`.

## 7. Accessibility basics

- Every icon-only button has a `tooltip` or `Semantics` label.
- Contrast: body text meets WCAG AA (4.5:1). The theme's `onSurface` and `onPrimary` pairs are
  built for this, so use them.
- Don't use colour as the only signal: an error also has an icon or text.
- Don't put important information only in an image.
