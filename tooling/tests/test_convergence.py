"""Reference cases for comparing full and focused convergence passes."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tooling.speckit.extensions.agentic.scripts.python import convergence, gates


UNCHANGED = (
    "FR-002", "US2/AC1", "test:filenames",
    "SC-001", "plan:encoding", "constitution:III",
    "T001", "T002", "T003",
)
OBLIGATIONS = ("FR-001", "US1/AC1", "test:formats", *UNCHANGED)
REPAIR_SNAPSHOTS = (
    ("initial", ()),
    ("partial", ("csv",)),
    ("repaired", ("csv", "json")),
)
TASKS = """\
## Phase 1: Export
- [X] T001 Encode exports as UTF-8 per plan:encoding
- [X] T002 Preserve filenames per FR-002
## Phase 2: Convergence
- [X] T003 Preserve non-ASCII filenames per US2/AC1
"""


def initial_request():
    sources = {
        "requirements": ["FR-001", "FR-002"], "acceptance": ["US1/AC1", "US2/AC1"],
        "success": ["SC-001"], "plan": ["plan:encoding"], "constitution": ["constitution:III"],
        "tasks": ["T001", "T002", "T003"], "tests": ["test:formats", "test:filenames"],
    }
    inventory = {key: {"inputs": ["export.py"], "dependents": [], "checks": []}
                 for key in OBLIGATIONS}
    inventory["FR-001"]["dependents"] = ["US1/AC1"]
    inventory["US1/AC1"]["dependents"] = ["test:formats"]
    for key in sources["tests"]:
        inventory[key]["inputs"] = ["test_export.py"]
        inventory[key]["checks"] = [key]
    return {
        "operation": "select", "purpose": "initial",
        "snapshot": {
            "feature": "042-exports", "approval": "a" * 40, "head": "b" * 40,
            "base": "c" * 40, "tree": "d" * 40,
            "inputs": {name: str(i) * 64 for i, name in enumerate(
                ("spec", "plan", "tasks", "constitution", "implementation", "tests", "config"), 1)},
        },
        "sources": sources, "inventory": inventory, "checks": [*sources["tests"], "lint"],
    }


class ConvergenceInputTest(unittest.TestCase):
    def test_initial_selects_every_obligation_and_check_once(self):
        request = initial_request()
        result = convergence.select(request)
        self.assertEqual(result["type"], "full")
        self.assertIn("initial", result["reason"])
        self.assertCountEqual(result["selected"], OBLIGATIONS)
        self.assertEqual(result["omitted"], [])
        self.assertCountEqual(result["checks"], request["checks"])
        self.assertEqual(request, initial_request())

    def test_snapshot_requires_exact_revisions_and_all_input_versions(self):
        for field in initial_request()["snapshot"]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                request = initial_request()
                del request["snapshot"][field]
                convergence.select(request)
        for field in initial_request()["snapshot"]["inputs"]:
            with self.subTest(input=field), self.assertRaises(ValueError):
                request = initial_request()
                request["snapshot"]["inputs"][field] = "unknown"
                convergence.select(request)
        for field, value in (("tree", "HEAD"), ("head", True), ("base", "abc123"),
                             ("approval", None), ("feature", " ")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                request = initial_request()
                request["snapshot"][field] = value
                convergence.select(request)

    def test_inventory_must_match_every_independently_listed_source(self):
        for category in initial_request()["sources"]:
            with self.subTest(category=category), self.assertRaises(ValueError):
                request = initial_request()
                del request["sources"][category]
                convergence.select(request)
        for key in OBLIGATIONS:
            with self.subTest(key=key), self.assertRaises(ValueError):
                request = initial_request()
                del request["inventory"][key]
                convergence.select(request)

    def test_test_obligations_must_identify_applicable_checks(self):
        request = initial_request()
        request["inventory"]["test:formats"]["checks"] = []
        request["checks"].remove("test:formats")
        with self.assertRaises(ValueError):
            convergence.select(request)

    def test_duplicate_unknown_or_malformed_references_are_rejected(self):
        for field, value in (("inputs", []), ("inputs", [False]), ("inputs", ["a", "a"]),
                             ("dependents", ["FR-999"]), ("dependents", ["T001", "T001"]),
                             ("checks", ["unknown"]), ("checks", "lint")):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                request = initial_request()
                request["inventory"]["FR-001"][field] = value
                convergence.select(request)
        for tasks in ([], ["T001", "T002"], ["T001", "T002", "T003", "T003"],
                      ["T001", "T002", "T003", "FR-001"]):
            with self.subTest(tasks=tasks), self.assertRaises(ValueError):
                request = initial_request()
                request["sources"]["tasks"] = tasks
                convergence.select(request)

    def run_cli(self, payload, cwd):
        return subprocess.run([sys.executable, convergence.__file__], input=payload,
                              cwd=cwd, capture_output=True, timeout=5)

    def test_cli_treats_input_references_as_data(self):
        request = initial_request()
        request["inventory"]["T003"]["inputs"] = ["$(touch private-marker)"]
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_cli(json.dumps(request).encode(), tmp)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), convergence.select(request))
            self.assertNotIn(b"private-marker", result.stdout)
            self.assertEqual(result.stderr, b"")
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_cli_rejects_invalid_input_without_echoing_it(self):
        valid = json.dumps(initial_request()).encode()
        with tempfile.TemporaryDirectory() as tmp:
            for payload in (b'{"private":', b"\xff", b"[]", valid + valid,
                            valid.replace(b'"head":', b'"head":"private","head":'),
                            valid.replace(b'"initial"', b'"private"'),
                            valid.replace(b'"select"', b'"private"'),
                            valid.replace(b'"lint"', b'"lint","lint"'),
                            valid.replace(b'"lint"', b'{"private":1}'),
                            valid.replace(b'"inventory":', b'"private":true,"inventory":')):
                with self.subTest(payload=payload[:40]):
                    result = self.run_cli(payload, tmp)
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, b"")
                    self.assertIn(b"Invalid", result.stderr)
                    self.assertNotIn(b"private", result.stderr)
            self.assertEqual(list(Path(tmp).iterdir()), [])


def observe(formats, keys):
    """Only the format requirement, its consumer and its test vary across repairs."""
    results = {}
    for key in keys:
        if key == "FR-001":
            results[key] = {"csv", "json"}.issubset(formats)
        elif key == "US1/AC1":
            results[key] = "csv" in formats
        elif key == "test:formats":
            results[key] = "json" in formats
        elif key in UNCHANGED:
            results[key] = True
        else:
            raise KeyError(key)
    return results


class ConvergenceBaselineTest(unittest.TestCase):
    def test_full_comparison_after_each_repair(self):
        self.assertEqual(len(OBLIGATIONS), 12)
        self.assertEqual(len(set(OBLIGATIONS)), 12)
        passes = {revision: observe(formats, OBLIGATIONS) for revision, formats in REPAIR_SNAPSHOTS}
        self.assertEqual(sum(len(results) for results in passes.values()), 36)
        self.assertEqual(
            {revision: {key for key, passed in results.items() if not passed}
             for revision, results in passes.items()},
            {"initial": {"FR-001", "US1/AC1", "test:formats"},
             "partial": {"FR-001", "test:formats"},
             "repaired": set()},
        )

    def test_unknown_obligation_is_not_a_pass(self):
        with self.assertRaises(KeyError):
            observe(("csv", "json"), ["FR-999"])

    def test_original_and_follow_up_tasks_use_ordinary_progress(self):
        with tempfile.TemporaryDirectory() as tmp:
            feature = Path(tmp) / "specs" / "042-exports"
            feature.mkdir(parents=True)
            tasks = feature / "tasks.md"
            tasks.write_text(TASKS.replace("[X]", "[ ]"), encoding="utf-8")
            progress = gates.task_progress(feature)
            self.assertEqual((progress["total"], progress["scope"]), (3, ["T001", "T002"]))

            tasks.write_text(TASKS.replace("[X] T003", "[ ] T003"), encoding="utf-8")
            progress = gates.task_progress(feature)
            self.assertEqual((progress["done"], progress["phase"], progress["scope"]),
                             (2, "Phase 2: Convergence", ["T003"]))

            tasks.write_text(TASKS, encoding="utf-8")
            progress = gates.task_progress(feature)
            self.assertEqual((progress["done"], progress["scope"]), (3, []))
