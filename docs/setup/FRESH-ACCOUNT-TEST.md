# Fresh Mac account test: checklist

Goal: run the whole student setup once on a new, empty macOS user account, exactly as a student would,
and capture what the fake-home tests can't prove. About 1–2 hours, mostly waiting for downloads.

## Before you start (by hand, on your own account)

1. **System Settings → Users & Groups → Add User.** Type: **Standard** (not Administrator), so we see
   what a student without admin rights sees. Name without a space (e.g. `signaltest`). macOS asks for
   _your_ password here: that is you, not Claude.
2. Free disk: at least **22 GB** (emulator path) or **14 GB** (phone path). Check in → About This Mac
   → Storage.
3. **Signal for the test account (the repo is private until launch day).** Before you log out, in your
   own account, a read-only copy of the plugin goes to `/Users/Shared/signal-by-rohan`, the macOS folder
   every user on this Mac can read. No GitHub login, no public repo. Claude makes it from the committed
   `setup-check` branch:

   ```
   rm -rf /Users/Shared/signal-by-rohan && mkdir /Users/Shared/signal-by-rohan
   git -C "<the Signal repo>" archive setup-check | tar -x -C /Users/Shared/signal-by-rohan
   chmod -R a+rX,go-w /Users/Shared/signal-by-rohan
   ```

   The test account only reads it: Claude Code copies the plugin into the test user's own `~/.claude`.

4. Log out, log in as the new user. Connect to the internet.
5. Install Claude Code for this user the way a student would (https://code.claude.com/docs/en/setup),
   then log in to your Claude account.
## The run (as the student)

1. Open Claude Code. Paste **this message** (the README message, with the shared copy as the source).
   Don't type anything else unless the screen or chat asks.

   ```
   Set up my laptop with Signal. Do all of this in this chat, one step at a time:
   1. Run: claude plugin marketplace add /Users/Shared/signal-by-rohan
      (if it says the marketplace is already added, carry on)
   2. Run: claude plugin install signal-by-rohan@signal-by-rohan
   3. Run: claude plugin list --json and find the "installPath" of signal-by-rohan@signal-by-rohan.
   4. Read skills/setup/SKILL.md inside that folder and follow it now, in this same chat. Do not ask me to type /reload-plugins or to open a new chat.
   Talk to me in simple Marathi.
   ```

2. Press **Yes** whenever Claude asks for permission.
3. Do every card on the screen, one at a time: the Apple command-line tools pop-up (if it comes), the
   phone question, the licence card, the Android Studio terms card, the Setup Wizard cards, and then
   either the phone cards (do one run with your Android phone) or the virtual phone.
4. Stop when the screen says **"सगळं तयार आहे"**, or when something is stuck.

## Screenshots to take (Cmd + Shift + 4, then Space, click the window)

| #   | When                | What                                                                                                  |
| --- | ------------------- | ----------------------------------------------------------------------------------------------------- |
| 1   | Right after pasting | The first card ("permission … Yes दाबा") and the first Claude reply                                   |
| 2   | If it appears       | Apple's "install command line developer tools" pop-up                                                 |
| 3   | First check         | The ✓ / ✗ list, with the phone question card                                                          |
| 4   | Android Studio      | Any macOS window while copying (password? "Open?"); where it landed (/Applications or ~/Applications) |
| 5   | Setup Wizard        | **Every** wizard screen, in order (these replace our guessed cards)                                   |
| 6   | Licences            | The licence card, and whether the wizard already accepted some                                        |
| 7   | Phone path          | Each phone screen you tap (About phone, Build number, Developer options, the Allow pop-up)            |
| 8   | Emulator path       | The virtual phone window after it starts                                                              |
| 9   | The end             | "सगळं तयार आहे" with the flutter doctor lines                                                         |

## Paste back to Claude (in your own account)

- The screenshots (or the folder they're in).
- The whole chat from the test account (select all → copy), or say where it stopped.
- The file `~/signal-setup/setup-check.json` from the test account.
- Time taken, and anything that confused you as a "student".
- Free disk before and after (to check the 14 / 22 GB numbers).

## After the test

- Your own account is untouched. To remove everything: log out, then in your account **System
  Settings → Users & Groups → delete `signaltest`** (choose "Delete the home folder"). That removes the
  test user's Flutter, SDK, virtual phone and files. Android Studio in `/Applications` (if it landed
  there) stays: drag it to the Trash if you don't want it. Remove the shared copy too: drag
  `/Users/Shared/signal-by-rohan` to the Trash (Finder → Go → Go to Folder…).
