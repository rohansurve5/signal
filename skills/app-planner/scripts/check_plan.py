#!/usr/bin/env python3
"""Check an app plan written by the app-planner skill.

Checks:
  sections   the required headings exist (Design system, Bottom-nav tab map, MVP, Roadmap,
             Modules needed, Asset notes, Open questions) and at least one numbered phase
  screens    every screen line is `- [MVP]? `slug` — Name — spec`; slugs are unique, lowercase,
             and share one prefix
  states     every [MVP] screen's spec names its empty, loading and error states
  tabs       the tab map has 3 to 5 rows, each naming a listed screen (a brief of 1-2 screens: none)
  mvp        the count the owner asked for in the brief (`**Screens asked for:** N` in the plan, or
             --screens N; both given must agree) is exactly the [MVP] count; no count asked: 15 to 25.
             0 screens always fails. The MVP list names exactly the [MVP] screens
  roadmap    every non-MVP screen sits in exactly one `### Roadmap Phase N` group, each group has a
             `Why later:` line, and no MVP screen is in the roadmap (no later screens: no groups needed)
  modules    one row per MVP screen; modules come from the allowed list; kit slugs exist in the
             registry (no registry: every kit cell must be `—`); Covers UI is Yes, Partly or No
  design     the Design system section has a `**Source:**` line, or `OPEN — set by /signal:design` and
             then no hex colour; no `getdesign` command (the design comes from the owner's DESIGN.md)
  policy     no USE_FULL_SCREEN_INTENT or USE_EXACT_ALARM requested; SCHEDULE_EXACT_ALARM only with a
             listed reason screen whose spec names it; health apps carry the declaration note
  tally      the final `Total: N screens ... MVP: M screens` line matches the counts
Usage:
  python3 check_plan.py <plan.md> [--registry registry.json] [--screens N]     Exit 0 = PASSED.
  python3 check_plan.py --list-slugs <registry.json>             Print the registry's slugs.
"""
from __future__ import annotations

import argparse
import json
import re
import sys

MVP_MIN, MVP_MAX = 15, 25
TAB_MIN, TAB_MAX = 3, 5
ASKED = re.compile(r"\*\*Screens asked for:\*\*\s*(\d+)")
STATES = ("empty", "loading", "error")
MODULES = {"CRUD", "offline", "PIN", "biometric", "AdMob+consent", "billing", "export", "backup",
           "reminders", "charts", "login", "none"}
COVERS = {"Yes", "Partly", "No"}
REQUIRED = ["Design system", "Bottom-nav tab map", "MVP", "Roadmap", "Modules needed",
            "Asset notes", "Open questions"]
DESIGN_OPEN = "OPEN — set by /signal:design"
NONE_CELLS = {"—", "-", "none", ""}
SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)+"
SCREEN_LINE = re.compile(r"^\s*[-*]\s+(\[MVP\]\s+)?`(" + SLUG + r")`\s+—\s+(.+?)\s+—\s+(.+)$")
BACKTICK_SLUG = re.compile(r"`(" + SLUG + r")`")
HEALTH = re.compile(r"\b(health|fitness|medical|period|sleep|mental)\b", re.I)


