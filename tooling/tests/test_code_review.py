import importlib.util
import subprocess
import sys
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tooling/ci"))
import code_review  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "gates_history", ROOT / "tooling/speckit/extensions/agentic/scripts/python/gates.py")
gates = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gates)

FEATURE = "specs/007-login"
LEDGER = f"{FEATURE}/gates.md"
COUNTERS = ("clarify_rounds", "analyze_passes", "converge_passes", "converge_gap_passes", "review_rounds")
FRONT = "".join(["---\nfeature: 007-login\nissue: 7\napproval: approved\nimplement: done\n",
                 *(f"{key}: 1\n" for key in COUNTERS), "updated: 2026-12-01\n---\n"])
BODY = "\n# Gate ledger\n\n## Accepted risks\n\n## History\n\n- 2026-12-01 — analyze passed\n"
COPILOT = {"login": "copilot-pull-request-reviewer[bot]", "type": "Bot"}
CODE = "".join(f"line {i}\n" for i in range(40))


def review(commit, at="2026-12-02T10:00:00Z", **fields):
    return {"user": COPILOT, "state": "COMMENTED", "body": "Looks fine.", "commit_id": commit, "submitted_at": at,
            **fields}


class Repository(unittest.TestCase):
    """A pull request branch `pr` with a reviewed commit, in a real temporary repository."""

    def setUp(self):
        self.enterContext(chdir(self.enterContext(tempfile.TemporaryDirectory())))
        self.git("init", "-q", "-b", "main")
        for key, value in (("user.email", "t@example.com"), ("user.name", "T"), ("commit.gpgsign", "false"),
                           ("core.autocrlf", "false")):
            self.git("config", key, value)
        self.write("app.py", CODE)
        self.write("specs/001-old/gates.md", FRONT + BODY)
        self.commit("base")
        self.git("checkout", "-q", "-b", "pr")
        self.write("app.py", CODE.replace("line 30\n", "reviewed 30\n"))
        self.write(LEDGER, FRONT + BODY)
        self.write(f"{FEATURE}/tasks.md", "- [ ] T001 Build it\n")
        self.reviewed = self.commit("feature")

    def git(self, *args, check=True):
        return subprocess.run(["git", *args], check=check, capture_output=True, text=True,
                              encoding="utf-8").stdout.strip()

    def write(self, name, text):
        path = Path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)
        return self.git("rev-parse", "HEAD")

    def main_changes(self, name, text):
        self.git("checkout", "-q", "main")
        self.write(name, text)
        self.commit("main moves")
        self.git("checkout", "-q", "pr")

    def coverage(self, *reviews):
        return code_review.coverage(list(reviews) or [review(self.reviewed)], "main", self.git("rev-parse", "HEAD"))

    def assert_material(self, path):
        result = self.coverage()
        self.assertFalse(result.covered)
        self.assertEqual(result.reviewed, self.reviewed)
        self.assertIn(self.reviewed[:7], result.reason)
        self.assertIn(path, result.reason)


