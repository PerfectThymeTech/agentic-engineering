"""Reference cases for comparing full and focused convergence passes."""

import tempfile
import unittest
from pathlib import Path

from tooling.speckit.extensions.agentic.scripts.python import gates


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
