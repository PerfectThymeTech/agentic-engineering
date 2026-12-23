"""Exercise the sweep and the trusted grouped-decision checks without posting to GitHub."""

import json
import os
import re
import subprocess
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ci"))
import notify
import triage_decisions as choices
import triage_sweep as sweep


BOT = {"__typename": "Bot", "login": "github-actions"}
FOOTER = "\n<!-- gh-aw-agentic-workflow: review, workflow_id: sdd-review-triage, run: x -->"
HEAD = "a" * 40
REPO = "octo/repo"
PR = {"number": 14, "state": "open", "draft": False,
      "head": {"sha": HEAD, "ref": "feature", "repo": {"full_name": REPO}},
      "base": {"repo": {"full_name": REPO}}, "labels": []}


def at(second):
    return f"2026-12-15T01:00:{second:02d}Z"


def reply(number, body, second=2, author=BOT):
    return {"databaseId": number, "url": f"https://github.com/{REPO}/pull/14#discussion_r{number}",
            "body": body, "author": author, "createdAt": at(second),
            "lastEditedAt": None, "isMinimized": False}


def thread(number):
    return {"id": f"PRRT_{number}", "isResolved": False, "isOutdated": False, "path": "example.py",
            "comments": [reply(number, "Review", 1, {"__typename": "User", "login": "reviewer"}),
                         reply(number + 100, "🙋 **Escalated:** Choose.\n**Recommended:** apply\nEvidence: line 4" + FOOTER)]}


def comment(body, number=301, second=3, login="github-actions[bot]", kind="Bot"):
    return {"event": "commented", "id": number, "body": body, "user": {"login": login, "type": kind},
            "created_at": at(second), "updated_at": at(second), "node_id": f"IC_{number}"}


def blocked(root=11, decision="discussion_r77", branch="feature", sha=HEAD):
    return ("🙋 **Escalated:** CI-only dependency missing.\n\n"
            f"Handoff E{root}: [decision](https://github.com/octo/repo/pull/14#{decision}) on `{branch}` at `{sha}`\n\n"
            "**Recommended:** Land the proposed change on this branch.\n\n"
            "**Evidence:** Run the project checks on the new head.\n\n"
            "Maintainer: reply `triage: apply` here after it lands.")


def lock_event(acquire, when, node):
    """One lock change as the REST timeline and the independent GraphQL history report it."""
    rest = {"event": "labeled" if acquire else "unlabeled", "id": node, "node_id": f"LE_{node}",
            "label": {"name": sweep.LOCK_LABEL}, "created_at": when}
    independent = {"__typename": "LabeledEvent" if acquire else "UnlabeledEvent", "id": f"LE_{node}",
                   "createdAt": when, "label": {"name": sweep.LOCK_LABEL}}
    return rest, independent


