#!/usr/bin/env python3
"""Validate the Signal plugin and its skills. Adapted from an earlier skill packager of the owner's.

Checks:
  plugin    .claude-plugin/plugin.json is valid, named signal, version matches CHANGELOG
  skill     SKILL.md frontmatter (spec rules: name = folder, lowercase-hyphen, <= 64 chars, no reserved
            words, description 1-200 chars, no XML tags, known fields only); SKILL.md under 300 lines
  files     every `references/...`, `templates/...`, `scripts/...` path named in any skill .md exists;
            every reference file is named in SKILL.md (no orphans); references stay under 200 lines
  templates CLAUDE.md template <= 150 lines and has no status section
  dashboard template page needs no network; dogfood copy matches the template; data files are valid
  hygiene   no junk files; hooks and verify are executable
  privacy   tools/privacy_scan.py is clean
Usage: python3 tools/validate.py [--root DIR]      Exit 0 = all checks pass.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import sys

SKILL_MAX_LINES = 300
REFERENCE_MAX_LINES = 200
CLAUDE_TEMPLATE_MAX_LINES = 150
DESCRIPTION_MAX = 200
PLUGIN_NAME = "signal"
ALLOWED_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools",
                  "argument-hint", "disable-model-invocation"}
JUNK = re.compile(r"(__pycache__|\.pyc$|\.DS_Store$|\.swp$|~$|(^|/)\._)")
PATH_REF = re.compile(r"`((?:references|templates|scripts)/[A-Za-z0-9_./-]+)`")


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def line_count(text):
    return text.count("\n") + (0 if text.endswith("\n") else 1)


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None
    out = {}
    for line in m.group(1).splitlines():
        mm = re.match(r"^([a-zA-Z_-]+):\s*(.*)$", line)
        if mm:
            out[mm.group(1)] = mm.group(2).strip().strip('"').strip("'")
    return out


def check_plugin(root):
    problems = []
    path = os.path.join(root, ".claude-plugin", "plugin.json")
    try:
        manifest = json.loads(read(path))
    except (OSError, ValueError) as exc:
        return [f"plugin.json unreadable: {exc}"]
    if manifest.get("name") != PLUGIN_NAME:
        problems.append(f"plugin name must be '{PLUGIN_NAME}'")
    version = manifest.get("version", "")
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        problems.append(f"plugin version '{version}' is not semver x.y.z")
    try:
        top = re.search(r"^## \[(\d+\.\d+\.\d+)\]", read(os.path.join(root, "CHANGELOG.md")), re.M)
    except OSError:
        top = None
    if not top or top.group(1) != version:
        problems.append(f"CHANGELOG top version ({top.group(1) if top else 'none'}) != plugin.json ({version})")
    return problems


def check_skill(skill_dir):
    problems = []
    folder = os.path.basename(skill_dir)
    path = os.path.join(skill_dir, "SKILL.md")
    if not os.path.exists(path):
        return [f"missing {folder}/SKILL.md"]
    text = read(path)
    fm = frontmatter(text)
    if fm is None:
        return [f"{folder}/SKILL.md does not start with YAML frontmatter"]
    name, desc = fm.get("name", ""), fm.get("description", "")
    if name != folder:
        problems.append(f"name '{name}' must match folder '{folder}'")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        problems.append("name: lowercase letters, digits and single hyphens only, max 64")
    if re.search(r"anthropic|claude", name):
        problems.append("name must not contain reserved words")
    if not desc:
        problems.append("description is empty")
    if len(desc) > DESCRIPTION_MAX:
        problems.append(f"description is {len(desc)} chars (keep <= {DESCRIPTION_MAX})")
    if re.search(r"<[^>]+>", name + desc):
        problems.append("no XML tags in name/description")
    extra = set(fm) - ALLOWED_FIELDS
    if extra:
        problems.append(f"frontmatter fields not allowed: {sorted(extra)}")
    lines = line_count(text)
    if lines >= SKILL_MAX_LINES:
        problems.append(f"{folder}/SKILL.md has {lines} lines (keep under {SKILL_MAX_LINES})")
    return problems


def skill_markdown(skill_dir):
    for base, _, names in os.walk(skill_dir):
        for n in names:
            if n.endswith(".md"):
                yield os.path.join(base, n)


def check_files(skill_dir):
    problems = []
    folder = os.path.basename(skill_dir)
    mentioned_anywhere = set()
    for md in skill_markdown(skill_dir):
        for ref in sorted(set(PATH_REF.findall(read(md)))):
            mentioned_anywhere.add(ref)
            if not os.path.exists(os.path.join(skill_dir, ref)):
                problems.append(f"{os.path.relpath(md, skill_dir)} names missing file {ref}")
    skill_text = read(os.path.join(skill_dir, "SKILL.md"))
    ref_dir = os.path.join(skill_dir, "references")
    for n in sorted(os.listdir(ref_dir)) if os.path.isdir(ref_dir) else []:
        rel = f"references/{n}"
        if f"`{rel}`" not in skill_text:
            problems.append(f"{folder}: {rel} is never named in SKILL.md (orphan)")
        lines = line_count(read(os.path.join(ref_dir, n)))
        if lines > REFERENCE_MAX_LINES:
            problems.append(f"{folder}: {rel} has {lines} lines (keep <= {REFERENCE_MAX_LINES})")
    for sub in ("templates", "scripts"):
        base = os.path.join(skill_dir, sub)
        for dirpath, _, names in os.walk(base):
            for n in names:
                rel = os.path.relpath(os.path.join(dirpath, n), skill_dir).replace(os.sep, "/")
                if JUNK.search(rel):
                    continue
                if rel not in mentioned_anywhere:
                    problems.append(f"{folder}: {rel} is never named in any skill file (orphan)")
    return problems


def check_templates(skill_dir):
    problems = []
    path = os.path.join(skill_dir, "templates", "CLAUDE.md")
    if os.path.exists(path):
        text = read(path)
        if line_count(text) > CLAUDE_TEMPLATE_MAX_LINES:
            problems.append(f"templates/CLAUDE.md has {line_count(text)} lines (keep <= {CLAUDE_TEMPLATE_MAX_LINES})")
        if re.search(r"^#+ .*\bstatus\b", text, re.I | re.M):
            problems.append("templates/CLAUDE.md must not have a status section (status lives in the dashboard)")
    return problems


def check_dashboard(root, skill_dir):
    problems = []
    tpl = os.path.join(skill_dir, "templates", "dashboard.html")
    if not os.path.exists(tpl):
        return problems
    html = read(tpl)
    if re.search(r"(src|href)\s*=\s*[\"']?(https?:)?//|url\(\s*[\"']?https?:|@import|fetch\(", html):
        problems.append("templates/dashboard.html must not load anything from the network")
    copy = os.path.join(root, "signal", "dashboard.html")
    if os.path.exists(copy) and read(copy) != html:
        problems.append("signal/dashboard.html differs from the template (copy the template again)")
    ud = load_module(os.path.join(skill_dir, "scripts", "update_dashboard.py"), "update_dashboard_v")
    for data in (os.path.join(skill_dir, "templates", "signal-data.js"), os.path.join(root, "signal", "signal-data.js")):
        if os.path.exists(data):
            try:
                bad = ud.problems(ud.load(data))
            except ValueError as exc:
                bad = [f"cannot be read: {exc}"]
            problems += [f"{os.path.relpath(data, root)}: {b}" for b in bad]
    return problems


def check_hygiene(root):
    problems = []
    pv = load_module(os.path.join(root, "tools", "privacy_scan.py"), "privacy_scan_v")
    for rel in pv.candidate_files(root):
        if JUNK.search(rel):
            problems.append(f"junk file would be committed: {rel}")
    scripts = ["verify", ".githooks/pre-push"]
    for base, _, names in os.walk(os.path.join(root, "skills")):
        for n in names:
            p = os.path.join(base, n)
            if "/templates" in p.replace(os.sep, "/") and not JUNK.search(n):
                with open(p, "rb") as fh:
                    if fh.read(2) == b"#!":
                        scripts.append(os.path.relpath(p, root))
    for rel in scripts:
        p = os.path.join(root, rel)
        if os.path.exists(p) and not os.access(p, os.X_OK):
            problems.append(f"{rel} must be executable (chmod +x)")
    hook, tpl = os.path.join(root, ".githooks", "pre-push"), os.path.join(root, "skills", "signal-core", "templates", "pre-push")
    if os.path.exists(hook) and os.path.exists(tpl) and read(hook) != read(tpl):
        problems.append(".githooks/pre-push differs from templates/pre-push (Signal must use its own gate)")
    # This repo's rules live in .claude/CLAUDE.md: the repo root is also the plugin root, and a CLAUDE.md
    # there is not loaded by plugins (claude plugin validate --strict warns). Claude Code still reads it.
    if os.path.exists(os.path.join(root, ".claude-plugin", "plugin.json")) and os.path.exists(os.path.join(root, "CLAUDE.md")):
        problems.append("CLAUDE.md at the plugin root: move it to .claude/CLAUDE.md")
    for rel in ("CLAUDE.md", ".claude/CLAUDE.md"):
        claude = os.path.join(root, rel)
        if not os.path.exists(claude):
            continue
        text = read(claude)
        if line_count(text) > CLAUDE_TEMPLATE_MAX_LINES:
            problems.append(f"{rel} has {line_count(text)} lines (keep <= {CLAUDE_TEMPLATE_MAX_LINES})")
        if re.search(r"^#+ .*\bstatus\b", text, re.I | re.M):
            problems.append(f"{rel} must not have a status section")
    return problems


def check_privacy(root):
    pv = load_module(os.path.join(root, "tools", "privacy_scan.py"), "privacy_scan_v2")
    return [f"privacy: {rel}:{no}: {label}" for rel, no, label in pv.scan(root)]


def run(root):
    skills_root = os.path.join(root, "skills")
    skill_dirs = sorted(os.path.join(skills_root, d) for d in os.listdir(skills_root)
                        if os.path.isdir(os.path.join(skills_root, d))) if os.path.isdir(skills_root) else []
    results = [("plugin manifest", check_plugin(root))]
    if not skill_dirs:
        results.append(("skills", ["no skills found under skills/"]))
    for sd in skill_dirs:
        name = os.path.basename(sd)
        results.append((f"{name}: frontmatter + size", check_skill(sd)))
        if os.path.exists(os.path.join(sd, "SKILL.md")):
            results.append((f"{name}: referenced files", check_files(sd)))
        results.append((f"{name}: templates", check_templates(sd)))
        results.append((f"{name}: dashboard", check_dashboard(root, sd)))
    results.append(("repo hygiene", check_hygiene(root)))
    results.append(("privacy scan", check_privacy(root)))
    return results


def main(argv=None):
    ap = argparse.ArgumentParser(description="Validate the Signal plugin")
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    args = ap.parse_args(argv)
    results = run(args.root)
    failed = 0
    for label, problems in results:
        print(f"  {'OK  ' if not problems else 'FAIL'} {label}")
        for p in problems:
            print(f"         - {p}")
        failed += bool(problems)
    print(f"Validator: {len(results) - failed}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
