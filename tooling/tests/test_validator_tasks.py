"""Contract checks for validator-aware prompts and their task examples."""

import re
import tempfile
import unittest
from pathlib import Path

from tooling.tests.test_gates import gates, sdd_gates


PRESET = Path(__file__).resolve().parents[1] / "speckit/presets/agentic-sdd"


def wrapper(command):
    manifest = (PRESET / "preset.yml").read_text(encoding="utf-8")
    entry = manifest.split(f'name: "speckit.{command}"', 1)[1].split('- type:', 1)[0]
    if 'strategy: "wrap"' not in entry:
        raise AssertionError(f"{command} needs guidance before the core procedure")
    source = (PRESET / entry.split('file: "', 1)[1].split('"', 1)[0]).read_text(encoding="utf-8")
    before, after = source.split("{CORE_TEMPLATE}")
    return before, after


class TaskGenerationTest(unittest.TestCase):
    def test_generation_rules_precede_core_and_ledger_resets_follow_it(self):
        before, after = wrapper("tasks")
        rules = " ".join(before.split())
        for rule in ("Project checks", "Do not run discovered commands", "one pushed commit per task",
                     "diagram and its index entry", "citation and its registration", "setting and its revalidation row",
                     "tests first within the same task", "expected failure", "restores green",
                     "expected outcome", "concrete manual check"):
            with self.subTest(rule=rule):
                self.assertIn(rule, rules)
        for reset in ("analyze=pending approval=pending approved_by=", "status: superseded",
                      "implement=pending converge=pending"):
            self.assertIn(reset, after)

    def test_example_is_one_task_and_its_check_is_approval_sensitive(self):
        before, _ = wrapper("tasks")
        example, = re.findall(r"```text\n(.*?)\n```", before, re.S)
        self.assertRegex(example, r"^- \[ \] T012 \[P\] \[US1\] .+flow\.svg.+index\.md")
        task, check = example.splitlines()
        self.assertIn("`make diagrams`", check)
        legacy = "## Story\n- [X] T011 [US1] Prepare docs\n"
        later = "\n## Polish\n- [ ] T013 Proofread docs\n"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tasks.md"
            path.write_text(legacy + example + later, encoding="utf-8")
            progress = gates.task_progress(path.parent)
            self.assertEqual((progress["total"], progress["done"], progress["scope"]), (3, 1, ["T012"]))

        def approved_lines(text):
            return sdd_gates._task_blocks(text)[0]["T012"]

        self.assertEqual(approved_lines(example), approved_lines(example.replace("[ ]", "[X]")))
        self.assertNotEqual(approved_lines(example), approved_lines(task))
        self.assertNotEqual(approved_lines(example), approved_lines(example.replace("make diagrams", "echo ok")))
