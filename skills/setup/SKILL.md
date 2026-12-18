---
name: setup
description: Laptop check for Flutter + Android (Git, Flutter, Node, Studio, SDK, licences, Java, emulator, phone) on a ✓ / ✗ screen in Marathi, Hindi or English; accepts licences after the student's click.
argument-hint: "[owner]"
license: MIT
---

# Signal Setup: laptop check, licence card, Flutter install

The student has never coded. They pasted one message, and it ran this skill. It shows the truth about
the laptop as ✓ / ✗ rows. It may change only two things: the Android SDK licences (only after the
student clicks **"मी accept करतो"** (hi: "मैं accept करता हूँ", en: "I accept") on the card and says yes in chat), and Flutter on a Mac
(`~/develop/flutter` + one marked PATH block, decision D6), and Node on a Mac (`~/develop/node`, the
same way). Other installs come later (see
`docs/setup/SETUP-PLAN.md` in the Signal repo).

## Language: the one the student writes in

Reply in the language of the student's own message (the install message): **Marathi (`mr`)**,
**Hindi (`hi`)** or **English (`en`)**. If the message names one ("Talk to me in simple Hindi"), use
that. Otherwise: the language most of their words are in; Hinglish counts as Hindi. Pass it once as `--lang` (step 2); `scripts/lang.py` saves it, so every
script and the screen remember it.
The quoted chat lines below are the Marathi; say them in the student's language (table at the end).

- **Marathi:** use the English word people say: install, download, स्टेप, लाइन, permission, accept
  (not बसवणे, पायरी, ओळी, परवानगी, मान्य).
- **Hindi:** simple everyday Hindi, same idea: install, download, स्टेप, लाइन, permission, accept
  (not स्थापित, चरण, पंक्ति, अनुमति, स्वीकार). "आप" form.
- **English:** short, plain sentences. Tool names stay in English in all three.

## Hard rules

1. **Read-only, except the licence, Flutter and Android Studio steps below.** Never install anything else, update,
   delete, move, or change other settings. Never run `sudo`. Never ask for, type, or store a password. If the student offers one,
   say: "पासवर्ड मला कधीच सांगू नका." ("Never tell me your password.")
2. **Licences: never without the click.** Never pass `--student-accepted` on your own. Never answer
   "y" to a licence yourself. Only `scripts/licences.py accept` may, and only for the ids on the card.
3. **No new paid services, no Homebrew.** Only official downloads: the Flutter zip, the Android Studio .dmg and
   the command-line tools zip, each checked against its published SHA-256.
4. **Report only what the script found.** Don't guess a version. Don't turn ✗ into ✓.
5. **Windows checks are not tested yet.** On Windows, say so in one plain line.
6. **Android Studio: never without the terms click.** Never pass `--student-accepted-terms` on your own.

## Steps

1. **First, before anything else**, say in chat (these two lines exactly):
   - "Claude काही वेळा permission मागेल. प्रत्येक वेळी Yes दाबा."
   - On a Mac: "Mac वर popup आला तर Install दाबा. मग इथे परत या." (Apple's command-line tools
     pop-up on a fresh Mac. **Not tested yet**: no fresh Mac to try it on.)

2. Run the check (Python 3 standard library; a few seconds, the licence row up to ~1 min):

   ```
   python3 "<this skill's folder>/scripts/check_laptop.py" --open --lang <mr|hi|en>
   ```

   On Windows use `python` or `py -3` (not tested). Add `--owner` **only** if the person said this is
   the course owner's or teacher's laptop (then low disk space is a warning, not a stop). The
   argument `owner` (`/signal:setup owner`) means the same.

   **Read as a file (the one-message flow).** The student's message installs the plugin and tells
   Claude to read this file in the same chat, without `/reload-plugins`. Then "this skill's folder"
   is the plugin's `installPath` (from `claude plugin list --json`) + `/skills/setup`. Follow these
   steps exactly as if the skill had been called.

   `scripts/check_laptop.py` writes `setup-check.json` and `setup-check.js` (+ one text file per
   pending licence under `licences/`) into the `signal-setup` folder in the home folder, copies the
   screen `templates/setup-screen.html` there, and opens it in the browser. The screen shows the
   permission card first, then the licence card (if any), then the rows.