class DecisionTest(unittest.TestCase):
    def setUp(self):
        self.threads = [thread(11), thread(22), thread(33)]
        self.enterContext(patch.object(sweep, "_review_head", return_value=HEAD))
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
            return {"nodes": nodes, "pageInfo": {"hasNextPage": more, "endCursor": "cursor" if more else "end"}}

        def threads_page(nodes, more=False):
            return json.dumps({"data": {"repository": {"pullRequest": {
                "headRefOid": HEAD, "reviewThreads": page(nodes, more)}}}})

        a, b, _ = self.threads
        for t in (a, b):
            for c in t["comments"]:
                c["url"] = f"https://github.com/octo/repo/pull/14#discussion_r{c['databaseId']}"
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

    def test_resolved_undecided_entry_says_resolving_is_not_a_decision(self):
        owner = {"__typename": "User", "login": "owner"}
        self.threads = [thread(number) for number in (11, 22, 33, 44, 55)]
        _, opened, applied, explained, handoff = self.threads
        for resolved in self.threads:
            resolved["isResolved"] = resolved is not opened
        applied["comments"].append(reply(401, "triage: apply", 4, owner))
        explained["comments"].append(reply(402, "triage: explain why?", 4, owner))
        handoff["comments"] += [
            dict(reply(77, "triage: apply", 4, owner), url="https://github.com/octo/repo/pull/14#discussion_r77"),
            reply(403, blocked(root=55) + FOOTER, 6)]
        view = self.view()
        states = dict(re.findall(r"^\*\*\[(E\d+)\]\([^)]*\)\*\* · (.+)$", view.render(), re.M))
        self.assertEqual(states, {
            "E11": "undecided · resolved on GitHub, not a decision · Next: maintainer",
            "E22": "undecided · Next: maintainer",
            "E33": "apply · Next: triage",
            "E44": "explain · Next: triage",
            "E55": "[handoff](https://github.com/octo/repo/pull/14#discussion_r403) · "
                   "[decision](https://github.com/octo/repo/pull/14#discussion_r77) blocked on "
                   f"`feature` at `{HEAD[:7]}` · Next: maintainer"})
        self.assertIn("E11", view.selectable)

    def test_marked_index_that_fit_before_stays_whole(self):
        def quote(target, recommended, evidence):
            target["comments"][1]["body"] = (
                f"🙋 **Escalated:** Choose.\n**Recommended:** {recommended}\nEvidence: {evidence}" + FOOTER)

        def near_limit(*excerpts):
            """An index 10 bytes under the limit without markers, and the same view's text with them."""
            marked, fillers = [thread(11), thread(22)], [thread(number) for number in range(5000, 5180)]
            decided = thread(33)
            decided["comments"].append(reply(401, "triage: apply", 4, {"__typename": "User", "login": "owner"}))
            self.threads = [*marked, decided, *fillers]
            for target, texts in zip(marked, excerpts):
                quote(target, *texts)
            for filler in fillers:
                quote(filler, "x", "x")
            spare = choices.LIMIT - 10 - len(self.view().render().encode())
            for filler in fillers:
                extra = min(spare, 139)
                quote(filler, "x" * (1 + extra), "x")
                spare -= extra
            self.assertEqual(len(self.view().render().encode()), choices.LIMIT - 10)
            for target in (*marked, decided):
                target["isResolved"] = True
            view = self.view()
            self.assertTrue(view.complete)
            self.assertEqual(view.selectable, {"E11", "E22", *(f"E{f['comments'][0]['databaseId']}" for f in fillers)})
            body = view.render()
            for target in marked:
                target["isResolved"] = False
            return view.render(), body

        # Contract steps 1 and 2: only marked excerpts get shorter, all to the longest length that fits.
        excerpts = (("é漢字" * 50)[:140], ("証拠 ß" * 40)[:140]), (("правка" * 25)[:140], "短い")
        plain, body = near_limit(*excerpts)

        def expected(length):
            text = plain
            for key, texts in zip(("E11", "E22"), excerpts):
                start = text.index(f"**[{key}]")
                end = text.index("\n\n", start)
                entry = text[start:end].replace(
                    "undecided · ", "undecided · resolved on GitHub, not a decision · ")
                for full in texts:
                    self.assertIn(full, entry)
                    entry = entry.replace(full, full[:length])
                text = text[:start] + entry + text[end:]
            return text

        longest = max(n for n in range(140) if len(expected(n).encode()) <= choices.LIMIT)
        self.assertGreater(len(expected(140).encode()), choices.LIMIT)
        self.assertGreater(longest, len("短い"))
        self.assertEqual(body, expected(longest))

        # Contract step 3: too little to shorten, so the text is the one without markers.
        plain, body = near_limit(("ok", "é"), ("no", "ß"))
        self.assertEqual(body, plain)

    def test_marked_index_that_was_already_oversized_keeps_inline_fallback(self):
        def quote(target, recommended, evidence):
            target["comments"][1]["body"] = (
                f"🙋 **Escalated:** Choose.\n**Recommended:** {recommended}\nEvidence: {evidence}" + FOOTER)

        marked, fillers = thread(11), [thread(number) for number in range(5000, 5180)]
        self.threads = [marked, *fillers]
        # Emptying these excerpts frees far more than the marker and the 10 bytes over the limit.
        quote(marked, ("é漢字" * 50)[:140], ("証拠 ß" * 40)[:140])
        for filler in fillers:
            quote(filler, "x", "x")
        spare = choices.LIMIT + 10 - len(self.view().render().encode())
        for filler in fillers:
            extra = min(spare, 139)
            quote(filler, "x" * (1 + extra), "x")
            spare -= extra
        self.assertEqual(spare, 0)
        oversized = self.view()
        self.assertFalse(oversized.complete)
        self.assertEqual(oversized.selectable, set())
        # Contract step 4: the index didn't fit without markers, so it keeps the inline-only fallback.
        marked["isResolved"] = True
        view = self.view()
        self.assertFalse(view.complete)
        self.assertEqual(view.selectable, set())
        self.assertIn("Incomplete or oversized index. Use inline replies.", view.render())
        self.assertNotIn("[E11]", view.render())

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
        self.threads[0]["id"] = None
        self.assertNotIn("triage: apply", self.view().render())
        # A comment GitHub returned without its ID is an incomplete read, not an index with a gap (FR-009).
        self.threads = [thread(1)]
        self.threads[0]["comments"][0]["databaseId"] = None
        with self.assertRaises(sweep.HistoryIncomplete):
            self.view()

    def published(self):
        view = self.view()
        return comment(view.render()), comment(f"triage: apply E11 E22 @{view.code}", 401, 4, "owner", "User")

    def choose(self, *timeline, pr=PR):
        return self.view(timeline, pr).choose(list(timeline), self.writer)

    def guidance(self, timeline, notified=("PRRT_11", "PRRT_22", "PRRT_33"), pr=PR, live=None, render=False, **changes):
        index = timeline[0] if timeline else {}
        node = {"isMinimized": False, "body": index.get("body"), "updatedAt": index.get("updated_at")}
        node.update(changes)
        with patch.object(sweep, "select_prs", side_effect=[[pr], [live or pr]]), \
                patch.object(sweep, "permission_checker", return_value=self.writer), \
                patch.dict(os.environ, {"BLOCKED_USERS": ""}), \
                patch.object(notify, "gh", return_value=json.dumps({"data": {"node": node}})) as read, \
                patch.object(sweep, "original_response", return_value=True), \
                patch.object(sweep, "grouped_decision", side_effect=AssertionError("must not claim")), \
                patch.object(sweep, "refresh_index", side_effect=AssertionError("must not publish")), \
                patch.object(sweep, "run_gh", side_effect=AssertionError("must not write")):
            if render:
                return notify.escalation_reason(REPO, 14, list(notified), self.threads, timeline)
            instructions, eligible, _ = notify.grouped_guidance(REPO, 14, list(notified), self.threads, timeline)
            if read.called:
                self.assertEqual(read.call_args.args[:2], ("api", "graphql"))
                self.assertIn("id=IC_301", read.call_args.args)
            return instructions, eligible

    def test_notice_lists_mixed_threads_once_in_gate_order_even_without_an_index(self):
        first, second, _ = self.threads
        first["isResolved"] = True
        second["comments"][0]["author"] = {"__typename": "Bot", "login": "review-app[bot]"}
        second["comments"] += [
            dict(reply(77, "triage: apply", 4, {"__typename": "User", "login": "owner"}),
                 url="https://github.com/octo/repo/pull/14#discussion_r77"),
            reply(302, blocked(root=22) + FOOTER, 6)]
        index = comment(self.view().render(), second=7)
        self.threads.reverse()
        for timeline in ([index], [], [index, dict(index, id=303)]):
            with self.subTest(indexes=len(timeline)):
                text = self.guidance(timeline, ["PRRT_11", "PRRT_22"], render=True)
                self.assertTrue(text.startswith("2 escalated review threads"))
                self.assertEqual(text.count("#discussion_r"), 2)
                self.assertLess(text.index("[E11]"), text.index("[E22]"))
                self.assertIn("[E11](https://github.com/octo/repo/pull/14#discussion_r11) · reviewer · "
                              "resolved, still undecided", text)
                self.assertIn("[E22](https://github.com/octo/repo/pull/14#discussion_r22) · review-app[bot] · "
                              "blocked fix · **Inline only** — reply `triage: apply` after the fix lands", text)
                if len(timeline) == 1:
                    self.assertLess(text.index("[Review decisions]"), text.index("[E11]"))
                    self.assertIn("still undecided · **Grouped or inline**", text)
                else:
                    self.assertNotIn("Review decisions", text)
                    self.assertEqual(text.count("**Inline only**"), 2)
                for command in ("apply", "reject <reason>", "<instructions>", "explain <question>"):
                    self.assertIn(f"`triage: {command}`", text)
                self.assertNotRegex(text, r"@|E33|github-actions|Recommended|Evidence")
        only_handoff = self.guidance([], ["PRRT_22"], render=True)
        self.assertIn("blocked fix · **Inline only** — reply `triage: apply` after the fix lands", only_handoff)
        for command in ("apply", "reject <reason>", "<instructions>", "explain <question>"):
            self.assertIn(f"`triage: {command}`", only_handoff.split("\n\n", 2)[-1])

    def test_notice_keeps_safe_root_details_without_echoing_comment_content(self):
        first, second, third = [t["comments"][0] for t in self.threads]
        first.update(author=None, url="https://bad.example", body="@someone [link](https://bad.example)")
        second["author"]["login"] = "name\n@someone <!-- hide -->"
        third.update(databaseId="33](https://bad.example)", author={"login": "known"})
        text = self.guidance([], render=True)
        self.assertIn("[E11](https://github.com/octo/repo/pull/14#discussion_r11) · unknown reviewer", text)
        self.assertIn("[E22](https://github.com/octo/repo/pull/14#discussion_r22) · unknown reviewer", text)
        self.assertIn("known ·", text)
        self.assertEqual(text.count("#discussion_r"), 2)
        self.assertNotRegex(text, r"@|bad\.example|github-actions|<!--|PRRT_")

    def test_notice_omits_ambiguous_links_but_keeps_other_threads(self):
        self.threads[1]["comments"][0]["databaseId"] = 11
        text = self.guidance([], render=True)
        self.assertNotIn("#discussion_r11", text)
        self.assertIn("[E33](https://github.com/octo/repo/pull/14#discussion_r33)", text)
        self.assertEqual(text.count("**Inline only**"), 3)
        self.threads[1]["comments"].pop()  # The conflicting root is outside the index.
        text = self.guidance([comment(self.view().render())], ["PRRT_11"], render=True)
        self.assertNotRegex(text, r"Review decisions|Grouped or inline|#discussion_r11")

    def test_notice_reports_pending_triage_and_resolution_without_requesting_replay(self):
        events = self.claimed()
        audit = self.reviewed_outputs()[0]["body"]
        self.threads[0]["comments"].append(reply(201, audit + FOOTER, 8))
        self.threads[2]["comments"].append(reply(99, "triage: apply", 9, {"__typename": "User", "login": "owner"}))
        text = self.guidance(events, ["PRRT_11", "PRRT_33"], render=True)
        self.assertIn("resolution pending", text)
        self.assertIn("awaiting triage", text)
        self.assertEqual(text.count("No reply needed"), 2)
        self.assertNotRegex(text, r"triage:|Grouped or inline|Review decisions|E22")
        self.threads[0]["isResolved"] = True
        resolved = self.guidance(events, ["PRRT_11"], render=True)
        self.assertIn("decision recorded · **No reply needed**", resolved)
        self.assertNotIn("triage:", resolved)

    def test_notice_distinguishes_submitted_group_from_unselected_thread(self):
        for claimed in (False, True):
            events = self.claimed() if claimed else list(self.published())
            text = self.guidance(events, render=True)
            self.assertEqual(text.count("No reply needed"), 2)
            self.assertIn("undecided · **Inline only**", text)
            self.assertNotIn("Review decisions", text)

    def test_notice_links_current_index_without_preselecting_or_copying_its_code(self):
        with patch.object(choices.secrets, "token_hex", return_value="a" * 16):
            index, response = self.published()
        index["html_url"] = "https://wrong.example/"
        text, eligible = self.guidance([index])
        self.assertEqual(eligible, {"PRRT_11", "PRRT_22", "PRRT_33"})
        self.assertIn("[Review decisions](https://github.com/octo/repo/pull/14#issuecomment-301)", text)
        for instruction in ("one new top-level PR comment", "`triage:`", "one action",
                            "1–30 distinct eligible IDs you choose", "current single-use code",
                            "`apply` requests a fix", "`resolve` verifies a landed fix",
                            "`reject`", "` -- reason`", "shared", "separate"):
            self.assertIn(instruction, text)
        self.assertNotRegex(text, r"E\d+|@|Recommended|Evidence|wrong\.example|\ball\b")
        self.assertNotIn(self.view([index]).code, text)
        self.assertEqual(self.choose(index, response).ids, ("E11", "E22"))
        self.assertEqual(self.guidance([index], ["PRRT_22", "PRRT_11"])[1], {"PRRT_11", "PRRT_22"})
        self.assertEqual(self.guidance([index], ["E11", "PRRT_99"]), ("", set()))

    def test_notice_offers_a_fresh_index_but_not_a_pending_response_or_claim(self):
        with patch.object(choices.secrets, "token_hex", side_effect=["a" * 16, "b" * 16]):
            index, valid = self.published()
            view = self.view([index])
            for attempts in ([valid], [dict(valid, body="triage: apply all")], [valid, dict(valid, id=402)]):
                self.assertEqual(self.guidance([index, *attempts]), ("", set()))
            view.claim = valid["id"]
            claimed = dict(index, body=view.render(), updated_at=at(5))
            self.assertEqual(self.guidance([claimed, valid]), ("", set()))
            view.rotate(True)
        fresh = dict(index, body=view.render(), updated_at=at(6))
        self.assertNotEqual(view.code, self.view([index]).code)
        self.assertEqual(self.guidance([fresh, valid]), self.guidance([index]))
        self.assertTrue(self.guidance([index, dict(valid, user={"type": "User", "login": "reader"})])[0])

    def test_notice_checks_the_whole_view_and_rechecks_the_live_target(self):
        index, _ = self.published()
        moved = dict(PR, head=dict(PR["head"], sha="b" * 40))
        for pr in (moved, dict(PR, draft=True), dict(PR, state="closed"),
                   dict(PR, labels=[{"name": sweep.LOCK_LABEL}])):
            self.assertEqual(self.guidance([index], pr=pr), ("", set()))
        self.assertEqual(self.guidance([index], live=moved), ("", set()))
        self.threads[-1]["comments"][0]["lastEditedAt"] = at(5)
        self.assertEqual(self.guidance([index], ["PRRT_11"]), ("", set()))
        index = comment(self.view().render())
        self.threads[-1]["comments"][0]["databaseId"] = None
        self.assertEqual(self.guidance([index]), ("", set()))

    def test_notice_requires_unambiguous_thread_and_root_ids(self):
        self.threads[-1]["id"] = "PRRT_11"
        self.assertEqual(self.guidance([comment(self.view().render())]), ("", set()))
        self.threads[-1]["id"] = "PRRT_33"
        self.threads[-1]["comments"][0]["databaseId"] = -33
        self.assertEqual(self.guidance([comment(self.view().render())]), ("", set()))

    def test_notice_does_not_offer_an_unnotified_choice_or_guess_writer_access(self):
        self.threads[0]["comments"].append(reply(99, "triage: apply", 4, {"__typename": "User", "login": "owner"}))
        index = comment(self.view().render(), second=5)
        self.assertEqual(self.guidance([index], ["PRRT_11"]), ("", set()))
        self.assertEqual(self.guidance([index])[1], {"PRRT_22", "PRRT_33"})
        with patch.object(self, "writer", side_effect=sweep.PermissionUnavailable):
            self.assertEqual(self.guidance([index]), ("", set()))

    def test_notice_requires_one_visible_intact_trusted_index(self):
        index, _ = self.published()
        self.assertEqual(self.guidance([]), ("", set()))
        self.assertEqual(self.guidance([index, dict(index, id=302)]), ("", set()))
        for changes in ({"user": {"login": "writer", "type": "User"}}, {"minimized": True},
                        {"id": -1}, {"id": "301)"}, {"updated_at": ""}, {"updated_at": "invalid"}, {"updated_at": at(2)},
                        {"body": index["body"] + "\nchanged"}):
            with self.subTest(changes=changes):
                self.assertEqual(self.guidance([dict(index, **changes)]), ("", set()))
        for changes in ({"isMinimized": True}, {"body": "changed"}, {"updatedAt": at(5)}):
            self.assertEqual(self.guidance([index], **changes), ("", set()))

    def test_decision_checker_respects_blocks_and_distinguishes_unknown_permissions(self):
        permissions = ['{"permission":"read"}', '{"permission":"write"}', '{}']
        with patch.dict(os.environ, {"BLOCKED_USERS": "other, WRITER[bot]"}), \
                patch.object(sweep, "gh_text", side_effect=permissions) as lookup:
            decides = sweep.decision_checker(REPO)
            self.assertFalse(decides("writer"))
            lookup.assert_not_called()
            self.assertFalse(decides("reader"))
            self.assertTrue(decides("owner"))
            self.assertTrue(decides("owner"))
            self.assertEqual(lookup.call_count, 2, "reuse the cached writer permission")
            with self.assertRaises(sweep.PermissionUnavailable):
                decides("unknown")

    def test_response_attempt_includes_invalid_and_tied_requests_without_claiming(self):
        index, valid = self.published()
        invalid = dict(valid, body="triage: apply all")
        tied = comment(valid["body"], 402, 4, "writer", "User")
        view = self.view([index])
        for case, responses in (("valid", [valid]), ("invalid", [invalid]), ("tie", [valid, tied])):
            with self.subTest(case=case):
                self.assertTrue(sweep.has_response_attempt(view, [index, *responses], self.writer))
                self.assertEqual(view.render(), index["body"])

    def test_response_attempt_ignores_unrelated_and_ineligible_comments(self):
        index, valid = self.published()
        events = [index, dict(valid, created_at=at(3)), dict(valid, event="reviewed"),
                  dict(valid, body="> " + valid["body"]), dict(valid, user={"type": "Bot", "login": "owner"}),
                  comment(valid["body"], 402, 5, "reader", "User")]
        self.assertFalse(sweep.has_response_attempt(self.view(events), events, self.writer))

    def test_newest_complete_response_wins_without_combining_or_revival(self):
        index, first = self.published()
        second = comment(f"triage: reject E33 @{self.view([index]).code} -- documented exception",
                         402, 5, "writer", "User")
        chosen = self.choose(second, first, index)
        self.assertEqual((chosen.action, chosen.ids, chosen.reason, chosen.login, chosen.id),
                         ("reject", ("E33",), "documented exception", "writer", 402))
        self.assertIsNone(self.choose(index, first, dict(second, created_at=at(4), updated_at=at(4))))
        self.assertIsNone(self.choose(index, first, dict(second, updated_at=at(6))))
        self.assertEqual(self.choose(index, first, dict(second, user={"login": "stranger", "type": "User"})).id, 401)
        self.assertEqual(self.choose(index, dict(first, body=first["body"].replace("apply", "resolve"))).action,
                         "resolve")

    def test_unknown_newer_writer_never_revives_older_apply(self):
        index, older = self.published()
        newer = comment(older["body"].replace("apply", "resolve"), 402, 5, "writer", "User")
        events = [index, older, newer]
        for result in (subprocess.CalledProcessError(1, ["gh"], stderr="HTTP 503"), "{}", "null",
                       '{"permission":"unknown"}', '{"role_name":"write","permission":"read"}', "not json"):
            view = self.view(events)
            with self.subTest(result=result), patch.object(sweep, "run_gh") as run, \
                    patch.object(sweep, "original_response", return_value=True), \
                    patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), \
                    patch.object(sweep, "gh_text", side_effect=['{"permission":"write"}', result]):
                writer = sweep.permission_checker(REPO)
                self.assertTrue(writer("owner"))
                with self.assertRaisesRegex(RuntimeError, "permission.*writer"):
                    sweep.grouped_decision(view, events, writer, False, load_lock_events=lambda: [])
                self.assertIsNone(view.claim)
                run.assert_not_called()

    def test_competing_writer_lookup_is_repeated_before_preparation_and_publication(self):
        events = self.claimed()
        source = events[1]
        events.append(comment(source["body"].replace("apply", "resolve"), 402, 7, "writer", "User"))
        for snapshot in ({}, None):
            with self.subTest(preparation=snapshot is not None), patch.object(sweep, "original_response", return_value=True), \
                    patch.object(sweep, "gh_text", side_effect=['{"permission":"write"}',
                                 subprocess.CalledProcessError(1, ["gh"], stderr="HTTP 503")]):
                writer = sweep.permission_checker(REPO)
                self.assertTrue(writer("owner"))
                with self.assertRaisesRegex(RuntimeError, "permission.*writer"):
                    sweep.validate_group(self.view(events), events, writer, 401, snapshot, lock_events=self.locks)
                self.assertFalse(snapshot)

    def test_incomplete_competitor_cannot_revive_a_grouped_claim(self):
        events = self.claimed()
        newer = comment(events[1]["body"].replace("apply", "resolve"), 402, 7, "writer", "User")
        for change in ({"user": None}, {"user": {"type": "User"}}, {"user": {"login": "writer"}},
                       {"created_at": None}, {"created_at": "invalid"}):
            timeline = [*events, dict(newer, **change)]
            with self.subTest(change=change, stage="sweep"), \
                    patch.object(sweep, "claim_recovery", return_value=("waiting", "waiting", "", "")) as recovery, \
                    patch.object(sweep, "original_response", side_effect=AssertionError("no lookup for a claim")), \
                    patch.object(sweep, "run_gh") as write:
                # A spent claim is judged on recovery evidence alone (E8); the competitor is never read.
                view = self.view(timeline)
                self.assertIsNone(sweep.grouped_decision(view, timeline, self.writer, False, load_lock_events=lambda: []))
                recovery.assert_called_once()
                write.assert_not_called()
                self.assertEqual((view.claim, view.response), (401, None))
            for stage in ("prepare", "publish"):
                with self.subTest(change=change, stage=stage), patch.object(sweep, "original_response", return_value=True):
                    view = self.view(timeline)
                    with self.assertRaises(sweep.HistoryIncomplete) as caught:
                        sweep.validate_group(view, timeline, self.writer, 401, {} if stage == "prepare" else None, lock_events=self.locks)
                    self.assertIn("stable PR head", sweep.history_error(caught.exception))
                    self.assertIsNone(view.response)

    def test_ineligible_response_needs_no_timestamp_to_preserve_a_claim(self):
        events = self.claimed()
        newer = comment(events[1]["body"].replace("apply", "resolve"), 402, 7, "reader", "User")
        with patch.object(sweep, "original_response", return_value=True):
            for created in (None, "invalid", 7):
                timeline = [*events, dict(newer, created_at=created)]
                view = self.view(timeline)
                sweep.validate_group(view, timeline, self.writer, 401, lock_events=self.locks)
                self.assertEqual(view.response.action, "apply")

    def test_confirmed_ineligibility_does_not_supersede_an_authorized_response(self):
        index, older = self.published()
        newer = comment(older["body"].replace("apply", "resolve"), 402, 5, "writer", "User")
        events = [index, older, newer]
        for denied in ({"permission": "none"}, {"role_name": "triage"}, {"role_name": "custom", "permission": "read"}):
            def check(args):
                return json.dumps(denied if "/writer/" in args[-1] else {"role_name": "maintain"})

            with self.subTest(denied=denied), patch.object(sweep, "gh_text", side_effect=check):
                selected = self.view(events).choose(events, sweep.permission_checker(REPO))
                self.assertEqual((selected.id, selected.action), (401, "apply"))
        with patch.object(sweep, "gh_text", return_value='{"permission":"write"}') as lookup:
            selected = self.view(events).choose(events, sweep.permission_checker(REPO))
            self.assertEqual((selected.id, selected.action), (402, "resolve"))
            lookup.assert_called_once_with(["api", "repos/octo/repo/collaborators/writer/permission"])

    def test_blocklisted_competitor_is_skipped_without_a_permission_request(self):
        index, older = self.published()
        newer = comment(older["body"].replace("apply", "resolve"), 402, 5, "writer", "User")
        env = {"GITHUB_REPOSITORY": REPO, "PR": "14", "BLOCKED_USERS": "WRITER", "DRY_RUN": "true"}
        with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", ["sweep"]), \
                patch.object(sweep, "select_prs", return_value=[PR]), \
                patch.object(sweep, "fetch_timeline", return_value=[index, older, newer]), \
                patch.object(sweep, "fetch_threads", return_value=self.threads), patch.object(sweep, "refresh_gates"), \
                patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), \
                patch.object(sweep, "original_response", return_value=True), \
                patch.object(sweep, "fetch_lock_events", return_value=[]), \
                patch.object(sweep, "gh_text", side_effect=['{"permission":"write"}', "main"]) as lookup, \
                patch.object(sweep, "run_gh") as run:
            self.assertEqual(sweep.main(), 0)
            self.assertEqual(lookup.call_args_list[0].args[0][-1], "repos/octo/repo/collaborators/owner/permission")
            self.assertIn("decision_id=401", run.call_args.args[0])

    def test_rejects_blanket_unknown_or_ambiguous_commands_as_a_unit(self):
        index, source = self.published()
        code = self.view([index]).code
        for command in ["apply all", "apply E11 E999", "apply E11 E11", "apply E11-E22", "apply E11 -- no",
                        "apply E11\ntriage: apply E22", "resolve E11 reject E22", "reject E11", "explain E11"]:
            with self.subTest(command=command):
                self.assertIsNone(self.choose(index, dict(source, body=f"triage: {command} @{code}")))
        for body in ["> " + source["body"], "`" + source["body"] + "`", "triage: apply E11",
                     f"triage: reject E11 @{code} --  ", source["body"] + "\nOK", "triage: apply E11 @deadbeef1234"]:
            self.assertIsNone(self.choose(index, dict(source, body=body)))

    def test_stale_head_unselected_edit_and_untrusted_sources_are_rejected(self):
        index, source = self.published()
        self.assertEqual(self.choose(index, source).ids, ("E11", "E22"))
        for override in [{"updated_at": at(6)}, {"user": {"login": "owner", "type": "Bot"}},
                         {"user": {"login": "blocked", "type": "User"}}, {"minimized": True},
                         {"created_at": at(3), "updated_at": at(3)}, {"performed_via_github_app": {"slug": "x"}}]:
            self.assertIsNone(self.choose(index, dict(source, **override)))
        self.assertIsNone(self.choose(dict(index, body=index["body"] + "\nforged"), source))
        self.assertIsNone(self.choose(index, source, pr=dict(PR, head=dict(PR["head"], sha="b" * 40))))
        self.threads[-1]["comments"][0]["lastEditedAt"] = at(5)
        self.assertIsNone(self.choose(index, source))
        self.threads[-1]["comments"][0]["lastEditedAt"] = None
        self.threads[0]["comments"].append(reply(1111, "triage: explain why", 6,
                                                 {"__typename": "User", "login": "writer"}))
        self.assertIsNone(self.choose(index, source))

    def test_claim_is_persisted_before_dispatch_and_never_redispatched(self):
        index, source = self.published()
        events = [index, source]
        runs, independent = [], []
        with patch.dict(os.environ, {"GITHUB_REPOSITORY": REPO, "PR": "14"}, clear=True), \
                patch.object(sys, "argv", ["sweep"]), patch.object(sweep, "select_prs", return_value=[PR]), \
                patch.object(sweep, "fetch_timeline", return_value=events), patch.object(sweep, "refresh_gates"), \
                patch.object(sweep, "fetch_threads", return_value=self.threads), \
                patch.object(sweep, "permission_checker", return_value=self.writer), \
                patch.object(sweep, "fetch_recent_triage_runs", return_value=runs), \
                patch.object(sweep, "fetch_attempt_jobs", return_value=attempt_jobs("success", "success")), \
                patch.object(sweep, "fetch_dispatched_triage_runs", return_value=[
                    {"id": 22, "display_title": "SDD review triage: PR #14", "created_at": at(1),
                     "status": "completed", "conclusion": "success"}]), \
                patch.object(sweep, "wait_until_dispatched", return_value=True), \
                patch.object(sweep, "original_response", return_value=True), \
                patch.object(sweep, "fetch_lock_events", side_effect=lambda *args: list(independent)), \
                patch.object(sweep, "gh_text", return_value="main"), patch.object(sweep, "run_gh") as run, \
                patch.object(sweep, "datetime", wraps=datetime) as clock:
            clock.now.return_value = datetime(2026, 12, 15, 1, 1, tzinfo=timezone.utc)
            self.assertEqual(sweep.main(), 0)
            write, dispatch = run.call_args_list
            self.assertIn("PATCH", write.args[0])
            self.assertIn("decision_id=401", dispatch.args[0])
            self.assertNotIn("triage: apply", str(dispatch.args[0]))
            index.update(body=write.args[0][-1].removeprefix("body="), updated_at=at(5))
            self.assertNotIn("triage: apply", index["body"])
            self.assertLess(index["body"].index("[E33]"), index["body"].index("[E11]"))
            run.reset_mock()
            self.assertEqual(sweep.main(), 0)
            run.assert_not_called()
            for acquire, second in ((True, 6), (False, 7)):
                rest, held = lock_event(acquire, at(second), second)
                events.append(rest)
                independent.append(held)
                if not acquire:
                    # The dispatched grouped round published its outcome.
                    runs.append(triage_run(50, conclusion="success"))
                with redirect_stdout(StringIO()) as out:
                    self.assertEqual(sweep.main(), 0)
                run.assert_not_called()
            # Q23: the completed round keeps its claim and the sweep never rewrites the index.
            self.assertIn(sweep.group_status("recovery", "rotation_unproven"), out.getvalue())
            # The manual step: a maintainer deletes the index, and the next sweep posts a fresh one.
            events.remove(index)
            self.assertEqual(sweep.main(), 0)
            run.assert_called_once()
            self.assertIn("POST", run.call_args.args[0])
            fresh = run.call_args.args[0][-1].removeprefix("body=")
            self.assertNotIn(source["body"].split("@")[-1], fresh)
            self.assertIsNone(self.choose(comment(fresh, second=8), dict(source, id=999, created_at=at(9),
                                                                       updated_at=at(9))))

    def selection(self, rest_changes, independent_changes):
        """A published response with REST and independent lock histories that end as given."""
        index, source = self.published()
        rest = [lock_event(acquire, f"2026-12-15T00:59:{i:02d}Z", i)[0] for i, acquire in enumerate(rest_changes)]
        independent = [lock_event(acquire, f"2026-12-15T00:59:{i:02d}Z", i)[1]
                       for i, acquire in enumerate(independent_changes)]
        return [*rest, index, source], independent

    def test_selection_reads_only_the_live_lock_label(self):
        """FR-010 (P283a Q1): lock history, missing, reordered or disagreeing, never decides a selection."""
        unlocked, held = dict(PR, labels=[]), dict(PR, labels=[{"name": sweep.LOCK_LABEL}])
        unread = Mock(side_effect=AssertionError("selection reads no lock history"))
        histories = [("agree", (True, False), (True, False)), ("none", (), ()),
                     ("REST hides the latest round", (True, False), (True, False, True, False)),
                     ("REST shows a held lock", (True,), ())]
        for name, rest_changes, independent_changes in histories:
            events, _ = self.selection(rest_changes, independent_changes)
            for pr, code in ((unlocked, ""), (held, "lock_held"), ({k: v for k, v in PR.items() if k != "labels"},
                                                                    "lock_incomplete")):
                view = self.view(events, pr)
                with self.subTest(name, labels=pr.get("labels")), \
                        patch.object(sweep, "original_response", return_value=True), \
                        patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), \
                        patch.object(sweep, "run_gh") as write:
                    selected = sweep.grouped_decision(view, events, self.writer, False, load_lock_events=unread)
                    write.assert_not_called()
                    if code:
                        self.assertIsNone(selected)
                        self.assertIsNone(view.claim)
                        self.assertEqual(view.status, sweep.group_status("selection", code))
                        self.assertEqual(self.choose(*events).id, 401, "the response stays selectable")
                    else:
                        self.assertEqual((selected.id, view.claim, view.status), (401, 401, ""))
        unread.assert_not_called()

    def test_selection_reports_an_unreadable_original_without_claiming(self):
        """Quickstart scenario 20 (Q20, E8): a failed lookup is not an edited response."""
        events, independent = self.selection((True, False), (True, False))
        unread = Mock(side_effect=AssertionError("no claim, no lock read"))
        for failure in (sweep.HistoryIncomplete("review history unavailable"),
                        subprocess.CalledProcessError(1, ["gh"], stderr="HTTP 502"), KeyError("node"), TypeError()):
            view = self.view(events)
            with self.subTest(failure=type(failure).__name__), \
                    patch.object(sweep, "original_response", side_effect=failure), \
                    patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), \
                    patch.object(sweep, "run_gh") as write:
                self.assertIsNone(sweep.grouped_decision(view, events, self.writer, False, load_lock_events=unread))
                self.assertEqual((view.claim, view.status),
                                 (None, sweep.group_status("selection", "original_unverified")))
                write.assert_not_called()
        unread.assert_not_called()
        with tempfile.TemporaryDirectory() as tmp:
            summary = Path(tmp) / "summary.md"
            env = {"GITHUB_REPOSITORY": REPO, "PR": "14", "DRY_RUN": "true", "GITHUB_STEP_SUMMARY": str(summary)}
            with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", ["sweep"]), \
                    patch.object(sweep, "select_prs", return_value=[PR]), \
                    patch.object(sweep, "fetch_timeline", return_value=events), patch.object(sweep, "refresh_gates"), \
                    patch.object(sweep, "fetch_threads", return_value=self.threads), \
                    patch.object(sweep, "permission_checker", return_value=self.writer), \
                    patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), \
                    patch.object(sweep, "fetch_triage_runs", return_value=[]), \
                    patch.object(sweep, "original_response", side_effect=KeyError("node")), \
                    patch.object(sweep, "fetch_lock_events", return_value=independent), \
                    patch.object(sweep, "gh_text", return_value="main"), \
                    patch.object(sweep, "run_gh") as write, redirect_stdout(StringIO()) as out:
                self.assertEqual(sweep.main(), 0)
            line = sweep.group_status("selection", "original_unverified")
            write.assert_not_called()
            self.assertEqual(out.getvalue().count(line), 1)
            self.assertNotIn("::error::", out.getvalue())
            self.assertIn(f"| #14 | grouped | {line} |", summary.read_text(encoding="utf-8"))

    def test_spent_claim_is_evaluated_without_choosing_or_looking_up_the_original(self):
        """Quickstart scenario 10 (E8): recovery evidence alone decides a claimed index."""
        events, locks = self.failed_round()
        lookup = Mock(side_effect=sweep.HistoryIncomplete("original unavailable"))
        with patch.object(sweep, "_choose_group", side_effect=AssertionError("no selection for a claim")):
            view, write = self.recover(events, locks, hours=2, lookup=lookup)
        lookup.assert_not_called()
        write.assert_not_called()
        self.assertEqual((view.claim, view.status), (401, sweep.group_status(
            "recovery", "waiting", actor="sweep", action="Recheck after 2026-12-15T04:00:05Z.")))

    def test_selection_without_an_eligible_response_reads_no_lock_history(self):
        index, _ = self.published()
        unread = Mock(side_effect=AssertionError("no response, no lock read"))
        with patch.object(sweep, "run_gh"), patch.object(sweep, "fetch_recent_triage_runs", return_value=[]):
            self.assertIsNone(sweep.grouped_decision(self.view([index]), [index], self.writer, False,
                                                     load_lock_events=unread))
        events, _ = self.selection((), ())
        busy = [{"display_title": "SDD review triage: PR #14", "status": "queued"}]
        with patch.object(sweep, "original_response", return_value=True), \
                patch.object(sweep, "fetch_recent_triage_runs", return_value=busy), patch.object(sweep, "run_gh"):
            self.assertIsNone(sweep.grouped_decision(self.view(events), events, self.writer, False,
                                                     load_lock_events=unread))
        unread.assert_not_called()

    def test_sweep_selection_ignores_disagreeing_lock_histories(self):
        events, independent = self.selection((True, False), (True, False, True, False))
        with tempfile.TemporaryDirectory() as tmp:
            summary = Path(tmp) / "summary.md"
            env = {"GITHUB_REPOSITORY": REPO, "PR": "14", "DRY_RUN": "true", "GITHUB_STEP_SUMMARY": str(summary)}
            with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", ["sweep"]), \
                    patch.object(sweep, "select_prs", return_value=[PR]), \
                    patch.object(sweep, "fetch_timeline", return_value=events), patch.object(sweep, "refresh_gates"), \
                    patch.object(sweep, "fetch_threads", return_value=self.threads), \
                    patch.object(sweep, "permission_checker", return_value=self.writer), \
                    patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), \
                    patch.object(sweep, "fetch_triage_runs", return_value=[]), \
                    patch.object(sweep, "original_response", return_value=True), \
                    patch.object(sweep, "fetch_lock_events", return_value=independent) as read_locks, \
                    patch.object(sweep, "gh_text", return_value="main"), \
                    patch.object(sweep, "run_gh"), redirect_stdout(StringIO()) as out:
                self.assertEqual(sweep.main(), 0)
            read_locks.assert_not_called()
            self.assertNotIn("lock_disagrees", out.getvalue())
            self.assertNotIn("::error::", out.getvalue())
            self.assertIn("grouped response 401", out.getvalue())

    def test_queued_direct_sweep_never_claims_a_group_on_a_replaced_head(self):
        events = list(self.published())
        moved = dict(PR, head=dict(PR["head"], sha="b" * 40))
        with patch.dict(os.environ, {"GITHUB_REPOSITORY": REPO, "PR": "14"}, clear=True), \
                patch.object(sys, "argv", ["sweep", "--sweep-one"]), \
                patch.object(sweep, "select_prs", side_effect=[[PR], [moved]]), \
                patch.object(sweep, "fetch_timeline", return_value=events), patch.object(sweep, "refresh_gates"), \
                patch.object(sweep, "fetch_threads", return_value=self.threads), \
                patch.object(sweep, "permission_checker", return_value=self.writer), \
                patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), \
                patch.object(sweep, "fetch_dispatched_triage_runs", return_value=[]), \
                patch.object(sweep, "original_response", return_value=True), \
                patch.object(sweep, "fetch_lock_events", return_value=[]), \
                patch.object(sweep, "gh_text", return_value="main"), patch.object(sweep, "run_gh") as run:
            self.assertEqual(sweep.main(), 0)
            run.assert_not_called()

    def test_claim_is_invalidated_by_partial_publication_and_cannot_fall_back(self):
        index, source = self.published()
        earlier = comment(source["body"].replace("apply", "resolve"), 402, 4, "writer", "User")
        source.update(created_at=at(5), updated_at=at(5))
        events = [index, earlier, source]
        view = self.view(events)
        with patch.object(sweep, "original_response", return_value=True), \
                patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), patch.object(sweep, "run_gh"):
            sweep.grouped_decision(view, events, self.writer, False, load_lock_events=lambda: [])
        index.update(body=view.render(), updated_at=at(6))
        self.assertIsNone(self.choose(index, earlier))
        # A published reply that cites the claimed response is a possible effect: never retire or fall back.
        cited = (f"Decision E11: apply by `writer` ([source](https://github.com/octo/repo/pull/14#issuecomment-401))"
                 "\nApplied" + FOOTER)
        self.threads[0]["comments"].append(reply(199, cited, 7))
        self.assertIsNone(self.choose(*events))
        view = self.view(events)
        with patch.object(sweep, "run_gh") as write, patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), \
                patch.object(sweep, "datetime", wraps=datetime) as clock:
            clock.now.return_value = datetime(2026, 12, 15, 5, tzinfo=timezone.utc)
            self.assertIsNone(sweep.grouped_decision(view, events, self.writer, False, load_lock_events=lambda: []))
            write.assert_not_called()
        self.assertEqual((view.claim, view.status), (401, sweep.group_status("recovery", "publication_possible")))

    def claimed(self, action="apply"):
        self.threads[1]["isResolved"] = True
        index, source = self.published()
        source["body"] = source["body"].replace("apply", action)
        if action == "reject":
            source["body"] += " -- documented exception"
        events = [index, source]
        view = self.view(events)
        with patch.object(sweep, "original_response", return_value=True), \
                patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), patch.object(sweep, "run_gh"):
            sweep.grouped_decision(view, events, self.writer, False, load_lock_events=lambda: [])
        index.update(body=view.render(), updated_at=at(5))
        rest, independent = lock_event(True, at(6), 6)
        events.append(rest)
        self.locks = [independent]
        return events

    def test_active_run_prevents_retirement_even_after_a_changed_selection(self):
        events, locks = self.failed_round()
        self.threads[0]["isOutdated"] = True
        view = self.view(events)
        run = triage_run(50, status="in_progress", conclusion=None)
        with patch.object(sweep, "run_gh") as write, patch.object(sweep, "fetch_recent_triage_runs", return_value=[run]), \
                patch.object(sweep, "fetch_attempt_jobs", return_value=attempt_jobs("success", "success")):
            self.assertIsNone(sweep.grouped_decision(view, events, self.writer, False, load_lock_events=lambda: locks))
            self.assertEqual(view.claim, 401)
            write.assert_not_called()
            run.update(status="completed", conclusion="success")
            self.assertIsNone(sweep.grouped_decision(view, events, self.writer, False, load_lock_events=lambda: locks))
            self.assertEqual((view.claim, view.status), (401, sweep.group_status("recovery", "rotation_unproven")))
            write.assert_not_called()

    def failed_round(self):
        """A claim whose grouped round took and released the lock, then failed before publication."""
        events = self.claimed()
        rest, independent = lock_event(False, at(7), 7)
        return [*events, rest], [*self.locks, independent]

    def recover(self, events, locks, runs=None, jobs=None, hours=4, writer=None, pr=PR, lookup=None):
        """Run the claim branch of one sweep at `hours` after the claim; any other GitHub read or write fails."""
        runs = [triage_run(50)] if runs is None else runs
        jobs = {(50, 1): attempt_jobs()} if jobs is None else jobs
        view = self.view(events, pr)
        now = datetime(2026, 12, 15, 1, 0, 5, tzinfo=timezone.utc) + timedelta(hours=hours)

        def load():
            if locks is None:
                raise sweep.HistoryIncomplete("lock history unavailable")
            return locks

        with patch.object(sweep, "datetime", wraps=datetime) as clock, \
                patch.object(sweep, "fetch_recent_triage_runs", return_value=runs), \
                patch.object(sweep, "fetch_attempt_jobs", side_effect=lambda repo, run, attempt: jobs[(run, attempt)]), \
                patch.object(sweep, "original_response", lookup or Mock(return_value=True)), \
                patch.object(sweep, "gh_text", side_effect=AssertionError("no index read-back (Q23)")), \
                patch.object(sweep, "run_gh") as write:
            clock.now.return_value = now
            self.assertIsNone(sweep.grouped_decision(view, events, writer or self.writer, False, load_lock_events=load))
        return view, write

    def test_failed_round_waits_then_keeps_the_claim_for_the_manual_reset(self):
        """Quickstart scenarios 8 and 9 (Q18): the sweep never retires a failed claim itself."""
        events, locks = self.failed_round()
        view, write = self.recover(events, locks, hours=2)
        write.assert_not_called()
        self.assertEqual(view.claim, 401)
        self.assertEqual(view.status, sweep.group_status("recovery", "waiting", actor="sweep",
                                                         action="Recheck after 2026-12-15T04:00:05Z."))
        for hours in (4, 48):
            with self.subTest(hours=hours):
                view, write = self.recover(events, locks, hours=hours)
                write.assert_not_called()
                self.assertEqual((view.claim, view.status), (401, sweep.group_status("recovery", "reset_required")))

    def test_no_failed_claim_is_retired_whatever_the_run_or_lock_evidence(self):
        """E3, E5, E9: neither a failed grouped run (current or stale locator) nor an inline lock pair retires."""
        events, locks = self.failed_round()
        cases = [
            ("failed grouped run, locator unproven", {}, "reset_required"),
            ("failed grouped run on a later attempt", {"runs": [triage_run(50, attempts=2)],
                                                       "jobs": {(50, 1): attempt_jobs(), (50, 2): attempt_jobs()}},
             "reset_required"),
            ("only an inline round owns the lock pair", {"jobs": {(50, 1): attempt_jobs("skipped", "success")}},
             "run_missing"),
        ]
        for name, options, code in cases:
            with self.subTest(name):
                view, write = self.recover(events, locks, **options)
                write.assert_not_called()
                self.assertEqual((view.claim, view.status), (401, sweep.group_status("recovery", code)))

    def test_changes_by_others_neither_block_nor_retire_a_failed_claim(self):
        """Quickstart scenario 10: a new head, an edited response or lost access change nothing."""
        events, locks = self.failed_round()
        moved = dict(PR, head=dict(PR["head"], sha="b" * 40))
        for name, options in (("new head", {"pr": moved}), ("lost access", {"writer": lambda _: False}),
                              ("edited original", {"lookup": Mock(return_value=False)})):
            with self.subTest(name):
                view, write = self.recover(events, locks, **options)
                write.assert_not_called()
                self.assertEqual((view.claim, view.status), (401, sweep.group_status("recovery", "reset_required")))

    def test_recovery_blocks_or_waits_without_proof(self):
        """Quickstart scenario 11: every unproven case keeps the claim and writes nothing."""
        events, locks = self.failed_round()
        held, held_locks = events[:-1], locks[:-1]
        citing = reply(198, "Decision E11: apply by `owner` ([source](https://github.com/octo/repo/pull/14"
                            "#issuecomment-401))" + FOOTER, 8)
        cases = [
            ("run active", {"runs": [triage_run(50, status="in_progress", conclusion=None)]}, "waiting", "triage"),
            ("lock held", {"events": held, "locks": held_locks}, "lock_held", ""),
            ("lock disagrees", {"locks": held_locks}, "lock_disagrees", ""),
            ("lock unreadable", {"locks": None}, "lock_incomplete", ""),
            ("jobs incomplete", {"jobs": {(50, 1): attempt_jobs(total=9)}}, "run_unverifiable", ""),
            ("no grouped run", {"jobs": {(50, 1): attempt_jobs("skipped", "skipped")}}, "run_missing", ""),
            ("two grouped runs", {"runs": [triage_run(50), triage_run(51, second=6)],
                                  "jobs": {(50, 1): attempt_jobs(), (51, 1): attempt_jobs()}}, "run_ambiguous", ""),
            ("publisher started", {"jobs": {(50, 1): attempt_jobs("success", "failure")}}, "publication_possible", ""),
            ("citing reply", {"cite": True}, "publication_possible", ""),
            ("no lock taken", {"events": events[:-2], "locks": []}, "lock_missing", ""),
            ("succeeded without publishing", {"runs": [triage_run(50, conclusion="success")],
                                              "jobs": {(50, 1): attempt_jobs("success", "skipped")}},
             "run_unverifiable", ""),
        ]
        for name, options, code, actor in cases:
            with self.subTest(name):
                options = dict(options)
                if options.pop("cite", False):
                    self.threads[0]["comments"].append(citing)
                view, write = self.recover(options.pop("events", events), options.pop("locks", locks), **options)
                if citing in self.threads[0]["comments"]:
                    self.threads[0]["comments"].remove(citing)
                write.assert_not_called()
                self.assertEqual(view.claim, 401)
                expected = sweep.group_status("recovery", code, **({"actor": actor} if actor else {}))
                self.assertEqual(view.status, expected)
                self.assertNotIn("owner", view.status)

    def test_recovery_preserves_claim_when_attempt_job_inventory_is_unverifiable(self):
        events, locks = self.failed_round()
        lock, agent, publisher = attempt_jobs()[0]["jobs"]
        first = {"total_count": 3, "jobs": [lock, agent]}
        unnamed = {key: value for key, value in publisher.items() if key != "name"}
        cases = {
            "duplicate job instead of publisher": [first, {"total_count": 3, "jobs": [agent]}],
            "page totals disagree": [first, {"total_count": 4, "jobs": [publisher]}],
            "publisher name missing": [first, {"total_count": 3, "jobs": [unnamed]}],
            "publisher identity missing": [first, {"total_count": 3, "jobs": [dict(publisher, id=None)]}],
            "binding conclusion missing": [dict(first, jobs=[lock, dict(agent, steps=[
                {"name": sweep.GROUP_BINDING_STEP}])]), {"total_count": 3, "jobs": [publisher]}],
        }
        for name, listing in cases.items():
            with self.subTest(name):
                view, write = self.recover(events, locks, jobs={(50, 1): listing})
                write.assert_not_called()
                self.assertEqual(view.claim, 401)
                self.assertEqual(view.status, sweep.group_status("recovery", "run_unverifiable"))

    def test_recovery_rejects_an_oversized_attempt_count_before_listing_jobs(self):
        events, locks = self.failed_round()
        # An empty jobs fixture makes any attempt lookup fail this test.
        view, write = self.recover(events, locks, runs=[triage_run(50, attempts=52)], jobs={})
        write.assert_not_called()
        self.assertEqual((view.claim, view.status), (401, sweep.group_status("recovery", "run_unverifiable")))

    def test_completed_round_keeps_its_claim_and_never_reads_or_writes_the_index(self):
        """Quickstart scenarios 12, 13, 17 and 21 (Q23): no claimed-index read-back or write, only the manual step."""
        events, locks = self.failed_round()
        completed = {"runs": [triage_run(50, conclusion="success")], "jobs": {(50, 1): attempt_jobs("success", "success")}}
        expected = sweep.group_status("recovery", "rotation_unproven")
        self.assertEqual(expected, "Grouped decision recovery: rotation_unproven. Next: maintainer. Confirm the "
                                   "round's replies, then delete the index; the next sweep posts a fresh one.")
        for name, hours in (("at once", 1), ("repeated sweep", 1), ("delayed sweep", 48)):
            with self.subTest(name):
                view, write = self.recover(events, locks, hours=hours, **completed)
                write.assert_not_called()
                self.assertEqual((view.claim, view.status), (401, expected))
        # A person's edit moves `claimed_at` (the index's `updated_at`, data-model.md), so the round now
        # precedes the claim: the claim is still kept and nothing is read back or written.
        edited = [dict(events[0], body=events[0]["body"] + "\nA maintainer's note.", updated_at=at(8)), *events[1:]]
        for hours, status in ((1, sweep.group_status("recovery", "waiting", actor="sweep",
                                                     action="Recheck after 2026-12-15T04:00:08Z.")),
                              (48, sweep.group_status("recovery", "run_missing"))):
            with self.subTest("index edited by a person", hours=hours):
                view, write = self.recover(edited, locks, hours=hours, **completed)
                write.assert_not_called()
                self.assertEqual((view.claim, view.status), (401, status))
        # After a maintainer deletes the index, the next sweep posts one fresh index; the old response is spent.
        view, write = self.recover(events[1:], locks, **completed)
        write.assert_called_once()
        self.assertIn("POST", write.call_args.args[0])
        fresh = comment(write.call_args.args[0][-1].removeprefix("body="), second=8)
        self.assertIsNone(self.choose(fresh, events[1]))

    def test_unknown_kind_run_blocks_rotation_only_when_its_publisher_ran(self):
        """Quickstart scenarios 18 and 19 (Q19, E2)."""
        events, locks = self.failed_round()
        completed = triage_run(50, conclusion="success")
        unknown = triage_run(51, second=6)
        for name, publish, failed_round, blocked in (
                ("unknown publisher succeeded, completed round", "success", False, True),
                ("unknown publisher started, completed round", "failure", False, True),
                ("unknown publisher succeeded, failed round", "success", True, True),
                ("unknown publisher never ran, completed round", "skipped", False, False)):
            grouped = attempt_jobs() if failed_round else attempt_jobs("success", "success")
            with self.subTest(name):
                view, write = self.recover(events, locks, runs=[triage_run(50) if failed_round else completed, unknown],
                                           jobs={(50, 1): grouped, (51, 1): attempt_jobs(None, publish)}, hours=1)
                write.assert_not_called()
                code = "publication_possible" if blocked else "rotation_unproven"
                self.assertEqual((view.claim, view.status), (401, sweep.group_status("recovery", code)))

    def test_consumed_grouped_command_never_drives_a_later_inline_dispatch(self):
        """E5009710492: a recovery-blocked claim dispatches nothing; an independent inline decision still does."""
        events, locks = self.failed_round()
        person = {"__typename": "User", "login": "owner"}
        # The consumed command, even repeated as a thread reply, is not an inline decision.
        self.threads[0]["comments"].append(reply(402, events[1]["body"], 8, person))
        now = datetime(2026, 12, 15, 5, 0, 5, tzinfo=timezone.utc)
        for name, inline in (("blocked claim alone", None), ("independent inline decision", reply(403, "triage: apply", 9, person))):
            if inline:
                self.threads[2]["comments"].append(dict(inline, url="https://github.com/octo/repo/pull/14#discussion_r403"))
            with self.subTest(name), \
                    patch.dict(os.environ, {"GITHUB_REPOSITORY": REPO, "PR": "14", "DRY_RUN": "true"}, clear=True), \
                    patch.object(sys, "argv", ["sweep"]), patch.object(sweep, "select_prs", return_value=[PR]), \
                    patch.object(sweep, "decision_checker", return_value=self.writer), \
                    patch.object(sweep, "verified_review_history", return_value=(events, self.threads)), \
                    patch.object(sweep, "target_blocker", return_value=""), \
                    patch.object(sweep, "publication_blocker", return_value=""), \
                    patch.object(sweep, "fetch_lock_events", return_value=locks), \
                    patch.object(sweep, "fetch_triage_runs", return_value=[]), \
                    patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), \
                    patch.object(sweep, "original_response", side_effect=AssertionError("spent claim (E8)")), \
                    patch.object(sweep, "refresh_gates"), patch.object(sweep, "gh_text", return_value="main"), \
                    patch.object(sweep, "datetime", wraps=datetime) as clock, \
                    patch.object(sweep, "run_gh") as run, redirect_stdout(StringIO()) as out:
                clock.now.return_value = now
                self.assertEqual(sweep.main(), 0)
                self.assertIn(sweep.group_status("recovery", "run_missing"), out.getvalue())
                commands = [call.args[0] for call in run.call_args_list]
                self.assertFalse(any("issues/comments" in " ".join(c) for c in commands))
                self.assertFalse(any(arg.startswith("decision_id=") for c in commands for arg in c))
                dispatched = [c for c in commands if c[:2] == ["workflow", "run"] and sweep.TRIAGE_WORKFLOW in c]
                self.assertEqual(len(dispatched), 1 if inline else 0)

    def test_skipped_binding_in_one_attempt_never_masks_an_unclassified_publishing_attempt(self):
        """E5010131829: each attempt is classified on its own; an unmarked attempt that published blocks rotation."""
        events, locks = self.failed_round()
        completed = triage_run(50, conclusion="success")
        for name, first, second, blocked in (
                ("skipped then unmarked publisher succeeded", ("skipped", "skipped"), (None, "success"), True),
                ("skipped then unmarked publisher started", ("skipped", "skipped"), (None, "failure"), True),
                ("unmarked publisher succeeded then skipped", (None, "success"), ("skipped", "skipped"), True),
                ("skipped then unmarked publisher never ran", ("skipped", "success"), (None, "skipped"), False)):
            with self.subTest(name):
                view, write = self.recover(events, locks, runs=[completed, triage_run(51, second=6, attempts=2)],
                                           jobs={(50, 1): attempt_jobs("success", "success"),
                                                 (51, 1): attempt_jobs(*first), (51, 2): attempt_jobs(*second)}, hours=1)
                write.assert_not_called()
                code = "publication_possible" if blocked else "rotation_unproven"
                self.assertEqual((view.claim, view.status), (401, sweep.group_status("recovery", code)))

    def test_recovery_ignores_reply_citing_a_different_claim_with_the_same_prefix(self):
        events, locks = self.failed_round()
        self.threads[0]["comments"].append(reply(198, "Decision E11: apply by `owner` ([source]("
                                                "https://github.com/octo/repo/pull/14#issuecomment-4010))" + FOOTER, 8))
        view, write = self.recover(events, locks)
        write.assert_not_called()
        self.assertEqual(view.status, sweep.group_status("recovery", "reset_required"))

    def test_sweep_reports_unverifiable_run_inventory_without_writing_or_failing(self):
        events, locks = self.failed_round()
        run = triage_run(50)
        cases = {
            "partial pages": [{"total_count": 2, "workflow_runs": [run]}],
            "missing run list": [{"total_count": 1}],
            "missing pages": [],
            "duplicate run identity": [{"total_count": 2, "workflow_runs": [run, run]}],
            "invalid title": [{"total_count": 1, "workflow_runs": [dict(run, display_title=None)]}],
            "invalid time": [{"total_count": 1, "workflow_runs": [dict(run, created_at="2026-02-31T01:00:05Z")]}],
            "unavailable": subprocess.CalledProcessError(1, ["gh"], stderr="HTTP 502"),
            "timeout": subprocess.TimeoutExpired(["gh"], 10),
        }
        with tempfile.TemporaryDirectory() as tmp:
            for name, result in cases.items():
                summary = Path(tmp) / name
                env = {"GITHUB_REPOSITORY": REPO, "PR": "14", "DRY_RUN": "true", "GITHUB_STEP_SUMMARY": str(summary)}
                with self.subTest(case=name), patch.dict(os.environ, env, clear=True), \
                        patch.object(sys, "argv", ["sweep"]), patch.object(sweep, "select_prs", return_value=[PR]), \
                        patch.object(sweep, "verified_review_history", return_value=(events, self.threads)), \
                        patch.object(sweep, "permission_checker", return_value=self.writer), \
                        patch.object(sweep, "original_response", return_value=True), \
                        patch.object(sweep, "fetch_lock_events", return_value=locks), patch.object(sweep, "refresh_gates"), \
                        patch.object(sweep, "gh_pages", side_effect=[result]), \
                        patch.object(sweep, "fetch_attempt_jobs") as jobs, patch.object(sweep, "run_gh") as write, \
                        redirect_stdout(StringIO()) as out:
                    self.assertEqual(sweep.main(), 0)
                    jobs.assert_not_called()
                    write.assert_not_called()
                    line = sweep.group_status("recovery", "run_unverifiable")
                    self.assertEqual(out.getvalue().count(line), 1)
                    self.assertIn(f"| #14 | grouped | {line} |", summary.read_text(encoding="utf-8"))

    def test_deleted_index_refuses_the_old_claim_and_the_next_sweep_posts_a_fresh_one(self):
        """Quickstart scenario 14: the manual reset (Q4)."""
        events, locks = self.failed_round()
        without = events[1:]
        for snapshot in ({}, None):
            with patch.object(sweep, "original_response", return_value=True), \
                    self.assertRaises(sweep.GroupRefusal) as refused:
                sweep.validate_group(self.view(without), without, self.writer, 401, snapshot, lock_events=locks)
            self.assertEqual(refused.exception.code, "selection_missing")
        view, write = self.recover(without, locks)
        self.assertIn("POST", write.call_args.args[0])
        fresh = comment(write.call_args.args[0][-1].removeprefix("body="), second=8)
        self.assertIsNone(self.choose(fresh, events[1]))
    def test_duplicate_indexes_do_not_block_inline_sweep(self):
        index, _ = self.published()
        events = [index, dict(index, id=311)]
        self.threads[0]["comments"].append(reply(77, "triage: apply", 4, {"__typename": "User", "login": "owner"}))
        with patch.dict(os.environ, {"GITHUB_REPOSITORY": REPO, "PR": "14", "DRY_RUN": "true"}, clear=True), \
                patch.object(sys, "argv", ["sweep"]), patch.object(sweep, "select_prs", return_value=[PR]), \
                patch.object(sweep, "fetch_timeline", return_value=events), patch.object(sweep, "refresh_gates"), \
                patch.object(sweep, "fetch_threads", return_value=self.threads), \
                patch.object(sweep, "permission_checker", return_value=self.writer), \
                patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), \
                patch.object(sweep, "fetch_triage_runs", return_value=[]), \
                patch.object(sweep, "gh_text", return_value="main"), patch.object(sweep, "run_gh") as run:
            self.assertEqual(sweep.main(), 0)
            run.assert_called_once()
            self.assertEqual(run.call_args.args[0], sweep.dispatch_command(REPO, "main", 14, HEAD, "owner"))

    def test_pre_and_post_validation_bind_actual_user_and_unchanged_threads(self):
        events = self.claimed()
        snapshot = {"evidence": {"head": HEAD}, "unresolved_threads": [], "resolved_threads": []}
        for t in self.threads:
            snapshot["resolved_threads" if t["isResolved"] else "unresolved_threads"].append({
                "thread_id": t["id"], "reply_to_comment_id": t["comments"][0]["databaseId"],
                "decision_line": choices.none_line(t["comments"][0]["databaseId"]),
                "comments": [{"comment_id": c["databaseId"], "body": c["body"], "readable": True}
                             for c in t["comments"]], "needs_action": False})
        with patch.object(sweep, "original_response", return_value=True):
            sweep.validate_group(self.view(events), events, self.writer, 401, snapshot, lock_events=self.locks)
            a, untouched = snapshot["unresolved_threads"]
            b = snapshot["resolved_threads"][0]
            self.assertTrue(a["needs_action"] and b["needs_action"])
            self.assertFalse(untouched["needs_action"])
            self.assertEqual(a["grouped"]["author"], "owner")
            self.assertTrue(b["grouped"]["url"].endswith("#issuecomment-401"))
            self.assertEqual(len(a["comments"]), 2, "no synthetic inline reply")
            self.assertEqual(a["decision"], "apply")
            view = self.view(events)
            sweep.validate_group(view, events, self.writer, 401, lock_events=self.locks)
            items = self.reviewed_outputs()
            for item, row in zip(items[:2], (a, b)):
                item["body"] = "\n".join(row["decision_line"] if line.startswith("Decision ") else line
                                         for line in item["body"].splitlines())
            choices.check_outputs(view, view.response, items)
            for writer, locator in [(lambda _: False, 401), (self.writer, 402)]:
                with self.assertRaises(ValueError):
                    sweep.validate_group(self.view(events), events, writer, locator, lock_events=self.locks)
            with self.assertRaises(ValueError):
                sweep.validate_group(self.view(events), events, self.writer, 401, dict(snapshot, resolved_threads=[]), lock_events=self.locks)
            self.threads[-1]["isOutdated"] = True
            with self.assertRaises(ValueError):
                sweep.validate_group(self.view(events), events, self.writer, 401, lock_events=self.locks)
            self.threads[-1]["isOutdated"] = False
            events.append(dict(events[1], id=403, created_at=at(7), updated_at=at(7)))
            with self.assertRaises(ValueError):
                sweep.validate_group(self.view(events), events, self.writer, 401, lock_events=self.locks)

    def test_later_lock_and_same_second_edit_do_not_authorize_replay(self):
        events = self.claimed()
        source = events[1]
        node = {"databaseId": source["id"], "createdAt": at(4), "lastEditedAt": at(4), "isMinimized": False,
                "author": {"__typename": "User", "login": "owner"}, "body": source["body"]}
        with patch.object(sweep, "gh_text", return_value=json.dumps({"data": {"node": node}})):
            with self.assertRaises(ValueError):
                sweep.validate_group(self.view(events), events, self.writer, 401, lock_events=self.locks)
        rest, independent = lock_event(True, at(7), 7)
        events.append(rest)
        with patch.object(sweep, "original_response", return_value=True), self.assertRaises(sweep.GroupRefusal) as later:
            sweep.validate_group(self.view(events), events, self.writer, 401, lock_events=[*self.locks, independent])
        self.assertEqual(later.exception.code, "lock_multiple")

    def grouped_claim(self, count=30):
        """A claimed verification request for `count` entries (#253) with 52 completed earlier rounds."""
        self.threads = [thread(number) for number in range(11, 11 + count)]
        view = self.view()
        ids = " ".join(f"E{number}" for number in range(11, 11 + count))
        index, source = comment(view.render()), comment(f"triage: resolve {ids} @{view.code}", 401, 4, "owner", "User")
        claim = self.view([index, source])
        with patch.object(sweep, "original_response", return_value=True), \
                patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), patch.object(sweep, "run_gh"):
            self.assertEqual(len(sweep.grouped_decision(claim, [index, source], self.writer, False, load_lock_events=lambda: []).ids), count)
        index.update(body=claim.render(), updated_at=at(5))
        earlier = [(minute, *lock_event(not released, f"2026-12-15T00:{minute:02d}:{30 * released:02d}Z",
                                        2 * minute + released))
                   for minute in range(52) for released in (0, 1)]
        snapshot = {"evidence": {"head": HEAD}, "resolved_threads": [], "unresolved_threads": [
            {"thread_id": t["id"], "reply_to_comment_id": t["comments"][0]["databaseId"], "needs_action": False,
             "comments": [{"comment_id": c["databaseId"], "body": c["body"], "readable": True} for c in t["comments"]]}
            for t in self.threads]}
        return [index, source], earlier, snapshot

    def test_unproven_post_claim_lock_history_is_refused_as_disagreement(self):
        """Reproduces #253: equal routine results, but the REST view misses a post-claim acquisition."""
        claimed, earlier, snapshot = self.grouped_claim()
        start, release, restart = (lock_event(True, at(6), 900), lock_event(False, at(7), 901),
                                   lock_event(True, at(8), 902))
        # The REST view keeps only 24 of the 52 earlier acquisitions, as on #224; the independent view has all.
        rest_earlier = [rest for minute, rest, _ in earlier if minute < 24 or rest["event"] == "unlabeled"]
        independent_earlier = [independent for _, _, independent in earlier]
        cases = {
            "acquisition hidden from REST": ([], [start]),
            "second acquisition hidden from REST": ([start], [start, release, restart]),
        }
        for name, (rest_since, independent_since) in cases.items():
            timeline = [*rest_earlier, *claimed, *(rest for rest, _ in rest_since)]
            lock_events = independent_earlier + [independent for _, independent in independent_since]
            with self.subTest(name), patch.object(sweep, "original_response", return_value=True):
                with self.assertRaises(ValueError) as refused:
                    sweep.validate_group(self.view(timeline), timeline, self.writer, 401,
                                         json.loads(json.dumps(snapshot)), lock_events=lock_events)
                self.assertTrue(str(refused.exception).startswith("Grouped decision preparation: lock_disagrees"),
                                str(refused.exception))

    def test_proven_claim_lock_history_is_accepted_for_one_and_thirty_entries(self):
        """Quickstart scenarios 1 and 3: older omissions alone neither block nor authorize."""
        for count in (1, 30):
            claimed, earlier, snapshot = self.grouped_claim(count)
            start_rest, start_independent = lock_event(True, at(6), 900)
            lock_events = [independent for _, _, independent in earlier] + [start_independent]
            for name, rest_earlier in (("complete", [rest for _, rest, _ in earlier]),
                                       ("older omissions", [rest for minute, rest, _ in earlier
                                                            if minute < 24 or rest["event"] == "unlabeled"])):
                timeline = [*rest_earlier, *claimed, start_rest]
                for stage, rows in (("preparation", json.loads(json.dumps(snapshot))), ("publication", None)):
                    with self.subTest(count=count, history=name, stage=stage), \
                            patch.object(sweep, "original_response", return_value=True):
                        sweep.validate_group(self.view(timeline), timeline, self.writer, 401, rows,
                                             lock_events=lock_events)
                        if rows:
                            self.assertEqual(sum(row["needs_action"] for row in rows["unresolved_threads"]), count)

    def test_claim_lock_codes_stop_preparation_and_publication(self):
        """Quickstart scenario 5, reported in evaluation order after the selection checks."""
        events = self.claimed()
        release, restart = lock_event(False, at(7), 7), lock_event(True, at(8), 8)
        cases = {
            "lock_missing": (events[:-1], []),
            "lock_released": ([*events, release[0]], [*self.locks, release[1]]),
            "lock_multiple": ([*events, release[0], restart[0]], [*self.locks, release[1], restart[1]]),
            "lock_incomplete": (events, None),
        }
        for code, (timeline, lock_events) in cases.items():
            for stage, snapshot in (("preparation", {}), ("publication", None)):
                with self.subTest(code=code, stage=stage), patch.object(sweep, "original_response", return_value=True):
                    with self.assertRaises(sweep.GroupRefusal) as refused:
                        sweep.validate_group(self.view(timeline), timeline, self.writer, 401, snapshot,
                                             lock_events=lock_events)
                    self.assertEqual((refused.exception.stage, refused.exception.code), (stage, code))
        with patch.object(sweep, "original_response", return_value=True), self.assertRaises(ValueError) as first:
            sweep.validate_group(self.view(events), events, self.writer, 402, lock_events=None)
        self.assertEqual(first.exception.code, "claim_mismatch", "a claim failure is reported before the lock history")

    def snapshot(self):
        rows = {"evidence": {"head": HEAD}, "unresolved_threads": [], "resolved_threads": []}
        for t in self.threads:
            rows["resolved_threads" if t["isResolved"] else "unresolved_threads"].append({
                "thread_id": t["id"], "reply_to_comment_id": t["comments"][0]["databaseId"],
                "comments": [{"comment_id": c["databaseId"], "body": c["body"], "readable": True}
                             for c in t["comments"]], "needs_action": False})
        return rows

    def test_choose_records_why_no_response_was_selected(self):
        index, source = self.published()
        tie = comment(source["body"], 402, 4, "writer", "User")
        cases = [
            ("no index", [source], "selection_missing"),
            ("no response", [index], "selection_missing"),
            ("unauthorized only", [index, dict(source, user={"login": "reader", "type": "User"})], "selection_missing"),
            ("unparsable", [index, dict(source, body="triage: apply all")], "selection_missing"),
            ("wrong code", [index, dict(source, body=source["body"][:-12] + "0123456789ab")], "selection_changed"),
            ("unselectable ID", [index, dict(source, body=source["body"].replace("E22", "E999"))], "selection_changed"),
            ("index changed", [dict(index, body=index["body"] + "\nforged"), source], "selection_changed"),
            ("tie", [index, source, tie], "selection_ambiguous"),
            ("selected", [index, source], ""),
        ]
        for name, timeline, code in cases:
            with self.subTest(name):
                view = self.view(timeline)
                selected = view.choose(timeline, self.writer)
                self.assertEqual((selected is None, view.refusal), (bool(code), code))
        events = self.claimed()
        later = dict(events[1], id=403, created_at=at(7), updated_at=at(7))
        for name, timeline, index_change, code in (
                ("newer response", [*events, later], {}, "response_mismatch"),
                ("claim written before the response", events, {"updated_at": at(3)}, "claim_mismatch"),
                ("claim issued before the index", events, {"created_at": at(9)}, "claim_mismatch")):
            with self.subTest(name):
                timeline = [dict(timeline[0], **index_change), *timeline[1:]]
                view = self.view(timeline)
                self.assertIsNone(view.choose(timeline, self.writer))
                self.assertEqual(view.refusal, code)

    def test_each_failed_grouped_check_reports_its_own_code(self):
        """Quickstart scenario 6: the first failed check, in evaluation order, and nothing sensitive."""
        events = self.claimed()
        later = dict(events[1], id=403, created_at=at(7), updated_at=at(7))
        for stage in ("preparation", "publication"):
            cases = [
                ("selection_missing", events, {"writer": lambda _: False}),
                ("selection_changed", events, {"outdated": True}),
                ("claim_mismatch", events, {"locator": 402}),
                ("response_mismatch", [*events, later], {}),
                ("original_unverified", events, {"original": False}),
                ("several", events, {"writer": lambda _: False, "locator": 402, "original": False,
                                     "head": "b" * 40}),
            ]
            if stage == "preparation":
                cases += [("checkout_changed", events, {"head": "b" * 40}),
                          ("threads_changed", events, {"drop_rows": True})]
            for code, timeline, change in cases:
                rows = self.snapshot() if stage == "preparation" else None
                if rows and change.get("head"):
                    rows["evidence"]["head"] = change["head"]
                if rows and change.get("drop_rows"):
                    rows["resolved_threads"] = []
                self.threads[-1]["isOutdated"] = bool(change.get("outdated"))
                with self.subTest(stage=stage, code=code):
                    with patch.object(sweep, "original_response", return_value=change.get("original", True)), \
                            self.assertRaises(sweep.GroupRefusal) as refused:
                        sweep.validate_group(self.view(timeline), timeline, change.get("writer", self.writer),
                                             change.get("locator", 401), rows, lock_events=self.locks)
                    expected = "selection_missing" if code == "several" else code
                    self.assertEqual((refused.exception.stage, refused.exception.code), (stage, expected))
                    self.assertNotIn("owner", str(refused.exception))
                    self.assertNotIn(self.view(events).code, str(refused.exception))
            self.threads[-1]["isOutdated"] = False

    def test_sweep_reports_a_refused_grouped_response_once(self):
        index, source = self.published()
        cases = [("refused response", [index, dict(source, body=source["body"][:-12] + "0123456789ab")],
                  sweep.group_status("selection", "selection_changed")),
                 ("no response attempt", [index], None)]
        for name, events, line in cases:
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                summary = Path(tmp) / "summary.md"
                env = {"GITHUB_REPOSITORY": REPO, "PR": "14", "DRY_RUN": "true", "GITHUB_STEP_SUMMARY": str(summary)}
                with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", ["sweep"]), \
                        patch.object(sweep, "select_prs", return_value=[PR]), \
                        patch.object(sweep, "fetch_timeline", return_value=events), \
                        patch.object(sweep, "refresh_gates"), \
                        patch.object(sweep, "fetch_threads", return_value=self.threads), \
                        patch.object(sweep, "permission_checker", return_value=self.writer), \
                        patch.object(sweep, "fetch_recent_triage_runs", return_value=[]), \
                        patch.object(sweep, "fetch_triage_runs", return_value=[]), \
                        patch.object(sweep, "fetch_lock_events", side_effect=AssertionError("no claim, no lock read")), \
                        patch.object(sweep, "gh_text", return_value="main"), \
                        patch.object(sweep, "run_gh"), redirect_stdout(StringIO()) as out:
                    self.assertEqual(sweep.main(), 0)
                self.assertNotIn("::error::", out.getvalue())
                if line:
                    self.assertEqual(out.getvalue().count(line), 1)
                    self.assertIn(f"| #14 | grouped | {line} |", summary.read_text(encoding="utf-8"))
                    self.assertNotIn("owner", line)
                else:
                    self.assertNotIn("Grouped decision", out.getvalue())

    def reviewed_outputs(self, action="apply"):
        items = []
        for key in ("E11", "E22"):
            audit = f"Decision {key}: {action} by `owner` ([source](https://github.com/octo/repo/pull/14#issuecomment-401))"
            status = "Not applied: documented exception." if action == "reject" else "Applied in `fix(example): handle null`."
            items.append({"type": "reply_to_pull_request_review_comment", "comment_id": int(key[1:]),
                          "body": f"{status}\n\n{audit}\n\nEvidence: passed at `{HEAD[:12]}`: regression case.",
                          "output_id": f"reply-{key}"})
        items.append({"type": "resolve_pull_request_review_thread", "thread_id": "PRRT_11",
                      "depends-on": "reply-E11"})
        return items

    def test_draft_requires_an_audit_on_every_original_thread_before_resolution(self):
        events = self.claimed()
        view = self.view(events)
        selected = view.choose(events, self.writer)
        items = self.reviewed_outputs()
        choices.check_outputs(view, selected, items)
        for invalid in [items[1:], items + [items[0]], items + [dict(items[-1], thread_id="PRRT_22")],
                        items + [dict(items[-1], thread_id="PRRT_33")], items[:2] + [dict(items[2], **{"depends-on": "other"})],
                        [dict(items[0], body=items[0]["body"].replace("401", "402")), *items[1:]],
                        [dict(items[0], body=items[0]["body"].replace(HEAD[:12], "b" * 12)), *items[1:]],
                        [dict(items[0], body=items[0]["body"].replace("passed at", "unavailable at")), *items[1:]],
                        [dict(items[0], body=items[0]["body"].split("Evidence:")[0]), *items[1:]]]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                choices.check_outputs(view, selected, invalid)
        handoff = dict(items[0], body=blocked(decision="issuecomment-401") + "\n\n" + items[0]["body"].splitlines()[2])
        choices.check_outputs(view, selected, [handoff, items[1]])
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, [handoff, *items[1:]])
        for old, new in [("feature", "wrong"), (HEAD, "b" * 40), ("E11:", "E33:"),
                         ("issuecomment-401", "discussion_r401"), ("triage: apply", "looks fine"),
                         ("**Evidence:**", "missing"), ("**Recommended:**", "missing")]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                choices.check_outputs(view, selected, [dict(handoff, body=handoff["body"].replace(old, new, 1)), items[1]])
        push = {"type": "push_to_pull_request_branch", "output_id": "push"}
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, [push, *items])
        for item in items[:2]:
            item["depends-on"] = "push"
        # Starting-head success never covers a patch pushed this round.
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, [push, *items])
        for item in items[:2]:
            item["body"] = item["body"].replace(f"at `{HEAD[:12]}`", "on matching patch")
        choices.check_outputs(view, selected, [push, *items])
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, items)

    def test_only_verified_group_completion_retires_the_escalation_boundary(self):
        events = self.claimed()
        thread = self.threads[0]
        thread["isResolved"] = True
        thread["comments"].insert(1, reply(77, "triage: reject", 1, {"__typename": "User", "login": "owner"}))
        thread["comments"].append(reply(201, self.reviewed_outputs()[0]["body"] + FOOTER, 8))
        states = {}
        for verified in (True, False):
            with patch.object(sweep, "original_response", return_value=verified):
                checked = sweep.with_group_history(REPO, 14, [thread], events, self.writer)
                states[verified] = sweep.thread_state(checked[0], self.writer).state
        self.assertNotEqual(states[True], states[False])
        self.assertEqual(states[True], "handled")

    def test_only_authenticated_completed_associations_clear_resolved_escalations(self):
        events = self.claimed()
        self.threads[0]["isResolved"] = True
        items = self.reviewed_outputs()
        a, b, _ = self.threads
        a["comments"].append(reply(201, items[0]["body"] + FOOTER, 8))
        b["comments"].append(reply(202, items[1]["body"].replace("Applied in", "🙋 **Escalated:**") + FOOTER, 8))

        def counts():
            threads = sweep.with_group_history(REPO, 14, self.threads, events, self.writer)
            return sweep.review_thread_counts(threads, self.writer)

        with patch.object(sweep, "original_response", return_value=True):
            self.assertEqual(counts(), (2, ["PRRT_22", "PRRT_33"]))
            a["isResolved"] = False
            partial = sweep.with_group_history(REPO, 14, self.threads, events, self.writer)
            waiting = sweep.decision_view(REPO, PR, partial, self.writer, events)
            self.assertIn("resolution pending", waiting.render())
            self.assertNotIn("E11", waiting.selectable)
            a["isResolved"] = True
            for override in [{"author": {"login": "owner", "__typename": "User"}},
                             {"body": items[1]["body"] + FOOTER}, {"body": items[0]["body"]},
                             {"body": items[0]["body"] + FOOTER + "\n<!-- gh-aw-agentic-workflow: workflow_id: other -->"},
                             {"lastEditedAt": at(10)}, {"isMinimized": True}]:
                original = a["comments"][-1]
                a["comments"][-1] = dict(original, **override)
                self.assertEqual(counts()[0], 3)
                a["comments"][-1] = original
            self.assertEqual(counts()[0], 2)
            a["comments"].append(reply(203, "triage: apply", 9, {"__typename": "User", "login": "owner"}))
            self.assertEqual(counts()[0], 3)
            a["comments"].pop()
            a["comments"].append(reply(204, "🙋 **Escalated:** new issue" + FOOTER, 10))
            self.assertEqual(counts()[0], 3)
            a["comments"].pop()
        with patch.object(sweep, "original_response", return_value=False):
            self.assertEqual(counts()[0], 3)

    def test_a_missing_round_start_no_longer_blocks_the_shared_read(self):
        """FR-006: the escalation's missing lock event is not evidence; no label history is read."""
        t = self.threads[0]
        t["isResolved"] = True
        t["comments"].insert(1, reply(77, "triage: reject", 1, {"__typename": "User", "login": "owner"}))
        t["comments"].append(reply(78, "Later reply." + FOOTER, 5))
        events = [{"event": "labeled", "label": {"name": sweep.LOCK_LABEL}, "created_at": at(4)}]
        report = {}
        with patch.object(sweep, "fetch_timeline", return_value=events), \
                patch.object(sweep, "fetch_threads", return_value=self.threads), \
                patch.object(sweep, "_review_head", return_value=HEAD), \
                patch.object(sweep, "_pr_nodes", side_effect=AssertionError("no label history")):
            _, threads = sweep.verified_review_history(REPO, 14, self.writer, head=HEAD, reader="publish", report=report)
        self.assertEqual((report["coverage"], report["labels"]), ("complete", "removed"))
        self.assertEqual(len(threads), len(self.threads))

    def test_grouped_permission_failure_is_one_line_without_the_login(self):
        locked = dict(PR, labels=[{"name": sweep.LOCK_LABEL}])
        env = {"GITHUB_REPOSITORY": REPO, "PR": "14", "GITHUB_RUN_ATTEMPT": "1", "DECISION_ID": "401",
               "THREADS_JSON": "snapshot.json", "GH_AW_AGENT_OUTPUT": "detected.json"}
        failure = sweep.PermissionUnavailable("Cannot confirm repository permission for @owner; retry later.")
        for mode, stage in (("--prepare-group", "preparation"), ("--verify-decisions", "publication")):
            with self.subTest(mode=mode), patch.dict(os.environ, env, clear=True), \
                    patch.object(sys, "argv", ["sweep", mode]), patch.object(sweep, "select_prs", return_value=[locked]), \
                    patch.object(sweep, "permission_checker", return_value=self.writer), \
                    patch.object(sweep, "verified_review_history", side_effect=failure), \
                    redirect_stdout(StringIO()) as out:
                self.assertEqual(sweep.main(), 1)
            line = sweep.group_status(stage, "authority_unavailable", action=sweep.history_error(failure))
            self.assertEqual(out.getvalue(), f"::error::{line}\n")
            self.assertNotIn("owner", out.getvalue())

    def test_failed_original_lookup_reports_one_redacted_grouped_error(self):
        events = self.claimed()
        locked = dict(PR, labels=[{"name": sweep.LOCK_LABEL}])
        env = {"GITHUB_REPOSITORY": REPO, "PR": "14", "GITHUB_RUN_ATTEMPT": "1", "DECISION_ID": "401",
               "THREADS_JSON": "snapshot.json", "GH_AW_AGENT_OUTPUT": "detected.json"}
        source = events[1]
        node = {"databaseId": source["id"], "createdAt": source["created_at"], "lastEditedAt": None,
                "isMinimized": False, "author": {"__typename": "User", "login": "owner"}, "body": source["body"]}
        responses = {
            "failed request": subprocess.CalledProcessError(1, ["gh"], stderr=source["body"]),
            "invalid JSON": source["body"],
            "missing fields": json.dumps({"data": {"node": {"databaseId": source["id"]}}}),
            "incorrect field types": json.dumps({"data": {"node": dict(node, isMinimized=None)}}),
            "partial response": json.dumps({"data": {"node": node}, "errors": [{"message": source["body"]}]}),
        }
        for mode, stage in (("--prepare-group", "preparation"), ("--verify-decisions", "publication")):
            for name, response in responses.items():
                with self.subTest(mode=mode, failure=name), patch.dict(os.environ, env, clear=True), \
                        patch.object(sys, "argv", ["sweep", mode]), patch.object(sweep, "select_prs", return_value=[locked]), \
                        patch.object(sweep, "verified_review_history", return_value=(events, self.threads)), \
                        patch.object(sweep, "permission_checker", return_value=self.writer), \
                        patch.object(sweep, "fetch_lock_events", return_value=self.locks), \
                        patch.object(sweep, "gh_text", side_effect=[response]) as lookup, \
                        patch.object(Path, "read_text", return_value=json.dumps(self.snapshot())) as read, \
                        patch.object(Path, "write_text") as write, redirect_stdout(StringIO()) as out:
                    self.assertEqual(sweep.main(), 1)
                    lookup.assert_called_once()
                    write.assert_not_called()
                    if stage == "publication":
                        read.assert_not_called()
                    self.assertEqual(out.getvalue(), f"::error::{sweep.group_status(stage, 'original_unverified')}\n")

    def test_grouped_history_preserves_the_permission_failure_reason(self):
        locked = dict(PR, labels=[{"name": sweep.LOCK_LABEL}])
        failure = sweep.PermissionUnavailable("Cannot confirm repository permission for @owner.")
        env = {"GITHUB_REPOSITORY": REPO, "PR": "14", "GITHUB_RUN_ATTEMPT": "1"}
        for mode, stage in (("--prepare-group", "preparation"), ("--verify-decisions", "publication"),
                            ("--verify-decisions", "")):
            inputs = dict(env, DECISION_ID="401") if stage else dict(env, INLINE_GUARDS='[{"thread":"PRRT_11"}]')
            with self.subTest(mode=mode, grouped=bool(stage)), patch.dict(os.environ, inputs, clear=True), \
                    patch.object(sys, "argv", ["sweep", mode]), patch.object(sweep, "select_prs", return_value=[locked]), \
                    patch.object(sweep, "_read_review_history", side_effect=failure), redirect_stdout(StringIO()) as out:
                self.assertEqual(sweep.main(), 1)
                action = sweep.history_error(failure if stage else sweep.HistoryIncomplete("permission unavailable"))
                line = sweep.group_status(stage, "authority_unavailable", action=action) if stage else action
                errors = [item for item in out.getvalue().splitlines() if item.startswith("::error::")]
                self.assertEqual(errors, [f"::error::{line}"])
                self.assertNotIn("@owner", out.getvalue())

    def test_live_publication_requires_fresh_permission_and_output_associations(self):
        events = self.claimed()
        locked = dict(PR, state="open", draft=False, labels=[{"name": sweep.LOCK_LABEL}])
        items = self.reviewed_outputs()
        with patch.dict(os.environ, {"GITHUB_REPOSITORY": REPO, "PR": "14", "GITHUB_RUN_ATTEMPT": "1",
                                     "DECISION_ID": "401", "BLOCKED_USERS": "", "GH_AW_AGENT_OUTPUT": "detected.json"}, clear=True), \
                patch.object(sys, "argv", ["sweep", "--verify-decisions"]), \
                patch.object(sweep, "select_prs", return_value=[locked]), \
                patch.object(sweep, "fetch_timeline", return_value=events), \
                patch.object(sweep, "fetch_threads", return_value=self.threads), \
                patch.object(sweep, "permission_checker", return_value=self.writer), \
                patch.object(sweep, "original_response", return_value=True), \
                patch.object(sweep, "fetch_lock_events", return_value=self.locks) as read_locks, \
                patch.object(Path, "read_text", side_effect=lambda **kw: json.dumps({"items": items})):
            self.assertEqual(sweep.main(), 0)
            read_locks.assert_called_with(REPO, 14, HEAD)
            with patch.object(sweep, "fetch_lock_events", side_effect=sweep.HistoryIncomplete("lock history unavailable")), \
                    redirect_stdout(StringIO()) as out:
                self.assertEqual(sweep.main(), 1)
            errors = [line for line in out.getvalue().splitlines() if line.startswith("::error::")]
            self.assertEqual(errors, ["::error::" + sweep.group_status("publication", "lock_incomplete")])
            for change, code in (({"BLOCKED_USERS": "OWNER"}, "selection_missing"), ({}, "outputs_invalid")):
                if not change:
                    items.pop(0)
                with self.subTest(code=code), patch.dict(os.environ, change), redirect_stdout(StringIO()) as out:
                    self.assertEqual(sweep.main(), 1)
                errors = [line for line in out.getvalue().splitlines() if line.startswith("::error::")]
                self.assertEqual(errors, ["::error::" + sweep.group_status("publication", code)])
            # A rerun attempt is refused before any grouped check, as before.
            with patch.dict(os.environ, {"GITHUB_RUN_ATTEMPT": "2"}), self.assertRaises(ValueError) as rerun:
                sweep.main()
            self.assertNotIsInstance(rerun.exception, sweep.GroupRefusal)

    def test_resolve_and_reject_are_not_interchangeable(self):
        events = self.claimed()
        view = self.view(events)
        selected = view.choose(events, self.writer)
        for action in ("resolve", "reject"):
            requested = selected._replace(action=action, reason="documented exception" if action == "reject" else "")
            items = self.reviewed_outputs(action)
            choices.check_outputs(view, requested, items)
            items[0]["body"] = items[0]["body"].replace("Not applied:", "Applied in").replace("Applied in `", "Not applied: `")
            with self.assertRaises(ValueError):
                choices.check_outputs(view, requested, items)

    def test_grouped_resolve_permits_no_branch_push_even_with_a_verified_reply(self):
        events = self.claimed("resolve")
        view = self.view(events)
        selected = view.choose(events, self.writer)
        items = self.reviewed_outputs("resolve")
        choices.check_outputs(view, selected, items)
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, [*items, {"type": "push_to_pull_request_branch", "output_id": "p"}])

    def test_grouped_rejection_requires_dismissal_and_clears_only_audited_threads(self):
        events = self.claimed("reject")
        view = self.view(events)
        selected = view.choose(events, self.writer)
        items = self.reviewed_outputs("reject")
        choices.check_outputs(view, selected, items)
        blocked_reply = dict(items[0], body="🙋 **Escalated:** retry\n" + choices.audit_line(view.url, "E11", selected))
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, [blocked_reply, items[1]])
        self.threads[0]["isResolved"] = True
        with patch.object(sweep, "original_response", return_value=True):
            for i, item in enumerate(items[:2]):
                self.threads[i]["comments"].append(reply(601 + i, item["body"] + FOOTER, 10))
                checked = sweep.with_group_history(REPO, 14, self.threads, events, self.writer)
                # The selected finding this round hasn't answered yet waits on triage, not on a person (US1).
                self.assertEqual(sweep.review_thread_counts(checked, self.writer), (2 - i, ["PRRT_33"]))
                self.assertEqual([sweep.thread_state(t, self.writer).state for t in checked],
                                 ["handled", "handled" if i else "follow", "human"])
                current = sweep.decision_view(REPO, PR, checked, self.writer, events)
                self.assertIsNone(current.choose(events, self.writer))
                self.assertNotIn("E11", current.entries)

    def test_no_extra_targets_in_a_guarded_round(self):
        events = self.claimed()
        view = self.view(events)
        selected = view.choose(events, self.writer)
        items = self.reviewed_outputs()
        guard = {"root": 11, "thread": "PRRT_11", "action": "apply", "head": HEAD,
                 "resolved": False, "previous": ""}
        for outside in (dict(items[0], comment_id=900), dict(items[2], thread_id="PRRT_other")):
            with self.subTest(outside=outside), self.assertRaises(ValueError):
                choices.check_outputs(view, selected, [*items, outside])
            with self.subTest(outside=outside), self.assertRaises(ValueError):
                choices.check_inline_outputs([guard], [items[0], items[2], outside])

    def test_only_independently_locked_inline_actions_may_share_a_group(self):
        events = self.claimed()
        view = self.view(events)
        selected = view.choose(events, self.writer)
        thread, escalation, _ = view.entries["E33"]
        view.entries["E33"] = (thread, escalation, "apply")
        items = self.reviewed_outputs()
        source = f"{view.url}#discussion_r333"
        reply33 = dict(items[0], comment_id=33, output_id="other", body=f"Applied in fix.\nEvidence: passed at "
                                                                           f"`{HEAD[:12]}`: test.\n{choices.recheck_line(33, source)}")
        close33 = dict(items[-1], thread_id="PRRT_33", **{"depends-on": "other"})
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, [*items, reply33, close33])
        guard = {"root": 33, "thread": "PRRT_33", "action": "apply", "head": HEAD,
                 "resolved": False, "previous": "", "source": source}
        choices.check_outputs(view, selected, [*items, reply33, close33], [guard])
        for body in (reply33["body"].rsplit("\n", 1)[0], reply33["body"] + f"\n{choices.none_line(33)}"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                choices.check_outputs(view, selected, [*items, dict(reply33, body=body), close33], [guard])
        audited = [dict(i, body=i["body"].replace(choices.audit_line(view.url, f"E{i['comment_id']}", selected),
                                                  choices.recheck_line(i["comment_id"], source)))
                   if i["type"] == "reply_to_pull_request_review_comment" else i for i in items]
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, audited)
        extra = [dict(i, body=i["body"] + f"\n{choices.recheck_line(i['comment_id'], source)}")
                 if i["type"] == "reply_to_pull_request_review_comment" else i for i in items]
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, extra)
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, [*items, dict(reply33, body="OK"), close33], [guard])

    def test_group_handoff_stays_linked_and_is_never_a_second_approval(self):
        events = self.claimed()
        a = self.threads[0]
        audit = self.reviewed_outputs()[0]["body"].splitlines()[2]
        a["comments"].append(reply(302, blocked(decision="issuecomment-401") + "\n\n" + audit + FOOTER, 8))
        with patch.object(sweep, "original_response", return_value=True):
            threads = sweep.with_group_history(REPO, 14, [a], events, self.writer)
        for sha in (HEAD, "b" * 40):
            for resolved in (False, True):
                threads[0]["isResolved"] = resolved
                view = sweep.decision_view(REPO, dict(PR, head=dict(PR["head"], sha=sha)), threads, self.writer, events)
                self.assertEqual(view.selectable, set())
                self.assertIn("[handoff](https://github.com/octo/repo/pull/14#discussion_r302)", view.render())
                self.assertIn("`feature`", view.render())
                self.assertIn("`aaaaaaa`", view.render())
                self.assertIn("Next: maintainer", view.render())
                self.assertEqual(sweep.review_thread_counts(threads, self.writer), (1, ["PRRT_11"]))
        with patch.object(sweep, "original_response", return_value=False):
            threads = sweep.with_group_history(REPO, 14, [a], events, self.writer)
            self.assertNotIn("[handoff]", sweep.decision_view(REPO, PR, threads, self.writer, events).render())

    def test_inline_handoff_is_keyed_to_real_thread_decision_and_revision(self):
        owner = {"__typename": "User", "login": "owner"}
        a = self.threads[0]
        a["comments"].append(dict(reply(77, "triage: apply", 4, owner),
                                  url="https://github.com/octo/repo/pull/14#discussion_r77"))
        a["comments"].append(reply(302, blocked() + FOOTER, 6))
        for _ in range(3):
            view = self.view()
            self.assertNotIn("E11", view.selectable)
            self.assertEqual(view.render().count("[handoff]"), 1)
        for override in [{"body": blocked(root=22) + FOOTER}, {"body": blocked(decision="discussion_r78") + FOOTER},
                         {"body": blocked() + FOOTER + "\n<!-- gh-aw-agentic-workflow: workflow_id: other -->"},
                         {"author": owner}, {"lastEditedAt": at(9)}]:
            old = a["comments"][-1]
            a["comments"][-1] = dict(old, **override)
            self.assertNotIn("[handoff]", self.view().render())
            a["comments"][-1] = old
        a["comments"].append(reply(78, "triage: apply", 10, owner))
        self.assertIn("Next: triage", self.view().render())
        self.assertEqual(sweep.awaited_decision(a, self.writer)["databaseId"], 78)

    def test_first_inline_apply_needs_proof_and_ordered_writes(self):
        guard = {"thread": "PRRT_11", "root": 11, "source": "https://github.com/octo/repo/pull/14#discussion_r77",
                 "branch": "feature", "head": HEAD, "action": "apply", "previous": "", "resolved": False}
        bare = {"type": "reply_to_pull_request_review_comment", "comment_id": 11, "body": "Applied in fix.",
                "output_id": "reply"}
        close = {"type": "resolve_pull_request_review_thread", "thread_id": "PRRT_11", "depends-on": "reply"}
        link = "\n" + choices.recheck_line(11, guard["source"])
        bare["body"] += link
        proof = dict(bare, body=f"Applied in fix.\nEvidence: passed at `{HEAD[:12]}`: focused regression.{link}")
        push = {"type": "push_to_pull_request_branch", "output_id": "push"}
        patch = dict(bare, body=f"Applied in fix.\nEvidence: passed on matching patch: focused regression.{link}")
        # The reply carries exactly the guard's link: not none, another decision or another PR (FR-003).
        for body in (proof["body"].removesuffix(link), proof["body"] + "\n" + choices.none_line(11),
                     proof["body"].replace("discussion_r77", "discussion_r78"),
                     proof["body"] + "\n" + choices.recheck_line(11, guard["source"].replace("77", "78")),
                     proof["body"].replace("Decision E11", "Decision E22"),
                     proof["body"].replace("pull/14", "pull/15")):
            with self.subTest(body=body), self.assertRaises(ValueError):
                choices.check_inline_outputs([guard], [dict(proof, body=body), close])
        for items in ([bare, close], [proof, dict(close, **{"depends-on": "other"})], [push, patch, close],
                      [push, dict(proof, **{"depends-on": "push"}), close]):
            with self.subTest(items=items), self.assertRaises(ValueError):
                choices.check_inline_outputs([guard], items)
        choices.check_inline_outputs([guard], [proof, close])
        choices.check_inline_outputs([guard], [push, dict(patch, **{"depends-on": "push"}), close])
        choices.check_inline_outputs([dict(guard, action="instructions")], [dict(bare, body="Not applied: as requested." + link), close])
        choices.check_inline_outputs([dict(guard, action="instructions")], [proof, close])
        # An acknowledgment alone is no outcome for instructions (P283b Q9).
        for body, closure in (("", close), ("Instructions carried out." + link, close),
                              ("Instructions carried out." + link, dict(close, **{"depends-on": "other"})),
                              ("Applied in unverified fix." + link, close), ("Not applied: as requested.", close)):
            with self.subTest(body=body), self.assertRaises(ValueError):
                choices.check_inline_outputs([dict(guard, action="instructions")], [dict(bare, body=body), closure])

    def test_pending_handoff_question_is_independent_of_other_grouped_actions(self):
        owner = {"__typename": "User", "login": "owner"}
        a = self.threads[0]
        a["comments"] += [dict(reply(77, "triage: apply", 4, owner),
                               url="https://github.com/octo/repo/pull/14#discussion_r77"),
                          reply(302, blocked() + FOOTER, 6), reply(78, "triage: explain limits?", 7, owner)]
        view = self.view()
        self.assertIn("explain · Next: triage", view.render())
        self.assertEqual(view.selectable, {"E22", "E33"})
        selected = choices.Response(402, "owner", at(9), "reject", ("E22",), view.code, "Not applicable")
        items = [{"type": "reply_to_pull_request_review_comment", "comment_id": 11,
                  "body": "💬 **Explained** ([question](https://github.com/octo/repo/pull/14#discussion_r78)): limits"},
                 {"type": "reply_to_pull_request_review_comment", "comment_id": 22, "output_id": "r",
                  "body": "Not applied: Not applicable\n" + choices.audit_line(view.url, "E22", selected)},
                 {"type": "resolve_pull_request_review_thread", "thread_id": "PRRT_22", "depends-on": "r"}]
        guard = {"root": 11, "thread": "PRRT_11", "action": "explain", "head": HEAD, "resolved": False,
                 "source": "https://github.com/octo/repo/pull/14#discussion_r78"}
        choices.check_outputs(view, selected, items, [guard])
        with self.assertRaises(ValueError):
            choices.check_outputs(view, selected, [*items, dict(items[-1], thread_id="PRRT_11")], [guard])
        a["comments"].append(reply(303, items[0]["body"] + FOOTER, 10))
        self.assertIn("[handoff]", self.view().render())

    def test_successful_inline_recheck_stays_visible_until_resolution_lands(self):
        url = "https://github.com/octo/repo/pull/14#discussion_r"
        owner = {"__typename": "User", "login": "owner"}
        a = self.threads[0]
        self.threads = [a]
        a["comments"] += [dict(reply(77, "triage: apply", 4, owner), url=url + "77"),
                          reply(302, blocked() + FOOTER, 6),
                          dict(reply(78, "triage: apply", 7, owner), url=url + "78"),
                          reply(303, f"Applied in fix.\nDecision E11: [decision]({url}78)\n"
                                     "Evidence: passed at `bbbbbbbbbbbb`: regression." + FOOTER, 9)]
        pending = self.view()
        self.assertIn("1 outstanding", pending.render())
        self.assertIn(f"[apply recorded]({url}303), resolution pending · Next: maintainer", pending.render())
        self.assertFalse(pending.selectable)
        self.assertIsNone(sweep.awaited_decision(a, self.writer))
        a["isResolved"] = True
        self.assertIn("0 outstanding", self.view().render())

    def test_inline_publication_requires_one_handoff_and_evidence_on_recheck(self):
        source = "https://github.com/octo/repo/pull/14#discussion_r77"
        guard = {"thread": "PRRT_11", "root": 11, "source": source, "branch": "feature", "head": HEAD,
                 "previous": "", "resolved": False}
        answer = {"type": "reply_to_pull_request_review_comment", "comment_id": 11, "body": blocked(),
                  "output_id": "reply"}
        close = {"type": "resolve_pull_request_review_thread", "thread_id": "PRRT_11", "depends-on": "reply"}
        choices.check_inline_outputs([guard], [answer])
        for items in [[answer, answer], [answer, close], [close], [dict(answer, body=blocked(branch="wrong"))]]:
            with self.assertRaises(ValueError):
                choices.check_inline_outputs([guard], items)
        guard["previous"] = choices.handoff(answer).line()
        with self.assertRaises(ValueError):
            choices.check_inline_outputs([guard], [answer])
        guard.update(head="b" * 40, source=source.replace("77", "78"))
        fresh = dict(answer, body=blocked(decision="discussion_r78", sha=guard["head"]))
        choices.check_inline_outputs([guard], [fresh])
        with self.assertRaises(ValueError):
            choices.check_inline_outputs([guard], [dict(answer, body="Applied in old.\nEvidence: passed at `aaaaaaaaaaaa`: CI"), close])
        proof = dict(answer, body="Applied in fix.\nEvidence: passed at `bbbbbbbbbbbb`: focused regression.")
        with self.assertRaises(ValueError):
            choices.check_inline_outputs([guard], [proof, close])
        proof["body"] += f"\nDecision E11: [decision]({guard['source']})"
        choices.check_inline_outputs([guard], [proof, close])
        guard["resolved"] = True
        choices.check_inline_outputs([guard], [proof])
        with self.assertRaises(ValueError):
            choices.check_inline_outputs([guard], [proof, close])

    def test_safe_output_guard_rechecks_live_branch_and_inline_source(self):
        url = "https://github.com/octo/repo/pull/14#discussion_r77"
        source = dict(reply(77, "triage: apply", 4, {"__typename": "User", "login": "owner"}), url=url)
        self.threads[0]["comments"].append(source)
        locked = dict(PR, state="open", draft=False, labels=[{"name": sweep.LOCK_LABEL}])
        root = self.threads[0]["comments"][0]
        guard = {"thread": "PRRT_11", "root": 11, "source": url, "branch": "feature",
                 "head": HEAD, "previous": "", "resolved": False, "action": "apply",
                 "revision": sweep.root_revision(root)}
        items = [{"type": "reply_to_pull_request_review_comment", "comment_id": 11, "body": blocked()}]
        env = {"GITHUB_REPOSITORY": REPO, "PR": "14", "GITHUB_RUN_ATTEMPT": "1",
               "GH_AW_AGENT_OUTPUT": "detected.json", "INLINE_GUARDS": json.dumps([guard])}
        with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", ["sweep", "--verify-decisions"]), \
                patch.object(sweep, "select_prs", return_value=[locked]), \
                patch.object(sweep, "fetch_timeline", return_value=[]), \
                patch.object(sweep, "fetch_threads", return_value=self.threads), \
                patch.object(sweep, "permission_checker", return_value=self.writer), \
                patch.object(Path, "read_text", return_value=json.dumps({"items": items})) as read, \
                patch.object(sweep, "run_gh", side_effect=AssertionError("validator must never write")):
            self.assertEqual(sweep.main(), 0)
            read.assert_called_once()
            index, _ = self.published()
            with patch.object(sweep, "fetch_timeline", return_value=[index, dict(index, id=311)]):
                self.assertEqual(sweep.main(), 0)
            with patch.dict(os.environ, {"BLOCKED_USERS": "owner"}), self.assertRaises(ValueError):
                sweep.main()
            with patch.dict(locked["head"], {"ref": "other"}), self.assertRaises(ValueError) as inline:
                sweep.main()
            self.assertNotIsInstance(inline.exception, sweep.GroupRefusal, "inline-only errors are unchanged")
            with patch.dict(source, {"body": "triage: leave this unchanged"}), self.assertRaises(ValueError):
                sweep.main()
            # The guard binds the finding the agent saw: an edit to its root after the snapshot, or a guard
            # without that binding, refuses publication.
            for changes in ({"lastEditedAt": at(5)}, {"body": root["body"] + " Also rename it."}):
                with self.subTest(root=changes), patch.dict(root, changes), \
                        self.assertRaisesRegex(ValueError, "review thread changed"):
                    sweep.main()
            unbound = {k: v for k, v in guard.items() if k != "revision"}
            with patch.dict(os.environ, {"INLINE_GUARDS": json.dumps([unbound])}), \
                    self.assertRaisesRegex(ValueError, "review thread changed"):
                sweep.main()
            # The guard records the decision's wording; lock times never decide which one governs (FR-006).
            lock = {"event": "labeled", "label": {"name": sweep.LOCK_LABEL}, "created_at": at(5)}
            for events in ([], [lock] * 1000):
                with patch.object(sweep, "fetch_timeline", return_value=events), \
                        patch.object(sweep, "fetch_lock_events", side_effect=AssertionError("no lock history")):
                    source["lastEditedAt"] = at(4)
                    with self.assertRaises(ValueError) as unrecorded:
                        sweep.main()
                    self.assertIn("decision changed", str(unrecorded.exception))
                    with patch.dict(os.environ, {"INLINE_GUARDS": json.dumps([dict(guard, edited=at(4))])}):
                        self.assertEqual(sweep.main(), 0)
                        source["lastEditedAt"] = at(6)
                        with self.assertRaises(ValueError) as edited:
                            sweep.main()
                        self.assertIn("decision changed", str(edited.exception))
                    source["lastEditedAt"] = None
            # A newer decision during the round refuses the old guard and stays pending.
            newer = dict(source, databaseId=78, url=url[:-1] + "8", createdAt=at(7))
            self.threads[0]["comments"].append(newer)
            with self.assertRaises(ValueError):
                sweep.main()
            self.assertEqual(sweep.thread_state(self.threads[0], self.writer).decision.url, newer["url"])
            self.threads[0]["comments"].remove(newer)
            # A linked apply reply without a verified fix isn't repeat delivery: the same decision stays pending,
            # so its guard stays publishable (US1 scenario 4).
            unproven = reply(399, f"Applied in abc1234.\n{choices.recheck_line(11, url)}" + FOOTER, 7)
            self.threads[0]["comments"].append(unproven)
            state = sweep.thread_state(self.threads[0], self.writer)
            self.assertEqual((state.state, state.reason, state.decision.url), ("follow", "", url))
            self.assertEqual(sweep.main(), 0)
            # An edit to the decision after that reply still refuses the guard (FR-007).
            with patch.dict(source, {"lastEditedAt": at(8)}), self.assertRaisesRegex(ValueError, "decision changed"):
                sweep.main()
            done = reply(400, f"Applied in fix.\nEvidence: passed at `{HEAD[:12]}`: test.\n"
                              f"{choices.recheck_line(11, url)}" + FOOTER, 8)
            self.threads[0]["comments"].append(done)
            with self.assertRaises(ValueError) as repeat:
                sweep.main()
            self.assertIn("nothing to publish", str(repeat.exception))
            for changes in ({"lastEditedAt": at(9)}, {"isMinimized": True}):
                with self.subTest(changes=changes), patch.dict(done, changes):
                    self.assertEqual(sweep.main(), 0)
            with patch.dict(done, {"body": f"{done['body']}\n{choices.recheck_line(11, newer['url'])}"}), \
                    self.assertRaisesRegex(ValueError, "decision changed"):
                sweep.main()
            self.threads[0]["comments"].remove(done)
            # An incomplete re-read stops visibly before any write (SC-003).
            with patch.object(sweep, "fetch_threads", side_effect=sweep.HistoryIncomplete("partial page")):
                self.assertEqual(sweep.main(), 1)
            self.assertEqual(sweep.main(), 0)


