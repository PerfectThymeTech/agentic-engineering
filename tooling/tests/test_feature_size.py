"""Read-only size analysis of generated task plans."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SIZE = Path(__file__).resolve().parents[1] / "speckit/extensions/agentic/scripts/python/size.py"


class MeasurementTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.feature = Path(directory.name)
        self.tasks = self.feature / "tasks.md"

    def invoke(self):
        return subprocess.run([sys.executable, str(SIZE), "measure", "--feature-dir", str(self.feature)],
                              cwd=self.feature, capture_output=True, text=True, timeout=10)

    def measure(self, text):
        self.tasks.write_text(text, encoding="utf-8")
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(list(self.feature.iterdir()), [self.tasks])
        self.assertEqual(self.tasks.read_text(encoding="utf-8"), text)
        return json.loads(result.stdout)

    def test_fixed_limits_and_one_above_each(self):
        for setup, stories, expected, exceeded in (
            (2, [5, 5], (12, 2, 5), []),
            (0, [15, 10, 8, 7], (40, 4, 15), []),
            (0, [15, 10, 9, 7], (41, 4, 15), ["total"]),
            (0, [15, 10, 7, 5, 3], (40, 5, 15), ["story_phases"]),
            (16, [6, 6, 6, 6], (40, 4, 16), ["largest"]),
            (16, [5, 5, 5, 5, 5], (41, 5, 16), ["total", "story_phases", "largest"]),
        ):
            with self.subTest(expected=expected):
                lines = []
                task = 0
                for phase, count in enumerate([setup, *stories]):
                    lines.append(f"## Phase {phase}: User Story {phase}" if phase else "## Setup")
                    for _ in range(count):
                        task += 1
                        lines.append(f"- [{' ' if phase else 'X'}] T{task:03d} Work")
                result = self.measure("\n".join(lines))
                self.assertEqual((result["total"], result["story_phases"], result["largest"]), expected)
                self.assertEqual(result["exceeded"], exceeded)
                if setup == 16:
                    self.assertEqual(result["largest_phases"], [{"title": "Setup", "line": 1}])

    def test_counts_nonempty_sections_not_story_ids_or_open_work(self):
        result = self.measure(
            "## US1 and US2\n- [x] T001 First\n### Tests\n- [X] T002 Second\n"
            "## US1 and US2\n- [ ] T003 Third\n- [ ] T004 Fourth\n"
            "## Tests (User Stories 1–3)\n- [ ] T005 Fifth\n"
            "## User Story 4\n## Polish\n- [ ] T006 [US4] Documentation\n"
            "## Phase 6: Convergence (US4)\n- [ ] T007 Follow-up\n")
        self.assertEqual(result, {
            "total": 7, "story_phases": 3, "largest": 2, "exceeded": [],
            "largest_phases": [{"title": "US1 and US2", "line": 1}, {"title": "US1 and US2", "line": 5}],
        })

    def test_excludes_examples_and_comments_without_losing_line_numbers(self):
        result = self.measure(
            "````markdown\n## US2\n```\n- [ ] T001 Example\n````\n"
            "  ~~~text\n<!--\n- [x] T002 Example\n  ~~~\n"
            "<!--\n## US3\n- [ ] T003 Example\n-->\n"
            "## Setup <!-- US5 -->\nA reference to - [ ] T001\n- [ ] T001 Real task\n")
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["story_phases"], 0)
        self.assertEqual(result["largest_phases"], [{"title": "Setup", "line": 14}])

    def test_treats_untrusted_content_as_data(self):
        title = 'US1 | "$(touch injected)"'
        result = self.measure(f"## {title}\n- [ ] T001 `touch injected`\n")
        self.assertEqual(result["largest_phases"], [{"title": title, "line": 1}])

    def test_missing_or_ambiguous_input_never_reports_a_small_plan(self):
        valid = "## Setup\n- [ ] T001 Real task\n"
        for text, diagnostic in (
            (None, "tasks.md"),
            ("## Empty\n", "no tasks"),
            ("- [ ] T001 Orphan\n", "line 1"),
            (valid + "## US1\n- [x] T001 Duplicate\n", "T001"),
            (valid + "- [?] T002 Invalid checkbox\n", "line 3"),
            (valid + "- [ ] Work missing a task ID\n", "line 3"),
            (valid + "- [ ] T002abc Invalid ID\n", "line 3"),
            (valid + "## User Story ?\n- [ ] T002 Ambiguous\n", "line 3"),
            (valid + "```\n- [ ] T002 Hidden\n", "fence"),
            (valid + "<!--\n- [ ] T002 Hidden\n", "comment"),
        ):
            with self.subTest(text=text):
                if text is not None:
                    self.tasks.write_text(text, encoding="utf-8")
                result = self.invoke()
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertIn(diagnostic, result.stderr)
                self.assertNotIn("Traceback", result.stderr)