3. If Python is missing, say in the student's language that the check needs Python 3, and stop. Don't install it.

3b. **Phone question (once).** If `setup-check.json` has `"ask": ["phone"]`, the screen shows "तुमच्याकडे
   Android phone आहे का?". Ask the same once in chat and wait. On a clear yes run the check again with
   `--phone yes` (disk gate 14 GB: Android 8 + Flutter 4 + download 2); on a clear no, `--phone no`
   (22 GB, emulator). The answer is saved in `choices.json`; don't ask again.

4. Explain the result **in the student's language**, simple and short:
   - One line: how many are ✓ ready, ! need a look, ✗ missing.
   - One line for each ✗ and ! row: the row's own reason from the script.
   - If everything is ✓: "सगळं तयार आहे." (hi: "सब तैयार है." en: "All ready.")

5. **Licence card** (only when the `licences` row is ✗ and has `pending` ids in `setup-check.json`):
   1. Say: "Screen वर Android licences चं card आहे. Licence वाचा आणि 'मी accept करतो' दाबा."
   2. Ask **once**: "card वर accept केलं का? (हो / नाही)" and **stop: wait for the student's reply.**
   3. Only if the reply is clearly yes (हो / हाँ / yes / accept केलं / accept किया), run:

      ```
      python3 "<this skill's folder>/scripts/licences.py" accept --student-accepted --ids <pending ids, comma-separated>
      ```

      Use exactly the `pending` ids from `setup-check.json`, nothing else. `scripts/licences.py` runs
      `flutter doctor --android-licenses` and answers "y" only to those ids; every other prompt gets "n".
      It refuses (and runs nothing) without `--student-accepted`, or for an id that was not on the card.

   4. Any other reply, or no reply: do nothing. Say: "ठीक आहे, licences नंतर accept करता येतील."
   5. After accepting, run the check again (step 2). Tell the student the licences row in one line
      (✗ → ✓, or what is still missing).

6. **Flutter install** (Mac only, when the `flutter` row is ✗):
   1. Say: "Flutter install करतोय… screen वर progress दिसेल. थोडा वेळ लागेल."
   2. Run (it takes minutes: download ~2 GB, unzip, first run):

      ```
      python3 "<this skill's folder>/scripts/install_flutter.py"
      ```

      On the owner's laptop only, put `SIGNAL_OWNER=1 ` in front (same rule as `--owner`). `scripts/install_flutter.py`
      downloads the official stable zip for the Mac's chip from Flutter's release list, checks its
      SHA-256, unzips into `~/develop/flutter`, adds one marked PATH block to the shell settings file
      (backup first, never twice), runs `flutter --version` once, and re-runs the check. The screen
      shows each stage. Big downloads go through `scripts/downloads.py`: a cut connection continues
      from the saved bytes (6 tries, waits 5–120 s), a rerun tomorrow continues too, the Mac stays awake only while it downloads (`caffeinate`), and each failure
      is written to `~/signal-setup/logs/downloads.log`.
   3. Exit 0: tell the student in the same message (D6), in their language:
      "Flutter install झालं ✓. मी तुमच्या `~/.zprofile` मध्ये Flutter ची एक लाइन जोडली (आधी backup
      घेतला). नवीन Terminal मध्ये flutter चालेल. Undo: `python3 "<this skill's folder>/scripts/install_flutter.py" --undo`"
   4. Exit 4 (`~/develop/flutter` already there): show the path and ask what to do. Change nothing.
   5. Exit 2 or 3: say the script's message (already in the student's language) (space in the path, unknown shell, download or
      checksum problem) and stop. Never try another way (no Homebrew, no sudo). After a download
      problem, running the same command again continues the download; read the log before guessing why.