class GroupStatusTest(unittest.TestCase):
    """One line per grouped decision outcome (specs/253-recover-grouped-claims/contracts/grouped-status.md)."""

    def test_status_line_names_stage_code_actor_and_action(self):
        self.assertEqual(sweep.group_status("preparation", "lock_disagrees"),
                         "Grouped decision preparation: lock_disagrees. Next: maintainer. Reply inline, or wait for "
                         "#241. At recovery, confirm nothing was published, then delete the index.")
        self.assertEqual(sweep.group_status("recovery", "waiting", actor="sweep",
                                            action="Recheck after 2026-12-21T03:39:42Z."),
                         "Grouped decision recovery: waiting. Next: sweep. Recheck after 2026-12-21T03:39:42Z.")
        refusal = sweep.GroupRefusal("publication", "outputs_invalid")
        self.assertIsInstance(refusal, ValueError)
        self.assertEqual((refusal.stage, refusal.code, refusal.actor), ("publication", "outputs_invalid", "maintainer"))
        self.assertEqual(refusal.action, "Review the round summary; nothing more was published by this check.")
        self.assertEqual(str(refusal), sweep.group_status("publication", "outputs_invalid"))

    def test_review_revision_codes_and_stage_specific_actions(self):
        self.assertEqual(sweep.group_status("recovery", "reset_required"),
                         "Grouped decision recovery: reset_required. Next: maintainer. Confirm nothing was published, "
                         "then delete the index. Automatic recovery is tracked in #267.")
        self.assertEqual(sweep.group_status("recovery", "rotation_unproven"),
                         "Grouped decision recovery: rotation_unproven. Next: maintainer. Confirm the round's replies, "
                         "then delete the index; the next sweep posts a fresh one.")
        self.assertEqual(sweep.group_status("selection", "original_unverified"),
                         "Grouped decision selection: original_unverified. Next: maintainer. Restore access and "
                         "refresh; nothing was claimed.")
        refusal = sweep.GroupRefusal("selection", "original_unverified")
        self.assertEqual(refusal.action, "Restore access and refresh; nothing was claimed.")
        for stage in ("preparation", "publication"):
            with self.subTest(stage=stage):
                self.assertTrue(sweep.group_status(stage, "original_unverified").endswith(
                    "Post a new response with the current code."))
                self.assertEqual(sweep.GroupRefusal(stage, "original_unverified").action,
                                 "Post a new response with the current code.")
        for stage, code in (("selection", "reset_required"), ("preparation", "rotation_unproven"),
                            ("recovery", "original_unverified")):
            with self.subTest(stage=stage, code=code), self.assertRaises(ValueError):
                sweep.group_status(stage, code)

    def test_unknown_codes_stages_and_actors_and_status_only_codes_are_rejected(self):
        for stage, code, options in (("preparation", "unknown", {}), ("review", "lock_missing", {}),
                                     ("selection", "checkout_changed", {}), ("recovery", "waiting", {"actor": "owner"}),
                                     ("preparation", "lock_missing", {"action": "Delete the index now."})):
            with self.subTest(stage=stage, code=code, options=options), self.assertRaises(ValueError):
                sweep.group_status(stage, code, **options)
        with self.assertRaisesRegex(ValueError, "not a refusal"):
            sweep.GroupRefusal("recovery", "waiting")
        # Q18: there is no automatic retirement, so no `recovered` status.
        with self.assertRaisesRegex(ValueError, "unknown grouped status"):
            sweep.group_status("recovery", "recovered")
        # Q23: the claimed index is never reread, so no `index_unreadable` status.
        with self.assertRaisesRegex(ValueError, "unknown grouped status"):
            sweep.group_status("recovery", "index_unreadable")

    def test_lines_never_carry_logins_bodies_or_codes(self):
        for code, (stages, _, _) in sweep.GROUP_STATUS.items():
            for stage in stages:
                line = sweep.group_status(stage, code)
                self.assertNotIn("\n", line)
                self.assertNotIn("@", line)
                self.assertNotIn("triage:", line)
                self.assertIsNone(re.search(r"\b[0-9a-f]{12}\b", line), line)
        for action in ("Ask @owner.", "Use 0123456789ab.", "First line\nsecond line", "triage: apply E11 E22"):
            with self.subTest(action=action), self.assertRaises(ValueError):
                sweep.group_status("recovery", "waiting", actor="sweep", action=action)

    def test_main_reports_a_grouped_refusal_on_one_error_line(self):
        with patch.object(sweep, "_main", side_effect=sweep.GroupRefusal("preparation", "lock_missing")), \
                redirect_stdout(StringIO()) as out:
            self.assertEqual(sweep.main(), 1)
        self.assertEqual(out.getvalue(), "::error::" + sweep.group_status("preparation", "lock_missing") + "\n")

