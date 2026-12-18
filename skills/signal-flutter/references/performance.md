# Performance

Most users have mid-range or older Android phones. Make the app feel fast on those, and measure
in profile mode. Debug mode is many times slower and proves nothing about speed.

## Keep the UI thread free

Flutter draws a frame about every 16 ms at 60 Hz. Anything slower on the main isolate drops
frames (jank).

Move to a background isolate (`Isolate.run` for one-off work, `compute` in older code):

- parsing large JSON (hundreds of KB or more);
- image decoding, resizing or compression done in Dart;
- PDF generation, CSV export, report totals over thousands of rows;
- hashing a PIN or password with a slow hash;
- search or filtering over large local lists.

Rules:

- Only plain data crosses into an isolate: no `BuildContext`, no plugin calls (most plugins only
  work on the main isolate), no database connection. Drift has its own background isolate
  options, so use those for queries.
- Long jobs can be cancelled: check a flag between chunks, and stop when the user leaves the screen.
- Errors inside an isolate are caught and passed back. `Isolate.run` rethrows them in the caller,
  where crash reporting sees them.

## Image budgets

Images are the usual cause of memory crashes on cheap phones.

| Rule                   | How                                                                                                                                |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| Decode at display size | `Image.asset(..., cacheWidth: 400)` or `ResizeImage`; set `cacheWidth` and `cacheHeight` from the layout size × device pixel ratio |
| Thumbnails for lists   | Never decode a 12 MP photo for a 64 dp tile. Make and store a small thumbnail once                                                 |
| Compress before upload | Resize to the largest size the server needs, then compress                                                                         |
| Bundled assets         | Ship WebP or PNG at 1x/2x/3x, not one huge file. Keep the install size in mind                                                     |
| Network images         | Cache them (`cached_network_image` or similar) and show a placeholder and an error widget                                          |

Set a pixel budget for heavy screens (for example, at most 2 MP decoded at once) and keep to it.

## Rebuild control

- Make widgets `const` wherever possible. The strict lints flag the places.
- Watch the smallest piece of state that the widget needs: `ref.watch(provider.select(...))` in
  Riverpod, `BlocSelector` / `buildWhen` in Bloc, `context.select` in Provider.
- Split big `build` methods into smaller widgets (classes, not helper methods), so only the part
  that changed rebuilds.
- Long lists use `ListView.builder` or slivers, never a `Column` of hundreds of children. Give
  items a fixed `itemExtent` when they are all the same height.
- Don't create controllers, futures or streams inside `build`. Create them in `initState` or the
  state class, and dispose of them.
- `RepaintBoundary` around an animated part that sits on a static screen.

## Start-up time

- Do only what the first screen needs before `runApp`. Initialise crash reporting first, then
  the rest after the first frame or lazily.
- Don't block start-up on the network. Show cached data, then refresh.
- Defer heavy plugins (ads, analytics) until after the first frame.

## Measure in profile mode

1. Run on a real phone (an older one if possible): `flutter run --profile`.
2. Open DevTools (the link is printed in the terminal). Use the **Performance** view for jank and
   the **Memory** view for leaks and image memory.
3. Turn on the performance overlay (`P` in the terminal) for a quick look: the bars stay under
   the line when frames are on time.
4. Record numbers for a heavy screen before and after the change: worst frame time, jank count
   while scrolling for 10 s, memory peak. Put them in the report.
5. App size: `flutter build appbundle --analyze-size` shows what takes the space.

A claim like "it's faster now" needs before and after numbers from profile mode on a device.
Without them it is _Claude says_.

## Common causes of jank and their fixes

| Symptom                      | Likely cause                                     | Fix                                                                                                                                 |
| ---------------------------- | ------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------- |
| Stutter when a screen opens  | Heavy work in `initState` or `build`             | Move it to an isolate or after the first frame                                                                                      |
| Scroll jank in a list        | Large images, or rebuilding the whole list       | Set `cacheWidth`, use the builder, watch less state                                                                                 |
| Memory climbs every visit    | A controller, stream or listener is not disposed | Dispose in `dispose`. `close_sinks` and `cancel_subscriptions` lints help                                                           |
| First-run animation stutters | Shader compilation                               | Measure first. Impeller (the default renderer on modern Android) reduces this. Check current Flutter docs before adding workarounds |
| Slow start                   | Plugins and network before `runApp`              | Defer them, and show cached data first                                                                                              |