6b. **Node install** (Mac only, when the `node` row is ✗ or says too old). Node runs the design list
   in `/signal:design` (`npx getdesign@latest list`). Never with Homebrew, the .pkg or sudo.
   1. Say: "Node install करतोय… screen वर progress दिसेल."
   2. Run `python3 "<this skill's folder>/scripts/install_node.py"`. `scripts/install_node.py` fetches about 50 MB: the newest LTS
      .tar.gz from nodejs.org, SHA-256 checked against its SHASUMS256.txt, unpacked into
      `~/develop/node`, one marked PATH block, `node --version` once, then the check again).
   3. Exit 0: tell the student in the same message: "Node install झालं ✓. `~/.zprofile` मध्ये Node ची
      एक लाइन जोडली (आधी backup घेतला). Undo: `python3 ~/signal-setup/install_node.py --undo`"
   4. Exit 4 (`~/develop/node` already there): show the path and ask. Exit 2/3: say its message, stop.
   5. A Node that is already on the Mac and is 18 or newer is ✓: never install a second one.

7. **Android Studio** (Mac only, when the `studio` row is ✗):
   1. Say: "Screen वर Android Studio च्या अटींचं card आहे. अटी वाचा आणि 'मी accept करतो' दाबा."
   2. Ask **once**: "card वर accept केलं का? (हो / नाही)" and **wait**. Anything but a clear yes: do nothing.
   3. On हो, say "Android Studio install करतोय… (1.5 GB, थोडा वेळ लागेल)" and run:

      ```
      python3 "<this skill's folder>/scripts/install_studio.py" install --student-accepted-terms
      ```

      `scripts/install_studio.py` downloads the official .dmg for the Mac's chip from
      developer.android.com/studio, checks its SHA-256 from the same page, copies Android Studio into
      Applications (or `~/Applications` if this user can't write `/Applications`: never a password),
      checks the app's code signature, then deletes the .dmg. Exit 4: Android Studio is already there,
      change nothing. Exit 2/3: say its message and stop.
   4. Run `python3 "<this skill's folder>/scripts/install_studio.py" open-wizard`. Say: "Android Studio
      उघडलं. Screen वरचं card एका वेळी एक click सांगेल. सगळं झालं की इथे 'झालं' लिहा." If macOS asks
      "Open?" or for a password, the student does it in that macOS window; Claude never types it.
   5. Wait for the student's "झालं". Then run
      `python3 "<this skill's folder>/scripts/install_studio.py" after-wizard` (adds the official
      command-line tools if missing, then re-checks). Exit 6: the SDK isn't there yet; ask whether the
      wizard finished, and run it again later.
   6. Tell the student the Android Studio, Android SDK and Command-line Tools rows in one line.

8. **Last step: a phone or a virtual phone** (after Android Studio, the SDK and the licences are ✓):
   - **Phone path** (`choices.json` says `"phone": "yes"`): the emulator rows show "गरज नाही". The screen
     shows the phone cards one at a time (Settings → About phone → Build number 7 taps → Developer
     options → USB debugging → cable → Allow). Say: "Screen वरचे phone चे cards एका वेळी एक करा. झालं की
     इथे 'झालं' लिहा." Wait for "झालं", then run the check again. The **Phone connected** row reads
     `adb devices -l`. If it is ✗, say its reason (another cable, unlock, tap Allow again) and wait again.
   - **Emulator path** (no phone): say "Virtual phone install करतोय (2–3 GB, थोडा वेळ लागेल)…" and run

     ```
     python3 "<this skill's folder>/scripts/setup_device.py" emulator
     ```

     `scripts/setup_device.py` picks the system image from `sdkmanager --list` for the installed
     platform and the Mac's chip, installs it with the emulator, creates `student_phone` (never
     overwrites one), starts it and waits until Android has fully started. Exit 7: licences first
     (the licence card). Exit 2/3: say its message and stop.

