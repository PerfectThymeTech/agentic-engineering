#!/usr/bin/env python3
"""Install the arch-* skills where an agent can load them (stdlib only).

Usage:
  install-skills.py --target personal [--force] [--dry-run]
  install-skills.py --target project --dest PROJECT_DIR [--force] [--dry-run]
  install-skills.py --target DIR [--layout multi|single] [--force] [--dry-run]
  install-skills.py --uninstall --target personal|project|DIR [--dest PROJECT_DIR]

Targets:
  personal  ~/.copilot/skills/: personal skills for GitHub Copilot CLI and
            for GitHub Copilot in VS Code.
  project   PROJECT_DIR/.github/skills/: project skills for Copilot CLI and
            VS Code in that folder. Use a scratch test folder, not this
            repository: every Copilot session here would load them.
  DIR       Any folder, for example your OneDrive Documents/Cowork/skills/
            folder, which Cowork scans for hand-placed skills.

Each installed skill gets scripts/workbench.py and scripts/schemas.bundle.json.
The installer only writes arch-* folders (arch-workbench for the single
layout) and refuses to overwrite them without --force.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_packager():
    spec = importlib.util.spec_from_file_location("package_skills", HERE / "package-skills.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def target_dir(target: str, dest: str | None) -> Path:
    if target == "personal":
        return Path.home() / ".copilot" / "skills"
    if target == "project":
        if not dest:
            raise SystemExit("error: --target project needs --dest PROJECT_DIR")
        project = Path(dest).resolve()
        if (project / "tooling" / "speckit").is_dir() and (project / "cowork" / "architecture-workbench").is_dir():
            raise SystemExit("error: don't install into this repository; use a scratch test folder")
        return project / ".github" / "skills"
    return Path(target)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--target", required=True, help="personal, project, or a folder")
    parser.add_argument("--dest", help="project folder for --target project")
    parser.add_argument("--layout", choices=["multi", "single"], default="multi")
    parser.add_argument("--force", action="store_true", help="replace existing arch-* skill folders")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--uninstall", action="store_true")
    args = parser.parse_args(argv)
    packager = load_packager()
    destination = target_dir(args.target, args.dest)
    names = [f.name for f in packager.skill_folders()] if args.layout == "multi" else ["arch-workbench"]
    if args.uninstall:
        removed = []
        for name in [f.name for f in packager.skill_folders()] + ["arch-workbench"]:
            folder = destination / name
            if folder.is_dir():
                if not args.dry_run:
                    shutil.rmtree(folder)
                removed.append(str(folder))
        print(json.dumps({"removed": removed, "dryRun": args.dry_run}, indent=2))
        return 0
    problems = packager.check_all()
    if problems:
        print(json.dumps({"ok": False, "problems": problems}, indent=2))
        return 1
    existing = [n for n in names if (destination / n).exists()]
    if existing and not args.force:
        print(json.dumps({"ok": False, "error": "already installed; rerun with --force to replace",
                          "existing": [str(destination / n) for n in existing]}, indent=2))
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        if args.layout == "multi":
            packager.build_multi(out)
            source = out / "multi"
        else:
            packager.build_single(out)
            source = out / "single"
        installed = []
        for name in names:
            if args.dry_run:
                installed.append(str(destination / name))
                continue
            if (destination / name).exists():
                shutil.rmtree(destination / name)
            destination.mkdir(parents=True, exist_ok=True)
            shutil.copytree(source / name, destination / name)
            installed.append(str(destination / name))
    hint = ("Copilot CLI: run /skills reload, then /skills list. VS Code: open a new chat and type / to see the "
            "skills. Cowork: start a new conversation; skills load at session start.")
    print(json.dumps({"ok": True, "target": str(destination), "layout": args.layout, "installed": installed,
                      "dryRun": args.dry_run, "next": hint}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