class LockSequenceTest(unittest.TestCase):
    """The claim's own lock history from both sources (specs/253-recover-grouped-claims/contracts/lock-sequence.md)."""

    CLAIM = at(5)

    def check(self, stage, rest, independent, claimed_at=CLAIM):
        return sweep.claim_lock_check(stage, list(rest), list(independent), claimed_at)

    @staticmethod
    def history(*changes):
        """(acquire, when, node) changes as (REST timeline, independent nodes)."""
        pairs = [lock_event(acquire, when, node) for acquire, when, node in changes]
        return [rest for rest, _ in pairs], [independent for _, independent in pairs]

    def test_each_stage_accepts_only_its_expected_claim_sequence(self):
        old = [(True, "2026-12-15T00:10:00Z", 1), (False, "2026-12-15T00:10:30Z", 2)]
        start, release, restart, finish = (True, at(6), 10), (False, at(7), 11), (True, at(8), 12), (False, at(9), 13)
        cases = [
            ("preparation", [*old, start], ""), ("publication", [*old, start], ""),
            ("preparation", old, "lock_missing"), ("publication", [*old, start, release], "lock_released"),
            ("preparation", [*old, start, release, restart], "lock_multiple"),
            ("recovery", [*old, start, release], ""), ("recovery", [*old, start, release, restart, finish], ""),
            ("recovery", [*old, start], "lock_held"), ("recovery", old, "lock_missing"),
            ("recovery", [*old, release], "lock_incomplete"),
        ]
        for stage, changes, expected in cases:
            with self.subTest(stage=stage, changes=changes):
                self.assertEqual(self.check(stage, *self.history(*changes)), expected)
        for stage in ("review", "selection"):
            # Selection reads only the live lock label (specs/283-direct-review-decisions FR-010).
            with self.subTest(stage=stage), self.assertRaises(ValueError):
                self.check(stage, [], [])

    def test_sources_must_agree_since_the_claim_but_not_before_it(self):
        old = [change for minute in range(10)
               for change in ((True, f"2026-12-15T00:{minute:02d}:00Z", 2 * minute),
                              (False, f"2026-12-15T00:{minute:02d}:30Z", 2 * minute + 1))]
        start = (True, at(6), 100)
        rest, _ = self.history(*old[:4], start)
        _, complete = self.history(*old, start)
        for stage in ("preparation", "publication"):
            with self.subTest(stage=stage, older="omitted"):
                self.assertEqual(self.check(stage, rest, complete), "")
        hidden = self.history(*old, start)
        for stage, rest_side in (("preparation", hidden[0][:-1]), ("recovery", hidden[0][:-1])):
            with self.subTest(stage=stage, hidden="post-claim acquisition"):
                self.assertEqual(self.check(stage, rest_side, hidden[1]), "lock_disagrees")
        moved = [dict(event, createdAt=at(7)) if event["createdAt"] == at(6) else event for event in hidden[1]]
        self.assertEqual(self.check("preparation", hidden[0], moved), "lock_disagrees")
        renamed = [dict(event, id="LE_other") if event["createdAt"] == at(6) else event for event in hidden[1]]
        self.assertEqual(self.check("preparation", hidden[0], renamed), "lock_disagrees")

    def test_an_event_at_the_claim_time_belongs_to_the_claim(self):
        rest, independent = self.history((True, self.CLAIM, 1))
        self.assertEqual(self.check("preparation", rest, independent), "")
        self.assertEqual(self.check("recovery", rest, independent), "lock_held")

    def test_hostile_or_ambiguous_history_is_incomplete(self):
        rest, independent = self.history((True, at(6), 1), (False, at(7), 2))
        other = {"event": "labeled", "id": 9, "node_id": "LE_9", "label": {"name": "sdd:needs-input"}, "created_at": at(6)}
        self.assertEqual(self.check("recovery", [rest[0], other, rest[1]], independent), "", "other labels are ignored")
        unrelated = [{"event": "commented", "id": 8, "created_at": at(6)},
                     {"event": "renamed", "id": 7, "label": None, "created_at": at(6)},
                     dict(other, event="label_renamed")]
        self.assertEqual(self.check("recovery", [rest[0], *unrelated, rest[1]], independent), "",
                         "unrelated unknown events are ignored")
        broken = {
            "unknown lock event kind": ([rest[0], dict(rest[1], event="label_removed")], independent),
            "unknown lock event kind added": ([rest[0], dict(rest[1], event="relabeled", node_id="LE_x"), rest[1]],
                                              independent),
            "repeated identity": ([rest[0], dict(rest[1], node_id=rest[0]["node_id"])], independent),
            "missing identity": ([rest[0], dict(rest[1], node_id=None)], independent),
            "missing label": ([rest[0], dict(rest[1], label=None)], independent),
            "same second": ([rest[0], dict(rest[1], created_at=at(6))], independent),
            "reordered": (list(reversed(rest)), independent),
            "invalid time": ([rest[0], dict(rest[1], created_at="yesterday")], independent),
            "invalid calendar time": (rest, [independent[0], dict(independent[1], createdAt="2026-02-31T01:00:07Z")]),
            "missing independent node": (rest, [independent[0], None]),
            "unknown independent type": (rest, [independent[0], dict(independent[1], __typename="LabelEvent")]),
            "independent same second": (rest, [independent[0], dict(independent[1], createdAt=at(6))]),
            "invalid claim time": (rest, independent),
        }
        for name, (rest_side, independent_side) in broken.items():
            claimed = "not a time" if name == "invalid claim time" else self.CLAIM
            for stage in ("preparation", "recovery"):
                with self.subTest(name=name, stage=stage):
                    self.assertEqual(self.check(stage, rest_side, independent_side, claimed), "lock_incomplete")

    def page(self, nodes, cursor, more):
        return {"repository": {"pullRequest": {"headRefOid": HEAD, "timelineItems": {
            "nodes": nodes, "pageInfo": {"hasNextPage": more, "endCursor": cursor}}}}}

    def test_independent_lock_history_is_bounded_and_bound_to_the_head(self):
        self.assertIn("UNLABELED_EVENT", sweep.LOCK_EVENTS_QUERY)
        self.assertIn("LABELED_EVENT", sweep.LOCK_EVENTS_QUERY)
        _, independent = self.history(*[(i % 2 == 0, f"2026-12-15T00:{i:02d}:00Z", i) for i in range(12)])

        def pages(count):
            def load(query, args, after):
                index = int(after[1:]) + 1 if after else 0
                return self.page([independent[index]], f"c{index}", index < count - 1)
            return load

        with patch.object(sweep, "_review_query", side_effect=pages(sweep.LOCK_EVENT_PAGES)) as read:
            self.assertEqual(sweep.fetch_lock_events(REPO, 14, HEAD), independent[:sweep.LOCK_EVENT_PAGES])
        self.assertEqual(read.call_count, sweep.LOCK_EVENT_PAGES)
        # A tenth page that still reports more stops the read before an eleventh request.
        with patch.object(sweep, "_review_query", side_effect=pages(sweep.LOCK_EVENT_PAGES + 1)) as read, \
                self.assertRaisesRegex(sweep.HistoryIncomplete, "page limit"):
            sweep.fetch_lock_events(REPO, 14, HEAD)
        self.assertEqual(read.call_count, sweep.LOCK_EVENT_PAGES)
        # Routine readers keep their paging.
        with patch.object(sweep, "_review_query", side_effect=pages(sweep.LOCK_EVENT_PAGES + 2)) as read:
            nodes = list(sweep._pr_nodes(REPO, 14, sweep.LOCK_EVENTS_QUERY, "timelineItems", HEAD))
        self.assertEqual((len(nodes), read.call_count), (sweep.LOCK_EVENT_PAGES + 2,) * 2)
        moved = self.page(independent[:1], "c0", False)
        moved["repository"]["pullRequest"]["headRefOid"] = "b" * 40
        for failure in (moved, subprocess.CalledProcessError(1, ["gh"], stderr="HTTP 502"), {"repository": None}):
            with self.subTest(failure=type(failure).__name__), \
                    patch.object(sweep, "_review_query", side_effect=[failure]), \
                    self.assertRaises(sweep.HistoryIncomplete):
                sweep.fetch_lock_events(REPO, 14, HEAD)

    def test_missing_or_invalid_head_is_incomplete_before_the_read(self):
        # "unknown" is _revision's own invalid sentinel, so it must not pass as a head either.
        for head in ("", None, "unknown", "abc123", HEAD.upper(), HEAD + "0", f" {HEAD}", 40):
            with self.subTest(head=head), \
                    patch.object(sweep, "_review_query", side_effect=AssertionError("no unbound read")), \
                    self.assertRaisesRegex(sweep.HistoryIncomplete, "PR head"):
                sweep.fetch_lock_events(REPO, 14, head)