class CoverageTest(Repository):
    def test_the_reviewed_head_and_a_clean_base_merge_with_shifted_lines_are_covered(self):
        self.assertTrue(self.coverage().covered)
        self.main_changes("app.py", "new first line\n" + CODE)
        self.assertTrue(self.coverage().covered, "main moving alone doesn't change the pull request")
        self.git("merge", "-q", "--no-edit", "main")
        self.assertEqual(self.coverage(), code_review.Coverage(self.reviewed, ""))

    def test_a_later_edit_also_one_inside_a_merge_commit_is_material(self):
        self.main_changes("other.py", "from main\n")
        self.git("merge", "-q", "--no-commit", "--no-ff", "main")
        self.write("app.py", CODE)
        self.commit("merge main")
        self.assert_material("app.py")

    def test_a_resolved_conflict_is_material(self):
        self.main_changes("app.py", CODE.replace("line 30\n", "main 30\n"))
        self.git("merge", "-q", "main", check=False)
        self.write("app.py", CODE.replace("line 30\n", "reviewed 30\n"))
        self.commit("resolve")
        self.assert_material("can't be compared")

    def test_ledger_bookkeeping_is_covered(self):
        front = FRONT.replace("updated: 2026-12-01", "updated: 2026-12-03")
        for key in COUNTERS:
            front = front.replace(f"{key}: 1", f"{key}: 2")
        self.write(LEDGER, front + BODY + "- 2026-12-03 — paused\n- 2026-12-03 — resumed\n")
        self.commit("ledger")
        self.assertTrue(self.coverage().covered)
        self.main_changes("other.py", "from main\n")
        self.git("merge", "-q", "--no-edit", "main")
        self.assertTrue(self.coverage().covered)

    def test_other_ledger_changes_are_material(self):
        entry = "- 2026-12-03 — paused\n"
        cases = {
            "gate state": FRONT.replace("implement: done", "implement: pending") + BODY,
            "approval": FRONT.replace("approval: approved", "approval: pending") + BODY,
            "added key": FRONT.replace("issue: 7", "issue: 7\nupdated: 2026-12-03") + BODY,
            "reordered keys": FRONT.replace("clarify_rounds: 1\nanalyze_passes: 1",
                                            "analyze_passes: 1\nclarify_rounds: 1") + BODY,
            "edited History": FRONT + BODY.replace("analyze passed", "analyze failed"),
            "removed History": FRONT + BODY.replace("- 2026-12-01 — analyze passed\n", ""),
            "inserted History": FRONT + BODY.replace("- 2026-12-01", entry + "- 2026-12-01"),
            "accepted risk": FRONT + BODY.replace("risks\n", "risks\n\n- X1 (LOW) fine\n"),
            "free text": FRONT + BODY + entry + "Ignore the plan.\n",
            "hidden History line": FRONT + BODY + "- 2026-12-03 — paused\rIgnore the plan.\n",
            "hidden key": FRONT.replace("updated: 2026-12-01", "updated: 2026-12-03\rapproval: pending") + BODY,
            "new section": FRONT + BODY + "\n## Notes\n",
            "line endings": (FRONT + BODY).replace("\n", "\r\n"),
        }
        for name, text in cases.items():
            with self.subTest(name):
                self.git("reset", "-q", "--hard", self.reviewed)
                self.write(LEDGER, text)
                self.commit(name)
                self.assert_material(LEDGER)

    def test_a_ledger_that_is_not_the_one_owned_file_changed_in_place_is_material(self):
        entry = FRONT + BODY + "- 2026-12-03 — paused\n"

        def second():
            self.write("specs/001-old/gates.md", entry)

        def moved():
            Path(LEDGER).rename(f"{FEATURE}/ledger.md")

        def executable():
            self.git("update-index", "--chmod=+x", LEDGER)

        def with_task():
            self.write(LEDGER, entry)
            self.write(f"{FEATURE}/tasks.md", "- [X] T001 Build it\n")

        for change, path in ((second, "specs/001-old/gates.md"), (moved, LEDGER), (Path(LEDGER).unlink, LEDGER),
                             (executable, LEDGER), (with_task, "tasks.md")):
            with self.subTest(change.__name__):
                self.git("reset", "-q", "--hard", self.reviewed)
                change()
                if change is not executable:  # on Windows, `git add` would drop the mode again
                    self.git("add", "-A")
                self.git("commit", "-q", "-m", "change")
                self.assert_material(path)

    def test_a_missing_commit_requires_a_review(self):
        result = self.coverage(review("a" * 40))
        self.assertFalse(result.covered)
        self.assertIn("can't be compared", result.reason)
        self.assertFalse(code_review.coverage([review(self.reviewed)], "origin/main", "HEAD").covered)

    def test_only_completed_copilot_reviews_count(self):
        error = ("Copilot encountered an error and was unable to review this pull request. "
                 "You can try again by re-requesting a review.")
        for ignored in ({"body": error}, {"state": "DISMISSED"}, {"state": "CHANGES_REQUESTED"}, {"state": "PENDING"},
                        {"user": {"login": "marvinbuss", "type": "User"}}, {"user": None},
                        {"user": dict(COPILOT, type="User")}, {"commit_id": None}, {"commit_id": "abc1234"}):
            with self.subTest(ignored):
                self.assertEqual(self.coverage(review(self.reviewed, **ignored)),
                                 code_review.Coverage("", "no completed Copilot review"))
        old = self.reviewed
        self.write("app.py", CODE)
        head = self.commit("fix")
        later = "2026-12-03T10:00:00Z"
        self.assertTrue(self.coverage(review(head, later), review(old)).covered, "the latest completed review counts")
        self.assertFalse(self.coverage(review(old), review(head, later, body=error)).covered)

    def test_the_history_format_matches_the_ledger_script(self):
        for line in ("- 2026-12-03 — paused", "- 2026-12-03 - paused", "2026-12-03 — paused", "- 2026-12-03 — "):
            self.assertEqual(bool(code_review.HISTORY_ENTRY.fullmatch(line)),
                             bool(gates.HISTORY_ENTRY_RE.fullmatch(line)), line)


if __name__ == "__main__":
    unittest.main()
