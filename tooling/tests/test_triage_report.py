"""Check the offline triage report: recorded history in, JSON out, nothing else (#180)."""

import builtins
import copy
import io
import json
import os
import re
import socket
import subprocess
import sys
import unittest
import urllib.request
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tooling" / "ci"))
import triage_report as report


HEAD = "a" * 40
SECRET = "HOSTILE-7f3c<script>"


def snapshot(**changes):
    document = {
        "pr": {"repository": "octo/repo", "number": 14, "branch": "feature"},
        "head": HEAD,
        "coverage": {source: "complete" for source in report.SOURCES},
        "history": {source: [] for source in report.SOURCES},
    }
    document.update(changes)
    return document


FOOTER = "\n\n<!-- gh-aw-agentic-workflow: SDD review triage, workflow_id: sdd-review-triage, run: 1 -->"
BOT = {"__typename": "Bot", "login": "github-actions"}
CODE = "0123456789ab"
OLD = "b" * 40


def person(cid, body, at, login="maintainer", **extra):
    return {"databaseId": cid, "author": {"__typename": "User", "login": login}, "createdAt": at,
            "lastEditedAt": None, "isMinimized": False, "body": body, **extra}


def triage(cid, body, at, author=BOT, footer=FOOTER):
    return {"databaseId": cid, "author": dict(author), "createdAt": at, "lastEditedAt": None,
            "isMinimized": False, "body": body + footer}


def thread(root, *replies, resolved=False):
    comments = [{"databaseId": root, "author": {"__typename": "Bot", "login": "copilot-pull-request-reviewer"},
                 "createdAt": "2026-12-01T00:00:00Z", "lastEditedAt": None, "isMinimized": False,
                 "body": f"Finding {root}"},
                triage(root + 1, "🙋 **Escalated:** needs a person", "2026-12-01T01:00:00Z"), *replies]
    return {"id": f"PRRT_{root}", "isResolved": resolved, "comments": comments}


def comment(cid, body, at, login="maintainer", **extra):
    event = {"event": "commented", "id": cid, "user": {"login": login, "type": "User"},
             "created_at": at, "updated_at": at, "body": body}
    event.update(extra)
    return event


def index(cid=900, at="2026-12-02T00:00:00Z"):
    return {"event": "commented", "id": cid, "user": {"login": "github-actions[bot]", "type": "Bot"},
            "created_at": at, "updated_at": at, "body": "<!-- sdd-review-decisions:v1 0123456789abcdef -->\n"}


def record(threads, head=HEAD, **changes):
    value = {"comment": 900, "code": CODE, "issued": "2026-12-02T00:00:00Z", "head": head, "claim": None,
             "entries": [{"key": f"E{t['comments'][0]['databaseId']}", "thread": t["id"],
                          "escalation": t["comments"][1]["databaseId"], "decision": ""} for t in threads]}
    value.update(changes)
    return value


def history(threads=(), timeline=(), indexes=(), **more):
    base = {"threads": list(threads), "timeline": list(timeline), "indexes": list(indexes),
            "permissions": [{"login": "maintainer", "permission": "write", "blocked": False},
                            {"login": "other", "permission": "maintain", "blocked": False},
                            {"login": "reader", "permission": "read", "blocked": False}],
            "commits": [{"sha": OLD, "pushed_at": "2026-11-30T00:00:00Z"},
                        {"sha": HEAD, "pushed_at": "2026-12-01T12:00:00Z"}]}
    base.update(more)
    return snapshot(history={source: base.get(source, []) for source in report.SOURCES})


def selected(document):
    return report.select(report.load(document))


FIX = "c" * 40
FIXTURES = ROOT / "tooling" / "tests" / "fixtures" / "triage_report"
ROOTS = (10, 30, 50, 70, 90, 110)


def verdict(cid, at="2026-12-01T13:00:00Z", commit=FIX, head=HEAD, run=7, attempt=1, **changes):
    reply = triage(cid, f"Applied in `{commit}`.\nEvidence: passed at `{head[:12]}`: "
                        f"[checks](https://github.com/octo/repo/actions/runs/{run}/attempts/{attempt})", at)
    reply.update(changes)
    return reply


