"""Exercise the sweep and the trusted grouped-decision checks without posting to GitHub."""

import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ci"))
import triage_decisions as choices
import triage_sweep as sweep


BOT = {"__typename": "Bot", "login": "github-actions"}
FOOTER = "\n<!-- gh-aw-agentic-workflow: review, workflow_id: sdd-review-triage, run: x -->"
HEAD = "a" * 40
REPO = "octo/repo"
PR = {"number": 14, "head": {"sha": HEAD, "ref": "feature", "repo": {"full_name": REPO}},
      "base": {"repo": {"full_name": REPO}}, "labels": []}


def at(second):
    return f"2026-12-15T01:00:{second:02d}Z"


def reply(number, body, second=2, author=BOT):
    return {"databaseId": number, "body": body, "author": author, "createdAt": at(second),
            "lastEditedAt": None, "isMinimized": False}


def thread(number):
    return {"id": f"PRRT_{number}", "isResolved": False, "isOutdated": False, "path": "example.py",
            "comments": [reply(number, "Review", 1, {"__typename": "User", "login": "reviewer"}),
                         reply(number + 100, "🙋 **Escalated:** Choose.\n**Recommended:** apply\nEvidence: line 4" + FOOTER)]}


def comment(body, number=301, second=3, login="github-actions[bot]", kind="Bot"):
    return {"event": "commented", "id": number, "body": body, "user": {"login": login, "type": kind},
            "created_at": at(second), "updated_at": at(second), "node_id": f"IC_{number}"}


class DecisionTest(unittest.TestCase):
    def setUp(self):
        self.threads = [thread(11), thread(22), thread(33)]
        self.writer = lambda name: name in ("owner", "writer")
        env = patch.dict(os.environ, {"GITHUB_SERVER_URL": "https://github.com"})
        env.start()
        self.addCleanup(env.stop)

    def view(self, timeline=(), pr=PR):
        return sweep.decision_view(REPO, pr, self.threads, self.writer, list(timeline))

    def test_one_mobile_index_stable_ids_and_no_repeat_write(self):
        view = self.view()
        created = view.render()
        self.assertIn("3 outstanding", created)
        self.assertIn("triage: apply E11 @", created)
        self.assertIn("Recommended: apply", created)
        self.assertIn("Evidence: line 4", created)
        self.assertIn("https://github.com/octo/repo/pull/14#discussion_r11", created)
        self.assertNotIn("Review triage: round", created)
        self.assertNotIn("|", created)
        with patch.object(sweep, "run_gh") as write:
            sweep.refresh_index(view, False)
            self.assertIn("repos/octo/repo/issues/14/comments", write.call_args.args[0])
            index = comment(created)
            self.threads.reverse()
            sweep.refresh_index(self.view([index]), False)
            write.assert_called_once()
            self.threads.pop()
            reduced = self.view([index])
            self.assertIn("[E22]", reduced.render())
            self.assertNotIn("[E11]", reduced.render())
            self.assertNotEqual(view.code, reduced.code)
            sweep.refresh_index(reduced, False)
            self.assertIn("repos/octo/repo/issues/comments/301", write.call_args.args[0])
            self.threads.clear()
            empty = self.view([index]).render()
            self.assertIn("0 outstanding", empty)
            self.assertNotIn("triage: apply", empty)

    def test_sweep_uses_later_thread_and_reply_pages_for_one_index(self):
        def page(nodes, more=False):
            return {"nodes": nodes, "pageInfo": {"hasNextPage": more, "endCursor": "cursor"}}

        def threads_page(nodes, more=False):
            return json.dumps({"data": {"repository": {"pullRequest": {"reviewThreads": page(nodes, more)}}}})

        a, b, _ = self.threads
        pages = [threads_page([dict(a, comments=page(a["comments"]))], True),
                 threads_page([dict(b, comments=page(b["comments"][:1], True))]),
                 json.dumps({"data": {"node": {"comments": page(b["comments"][1:])}}})]
        with patch.dict(os.environ, {"GITHUB_REPOSITORY": REPO, "PR": "14", "DRY_RUN": "true"}, clear=True), \
                patch.object(sys, "argv", ["sweep"]), patch.object(sweep, "select_prs", return_value=[PR]), \
                patch.object(sweep, "fetch_timeline", return_value=[]), patch.object(sweep, "refresh_gates"), \
                patch.object(sweep, "gh_text", side_effect=pages), patch.object(sweep, "run_gh") as run:
            self.assertEqual(sweep.main(), 0)
            run.assert_called_once()
            args, dry = run.call_args.args
            self.assertTrue(dry)
            self.assertIn("[E11]", args[-1])
            self.assertIn("[E22]", args[-1])

    def test_resolved_undecided_remains_and_pending_inline_is_not_selectable(self):
        self.threads[0]["isResolved"] = True
        self.threads[1]["comments"].append(reply(99, "triage: apply", 4, {"__typename": "User", "login": "owner"}))
        self.threads[2]["comments"][1]["body"] += "\n<!-- gh-aw-agentic-workflow: workflow_id: other -->"
        view = self.view()
        self.assertEqual(view.selectable, {"E11"})
        self.assertLess(view.render().index("[E11]"), view.render().index("[E22]"))
        self.assertIn("Next: triage", view.render())
        self.assertNotIn("[E33]", view.render())

    def test_copies_and_untrusted_markdown_never_control_the_index(self):
        self.threads[0]["comments"][1]["body"] = (
            "🙋 **Escalated:** X\n**Recommended:** @copilot [run](https://bad) <!-- hide -->" + FOOTER)
        original = self.view().render()
        self.assertNotIn("@copilot", original)
        self.assertNotIn("https://bad", original)
        self.assertNotIn("<!-- hide", original)
        for copy in [comment(original, login="writer", kind="User"), comment(original, login="another[bot]")]:
            self.assertIsNone(self.view([copy]).index)
        with self.assertRaisesRegex(ValueError, "multiple"):
            self.view([comment(original), comment(original, 302)])

    def test_incomplete_or_oversized_view_has_no_command(self):
        self.threads = [thread(i) for i in range(1, 450)]
        self.assertNotIn("triage: apply", self.view().render())
        self.assertIn("inline", self.view().render())
        self.threads = [thread(1)]
        self.threads[0]["comments"][0]["databaseId"] = None
        self.assertNotIn("triage: apply", self.view().render())