def triage_run(run_id, second=5, status="completed", conclusion="failure", attempts=1, pr=14):
    return {"id": run_id, "display_title": f"SDD review triage: PR #{pr}", "status": status,
            "conclusion": conclusion, "run_attempt": attempts, "created_at": at(second)}


def attempt_jobs(bind="failure", publish="skipped", total=None):
    """One attempt's job listing: the agent job holds the grouped binding step; safe_outputs publishes."""
    agent = {"id": 2, "name": "agent", "conclusion": "failure" if bind == "failure" else "success",
             "steps": [{"name": sweep.GROUP_BINDING_STEP, "conclusion": bind}] if bind else []}
    jobs = [{"id": 1, "name": "lock", "conclusion": "success", "steps": []}, agent,
            {"id": 3, "name": "safe_outputs", "conclusion": publish, "steps": []}]
    return [{"total_count": len(jobs) if total is None else total, "jobs": jobs}]


class RunEvidenceTest(unittest.TestCase):
    """Which triage runs since a claim could have acted on it (research R3, data-model RunEvidence)."""

    def test_complete_run_inventory_accepts_multiple_pages_and_a_verified_empty_list(self):
        runs = [triage_run(50), triage_run(51, pr=15)]
        for expected, pages in ((runs, [{"total_count": 2, "workflow_runs": [run]} for run in runs]),
                                ([], [{"total_count": 0, "workflow_runs": []}])):
            with self.subTest(count=len(expected)), patch.object(sweep, "gh_pages", return_value=pages):
                self.assertEqual(sweep.fetch_recent_triage_runs(REPO, at(5), verify=True), expected)

    def evidence(self, runs, jobs, claimed_at=at(5)):
        def load(repo, run_id, attempt):
            value = jobs[(run_id, attempt)]
            if isinstance(value, Exception):
                raise value
            return value
        with patch.object(sweep, "fetch_attempt_jobs", side_effect=load) as read:
            result = sweep.run_evidence(REPO, 14, claimed_at, runs)
        return {item["id"]: item for item in result}, read

    def test_runs_are_classified_by_binding_step_and_publication_in_every_attempt(self):
        runs = [triage_run(1), triage_run(2, conclusion="success"), triage_run(3, conclusion="success"),
                triage_run(4, attempts=2), triage_run(5, conclusion="cancelled"), triage_run(6, conclusion="success")]
        jobs = {(1, 1): attempt_jobs("failure", "skipped"),
                (2, 1): attempt_jobs("skipped", "success"),
                (3, 1): attempt_jobs("success", "success"),
                (4, 1): attempt_jobs("success", "failure"), (4, 2): attempt_jobs("success", "success"),
                (5, 1): attempt_jobs(None, "skipped"),
                (6, 1): attempt_jobs(None, "success")}
        page = jobs[(3, 1)][0]
        jobs[(3, 1)] = [dict(page, jobs=page["jobs"][:2]), dict(page, jobs=page["jobs"][2:])]
        found, _ = self.evidence(runs, jobs)
        expected = {1: (True, "none"), 2: (False, "succeeded"), 3: (True, "succeeded"), 4: (True, "started"),
                    5: (None, "none"), 6: (None, "succeeded")}
        self.assertEqual({key: (item["grouped"], item["publication"]) for key, item in found.items()}, expected)
        self.assertTrue(all(item["complete"] for item in found.values()))
        mixed = {(7, 1): attempt_jobs("skipped", "skipped"), (7, 2): attempt_jobs(None, "success"),
                 (8, 1): attempt_jobs("success", "skipped"), (8, 2): attempt_jobs(None, "success"),
                 (9, 1): attempt_jobs("skipped", "success"), (9, 2): attempt_jobs(None, "skipped")}
        found_mixed, _ = self.evidence([triage_run(7, attempts=2), triage_run(8, attempts=2),
                                        triage_run(9, attempts=2)], mixed)
        # A marker in one attempt never classifies another attempt that published without one (E5010131829).
        self.assertEqual({key: (item["grouped"], item["publication"]) for key, item in found_mixed.items()},
                         {7: (None, "succeeded"), 8: (None, "succeeded"), 9: (False, "succeeded")})
        self.assertEqual({k: found[1][k] for k in ("id", "status", "conclusion", "run_attempt", "created_at")},
                         {"id": 1, "status": "completed", "conclusion": "failure", "run_attempt": 1, "created_at": at(5)})

    def test_runs_before_the_claim_or_for_another_pull_request_are_excluded(self):
        runs = [triage_run(1, second=4), triage_run(2, pr=15), triage_run(3, second=5)]
        found, read = self.evidence(runs, {(3, 1): attempt_jobs()})
        self.assertEqual(list(found), [3])
        read.assert_called_once_with(REPO, 3, 1)

    def test_attempt_count_at_the_recovery_limit_is_read_in_full(self):
        jobs = {(1, n): attempt_jobs() for n in range(1, 51)}
        jobs[1, 51] = attempt_jobs("success", "success")
        found, read = self.evidence([triage_run(1, attempts=51)], jobs)
        self.assertEqual([call.args for call in read.call_args_list], [(REPO, 1, n) for n in range(1, 52)])
        self.assertTrue(found[1]["complete"])
        self.assertEqual(found[1]["publication"], "succeeded")

    def test_incomplete_job_listings_are_never_complete(self):
        runs = [triage_run(1), triage_run(2), triage_run(3, attempts=2), dict(triage_run(4), run_attempt="1"),
                dict(triage_run(5), id=None)]
        jobs = {(1, 1): attempt_jobs(total=9),
                (2, 1): subprocess.CalledProcessError(1, ["gh"], stderr="HTTP 502"),
                (3, 1): attempt_jobs(), (3, 2): [{"jobs": "not a list"}]}
        found, _ = self.evidence(runs, jobs)
        self.assertEqual(len(found), 5)
        self.assertFalse(any(item["complete"] for item in found.values()))