def six(grouped=True):
    """Six escalated findings, each with a verified fix at the current head; one maintainer acknowledges all."""
    threads = [thread(root, verdict(root + 2)) for root in ROOTS]
    ids = " ".join(f"E{root}" for root in ROOTS)
    timeline, indexes = [], []
    if grouped:
        timeline = [index(), comment(901, f"triage: resolve {ids} @{CODE}", "2026-12-03T00:00:00Z")]
        indexes = [record(threads)]
    else:
        for t in threads:
            t["comments"].append(person(t["comments"][0]["databaseId"] + 3, "triage: apply", "2026-12-03T00:00:00Z"))
    return history(threads, timeline, indexes,
                   commits=[{"sha": OLD, "pushed_at": "2026-11-30T00:00:00Z"},
                            {"sha": FIX, "pushed_at": "2026-12-01T10:00:00Z"},
                            {"sha": HEAD, "pushed_at": "2026-12-01T12:00:00Z"}],
                   runs=[{"id": 7, "attempt": 1, "head_sha": HEAD, "ref": "refs/heads/feature",
                          "status": "completed", "conclusion": "success"}],
                   jobs=[{"run": 7, "attempt": 1, "conclusion": "success"},
                         {"run": 7, "attempt": 1, "conclusion": "success"}])


def classified(document):
    return [(c.entry, c.state, c.reason) for c in report.classify(report.load(document))]


class Boundaries:
    """Count attempted network, subprocess, model and write requests while active."""

    MODEL = re.compile(r"\b(copilot|openai|anthropic|models)\b", re.I)

    def __init__(self):
        self.calls = {"network": 0, "subprocess": 0, "model": 0, "write": 0}

    def _deny(self, kind, detail=""):
        def blocked(*args, **kwargs):
            self.calls[kind] += 1
            if self.MODEL.search(f"{detail} {args!r}"):
                self.calls["model"] += 1
            raise PermissionError(f"blocked {kind}")
        return blocked

    def _open(self, original):
        def guarded(file, mode="r", *args, **kwargs):
            if isinstance(file, int) or any(flag in mode for flag in "wax+"):
                self.calls["write"] += 1
                raise PermissionError("blocked write")
            return original(file, mode, *args, **kwargs)
        return guarded

    def __enter__(self):
        self._stack = ExitStack()
        enter = self._stack.enter_context
        for name in ("connect", "connect_ex", "sendto"):
            enter(patch.object(socket.socket, name, self._deny("network")))
        enter(patch.object(socket, "create_connection", self._deny("network")))
        enter(patch.object(socket, "getaddrinfo", self._deny("network")))
        enter(patch.object(urllib.request, "urlopen", self._deny("network")))
        enter(patch.object(subprocess, "Popen", self._deny("subprocess")))
        enter(patch.object(os, "system", self._deny("subprocess")))
        enter(patch.object(os, "posix_spawn", self._deny("subprocess")))
        enter(patch.object(builtins, "open", self._open(builtins.open)))
        enter(patch.object(io, "open", self._open(io.open)))
        for name in ("replace", "rename", "remove", "unlink", "mkdir", "makedirs", "rmdir"):
            enter(patch.object(os, name, self._deny("write")))
        return self

    def __exit__(self, *exc):
        return self._stack.__exit__(*exc)

    @property
    def total(self):
        return sum(self.calls.values())


class BoundariesTest(unittest.TestCase):
    def test_detects_each_kind_of_request(self):
        with Boundaries() as seen:
            for attempt in (lambda: socket.create_connection(("example.com", 443)),
                            lambda: subprocess.run(["gh", "models", "run"]),
                            lambda: open(os.devnull, "w"),
                            lambda: os.replace("a", "b")):
                with self.assertRaises(PermissionError):
                    attempt()
        self.assertEqual(seen.calls, {"network": 1, "subprocess": 1, "model": 1, "write": 2})