def load_slugs(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    screens = data.get("screens", []) if isinstance(data, dict) else data
    return {s["slug"] for s in screens if isinstance(s, dict) and "slug" in s}


def sections(text):
    """Split into {heading text: body} for `## ` headings (level 2 only)."""
    out, name, buf = {}, None, []
    for line in text.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m and not line.startswith("###"):
            if name is not None:
                out[name] = "\n".join(buf)
            name, buf = m.group(1), []
        elif name is not None:
            buf.append(line)
    if name is not None:
        out[name] = "\n".join(buf)
    return out


def find(secs, title):
    for k, v in secs.items():
        if k == title or k.startswith(title + " ") or k.startswith(title + ":"):
            return v
    return None


def table_rows(body):
    rows = []
    for line in (body or "").splitlines():
        s = line.strip()
        if not s.startswith("|") or re.fullmatch(r"\|[\s:|-]+\|?", s):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        rows.append(cells)
    return rows[1:] if rows else []  # drop the header row


def asked_count(text, screens_arg=None):
    """(count the owner asked for, problem or None). From the plan line and/or --screens."""
    found = {int(n) for n in ASKED.findall(text)}
    if len(found) > 1:
        return None, f"mvp: the plan says 'Screens asked for' more than once with different counts {sorted(found)}"
    in_plan = found.pop() if found else None
    if in_plan is not None and screens_arg is not None and in_plan != screens_arg:
        return None, f"mvp: the brief asked for {screens_arg} screens but the plan says {in_plan}"
    return (screens_arg if screens_arg is not None else in_plan), None


def check(text, registry=None, screens_arg=None):
    problems = []
    asked, why = asked_count(text, screens_arg)
    if why:
        problems.append(why)
    secs = sections(text)
    for title in REQUIRED:
        if find(secs, title) is None:
            problems.append(f"sections: missing '## {title}'")
    phases = {k: v for k, v in secs.items() if re.match(r"Phase \d+\b", k)}
    if not phases:
        problems.append("sections: no '## Phase N: ...' headings")

    screens, mvp = [], []
    for body in phases.values():
        for line in body.splitlines():
            m = SCREEN_LINE.match(line)
            if m:
                screens.append(m.group(2))
                if m.group(1):
                    mvp.append(m.group(2))
                    lacking = [w for w in STATES if not re.search(r"\b" + w + r"\b", m.group(4), re.I)]
                    if lacking:
                        problems.append(f"states: `{m.group(2)}` spec does not name its {', '.join(lacking)} "
                                        f"state(s) (write 'States: empty …; loading …; error …')")
            elif re.match(r"^\s*[-*]\s+(\[MVP\]\s+)?`" + SLUG + "`", line):
                problems.append(f"screens: bad line format (need `slug` — Name — spec): {line.strip()[:70]}")
    dupes = sorted({s for s in screens if screens.count(s) > 1})
    if dupes:
        problems.append(f"screens: duplicate slugs {dupes}")
    prefixes = {s.split("-", 1)[0] for s in screens}
    if len(prefixes) > 1:
        problems.append(f"screens: more than one slug prefix {sorted(prefixes)}")
    listed = set(screens)

    tab_rows = table_rows(find(secs, "Bottom-nav tab map"))
    tiny = asked is not None and asked < TAB_MIN
    if not (tiny and not tab_rows) and not TAB_MIN <= len(tab_rows) <= TAB_MAX:
        problems.append(f"tabs: tab map has {len(tab_rows)} rows (need {TAB_MIN}-{TAB_MAX})")
    for row in tab_rows:
        shell = BACKTICK_SLUG.findall(" ".join(row))
        if not shell or shell[0] not in listed:
            problems.append(f"tabs: tab '{row[0]}' has no listed shell screen")

    if not screens:
        problems.append("screens: the plan lists 0 screens")
    if asked is not None:
        if asked < 1:
            problems.append("mvp: the brief asks for 0 screens")
        elif len(mvp) != asked:
            problems.append(f"mvp: {len(mvp)} screens marked [MVP] but the brief asked for {asked}")
    elif not MVP_MIN <= len(mvp) <= MVP_MAX:
        problems.append(f"mvp: {len(mvp)} screens marked [MVP] (need {MVP_MIN}-{MVP_MAX}, "
                        f"or the count the brief asked for)")
    mvp_list = BACKTICK_SLUG.findall(find(secs, "MVP") or "")
    if set(mvp_list) != set(mvp):
        missing, extra = sorted(set(mvp) - set(mvp_list)), sorted(set(mvp_list) - set(mvp))
        problems.append(f"mvp: MVP list does not match the [MVP] marks (missing {missing}, extra {extra})")

    roadmap = find(secs, "Roadmap") or ""
    groups = re.split(r"^###\s+", roadmap, flags=re.M)[1:]
    seen = []
    for g in groups:
        title = g.splitlines()[0].strip()
        if not re.match(r"Roadmap Phase \d+", title):
            problems.append(f"roadmap: group '{title[:40]}' must be titled 'Roadmap Phase N — ...'")
        if not re.search(r"^Why later:\s*\S", g, re.M):
            problems.append(f"roadmap: '{title[:40]}' has no 'Why later:' line")
        seen += BACKTICK_SLUG.findall(g)
    later = listed - set(mvp)
    if not groups and later:
        problems.append("roadmap: no '### Roadmap Phase N' groups")
    if sorted(set(s for s in seen if seen.count(s) > 1)):
        problems.append(f"roadmap: screens in more than one group {sorted(set(s for s in seen if seen.count(s) > 1))}")
    if later - set(seen):
        problems.append(f"roadmap: non-MVP screens missing from the roadmap {sorted(later - set(seen))}")
    if set(seen) & set(mvp):
        problems.append(f"roadmap: MVP screens also in the roadmap {sorted(set(seen) & set(mvp))}")
    if set(seen) - listed:
        problems.append(f"roadmap: unknown screens {sorted(set(seen) - listed)}")

    rows = table_rows(find(secs, "Modules needed"))
    row_slugs = []
    for row in rows:
        if len(row) < 4:
            problems.append(f"modules: row needs Screen | Modules | Kit screen | Covers UI: {'|'.join(row)[:60]}")
            continue
        screen = BACKTICK_SLUG.findall(row[0])
        row_slugs += screen[:1]
        mods = {m.strip() for m in row[1].split(",") if m.strip()}
        if not mods or mods - MODULES:
            problems.append(f"modules: unknown module(s) {sorted(mods - MODULES) or ['(empty)']} on {row[0]}")
        kit = BACKTICK_SLUG.findall(row[2])
        if not kit and row[2] not in NONE_CELLS:
            problems.append(f"modules: kit cell must be backticked slugs or — on {row[0]}")
        if kit and registry is None:
            problems.append(f"modules: kit slug on {row[0]} but no --registry to prove it")
        for k in kit if registry is not None else []:
            if k not in registry:
                problems.append(f"modules: kit slug `{k}` is not in the registry ({row[0]})")
        if row[3] not in COVERS:
            problems.append(f"modules: Covers UI must be Yes, Partly or No on {row[0]}")
        elif not kit and row[3] != "No":
            problems.append(f"modules: no kit slug, so Covers UI must be No on {row[0]}")
    if set(row_slugs) != set(mvp) or len(row_slugs) != len(set(row_slugs)):
        problems.append(f"modules: table must have one row per MVP screen "
                        f"(missing {sorted(set(mvp) - set(row_slugs))}, extra {sorted(set(row_slugs) - set(mvp))})")

    design = find(secs, "Design system")
    if design is not None:
        is_open = DESIGN_OPEN in design
        if not is_open and "**Source:**" not in design:
            problems.append(f"design: the Design system section needs a **Source:** line or '{DESIGN_OPEN}'")
        if is_open and re.search(r"#[0-9A-Fa-f]{6}\b", design):
            problems.append("design: section is OPEN but has a hex colour; colours come from /signal:design")
    if re.search(r"getdesign(@latest)?\s+add\b", text):
        problems.append("design: plan contains a getdesign command; use the owner's DESIGN.md")
    negated = re.compile(r"\b(no|not|never|don't|do not)\b", re.I)
    for perm, why in (("USE_FULL_SCREEN_INTENT", "only for calling and alarm-clock apps"),
                      ("USE_EXACT_ALARM", "only for alarm-clock and calendar apps")):
        if any(re.search(r"\b" + perm + r"\b", ln) and not negated.search(ln) for ln in text.splitlines()):
            problems.append(f"policy: plan requests {perm} ({why})")
    if any("SCHEDULE_EXACT_ALARM" in ln and not negated.search(ln) for ln in text.splitlines()):
        screen_specs = [ln for body in phases.values() for ln in body.splitlines() if SCREEN_LINE.match(ln)]
        if not any("SCHEDULE_EXACT_ALARM" in ln for ln in screen_specs):
            problems.append("policy: SCHEDULE_EXACT_ALARM needs the user's grant and an in-app reason screen "
                            "(a listed screen whose spec names SCHEDULE_EXACT_ALARM)")
    title = text.splitlines()[0] if text else ""
    concept = (find(secs, "Recipe facts") or "") + title
    if HEALTH.search(concept) and "health apps declaration" not in text.lower():
        problems.append("policy: health or fitness app without the Health apps declaration note")

    tally = re.search(r"Total:\s*(\d+)\s+screens.*?MVP:\s*(\d+)\s+screens", text, re.S)
    if not tally:
        problems.append("tally: no 'Total: N screens ... MVP: M screens' line")
    else:
        if int(tally.group(1)) != len(screens):
            problems.append(f"tally: says {tally.group(1)} screens, plan lists {len(screens)}")
        if int(tally.group(2)) != len(mvp):
            problems.append(f"tally: says MVP {tally.group(2)}, plan marks {len(mvp)}")
    return problems, {"screens": len(screens), "mvp": len(mvp), "roadmap_phases": len(groups),
                      "module_rows": len(rows), "asked": asked}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check an app-planner plan file")
    ap.add_argument("plan", nargs="?")
    ap.add_argument("--registry")
    ap.add_argument("--list-slugs", metavar="REGISTRY")
    ap.add_argument("--screens", type=int, metavar="N", help="the screen count the owner asked for in the brief")
    args = ap.parse_args(argv)
    if args.list_slugs:
        for slug in sorted(load_slugs(args.list_slugs)):
            print(slug)
        return 0
    if not args.plan:
        ap.error("give a plan file, or --list-slugs <registry.json>")
    with open(args.plan, encoding="utf-8") as fh:
        text = fh.read()
    registry = load_slugs(args.registry) if args.registry else None
    problems, counts = check(text, registry, args.screens)
    target = f"asked for {counts['asked']}" if counts["asked"] is not None else f"{MVP_MIN}-{MVP_MAX}"
    print(f"Plan: {counts['screens']} screens, {counts['mvp']} MVP ({target}), "
          f"{counts['roadmap_phases']} roadmap phases, {counts['module_rows']} module rows")
    for p in problems:
        print(f"  FAIL {p}")
    print("check_plan: PASSED" if not problems else f"check_plan: FAILED ({len(problems)} problem(s))")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