PR_URL = "https://github.com/octo/repo/pull/14"


class LinkLineTest(unittest.TestCase):
    """The link-line grammar (specs/283-direct-review-decisions/contracts/decision-rule.md#link-lines)."""

    def links(self, body):
        return choices.linked_decisions(body, PR_URL)

    def test_each_line_names_one_decision(self):
        inline, grouped = f"{PR_URL}#discussion_r905", f"{PR_URL}#issuecomment-4400"
        source = choices.Response(4400, "maintainer", at(3), "apply", ("E901",), "1a2b3c4d5e6f", "")
        cases = {
            "recheck": (f"Applied in x\n{choices.recheck_line(901, inline)}\nEvidence: passed", "E901", inline),
            "audit": (f"Applied in x\n{choices.audit_line(PR_URL, 'E901', source)}", "E901", grouped),
            "handoff": (blocked(901, "issuecomment-4400"), "E901", grouped),
            "explained": (f"💬 **Explained** ([question]({inline})): because", "", inline),
            "none": (f"Applied in x\n{choices.none_line(901)}", "E901", None),
        }
        for name, (body, entry, url) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.links(body),
                                 choices.Links(entry, frozenset({url} if url else ()), False))
        self.assertEqual(choices.none_line(901), "Decision E901: none")

    def test_handoff_and_audit_for_the_same_source_agree(self):
        source = choices.Response(4400, "maintainer", at(3), "apply", ("E901",), "1a2b3c4d5e6f", "")
        body = blocked(901, "issuecomment-4400") + "\n" + choices.audit_line(PR_URL, "E901", source)
        self.assertEqual(self.links(body), choices.Links("E901", frozenset({f"{PR_URL}#issuecomment-4400"}), False))

    def test_conflicting_lines_link_nothing(self):
        cases = {
            "two decisions": f"Decision E901: [decision]({PR_URL}#discussion_r905)\n"
                             f"Decision E901: [decision]({PR_URL}#discussion_r906)",
            "none and a decision": f"Decision E901: none\nDecision E901: [decision]({PR_URL}#discussion_r905)",
            "two findings": f"Decision E901: [decision]({PR_URL}#discussion_r905)\n"
                            f"Decision E902: [decision]({PR_URL}#discussion_r905)",
            "malformed": "Decision E901: apply by someone",
            "inline link to a PR comment": f"Decision E901: [decision]({PR_URL}#issuecomment-905)",
            "audit link to a review comment":
                f"Decision E901: apply by `maintainer` ([source]({PR_URL}#discussion_r4400))",
        }
        for name, body in cases.items():
            with self.subTest(name):
                self.assertTrue(self.links(body).conflict)

    def test_wrong_pr_is_a_conflict(self):
        for other in ("https://github.com/octo/repo/pull/15", "https://github.com/octo/other/pull/14",
                      "https://github.com/octo/repo/pull/140"):
            with self.subTest(other):
                links = self.links(f"Applied in x\nDecision E901: [decision]({other}#discussion_r905)")
                self.assertTrue(links.conflict)
                self.assertEqual(links.decisions, frozenset({f"{other}#discussion_r905"}))
        self.assertTrue(self.links(f"💬 **Explained** ([question](https://github.com/octo/repo/pull/15"
                                   "#discussion_r905)): because").conflict)

    def test_a_reply_without_a_link_line_is_legacy(self):
        for body in ("Applied in abc1234.\nEvidence: passed at `abc1234def56`: tests",
                     "Not applied: out of scope", "🙋 **Escalated:** Choose.\n**Recommended:** apply",
                     f"See {PR_URL}#discussion_r905 and Decision E901 later", ""):
            with self.subTest(body):
                self.assertIsNone(self.links(body))


OWNER = {"__typename": "User", "login": "owner"}
FIX = "Applied in abc1234.\nEvidence: passed at `abc1234def56`: unit tests"


def note(number, body, second, author=BOT, edited=None):
    return {"databaseId": number, "url": f"{PR_URL}#discussion_r{number}", "body": body, "author": author,
            "createdAt": at(second), "lastEditedAt": edited and at(edited), "isMinimized": False}


def outcome(number, body, second, edited=None):
    return note(number, body + FOOTER, second, edited=edited)


def escalate(number, second, extra=""):
    return outcome(number, "🙋 **Escalated:** Choose.\n**Recommended:** apply\n**Evidence:** line 4" + extra, second)


def decide(number, text, second, login="owner", edited=None):
    return note(number, text, second, {"__typename": "User", "login": login}, edited)


def finding(root, *replies, resolved=False, edited=None):
    copilot = {"__typename": "Bot", "login": "copilot-pull-request-reviewer"}
    return {"id": f"PRRT_{root}", "isResolved": resolved, "isOutdated": False, "path": "example.py",
            "comments": [note(root, "Null check missing", 1, copilot, edited), *replies]}


def linked(root, number):
    return choices.recheck_line(root, f"{PR_URL}#discussion_r{number}")


