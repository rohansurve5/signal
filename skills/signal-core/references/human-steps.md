# Human steps

The owner does only what a person must do. Everything else, Claude does.

## Only a human can

- sign in to accounts and approve sign-ins (Play Console, store accounts, banks, payment providers, domain registrars);
- type or paste secrets into the place they belong (a terminal prompt, an `.env` file, a console form);
- pay, accept terms, or verify identity;
- hold the phone: install a build, tap through a screen, check how it looks and feels;
- make product decisions and approvals (scope card "yes", release go-ahead).

If Claude can do a step itself (run a command, edit a file, read a log), it must not hand that step to the owner.

## Format: one click at a time

- Number the steps. **One action per step.**
- Use the exact words on the screen, in bold: **Settings → Apps → Special app access**.
- After each important step, say what they should see: _"You should now see a green 'Saved' label."_
- No more than about 7 steps in one message. If there are more, stop at a natural point and ask them to reply.
- End with exactly what to send back: _"Reply 'done', or send a screenshot of what you see."_
- Use plain words. Explain any technical term in a few words, or drop it.

## Secrets

- Never ask the owner to paste a secret into the chat.
- Tell them where to put it instead: a terminal prompt, `.env.local`, or the hosting console's settings page.
- Confirm only that it exists (e.g. "the variable is set"). Never confirm its value.

## Phone settings

Any change to the owner's phone (developer options, USB debugging, installing from unknown sources, test accounts, notification permissions, battery optimisation, language or region) is reported **in the same message**:

- what to change, and why;
- how to undo it afterwards;
- and it is listed again under **Phone settings changed** in the Signal report.

## Example

> I need you for 3 steps on your phone to check the reminder screen.
>
> 1. Open the **Example app (test)** you installed earlier.
> 2. Tap **Customers**, then the first customer in the list.
> 3. Tap **Send reminder**. You should see a WhatsApp preview with the amount due.
>
> Phone settings: none changed.
> Reply "looks right", or tell me what you see instead.

Write the app's real name in the step. The example above is only a pattern.
