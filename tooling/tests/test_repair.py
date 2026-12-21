"""Offline replay of the pass-4 stop that leaves a confirmed CI repair with no way forward (#252).

These characterization tests pin today's safe refusals: routing evidence never grants a repair,
completes convergence or starts a writer. They avoid asserting the current status wording.
"""

import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tooling/ci"))

import auto_continue  # noqa: E402
import ci_recovery  # noqa: E402
from tooling.speckit.extensions.agentic.scripts.python import convergence, gates  # noqa: E402
from tooling.tests.test_convergence import final_assessment, gap, match  # noqa: E402

FEATURE = "042-demo"
GATES = """---
feature: 042-demo
issue: 42
awaiting: {awaiting}
clarify: passed
clarify_rounds: 1
plan: done
tasks: done
analyze: passed
analyze_passes: 6
accepted_risks: 0
approval: approved
approved_by: owner
implement: done
converge: in-progress
converge_passes: 4
converge_gap_passes: 3
review_rounds: 20
updated: 2026-12-20
---

# Gate ledger: 042-demo

## History

- 2026-12-18 — approved for implementation by @owner
- 2026-12-20 — convergence pass 4: next investigate, not eligible; an unrelated review gate failed, so no repair is authorized
"""
TASKS = "## Phase 1: Export\n- [X] T001 Keep convergence before any repair\n- [X] T002 Keep generated skills in sync\n"
ANSWERED = f"---\nfeature: {FEATURE}\ngate: analyze\nround: 6\nstatus: answered\n---\n\n## Q10: Implementation approval\n"
DEFECTS = (("test:formats", "convergence-before-repair", "T001"),
           ("test:filenames", "generated-skill-digest", "T002"))


def pass_four(*failed):
    """The final full comparison recorded as pass 4, with the named checks failing."""
    request = final_assessment()
    request["selection"].pop("history", None)
    request["ordinal"] = 4
    for result in request["results"].values():
        result["ordinal"] = 4
    for name in failed:
        request["results"][name]["outcome"] = "failure"
    return request


class PassFourDeadlockTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name) / "specs" / FEATURE
        self.dir.mkdir(parents=True)
        for name, text in (("spec.md", "# Spec\n"), ("tasks.md", TASKS), ("questions.md", ANSWERED)):
            (self.dir / name).write_text(text, encoding="utf-8")
        self.write_ledger("human")

    def write_ledger(self, awaiting):
        self.gates = GATES.format(awaiting=awaiting)
        (self.dir / "gates.md").write_text(self.gates, encoding="utf-8")

    def merge_check(self):
        out = StringIO()
        with redirect_stdout(out):
            code = gates.main(["check", "--feature-dir", str(self.dir), "--require", "merge"])
        return code, out.getvalue()

    def recovery(self):
        return ci_recovery.approved_feature(FEATURE, 42, "Closes #42", self.gates, TASKS, ANSWERED)

    def test_comparison_routes_failures_without_completing_convergence(self):
        unmapped = convergence.assess(pass_four("lint"))
        self.assertEqual((unmapped["next"], unmapped["eligible"]), ("investigate", False))

        request = pass_four(*(name for name, _, _ in DEFECTS))
        findings = [gap(name, outcome) for name, outcome, _ in DEFECTS]
        request["gaps"] = findings
        request["matches"] = [match(finding, task) for finding, (_, _, task) in zip(findings, DEFECTS)]
        routed = convergence.assess(request)
        self.assertEqual(routed["next"], "repair")
        self.assertCountEqual(routed["repairs"]["reopen"], ["T001", "T002"])
        self.assertEqual(routed["repairs"]["append"], [])
        self.assertFalse(routed["eligible"])

    def test_human_wait_has_no_open_question_and_blocks_completion(self):
        ledger = auto_continue.parse_ledger(self.gates, TASKS, ANSWERED)
        self.assertFalse(ledger["questions_open"])
        self.assertEqual((ledger["tasks_done"], ledger["tasks_total"]), (2, 2))
        code, output = self.merge_check()
        self.assertEqual(code, 1)
        self.assertIn("gate `converge` is `in-progress`", output)
        self.assertIn("awaiting human input", output)
        self.assertNotIn("open questions", output)

    def test_neither_relay_nor_recovery_starts_a_writer(self):
        ledger = auto_continue.parse_ledger(self.gates, TASKS, ANSWERED)
        self.assertEqual(auto_continue.waiting_reason(ledger), "the ledger waits on `human`")
        with self.assertRaises(ci_recovery.Ineligible) as error:
            self.recovery()
        self.assertEqual(error.exception.stop, ci_recovery.Stop.DESIGN)

    def test_clean_control_still_needs_full_convergence(self):
        self.write_ledger("agent")
        ledger = auto_continue.parse_ledger(self.gates, TASKS, ANSWERED)
        self.assertEqual(auto_continue.waiting_reason(ledger), "")
        self.assertEqual(self.recovery(), ("owner", True))
        code, output = self.merge_check()
        self.assertEqual(code, 1)
        self.assertIn("gate `converge` is `in-progress`", output)
        self.assertNotIn("awaiting human input", output)
        clean = convergence.assess(final_assessment())
        self.assertEqual((clean["next"], clean["eligible"]), ("eligible", True))


if __name__ == "__main__":
    unittest.main()