def grouped_decision(number, action="apply", second=3, login="owner"):
    return sweep.Decision("grouped", f"{PR_URL}#issuecomment-{number}", action, login, at(second))


class FindingStateTest(unittest.TestCase):
    """The direct decision rule's synthetic matrix (specs/283-direct-review-decisions/contracts/decision-rule.md).
    Each case compares the exact (E<root>, state, reason, decision URL) set, never totals."""

    def setUp(self):
        self.decides = lambda login: login in ("owner", "writer")

    def observed(self, threads, grouped=None):
        found = set()
        for item in threads:
            state = sweep.finding_state(item, self.decides, grouped)
            found.add((state.entry, state.state, state.reason, state.decision.url if state.decision else None))
        for resolved in (False, True):
            self.check_readers([dict(t, isResolved=resolved) for t in threads], grouped or {})
        return found

    def check_readers(self, threads, grouped):
        """Every Python reader reports exactly the findings and decisions the shared rule does."""
        threads = [dict(t, grouped_decisions=grouped.get(f"E{t['comments'][0]['databaseId']}", [])) for t in threads]
        rule = {t["id"]: sweep.finding_state(t, self.decides, grouped) for t in threads}
        escalated = {t["id"] for t in threads if any(sweep.ESCALATION.match(c["body"]) and not c.get("lastEditedAt")
                                                  and not c.get("isMinimized") for c in t["comments"][1:])}
        waiting = {key for key, s in rule.items() if s.state == "human"
                   or (s.decision and s.decision.action == "explain" and key in escalated)}
        open_threads = {t["id"] for t in threads if not t["isResolved"]}

        def each(read):
            return {t["id"]: found for t in threads if (found := read(t))}

        follow = {key: s.decision for key, s in rule.items() if s.decision}
        self.assertEqual(each(lambda t: (sweep.awaited_decision(t, self.decides) or {}).get("url")),
                         {key: d.url for key, d in follow.items() if d.kind == "inline"})
        # A grouped decision acts only through its own claim: no reader replays it or starts a round for it,
        # and SDD gates links it for a fresh decision (P283c Q13).
        held = {key for key, s in rule.items() if sweep.claim_only(s)}
        self.assertEqual(held, {key for key, d in follow.items() if d.kind == "grouped"})
        self.assertEqual(each(lambda t: sweep.pending_decision([t], self.decides)[0]),
                         {key: d.created for key, d in follow.items() if key not in held})
        self.assertEqual(sweep.pending_decision(threads, self.decides)[0],
                         max((d.created for key, d in follow.items() if key not in held), default=""))
        self.assertEqual(each(lambda t: [line for line in sweep.finding_actions([t], self.decides)
                                         if "needs a fresh decision" in line]),
                         {key: [f"- [{rule[key].entry}]({t['comments'][0]['url']}) · needs a fresh decision "
                                f"([grouped response]({rule[key].decision.url}) unfinished): reply `triage: <decision>` "
                                f"in the thread, or name `{rule[key].entry}` in **Review decisions**."]
                          for t in threads if (key := t["id"]) in held})
        self.assertEqual(sweep.review_thread_counts(threads, self.decides),
                         (len(open_threads | {key for key, s in rule.items() if s.state != "handled"}), sorted(waiting)))
        self.assertEqual({t["id"] for t in sweep.undecided_resolutions(threads, self.decides)}, waiting - open_threads)
        self.assertEqual(set(each(lambda t: sweep.gates_stale_since({"labels": []}, [t], self.decides))), waiting)

        def waits_for(key):
            state = rule[key]
            if state.state == "human":
                return "handoff" if state.reason == "handoff" else ""
            if state.decision:
                return state.decision.action if state.decision.kind == "inline" else ""
            return "resolution pending" if key in open_threads else None

        view = sweep.decision_view(REPO, PR, threads, self.decides, [])
        self.assertEqual({t["id"]: kind for t, _, kind in view.entries.values()},
                         {key: kind for key in escalated if (kind := waits_for(key)) is not None})

    def r(self, number):
        return f"{PR_URL}#discussion_r{number}"

    def test_lock_events_never_change_any_readers_states(self):
        """SC-002: 0 or 1,000 unrelated, missing or reordered lock events give identical per-finding states,
        and no reader makes a lock-history request to attribute a decision."""
        threads = [finding(1, escalate(2, 2), decide(3, "triage: apply", 3), outcome(4, f"{FIX}\n{linked(1, 3)}", 5)),
                   finding(11, escalate(12, 2), decide(13, "triage: reject -- not needed", 4)),
                   finding(21, escalate(22, 2)),
                   finding(31, escalate(32, 2), decide(33, "triage: apply", 3), outcome(34, FIX, 5))]
        locks = [lock_event(i % 2 == 0, f"2026-12-15T{i // 3600 % 24:02d}:{i // 60 % 60:02d}:{i % 60:02d}Z", i)[0]
                 for i in range(1000)]
        histories = {"none": [], "1,000 unrelated": locks, "missing": locks[1::2], "reordered": locks[::-1],
                     "only a release": locks[1:2]}
        read_locks = Mock(side_effect=AssertionError("no lock-history request"))
        graphql = Mock(side_effect=AssertionError("no timelineItems request"))
        observed = {}
        for name, timeline in histories.items():
            with self.subTest(name), patch.object(sweep, "_review_head", return_value=HEAD), \
                    patch.object(sweep, "fetch_timeline", return_value=timeline), \
                    patch.object(sweep, "fetch_threads", return_value=[dict(t) for t in threads]), \
                    patch.object(sweep, "fetch_lock_events", read_locks), patch.object(sweep, "_pr_nodes", graphql), \
                    redirect_stdout(StringIO()) as out:
                _, read = sweep.verified_review_history(REPO, PR["number"], self.decides, reader="gates")
                report = json.loads(out.getvalue().removeprefix("Review history: "))
                self.assertEqual((report["coverage"], report["labels"]), ("complete", "removed"))
                states = {(s.entry, s.state, s.reason, s.decision.url if s.decision else None)
                          for s in (sweep.thread_state(t, self.decides) for t in read)}
                self.check_readers(read, {})
                observed[name] = (states, sweep.review_thread_counts(read, self.decides))
        self.assertEqual(observed["none"][0], {("E1", "handled", "", None), ("E11", "follow", "", self.r(13)),
                                               ("E21", "human", "escalated", None),
                                               ("E31", "human", "legacy", None)})
        self.assertEqual(set(map(repr, observed.values())), {repr(observed["none"])})
        read_locks.assert_not_called()
        graphql.assert_not_called()

    def test_two_decisions_on_different_threads(self):
        threads = [finding(1, escalate(2, 2), decide(3, "triage: apply", 3),
                           outcome(4, f"{FIX}\n{linked(1, 3)}", 5)),
                   finding(11, escalate(12, 2), decide(13, "triage: reject -- not needed", 4))]
        self.assertEqual(self.observed(threads), {("E1", "handled", "", None),
                                                  ("E11", "follow", "", self.r(13))})

    def test_a_response_during_triage_stays_pending(self):
        threads = [finding(1, escalate(2, 2), decide(3, "triage: apply", 3),
                           decide(4, "triage: reject -- not needed", 4), outcome(5, f"{FIX}\n{linked(1, 3)}", 5))]
        self.assertEqual(self.observed(threads), {("E1", "follow", "", self.r(4))})

    def test_a_stale_decision_needs_a_human(self):
        root_edited = finding(1, escalate(2, 2), decide(3, "triage: apply", 3), edited=4)
        escalation = escalate(12, 2)
        escalation["lastEditedAt"] = at(4)
        escalation_edited = finding(11, escalation, decide(13, "triage: apply", 3))
        before = finding(21, escalate(22, 3), decide(23, "triage: apply", 4), edited=2)
        self.assertEqual(self.observed([root_edited, escalation_edited, before]),
                         {("E1", "human", "stale", None), ("E11", "human", "stale", None),
                          ("E21", "follow", "", self.r(23))})

    def test_only_trusted_escalations_open_a_new_occurrence(self):
        # An escalation edited after D makes D stale (contract step 3); a minimized one is ignored.
        for changes, expected in (({"lastEditedAt": at(6)}, ("human", "stale")),
                                  ({"isMinimized": True}, ("handled", "")), ({}, ("human", "escalated"))):
            with self.subTest(changes=changes):
                item = finding(1, escalate(2, 2), decide(3, "triage: apply", 3),
                               dict(escalate(4, 4, "\n" + choices.none_line(1)), **changes),
                               outcome(5, f"{FIX}\n{linked(1, 3)}", 5))
                self.assertEqual(self.observed([item]), {("E1", *expected, None)})
        for changes in ({"lastEditedAt": at(3)}, {"isMinimized": True}):
            with self.subTest(changes=changes):
                invalid = dict(escalate(2, 2), **changes)
                self.assertEqual(self.observed([finding(1, invalid)]), {("E1", "follow", "", None)})
                self.assertEqual(self.observed([finding(1, invalid, decide(4, "triage: explain why", 4))]),
                                 {("E1", "follow", "", self.r(4))})

    def test_editing_the_escalation_a_decision_answered_still_makes_it_stale(self):
        edited = dict(escalate(2, 2), lastEditedAt=at(6))
        answered = finding(1, edited, decide(3, "triage: apply", 3),
                           escalate(4, 4, "\n" + choices.none_line(1)))
        superseded = finding(11, edited, escalate(13, 3), decide(14, "triage: apply", 4))
        self.assertEqual(self.observed([answered, superseded]),
                         {("E1", "human", "stale", None), ("E11", "follow", "", self.r(14))})

    def test_a_decision_edited_after_its_outcome_needs_a_fresh_decision(self):
        after = finding(1, escalate(2, 2), decide(3, "triage: apply", 3, edited=6),
                        outcome(4, f"{FIX}\n{linked(1, 3)}", 5))
        before = finding(11, escalate(12, 2), decide(13, "triage: apply", 3, edited=4),
                         outcome(14, f"{FIX}\n{linked(11, 13)}", 5))
        self.assertEqual(self.observed([after, before]), {("E1", "human", "edited", None),
                                                          ("E11", "handled", "", None)})

    def test_edit_removing_triage_syntax_does_not_restore_an_older_outcome(self):
        after = finding(1, escalate(2, 2),
                        decide(3, "triage: apply", 3), outcome(4, f"{FIX}\n{linked(1, 3)}", 4),
                        decide(5, "No longer a triage command", 5, edited=7),
                        outcome(6, f"Not applied: not needed.\n{linked(1, 5)}", 6))
        self.assertEqual(self.observed([after]), {("E1", "human", "edited", None)})

        after["comments"].append(decide(8, "triage: apply", 8))
        self.assertEqual(self.observed([after]), {("E1", "follow", "", self.r(8))})

    def test_an_edited_or_unauthorized_answer_never_clears_an_escalation(self):
        edited = finding(1, escalate(2, 2), outcome(4, FIX, 4, edited=5))
        minimized = outcome(14, FIX, 4)
        minimized["isMinimized"] = True
        hidden = finding(11, escalate(12, 2), minimized)
        stranger = finding(21, escalate(22, 2), decide(23, "triage: apply", 3, login="stranger"),
                           outcome(24, f"{FIX}\n{linked(21, 23)}", 4))
        self.assertEqual(self.observed([edited, hidden, stranger]),
                         {(key, "human", "escalated", None) for key in ("E1", "E11", "E21")})

    def test_a_superseded_decisions_access_is_never_looked_up(self):
        def decides(login):
            self.assertEqual(login, "owner")
            return True

        item = finding(1, escalate(2, 2), decide(3, "triage: apply", 3, login="former"), decide(4, "triage: apply", 4))
        self.assertEqual(sweep.finding_state(item, decides).decision.url, self.r(4))

    def test_only_authorized_people_decide(self):
        stranger = finding(1, escalate(2, 2), decide(3, "triage: apply", 3, login="stranger"))
        bot = finding(11, escalate(12, 2), note(13, "triage: apply", 3, {"__typename": "Bot", "login": "owner"}))
        minimized = decide(23, "triage: apply", 3)
        minimized["isMinimized"] = True
        hidden = finding(21, escalate(22, 2), minimized)
        self.assertEqual(self.observed([stranger, bot, hidden]),
                         {("E1", "human", "escalated", None), ("E11", "human", "escalated", None),
                          ("E21", "human", "escalated", None)})

    def test_inline_decision_permalink_must_name_its_own_comment_on_this_pr(self):
        decision = decide(3, "triage: apply", 3)
        self.assertEqual(sweep.finding_state(finding(1, decision), self.decides).decision.url, self.r(3))
        for url in (self.r(4), self.r(3) + "x", self.r(3).replace("/pull/14", "/pull/15")):
            with self.subTest(url=url), self.assertRaisesRegex(sweep.HistoryIncomplete, "invalid review comment"):
                sweep.finding_state(finding(1, dict(decision, url=url)), self.decides)

    def test_receipt_requires_complete_edit_and_minimization_metadata(self):
        receipt = outcome(4, f"{FIX}\n{linked(1, 3)}", 4)
        decision = decide(3, "triage: apply", 3)
        invalid = (("lastEditedAt", False), ("isMinimized", None), ("lastEditedAt", "not a timestamp"))
        for key, value in invalid:
            with self.subTest(key=key, value=value), self.assertRaisesRegex(sweep.HistoryIncomplete, "reply metadata"):
                sweep.finding_state(finding(1, decision, dict(receipt, **{key: value})), self.decides)
        for key in ("lastEditedAt", "isMinimized"):
            with self.subTest(missing=key), self.assertRaisesRegex(sweep.HistoryIncomplete, "reply metadata"):
                sweep.finding_state(finding(1, decision, {k: v for k, v in receipt.items() if k != key}), self.decides)
        for changes in ({}, {"lastEditedAt": at(5)}, {"isMinimized": True}):
            with self.subTest(changes=changes):
                state = sweep.finding_state(finding(1, decision, dict(receipt, **changes)), self.decides)
                self.assertEqual(state.state, "follow" if changes else "handled")

    def test_a_link_to_another_pr_is_never_evidence(self):
        other = "https://github.com/octo/repo/pull/15#discussion_r3"
        wrong_link = finding(1, escalate(2, 2), decide(3, "triage: apply", 3),
                             outcome(4, f"{FIX}\nDecision E1: [decision]({other})", 5))
        wrong_group = finding(11, escalate(12, 2))
        grouped = {"E11": [sweep.Decision("grouped", "https://github.com/octo/repo/pull/15#issuecomment-4400",
                                          "apply", "owner", at(3))]}
        self.assertEqual(self.observed([wrong_link, wrong_group], grouped),
                         {("E1", "human", "conflict", None), ("E11", "human", "escalated", None)})

    def test_superseded_and_reopened_findings(self):
        superseded = finding(1, escalate(2, 2), decide(3, "triage: apply", 3),
                             outcome(4, f"{FIX}\n{linked(1, 3)}", 4), decide(5, "triage: reject -- revert", 5))
        reopened = finding(11, escalate(12, 2), decide(13, "triage: apply", 3),
                           outcome(14, f"{FIX}\n{linked(11, 13)}", 4),
                           escalate(15, 5, "\n" + choices.none_line(11)))
        self.assertEqual(self.observed([superseded, reopened]),
                         {("E1", "follow", "", self.r(5)), ("E11", "human", "escalated", None)})

    def test_old_receipt_cannot_clear_an_escalation_between_decision_and_receipt(self):
        inline = finding(1, escalate(2, 2), decide(3, "triage: apply", 3),
                         escalate(4, 4, "\n" + choices.none_line(1)), outcome(5, f"{FIX}\n{linked(1, 3)}", 5))
        source = choices.Response(4400, "owner", at(3), "apply", ("E11",), "1a2b3c4d5e6f", "")
        audit = choices.audit_line(PR_URL, "E11", source)
        group = finding(11, escalate(12, 2), escalate(14, 4, "\n" + choices.none_line(11)),
                        outcome(15, f"{FIX}\n{audit}", 5))
        self.assertEqual(self.observed([inline, group], {"E11": [grouped_decision(4400)]}),
                         {("E1", "human", "escalated", None), ("E11", "human", "escalated", None)})

    def test_reopened_finding_without_an_outcome_does_not_inherit_the_decision(self):
        reopened = finding(1, escalate(2, 2), decide(3, "triage: apply", 3),
                           escalate(4, 4, "\n" + choices.none_line(1)))
        first_escalation = finding(11, decide(13, "triage: apply", 3),
                                   escalate(14, 4, "\n" + choices.none_line(11)))
        newer = finding(21, escalate(22, 2), decide(23, "triage: apply", 3),
                        decide(24, "triage: reject -- not needed", 4), escalate(25, 5, "\n" + linked(21, 23)))
        self.assertEqual(self.observed([reopened, first_escalation, newer]),
                         {("E1", "human", "escalated", None), ("E11", "follow", "", self.r(13)),
                          ("E21", "follow", "", self.r(24))})

    def test_thread_resolution_is_never_a_decision_or_a_receipt(self):
        escalated = finding(1, escalate(2, 2), resolved=True)
        reject = finding(11, escalate(12, 2), decide(13, "triage: reject -- not needed", 3), resolved=True)
        untouched = finding(21, resolved=True)
        self.assertEqual(self.observed([escalated, reject, untouched]),
                         {("E1", "human", "escalated", None), ("E11", "follow", "", self.r(13)),
                          ("E21", "handled", "", None)})

    def test_untriaged_open_finding_needs_triage(self):
        self.assertEqual(self.observed([finding(1)]), {("E1", "follow", "", None)})

    def precheck(self, threads):
        pr = {"state": "open", "draft": False, "head": {"sha": HEAD, "repo": {"full_name": REPO}}}
        with patch.dict(os.environ, {"GITHUB_EVENT_NAME": "pull_request"}, clear=True), \
                patch.object(sweep, "gh_text", return_value=json.dumps(pr)), \
                patch.object(sweep, "verified_review_history", return_value=([], threads)):
            return sweep.triage_precheck(REPO, 14, self.decides)[0]

    def publishable_review(self, thread):
        """Whether publication accepts a review of an undecided thread the snapshot offered."""
        guard = {"thread": thread["id"], "root": thread["comments"][0]["databaseId"], "resolved": thread["isResolved"],
                 "head": HEAD, "branch": "feat", "revision": sweep.root_revision(thread["comments"][0]),
                 "action": "review"}
        pr = dict(PR, labels=[{"name": sweep.LOCK_LABEL}], head={"sha": HEAD, "ref": "feat", "repo": {"full_name": REPO}})
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp, "agent.json")
            out.write_text(json.dumps({"items": []}), encoding="utf-8")
            env = {"INLINE_GUARDS": json.dumps([guard]), "GH_AW_AGENT_OUTPUT": str(out)}
            with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", ["sweep", "--verify-decisions"]), \
                    patch.object(sweep, "select_prs", return_value=[pr]), \
                    patch.object(sweep, "verified_review_history", return_value=([], [thread])), \
                    patch.object(choices, "check_inline_outputs"):
                try:
                    sweep.validate_live_decisions(REPO, 14, self.decides)
                except ValueError:
                    return False
        return True

    def test_an_invalidated_reply_never_handles_an_undecided_open_finding(self):
        """E5035500451/E5036920255: an open finding with no decision or escalation whose only triage reply was
        edited or minimized still needs triage (follow(None)) in every reader, the pre-check and publication."""
        def hidden(number, body):
            reply = outcome(number, body, 4)
            reply["isMinimized"] = True
            return reply

        invalid = [finding(1, outcome(4, FIX, 4, edited=5)), finding(11, hidden(14, FIX)),
                   finding(21, outcome(24, f"{FIX}\n{choices.none_line(21)}", 4, edited=5)),
                   finding(31, hidden(34, f"Not applied: not needed.\n{choices.none_line(31)}"))]
        self.assertEqual(self.observed(invalid), {(f"E{k}", "follow", "", None) for k in (1, 11, 21, 31)})
        for item in invalid:
            with self.subTest(item["id"]):
                self.assertTrue(self.precheck([item]))
                self.assertTrue(self.publishable_review(item))
        # Controls: a trusted reply handles the finding; a resolved thread with only invalid output is not pending.
        trusted = finding(41, outcome(44, f"{FIX}\n{choices.none_line(41)}", 4))
        resolved = finding(51, outcome(54, FIX, 4, edited=5), resolved=True)
        self.assertEqual(self.observed([trusted]), {("E41", "handled", "", None)})
        self.assertEqual(sweep.finding_state(resolved, self.decides).state, "handled")
        self.assertFalse(self.precheck([trusted]))
        self.assertFalse(self.publishable_review(trusted))

    def test_only_an_explicit_none_link_answers_an_undecided_escalation(self):
        """E5035434909: after an escalation with no valid decision, only a later trusted reply that states
        `Decision E<root>: none` (and nothing else) clears it. An unlinked legacy reply keeps it blocking."""
        legacy = finding(1, escalate(2, 2), outcome(4, FIX, 4))
        legacy_reject = finding(11, escalate(12, 2), outcome(14, "Not applied: not needed.", 4))
        linked_none = finding(21, escalate(22, 2), outcome(24, f"{FIX}\n{choices.none_line(21)}", 4))
        other = finding(31, escalate(32, 2), outcome(34, f"{FIX}\n{choices.none_line(31)}\n{linked(31, 33)}", 4))
        self.assertEqual(self.observed([legacy, legacy_reject, linked_none, other]),
                         {("E1", "human", "escalated", None), ("E11", "human", "escalated", None),
                          ("E21", "handled", "", None), ("E31", "human", "conflict", None)})
        self.assertEqual(sweep.review_thread_counts([dict(legacy, isResolved=True)], self.decides), (1, ["PRRT_1"]))

    def test_a_posted_outcome_on_an_open_thread_asks_for_manual_closure(self):
        """E5036993994: a still-open thread whose verified outcome is posted keeps blocking and is listed once for
        a maintainer to resolve. Triage doesn't repeat the reply and nothing closes it automatically."""
        receipt = f"{FIX}\n{linked(1, 3)}"
        open_done = finding(1, escalate(2, 2), decide(3, "triage: apply", 3), outcome(4, receipt, 4))
        undecided_done = finding(11, outcome(14, f"{FIX}\n{choices.none_line(11)}", 4))
        closed = dict(open_done, id="PRRT_21", isResolved=True)
        self.assertEqual(sweep.review_thread_counts([open_done, undecided_done, closed], self.decides), (2, []))
        self.assertFalse(self.precheck([open_done, undecided_done]))
        closure = (f"- [E{{0}}]({{1}}) · outcome posted ([reply]({{2}})): resolve the thread; triage won't "
                   "repeat the reply.")
        self.assertEqual(sweep.finding_actions([open_done, undecided_done, closed], self.decides),
                         [closure.format(1, self.r(1), self.r(4)), closure.format(11, self.r(11), self.r(14))])
        # A newer decision or an edited finding is evaluated afresh, never offered for closure.
        newer = finding(1, escalate(2, 2), decide(3, "triage: apply", 3), outcome(4, receipt, 4),
                        decide(5, "triage: reject -- not needed", 5))
        stale = finding(1, escalate(2, 2), decide(3, "triage: apply", 3), outcome(4, receipt, 4), edited=6)
        self.assertEqual(sweep.finding_actions([newer], self.decides), [])
        self.assertIn("· needs a human (stale):", sweep.finding_actions([stale], self.decides)[0])
        self.assertEqual(len(sweep.finding_actions([stale], self.decides)), 1)
        self.assertIn("needs a human (stale)", sweep.finding_actions([stale], self.decides)[0])

    def test_instructions_need_a_fix_or_a_reasoned_rejection(self):
        acknowledged = finding(1, escalate(2, 2), decide(3, "triage: rename the helper", 3),
                               outcome(4, f"Done.\n{linked(1, 3)}", 4))
        fixed = finding(11, escalate(12, 2), decide(13, "triage: rename the helper", 3),
                        outcome(14, f"{FIX}\n{linked(11, 13)}", 4))
        declined = finding(21, escalate(22, 2), decide(23, "triage: rename the helper", 3),
                           outcome(24, f"Not applied: the name is public API.\n{linked(21, 23)}", 4))
        self.assertEqual(self.observed([acknowledged, fixed, declined]),
                         {("E1", "human", "unproven", None), ("E11", "handled", "", None),
                          ("E21", "handled", "", None)})

    def test_an_apply_request_is_not_proof_of_a_fix(self):
        threads = [finding(1, escalate(2, 2), decide(3, "triage: apply", 3),
                           outcome(4, f"Applied in abc1234.\n{linked(1, 3)}", 4)),
                   finding(11, escalate(12, 2), decide(13, "triage: reject -- no", 3),
                           outcome(14, f"{FIX}\n{linked(11, 13)}", 4))]
        self.assertEqual(self.observed(threads), {("E1", "follow", "", self.r(3)),
                                                  ("E11", "human", "unproven", None)})

    def test_an_unproven_apply_stays_pending_with_its_decision(self):
        """US1 scenario 4: an inline or grouped apply linked by a reply without a verified fix keeps the same
        decision in follow-through. A later linked reply with a fix handles it, and an edit to the decision
        after the unproven reply still asks a person again (FR-007)."""
        request = "Applied in abc1234."
        source = choices.Response(4400, "owner", at(3), "apply", ("E11", "E21"), "1a2b3c4d5e6f", "")
        audit = {key: choices.audit_line(PR_URL, key, source) for key in ("E11", "E21")}
        grouped = {"E11": [grouped_decision(4400)], "E21": [grouped_decision(4400)]}
        threads = [finding(1, escalate(2, 2), decide(3, "triage: apply", 3), outcome(4, f"{request}\n{linked(1, 3)}", 4)),
                   finding(11, escalate(12, 2), outcome(14, f"{request}\n{audit['E11']}", 4)),
                   finding(21, escalate(22, 2), outcome(24, f"Not applied: tests failed.\n{audit['E21']}", 4)),
                   finding(31, escalate(32, 2), decide(33, "triage: apply", 3),
                           outcome(34, f"Done.\n{linked(31, 33)}", 4))]
        group = f"{PR_URL}#issuecomment-4400"
        self.assertEqual(self.observed(threads, grouped),
                         {("E1", "follow", "", self.r(3)), ("E11", "follow", "", group),
                          ("E21", "follow", "", group), ("E31", "follow", "", self.r(33))})
        self.assertEqual({s.reason for s in (sweep.finding_state(t, self.decides, grouped) for t in threads)}, {""})

        fixed = [finding(1, escalate(2, 2), decide(3, "triage: apply", 3), outcome(4, f"{request}\n{linked(1, 3)}", 4),
                         outcome(5, f"{FIX}\n{linked(1, 3)}", 5)),
                 finding(11, escalate(12, 2), outcome(14, f"{request}\n{audit['E11']}", 4),
                         outcome(15, f"{FIX}\n{audit['E11']}", 5))]
        self.assertEqual(self.observed(fixed, grouped), {("E1", "handled", "", None), ("E11", "handled", "", None)})

        edited = finding(1, escalate(2, 2), decide(3, "triage: apply", 3, edited=5),
                         outcome(4, f"{request}\n{linked(1, 3)}", 4))
        newer = finding(11, escalate(12, 2), decide(13, "triage: apply", 3),
                        outcome(14, f"{request}\n{linked(11, 13)}", 4), decide(15, "triage: reject -- not needed", 5))
        reopened = finding(21, escalate(22, 2), decide(23, "triage: apply", 3),
                           outcome(24, f"{request}\n{linked(21, 23)}", 4),
                           escalate(25, 5, "\n" + choices.none_line(21)))
        self.assertEqual(self.observed([edited, newer, reopened]),
                         {("E1", "human", "edited", None), ("E11", "follow", "", self.r(15)),
                          ("E21", "human", "escalated", None)})

    def test_grouped_partial_completion(self):
        source = choices.Response(4400, "owner", at(3), "apply", ("E1", "E11"), "1a2b3c4d5e6f", "")
        audit = {key: choices.audit_line(PR_URL, key, source) for key in ("E1", "E11")}
        done = finding(1, escalate(2, 2), outcome(4, f"{FIX}\n{audit['E1']}", 4))
        handoff = finding(11, escalate(12, 2),
                          outcome(14, blocked(11, "issuecomment-4400") + "\n" + audit["E11"], 4))
        waiting = finding(21, escalate(22, 2))
        decision = grouped_decision(4400)
        grouped = {"E1": [decision], "E11": [decision]}
        self.assertEqual(self.observed([done, handoff, waiting], grouped),
                         {("E1", "handled", "", None), ("E11", "human", "handoff", None),
                          ("E21", "human", "escalated", None)})

    def test_a_finding_its_grouped_round_did_not_reach_still_needs_follow_through(self):
        source = comment("triage: apply E1 E11 @1a2b3c4d5e6f", 4400, 3, "owner", "User")
        audit = choices.audit_line(PR_URL, "E1", choices.parse(source))
        threads = [finding(1, escalate(2, 2), outcome(4, f"{FIX}\n{audit}", 4), resolved=True),
                   finding(11, escalate(12, 2)), finding(21, escalate(22, 2))]
        with patch.object(sweep, "original_response", return_value=True):
            checked = sweep.with_group_history(REPO, 14, threads, [source], self.decides)
        self.assertEqual(self.observed(checked, {f"E{t['comments'][0]['databaseId']}": t["grouped_decisions"]
                                                 for t in checked if "grouped_decisions" in t}),
                         {("E1", "handled", "", None), ("E11", "follow", "", f"{PR_URL}#issuecomment-4400"),
                          ("E21", "human", "escalated", None)})
        # An unverified source decides nothing: the reply that cites it can't clear the finding either.
        with patch.object(sweep, "original_response", return_value=False):
            checked = sweep.with_group_history(REPO, 14, threads, [source], self.decides)
        self.assertEqual(sweep.review_thread_counts(checked, self.decides), (3, ["PRRT_1", "PRRT_11", "PRRT_21"]))

    def test_an_unfinished_grouped_target_waits_for_a_fresh_decision(self):
        """P283c Q13 (B): a target a grouped response named but no trusted reply in its thread carried out stays
        pending under the claim policy. No reader replays it: the pre-check and the sweep start no round, the
        snapshot shows it with `needs_action: false` (test_gates), and SDD gates links it for a fresh grouped or
        inline decision. An inline decision still to carry out is the positive control."""
        source = comment("triage: apply E1 E11 @1a2b3c4d5e6f", 4400, 3, "owner", "User")
        audit = choices.audit_line(PR_URL, "E1", choices.parse(source))
        threads = [finding(1, escalate(2, 2), outcome(4, f"{FIX}\n{audit}", 4), resolved=True),
                   finding(11, escalate(12, 2))]
        with patch.object(sweep, "original_response", return_value=True):
            held = sweep.with_group_history(REPO, 14, threads, [source], self.decides)[1]
        state = sweep.thread_state(held, self.decides)
        self.assertEqual((state.state, state.decision.kind), ("follow", "grouped"))
        self.assertTrue(sweep.claim_only(state))
        inline = finding(21, escalate(22, 2), decide(23, "triage: apply", 3))
        self.assertFalse(sweep.claim_only(sweep.thread_state(inline, self.decides)))

        def dispatch(items):
            return sweep.plan(PR, [], lambda: items, lambda: [], self.decides)[0]

        self.assertEqual((self.precheck([held]), dispatch([held])), (False, "skip"))
        self.assertEqual((self.precheck([held, inline]), dispatch([held, inline])), (True, "dispatch"))
        self.assertEqual(sweep.finding_actions([held, inline], self.decides),
                         [f"- [E11]({self.r(11)}) · needs a fresh decision ([grouped response]"
                          f"({PR_URL}#issuecomment-4400) unfinished): reply `triage: <decision>` in the thread, "
                          "or name `E11` in **Review decisions**."])
        # It still blocks the gate, and the index keeps it selectable for a fresh grouped decision.
        self.assertEqual(sweep.review_thread_counts([held], self.decides), (1, []))
        self.assertIn("E11", sweep.decision_view(REPO, PR, [held], self.decides, []).entries)

    def test_an_answered_question_leaves_the_handoff_in_place(self):
        item = finding(11, escalate(12, 2), decide(77, "triage: apply", 3), outcome(14, blocked(11), 4),
                       decide(15, "triage: explain why", 5),
                       outcome(16, f"💬 **Explained** ([question]({self.r(15)})): because", 6))
        self.assertEqual(sweep.finding_state(item, self.decides).reason, "escalated")
        view = sweep.decision_view(REPO, PR, [item], self.decides, [])
        self.assertEqual([kind for _, _, kind in view.entries.values()], ["handoff"])

    def test_repeat_delivery_changes_nothing(self):
        receipt = f"{FIX}\n{linked(1, 3)}"
        once = finding(1, escalate(2, 2), decide(3, "triage: apply", 3), outcome(4, receipt, 4))
        twice = finding(1, escalate(2, 2), decide(3, "triage: apply", 3), outcome(4, receipt, 4),
                        outcome(5, receipt, 5))
        self.assertEqual(self.observed([once]), self.observed([twice]))
        self.assertEqual(sweep.finding_state(twice, self.decides).receipt["databaseId"], 5)

    def test_unlinked_replies_after_a_decision(self):
        new_format = finding(1, escalate(2, 2), decide(3, "triage: apply", 3),
                             outcome(4, f"{FIX}\n{choices.none_line(1)}", 4))
        legacy = finding(11, escalate(12, 2), decide(13, "triage: apply", 3), outcome(14, FIX, 4))
        legacy_linked = finding(21, escalate(22, 2), decide(23, "triage: apply", 3),
                                outcome(24, f"{FIX}\n{linked(21, 23)}", 4))
        self.assertEqual(self.observed([new_format, legacy, legacy_linked]),
                         {("E1", "follow", "", self.r(3)), ("E11", "human", "legacy", None),
                          ("E21", "handled", "", None)})

    def test_questions_return_to_whoever_waited(self):
        answer = f"💬 **Explained** ([question]({self.r(3)})): because"
        escalated = finding(1, escalate(2, 2), decide(3, "triage: explain why", 3), outcome(4, answer, 4))
        answer = f"💬 **Explained** ([question]({self.r(13)})): because"
        plain = finding(11, decide(13, "triage: explain why", 3), outcome(14, answer, 4))
        waiting = finding(21, escalate(22, 2), decide(23, "triage: explain why", 3))
        self.assertEqual(self.observed([escalated, plain, waiting]),
                         {("E1", "human", "escalated", None), ("E11", "handled", "", None),
                          ("E21", "follow", "", self.r(23))})

    def test_inline_handoff_waits_on_a_person(self):
        threads = [finding(11, escalate(12, 2), decide(77, "triage: apply", 3), outcome(14, blocked(11), 4))]
        self.assertEqual(self.observed(threads), {("E11", "human", "handoff", None)})

    def test_legacy_grouped_handoff_without_audit_preserves_verified_source(self):
        source = comment("triage: apply E11 @1a2b3c4d5e6f", 4400, 3, "owner", "User")
        receipt = outcome(14, blocked(11, "issuecomment-4400"), 4)
        for update, verified, expected in (({}, True, "handoff"), ({}, False, "escalated"),
                                           ({"lastEditedAt": at(5)}, True, "escalated"),
                                           ({"isMinimized": True}, True, "escalated")):
            with self.subTest(update=update, verified=verified), \
                    patch.object(sweep, "fetch_timeline", return_value=[source]), \
                    patch.object(sweep, "fetch_threads", return_value=[finding(11, escalate(12, 2),
                                                                               dict(receipt, **update))]), \
                    patch.object(sweep, "_review_head", return_value=HEAD), \
                    patch.object(sweep, "original_response", return_value=verified), redirect_stdout(StringIO()):
                timeline, threads = sweep.verified_review_history(REPO, PR["number"], self.decides, head=HEAD)
                self.assertEqual(sweep.thread_state(threads[0], self.decides).reason, expected)
                view = sweep.decision_view(REPO, PR, threads, self.decides, timeline)
                self.assertEqual(view.entries["E11"][2], "handoff" if expected == "handoff" else "")

    def test_a_same_second_tie_across_feeds_asks_again(self):
        threads = [finding(1, escalate(2, 2), decide(3, "triage: apply", 3))]
        self.assertEqual(self.observed(threads, {"E1": [grouped_decision(4400, "reject", 3)]}),
                         {("E1", "human", "conflict", None)})
        self.assertEqual(self.observed(threads, {"E1": [grouped_decision(4400, "reject", 4)]}),
                         {("E1", "follow", "", f"{PR_URL}#issuecomment-4400")})
        # A tie waits on a person even before triage ever replied in the thread.
        self.assertEqual(self.observed([finding(11, decide(13, "triage: apply", 3))],
                                       {"E11": [grouped_decision(4400, "reject", 3)]}),
                         {("E11", "human", "conflict", None)})

    def test_the_shared_read_binds_every_finding_to_the_requested_pr(self):
        """E5037368721 (FR-001, FR-009): a root comment whose URL names another PR, repository or anchor stops the
        read before any state, count or dispatch. The requested PR's own finding is the positive control."""
        def read(item):
            with patch.object(sweep, "_review_head", return_value=HEAD), \
                    patch.object(sweep, "fetch_timeline", return_value=[]), \
                    patch.object(sweep, "fetch_threads", return_value=[item]), redirect_stdout(StringIO()):
                return sweep.verified_review_history(REPO, PR["number"], self.decides, reader="gates")[1]

        self.assertEqual([t["id"] for t in read(finding(1, escalate(2, 2)))], ["PRRT_1"])
        for name, url in {"other PR": "https://github.com/octo/repo/pull/15#discussion_r1",
                          "other repository": "https://github.com/octo/other/pull/14#discussion_r1",
                          "other anchor": f"{PR_URL}#discussion_r9", "issue comment": f"{PR_URL}#issuecomment-1"}.items():
            item = finding(1, escalate(2, 2))
            item["comments"][0]["url"] = url
            with self.subTest(name), self.assertRaises(sweep.HistoryIncomplete):
                read(item)

    def test_an_incomplete_read_stops(self):
        no_author = decide(3, "triage: apply", 3)
        no_author["author"] = None
        anonymous = outcome(4, FIX, 4)
        anonymous["author"] = {}
        no_url = finding(1)
        del no_url["comments"][0]["url"]
        for name, item in {"decision author": finding(1, escalate(2, 2), no_author),
                           "triage author": finding(1, anonymous), "root URL": no_url,
                           "no comments": dict(finding(1), comments=[]),
                           "resolution": dict(finding(1), isResolved=None)}.items():
            with self.subTest(name), self.assertRaises(sweep.HistoryIncomplete):
                sweep.finding_state(item, self.decides)


