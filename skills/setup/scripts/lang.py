#!/usr/bin/env python3
"""Signal setup: the student's language (Marathi, Hindi or English) for every message and the screen.

Claude reads the language of the student's own message and passes it once: `check_laptop.py --lang hi`.
That saves `"lang"` in ~/signal-setup/choices.json, so every later script (Flutter, Node, Android Studio,
virtual phone) and the screen speak the same language without being told again.

Order: the SIGNAL_LANG environment variable, then choices.json, then English.

Word rule for Marathi and Hindi: use the English word people say (install, download, स्टेप, लाइन,
permission, accept), never a formal word (बसवणे, पायरी, अनुमति, स्वीकार). Tool names stay in English.

Use:  from lang import T;  T("Marathi text", "Hindi text", "English text")
Python standard library only.
"""

import json
import os

LANGS = ("mr", "hi", "en")
DEFAULT = "en"
_forced = None


def choices_file(out_dir=None):
    return os.path.join(out_dir or os.path.join(os.path.expanduser("~"), "signal-setup"), "choices.json")


def set_lang(code):
    """Use this language for the rest of this run (check_laptop.py --lang)."""
    global _forced
    _forced = code if code in LANGS else None


def current(out_dir=None):
    if _forced:
        return _forced
    env = os.environ.get("SIGNAL_LANG", "")
    if env in LANGS:
        return env
    try:
        with open(choices_file(out_dir), encoding="utf-8") as fh:
            saved = json.load(fh).get("lang")
        if saved in LANGS:
            return saved
    except (OSError, ValueError, AttributeError):
        pass
    return DEFAULT


def T(mr, hi, en):
    """The text in the student's language."""
    return {"mr": mr, "hi": hi, "en": en}[current()]
