# Signal

**Signal is my own set of Claude Code skills. It builds real apps, tests its own work, never says
"done" without proof, and puts security first.**

Made by Rohan Surve · [YouTube](https://www.youtube.com/@rohanbuildslive) · [rohansurve.in](https://rohansurve.in)

> Tested on macOS. Windows: not tested yet.

## Install

You don't need the Terminal. Open Claude Code, paste this one message, and press Enter:

```
Set up my laptop with Signal. Do all of this in this chat, one step at a time:
1. Run: claude plugin marketplace add rohansurve5/signal
   (if it says the marketplace is already added, carry on)
2. Run: claude plugin install signal@signal
3. Run: claude plugin list --json and find the "installPath" of signal@signal.
4. Read skills/setup/SKILL.md inside that folder and follow it now, in this same chat. Do not ask me to type /reload-plugins or to open a new chat.
Talk to me in simple Hindi.
```

Claude will ask for permission a few times. Click **Yes** each time.

## What happens next

Right after the install, Signal checks your laptop in the same chat:

1. A screen opens in your browser with a ✓ or ✗ next to everything an Android app needs: Git,
   Flutter, Node (for the design list), Android Studio, the Android SDK, Java, and a phone or a virtual phone.
2. Signal installs what is missing (Flutter, Node, Android Studio, a virtual phone). It asks you first
   before it accepts any licence or terms.
3. Claude talks to you in the language you write in: Marathi, Hindi or English (the line "Talk to me
   in simple Hindi" picks Hindi). The screen uses the same language. When every row is ✓, it shows
   **"सब तैयार है"** ("all ready").

To run the check again later, type `/signal:setup` in Claude Code.

## The 4 commands

Open a new Claude Code chat after the install, then type:

| Command                       | What it does                                                                                                   |
| ----------------------------- | -------------------------------------------------------------------------------------------------------------- |
| `/signal:start <your idea>`   | Rewrites your rough idea as a Signal brief and shows it. After your yes: plan → design → build one step → scan. |
| `/signal:design`              | After the plan: suggests 2–3 looks from getdesign.md (or uses your own DESIGN.md), turns your pick into a Flutter design and writes design notes for every launch screen. |
| `/signal:setup`               | Checks your laptop for Flutter + Android and installs what is missing, after your click.                     |
| `/signal:scan`                | Free basic scan, read-only: flutter analyze, flutter test, the quality bar and a secrets check.              |

## What's inside

- **Planner** helps you research an idea, list every feature, lock decisions and turn the plan
  into step-by-step prompts. It runs in Claude.ai (see below).
- **Builder** builds the app in Claude Code, one step at a time, and shows proof (tests, commands,
  screenshots) before it calls anything finished. Flutter apps for Android now. Web apps come later.
- **The 3-branch rule.** Every new project gets three branches: `development` (daily work), `uat`
  (what you test) and `production` (what users get). Work only moves forward: development → uat →
  production. Skipped steps, force pushes and deletes are blocked.
- **The dashboard.** A single page in your project (`signal/dashboard.html`). Double-click it to see
  what works, what is proven and what is waiting on you.

**Signal Secure:** the full security audit is separate and paid. The free basic scan above is included here. See [rohansurve.in](https://rohansurve.in).

## Use the Planner in Claude.ai

1. Download [signal-planner.zip](https://github.com/rohansurve5/signal/raw/main/planner/signal-planner.zip). Don't unzip it.
2. In Claude.ai, open **Plugins**, click **Add → Upload plugin**, and choose the ZIP. Click **Upload**.
   (Skills need code execution. Turn it on in Claude.ai settings if Claude asks.)
3. Start a new chat and say: "Use Signal Planner. My app idea is …"

## For developers

Run `./verify` to check this repo. It runs the skill checker, the privacy scan and every test.
Turn on the pre-push check once per clone with `git config core.hooksPath .githooks`.

| Path               | What it is                                                     |
| ------------------ | -------------------------------------------------------------- |
| `skills/`          | The Claude Code skills: core rules, Flutter, setup, app planner, app designer, basic scan |
| `commands/`        | The 4 commands: start, design, setup, scan                     |
| `planner/`         | The Claude.ai Planner skill and its ZIP                        |
| `tools/`           | The skill checker, privacy scan, `verify` runner, ZIP builder   |
| `tests/`           | Unit tests and routing cases                                   |
| `signal/`          | This repo's own dashboard (Signal builds Signal)               |

## Credits

Ideas were shaped by public work from Addy Osmani (agent-skills), Matt Pocock (skills), Jesse
Vincent (Superpowers) and the Birdview project. No text was copied: every file here is original.

MIT licence.
