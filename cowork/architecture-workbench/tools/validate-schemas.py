#!/usr/bin/env python3
"""Validate an Architecture tree's state files against the workbench schemas (stdlib only).

Thin wrapper around `workbench.py validate`, plus a self-check of the schema
files themselves.

Usage:
  validate-schemas.py --root ARCHITECTURE [FILE ...]
  validate-schemas.py --self-check

--root checks the manifest, every register (items by ID prefix), every
cycle.json, review.json, and stored result envelope. Extra FILE arguments are
checked as result envelopes. --self-check loads every schema, resolves every
$ref, and validates the examples from the implementation design (§8) that
the schemas must accept.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_workbench():
    spec = importlib.util.spec_from_file_location("workbench", HERE / "workbench.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _refs(node, found):
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "$ref":
                found.append(value)
            else:
                _refs(value, found)
    elif isinstance(node, list):
        for value in node:
            _refs(value, found)


# Examples from the implementation design (§8.4–§8.10), adapted only where the
# design shows a placeholder ("a | b") instead of a value.
DESIGN_EXAMPLES = [
    ("evidence", None, {
        "id": "EVD-012", "sourceId": "SRC-004", "sourceType": "transcript", "sourceTitle": "Working Session 1",
        "sourceDate": "2026-11-20", "speakerOrAuthor": "Customer architect",
        "statement": "Approvals for payment actions must remain in the existing banking portal.",
        "statementType": "constraint", "topics": ["TOP-actions", "TOP-security"], "confidence": "high",
        "freshness": "current", "supersededBy": None, "conflictsWith": []}),
    ("assumption", None, {
        "id": "ASM-004", "statement": "Users are already licensed for Microsoft 365 Copilot.",
        "origin": "user-free-text", "validationQuestion": "Q-022", "impactIfWrong": "high",
        "status": "unvalidated"}),
    ("assumption", "risk", {
        "id": "RSK-003", "description": "Delegated auth for long-running process may not be supported",
        "likelihood": "medium", "impact": "high", "mitigation": "SPK-001", "owner": "", "status": "open"}),
    ("driver", None, {
        "id": "DRV-002", "type": "business-goal", "statement": "Single experience for servicing users in Teams",
        "priority": "must"}),
    ("quality-scenario", None, {
        "id": "QAS-005", "quality": "availability", "source": "Servicing user", "stimulus": "Primary region outage",
        "environment": "Business hours", "artifact": "Agent experience layer",
        "response": "Service continues in secondary region", "measure": "RTO <= 4h, RPO <= 15min",
        "status": "draft", "drivers": ["DRV-002"]}),
    ("option", "decisionPoint", {
        "id": "DP-004", "title": "Hosting model for experience layer", "blockedBy": ["Q-017"],
        "criteria": ["QAS-005", "DRV-003", "cost", "operability", "time-to-MVP"],
        "options": ["OPT-010", "OPT-011", "OPT-012"],
        "recommendation": {"option": "OPT-011", "conditional": True, "conditions": ["Q-017 answered <= 4h"]},
        "status": "open", "adr": None}),
    ("finding", None, {
        "id": "F-031", "cycle": "C004", "type": "DIAGRAM_ADR_MISMATCH", "severity": "major",
        "dimension": "consistency",
        "description": "ADR-005 selects Azure Container Apps but DIA-003 still shows App Service.",
        "evidence": ["ADR-005", "DIA-003"], "affectedArtifacts": ["DIA-003"],
        "consequence": "Customer may review outdated hosting design.", "suggestedRoute": "arch-visualize",
        "suggestedQuestion": None, "disposition": "open", "dispositionBy": None, "dispositionNote": None,
        "firstSeen": "C004", "lastSeen": "C004"}),
    ("result-envelope", None, {
        "skill": "arch-review", "version": "1.0.0", "cycle": "C004", "status": "ok",
        "summary": "3 findings, 1 blocking", "writes": [{"path": "08-Reviews/C004/review.json", "op": "create"}],
        "stateChanges": [{"entity": "F-031", "op": "create"}], "routes": [{"finding": "F-031", "to": "arch-visualize"}],
        "userPrompts": [], "errors": []}),
]


def self_check(wb) -> int:
    store = wb.Schemas()
    problems = []
    names = sorted(store.docs)
    for name in names:
        refs: list[str] = []
        _refs(store.docs[name], refs)
        for ref in refs:
            try:
                store._resolve(ref, name)
            except (KeyError, wb.WorkbenchError) as exc:
                problems.append(f"{name}: unresolvable $ref {ref} ({exc})")
    for schema, definition, example in DESIGN_EXAMPLES:
        for error in store.validate(example, schema, definition):
            problems.append(f"design example {example.get('id', schema)}: {error}")
    print(json.dumps({"schemas": names, "ok": not problems, "problems": problems}, indent=2))
    return 0 if not problems else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root")
    parser.add_argument("--self-check", action="store_true")
    parser.add_argument("files", nargs="*")
    args = parser.parse_args(argv)
    wb = load_workbench()
    if args.self_check:
        return self_check(wb)
    if not args.root:
        parser.error("--root is required unless you run --self-check")
    return wb.main(["validate", "--root", args.root, *args.files])


if __name__ == "__main__":
    sys.exit(main())