class LegacyFindingTest(unittest.TestCase):
    """US3/FR-008: legacy findings resolve only through the three existing link lines (Q2); any other unlinked
    decision blocks with a link to the finding and exactly one action, never through blanket grandfathering."""

    setUp, observed, check_readers, r = (FindingStateTest.setUp, FindingStateTest.observed,
                                         FindingStateTest.check_readers, FindingStateTest.r)

    def actions(self, threads):
        return sweep.finding_actions(threads, self.decides)

    def action(self, root, reason="legacy"):
        return (f"- [E{root}]({self.r(root)}) · needs a human ({reason}): reply `triage: <decision>` in the thread, "
                f"or name `E{root}` in **Review decisions**.")

    def test_each_existing_link_line_resolves_the_finding_directly(self):
        source = choices.Response(4400, "owner", at(3), "apply", ("E11",), "1a2b3c4d5e6f", "")
        recheck = finding(1, escalate(2, 2), decide(3, "triage: apply", 3), outcome(4, f"{FIX}\n{linked(1, 3)}", 4))
        audit = finding(11, escalate(12, 2), outcome(14, f"{FIX}\n{choices.audit_line(PR_URL, 'E11', source)}", 4))
        receipt = finding(21, escalate(22, 2), decide(23, "triage: apply", 3),
                          outcome(24, blocked(21, "discussion_r23"), 4))
        threads = [recheck, audit, receipt]
        self.assertEqual(self.observed(threads, {"E11": [grouped_decision(4400)]}),
                         {("E1", "handled", "", None), ("E11", "handled", "", None),
                          ("E21", "human", "handoff", None)})
        self.assertNotIn("legacy", repr(self.observed(threads, {"E11": [grouped_decision(4400)]})))

    def test_no_blanket_grandfathering(self):
        """An outcome's kind, timing or a resolved thread never ties a legacy reply to its decision."""
        cases = {"applied with evidence": ("triage: apply", FIX),
                 "reasoned rejection": ("triage: reject -- not needed", "Not applied: out of scope"),
                 "instructions": ("triage: use a guard clause", FIX),
                 "plain note": ("triage: apply", "Done.")}
        for name, (text, body) in cases.items():
            for resolved in (False, True):
                with self.subTest(name, resolved=resolved):
                    item = finding(1, escalate(2, 2), decide(3, text, 3), outcome(4, body, 4), resolved=resolved)
                    self.assertEqual(self.observed([item]), {("E1", "human", "legacy", None)})
                    self.assertEqual(self.actions([item]), [self.action(1)])

    def test_an_unlinked_legacy_decision_asks_for_exactly_one_action(self):
        threads = [finding(1, escalate(2, 2), decide(3, "triage: apply", 3), outcome(4, FIX, 4)),
                   finding(11, escalate(12, 2), decide(13, "triage: apply", 3), outcome(14, FIX, 4)),
                   finding(21, escalate(22, 2), decide(23, "triage: apply", 3),
                           outcome(24, f"{FIX}\n{linked(21, 23)}", 4), resolved=True)]
        self.assertEqual(self.actions(threads), [self.action(1), self.action(11)])
        view = sweep.decision_view(REPO, PR, threads, self.decides, [])
        text = view.render()
        self.assertEqual(sorted(view.selectable), ["E1", "E11"])
        for key in ("E1", "E11"):
            self.assertEqual(text.count(f"or name `{key}` here."), 1, text)
            self.assertIn(f"**[{key}]({PR_URL}#discussion_r{key[1:]})** · legacy decision not linked to its outcome "
                          "· Next: maintainer", text)
        self.assertNotIn("E21", text)
        # A non-legacy finding that waits on a person keeps its own entry and the same one action.
        waiting = finding(31, escalate(32, 2))
        self.assertEqual(self.actions([waiting]), [self.action(31, "escalated")])
        self.assertNotIn("legacy", sweep.decision_view(REPO, PR, [waiting], self.decides, []).render())

    def test_answering_one_legacy_finding_clears_only_that_finding(self):
        """SC-004: a fresh decision, then a reply that links it, clears that finding and nothing else."""
        def first(fresh=(), reply=()):
            return finding(1, escalate(2, 2), decide(3, "triage: apply", 3), outcome(4, FIX, 4), *fresh, *reply)

        other = finding(11, escalate(12, 2), decide(13, "triage: apply", 3), outcome(14, FIX, 4))
        before = self.observed([first(), other])
        self.assertEqual(before, {("E1", "human", "legacy", None), ("E11", "human", "legacy", None)})
        fresh = [decide(5, "triage: apply", 5)]
        self.assertEqual(self.observed([first(fresh), other]),
                         {("E1", "follow", "", self.r(5)), ("E11", "human", "legacy", None)})
        self.assertEqual(self.actions([first(fresh), other]), [self.action(11)])
        done = [outcome(6, f"{FIX}\n{linked(1, 5)}", 6)]
        self.assertEqual(self.observed([first(fresh, done), other]),
                         {("E1", "handled", "", None), ("E11", "human", "legacy", None)})
        self.assertEqual(self.actions([dict(first(fresh, done), isResolved=True), other]), [self.action(11)])
        # Until a maintainer resolves its thread, the handled finding is listed for manual closure only (E5036993994).
        self.assertEqual([line.split(" · ")[1].split(" (")[0] for line in self.actions([first(fresh, done), other])],
                         ["outcome posted", "needs a human"])
        # A grouped answer works the same way.
        source = choices.Response(4400, "owner", at(5), "apply", ("E11",), "1a2b3c4d5e6f", "")
        answered = finding(11, *other["comments"][1:],
                           outcome(16, f"{FIX}\n{choices.audit_line(PR_URL, 'E11', source)}", 6))
        self.assertEqual(self.observed([first(), answered], {"E11": [grouped_decision(4400, second=5)]}),
                         {("E1", "human", "legacy", None), ("E11", "handled", "", None)})

    def test_the_gates_summary_lists_each_blocking_finding_once(self):
        threads = [finding(1, escalate(2, 2), decide(3, "triage: apply", 3), outcome(4, FIX, 4)),
                   finding(11, escalate(12, 2)), finding(21)]
        with tempfile.TemporaryDirectory() as tmp:
            summary, output = Path(tmp, "summary.md"), Path(tmp, "output")
            env = {"GITHUB_REPOSITORY": REPO, "PR": "14", "GITHUB_STEP_SUMMARY": str(summary),
                   "GITHUB_OUTPUT": str(output)}
            with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", ["sweep", "--count-review-threads"]), \
                    patch.object(sweep, "decision_checker", return_value=self.decides), \
                    patch.object(sweep, "verified_review_history", return_value=([], threads)), \
                    redirect_stdout(StringIO()) as out:
                self.assertEqual(sweep.main(), 0)
            self.assertEqual(summary.read_text(encoding="utf-8"),
                             "### Review findings that need a person\n\n"
                             f"{self.action(1)}\n{self.action(11, 'escalated')}\n")
            self.assertIn("escalated_ids=PRRT_1,PRRT_11\n", output.read_text(encoding="utf-8"))
            self.assertNotIn("discussion_r", out.getvalue())
