# Scope card

Before a bigger change, show the owner exactly what will happen, then wait for "yes". The owner should never be surprised by a diff.

## When it is required

- The change will touch **more than 3 files**, not counting generated files and lock files; or
- it changes a **database schema**, a **migration**, stored data formats, or security rules; or
- it adds a **new dependency**, service or permission; or
- a quick fix has grown past its first estimate.

## What goes in it

Use `templates/scope-card.md`. Keep it on one screen.

1. **Goal**: one sentence in the owner's words.
2. **Files**: each file to create, change or delete, with one line on why.
3. **Modules touched**: which parts of the app (screens, services, database, server).
4. **Behaviour change**: what the user will see before and after. Write "none visible" if that's true.
5. **Data and schema**: tables or fields added or changed, the migration, and what happens to existing data. Say how to roll back.
6. **Risks**: what could break, and who would notice.
7. **Not in this change**: what you are deliberately leaving out.
8. **How it will be proven**: the exact tests and commands, and any owner check on the phone.
9. **Size**: rough lines changed, and how it splits into commits (aim for 100–300 lines each).

## How to present it

- Put the card in the message, not in a file. A file is only for long cards that the owner asks to keep.
- End with one clear question: _"OK to go ahead? (yes / change something / no)"_
- Write no project code before the answer. Reading and research are fine.

**When the pasted step already lists the full scope, that is the yes.** The owner (or the Planner's
step they pasted) has already named the files, screens or setup items. Don't ask again. Build it,
and put the scope card in the Signal report so the owner sees what the step covered. Ask only
for anything beyond the listed scope, with an updated card that marks the extra items.

## After "yes"

- Build what the card says. Put the card's goal in the first commit's message body.
- **If the scope grows** (another file, another table, a new package), stop and show an updated card with the change marked. Don't treat the first yes as covering the extra work.
- In the Signal report, under Risks, say whether the work matched the card. Scope creep is listed even when it was approved.

## A small example

> **Goal:** Show the paid date on each invoice.
> **Files:** `lib/features/invoices/data/invoice_table.dart` (new column) · `.../invoice_repository.dart` (save/read it) · `.../invoice_detail_screen.dart` (show it) · `test/.../invoice_repository_test.dart` (new tests) · migration step v7→v8
> **Behaviour:** paid invoices show "Paid on 3 Nov"; unpaid ones show nothing new.
> **Data:** new nullable column `paid_at`; existing rows stay null; schema 7 → 8; rollback = previous build ignores the column.
> **Risks:** migration on phones with old data. **Not in this change:** filtering by paid date.
> **Proof:** migration test from a v7 database with 3 invoices; repository tests; widget test of the detail screen; `./verify`.
> **Size:** about 180 lines, 2 commits.
> OK to go ahead?
