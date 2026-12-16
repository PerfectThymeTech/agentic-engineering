#!/usr/bin/env python3
"""Prepare golden projects and evaluate real cycle runs against them (stdlib only).

Usage:
  run-golden.py list
  run-golden.py prepare NAME --to DIR [--stage onboarded|seeded] [--work PRIVATE_DIR]
  run-golden.py expect NAME --root ARCHITECTURE      # beforeCycle: what workbench.py computes
  run-golden.py evaluate NAME --root ARCHITECTURE [--cycle C001]
  run-golden.py evaluate NAME --root IDLE_BASE --draft OUTPUT --user NAME

prepare   builds tests/golden-projects/NAME as DIR/<slug>/Architecture. Use
          --stage onboarded (sources only) to run a real cycle with the skills,
          and the default --stage seeded for the state the deterministic tests use.
expect    compares workbench.py's mode, maturity, readiness, allowed depth, and
          review checks on a prepared tree with expected.json's beforeCycle.
evaluate  runs expected.json's afterCycle checks on a tree after a real cycle (the
          skills ran in Cowork, Copilot CLI, or VS Code). It checks the
          deterministic outcomes; score the quality with tests/evaluation-rubric.md.
          With --draft, replace the commit check by PC preflight and a disposable
          import. A pending tree alone is not a verified transfer.

Exit code 0 when every check passes, 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import golden  # noqa: E402


def prepare(name: str, destination: Path, stage: str, work: str | None) -> Path:
    """Prove private staging on a local fixture before creating a synced test record."""
    wb = golden.wb
    if not work:
        if wb._in_sync_folder(destination.resolve()):
            raise wb.WorkbenchError("OneDrive preparation requires --work outside sync")
        return golden.build(name, destination, stage)
    target = (destination / golden.read(name, "seed.json")["init"]["slug"] / "Architecture").resolve()
    local = wb.Project(Path(work))
    wb._check_work_location(wb.Project(target), local)
    if target.exists() or local.root.exists():
        raise FileExistsError(17, "choose fresh record and work folders", str(target if target.exists() else work))
    parent = wb._check_staging_path(local.root)
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        source = wb.Project(golden.build(name, Path(tmp), stage))
        manifest = source.require_manifest()
        manifest["locations"].update(localPath=str(target), sharepointRoot=target.as_uri())
        readiness = wb.evaluate_readiness(source, manifest)
        manifest["state"]["readiness"] = readiness["readiness"]
        manifest["onboarding"]["readinessChecks"] = readiness["checks"]
        source.save_manifest(manifest)
        wb.render_all(source)
        with wb._stage(source, local, "Test Operator", False, wb.next_id(source, "C"), preview=True) as staged:
            wb._ready(staged)
            if not wb.validate_tree(staged)["ok"] or not wb.lint_tree(staged)["ok"]:
                raise wb.WorkbenchError("prepared record failed local schema or lint checks; nothing copied")
        shutil.copytree(source.root, target)
    return target


def expect(name: str, root: Path) -> dict:
    """Compare workbench.py's view of a prepared tree with beforeCycle. The review
    outcome is computed on a temporary copy after recording the deterministic checks,
    as if arch-review ran; the tree itself isn't changed."""
    wb = golden.wb
    expected = golden.read(name, "expected.json")["beforeCycle"]
    project = wb.Project(root)
    mode = wb.select_mode(project)
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "Architecture"
        shutil.copytree(root, copy)
        reviewed = wb.Project(copy)
        wb.record_checks(reviewed, wb.deterministic_checks(reviewed))
        outcome = wb.review_outcome(reviewed)["outcome"]
    actual = {
        "mode": mode["mode"], "rule": mode.get("rule"), "sparse": mode.get("sparse"),
        "maturity": wb.compute_maturity(project)["maturity"],
        "readiness": project.require_manifest()["state"]["readiness"],
        "reviewOutcome": outcome,
        "allowedDepth": {t: wb.level_str(a) if (a := wb.allowed_level(project, t, bool(mode.get("sparse"))))
                         is not None else "closed" for t in expected.get("allowedDepth", {})},
        "findings": sorted([{"check": f["checkId"], "type": f["type"], "route": f["suggestedRoute"]}
                            for f in wb.deterministic_checks(project)], key=lambda f: (f["check"], f["type"])),
    }
    mismatches = {}
    for key, value in expected.items():
        if key == "findings":
            want = sorted(value, key=lambda f: (f["check"], f["type"]))
            if want != actual["findings"]:
                mismatches[key] = {"expected": want, "actual": actual["findings"]}
        elif actual.get(key) != value:
            mismatches[key] = {"expected": value, "actual": actual.get(key)}
    return {"golden": name, "ok": not mismatches, "actual": actual, "mismatches": mismatches}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    p = sub.add_parser("prepare")
    p.add_argument("name", choices=golden.NAMES)
    p.add_argument("--to", required=True)
    p.add_argument("--work", help="fresh, private local work path for a staging rehearsal; required for OneDrive")
    p.add_argument("--stage", choices=["onboarded", "seeded"], default="seeded")
    for command in ("expect", "evaluate"):
        p = sub.add_parser(command)
        p.add_argument("name", choices=golden.NAMES)
        p.add_argument("--root", required=True)
        if command == "evaluate":
            p.add_argument("--cycle")
            p.add_argument("--draft", help="exact draft output to evaluate against the idle --root test base")
            p.add_argument("--user", help="named operator for private draft evaluation")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if args.command == "list":
        for name in golden.NAMES:
            print(f"{name}: {golden.read(name, 'expected.json')['scenario']}")
        return 0
    if args.command == "prepare":
        try:
            root = prepare(args.name, Path(args.to), args.stage, args.work)
        except FileExistsError as exc:
            parser.error(f"{exc.filename} already exists. Choose a fresh run/scenario directory with --to.")
        except (golden.wb.WorkbenchError, OSError) as exc:
            parser.error(f"preparation failed: {exc}; do not use an incomplete destination")
        print(json.dumps({"golden": args.name, "stage": args.stage, "root": str(root),
                          "next": f"Run a cycle on this record, then: run-golden.py evaluate {args.name} --root {root}"},
                         indent=2))
        return 0
    if args.command == "expect":
        result = expect(args.name, Path(args.root))
    elif args.draft:
        if args.cycle or not args.user:
            parser.error("--draft requires --user and resolves its own cycle; omit --cycle")
        result = golden.evaluate_draft(args.name, Path(args.root), Path(args.draft), args.user)
    else:
        if args.user:
            parser.error("--user is only for --draft")
        result = golden.evaluate(args.name, Path(args.root), args.cycle)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