class ReaderTest(unittest.TestCase):
    def test_reads_a_complete_snapshot_without_side_effects(self):
        document = snapshot()
        document["history"]["timeline"] = [{"event": "commented", "id": 1}]
        before = copy.deepcopy(document)
        with Boundaries() as seen:
            loaded = report.load(document)
        self.assertEqual(seen.total, 0)
        self.assertEqual(document, before)
        self.assertEqual(loaded.pr, report.PullRequest("octo/repo", 14, "feature"))
        self.assertEqual(loaded.head, HEAD)
        self.assertTrue(loaded.complete)
        self.assertEqual(loaded.gaps, ())
        self.assertEqual(loaded.history["timeline"], ({"event": "commented", "id": 1},))
        loaded.history["timeline"][0]["id"] = 2
        self.assertEqual(document["history"]["timeline"][0]["id"], 1)

    def test_empty_and_incomplete_sources_differ(self):
        for reason in ("timeout", "missing_page", "rate_limit", "read_failure", "untrusted"):
            with self.subTest(reason=reason):
                document = snapshot()
                document["coverage"]["threads"] = reason
                document["history"]["threads"] = [{"id": "PRRT_1"}]
                loaded = report.load(document)
                self.assertFalse(loaded.complete)
                self.assertEqual(loaded.gaps, (("threads", reason),))
                self.assertEqual(loaded.history["threads"], ({"id": "PRRT_1"},))
                self.assertEqual(loaded.history["reviews"], ())
                self.assertTrue(loaded.covered("reviews"))
                self.assertFalse(loaded.covered("threads"))

    def test_unrecorded_sources_are_gaps_not_empty(self):
        document = snapshot()
        del document["coverage"]["runs"]
        del document["history"]["runs"]
        del document["history"]["jobs"]
        document["coverage"]["jobs"] = "rate_limit"
        loaded = report.load(document)
        self.assertFalse(loaded.complete)
        self.assertEqual(loaded.gaps, (("runs", "unrecorded"), ("jobs", "rate_limit")))
        self.assertEqual(loaded.history["runs"], ())

    def test_rejects_malformed_envelopes(self):
        cases = {
            "not an object": [],
            "extra key": snapshot(extra=1),
            "missing head": {k: v for k, v in snapshot().items() if k != "head"},
            "short head": snapshot(head="a" * 39),
            "uppercase head": snapshot(head="A" * 40),
            "bad repository": snapshot(pr={"repository": "octo", "number": 14, "branch": "feature"}),
            "boolean number": snapshot(pr={"repository": "octo/repo", "number": True, "branch": "feature"}),
            "zero number": snapshot(pr={"repository": "octo/repo", "number": 0, "branch": "feature"}),
            "blank branch": snapshot(pr={"repository": "octo/repo", "number": 14, "branch": " "}),
            "extra pr key": snapshot(pr={"repository": "octo/repo", "number": 14, "branch": "f", "x": 1}),
            "unknown source": snapshot(history={**snapshot()["history"], SECRET: []}),
            "unknown coverage": snapshot(coverage={**snapshot()["coverage"], "threads": SECRET}),
            "complete but absent": snapshot(history={k: [] for k in report.SOURCES if k != "threads"}),
            "item not object": snapshot(history={**snapshot()["history"], "threads": [SECRET]}),
            "collection not list": snapshot(history={**snapshot()["history"], "threads": {}}),
        }
        for name, document in cases.items():
            with self.subTest(name), self.assertRaises(report.InvalidSnapshot) as caught:
                report.load(document)
            self.assertIn(str(caught.exception), report.DIAGNOSTICS)

    def test_parse_rejects_duplicate_keys_and_bad_encoding(self):
        valid = json.dumps(snapshot())
        cases = {
            "duplicate top": valid[:-1] + f', "head": "{HEAD}"}}',
            "duplicate nested": json.dumps(snapshot()).replace(
                '"number": 14', f'"number": 14, "number": 15'),
            "nan": valid.replace('"number": 14', '"number": NaN'),
            "truncated": valid[:20] + SECRET,
            "not utf-8": b"\xff\xfe" + SECRET.encode(),
            "deep": "[" * 100000 + "]" * 100000,
        }
        for name, text in cases.items():
            with self.subTest(name), self.assertRaises(report.InvalidSnapshot) as caught:
                report.parse(text.encode() if isinstance(text, str) else text)
            self.assertNotIn(SECRET, str(caught.exception))
            self.assertIn(str(caught.exception), report.DIAGNOSTICS)
        self.assertTrue(report.parse(valid.encode()).complete)


