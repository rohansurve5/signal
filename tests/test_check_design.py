"""check_design.py (app-designer): a good design passes, and each rule fails on a design that breaks it."""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest

from helpers import ROOT, load, write

cd = load("skills/app-designer/scripts/check_design.py", "check_design")
SCRIPT = os.path.join(ROOT, "skills", "app-designer", "scripts", "check_design.py")

LIGHT = {"primary": "#1F4FD1", "onPrimary": "#FFFFFF", "secondary": "#5B3CC4", "onSecondary": "#FFFFFF",
         "surface": "#FAFAFA", "onSurface": "#171717", "onSurfaceVariant": "#4D4D4D", "outline": "#8F8F8F",
         "outlineVariant": "#EBEBEB", "error": "#C50000", "onError": "#FFFFFF"}
DARK = {"primary": "#8FB0FF", "onPrimary": "#0A1A40", "secondary": "#C7B8FF", "onSecondary": "#1E1240",
        "surface": "#141414", "onSurface": "#F2F2F2", "onSurfaceVariant": "#BDBDBD", "outline": "#7A7A7A",
        "outlineVariant": "#2E2E2E", "error": "#FF8A80", "onError": "#3B0000"}
PLAN = "# Plan\n\n## Phase 1: Core\n\n- [MVP] `demo-home-main` — Home — the count.\n- `demo-later-x` — Later — x.\n"
SCREENS = ("| Screen | Layout | Tokens used | States | Widgets |\n|---|---|---|---|---|\n"
           "| `demo-home-main` | number, two buttons | surface, primary | empty: zero; loading: none; "
           "error: message + Retry | FilledButton |\n")


def design(themes="[light, dark]", light=None, dark=None, attribution=True, name="Demo counter look",
           body="## The look\nCalm and clear, taken from the source file.\n", **over):
    def block(roles):
        return "\n".join(f'    {k}: "{v}"' for k, v in roles.items())
    lines = ["---", f"name: {name}", "version: 1", over.get("platform", "platform: flutter")]
    if attribution:
        lines += ["analyzedBy: getdesign.md", 'source: "https://getdesign.md/design-md/exampleco"',
                  over.get("license", 'license: "getdesign.md License — https://getdesign.md/license"'),
                  "# Third-party analysis, not affiliated with Exampleco. Keep the analyzedBy, source and "
                  "license lines when copying or sharing this file."]
    lines += [f"themes: {themes}", "colorScheme:", "  light:", block(light or LIGHT), "  dark:", block(dark or DARK),
              "textTheme:", "  displaySmall: 32/700/1.2", "  headlineMedium: 26/600/1.25", "  titleLarge: 20/600/1.3",
              "  titleMedium: 16/600/1.4", f"  bodyLarge: {over.get('body_size', '16')}/400/1.5",
              "  bodyMedium: 14/400/1.45", "  labelLarge: 15/500/1.3",
              over.get("font", "font: {family: Inter, licence: OFL, rupee: yes}"),
              "spacing: [4, 8, 12, 16, 24, 32]", "radius: {sm: 6, md: 12, lg: 16, pill: 999}",
              over.get("touch", "touch: {min: 48}"), "---", "", body]
    return "\n".join(lines)


class CheckDesign(unittest.TestCase):
    def expect(self, text, fragment, screens=SCREENS, plan=PLAN):
        found = cd.check(text, screens, plan)
        self.assertTrue(any(fragment in p for p in found), f"expected '{fragment}' in {found}")

    def test_good_design_passes(self):
        self.assertEqual(cd.check(design(), SCREENS, PLAN), [])

    def test_own_design_without_attribution_passes(self):
        self.assertEqual(cd.check(design(attribution=False), SCREENS, PLAN), [])

    def test_no_front_matter_fails(self):
        self.expect("# just text", "no front matter")

    def test_not_flutter_fails(self):
        self.expect(design(platform="platform: web"), "platform: flutter")

    def test_changed_license_line_fails(self):
        self.expect(design(license='license: "free"'), "license:")

    def test_missing_comment_fails(self):
        text = "\n".join(ln for ln in design().splitlines() if not ln.startswith("# Third-party"))
        self.expect(text, "not affiliated with")

    def test_brand_in_name_fails(self):
        self.expect(design(name="Exampleco design system"), "brand: 'Exampleco'")

    def test_brand_in_body_fails(self):
        self.expect(design(body="Official Exampleco style."), "brand: 'Exampleco'")

    def test_brand_in_screens_fails(self):
        self.expect(design(), "appears in screens.md", screens=SCREENS + "Looks like Exampleco.\n")

    def test_missing_role_fails(self):
        light = dict(LIGHT)
        del light["onSurface"]
        self.expect(design(light=light), "light needs #RRGGBB for onSurface")

    def test_low_contrast_fails(self):
        self.expect(design(light=dict(LIGHT, onPrimary="#7FA0FF")), "onPrimary on primary")

    def test_dark_theme_is_checked(self):
        self.expect(design(dark=dict(DARK, onSurface="#333333")), "dark onSurface on surface")

    def test_small_body_text_fails(self):
        self.expect(design(body_size="12"), "bodyLarge is 12 sp")

    def test_paid_font_fails(self):
        self.expect(design(font="font: {family: Brandfont, licence: paid, rupee: yes}"), "licence must be OFL")

    def test_rupee_unchecked_fails(self):
        self.expect(design(font="font: {family: Inter, licence: OFL, rupee: no}"), "rupee: yes")

    def test_small_touch_fails(self):
        self.expect(design(touch="touch: {min: 40}"), "touch.min must be 48")

    def test_missing_screen_row_fails(self):
        self.expect(design(), "no row for MVP screen", screens="| Screen | Layout |\n|---|---|\n")

    def test_screen_without_states_fails(self):
        self.expect(design(), "empty, loading and error", screens=SCREENS.replace("loading: none; ", ""))

    def test_extra_screen_row_fails(self):
        extra = SCREENS + "| `demo-later-x` | x | surface | empty; loading; error | Card |\n"
        self.expect(design(), "not [MVP]", screens=extra)

    def test_plugin_folder_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, ".claude-plugin/plugin.json", "{}")
            found = cd.check(design(), SCREENS, PLAN, tmp)
        self.assertTrue(any("place:" in p for p in found), found)

    def test_cli_passes_and_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, "design/DESIGN.md", design())
            write(tmp, "design/screens.md", SCREENS)
            plan = write(tmp, "plan.md", PLAN)
            ok = subprocess.run([sys.executable, SCRIPT, tmp, "--plan", plan], capture_output=True, text=True)
            self.assertEqual(ok.returncode, 0, ok.stdout)
            self.assertIn("check_design: PASSED", ok.stdout)
            write(tmp, "design/DESIGN.md", design(touch="touch: {min: 30}"))
            bad = subprocess.run([sys.executable, SCRIPT, tmp, "--plan", plan], capture_output=True, text=True)
            self.assertEqual(bad.returncode, 1)
            self.assertIn("FAILED", bad.stdout)


if __name__ == "__main__":
    unittest.main()
