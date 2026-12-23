import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tooling/ci"))

import timeline_omission as tom  # noqa: E402

HOSTILE = "ghp_SECRET octocat MDQ6VXNlcjE= https://example.test/x\nclassification=agreement"


class ConstantsTest(unittest.TestCase):
    def test_target_constants(self):
        self.assertEqual(tom.REPOSITORY, "PerfectThymeTech/agentic-engineering")
        self.assertEqual(tom.PULL_REQUEST, 185)
        self.assertEqual(tom.LOCK_LABEL, "sdd:review-triage")
        self.assertEqual(tom.WORKFLOW, ".github/workflows/timeline-omission-check.yml")

    def test_stop_reasons_are_the_fixed_list_from_the_contract(self):
        self.assertEqual(tom.STOP_REASONS, (
            "not_default_branch", "not_first_attempt", "wrong_repository",
            "authorization_missing", "authorization_mismatch", "source_unavailable",
            "incomplete_read", "repeated_page", "invalid_event", "untrusted_actor",
            "no_starts", "ambiguous_order", "head_changed", "passes_differ",
            "page_limit", "request_limit", "time_limit", "rate_reserve", "internal_error",
        ))
        contract = (ROOT / "specs/278-timeline-omission-check/contracts/output.md").read_text()
        for reason in tom.STOP_REASONS:
            with self.subTest(reason=reason):
                self.assertIn(f"| `{reason}` |", contract)


class RenderTest(unittest.TestCase):
    def test_classified_lines(self):
        cases = (
            (tom.Classified("ordered-omission", 2, 3, "internal"),
             "classification=ordered-omission timeline=2 history=3 omission=internal"),
            (tom.Classified("ordered-omission", 2, 3, "end"),
             "classification=ordered-omission timeline=2 history=3 omission=end"),
            (tom.Classified("ordered-omission", 2, 4, "both"),
             "classification=ordered-omission timeline=2 history=4 omission=both"),
            (tom.Classified("agreement", 3, 3),
             "classification=agreement timeline=3 history=3"),
            (tom.Classified("not-ordered-omission", 2, 3),
             "classification=not-ordered-omission timeline=2 history=3"),
        )
        for outcome, line in cases:
            with self.subTest(line=line):
                self.assertEqual(tom.render(outcome), line)

    def test_every_stop_reason_renders_one_fixed_line(self):
        for reason in tom.STOP_REASONS:
            with self.subTest(reason=reason):
                self.assertEqual(tom.render(tom.Stopped(reason)), f"stopped={reason}")

    def test_invalid_outcomes_are_rejected(self):
        bad = (
            lambda: tom.Stopped(HOSTILE),
            lambda: tom.Stopped("repeated_event"),
            lambda: tom.Classified(HOSTILE, 1, 2),
            lambda: tom.Classified("agreement", 2, 3),
            lambda: tom.Classified("agreement", 3, 3, "end"),
            lambda: tom.Classified("ordered-omission", 3, 3, "end"),
            lambda: tom.Classified("ordered-omission", 2, 3),
            lambda: tom.Classified("ordered-omission", 2, 3, HOSTILE),
            lambda: tom.Classified("not-ordered-omission", 2, 3, "end"),
            lambda: tom.Classified("agreement", -1, -1),
            lambda: tom.Classified("agreement", 0, 0),
            lambda: tom.Classified("agreement", True, True),
            lambda: tom.Classified("agreement", "3", "3"),
        )
        for make in bad:
            with self.subTest(make=make), self.assertRaises(ValueError):
                make()

    def test_render_rejects_anything_else(self):
        for value in (None, HOSTILE, object()):
            with self.subTest(value=value), self.assertRaises(ValueError):
                tom.render(value)


class MainTest(unittest.TestCase):
    def run_main(self, runner, summary=None):
        out, err = io.StringIO(), io.StringIO()
        env = {"GITHUB_STEP_SUMMARY": summary} if summary else {}
        with redirect_stdout(out), redirect_stderr(err):
            code = tom.main(runner=runner, env=env)
        return code, out.getvalue(), err.getvalue()

    def test_classified_exits_zero_with_one_line(self):
        code, out, err = self.run_main(lambda: tom.Classified("agreement", 3, 3))
        self.assertEqual((code, out, err), (0, "classification=agreement timeline=3 history=3\n", ""))

    def test_stopped_exits_one_with_one_line(self):
        code, out, err = self.run_main(lambda: tom.Stopped("head_changed"))
        self.assertEqual((code, out, err), (1, "stopped=head_changed\n", ""))

    def test_stop_exception_becomes_its_fixed_reason(self):
        def stop():
            raise tom.Stop("page_limit")

        def forged():
            raise tom.Stop(HOSTILE)

        self.assertEqual(self.run_main(stop), (1, "stopped=page_limit\n", ""))
        self.assertEqual(self.run_main(forged), (1, "stopped=internal_error\n", ""))

    def test_same_line_goes_to_the_step_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "summary.md"
            code, out, _ = self.run_main(lambda: tom.Stopped("time_limit"), str(path))
            self.assertEqual(code, 1)
            self.assertEqual(path.read_text(), out)

    def test_any_exception_is_internal_error_without_leaking(self):
        def boom():
            raise RuntimeError(HOSTILE)

        for runner in (boom, lambda: HOSTILE, lambda: None, lambda: 1 / 0):
            with self.subTest(runner=runner):
                code, out, err = self.run_main(runner)
                self.assertEqual((code, out, err), (1, "stopped=internal_error\n", ""))
                for part in HOSTILE.split():
                    self.assertNotIn(part, out + err)
                self.assertNotIn("Traceback", out + err)

    def test_keyboard_interrupt_and_system_exit_are_contained(self):
        def interrupt():
            raise KeyboardInterrupt(HOSTILE)

        def leave():
            raise SystemExit(HOSTILE)

        for runner in (interrupt, leave):
            with self.subTest(runner=runner):
                self.assertEqual(self.run_main(runner), (1, "stopped=internal_error\n", ""))

    def test_unwritable_summary_still_prints_internal_error_only(self):
        code, out, err = self.run_main(lambda: tom.Classified("agreement", 1, 1),
                                       "/nonexistent/dir/summary.md")
        self.assertEqual((code, out, err), (1, "stopped=internal_error\n", ""))


if __name__ == "__main__":
    unittest.main()