class InlineSelectionTest(unittest.TestCase):
    def test_newest_eligible_inline_decision_wins(self):
        t = thread(10, person(20, "triage: reject -- out of scope", "2026-12-02T00:00:00Z"),
                   person(21, "triage: apply", "2026-12-03T00:00:00Z", login="reader"),
                   person(22, "triage: apply", "2026-12-03T00:00:00Z", login="other"))
        [result] = selected(history([t]))
        self.assertEqual((result.entry, result.state, result.instruction.source, result.instruction.action,
                          result.instruction.revision, result.instruction.targets, result.instruction.grouped),
                         ("E10", "", 22, "apply", HEAD, ("E10",), False))

    def test_confirmed_denial_falls_back_but_uncertainty_never_revives(self):
        older = person(20, "triage: reject -- duplicate finding", "2026-12-02T00:00:00Z")
        [denied] = selected(history([thread(10, older, person(21, "triage: apply", "2026-12-03T00:00:00Z",
                                                                login="reader"))]))
        self.assertEqual((denied.instruction.action, denied.instruction.reason), ("reject", "duplicate finding"))
        cases = {
            "unknown actor": (person(21, "triage: apply", "2026-12-03T00:00:00Z", login="stranger"),
                              "complete", ("reconfirmation_required", "unauthorized")),
            "unread permissions": (person(21, "triage: apply", "2026-12-03T00:00:00Z", login="stranger"),
                                   "rate_limit", ("incomplete", "history_gap")),
            "edited": (person(21, "triage: apply", "2026-12-03T00:00:00Z", lastEditedAt="2026-12-03T00:01:00Z"),
                       "complete", ("reconfirmation_required", "stale")),
            "missing author": (dict(person(21, "triage: apply", "2026-12-03T00:00:00Z"), author={}),
                               "complete", ("incomplete", "history_gap")),
        }
        for name, (newer, coverage, expected) in cases.items():
            with self.subTest(name):
                document = history([thread(10, older, newer)])
                document["coverage"]["permissions"] = coverage
                [result] = selected(document)
                self.assertEqual((result.state, result.reason), expected)
                self.assertIsNone(result.instruction)

    def test_explanations_and_earlier_rounds_are_not_decisions(self):
        before = person(20, "triage: apply", "2026-12-01T00:30:00Z")
        question = person(21, "triage: explain why", "2026-12-03T00:00:00Z")
        self.assertEqual(selected(history([thread(10, before)])), [])
        self.assertEqual(selected(history([thread(10, person(19, "triage: apply", "2026-12-02T00:00:00Z"),
                                                   question)])), [])

    def test_instruction_revision_comes_from_head_history(self):
        t = thread(10, person(20, "triage: apply", "2026-12-01T06:00:00Z"))
        t["comments"][1]["createdAt"] = "2026-12-01T05:00:00Z"
        [result] = selected(history([t]))
        self.assertEqual((result.state, result.reason, result.instruction.revision),
                         ("reconfirmation_required", "stale", OLD))
        document = history([t], commits=[])
        [result] = selected(document)
        self.assertEqual((result.state, result.reason), ("incomplete", "history_gap"))


