"""The task prompt resets the approval, and its example is a task that the gates accept."""

import re
import subprocess
import tempfile
import unittest
from contextlib import chdir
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
    def test_new_tasks_reset_the_approval(self):
        _, after = wrapper("tasks")
        self.assertLess(after.index("check --through tasks"), after.index("tasks=done"))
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
            root = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True, capture_output=True)
            with chdir(root):
                path = root / "tasks.md"
                path.write_text(legacy + example + later, encoding="utf-8")
                progress = gates.task_progress(path.parent)
                self.assertEqual((progress["total"], progress["done"], progress["scope"]), (3, 1, ["T012"]))

        def approved_lines(text):
            return sdd_gates._task_blocks(text)[0]["T012"]

        self.assertEqual(approved_lines(example), approved_lines(example.replace("[ ]", "[X]")))
        self.assertNotEqual(approved_lines(example), approved_lines(task))
        self.assertNotEqual(approved_lines(example), approved_lines(example.replace("make diagrams", "echo ok")))