9. **Final check:** run `python3 "<this skill's folder>/scripts/check_laptop.py" --doctor --open`. When
   nothing is ✗, the screen shows **"सगळं तयार आहे"** with the `flutter doctor` Android lines. Say
   "सगळं तयार आहे ✓" and, in one line, phone or virtual phone. If something is still ✗, say which row.

## Rows (fixed order)

| id       | What                                      | ✓ when                                                                             |
| -------- | ----------------------------------------- | ---------------------------------------------------------------------------------- |
| os       | macOS 13+ / Windows 10 1809+              | version is new enough                                                              |
| cpu      | Apple chip / x64 (Windows ARM = ✗)        | supported by Android Studio                                                        |
| disk     | free space                                | ≥ 22 GB: Android 16 + Flutter 4 + download 2 (owner: below that is a warning)                                           |
| ram      | memory                                    | ≥ 16 GB (8–16 GB = warning, below 8 = ✗)                                           |
| git      | Git (Mac: Xcode command-line tools first) | runs and shows a version                                                           |
| flutter  | Flutter SDK                               | found and on PATH; version read from its version file                              |
| node     | Node.js (for the design list)             | `node --version` is 18 or newer, on PATH                                           |
| studio   | Android Studio                            | the app is installed                                                               |
| sdk      | Android SDK                               | a platform and platform-tools exist                                                |
| cmdline  | Command-line Tools                        | `cmdline-tools/latest/bin/sdkmanager` exists                                       |
| licences | Android licences                          | all accepted. Listed by `licences.py` list mode, which answers "n" to every prompt |
| java     | Java                                      | the JetBrains Runtime bundled with Android Studio                                  |
| accel    | emulator acceleration                     | `emulator -accel-check` succeeds                                                   |
| avd      | a virtual phone                           | at least one AVD exists (phone path: गरज नाही) |
| phone | Phone connected (phone path only) | `adb devices -l` shows the phone as `device` |
| signal   | Signal itself                             | the `signal` plugin is installed and enabled                              |

## Ending

End with the Signal report only if the owner asked for one. For a student, the summary in their
language plus the open screen is the whole answer.

## The fixed chat lines in Hindi and English

| Marathi (in the steps) | Hindi | English |
| --- | --- | --- |
| Claude काही वेळा permission मागेल. प्रत्येक वेळी Yes दाबा. | Claude कुछ बार permission माँगेगा. हर बार Yes दबाएँ. | Claude will ask for permission a few times. Click Yes each time. |
| Mac वर popup आला तर Install दाबा. मग इथे परत या. | Mac पर popup आए तो Install दबाएँ. फिर यहाँ वापस आएँ. | If a Mac pop-up appears, click Install. Then come back here. |
| पासवर्ड मला कधीच सांगू नका. | पासवर्ड मुझे कभी मत बताइए. | Never tell me your password. |
| तुमच्याकडे Android phone आहे का? | क्या आपके पास Android phone है? | Do you have an Android phone? |
| card वर accept केलं का? (हो / नाही) | card पर accept किया? (हाँ / नहीं) | Did you click accept on the card? (yes / no) |
| ठीक आहे, licences नंतर accept करता येतील. | ठीक है, licences बाद में accept कर सकते हैं. | OK, you can accept the licences later. |
| … install करतोय… थोडा वेळ लागेल. | … install कर रहा हूँ… थोड़ा समय लगेगा. | Installing …. This takes a while. |
| … install झालं ✓. … एक लाइन जोडली (आधी backup घेतला). | … install हो गया ✓. … एक लाइन जोड़ी (पहले backup लिया). | … is installed ✓. I added one line to … (backup first). |
| सगळं झालं की इथे 'झालं' लिहा. | सब हो जाए तो यहाँ 'हो गया' लिखें. | When it is all done, type 'done' here. |
| सगळं तयार आहे ✓ | सब तैयार है ✓ | All ready ✓ |