class GroupSelectionTest(unittest.TestCase):
    def group(self, body, *extra, threads=None, **changes):
        threads = threads or [thread(10), thread(30), thread(50)]
        timeline = [index(), comment(901, body, "2026-12-03T00:00:00Z"), *extra]
        return history(threads, timeline, [record(threads, **changes)])

    def results(self, document):
        return [(r.entry, r.state, r.reason) for r in selected(document)]

    def test_valid_group_names_each_target(self):
        document = self.group(f"triage: resolve E10 E30 @{CODE}")
        original = copy.deepcopy(document)
        results = selected(document)
        self.assertEqual([(r.entry, r.state, r.instruction.targets, r.instruction.grouped) for r in results],
                         [("E10", "", ("E10", "E30"), True), ("E30", "", ("E10", "E30"), True)])
        self.assertEqual(document, original)  # No claim, code or index mutation.

    def test_shared_reason_for_grouped_rejection(self):
        [first, _] = selected(self.group(f"triage: reject E10 E30 @{CODE} -- covered by #12"))
        self.assertEqual((first.instruction.action, first.instruction.reason), ("reject", "covered by #12"))

    def test_any_invalid_member_invalidates_the_whole_group(self):
        invalid = ("reconfirmation_required", "invalid_selection")
        stale = ("reconfirmation_required", "stale")
        ids = " ".join(f"E{n}" for n in range(1, 32))
        cases = {
            "duplicate ids": (f"triage: resolve E10 E10 @{CODE}", (), {}, invalid),
            "wrong code": ("triage: resolve E10 E30 @ffffffffffff", (), {}, invalid),
            "31 ids": (f"triage: resolve {ids} @{CODE}", (), {}, invalid),
            "combined": (f"triage: resolve E10 @{CODE}\ntriage: reject E30 @{CODE} -- no", (), {}, invalid),
            "unselectable": (f"triage: resolve E10 E99 @{CODE}", (), {}, invalid),
            "tie": (f"triage: resolve E10 @{CODE}",
                    (comment(902, f"triage: reject E30 @{CODE} -- no", "2026-12-03T00:00:00Z", login="other"),),
                    {}, invalid),
            "reused code": (f"triage: resolve E10 @{CODE}",
                            (comment(899, f"triage: resolve E30 @{CODE}", "2026-12-02T12:00:00Z"),), {}, invalid),
            "edited text": (f"triage: resolve E10 E30 @{CODE}", (), {"updated_at": "2026-12-03T00:05:00Z"}, stale),
            "unauthorized": (f"triage: resolve E10 E30 @{CODE}", (), {"login": "reader"},
                             ("reconfirmation_required", "unauthorized")),
        }
        for name, (body, extra, edit, expected) in cases.items():
            with self.subTest(name):
                document = self.group(body, *extra)
                response = document["history"]["timeline"][1]
                if "login" in edit:
                    response["user"]["login"] = edit.pop("login")
                response.update(edit)
                results = self.results(document)
                self.assertTrue(results)
                self.assertTrue(all((state, reason) == expected for _, state, reason in results), results)

    def test_changed_access_revision_or_unselected_context_is_stale(self):
        threads = [thread(10), thread(30), thread(50)]
        moved = self.group(f"triage: resolve E10 @{CODE}", head=OLD)
        changed = self.group(f"triage: resolve E10 @{CODE}", threads=threads)
        changed["history"]["threads"][2]["comments"].append(person(60, "triage: apply", "2026-12-02T06:00:00Z"))
        blocked = self.group(f"triage: resolve E10 @{CODE}")
        blocked["history"]["permissions"][0]["blocked"] = True
        self.assertEqual(self.results(moved), [("E10", "reconfirmation_required", "stale")])
        self.assertEqual(self.results(changed)[-1], ("E10", "reconfirmation_required", "stale"))
        self.assertEqual(self.results(blocked), [("E10", "reconfirmation_required", "unauthorized")])

    def test_unclear_claim_needs_reconfirmation_even_with_gaps(self):
        body = f"triage: resolve E10 E30 @{CODE}"
        cases = {
            "other claim": self.group(body, claim=777),
            "two indexes": self.group(body, index(905)),
            "minimized index": self.group(body),
        }
        cases["minimized index"]["history"]["timeline"][0]["minimized"] = True
        gap = self.group(body)
        gap["coverage"]["indexes"] = "missing_page"
        gap["history"]["indexes"] = []
        cases["unread index"] = gap
        for name, document in cases.items():
            with self.subTest(name):
                original = copy.deepcopy(document)
                self.assertEqual(self.results(document), [("E10", "reconfirmation_required", "unclear_claim"),
                                                          ("E30", "reconfirmation_required", "unclear_claim")])
                self.assertEqual(document, original)

    def test_matching_claim_is_accepted_and_gaps_are_not_empty(self):
        document = self.group(f"triage: resolve E10 @{CODE}", claim=901)
        self.assertEqual(self.results(document), [("E10", "", "")])
        document["coverage"]["timeline"] = "timeout"
        self.assertEqual(self.results(document), [("E10", "incomplete", "history_gap")])


