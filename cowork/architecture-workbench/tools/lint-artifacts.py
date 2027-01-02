#!/usr/bin/env python3
"""Lint architecture artifacts and the skills themselves (stdlib only).

Usage:
  lint-artifacts.py --root ARCHITECTURE     # a project tree (record or working copy)
  lint-artifacts.py --skills                # the arch-* skills in this repository

--root wraps `workbench.py lint`: IDs and references, the six-choice
contract, exactly three options per decision point, criteria before options,
ADR sections and named deciders, diagram legends and status markers, opt-in
rules for spikes and demos, excluded sources, and START-HERE links (CT-13).

--skills checks every skill against the Agent Skills format and the Cowork
upload limits (see package-skills.py), including CT-14 (no dependency on
Copilot Chat).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, HERE / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--root")
    group.add_argument("--skills", action="store_true")
    args = parser.parse_args(argv)
    if args.skills:
        problems = load("package_skills", "package-skills.py").check_all()
        print(json.dumps({"ok": not problems, "problems": problems}, indent=2))
        return 0 if not problems else 1
    return load("workbench", "workbench.py").main(["lint", "--root", args.root])


if __name__ == "__main__":
    sys.exit(main())
