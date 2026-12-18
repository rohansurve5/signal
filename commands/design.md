---
description: Signal design step (after the plan, before the build) - picks a DESIGN.md, turns it into a Flutter DESIGN.md and writes design notes for every MVP screen.
argument-hint: "[plan file] [app folder]"
---

# Signal design

Read `${CLAUDE_PLUGIN_ROOT}/skills/app-designer/SKILL.md` and follow it exactly, in this chat.

Arguments: $ARGUMENTS

- The first argument is the plan file. If it is empty, look for one plan file under `app-plans/` in the
  current folder. If there is none, or more than one, ask which plan to use and stop.
- The second argument is the app folder. If it is empty, use the current folder.

Design files go into the app folder only. Never write a design file inside this plugin.