class ProofTest(unittest.TestCase):
    def test_fixture_matches_the_builder(self):
        self.assertEqual(json.loads((FIXTURES / "six.json").read_text(encoding="utf-8")), six())

    def test_six_inline_or_grouped_fixes_are_proven(self):
        for grouped in (True, False):
            with self.subTest(grouped=grouped):
                document = six(grouped)
                with Boundaries() as seen:
                    results = report.classify(report.load(document))
                self.assertEqual(seen.total, 0)
                self.assertEqual([(c.entry, c.state, c.reason, c.actor, c.step, c.revision) for c in results],
                                 [(f"E{r}", "proven_fix", "matching_proof", "none", "none", HEAD) for r in ROOTS])
                self.assertEqual({c.via for c in results}, {"grouped" if grouped else "inline"})

    def test_one_missing_verdict_leaves_five_proven(self):
        document = six()
        del document["history"]["threads"][3]["comments"][2]
        results = classified(document)
        self.assertEqual([r for r in results if r[1] == "proven_fix"], [(f"E{r}", "proven_fix", "matching_proof")
                                                                         for r in ROOTS if r != 70])
        self.assertIn(("E70", "outstanding", "missing_proof"), results)

    def test_lookalike_evidence_earns_no_credit(self):
        handoff = triage(72, "🙋 **Escalated:** blocked\nHandoff E70: [decision](https://github.com/octo/repo/pull/14"
                             f"#discussion_r73) on `feature` at `{HEAD}`", "2026-12-01T13:00:00Z")
        cases = {
            "green check alone": lambda t, d: t["comments"].pop(2),
            "wrong attempt": lambda t, d: d["history"]["runs"].append(
                {"id": 7, "attempt": 2, "head_sha": HEAD, "ref": "refs/heads/feature",
                 "status": "completed", "conclusion": "failure"}),
            "merge ref": lambda t, d: d["history"]["runs"][0].update(ref="refs/pull/14/merge"),
            "failed job": lambda t, d: d["history"]["jobs"].append({"run": 7, "attempt": 1, "conclusion": "failure"}),
            "handoff": lambda t, d: t["comments"].__setitem__(2, handoff),
            "forged footer": lambda t, d: t["comments"].__setitem__(2, dict(
                verdict(72), body=verdict(72)["body"] + "\n<!-- gh-aw-agentic-workflow: workflow_id: other -->")),
            "edited reply": lambda t, d: t["comments"][2].update(lastEditedAt="2026-12-01T14:00:00Z"),
            "wrong bot": lambda t, d: t["comments"][2].update(author={"__typename": "Bot", "login": "evil[bot]"}),
            "person quoting": lambda t, d: t["comments"][2].update(author={"__typename": "User", "login": "maintainer"}),
            "closed thread": lambda t, d: (t["comments"].pop(2), t.update(isResolved=True)),
            "other patch": lambda t, d: t["comments"].__setitem__(2, verdict(72, commit="d" * 40)),
            "earlier revision": lambda t, d: t["comments"].__setitem__(2, verdict(72, head=OLD)),
            "after the instruction": lambda t, d: t["comments"].__setitem__(2, verdict(72, at="2026-12-04T00:00:00Z")),
        }
        for name, change in cases.items():
            with self.subTest(name):
                document = six(grouped=False)
                change(document["history"]["threads"][3], document)
                results = classified(document)
                proven = [r for r in results if r[1] == "proven_fix"]
                if name in ("wrong attempt", "merge ref", "failed job"):
                    self.assertEqual(proven, [])  # One shared run: no thread keeps credit.
                else:
                    self.assertEqual(len(proven), 5)
                self.assertIn(("E70", "outstanding", "edit"), results)

    def test_dismissals_need_an_explicit_reason(self):
        threads = [thread(10, person(20, "triage: reject -- duplicate of E30", "2026-12-03T00:00:00Z")),
                   thread(30, person(40, "triage: reject", "2026-12-03T00:00:00Z")),
                   thread(50, person(60, "triage: rename the helper instead", "2026-12-03T00:00:00Z"))]
        self.assertEqual(classified(history(threads)), [("E10", "reasoned_dismissal", "explicit_reason"),
                                                         ("E30", "outstanding", "missing_reason"),
                                                         ("E50", "outstanding", "judgment")])
        document = six()
        document["history"]["timeline"][1]["body"] = f"triage: reject E10 E30 @{CODE} -- tracked in #12"
        self.assertEqual(classified(document), [("E10", "reasoned_dismissal", "explicit_reason"),
                                                ("E30", "reasoned_dismissal", "explicit_reason")])

    def test_unread_evidence_is_incomplete_not_missing(self):
        for source in ("runs", "jobs", "commits"):
            with self.subTest(source):
                document = six()
                document["coverage"][source] = "missing_page"
                self.assertEqual({r[1:] for r in classified(document)}, {("incomplete", "history_gap")})

    def test_changed_head_reuses_no_proof(self):
        document = six()
        document["head"] = "e" * 40
        document["history"]["commits"].append({"sha": "e" * 40, "pushed_at": "2026-12-04T00:00:00Z"})
        self.assertEqual({r[1:] for r in classified(document)}, {("reconfirmation_required", "stale")})


