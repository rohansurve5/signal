# Screen design notes

Design: `design/DESIGN.md`. Plan: `<path to the plan file>`. One row per [MVP] screen, in build order.
Tokens are the Flutter names from DESIGN.md (`primary`, `surface`, `titleLarge`, `md` radius...).

| Screen   | Layout (top to bottom)                               | Tokens used                                 | States                                                                           | Widgets                              |
| -------- | ---------------------------------------------------- | ------------------------------------------- | -------------------------------------------------------------------------------- | ------------------------------------ |
| `<slug>` | AppBar "Title"; summary card; list; one FilledButton | surface, onSurface, primary, titleLarge, md | empty: one sentence + one button; loading: skeleton rows; error: message + Retry | AppBar, Card, ListView, FilledButton |

## Notes

- Anything a screen does that the design does not cover yet: write it here as `OPEN`.