class CommandTest(unittest.TestCase):
    def run_main(self, data):
        stdout, stderr = io.StringIO(), io.StringIO()
        with Boundaries() as seen:
            code = report.main(io.BytesIO(data), stdout, stderr)
        return code, stdout.getvalue(), stderr.getvalue(), seen

    def test_valid_snapshot_prints_one_report(self):
        document = snapshot()
        document["coverage"]["runs"] = "timeout"
        code, out, err, seen = self.run_main(json.dumps(document).encode())
        self.assertEqual((code, err, seen.total), (0, "", 0))
        self.assertEqual(json.loads(out), {"head": HEAD, "complete": False, "items": [], "effects": []})

    def test_invalid_snapshot_exits_2_without_echo(self):
        for data in (b"", SECRET.encode(), json.dumps(snapshot(head=SECRET)).encode()):
            with self.subTest(data=data[:10]):
                code, out, err, seen = self.run_main(data)
                self.assertEqual((code, out, seen.total), (2, "", 0))
                self.assertNotIn(SECRET, err)
                self.assertIn(err.strip(), [f"triage_report: {d}" for d in report.DIAGNOSTICS])

    def test_script_reads_stdin(self):
        script = ROOT / "tooling" / "ci" / "triage_report.py"
        done = subprocess.run([sys.executable, "-B", str(script)], input=json.dumps(snapshot()).encode(),
                              capture_output=True, check=False, timeout=30)
        self.assertEqual((done.returncode, done.stderr), (0, b""))
        self.assertTrue(json.loads(done.stdout)["complete"])


class IsolationTest(unittest.TestCase):
    def test_no_live_client_or_caller(self):
        source = (ROOT / "tooling" / "ci" / "triage_report.py").read_text(encoding="utf-8")
        for module in ("subprocess", "socket", "urllib", "http", "requests", "notify", "readiness_github"):
            self.assertNotRegex(source, rf"^\s*(import|from)\s+{module}\b", module)
        callers = [path for folder in ("tooling/ci", ".github/workflows", ".github/actions")
                   for path in (ROOT / folder).rglob("*")
                   if path.is_file() and path.suffix in {".py", ".sh", ".yml", ".yaml", ".md", ".json"}
                   and path.name != "triage_report.py"
                   and "triage_report" in path.read_text(encoding="utf-8", errors="ignore")]
        self.assertEqual(callers, [])


if __name__ == "__main__":
    unittest.main()
