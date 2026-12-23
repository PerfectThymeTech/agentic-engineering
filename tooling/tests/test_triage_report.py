"""Check the offline triage report: recorded history in, JSON out, nothing else (#180)."""

import builtins
import copy
import hashlib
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
             "created_at": at, "updated_at": at, "body": body, "minimized": False, "last_edited_at": None}
    event.update(extra)
    return event


def index(cid=900, at="2026-12-02T00:00:00Z", body="<!-- sdd-review-decisions:v1 0123456789abcdef -->\n"):
    return {"event": "commented", "id": cid, "user": {"login": "github-actions[bot]", "type": "Bot"},
            "created_at": at, "updated_at": at, "body": body, "minimized": False, "last_edited_at": None}


def record(threads, head=HEAD, claim=None, decisions=None):
    entries = {}
    for t in threads:
        key = f"E{t['comments'][0]['databaseId']}"
        escalation = next(c for c in reversed(t["comments"]) if c["body"].startswith("🙋 **Escalated:"))
        entries[key] = (copy.deepcopy(t), escalation, (decisions or {}).get(key, ""))
    nonce = "0123456789abcdef"
    context = json.dumps(["octo/repo", 14, head, "feature", entries], sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(context.encode()).hexdigest()
    code = hashlib.sha256((nonce + digest).encode()).hexdigest()[:12]
    issued = "2026-12-02T00:00:00Z"
    header = f"{nonce} {claim} {issued}" if claim else nonce
    lines = [f"<!-- sdd-review-decisions:v1 {header} -->", "### Review decisions",
             f"**{len(entries)} outstanding** · head `{head[:7]}`"]
    pr = "https://github.com/octo/repo/pull/14"
    if claim:
        lines.append(f"[Grouped response]({pr}#issuecomment-{claim}) awaiting verification.")
    else:
        lines.extend([f"Code `@{code}` · Comment once, naming each ID: `triage: apply {min(entries)} @{code}`",
                      "Use `resolve` for a verified fix, or `reject` with ` -- reason` after the code."])
    order = sorted(entries, key=lambda key: (bool(claim and key == "E10"), key))
    for key in order:
        t, escalation, decision = entries[key]
        link = f"{pr}#discussion_r{escalation['databaseId']}"
        state = "resolve requested · Next: triage" if claim and key == "E10" else "undecided · Next: maintainer"
        if decision == "resolution pending":
            state = (f"[{t['completed_action']} recorded]({pr}#discussion_r{t['completed_reply']}), "
                     "resolution pending · Next: maintainer")
        if decision == "handoff":
            _, source, branch, revision = t["handoff"]
            state = (f"[handoff]({link}) · [decision]({source}) blocked on "
                     f"`{branch}` at `{revision[:7]}` · Next: maintainer")
        lines.extend(["", f"**[{key}]({pr}#discussion_r{key[1:]})** · {state}",
                      "- Recommended: see linked escalation",
                      f"- Evidence: see linked escalation ([escalation]({link}))"])
        if decision == "handoff":
            lines.append("- After the fix lands, reply `triage: apply` in the original thread.")
    return {"comment": 900, "code": code, "issued": issued, "head": head, "claim": claim,
            "rendered": "\n".join(lines),
            "entries": [{"key": key, "thread": t["id"], "escalation": e["databaseId"], "decision": d, "state": t}
                        for key, (t, e, d) in entries.items()]}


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
    return acknowledged(ROOTS, grouped)


def acknowledged(roots, grouped=True):
    threads = [thread(root, verdict(root + 2)) for root in roots]
    ids = " ".join(f"E{root}" for root in roots)
    timeline, indexes = [], []
    if grouped:
        indexes = [record(threads)]
        timeline = [index(body=indexes[0]["rendered"]),
                    comment(901, f"triage: resolve {ids} @{indexes[0]['code']}", "2026-12-03T00:00:00Z")]
    else:
        for t in threads:
            t["comments"].append(person(t["comments"][0]["databaseId"] + 3, "triage: apply", "2026-12-03T00:00:00Z"))
    return history(threads, timeline, indexes,
                   commits=[{"sha": OLD, "pushed_at": "2026-11-30T00:00:00Z"},
                            {"sha": FIX, "pushed_at": "2026-12-01T10:00:00Z"},
                            {"sha": HEAD, "pushed_at": "2026-12-01T12:00:00Z", "parents": [FIX]}],
                   runs=[{"id": 7, "attempt": 1, "head_sha": HEAD, "ref": "refs/heads/feature",
                          "status": "completed", "conclusion": "success"}],
                   jobs=[{"run": 7, "attempt": 1, "conclusion": "success", "checkout": "head", "tested": HEAD}
                         for _ in range(2)])


def classified(document):
    return [(c.entry, c.state, c.reason) for c in report.classify(report.load(document))]


RUN = 40
TRIAGE_PATH = ".github/workflows/sdd-review-triage.lock.yml"


def footer(run=RUN, workflow="sdd-review-triage"):
    return (f"\n\n<!-- gh-aw-agentic-workflow: SDD review triage, workflow_id: {workflow}, "
            f"run: https://github.com/octo/repo/actions/runs/{run} -->")


def published(cid, root=10, source=901, run=RUN, at="2026-12-03T00:05:00Z", **changes):
    """The triage reply a publisher posts: the verified fix, then the attributed human decision."""
    reply = triage(cid, f"Applied in `{FIX}`.\nEvidence: passed at `{HEAD[:12]}`: "
                        f"[checks](https://github.com/octo/repo/actions/runs/7/attempts/1)\n\n"
                        f"Decision E{root}: resolve by `maintainer` "
                        f"([source](https://github.com/octo/repo/pull/14#issuecomment-{source}))", at, footer=footer(run))
    reply.update(changes)
    return reply


def receipt(kind, root=10, **changes):
    value = {"kind": kind, "source": 901, "root": root, "thread": f"PRRT_{root}", "revision": HEAD,
             "action": "resolve", "run": RUN, "attempt": 1, "outcome": "success", "readback": "confirmed"}
    value.update(changes)
    return value


def interrupted():
    """One acknowledged fix whose triage run posted the reply, then failed to resolve the thread."""
    document = acknowledged((10,))
    document["history"]["threads"][0]["comments"].append(published(15))
    document["history"]["runs"].append({"id": RUN, "attempt": 1, "head_sha": HEAD, "ref": "refs/heads/feature",
                                        "path": TRIAGE_PATH, "status": "completed", "conclusion": "failure"})
    document["history"]["publications"] = [receipt("reply", reply=15),
                                           receipt("resolution", outcome="failure", readback="absent")]
    return document


def effects(document):
    return [(f"E{e.thread.root}", e.kind, e.state, e.missing) for e in report.effects(report.load(document))]


INVALID_NODES = ("arbitrary", "PRRT_", "PRRT_<x>", "MDEyOlB1bGxSZXF1ZXN0UmV2aWV3VGhyZWFk")


def renamed(node, grouped=True):
    """acknowledged((10,)) with thread E10 recorded, and its index issued, under another node ID."""
    document = acknowledged((10,), grouped)
    history = document["history"]
    history["threads"][0]["id"] = node
    if grouped:
        history["indexes"] = [record(history["threads"])]
        history["timeline"] = [index(body=history["indexes"][0]["rendered"]),
                               comment(901, f"triage: resolve E10 @{history['indexes'][0]['code']}",
                                       "2026-12-03T00:00:00Z")]
    return document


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
        document["history"]["timeline"] = [{"event": "commented", "id": 1, "minimized": False, "last_edited_at": None}]
        before = copy.deepcopy(document)
        with Boundaries() as seen:
            loaded = report.load(document)
        self.assertEqual(seen.total, 0)
        self.assertEqual(document, before)
        self.assertEqual(loaded.pr, report.PullRequest("octo/repo", 14, "feature"))
        self.assertEqual(loaded.head, HEAD)
        self.assertTrue(loaded.complete)
        self.assertEqual(loaded.gaps, ())
        self.assertEqual(loaded.history["timeline"],
                         ({"event": "commented", "id": 1, "minimized": False, "last_edited_at": None},))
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

    def test_malformed_comment_metadata_cannot_supply_proof_or_readback(self):
        cases = (
            ("verdict", lambda h: h["threads"][0]["comments"][2], "lastEditedAt", 0),
            ("published reply", lambda h: h["threads"][0]["comments"][-1], "isMinimized", []),
            ("issued thread", lambda h: h["indexes"][0]["entries"][0]["state"]["comments"][2],
             "lastEditedAt", ""),
            ("grouped response", lambda h: h["timeline"][1], "minimized", 0),
            ("grouped response", lambda h: h["timeline"][1], "last_edited_at", False),
        )
        for location, target, field, value in cases:
            with self.subTest(location=location, field=field):
                document = interrupted()
                target(document["history"])[field] = value
                outs, errs = io.StringIO(), io.StringIO()
                self.assertEqual(report.main(io.BytesIO(json.dumps(document).encode()), outs, errs), 2)
                self.assertEqual(outs.getvalue(), "")
                self.assertEqual(errs.getvalue(), f"triage_report: {report.ENVELOPE}\n")

    def test_absent_comment_metadata_never_reads_as_visible_and_unedited(self):
        cases = (
            ("threads", "verdict", lambda: six(grouped=False), lambda h: h["threads"][0]["comments"][2]),
            ("threads", "published reply", interrupted, lambda h: h["threads"][0]["comments"][-1]),
            ("indexes", "issued thread", interrupted,
             lambda h: h["indexes"][0]["entries"][0]["state"]["comments"][2]),
        )
        self.assertEqual(classified(six(grouped=False))[0], ("E10", "proven_fix", "matching_proof"))
        for source, location, build, target in cases:
            for field in ("isMinimized", "lastEditedAt"):
                with self.subTest(location=location, field=field):
                    document = build()
                    del target(document["history"])[field]
                    result = report.render(report.load(document))
                    self.assertFalse(result["complete"])
                    self.assertNotIn("proven_fix", [i["state"] for i in result["items"]])
                    [gap] = [i for i in result["items"] if i["kind"] == "history"]
                    self.assertEqual((gap["source"], gap["coverage"], gap["reason"]),
                                     (source, "untrusted", "history_gap"))
                    self.assertEqual({(e["state"], tuple(e["missing"])) for e in result["effects"]},
                                     {("uncertain", ("history",))} if result["effects"] else set())

    def test_malformed_comment_collections_exit_2_and_unrecorded_ones_are_untrusted(self):
        """E5021107028, E5021107080: no thread, index entry or state is skipped as if it were recorded."""
        malformed = {
            "thread comments not a list": lambda h: h["threads"][0].update(comments={}),
            "thread comment not an object": lambda h: h["threads"][0]["comments"].append(SECRET),
            "index entries not a list": lambda h: h["indexes"][0].update(entries={}),
            "index entry not an object": lambda h: h["indexes"][0]["entries"].append(SECRET),
            "index state not an object": lambda h: h["indexes"][0]["entries"][0].update(state=SECRET),
            "index state comments not a list": lambda h: h["indexes"][0]["entries"][0]["state"].update(comments=SECRET),
            "index state comment not an object": lambda h: h["indexes"][0]["entries"][0]["state"]["comments"].append(1),
        }
        for name, change in malformed.items():
            with self.subTest(name):
                document = six()
                change(document["history"])
                outs, errs = io.StringIO(), io.StringIO()
                self.assertEqual(report.main(io.BytesIO(json.dumps(document).encode()), outs, errs), 2)
                self.assertEqual(outs.getvalue(), "")
                self.assertEqual(errs.getvalue(), f"triage_report: {report.ENVELOPE}\n")
        unrecorded = {
            "thread comments": ("threads", lambda h: h["threads"][0].pop("comments")),
            "index entries": ("indexes", lambda h: h["indexes"][0].pop("entries")),
            "index state": ("indexes", lambda h: h["indexes"][0]["entries"][0].pop("state")),
            "index state comments": ("indexes", lambda h: h["indexes"][0]["entries"][0]["state"].pop("comments")),
        }
        for name, (source, change) in unrecorded.items():
            with self.subTest(name):
                document = six()
                change(document["history"])
                loaded = report.load(document)
                result = report.render(loaded)
                self.assertEqual(loaded.coverage[source], "untrusted")
                self.assertFalse(result["complete"])
                self.assertIn((source, "untrusted"), [(i.get("source"), i.get("coverage")) for i in result["items"]
                                                      if i["kind"] == "history"])
                self.assertNotIn("proven_fix", [i["state"] for i in result["items"]])
                self.assertNotIn("confirmed", [e["state"] for e in result["effects"]])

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

    def test_ambiguous_inline_source_is_not_used_or_linked(self):
        for same_thread in (True, False):
            with self.subTest(same_thread=same_thread):
                document = acknowledged((10,), grouped=False)
                threads = document["history"]["threads"]
                comments = threads[0]["comments"]
                comments.insert(-1, person(20, "triage: reject -- older decision", "2026-12-02T00:00:00Z"))
                duplicate = person(13, "triage: reject -- conflicting decision", "2026-12-03T00:00:00Z")
                if same_thread:
                    comments.insert(-1, duplicate)
                else:
                    threads.append(thread(30, duplicate))
                items = report.render(report.load(document))["items"]
                self.assertEqual(len(items), 1 if same_thread else 2)
                for item in items:
                    self.assertEqual((item["state"], item["reason"]), ("reconfirmation_required", "invalid_selection"))
                    self.assertNotIn("instruction", item["links"])
                    self.assertNotIn("verdict", item["links"])

    def test_inline_decisions_before_first_triage_reply_need_no_escalation(self):
        document = acknowledged((10,), grouped=False)
        comments = document["history"]["threads"][0]["comments"]
        del comments[1:3]  # No escalation or trusted verdict before the human decision.
        apply = report.render(report.load(document))["items"][0]
        self.assertEqual((apply["state"], apply["reason"], apply["via"]), ("outstanding", "edit", "inline"))
        self.assertTrue(apply["links"]["instruction"].endswith("#discussion_r13"))
        self.assertNotIn("verdict", apply["links"])

        comments[-1]["body"] = "triage: reject -- already covered"
        self.assertEqual(classified(document), [("E10", "reasoned_dismissal", "explicit_reason")])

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

    def test_same_login_permission_records_must_agree(self):
        write = {"permission": "write", "blocked": False}
        read = {"permission": "read", "blocked": False}
        blocked = dict(write, blocked=True)
        unknown = ("reconfirmation_required", "unauthorized")
        cases = {
            "read conflicts with write": (write, read, unknown),
            "block status conflicts": (write, blocked, unknown),
            "records conflict even when both deny": (read, blocked, unknown),
            "missing block status": (write, {"permission": "write"}, unknown),
            "malformed block status": (read, dict(read, blocked=0), unknown),
            "unknown role": (read, dict(read, permission="unknown"), unknown),
            "malformed role": (write, dict(write, permission=[]), unknown),
            "matching write": (write, write, ("proven_fix", "matching_proof")),
            "matching read": (read, read, ("reasoned_dismissal", "explicit_reason")),
            "matching blocked": (blocked, blocked, ("reasoned_dismissal", "explicit_reason")),
        }
        for name, (first, second, expected) in cases.items():
            for records in ((first, second), (second, first)):
                with self.subTest(name=name, records=records):
                    document = acknowledged([10], grouped=False)
                    comments = document["history"]["threads"][0]["comments"]
                    comments.insert(-1, person(20, "triage: reject -- duplicate", "2026-12-02T00:00:00Z"))
                    comments[-1]["author"]["login"] = "Other"
                    document["history"]["permissions"][1:] = [
                        dict(record, login=login) for record, login in zip(records, ("other", "OTHER"))
                    ]
                    self.assertEqual(classified(document), [("E10", *expected)])

    def test_retained_permissions_and_missing_timestamps_cannot_revive_a_dismissal(self):
        older = person(20, "triage: reject -- duplicate finding", "2026-12-02T00:00:00Z")
        newer = person(21, "triage: apply", "2026-12-03T00:00:00Z", login="reader")
        for source in ("permissions", "threads", "commits"):
            with self.subTest(source=source):
                document = history([thread(10, older, newer)])
                document["coverage"][source] = "untrusted"
                self.assertEqual(classified(document), [("E10", "incomplete", "history_gap")])
        for value in (None, "not a timestamp"):
            with self.subTest(value=value):
                document = history([thread(10, older, dict(newer, createdAt=value,
                                                            author={"__typename": "User", "login": "other"}))])
                self.assertEqual(classified(document), [("E10", "incomplete", "history_gap")])

    def test_unreadable_newer_inline_text_blocks_only_potential_decisions(self):
        older = person(20, "triage: reject -- duplicate finding", "2026-12-02T00:00:00Z")
        newer = person(21, None, "2026-12-03T00:00:00Z", login="other")
        self.assertEqual(classified(history([thread(10, older, newer)])), [("E10", "incomplete", "history_gap")])
        denied = dict(newer, author={"__typename": "User", "login": "reader"})
        for reply in (denied, dict(newer, body=""), dict(newer, body="Thanks")):
            with self.subTest(reply=reply):
                self.assertEqual(classified(history([thread(10, older, reply)])),
                                 [("E10", "reasoned_dismissal", "explicit_reason")])

    def test_explanations_and_earlier_rounds_are_not_decisions(self):
        before = person(20, "triage: apply", "2026-12-01T00:30:00Z")
        question = person(21, "triage: explain why", "2026-12-03T00:00:00Z")
        self.assertEqual(selected(history([thread(10, before)])), [])
        self.assertEqual(selected(history([thread(10, person(19, "triage: apply", "2026-12-02T00:00:00Z"),
                                                   question)])), [])

    def test_decision_between_lock_and_escalation_is_eligible(self):
        decision = person(20, "triage: reject -- already covered", "2026-12-01T00:45:00Z")
        t = thread(10, decision)
        t["comments"][1:] = [decision, t["comments"][1]]
        lock = {"event": "labeled", "label": {"name": "sdd:review-triage"}, "created_at": "2026-12-01T00:30:00Z"}
        document = history([t], [lock], commits=[{"sha": HEAD, "pushed_at": "2026-11-30T00:00:00Z"}])
        self.assertEqual(classified(document), [("E10", "reasoned_dismissal", "explicit_reason")])
        document["history"]["timeline"].clear()
        self.assertEqual(classified(document), [])
        document["coverage"]["timeline"] = "missing_page"
        self.assertEqual(classified(document), [("E10", "incomplete", "history_gap")])

    def test_decision_after_escalation_requires_reliable_lock_history(self):
        for case in ("incomplete timeline", "invalid lock time"):
            with self.subTest(case=case):
                document = acknowledged((10,), grouped=False)
                if case == "incomplete timeline":
                    document["coverage"]["timeline"] = "missing_page"
                else:
                    document["history"]["timeline"].append({
                        "event": "labeled", "label": {"name": "sdd:review-triage"}, "created_at": "invalid",
                    })
                self.assertEqual(classified(document), [("E10", "incomplete", "history_gap")])
                # E5037395732: the verdict is a triage reply too, so it also needs reliable lock history.
                del document["history"]["threads"][0]["comments"][1]
                self.assertEqual(classified(document), [("E10", "incomplete", "history_gap")])
                del document["history"]["threads"][0]["comments"][1]  # No triage reply means no lock is needed.
                self.assertEqual(classified(document), [("E10", "outstanding", "edit")])

    def test_malformed_escalation_cannot_establish_an_inline_window(self):
        t = thread(10, person(20, "triage: reject -- duplicate", "2026-12-03T00:00:00Z"))
        t["comments"].append(triage(22, "🙋 **Escalated:** newer boundary", "2026-12-03T99:00:00Z"))
        self.assertEqual(classified(history([t])), [("E10", "incomplete", "history_gap")])

    def test_changed_escalation_cannot_establish_an_inline_window(self):
        for change in ({"lastEditedAt": "2026-12-03T02:00:00Z"}, {"isMinimized": True}):
            for created in ("2026-12-02T00:00:00Z", "2026-12-03T01:00:00Z"):
                with self.subTest(change=change, created=created):
                    decision = person(20, "triage: reject -- duplicate", "2026-12-03T00:00:00Z")
                    boundary = triage(22, "🙋 **Escalated:** changed boundary", created)
                    boundary.update(change)
                    t = thread(10, *sorted((decision, boundary), key=lambda c: c["createdAt"]))
                    self.assertEqual(classified(history([t])), [("E10", "incomplete", "history_gap")])

    def test_escalation_with_unreadable_author_does_not_revive_earlier_apply(self):
        document = acknowledged((10,), grouped=False)
        comments = document["history"]["threads"][0]["comments"]
        del comments[1]  # The first decision and its proof are valid without an escalation.
        self.assertEqual(classified(document), [("E10", "proven_fix", "matching_proof")])
        later = triage(19, "🙋 **Escalated:** newer boundary", "2026-12-03T01:00:00Z")
        for author in (None, {}, [], {"login": "github-actions"}, {"__typename": "Bot", "login": []}):
            with self.subTest(author=author):
                comments[3:] = [dict(later, author=author)]
                self.assertEqual(classified(document), [("E10", "incomplete", "history_gap")])
                self.assertEqual(report.effects(report.load(document)), [])
        comments[3:] = [dict(later, author={"__typename": "Bot", "login": "another-bot"})]
        self.assertEqual(classified(document), [("E10", "proven_fix", "matching_proof")])

    def test_unreadable_comment_by_a_possible_triage_author_does_not_revive_older_intent(self):
        """E5037338197: a newer comment that may be triage's escalation, but can't be read, is an unknown boundary."""
        document = acknowledged((10,), grouped=False)
        comments = document["history"]["threads"][0]["comments"]
        self.assertEqual(classified(document), [("E10", "proven_fix", "matching_proof")])
        later = triage(19, "", "2026-12-03T01:00:00Z")
        authors = (BOT, {"__typename": "Bot", "login": "github-actions[bot]"}, {}, {"__typename": "Bot", "login": ""})
        for author in authors:
            for body in (None, [], 7):
                with self.subTest(author=author, body=body):
                    comments[4:] = [dict(later, author=author, body=body)]
                    self.assertEqual(classified(document), [("E10", "incomplete", "history_gap")])
                    self.assertEqual(report.effects(report.load(document)), [])
        # Controls: an unreadable comment that is definitely not triage's leaves the older decision current.
        for author in ({"__typename": "Bot", "login": "another-bot"}, {"__typename": "User", "login": "reader"}):
            with self.subTest(control=author):
                comments[4:] = [dict(later, author=author, body=None)]
                self.assertEqual(classified(document), [("E10", "proven_fix", "matching_proof")])

    def test_later_regular_triage_reply_bounds_current_inline_intent(self):
        """E5037395732: the round that wrote the last triage reply, not only the last escalation, bounds intent."""
        lock = {"event": "labeled", "label": {"name": "sdd:review-triage"}, "created_at": "2026-12-02T12:00:00Z"}
        reply = triage(30, "Not applied: covered by an earlier change", "2026-12-02T13:00:00Z")
        dismissal = [("E10", "reasoned_dismissal", "explicit_reason")]

        def document(at, events=(lock,), later=reply):
            decision = person(20, "triage: reject -- already covered", at)
            replies = sorted([decision, *([later] if later else [])], key=lambda c: c["createdAt"])
            return history([thread(10, *replies)], list(events))

        before, between, after = "2026-12-02T11:00:00Z", "2026-12-02T12:30:00Z", "2026-12-02T14:00:00Z"
        self.assertEqual(classified(document(before)), [])  # That round already read it.
        self.assertEqual(classified(document(between)), dismissal)
        self.assertEqual(classified(document(after)), dismissal)
        self.assertEqual(classified(document(between, events=())), [])  # No lock: the reply time is the cutoff.
        self.assertEqual(classified(document(after, events=())), dismissal)
        self.assertEqual(classified(document(before, later=None)), dismissal)  # Control: the escalation alone.
        self.assertEqual(classified(document(before, later=dict(reply, author={"__typename": "Bot",
                                                                                "login": "another-bot"}))),
                         dismissal)  # Control: not triage's reply.
        # Missing evidence: unreliable lock history or a changed or unreadable reply blocks either side.
        for at in (before, after):
            cases = {
                "incomplete timeline": (lambda d: d["coverage"].update(timeline="missing_page"), reply),
                "invalid lock time": (lambda d: d["history"]["timeline"].append(dict(lock, created_at="invalid")),
                                      reply),
                "edited reply": (None, dict(reply, lastEditedAt="2026-12-02T15:00:00Z")),
                "minimized reply": (None, dict(reply, isMinimized=True)),
                "unreadable author": (None, dict(reply, author={"__typename": "Bot", "login": ""})),
                "invalid reply time": (None, dict(reply, createdAt="2026-12-02T99:00:00Z")),
            }
            for name, (change, later) in cases.items():
                with self.subTest(at=at, case=name):
                    found = document(at, later=later)
                    if change:
                        change(found)
                    self.assertEqual(classified(found), [("E10", "incomplete", "history_gap")])

    def test_triage_reply_boundary_keeps_the_historical_effect_source(self):
        """E5037395732: a published reply ends current intent but still finds its original instruction."""
        source = person(13, "triage: reject -- already covered", "2026-12-03T00:00:00Z")
        posted = triage(15, "Not applied: already covered\n"
                        "Decision E10: [decision](https://github.com/octo/repo/pull/14#discussion_r13)",
                        "2026-12-03T00:05:00Z", footer=footer())
        document = history([thread(10, source, posted)],
                           runs=[{"id": RUN, "attempt": 1, "head_sha": HEAD, "ref": "refs/heads/feature",
                                  "path": TRIAGE_PATH}],
                           publications=[receipt("reply", source=13, action="reject", reason="already covered",
                                                 reply=15)])
        result = report.render(report.load(document))
        self.assertEqual(result["items"], [])
        reply = next(e for e in result["effects"] if e["kind"] == "reply")
        self.assertEqual((reply["state"], reply["current"]), ("confirmed", True))
        self.assertNotIn("item", reply)
        self.assertTrue(reply["links"]["instruction"].endswith("#discussion_r13"))
        self.assertTrue(reply["links"]["reply"].endswith("#discussion_r15"))
        # A decision after that round is current again; the earlier effect keeps its own source.
        document["history"]["threads"][0]["comments"].append(
            person(17, "triage: reject -- another reason", "2026-12-04T00:00:00Z"))
        result = report.render(report.load(document))
        self.assertEqual([(i["state"], i["links"]["instruction"][-15:]) for i in result["items"]],
                         [("reasoned_dismissal", "#discussion_r17")])
        self.assertIn(("confirmed", "#discussion_r13"), [(e["state"], e["links"]["instruction"][-15:])
                                                          for e in result["effects"] if e["kind"] == "reply"])

    def test_instruction_revision_comes_from_head_history(self):
        t = thread(10, person(20, "triage: apply", "2026-12-01T06:00:00Z"))
        t["comments"][1]["createdAt"] = "2026-12-01T05:00:00Z"
        [result] = selected(history([t]))
        self.assertEqual((result.state, result.reason, result.instruction.revision),
                         ("reconfirmation_required", "stale", OLD))
        document = history([t], commits=[])
        [result] = selected(document)
        self.assertEqual((result.state, result.reason), ("incomplete", "history_gap"))

    def test_instruction_revision_uses_latest_push_regardless_of_order(self):
        for grouped in (False, True):
            with self.subTest(grouped=grouped):
                document = six(grouped)
                expected = [(f"E{root}", "proven_fix", "matching_proof") for root in ROOTS]
                self.assertEqual(classified(document), expected)
                commits = document["history"]["commits"]
                commits.reverse()
                self.assertEqual(classified(document), expected)
                commits.append({"sha": OLD, "pushed_at": "2026-12-01T12:00:00Z"})
                self.assertTrue(all(state == "incomplete" for _, state, _ in classified(document)))


class GroupSelectionTest(unittest.TestCase):
    def group(self, body, *extra, threads=None, **changes):
        threads = threads or [thread(10), thread(30), thread(50)]
        issued = record(threads, **changes)
        bot = index(body=issued["rendered"])
        if issued["claim"]:
            bot["updated_at"] = "2026-12-03T00:05:00Z"
        timeline = [bot, comment(901, body.replace(CODE, issued["code"]), "2026-12-03T00:00:00Z")]
        for event in extra:
            if isinstance(event["body"], str) and CODE in event["body"]:
                event = dict(event, body=event["body"].replace(CODE, issued["code"]))
            timeline.append(event)
        return history(threads, timeline, [issued])

    def results(self, document):
        return [(r.entry, r.state, r.reason) for r in selected(document)]

    def test_valid_group_names_each_target(self):
        document = self.group(f"triage: resolve E10 E30 @{CODE}")
        original = copy.deepcopy(document)
        results = selected(document)
        self.assertEqual([(r.entry, r.state, r.instruction.targets, r.instruction.grouped) for r in results],
                         [("E10", "", ("E10", "E30"), True), ("E30", "", ("E10", "E30"), True)])
        self.assertEqual(document, original)  # No claim, code or index mutation.

    def test_grouped_response_requires_a_positive_integer_comment_id(self):
        for source in (True, 901.0, "901", 0, -1, None):
            with self.subTest(source=source):
                document = acknowledged((10,))
                document["history"]["timeline"][1]["id"] = source
                result = report.render(report.load(document))
                [item] = result["items"]
                self.assertEqual((item["state"], item["reason"]), ("reconfirmation_required", "invalid_selection"))
                self.assertNotIn("instruction", item["links"])
                self.assertEqual(result["effects"], [])

    def test_index_identities_must_be_positive_integers(self):
        """E5032780861: a JSON boolean or other non-integer never binds as the index or escalation ID."""
        def issued(escalation):
            document = acknowledged((10,))
            recorded = document["history"]
            recorded["threads"][0]["comments"][1]["databaseId"] = escalation
            recorded["indexes"] = [record(recorded["threads"])]
            recorded["indexes"][0]["comment"] = 1
            recorded["timeline"] = [index(cid=1, body=recorded["indexes"][0]["rendered"]),
                                    comment(901, f"triage: resolve E10 @{recorded['indexes'][0]['code']}",
                                            "2026-12-03T00:00:00Z")]
            return document
        proven = [("E10", "proven_fix", "matching_proof")]
        self.assertEqual(classified(issued(11)), proven)
        self.assertEqual(classified(issued(1)), proven)
        cases = [("index", value) for value in (True, 1.0, "1", None)] + \
                [("comment", value) for value in (True, 1.0, "1")] + \
                [("escalation", value) for value in (True, 1.0, "1")]
        for field, value in cases:
            with self.subTest(field=field, value=value):
                document = issued(1)
                recorded = document["history"]
                if field == "index":
                    recorded["timeline"][0]["id"] = value
                elif field == "comment":
                    recorded["indexes"][0]["comment"] = value
                else:
                    recorded["indexes"][0]["entries"][0]["escalation"] = value
                self.assertEqual(classified(document), [("E10", "reconfirmation_required", "unclear_claim")])

    def test_unclaimed_index_requires_one_original_response_across_all_comments(self):
        for action in ("resolve", "reject"):
            with self.subTest(action=action):
                document = acknowledged((10, 30))
                timeline = document["history"]["timeline"]
                if action == "reject":
                    timeline[1]["body"] = timeline[1]["body"].replace("resolve", "reject") + " -- duplicate"
                timeline.append(dict(timeline[1], body="A non-command record for the same comment"))
                result = report.render(report.load(document))
                self.assertEqual([(i["entry"], i["state"], i["reason"]) for i in result["items"]],
                                 [(entry, "reconfirmation_required", "invalid_selection") for entry in ("E10", "E30")])
                self.assertTrue(all("instruction" not in i["links"] for i in result["items"]))
                self.assertEqual(result["effects"], [])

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

    def test_claimed_index_must_render_the_recorded_targets_actions_and_context(self):
        threads = [thread(10, verdict(12)), thread(30)]
        for before, after in (("**[E10]", "**[E99]"), ("resolve requested", "apply requested"),
                              ("**[E30]", "**[E31]")):
            with self.subTest(field=before):
                document = self.group(f"triage: resolve E10 @{CODE}", claim=901, threads=threads)
                issued = document["history"]["indexes"][0]
                issued["rendered"] = issued["rendered"].replace(before, after)
                document["history"]["timeline"][0]["body"] = issued["rendered"]
                with Boundaries() as seen:
                    result = self.results(document)
                self.assertEqual(seen.total, 0)
                self.assertEqual(result, [("E10", "reconfirmation_required", "unclear_claim")])

    def test_group_requires_matching_original_index_and_issued_state(self):
        cases = {
            "rendering": lambda r, bot: bot.update(body=bot["body"] + "\n"),
            "code": lambda r, bot: r.update(code="f" * 12),
            "issuance": lambda r, bot: r.update(issued="2026-12-02T01:00:00Z"),
            "claim": lambda r, bot: r.update(claim=901),
            "missing issued state": lambda r, bot: r["entries"][-1].pop("state"),
            "changed issued state": lambda r, bot: r["entries"][-1]["state"].update(isResolved=True),
        }
        for name, change in cases.items():
            with self.subTest(name=name):
                document = self.group(f"triage: resolve E10 @{CODE}")
                change(document["history"]["indexes"][0], document["history"]["timeline"][0])
                self.assertEqual(self.results(document), [("E10", "reconfirmation_required", "unclear_claim")])

    def test_changed_unselected_thread_invalidates_group(self):
        for change in (lambda t: t["comments"][0].update(body="edited finding"), lambda t: t.update(isResolved=True)):
            with self.subTest(change=change):
                document = self.group(f"triage: resolve E10 @{CODE}")
                change(document["history"]["threads"][-1])
                self.assertEqual(self.results(document), [("E10", "reconfirmation_required", "stale")])

    def test_completed_rejection_is_not_a_member_of_the_live_index(self):
        document = six()
        done = thread(130, person(132, "triage: reject -- duplicate", "2026-12-01T14:00:00Z"),
                      triage(133, "Not applied: duplicate", "2026-12-01T15:00:00Z"), resolved=True)
        document["history"]["threads"].append(done)
        self.assertEqual([entry for entry, state, _ in classified(document) if state == "proven_fix"],
                         [f"E{root}" for root in ROOTS])
        done["comments"].append(person(134, "triage: apply", "2026-12-02T00:05:00Z"))
        self.assertFalse(any(state == "proven_fix" for _, state, _ in classified(document)))

    def test_grouped_reply_pending_resolution_still_counts_in_the_index(self):
        date = "2026-12-01T14:00:00Z"
        completed = thread(30, published(32, root=30, source=899, at="2026-12-01T15:00:00Z"))
        issued = dict(completed, grouped_completed=date, completed_action="resolve", completed_reply=32)
        previous = comment(899, "triage: resolve E30 @abcdef123456", date)
        document = self.group(f"triage: resolve E10 @{CODE}", previous, threads=[thread(10), issued],
                              decisions={"E30": "resolution pending"})
        document["history"]["threads"][-1] = completed
        self.assertEqual(self.results(document), [("E10", "", "")])
        completed["isResolved"] = True
        self.assertEqual(self.results(document)[0], ("E10", "reconfirmation_required", "stale"))

    def test_handoff_still_counts_as_an_unselectable_member(self):
        url = "https://github.com/octo/repo/pull/14#discussion_r32"
        handoff = thread(30, person(32, "triage: apply", "2026-12-01T14:00:00Z", login="other", url=url),
                         triage(33, f"🙋 **Escalated:** blocked\nHandoff E30: [decision]({url}) on `feature` at `{HEAD}`",
                                "2026-12-01T15:00:00Z"))
        issued = dict(handoff, handoff=["E30", url, "feature", HEAD])
        document = self.group(f"triage: resolve E10 @{CODE}", threads=[thread(10), issued],
                              decisions={"E30": "handoff"})
        document["history"]["threads"][-1] = handoff
        self.assertEqual(self.results(document), [("E10", "", "")])
        del document["history"]["permissions"][1]
        self.assertEqual(self.results(document)[-1], ("E10", "incomplete", "history_gap"))

    def test_only_confirmed_denial_ignores_a_reused_code(self):
        for login, expected in (("unknown", ("reconfirmation_required", "invalid_selection")), ("reader", ("", ""))):
            with self.subTest(login=login):
                competitor = comment(899, f"triage: resolve E10 @{CODE}", "2026-12-02T12:00:00Z", login=login)
                document = self.group(f"triage: resolve E10 @{CODE}", competitor)
                self.assertEqual(self.results(document), [("E10", *expected)])

    def test_competing_group_decision_with_unknown_time_blocks_older_selection(self):
        rival = comment(902, f"triage: resolve E10 @{CODE}", None, login="other")
        document = self.group(f"triage: resolve E10 @{CODE}", rival)
        self.assertEqual(self.results(document), [("E10", "incomplete", "history_gap")])

    def test_newer_top_level_response_cannot_revive_an_older_group(self):
        for body in ("triage: reject -- do not apply this batch", "triage: explain why"):
            with self.subTest(body=body):
                rival = comment(902, body, "2026-12-03T01:00:00Z", login="other")
                document = self.group(f"triage: resolve E10 E30 @{CODE}", rival)
                self.assertEqual(self.results(document), [
                    (entry, "reconfirmation_required", "invalid_selection") for entry in ("E10", "E30")])
                rival["user"]["login"] = "reader"
                self.assertEqual(self.results(document), [("E10", "", ""), ("E30", "", "")])

    def test_unreadable_newer_top_level_text_blocks_the_group(self):
        newer = comment(902, None, "2026-12-03T01:00:00Z", login="other")
        command = f"triage: reject E10 E30 @{CODE} -- duplicate findings"
        self.assertEqual(classified(self.group(command, newer)),
                         [(entry, "incomplete", "history_gap") for entry in ("E10", "E30")])
        denied = dict(newer, user={"type": "User", "login": "reader"})
        older = dict(newer, created_at="2026-12-02T23:00:00Z")
        for reply in (denied, older, dict(newer, body=""), dict(newer, body="Thanks")):
            with self.subTest(reply=reply):
                self.assertEqual(classified(self.group(command, reply)),
                                 [(entry, "reasoned_dismissal", "explicit_reason") for entry in ("E10", "E30")])

    def test_reconfirmation_links_a_single_public_response_without_credit(self):
        command = f"triage: resolve E10 @{CODE}"
        for reason, document, link in (
            ("invalid_selection", self.group("triage: resolve E10 @ffffffffffff"), True),
            ("unclear_claim", self.group(command, claim=777), True),
            ("unclear_claim", self.group(command, comment(902, command, "2026-12-03T01:00:00Z"), claim=777), False),
        ):
            with self.subTest(reason=reason, link=link):
                out, err = io.StringIO(), io.StringIO()
                self.assertEqual(report.main(io.BytesIO(json.dumps(document).encode()), out, err), 0)
                result = json.loads(out.getvalue())
                self.assertEqual(result["effects"], [])
                [row] = result["items"]
                self.assertEqual((row["state"], row["reason"], row["revision"]),
                                 ("reconfirmation_required", reason, HEAD if reason == "invalid_selection" else None))
                source = "https://github.com/octo/repo/pull/14#issuecomment-901"
                self.assertEqual(row["links"].get("instruction"), source if link else None)

    def test_wrong_code_response_shows_its_known_revision_for_its_named_targets_only(self):
        """E5038046690: display only, so no proof, effects or credit; an unparseable response or an ambiguous
        head shows nothing."""
        threads = [thread(10), thread(30)]
        wrong = "triage: resolve E10 @ffffffffffff"
        ambiguous = self.group(wrong, threads=threads)
        ambiguous["history"]["commits"].append({"sha": "e" * 40, "pushed_at": "2026-12-03T00:00:00Z"})
        for name, document, shown in (
            ("one target", self.group(wrong, threads=threads), {"E10": HEAD}),
            ("two targets", self.group("triage: resolve E10 E30 @ffffffffffff", threads=threads),
             {"E10": HEAD, "E30": HEAD}),
            ("unparseable", self.group("triage: resolve E10 @fff", threads=threads), {"E10": None}),
            ("ambiguous head", ambiguous, {"E10": None}),
        ):
            with self.subTest(name):
                loaded = report.load(document)
                expected = [(entry, None, "reconfirmation_required", "invalid_selection", revision)
                            for entry, revision in shown.items()]
                self.assertEqual([(s.entry, s.instruction, s.state, s.reason, s.display_revision)
                                  for s in report.select(loaded)], expected)
                self.assertEqual([(c.entry, None, c.state, c.reason, c.revision) for c in report.classify(loaded)],
                                 expected)
                self.assertEqual(report.effects(loaded), [])


class ProofTest(unittest.TestCase):
    def test_instruction_and_head_update_in_same_second_do_not_prove_a_fix(self):
        for grouped in (False, True):
            with self.subTest(grouped=grouped):
                document = acknowledged((10,), grouped=grouped)
                document["history"]["commits"][-1]["pushed_at"] = "2026-12-03T00:00:00Z"
                self.assertEqual(classified(document), [("E10", "incomplete", "history_gap")])
                result = report.render(report.load(document))
                self.assertEqual(result["head"], HEAD)
                self.assertIsNone(result["items"][0]["revision"])

    def test_proof_needs_the_whole_canonical_applied_and_checks_lines(self):
        """E5032780914, E5032780969: extra text around the SHA or checks URL proves nothing."""
        applied = f"Applied in `{FIX}`."
        checks = f"Evidence: passed at `{HEAD[:12]}`: [checks](https://github.com/octo/repo/actions/runs/7/attempts/1)"
        malformed = {
            "applied prefix": (applied, f"Applied in unrelated `{FIX}`."),
            "applied suffix": (applied, f"Applied in `{FIX}`. and more"),
            "applied unquoted": (applied, f"Applied in {FIX}."),
            "applied no period": (applied, f"Applied in `{FIX}`"),
            "applied short sha": (applied, f"Applied in `{FIX[:12]}`."),
            "evidence forged text": (checks, checks.replace("[checks](", "forged text (")),
            "evidence other label": (checks, checks.replace("[checks]", "[logs]")),
            "evidence suffix": (checks, checks + " and more"),
            "evidence prefix": (checks, checks.replace(": [checks]", ": see [checks]")),
            "evidence other host": (checks, checks.replace("https://github.com/", "https://example.com/")),
            "evidence other repo": (checks, checks.replace("octo/repo", "octo/fork")),
            "evidence second line": (checks, f"{checks}\nEvidence: passed at `{HEAD[:12]}`: other"),
        }
        for grouped in (False, True):
            with self.subTest(grouped=grouped, case="canonical"):
                self.assertEqual(classified(acknowledged((10,), grouped=grouped)),
                                 [("E10", "proven_fix", "matching_proof")])
            for name, (before, after) in malformed.items():
                with self.subTest(grouped=grouped, case=name):
                    document = acknowledged((10,), grouped=grouped)
                    recorded = document["history"]
                    found = recorded["threads"][0]["comments"][2]
                    found["body"] = found["body"].replace(before, after)
                    if grouped:  # Issue the index over the recorded thread, so only the proof differs.
                        recorded["indexes"] = [record(recorded["threads"])]
                        recorded["timeline"] = [index(body=recorded["indexes"][0]["rendered"]),
                                                comment(901, f"triage: resolve E10 @{recorded['indexes'][0]['code']}",
                                                        "2026-12-03T00:00:00Z")]
                    reason = "missing_proof" if grouped else "edit"  # A resolve, or an apply that needs the edit.
                    self.assertEqual(classified(document), [("E10", "outstanding", reason)])
                    self.assertNotIn("verdict", report.render(report.load(document))["items"][0]["links"])

    def test_proof_needs_exactly_one_unambiguous_applied_line(self):
        """E5032965555: a second Applied in line, even after a valid first one, makes the proof ambiguous."""
        applied = f"Applied in `{FIX}`."
        checks = f"Evidence: passed at `{HEAD[:12]}`: [checks](https://github.com/octo/repo/actions/runs/7/attempts/1)"
        extra = {
            "conflicting line": f"Applied in `{OLD}`.",
            "repeated line": applied,
            "indented conflicting line": f"  Applied in `{OLD}`.",
            "lowercase conflicting line": f"applied in `{OLD}`.",
            "malformed second line": "Applied in unrelated work.",
            "indented second evidence line": f"  Evidence: passed at `{HEAD[:12]}`: other",
        }
        controls = {"none": "", "prose line": "No further changes.", "mid-line mention": "See the Applied in line."}

        def found(grouped, where, line):
            document = acknowledged((10,), grouped=grouped)
            recorded = document["history"]
            verdict_comment = recorded["threads"][0]["comments"][2]
            if line:
                anchor = applied if where == "after the first line" else checks
                verdict_comment["body"] = verdict_comment["body"].replace(anchor, f"{anchor}\n{line}")
            if grouped:  # Issue the index over the recorded thread, so only the proof differs.
                recorded["indexes"] = [record(recorded["threads"])]
                recorded["timeline"] = [index(body=recorded["indexes"][0]["rendered"]),
                                        comment(901, f"triage: resolve E10 @{recorded['indexes'][0]['code']}",
                                                "2026-12-03T00:00:00Z")]
            return classified(document), report.render(report.load(document))["items"][0]["links"]

        for grouped in (False, True):
            for where in ("after the first line", "at the end"):
                for name, line in controls.items():
                    with self.subTest(grouped=grouped, where=where, control=name):
                        classes, links = found(grouped, where, line)
                        self.assertEqual(classes, [("E10", "proven_fix", "matching_proof")])
                        self.assertIn("verdict", links)
                for name, line in extra.items():
                    with self.subTest(grouped=grouped, where=where, case=name):
                        classes, links = found(grouped, where, line)
                        self.assertEqual(classes, [("E10", "outstanding", "missing_proof" if grouped else "edit")])
                        self.assertNotIn("verdict", links)

    def test_malformed_later_verdict_blocks_older_proof(self):
        document = acknowledged((10,), grouped=False)
        document["history"]["threads"][0]["comments"].insert(3, verdict(15, at="2026-12-01T99:00:00Z"))
        # Its invalid time is also an unknown triage-reply boundary (E5037395732).
        self.assertEqual(classified(document), [("E10", "incomplete", "history_gap")])

    def test_newer_verdict_with_unreadable_author_blocks_older_proof(self):
        """E5021107158: an unknown triage author is a boundary; a reply that is definitely not triage's is not.
        Since E5037395732 such a reply is also an unknown triage-reply boundary for the inline decision."""
        cases = {"no author": ({}, "incomplete"), "blank login": ({"__typename": "Bot", "login": ""}, "incomplete"),
                 "edited triage reply": (None, "incomplete"), "wrong bot": ({"__typename": "Bot", "login": "evil[bot]"}, "proven_fix"),
                 "person": ({"__typename": "User", "login": "maintainer"}, "proven_fix")}
        for name, (author, state) in cases.items():
            with self.subTest(name):
                document = acknowledged((10,), grouped=False)
                later = verdict(16, at="2026-12-01T14:00:00Z", commit=OLD)
                if author is None:
                    later["lastEditedAt"] = "2026-12-01T15:00:00Z"
                else:
                    later["author"] = author
                document["history"]["threads"][0]["comments"].insert(3, later)
                [(entry, found, _)] = classified(document)
                self.assertEqual((entry, found), ("E10", state))
                links = report.render(report.load(document))["items"][0]["links"]
                self.assertEqual("verdict" in links, state == "proven_fix")

    def test_conflicting_inline_thread_nodes_cannot_share_proof_or_effects(self):
        for reverse in (False, True):
            with self.subTest(reverse=reverse):
                document = acknowledged((10, 30), grouped=False)
                history = document["history"]
                with_verdict = history["threads"][0]
                decision = with_verdict["comments"].pop()
                without_verdict = dict(thread(10, decision), id="PRRT_other")
                reply = published(15, source=13)
                reply["body"] = reply["body"].replace("resolve by", "apply by").replace("#issuecomment-13", "#discussion_r13")
                with_verdict["comments"].append(reply)
                history["threads"][:1] = [with_verdict, without_verdict][::(-1 if reverse else 1)]
                history["runs"].append(dict(history["runs"][0], id=RUN, path=TRIAGE_PATH))
                history["publications"] = [receipt("reply", source=13, action="apply", reply=15)]
                result = report.render(report.load(document))
                self.assertEqual([i["entry"] for i in result["items"] if i["state"] == "proven_fix"], ["E30"])
                # The ambiguous target keeps its row and ordinal but never prints the unverified ID.
                self.assertNotIn("E10", json.dumps(result))
                self.assertNotIn(10, [e.get("thread") for e in result["effects"]])
                self.assertEqual([i["ordinal"] for i in result["items"]], list(range(1, len(result["items"]) + 1)))
                [item] = [i for i in result["items"] if i["kind"] == "thread" and "entry" not in i]
                self.assertEqual((item["state"], item["reason"], item["links"]),
                                 ("reconfirmation_required", "invalid_selection", {}))
                self.assertEqual([(e["state"], e["links"]) for e in result["effects"] if "thread" not in e],
                                 [("uncertain", {}), ("uncertain", {})])

    def test_invalid_thread_node_never_proves_or_links(self):
        """E5021781466: a recorded node outside the review-thread ID format is no verified thread identity."""
        self.assertEqual(classified(renamed("PRRT_x-1", False)), [("E10", "proven_fix", "matching_proof")])
        self.assertEqual(classified(renamed("PRRT_x-1")), [("E10", "proven_fix", "matching_proof")])
        for node in INVALID_NODES:
            for grouped in (False, True):
                with self.subTest(node=node, grouped=grouped):
                    document = renamed(node, grouped)
                    expected = ("incomplete", "history_gap") if grouped else ("reconfirmation_required",
                                                                               "invalid_selection")
                    self.assertEqual(classified(document), [("E10", *expected)])
                    result = report.render(report.load(document))
                    self.assertEqual([i["links"].keys() & {"thread", "verdict", "commit", "checks"}
                                      for i in result["items"]], [set()])
                    self.assertNotIn(node, json.dumps(result))

    def test_conflicting_copies_of_one_verdict_earn_no_proof_or_link(self):
        for where in ("earlier in thread", "later in thread", "other thread"):
            with self.subTest(where=where):
                document = acknowledged((10, 30), grouped=False)
                threads = document["history"]["threads"]
                copied = copy.deepcopy(threads[0]["comments"][2])
                copied["body"] = copied["body"].replace(FIX, OLD)
                {"earlier in thread": lambda: threads[0]["comments"].insert(2, copied),
                 "later in thread": lambda: threads[0]["comments"].insert(3, copied),
                 "other thread": lambda: threads[1]["comments"].insert(2, copied)}[where]()
                self.assertEqual(classified(document), [("E10", "outstanding", "edit"),
                                                        ("E30", "proven_fix", "matching_proof")])
                items = report.render(report.load(document))["items"]
                self.assertEqual([sorted(i["links"]) for i in items],
                                 [["instruction", "thread"], ["checks", "commit", "instruction", "thread", "verdict"]])
        document = acknowledged((10,), grouped=False)
        comments = document["history"]["threads"][0]["comments"]
        comments.insert(3, copy.deepcopy(comments[2]))
        self.assertEqual(classified(document), [("E10", "proven_fix", "matching_proof")])

    def test_one_verdict_id_never_proves_two_threads(self):
        """E5034705708: an identical copy of one verdict in another thread credits neither thread."""
        def reissued(document, grouped):
            history = document["history"]
            if grouped:  # Issue the index for the recorded threads, as a fresh grouped response would.
                history["indexes"] = [record(history["threads"])]
                history["timeline"] = [index(body=history["indexes"][0]["rendered"]),
                                       comment(901, f"triage: resolve E10 E30 @{history['indexes'][0]['code']}",
                                               "2026-12-03T00:00:00Z")]
            return document

        for grouped in (False, True):
            for where in ("replacing its verdict", "beside its verdict"):
                with self.subTest(grouped=grouped, where=where):
                    document = acknowledged((10, 30), grouped)
                    threads = document["history"]["threads"]
                    copied = copy.deepcopy(threads[0]["comments"][2])
                    lost = ("outstanding", "missing_proof" if grouped else "edit")
                    if where == "replacing its verdict":
                        threads[1]["comments"][2] = copied
                        expected = [("E10", *lost), ("E30", *lost)]
                    else:  # E30 keeps its own, later verdict; only the reused ID loses its credit.
                        threads[1]["comments"].insert(2, copied)
                        expected = [("E10", *lost), ("E30", "proven_fix", "matching_proof")]
                    self.assertEqual(classified(reissued(document, grouped)), expected)
                    links = [i["links"] for i in report.render(report.load(document))["items"]]
                    self.assertEqual(["verdict" in found for found in links],
                                     [state == "proven_fix" for _, state, _ in expected])
                    self.assertNotIn("#discussion_r12", json.dumps(links[1]))
        # Controls: one thread's own verdicts, even observed twice in that thread, still prove each fix.
        for grouped in (False, True):
            document = acknowledged((10, 30), grouped)
            self.assertEqual(classified(document), [("E10", "proven_fix", "matching_proof"),
                                                    ("E30", "proven_fix", "matching_proof")])
            comments = document["history"]["threads"][0]["comments"]
            comments.insert(3, copy.deepcopy(comments[2]))
            self.assertEqual(classified(reissued(document, grouped)), [("E10", "proven_fix", "matching_proof"),
                                                                       ("E30", "proven_fix", "matching_proof")])

    def test_malformed_escalation_blocks_current_and_historical_proof(self):
        malformed = triage(19, "🙋 **Escalated:** newer boundary", "2026-12-01T99:00:00Z")
        document = acknowledged((10,))
        comments = document["history"]["threads"][0]["comments"]
        comments.append(malformed)
        self.assertNotIn("proven_fix", [state for _, state, _ in classified(document)])

        document = interrupted()
        document["history"]["threads"][0]["comments"].append(malformed)
        self.assertEqual(effects(document)[0], ("E10", "reply", "uncertain", ("observation",)))

    def test_changed_escalation_blocks_historical_proof(self):
        for change in ({"lastEditedAt": "2026-12-03T02:00:00Z"}, {"isMinimized": True}):
            with self.subTest(change=change):
                document = interrupted()
                document["history"]["threads"][0]["comments"][1].update(change)
                self.assertEqual(effects(document)[0], ("E10", "reply", "uncertain", ("observation",)))

    @staticmethod
    def with_reply(document, grouped, *extra):
        """Add thread replies before the decision, reissue the index for them, and optionally publish."""
        history = document["history"]
        comments = history["threads"][0]["comments"]
        comments[3:3] = extra
        if grouped:
            history["indexes"] = [record(history["threads"])]
            history["timeline"] = [index(body=history["indexes"][0]["rendered"]),
                                   comment(901, f"triage: resolve E10 @{history['indexes'][0]['code']}",
                                           "2026-12-03T00:00:00Z")]
        return document

    def published_with(self, *extra):
        """interrupted(), with extra replies recorded before the grouped decision."""
        document = self.with_reply(acknowledged((10,)), True, *extra)
        published_reply = interrupted()
        document["history"]["threads"][0]["comments"].append(published(15))
        document["history"]["runs"] = published_reply["history"]["runs"]
        document["history"]["publications"] = published_reply["history"]["publications"]
        return document

    def test_whitespace_prefixed_newer_verdict_blocks_older_proof(self):
        """E5037338286: a newer verdict with leading whitespace is malformed: it blocks, and never proves itself."""
        later = verdict(16, at="2026-12-01T14:00:00Z")
        self.assertEqual(effects(self.published_with()), effects(interrupted()))
        for prefix in (" ", "\n", "\t", " \n ", "\r\n"):
            prefixed = dict(later, body=prefix + later["body"])
            for grouped in (False, True):
                with self.subTest(prefix=prefix, grouped=grouped):
                    lost = [("E10", "outstanding", "missing_proof" if grouped else "edit")]
                    document = self.with_reply(acknowledged((10,), grouped), grouped, prefixed)
                    self.assertEqual(classified(document), lost)
                    document = acknowledged((10,), grouped)
                    del document["history"]["threads"][0]["comments"][2]
                    self.assertEqual(classified(self.with_reply(document, grouped, prefixed)), lost)  # Alone too.
            with self.subTest(prefix=prefix, historical=True):
                self.assertEqual(effects(self.published_with(prefixed))[0],
                                 ("E10", "reply", "uncertain", ("observation",)))
        # Controls: the same verdict without the prefix proves, current and historical.
        for grouped in (False, True):
            with self.subTest(control=grouped):
                self.assertEqual(classified(self.with_reply(acknowledged((10,), grouped), grouped, later)),
                                 [("E10", "proven_fix", "matching_proof")])
        self.assertEqual(effects(self.published_with(later))[0], ("E10", "reply", "confirmed", ()))

    def test_unreadable_comment_by_a_possible_triage_author_blocks_proof(self):
        """E5037338197: a possible triage comment that can't be read never lets an older verdict prove a fix."""
        unreadable = triage(14, "", "2026-12-01T14:00:00Z")
        for author in (BOT, {"__typename": "Bot", "login": "github-actions[bot]"}, {},
                       {"__typename": "Bot", "login": ""}):
            with self.subTest(author=author):
                # Between the verdict and the decision, so the decision itself is newer than the comment.
                document = self.with_reply(acknowledged((10,), grouped=False), False,
                                           dict(unreadable, author=author, body=None))
                self.assertEqual(classified(document), [("E10", "incomplete", "history_gap")])
                document = interrupted()  # Historical reading: already uncertain with an unreadable reply.
                document["history"]["threads"][0]["comments"].insert(3, dict(unreadable, author=author, body=None))
                self.assertEqual(effects(document)[0], ("E10", "reply", "uncertain", ("observation",)))
        # Controls: an unreadable comment that is definitely not triage's, or a readable triage comment that is
        # neither an escalation nor a verdict, leaves the older proof in place.
        for author in ({"__typename": "Bot", "login": "another-bot"}, {"__typename": "User", "login": "reader"}):
            with self.subTest(control=author):
                document = self.with_reply(acknowledged((10,), grouped=False), False,
                                           dict(unreadable, author=author, body=None))
                self.assertEqual(classified(document), [("E10", "proven_fix", "matching_proof")])
        working = dict(unreadable, body="Working on it" + FOOTER)
        self.assertEqual(effects(self.published_with(working))[0], ("E10", "reply", "confirmed", ()))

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
        issued = record(document["history"]["threads"])
        document["history"]["indexes"] = [issued]
        bot, response = document["history"]["timeline"]
        response["body"] = response["body"].rsplit("@", 1)[0] + "@" + issued["code"]
        bot["body"] = issued["rendered"]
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
            "failed job": lambda t, d: d["history"]["jobs"][1].update(conclusion="failure"),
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
                # E5037395732: an edited triage reply is an unknown boundary, and a later one answers the decision.
                expected = {"edited reply": [("E70", "incomplete", "history_gap")], "after the instruction": []}
                self.assertEqual([r for r in results if r[0] == "E70"],
                                 expected.get(name, [("E70", "outstanding", "edit")]))

    def test_run_head_does_not_prove_what_its_successful_jobs_tested(self):
        cases = ({"checkout": "merge", "tested": OLD}, {"checkout": "head", "tested": OLD},
                 {"checkout": "unknown", "tested": HEAD}, {"checkout": "head"})
        for checkout in cases:
            with self.subTest(checkout=checkout):
                document = six(grouped=False)
                document["history"]["jobs"][1] = {"run": 7, "attempt": 1, "conclusion": "success", **checkout}
                self.assertEqual(classified(document), [(f"E{root}", "outstanding", "edit") for root in ROOTS])

    def test_fix_proof_requires_positive_integer_run_and_attempt_ids(self):
        for collection, field in (("runs", "id"), ("runs", "attempt"), ("jobs", "run"), ("jobs", "attempt")):
            for value in (True, 1.0, "1", 0, -1, None):
                with self.subTest(collection=collection, field=field, value=value):
                    document = acknowledged((10,), grouped=False)
                    records = document["history"]
                    records["threads"][0]["comments"][2] = verdict(12, run=1)
                    records["runs"][0]["id"] = 1
                    records["jobs"] = [dict(records["jobs"][0], run=1)]
                    self.assertEqual(classified(document), [("E10", "proven_fix", "matching_proof")])
                    records[collection][0][field] = value
                    self.assertEqual(classified(document), [("E10", "outstanding", "edit")])

    def test_every_job_of_the_cited_run_needs_a_valid_attempt_no_later_than_the_cited_one(self):
        """E5037965462: a malformed or newer job record of the cited run blocks proof, current and historical,
        instead of disappearing from the job set; another run's or an earlier attempt's jobs stay separate."""
        def reading(change, moved=False):
            document = interrupted()
            change(document["history"])
            if moved:
                document["head"] = "e" * 40
                document["history"]["commits"].append({"sha": "e" * 40, "pushed_at": "2026-12-04T00:00:00Z"})
            return [(e["kind"], e["state"], e["missing"]) for e in report.render(report.load(document))["effects"]]

        job = {"run": 7, "attempt": 1, "conclusion": "success", "checkout": "head", "tested": HEAD}
        failed = dict(job, conclusion="failure")

        def retried(h):  # A failed first attempt, then the cited successful second attempt.
            h["runs"].insert(0, dict(h["runs"][0], conclusion="failure"))
            h["runs"][1]["attempt"] = 2
            h["jobs"][:] = [failed, *(dict(j, attempt=2) for j in h["jobs"])]
            for t in h["threads"]:
                t["comments"][2] = verdict(t["comments"][0]["databaseId"] + 2, attempt=2)

        cases = {**{f"attempt {value!r}": (lambda h, v=value: h["jobs"].append(dict(failed, attempt=v)))
                    for value in (True, 1.0, "1", 0, -1, None)},
                 "attempt omitted": lambda h: h["jobs"].append({"run": 7, "conclusion": "failure"}),
                 "newer attempt": lambda h: h["jobs"].append(dict(job, attempt=2))}
        for name, change in cases.items():
            with self.subTest(name):
                document = six()
                change(document["history"])
                self.assertEqual(classified(document), [(f"E{r}", "outstanding", "missing_proof") for r in ROOTS])
                # The published reply's evidence no longer matches a proof, before and after a head move.
                for moved in (False, True):
                    self.assertEqual(reading(change, moved), [("reply", "uncertain", ["observation"]),
                                                              ("resolution", "absent", [])])
        # Controls: another run's malformed job, and the failed jobs of an earlier valid attempt, stay separate.
        controls = {"other run": lambda h: h["jobs"].append({"run": 8, "conclusion": "failure"}),
                    "earlier attempt": retried}
        for name, change in controls.items():
            with self.subTest(name):
                document = six(grouped=False)
                change(document["history"])
                self.assertEqual(classified(document), [(f"E{r}", "proven_fix", "matching_proof") for r in ROOTS])
        for moved in (False, True):
            self.assertEqual(reading(controls["other run"], moved),
                             [("reply", "confirmed", []), ("resolution", "absent", [])])

    def test_a_job_or_run_record_without_a_valid_run_identity_blocks_proof(self):
        """E5038246966: a record whose run identity is missing or malformed could belong to the cited run, so
        the job set or run history can't be shown complete, current and historical; a record with a valid
        other run identity, or a valid distinct attempt, stays separate."""
        def reading(change, moved=False):
            document = interrupted()
            change(document["history"])
            if moved:
                document["head"] = "e" * 40
                document["history"]["commits"].append({"sha": "e" * 40, "pushed_at": "2026-12-04T00:00:00Z"})
            return [(e["kind"], e["state"], e["missing"]) for e in report.render(report.load(document))["effects"]]

        job = {"attempt": 1, "conclusion": "failure", "checkout": "head", "tested": HEAD}
        run = {"attempt": 1, "head_sha": HEAD, "ref": "refs/heads/feature", "status": "completed",
               "conclusion": "failure"}
        cases = {}
        for value in (True, 7.0, "7", 0, -1, None, "omitted"):
            cases[f"job run {value!r}"] = (
                (lambda h: h["jobs"].append(dict(job))) if value == "omitted"
                else (lambda h, v=value: h["jobs"].append(dict(job, run=v))),
                [("reply", "uncertain", ["observation"]), ("resolution", "absent", [])])
            cases[f"run id {value!r}"] = (
                (lambda h: h["runs"].append(dict(run))) if value == "omitted"
                else (lambda h, v=value: h["runs"].append(dict(run, id=v))),
                # The same record could also be the publishing triage run, so the receipt is void too.
                [("reply", "uncertain", ["receipt"]), ("resolution", "uncertain", ["receipt"])])
        for name, (change, effects) in cases.items():
            with self.subTest(name):
                document = six()
                change(document["history"])
                self.assertEqual(classified(document), [(f"E{r}", "outstanding", "missing_proof") for r in ROOTS])
                for moved in (False, True):
                    self.assertEqual(reading(change, moved), effects)
        # Controls: records of a positively identified other run stay separate; a duplicate cited attempt blocks.
        controls = {"other job run": (lambda h: h["jobs"].append(dict(job, run=8)), "proven_fix"),
                    "other run id": (lambda h: h["runs"].append(dict(run, id=8)), "proven_fix"),
                    "duplicate cited attempt": (lambda h: h["runs"].append(dict(run, id=7)), "outstanding")}
        for name, (change, state) in controls.items():
            with self.subTest(name):
                document = six(grouped=False)
                change(document["history"])
                self.assertEqual([r[:2] for r in classified(document)], [(f"E{r}", state) for r in ROOTS])
        for name in ("other job run", "other run id"):
            for moved in (False, True):
                with self.subTest(name, moved=moved):
                    self.assertEqual(reading(controls[name][0], moved),
                                     [("reply", "confirmed", []), ("resolution", "absent", [])])

    def test_dismissals_need_an_explicit_reason(self):
        threads = [thread(10, person(20, "triage: reject -- duplicate of E30", "2026-12-03T00:00:00Z")),
                   thread(30, person(40, "triage: reject", "2026-12-03T00:00:00Z")),
                   thread(50, person(60, "triage: rename the helper instead", "2026-12-03T00:00:00Z"))]
        self.assertEqual(classified(history(threads)), [("E10", "reasoned_dismissal", "explicit_reason"),
                                                         ("E30", "outstanding", "missing_reason"),
                                                         ("E50", "outstanding", "judgment")])
        document = six()
        code = document["history"]["indexes"][0]["code"]
        document["history"]["timeline"][1]["body"] = f"triage: reject E10 E30 @{code} -- tracked in #12"
        self.assertEqual(classified(document), [("E10", "reasoned_dismissal", "explicit_reason"),
                                                ("E30", "reasoned_dismissal", "explicit_reason")])

    def test_unread_evidence_is_incomplete_not_missing(self):
        for source in ("runs", "jobs", "commits", "threads", "permissions"):
            with self.subTest(source):
                document = six()
                document["coverage"][source] = "missing_page"
                self.assertEqual({r[1:] for r in classified(document)}, {("incomplete", "history_gap")})

    def test_changed_head_reuses_no_proof(self):
        document = six()
        document["head"] = "e" * 40
        document["history"]["commits"].append({"sha": "e" * 40, "pushed_at": "2026-12-04T00:00:00Z"})
        self.assertEqual({r[1:] for r in classified(document)}, {("reconfirmation_required", "stale")})

    def test_push_order_without_ancestry_cannot_prove_a_fix(self):
        for parents in (None, [OLD]):
            with self.subTest(parents=parents):
                document = six(grouped=False)
                head = document["history"]["commits"][-1]
                self.assertEqual(head["sha"], HEAD)
                head["parents"] = parents
                self.assertEqual({r[1:] for r in classified(document)}, {("outstanding", "edit")})


class RenderTest(unittest.TestCase):
    LINK = re.compile(r"https://github\.com/octo/repo/(pull/14(#(discussion_r|issuecomment-|pullrequestreview-)[0-9]+"
                      r"|/commits/[0-9a-f]{40})|actions/runs/[0-9]+/attempts/[0-9]+)")

    def run_script(self, data):
        script = ROOT / "tooling" / "ci" / "triage_report.py"
        done = subprocess.run([sys.executable, "-B", str(script)], input=data, capture_output=True,
                              check=False, timeout=30)
        return done.returncode, done.stdout.decode(), done.stderr.decode()

    def test_effects_carry_the_verified_thread_identity_without_printing_the_node(self):
        found = report.effects(report.load(interrupted()))
        self.assertEqual({e.thread for e in found}, {report.ThreadIdentity(10, "PRRT_10")})
        result = report.render(report.load(interrupted()))
        self.assertEqual([(e["thread"], e["kind"]) for e in result["effects"]], [(10, "reply"), (10, "resolution")])
        self.assertFalse(any("entry" in e for e in result["effects"]))
        self.assertNotIn("PRRT_", json.dumps(result))

    def test_six_fixture_reports_six_linked_proven_fixes(self):
        code, out, err = self.run_script((FIXTURES / "six.json").read_bytes())
        self.assertEqual((code, err), (0, ""))
        result = json.loads(out)
        self.assertEqual((result["head"], result["complete"]), (HEAD, True))
        self.assertEqual([(e["ordinal"], e["item"], e["thread"], e["kind"], e["state"], e["current"], e["blocking"],
                           e["missing"], e["observations"]) for e in result["effects"]],
                         [(n, (n + 1) // 2, ROOTS[(n - 1) // 2], kind, "absent", True, False, [],
                           {"receipts": 0, "readbacks": 0})
                          for n, kind in enumerate(("reply", "resolution") * 6, 1)])
        self.assertEqual([(i["ordinal"], i["entry"], i["state"], i["actor"], i["step"]) for i in result["items"]],
                         [(n, f"E{r}", "proven_fix", "none", "none") for n, r in enumerate(ROOTS, 1)])
        first = result["items"][0]["links"]
        self.assertEqual(first, {
            "instruction": "https://github.com/octo/repo/pull/14#issuecomment-901",
            "thread": "https://github.com/octo/repo/pull/14#discussion_r10",
            "verdict": "https://github.com/octo/repo/pull/14#discussion_r12",
            "commit": f"https://github.com/octo/repo/pull/14/commits/{FIX}",
            "checks": "https://github.com/octo/repo/actions/runs/7/attempts/1"})

    def test_every_state_uses_the_fixed_vocabulary(self):
        document = six(grouped=False)
        document["history"]["findings"] = [{"kind": "body", "review": 5}, {"kind": "185"}]
        document["history"]["reviews"] = [{"id": 5}]
        document["coverage"]["publications"] = "rate_limit"
        threads = document["history"]["threads"]
        threads[:0] = [thread(200, person(210, "triage: reject", "2026-12-03T00:00:00Z")),
                       thread(220, person(230, "triage: apply", "2026-12-03T00:00:00Z", login="stranger"))]
        result = report.render(report.load(document))
        rows = [(i["kind"], i["state"], i["reason"], i["actor"], i["step"]) for i in result["items"]]
        self.assertEqual(rows[:2], [("thread", "outstanding", "missing_reason", "maintainer", "supply_reason"),
                                    ("thread", "reconfirmation_required", "unauthorized", "maintainer", "reconfirm")])
        self.assertEqual(rows[2:8], [("thread", "proven_fix", "matching_proof", "none", "none")] * 6)
        self.assertEqual(rows[8:], [("finding", "awaiting_integration", "unsupported_identity", "integration",
                                     "check_185")] * 2 + [("history", "incomplete", "history_gap", "triage",
                                                           "obtain_history")])
        self.assertFalse(result["complete"])
        self.assertEqual(result["items"][8]["links"], {"review": "https://github.com/octo/repo/pull/14#pullrequestreview-5"})
        for key, value in report.STEPS.items():
            self.assertEqual(len(key + value), 4)

    def test_finding_links_only_a_review_recorded_on_this_pr(self):
        """E5035152173: a positive review ID alone links nothing; the row stays either way."""
        pr = "https://github.com/octo/repo/pull/14"
        api = "https://api.github.com/repos/octo/repo/pulls/14"
        recorded = {"id": 5, "pull_request_url": api, "html_url": f"{pr}#pullrequestreview-5", "state": "COMMENTED"}
        cases = {
            "id only": ([{"id": 5}], "complete", True),
            "with this PR's URLs": ([recorded], "complete", True),
            "identical copies": ([recorded, dict(recorded)], "complete", True),
            "beside other reviews": ([{"id": 6}, recorded], "complete", True),
            "not recorded": ([], "complete", False),
            "another review": ([{"id": 6}], "complete", False),
            "another PR": ([dict(recorded, pull_request_url=api[:-2] + "15")], "complete", False),
            "another review URL": ([dict(recorded, html_url=f"{pr}#pullrequestreview-6")], "complete", False),
            "another PR's review URL": ([dict(recorded, html_url=recorded["html_url"].replace("/14#", "/15#"))],
                                        "complete", False),
            "mistyped URL": ([dict(recorded, pull_request_url=None)], "complete", False),
            "mistyped ID": ([{"id": "5"}], "complete", False),
            "conflicting copies": ([recorded, dict(recorded, state="APPROVED")], "complete", False),
            "reviews gap": ([recorded], "missing_page", False),
            "reviews untrusted": ([recorded], "untrusted", False),
        }
        for name, (reviews, coverage, linked) in cases.items():
            for review in (5, True, "5", 0):
                with self.subTest(case=name, review=review):
                    document = six()
                    document["history"]["findings"] = [{"kind": "body", "review": review}]
                    document["history"]["reviews"] = reviews
                    document["coverage"]["reviews"] = coverage
                    result = report.render(report.load(document))
                    [row] = [i for i in result["items"] if i["kind"] == "finding"]
                    self.assertEqual((row["state"], row["reason"], row["actor"], row["step"]),
                                     ("awaiting_integration", "unsupported_identity", "integration", "check_185"))
                    expected = {"review": f"{pr}#pullrequestreview-5"} if linked and review == 5 else {}
                    self.assertEqual(row["links"], expected)

    def test_findings_do_not_change_thread_results(self):
        plain = report.render(report.load(six()))["items"]
        document = six()
        document["history"]["findings"] = [{"kind": "body"}, {"kind": "body"}]
        items = report.render(report.load(document))["items"]
        self.assertEqual(items[:6], plain)
        self.assertEqual([i["state"] for i in items[6:]], ["awaiting_integration"] * 2)

    def test_inline_reconfirmation_links_only_identifiable_visible_sources(self):
        for case in ("visible", "minimized", "duplicate", "missing ID", "unreadable"):
            with self.subTest(case=case):
                document = acknowledged((10,), grouped=False)
                comments = document["history"]["threads"][0]["comments"]
                source = comments[-1]
                source["lastEditedAt"] = "2026-12-03T01:00:00Z"
                if case == "minimized":
                    source["isMinimized"] = True
                elif case == "duplicate":
                    comments.insert(-1, dict(source, body="Thanks"))
                elif case == "missing ID":
                    del source["databaseId"]
                elif case == "unreadable":
                    source["body"] = None
                code, out, err = self.run_script(json.dumps(document).encode())
                self.assertEqual((code, err), (0, ""))
                result = json.loads(out)
                [item] = result["items"]
                if case == "visible":
                    self.assertEqual((item["state"], item["reason"], item["revision"]),
                                     ("reconfirmation_required", "stale", HEAD))
                    self.assertEqual(item["links"]["instruction"], "https://github.com/octo/repo/pull/14#discussion_r13")
                else:
                    self.assertNotIn("instruction", item["links"])
                self.assertNotIn("verdict", item["links"])
                self.assertEqual(result["effects"], [])

    def test_output_is_deterministic_safe_and_leak_free(self):
        document = six()
        for t in document["history"]["threads"]:
            t["comments"][0]["body"] = SECRET
        document["history"]["timeline"][1]["body"] += f" -- {SECRET}"
        document["history"]["timeline"][1]["body"] = document["history"]["timeline"][1]["body"].replace(
            "resolve", "reject")
        document["history"]["permissions"].append({"login": SECRET, "permission": "admin", "blocked": False})
        document["history"]["findings"] = [{"kind": SECRET, "review": SECRET}]
        data = json.dumps(document).encode()
        first, second = self.run_script(data), self.run_script(data)
        self.assertEqual(first, second)
        code, out, err = first
        self.assertEqual((code, err), (0, ""))
        self.assertNotIn("HOSTILE", out)
        self.assertNotIn("PRRT_", out)
        for item in json.loads(out)["items"]:
            for link in item["links"].values():
                self.assertRegex(link, f"^{self.LINK.pattern}$")

    def test_invalid_input_exits_2_without_leaks(self):
        for state in ([], {"unexpected": SECRET}):
            document = snapshot(coverage={"threads": state})
            self.assertEqual(self.run_script(json.dumps(document).encode()),
                             (2, "", f"triage_report: {report.ENVELOPE}\n"))
        for data in (b"{", json.dumps(snapshot(pr={"repository": SECRET, "number": 1, "branch": "x"})).encode(),
                     b'{"pr": 1, "pr": 2}'):
            with self.subTest(data=data[:8]):
                code, out, err = self.run_script(data)
                self.assertEqual((code, out), (2, ""))
                self.assertNotIn("HOSTILE", err)

    def test_misshapen_items_exit_2_without_leaks(self):
        changes = (lambda d: d["history"]["timeline"][1].update(user=SECRET),
                   lambda d: d["history"]["threads"][0].update(comments=[SECRET]),
                   lambda d: d["history"]["threads"][0]["comments"][1].update(author=SECRET),
                   lambda d: d["history"]["commits"].append({"sha": [SECRET], "pushed_at": 1}),
                   lambda d: d["history"]["runs"][0].update(attempt=SECRET))
        for number, change in enumerate(changes):
            with self.subTest(number):
                document = six()
                change(document)
                stdout, stderr = io.StringIO(), io.StringIO()
                code = report.main(io.BytesIO(json.dumps(document).encode()), stdout, stderr)
                self.assertNotIn("HOSTILE", stdout.getvalue() + stderr.getvalue())
                self.assertIn(code, (0, 2))
                if code == 2:
                    self.assertEqual((stdout.getvalue(), stderr.getvalue()), ("", f"triage_report: {report.ENVELOPE}\n"))

    def test_unknown_counts_are_never_zero(self):
        document = history()
        document["coverage"]["threads"] = "missing_page"
        result = report.render(report.load(document))
        self.assertFalse(result["complete"])
        self.assertEqual([(i["kind"], i["source"], i["coverage"]) for i in result["items"]],
                         [("history", "threads", "missing_page")])


class EffectTest(unittest.TestCase):
    CONFIRMED = ("E10", "reply", "confirmed", ())

    def changed(self, change):
        document = interrupted()
        change(document)
        return effects(document)

    @staticmethod
    def comments(document):
        return document["history"]["threads"][0]["comments"]

    @staticmethod
    def resolve(document, **observation):
        history = document["history"]
        history["threads"][0].update(isResolved=True, resolvedBy=dict(BOT))
        history["publications"][1].update(outcome="success", readback="confirmed")
        history["timeline"].append({"event": "review_thread_resolution", "source": 901, "root": 10,
                                    "thread": "PRRT_10", "revision": HEAD, "run": RUN, "attempt": 1,
                                    "before": False, "after": True, **observation})

    def test_fixture_reads_a_confirmed_reply_and_an_absent_resolution(self):
        self.assertEqual(json.loads((FIXTURES / "interrupted.json").read_text(encoding="utf-8")), interrupted())
        with Boundaries() as seen:
            found = report.effects(report.load(interrupted()))
        self.assertEqual(seen.total, 0)
        self.assertEqual([(e.thread, e.kind, e.state, e.blocking) for e in found],
                         [(report.ThreadIdentity(10, "PRRT_10"), "reply", "confirmed", False),
                          (report.ThreadIdentity(10, "PRRT_10"), "resolution", "absent", False)])
        self.assertEqual(found[0].links["reply"], "https://github.com/octo/repo/pull/14#discussion_r15")
        self.assertNotIn("reply", found[1].links)
        self.assertEqual(classified(interrupted()), [("E10", "reconfirmation_required", "stale")])

    def test_interruption_before_the_reply_reads_both_absent(self):
        def before(document):
            self.comments(document).pop()
            document["history"]["publications"] = [receipt("reply", outcome="failure", readback="absent")]
        absent = [("E10", "reply", "absent", ()), ("E10", "resolution", "absent", ())]
        self.assertEqual(effects(acknowledged((10,))), absent)
        self.assertEqual(self.changed(before), absent)

    def test_failed_resolution_without_readback_stays_uncertain(self):
        def lost(document):
            document["history"]["publications"][1].update(outcome="lost", readback="lost")
        self.assertEqual(self.changed(lost), [self.CONFIRMED, ("E10", "resolution", "uncertain", ("readback",))])

    def test_confirmed_transition(self):
        self.assertEqual(self.changed(self.resolve), [self.CONFIRMED, ("E10", "resolution", "confirmed", ())])

    def test_resolution_needs_success_and_the_independent_transition_for_this_attempt(self):
        for name, change in (
            ("missing", lambda h: h["timeline"].pop()),
            ("different attempt", lambda h: h["timeline"][-1].update(attempt=2)),
            ("different source", lambda h: h["timeline"][-1].update(source=902)),
            ("already closed", lambda h: h["timeline"][-1].update(before=True)),
            ("conflicting", lambda h: h["timeline"].append(dict(h["timeline"][-1], before=True))),
            ("failed write", lambda h: h["publications"][1].update(outcome="failure")),
            ("thread still open", lambda h: h["threads"][0].update(isResolved=False)),
        ):
            with self.subTest(name=name):
                document = interrupted()
                self.resolve(document)
                change(document["history"])
                original = [e for e in report.effects(report.load(document)) if e.source == 901]
                self.assertEqual([(e.kind, e.state, e.missing) for e in original],
                                 [("reply", "confirmed", ()), ("resolution", "uncertain", ("transition",))])

    def test_malformed_matching_transition_cannot_prove_resolution_absent(self):
        transition = {"event": "review_thread_resolution", "source": 901, "root": 10,
                      "thread": "PRRT_10", "revision": HEAD, "run": RUN, "attempt": 1}
        for flags in ({"after": True}, {"before": False}, {"before": 0, "after": True},
                      {"before": False, "after": "true"}):
            with self.subTest(flags=flags):
                document = interrupted()
                document["history"]["timeline"].append(dict(transition, **flags))
                self.assertEqual(effects(document), [self.CONFIRMED, ("E10", "resolution", "uncertain", ("transition",))])

    def test_matching_transition_with_invalid_origin_is_uncertain_without_receipt(self):
        transition = {"event": "review_thread_resolution", "source": 901, "root": 10,
                      "thread": "PRRT_10", "revision": HEAD, "run": RUN, "attempt": 1,
                      "before": False, "after": True}
        for field in ("run", "attempt"):
            for value in (None, True, 1.0, "1", 0, -1):
                with self.subTest(field=field, value=value):
                    document = acknowledged((10,))
                    observation = dict(transition, **{field: value})
                    if value is None:
                        observation.pop(field)
                    document["history"]["timeline"].append(observation)
                    self.assertEqual(effects(document), [("E10", "reply", "absent", ()),
                                                         ("E10", "resolution", "uncertain", ("transition",))])

    def test_conflicting_transition_observations_cannot_prove_resolution_absent(self):
        for with_failed_receipt in (False, True):
            with self.subTest(with_failed_receipt=with_failed_receipt):
                document = interrupted()
                history = document["history"]
                if not with_failed_receipt:
                    history["publications"].pop()
                transition = {"event": "review_thread_resolution", "source": 901, "root": 10,
                              "thread": "PRRT_10", "revision": HEAD, "run": RUN, "attempt": 1,
                              "before": False}
                history["timeline"].extend([dict(transition, after=True), dict(transition, after=False)])
                reply, resolution = report.effects(report.load(document))
                self.assertEqual(reply.state, "confirmed")
                self.assertEqual((resolution.state, resolution.blocking, resolution.missing),
                                 ("uncertain", True, ("transition",)))

    def test_non_confirming_matching_transition_is_uncertain_not_absent(self):
        for before, after in ((True, False), (True, True), (False, False)):
            for with_failed_receipt in (False, True):
                with self.subTest(before=before, after=after, with_failed_receipt=with_failed_receipt):
                    document = interrupted()
                    history = document["history"]
                    if not with_failed_receipt:
                        history["publications"].pop()
                    history["timeline"].append({"event": "review_thread_resolution", "source": 901, "root": 10,
                                                "thread": "PRRT_10", "revision": HEAD, "run": RUN, "attempt": 1,
                                                "before": before, "after": after})
                    reply, resolution = report.effects(report.load(document))
                    self.assertEqual(reply.state, "confirmed")
                    self.assertEqual((resolution.state, resolution.blocking, resolution.missing),
                                     ("uncertain", True, ("transition",)))

    def test_transition_without_a_valid_revision_is_never_absence(self):
        """E5034162339: an omitted or malformed revision cannot be attributed, so it never proves absence."""
        transition = {"event": "review_thread_resolution", "source": 901, "root": 10, "thread": "PRRT_10",
                      "run": RUN, "attempt": 1, "before": False, "after": True}
        malformed = ("omitted", None, "", 7, True, HEAD[:12], HEAD.upper(), HEAD + "0")
        # Existing rows: with receipts (open thread, failed write) or with a selected instruction only.
        for revision in malformed:
            for start in (interrupted, lambda: acknowledged((10,))):
                with self.subTest(revision=revision, start=start.__name__):
                    document = start()
                    observation = dict(transition)
                    if revision != "omitted":
                        observation["revision"] = revision
                    document["history"]["timeline"].append(observation)
                    resolution = [e for e in report.effects(report.load(document)) if e.kind == "resolution"]
                    self.assertEqual([(e.revision, e.state, e.blocking, e.missing) for e in resolution],
                                     [(HEAD, "uncertain", True, ("transition",))])
        # It also withholds a confirmation that the attributed transition alone would earn.
        document = interrupted()
        self.resolve(document)
        document["history"]["timeline"].append(dict(transition, revision=None))
        self.assertEqual(effects(document), [self.CONFIRMED, ("E10", "resolution", "uncertain", ("transition",))])
        # Controls: a valid other revision is that revision's own history, never this reading's evidence.
        for start, state in ((interrupted, "absent"), (lambda: self.resolved(), "confirmed")):
            document = start()
            document["history"]["timeline"].append(dict(transition, revision=OLD))
            found = [(e.revision, e.kind, e.state) for e in report.effects(report.load(document))]
            self.assertIn((HEAD, "resolution", state), found)
            self.assertIn((OLD, "resolution", "uncertain"), found)

    def test_transition_without_a_valid_source_or_root_is_never_absence(self):
        """E5034705803: a malformed source or root could still be this reading's transition, so it never
        reads as absence or confirms; a valid other source, root, revision or (rootless) node never counts."""
        transition = {"event": "review_thread_resolution", "source": 901, "root": 10, "thread": "PRRT_10",
                      "revision": HEAD, "run": RUN, "attempt": 1, "before": False, "after": True}
        uncertain = [(HEAD, "uncertain", True, ("transition",))]

        def resolution(document):
            return [(e.revision, e.state, e.blocking, e.missing)
                    for e in report.effects(report.load(document)) if e.kind == "resolution"]

        malformed = ("omitted", None, True, 0, -1, 1.0, "901", "E10")
        cases = [{field: value} for field in ("source", "root") for value in malformed]
        cases += [{"root": True, "thread": "omitted"}, {"root": True, "thread": 5},
                  {"source": None, "root": None}, {"source": True, "root": True, "thread": "omitted"}]
        for case in cases:
            for start in (interrupted, lambda: acknowledged((10,))):
                with self.subTest(case=case, start=start.__name__):
                    document = start()
                    observation = {k: v for k, v in {**transition, **case}.items() if v != "omitted"}
                    document["history"]["timeline"].append(observation)
                    self.assertEqual(resolution(document), uncertain)
            # It also withholds a confirmation that the attributed transition alone would earn.
            document = self.resolved()
            document["history"]["timeline"].append({k: v for k, v in {**transition, **case}.items()
                                                    if v != "omitted"})
            self.assertEqual(effects(document), [self.CONFIRMED, ("E10", "resolution", "uncertain", ("transition",))])
        # Controls: valid evidence of another reading is never attributed to this one.
        for case in ({"source": 999, "root": None}, {"source": None, "root": 30},
                     {"root": None, "revision": OLD}, {"source": None, "revision": OLD},
                     {"root": None, "thread": "PRRT_30"}, {"source": None, "root": None, "thread": "PRRT_30"}):
            for start, state in ((interrupted, "absent"), (self.resolved, "confirmed")):
                with self.subTest(control=case, start=start.__name__):
                    document = start()
                    document["history"]["timeline"].append({**transition, **case})
                    self.assertIn((HEAD, state, False, ()), resolution(document))
        # A grouped command shares one source: a rootless transition naming E10's node blocks only E10.
        document = six()
        document["history"]["timeline"].append({**transition, "root": None})
        found = [(f"E{e.thread.root}", e.state) for e in report.effects(report.load(document))
                 if e.kind == "resolution"]
        self.assertEqual(found, [("E10", "uncertain")] + [(f"E{root}", "absent") for root in ROOTS[1:]])
        del document["history"]["timeline"][-1]["thread"]
        self.assertEqual({e.state for e in report.effects(report.load(document)) if e.kind == "resolution"},
                         {"uncertain"})

    def resolved(self):
        document = interrupted()
        self.resolve(document)
        return document

    def test_transition_only_observation_without_a_valid_revision_reads_uncertain(self):
        """E5034162339: with no reading to join, it gets its own blocking row attributed to no revision."""
        pr = "https://github.com/octo/repo/pull/14"
        transition = {"event": "review_thread_resolution", "root": 10, "run": RUN, "attempt": 1,
                      "before": False, "after": True}
        for source, instruction in ((901, {"instruction": f"{pr}#issuecomment-901"}), (999, {})):
            for node, verified in (("PRRT_10", True), ("PRRT_99", False), ("omitted", False), (5, False)):
                for revision in ("omitted", None, HEAD[:12], 7):
                    with self.subTest(source=source, node=node, revision=revision):
                        document = acknowledged((10,))
                        recorded = document["history"]
                        # A later group supersedes 901, so no selection or receipt reads this source.
                        recorded["timeline"].append(comment(902, "triage: explain why", "2026-12-03T01:00:00Z"))
                        observation = dict(transition, source=source)
                        for field, value in (("thread", node), ("revision", revision)):
                            if value != "omitted":
                                observation[field] = value
                        recorded["timeline"].append(observation)
                        result = report.render(report.load(document))
                        self.assertEqual([(e["kind"], e["state"], e["blocking"], e["revision"], e["current"],
                                           e["missing"], e["observations"]) for e in result["effects"]],
                                         [("resolution", "uncertain", True, None, False, ["transition"],
                                           {"receipts": None, "readbacks": None})])
                        [row] = result["effects"]
                        expected = dict(instruction, **({"thread": f"{pr}#discussion_r10"} if verified else {}))
                        self.assertEqual(row["links"], expected)
                        self.assertEqual(row.get("thread"), 10 if verified else None)
        # Without a source or root nothing identifies it, as before.
        for field in ("source", "root"):
            document = acknowledged((10,))
            document["history"]["timeline"].append(comment(902, "triage: explain why", "2026-12-03T01:00:00Z"))
            document["history"]["timeline"].append({**transition, "source": 901, field: None})
            self.assertEqual(report.effects(report.load(document)), [])

    def test_receipts_need_a_triage_run_on_this_branch(self):
        for name, change in (("other branch", {"ref": "refs/heads/other"}), ("no branch", {"ref": None}),
                             ("other workflow", {"path": ".github/workflows/ci.yml"}), ("no workflow", {"path": None})):
            with self.subTest(name=name):
                document = interrupted()
                self.resolve(document)
                run = document["history"]["runs"][1]
                run.update(change)
                for key in [key for key, value in change.items() if value is None]:
                    del run[key]
                found = report.effects(report.load(document))
                self.assertEqual([(e.kind, e.state, e.blocking, e.missing) for e in found],
                                 [("reply", "uncertain", True, ("receipt",)),
                                  ("resolution", "uncertain", True, ("receipt",))])

    def test_conflicting_resolution_node_cannot_prove_absence_or_count_as_readback(self):
        for with_failed_receipt in (False, True):
            with self.subTest(with_failed_receipt=with_failed_receipt):
                document = interrupted()
                history = document["history"]
                if not with_failed_receipt:
                    history["publications"].pop()
                history["timeline"].append({"event": "review_thread_resolution", "source": 901, "root": 10,
                                            "thread": "PRRT_30", "revision": HEAD, "run": RUN, "attempt": 1,
                                            "before": False, "after": True})
                reply, resolution = report.effects(report.load(document))
                self.assertEqual(reply.state, "confirmed")
                self.assertEqual((resolution.state, resolution.blocking, resolution.missing,
                                  resolution.observations["readbacks"]), ("uncertain", True, ("transition",), 0))

    def test_repeated_observations_count_once(self):
        document = interrupted()
        document["history"]["publications"] *= 3
        self.comments(document).append(copy.deepcopy(self.comments(document)[-1]))
        found = report.effects(report.load(document))
        self.assertEqual([(e.state, dict(e.observations)) for e in found],
                         [("confirmed", {"receipts": 1, "readbacks": 1}), ("absent", {"receipts": 1, "readbacks": 0})])

    def test_distinct_matching_reply_ids_block_confirmation(self):
        document = interrupted()
        self.comments(document).append(published(16))
        reply = report.effects(report.load(document))[0]
        self.assertEqual((reply.state, reply.blocking, reply.missing, reply.observations["readbacks"]),
                         ("uncertain", True, ("observation",), 2))
        self.assertNotIn("reply", reply.links)

    def test_conflicting_copies_of_one_reply_never_confirm_it(self):
        changes = {"body": {"body": triage(15, "Thanks for the review.", "2026-12-03T00:05:00Z")["body"]},
                   "edit": {"lastEditedAt": "2026-12-04T00:00:00Z"}, "visibility": {"isMinimized": True},
                   "author": {"author": {"__typename": "User", "login": "someone"}}, "none": {}}
        for name, change in changes.items():
            for where in ("same thread", "other thread"):
                with self.subTest(change=name, where=where):
                    document = interrupted()
                    threads = document["history"]["threads"]
                    copied = {**copy.deepcopy(self.comments(document)[-1]), **change}
                    if where == "same thread":
                        self.comments(document).append(copied)
                    else:
                        threads.append(thread(30, copied))
                    reply = next(e for e in report.effects(report.load(document))
                                 if e.kind == "reply" and e.thread.root == 10)
                    # E5034705708: one comment ID belongs to one thread, so even an identical copy elsewhere
                    # disputes it; only a repeated observation within its own thread still confirms.
                    same = name == "none" and where == "same thread"
                    expected = ("confirmed", (), True) if same else ("uncertain", ("observation",), False)
                    self.assertEqual((reply.state, reply.missing, "reply" in reply.links), expected)

    def test_conflicting_readbacks_from_the_same_attempt_are_uncertain(self):
        document = interrupted()
        document["history"]["publications"].append(receipt("reply", outcome="failure", readback="absent"))
        self.assertEqual(effects(document)[0], ("E10", "reply", "uncertain", ("readback",)))

    def test_reply_needs_a_successful_outcome_to_confirm(self):
        """E5021781526: a failed or lost write contradicts a confirmed readback; neither confirms the reply."""
        for outcome in ("failure", "lost"):
            with self.subTest(outcome=outcome):
                document = interrupted()
                document["history"]["publications"][0].update(outcome=outcome)
                reply, resolution = report.effects(report.load(document))
                self.assertEqual((reply.state, reply.blocking, reply.missing), ("uncertain", True, ("readback",)))
                self.assertNotIn("reply", reply.links)
                self.assertEqual(resolution.state, "absent")
                document["history"]["threads"][0]["comments"].pop()
                self.assertEqual(effects(document)[0], ("E10", "reply", "uncertain", ("observation",)))

    def test_invalid_thread_node_never_confirms_or_proves_absence(self):
        """E5021781466: receipts, replies and transitions on an unverifiable node stay uncertain."""
        for node in ("PRRT_x-1", *INVALID_NODES):
            for grouped in (False, True):
                with self.subTest(node=node, grouped=grouped):
                    document = renamed(node, grouped)
                    history = document["history"]
                    source, action = (901, "resolve") if grouped else (13, "apply")
                    reply = published(15, source=source)
                    if not grouped:
                        reply["body"] = reply["body"].replace(
                            "resolve by `maintainer` ([source](https://github.com/octo/repo/pull/14#issuecomment-13))",
                            "[decision](https://github.com/octo/repo/pull/14#discussion_r13)")
                    history["threads"][0]["comments"].append(reply)
                    history["runs"].append(dict(history["runs"][0], id=RUN, path=TRIAGE_PATH))
                    history["publications"] = [
                        receipt("reply", source=source, action=action, thread=node, reply=15),
                        receipt("resolution", source=source, action=action, thread=node,
                                outcome="failure", readback="absent")]
                    found = report.effects(report.load(document))
                    if node == "PRRT_x-1":
                        self.assertEqual([(e.kind, e.state, e.thread) for e in found],
                                         [("reply", "confirmed", report.ThreadIdentity(10, node)),
                                          ("resolution", "absent", report.ThreadIdentity(10, node))])
                        continue
                    self.assertEqual({(e.kind, e.state, e.blocking) for e in found},
                                     {("reply", "uncertain", True), ("resolution", "uncertain", True)})
                    self.assertEqual({e.thread for e in found}, {report.ThreadIdentity(10, None)})
                    self.assertFalse(any("reply" in e.links or "thread" in e.links for e in found))

    def test_conflicting_outcomes_with_the_same_readback_are_uncertain(self):
        for outcome in ("success", "failure"):
            with self.subTest(outcome=outcome):
                document = interrupted()
                receipts = document["history"]["publications"]
                receipts.append(dict(receipts[0], outcome=outcome))
                reply = report.effects(report.load(document))[0]
                if outcome == "success":
                    self.assertEqual((reply.state, reply.observations["receipts"]), ("confirmed", 1))
                else:
                    self.assertEqual((reply.state, reply.missing), ("uncertain", ("readback",)))
                    self.assertNotIn("reply", reply.links)

    def test_repeated_receipts_count_once_per_effect_and_attempt(self):
        document = interrupted()
        receipts = document["history"]["publications"]
        receipts.append(dict(receipts[0], note="copied by another reader"))
        receipts.append(dict(receipts[1], recorded_at="2026-12-03T00:06:00Z"))
        reply, resolution = report.effects(report.load(document))
        self.assertEqual((reply.state, reply.observations["receipts"]), ("confirmed", 1))
        self.assertEqual((resolution.state, resolution.observations["receipts"]), ("absent", 1))
        for field, value in (("reply", 16), ("readback", "absent"), ("outcome", "failure")):
            with self.subTest(field=field):
                document = interrupted()
                receipts = document["history"]["publications"]
                receipts.append(dict(receipts[0], note="copied", **{field: value}))
                reply = report.effects(report.load(document))[0]
                self.assertEqual((reply.state, reply.missing), ("uncertain", ("readback",)))
                self.assertNotIn("reply", reply.links)

    def test_multiple_recorded_attempts_cannot_attribute_a_run_only_reply(self):
        for second_receipt in (False, True):
            with self.subTest(second_receipt=second_receipt):
                document = interrupted()
                history = document["history"]
                self.assertEqual(effects(document)[0], self.CONFIRMED)
                history["runs"].append(dict(history["runs"][-1], attempt=2))
                if second_receipt:
                    history["publications"].append(dict(history["publications"][0], attempt=2))
                else:
                    history["publications"][0]["attempt"] = 2
                self.assertEqual(effects(document)[0], ("E10", "reply", "uncertain", ("attempt",)))

    def test_lost_readback_never_confirms(self):
        def lost(document, i=0):
            document["history"]["threads"][0].update(isResolved=True, resolvedBy=dict(BOT))
            document["history"]["publications"][i].update(outcome="success", readback="lost")
        for i, kind in enumerate(("reply", "resolution")):
            with self.subTest(kind=kind):
                self.assertEqual(self.changed(lambda d: lost(d, i))[i], ("E10", kind, "uncertain", ("readback",)))
        self.assertEqual(self.changed(lambda d: (lost(d), self.comments(d).pop()))[0],
                         ("E10", "reply", "uncertain", ("readback",)))

    def test_invalid_reply_timestamp_is_uncertain(self):
        source = person(13, "triage: reject -- already covered", "2026-12-03T00:00:00Z")
        posted = triage(15, "Not applied: already covered\n"
                        "Decision E10: [decision](https://github.com/octo/repo/pull/14#discussion_r13)",
                        "2026-12-03T00:05:00Z", footer=footer())
        document = history([thread(10, source, posted)], runs=[{"id": RUN, "attempt": 1, "head_sha": HEAD, "ref": "refs/heads/feature", "path": TRIAGE_PATH}],
                           publications=[receipt("reply", source=13, action="reject", reason="already covered",
                                                 reply=15)])
        self.assertEqual(effects(document)[0], self.CONFIRMED)
        posted["createdAt"] = "2026-12-03T99:00:00Z"
        self.assertEqual(effects(document)[0], ("E10", "reply", "uncertain", ("observation",)))

    def test_copied_or_mismatched_receipts_never_confirm(self):
        changes = {
            "copied reply": (lambda d: d["history"]["publications"][0].update(reply=12), "readback"),
            "other thread": (lambda d: d["history"]["publications"][0].update(thread="PRRT_30"), "receipt"),
            "attempt": (lambda d: d["history"]["publications"][0].update(attempt=2), "receipt"),
            "reason": (lambda d: d["history"]["publications"][0].update(reason="because"), "receipt"),
            "action": (lambda d: d["history"]["publications"][0].update(action="reject"), "receipt"),
            "conflict": (lambda d: d["history"]["publications"][0].update(readback="absent"), "readback"),
            "other run": (lambda d: self.comments(d)[-1].update(body=published(15, run=41)["body"]), "receipt"),
        }
        for name, (change, missing) in changes.items():
            with self.subTest(name):
                self.assertEqual(self.changed(change)[0], ("E10", "reply", "uncertain", (missing,)))

    def test_optional_receipt_fields_are_omitted_or_well_typed(self):
        """E5022187053: an omitted reason or reply is not a present null or non-string; neither matches."""
        absent = ("E10", "resolution", "absent", ())
        for field, value in (("reason", ""), ("reply", 15)):
            with self.subTest(field=field, value=value):
                document = interrupted()
                document["history"]["publications"][0][field] = value
                self.assertEqual(effects(document), [self.CONFIRMED, absent])
        document = interrupted()
        del document["history"]["publications"][0]["reply"]
        self.assertEqual(effects(document), [self.CONFIRMED, absent])
        malformed = {"reason": (None, 0, False, [], {}, [""]), "reply": (None, 0, -1, True, "15", 15.0, [15])}
        for field, values in malformed.items():
            for value in values:
                for i, kind in enumerate(("reply", "resolution")):
                    with self.subTest(field=field, value=value, kind=kind):
                        document = interrupted()
                        document["history"]["publications"][i][field] = value
                        found = report.effects(report.load(document))
                        self.assertEqual((found[i].kind, found[i].state, found[i].blocking, found[i].missing),
                                         (kind, "uncertain", True, ("receipt",)))
                        self.assertNotIn("reply", found[i].links)
                with self.subTest(field=field, value=value, copy="beside an omitted field"):
                    # A copy that adds the field is its own receipt, never folded into the omitted one.
                    document = interrupted()
                    receipts = document["history"]["publications"]
                    receipts.append(dict(receipts[1], **{field: value}))
                    self.assertEqual(effects(document)[1], ("E10", "resolution", "uncertain", ("receipt",)))

    def test_reject_receipt_reason_must_be_the_recorded_string(self):
        """E5022187053: a dismissal receipt matches only the exact recorded reason, never a coerced one."""
        source = person(13, "triage: reject -- already covered", "2026-12-03T00:00:00Z")
        posted = triage(15, "Not applied: already covered\n"
                        "Decision E10: [decision](https://github.com/octo/repo/pull/14#discussion_r13)",
                        "2026-12-03T00:05:00Z", footer=footer())
        runs = [{"id": RUN, "attempt": 1, "head_sha": HEAD, "ref": "refs/heads/feature", "path": TRIAGE_PATH}]
        for value in ("already covered", "omitted", None, "", " already covered", ["already covered"], 0):
            with self.subTest(reason=value):
                published_receipt = receipt("reply", source=13, action="reject", reason=value, reply=15)
                if value == "omitted":
                    del published_receipt["reason"]
                document = history([thread(10, source, posted)], runs=runs, publications=[published_receipt])
                expected = (self.CONFIRMED if value == "already covered"
                            else ("E10", "reply", "uncertain", ("receipt",)))
                self.assertEqual(effects(document)[0], expected)

    def test_required_receipt_fields_are_never_coerced(self):
        """E5022187053 (adjacent fields): a missing or null required field never matches; a missing or
        mistyped identity field is misshapen input (exit 2)."""
        for field in ("thread", "action", "run", "attempt", "outcome", "readback"):
            for change in ("missing", None, "", 0):
                with self.subTest(field=field, change=change):
                    document = interrupted()
                    record = document["history"]["publications"][0]
                    if change == "missing":
                        del record[field]
                    else:
                        record[field] = change
                    self.assertEqual(effects(document)[0], ("E10", "reply", "uncertain", ("receipt",)))
        for field in ("kind", "source", "root", "revision"):
            for change in ("missing", None, "", 0):
                with self.subTest(field=field, change=change):
                    document = interrupted()
                    record = document["history"]["publications"][0]
                    if change == "missing":
                        del record[field]
                    else:
                        record[field] = change
                    stdout, stderr = io.StringIO(), io.StringIO()
                    self.assertEqual(report.main(io.BytesIO(json.dumps(document).encode()), stdout, stderr), 2)
                    self.assertEqual(stdout.getvalue(), "")

    def test_receipt_must_match_the_reply_and_run_together(self):
        document = interrupted()
        self.comments(document)[-1] = published(16, run=41)
        document["history"]["runs"].append(dict(document["history"]["runs"][-1], id=41))
        publication = document["history"]["publications"][0]
        publication.update(run=41)
        self.assertEqual(effects(document)[0], ("E10", "reply", "uncertain", ("readback",)))

        publication.update(reply=16)
        reply = report.effects(report.load(document))[0]
        self.assertEqual(reply.state, "confirmed")
        self.assertEqual(reply.links["reply"], "https://github.com/octo/repo/pull/14#discussion_r16")

    def test_each_reply_claim_needs_a_matching_observation_even_without_a_reply_id(self):
        for outcome in ("success", "failure"):
            with self.subTest(outcome=outcome):
                document = interrupted()
                history = document["history"]
                history["runs"].append(dict(history["runs"][-1], id=41))
                second = receipt("reply", run=41, outcome=outcome)
                history["publications"].insert(0, second)
                reply, resolution = report.effects(report.load(document))
                self.assertEqual((reply.state, reply.blocking), ("uncertain", True))
                self.assertNotIn("reply", reply.links)
                self.assertEqual(resolution.state, "absent")
                second.update(outcome="failure", readback="absent")
                self.assertEqual(effects(document)[0], self.CONFIRMED)

    def test_each_resolution_claim_needs_its_own_transition(self):
        document = interrupted()
        self.resolve(document)
        history = document["history"]
        history["runs"].append(dict(history["runs"][-1], id=41))
        second = receipt("resolution", run=41)
        history["publications"].insert(0, second)
        self.assertEqual(effects(document), [self.CONFIRMED, ("E10", "resolution", "uncertain", ("transition",))])

        history["timeline"].append(dict(history["timeline"][-1], run=41))
        self.assertEqual(effects(document), [self.CONFIRMED, ("E10", "resolution", "confirmed", ())])

        history["timeline"].pop()
        second.update(outcome="failure", readback="absent")
        self.assertEqual(effects(document), [self.CONFIRMED, ("E10", "resolution", "confirmed", ())])

        # E5031481947: an attempt whose own receipt reports no write contradicts its observed transition,
        # even beside another attempt's matched success.
        history["timeline"].append(dict(history["timeline"][-1], run=41))
        for outcome, readback in (("failure", "absent"), ("lost", "absent"), ("failure", "lost")):
            with self.subTest(outcome=outcome, readback=readback):
                second.update(outcome=outcome, readback=readback)
                resolution = report.effects(report.load(document))[1]
                self.assertEqual((resolution.kind, resolution.state, resolution.blocking, resolution.missing),
                                 ("resolution", "uncertain", True, ("readback",) if readback == "lost"
                                  else ("transition",)))
        second.update(outcome="success", readback="confirmed")
        self.assertEqual(effects(document), [self.CONFIRMED, ("E10", "resolution", "confirmed", ())])

        # The other direction: a transition from an attempt without its own receipt is unattributed.
        history["publications"].remove(second)
        self.assertEqual(effects(document), [self.CONFIRMED, ("E10", "resolution", "uncertain", ("receipt",))])

    def test_a_failed_attempt_with_its_own_transition_never_confirms(self):
        """E5031481947: with no other attempt, a failure receipt and its observed transition stay uncertain."""
        document = interrupted()
        self.resolve(document)
        history = document["history"]
        for outcome, readback in (("failure", "absent"), ("lost", "absent")):
            with self.subTest(outcome=outcome):
                history["publications"][1].update(outcome=outcome, readback=readback)
                resolution = report.effects(report.load(document))[1]
                self.assertEqual((resolution.state, resolution.blocking, resolution.missing),
                                 ("uncertain", True, ("transition",)))

    def test_resolution_needs_the_instructions_proof_without_reply_readback(self):
        """E5032509262: a matched success receipt and transition confirm nothing without exact-head proof."""
        def unreplied():
            document = interrupted()
            self.resolve(document)
            self.comments(document).pop()  # No reply readback: the resolution stands on its own evidence.
            document["history"]["publications"].pop(0)
            return document
        self.assertEqual(effects(unreplied()), [("E10", "reply", "absent", ()), ("E10", "resolution", "confirmed", ())])
        for name, change, missing in (
            ("no verdict", lambda h: h["threads"][0]["comments"].pop(2), "proof"),
            ("edited verdict", lambda h: h["threads"][0]["comments"][2].update(lastEditedAt="2026-12-02T00:00:00Z"),
             "proof"),
            ("failed run", lambda h: h["runs"][0].update(conclusion="failure"), "proof"),
            ("failed job", lambda h: h["jobs"][0].update(conclusion="failure"), "proof"),
            ("unlanded commit", lambda h: h["threads"][0]["comments"][2].update(
                body=h["threads"][0]["comments"][2]["body"].replace(FIX, "d" * 40)), "proof"),
        ):
            with self.subTest(name=name):
                document = unreplied()
                change(document["history"])
                self.assertEqual(effects(document)[1], ("E10", "resolution", "uncertain", (missing,)))
        document = unreplied()
        document["coverage"]["jobs"] = "timeout"  # Proof history the effect sources don't cover.
        self.assertEqual(effects(document)[1], ("E10", "resolution", "uncertain", ("history",)))

    def test_rejected_resolution_needs_the_recorded_reason(self):
        """E5032509262: a reject confirms its resolution only with an explicit reason."""
        def rejected(reason):
            recorded = thread(10, person(13, "triage: reject" + (f" -- {reason}" if reason else ""),
                                         "2026-12-03T00:00:00Z"))
            recorded.update(isResolved=True, resolvedBy=dict(BOT))
            publication = receipt("resolution", source=13, action="reject")
            if reason:
                publication["reason"] = reason
            return history([recorded], runs=[{"id": RUN, "attempt": 1, "head_sha": HEAD,
                                              "ref": "refs/heads/feature", "path": TRIAGE_PATH}],
                           timeline=[{"event": "review_thread_resolution", "source": 13, "root": 10,
                                      "thread": "PRRT_10", "revision": HEAD, "run": RUN, "attempt": 1,
                                      "before": False, "after": True}],
                           publications=[publication])
        self.assertEqual(effects(rejected("already covered"))[1], ("E10", "resolution", "confirmed", ()))
        missing = rejected("")
        self.assertEqual(classified(missing), [("E10", "outstanding", "missing_reason")])
        self.assertEqual(effects(missing)[1], ("E10", "resolution", "uncertain", ("reason",)))

    def test_published_fix_and_checks_must_match_the_prior_verdict(self):
        for original, replacement in ((FIX, OLD), ("/runs/7/attempts/1", "/runs/8/attempts/2")):
            with self.subTest(original=original):
                def mismatch(document):
                    comment = self.comments(document)[-1]
                    comment["body"] = comment["body"].replace(original, replacement)
                self.assertEqual(self.changed(mismatch)[0], ("E10", "reply", "uncertain", ("observation",)))

        def conflicting_reply(document):
            reply = published(16)
            reply["body"] = reply["body"].replace(FIX, OLD)
            self.comments(document).append(reply)
        self.assertEqual(self.changed(conflicting_reply)[0], ("E10", "reply", "uncertain", ("observation",)))

    def test_published_reply_needs_the_whole_canonical_proof_lines(self):
        """E5032780914, E5032780969: a reply with extra text around its SHA or checks URL confirms nothing."""
        link = "[checks](https://github.com/octo/repo/actions/runs/7/attempts/1)"
        for before, after in ((f"Applied in `{FIX}`.", f"Applied in unrelated `{FIX}`."),
                              (link, link.replace("[checks](", "forged text ("))):
            with self.subTest(after=after):
                def forged(document):
                    comment = self.comments(document)[-1]
                    comment["body"] = comment["body"].replace(before, after)
                self.assertEqual(self.changed(forged)[0], ("E10", "reply", "uncertain", ("observation",)))

    def test_published_reply_needs_exactly_one_applied_line(self):
        """E5032965555: a reply whose valid Applied in line is followed by another confirms nothing."""
        applied = f"Applied in `{FIX}`."
        self.assertEqual(self.changed(lambda document: None)[0], self.CONFIRMED)
        for line in (f"Applied in `{OLD}`.", applied, f"  Applied in `{OLD}`.", f"applied in `{OLD}`."):
            with self.subTest(line=line):
                def ambiguous(document):
                    comment = self.comments(document)[-1]
                    comment["body"] = comment["body"].replace(applied, f"{applied}\n{line}")
                self.assertEqual(self.changed(ambiguous)[0], ("E10", "reply", "uncertain", ("observation",)))

    def test_lost_write_with_absent_readback_never_proves_absence(self):
        """E5032965680: a lost write leaves its result unknown, so an absent readback alone is not absence."""
        def readings(document):
            return [(e.kind, e.state, e.blocking, e.missing, "reply" in e.links)
                    for e in report.effects(report.load(document))]

        def unreplied(*publications):
            document = interrupted()
            self.comments(document).pop()
            document["history"]["publications"] = list(publications)
            return document
        absent = {"reply": ("reply", "absent", False, (), False),
                  "resolution": ("resolution", "absent", False, (), False)}
        lost = {kind: (kind, "uncertain", True, ("readback",), False) for kind in absent}
        failed = {kind: receipt(kind, outcome="failure", readback="absent") for kind in absent}
        # Genuine absence controls: no receipt, or a failed write with an absent readback.
        self.assertEqual(readings(unreplied()), list(absent.values()))
        self.assertEqual(readings(unreplied(*failed.values())), list(absent.values()))
        for kind in absent:
            others = [failed[other] for other in absent if other != kind]
            with self.subTest(kind=kind, case="lost write alone"):
                found = readings(unreplied(receipt(kind, outcome="lost", readback="absent"), *others))
                self.assertIn(lost[kind], found)
                self.assertTrue(all(row == absent[row[0]] for row in found if row[0] != kind))
            with self.subTest(kind=kind, case="beside a failed attempt"):
                document = unreplied(failed[kind], receipt(kind, run=41, outcome="lost", readback="absent"), *others)
                document["history"]["runs"].append(dict(document["history"]["runs"][-1], id=41))
                self.assertIn(lost[kind], readings(document))
        # A lost write beside another attempt's confirmed reply does not undo that reply.
        document = interrupted()
        document["history"]["runs"].append(dict(document["history"]["runs"][-1], id=41))
        document["history"]["publications"].append(receipt("reply", run=41, outcome="lost", readback="absent"))
        self.assertEqual(effects(document)[0], self.CONFIRMED)

    def test_unreceipted_disposition_with_conflicting_head_is_uncertain(self):
        def unreceipted(document, body):
            self.comments(document)[-1]["body"] = body
            document["history"]["publications"].clear()

        wrong_head = published(15)["body"].replace(HEAD[:12], OLD[:12])
        self.assertEqual(self.changed(lambda d: unreceipted(d, wrong_head))[0],
                         ("E10", "reply", "uncertain", ("observation",)))
        handoff = published(15)["body"].replace(f"Applied in `{FIX}`.", "🙋 **Escalated:** blocked")
        self.assertEqual(self.changed(lambda d: unreceipted(d, handoff))[0], ("E10", "reply", "absent", ()))

    def test_published_dismissal_must_match_the_original_reason(self):
        source = person(13, "triage: reject -- already covered", "2026-12-03T00:00:00Z")
        link = "Decision E10: [decision](https://github.com/octo/repo/pull/14#discussion_r13)"
        for reason, expected in (("already covered", "confirmed"), ("no longer relevant", "uncertain")):
            with self.subTest(reason=reason):
                posted = triage(15, f"Not applied: {reason}\n{link}", "2026-12-03T00:05:00Z", footer=footer())
                document = history([thread(10, source, posted)], runs=[{"id": RUN, "attempt": 1, "head_sha": HEAD, "ref": "refs/heads/feature", "path": TRIAGE_PATH}],
                                   publications=[receipt("reply", source=13, action="reject", reason="already covered",
                                                         reply=15)])
                self.assertEqual(effects(document)[0][2], expected)

    def test_grouped_reply_requires_matching_action_actor_and_source(self):
        for action in ("apply", "resolve", "reject"):
            document = interrupted()
            timeline = document["history"]["timeline"]
            original = self.comments(document)[-1]["body"]
            body = original.replace("resolve by", f"{action} by")
            timeline[1]["body"] = timeline[1]["body"].replace("resolve", action)
            receipts = document["history"]["publications"]
            for record in receipts:
                record["action"] = action
            if action == "reject":
                timeline[1]["body"] += " -- already covered"
                for record in receipts:
                    record["reason"] = "already covered"
                body = "Not applied: already covered\n" + body[body.index("Decision E10:"):]
            self.comments(document)[-1]["body"] = body
            self.assertEqual(effects(document)[0], self.CONFIRMED)
            for before, after in ((f"{action} by", "apply by" if action != "apply" else "resolve by"),
                                  ("`maintainer`", "`other`"), ("issuecomment-901", "issuecomment-902")):
                with self.subTest(action=action, field=before):
                    self.comments(document)[-1]["body"] = body.replace(before, after)
                    self.assertEqual(effects(document)[0], ("E10", "reply", "uncertain", ("observation",)))

    def test_unproven_inline_apply_keeps_its_visible_reply_effect(self):
        document = acknowledged((10,), grouped=False)
        comments = self.comments(document)
        del comments[2]  # No finding-specific proof verdict.
        posted = published(15)
        posted["body"] = posted["body"].replace(
            "resolve by `maintainer` ([source](https://github.com/octo/repo/pull/14#issuecomment-901))",
            "[decision](https://github.com/octo/repo/pull/14#discussion_r13)")
        comments.append(posted)
        # E5037395732: the reply answers the decision, which keeps its effect through the original source.
        self.assertEqual(classified(document), [])
        result = report.render(report.load(document))
        reply = next(e for e in result["effects"] if e["kind"] == "reply")
        self.assertNotIn("item", reply)
        self.assertEqual((reply["state"], reply["blocking"], reply["missing"]), ("uncertain", True, ["observation"]))
        self.assertTrue(reply["links"]["instruction"].endswith("#discussion_r13"))

    def test_mismatched_source_is_its_own_uncertain_effect(self):
        found = self.changed(lambda d: d["history"]["publications"][0].update(source=999))
        # E5037755373: no response identifies source 999, so its readings miss the source, not a receipt.
        self.assertEqual(found, [("E10", "reply", "uncertain", ("receipt",)), ("E10", "resolution", "absent", ()),
                                 ("E10", "reply", "uncertain", ("source",)),
                                 ("E10", "resolution", "uncertain", ("source",))])

    def test_untrusted_replies_are_not_observations(self):
        changes = {
            "wrong bot": lambda d: self.comments(d)[-1].update(author={"__typename": "Bot", "login": "other[bot]"}),
            "forged footer": lambda d: self.comments(d)[-1].update(
                body=self.comments(d)[-1]["body"].replace("sdd-review-triage", "sdd-spec-review")),
            "edited": lambda d: self.comments(d)[-1].update(lastEditedAt="2026-12-03T01:00:00Z"),
            "minimized": lambda d: self.comments(d)[-1].update(isMinimized=True),
            "before instruction": lambda d: self.comments(d)[-1].update(createdAt="2026-12-02T23:00:00Z"),
            "unattributed": lambda d: self.comments(d)[-1].update(
                body=self.comments(d)[-1]["body"].replace("issuecomment-901", "issuecomment-902")),
        }
        for name, change in changes.items():
            with self.subTest(name):
                self.assertEqual(self.changed(change)[0], ("E10", "reply", "uncertain", ("observation",)))

    def test_untrusted_attributed_reply_is_never_evidence_of_absence(self):
        def unreceipted(change):
            return lambda d: (change(d), d["history"]["publications"].clear())
        changes = {
            "wrong bot": lambda d: self.comments(d)[-1].update(author={"__typename": "Bot", "login": "other[bot]"}),
            "missing author": lambda d: self.comments(d)[-1].update(author={}),
            "forged footer": lambda d: self.comments(d)[-1].update(
                body=self.comments(d)[-1]["body"].replace("sdd-review-triage", "sdd-spec-review")),
            "no run": lambda d: self.comments(d)[-1].update(
                body=re.sub(r"run: \S+", "", self.comments(d)[-1]["body"])),
            "edited": lambda d: self.comments(d)[-1].update(lastEditedAt="2026-12-03T01:00:00Z"),
            "minimized": lambda d: self.comments(d)[-1].update(isMinimized=True),
            "no timestamp": lambda d: self.comments(d)[-1].pop("createdAt"),
            "unreadable body": lambda d: self.comments(d)[-1].update(body=None),
        }
        for name, change in changes.items():
            with self.subTest(name):
                self.assertEqual(self.changed(unreceipted(change)),
                                 [("E10", "reply", "uncertain", ("observation",)), ("E10", "resolution", "absent", ())])
        # Replies that cannot belong to this instruction remain absent.
        unrelated = {
            "before instruction": lambda d: self.comments(d)[-1].update(createdAt="2026-12-02T23:00:00Z"),
            "unattributed": lambda d: self.comments(d)[-1].update(
                body=re.sub(r"^Decision .*\n", "", self.comments(d)[-1]["body"], flags=re.M)),
        }
        for name, change in unrelated.items():
            with self.subTest(name):
                self.assertEqual(self.changed(unreceipted(change)),
                                 [("E10", "reply", "absent", ()), ("E10", "resolution", "absent", ())])

    def test_footer_needs_exactly_one_run_declaration(self):
        """E5036905250: the final footer declares exactly one run, as this repository's run URL."""
        url = f"https://github.com/octo/repo/actions/runs/{RUN}"
        declared = f"run: {url} -->"

        def declare(text, after=""):
            def change(document):
                body = self.comments(document)[-1]["body"]
                self.assertIn(declared, body)
                self.comments(document)[-1]["body"] = body.replace(declared, text + " -->") + after
            return change

        def rows(document):
            return [(e["kind"], e["state"], e["revision"], "reply" in e["links"])
                    for e in report.render(report.load(document))["effects"]]
        ambiguous = {
            "bare after": f"run: {url}, run: 41", "bare before": f"run: 41, run: {url}",
            "malformed after": f"run: {url}, run: runs/41", "malformed before": f"run: x41, run: {url}",
            "empty after": f"run: {url}, run:", "empty before": f"run:, run: {url}",
            "repeated": f"run: {url}, run: {url}",
            "other repository": f"run: https://github.com/other/repo/actions/runs/41, run: {url}",
            "attempt URL": f"run: {url}/attempts/1", "bare only": f"run: {RUN}",
        }
        for name, text in ambiguous.items():
            for receipts in (True, False):
                for recorded in (False, True):
                    with self.subTest(name, receipts=receipts, recorded=recorded):
                        document = interrupted()
                        declare(text)(document)
                        if not receipts:
                            document["history"]["publications"].clear()
                        if recorded:  # The other declared run is on record at an earlier revision.
                            document["history"]["runs"].append(
                                {"id": 41, "attempt": 1, "head_sha": OLD, "ref": "refs/heads/feature",
                                 "path": TRIAGE_PATH, "status": "completed", "conclusion": "success"})
                        found = effects(document)
                        self.assertEqual(found[0], ("E10", "reply", "uncertain", ("observation",)))
                        if not receipts:  # Never evidence of absence either.
                            self.assertEqual(found, [("E10", "reply", "uncertain", ("observation",)),
                                                     ("E10", "resolution", "absent", ())])
                        # Neither the observed reply nor its history earns credit or a reply link.
                        self.assertFalse(any(state == "confirmed" or link for _, state, _, link in rows(document)))
        # Valid controls: one declaration in the final footer; text outside it is not part of it.
        controls = {
            "unchanged": declare(declared[:-4]),
            "text after footer": declare(declared[:-4], after=f"\n\nrun: 41, run: {url}"),
            "text before footer": lambda d: self.comments(d)[-1].update(body=self.comments(d)[-1]["body"].replace(
                "\n\n<!-- gh-aw", "\n\nSee run: 41 and run: x.\n\n<!-- gh-aw")),
            "earlier footer": lambda d: self.comments(d)[-1].update(body=self.comments(d)[-1]["body"].replace(
                "\n\n<!-- gh-aw", "\n\n<!-- gh-aw-agentic-workflow: other, run: 41 -->\n\n<!-- gh-aw")),
        }
        for name, change in controls.items():
            with self.subTest(name):
                self.assertEqual(self.changed(change)[0], self.CONFIRMED)

    def test_reply_identifiers_never_authorize_absence_or_confirmation(self):
        """E5037110592: a reply receipt's reply ID must fit its readback and name the observed reply."""
        new = "e" * 40

        def rows(document, moved):
            if moved:  # The same readings, kept as history after the branch moves.
                document["head"] = new
                document["history"]["commits"].append({"sha": new, "pushed_at": "2026-12-04T00:00:00Z"})
            return [(e["kind"], e["state"], e["blocking"], tuple(e["missing"]), e["current"], "reply" in e["links"])
                    for e in report.render(report.load(document))["effects"]]

        def before(**reply):  # The reply was never posted; the failed write recorded an absent readback.
            document = interrupted()
            self.comments(document).pop()
            failed = {"outcome": "failure", "readback": "absent", **reply}
            document["history"]["publications"] = [receipt("reply", **failed),
                                                   receipt("resolution", outcome="failure", readback="absent")]
            return document

        def claimed(reply):  # The confirmed reply's own receipt names another comment.
            document = interrupted()
            document["history"]["publications"][0]["reply"] = reply
            return document

        def second(**fields):  # Another recorded attempt beside the confirmed reply's own receipt.
            document = interrupted()
            document["history"]["runs"].append(dict(document["history"]["runs"][-1], id=41))
            document["history"]["publications"].append(dict(document["history"]["publications"][0], run=41,
                                                            **fields))
            return document

        uncertain = ("uncertain", True)
        cases = {
            # Contradictory: an absent readback naming a reply, recorded or not.
            "absent names an unknown reply": (lambda: before(reply=999), "readback"),
            "absent names the verdict": (lambda: before(reply=12), "readback"),
            "absent names the root": (lambda: before(reply=10), "readback"),
            "absent names the reply": (lambda: second(outcome="failure", readback="absent"), "readback"),
            "lost names a reply": (lambda: before(reply=999, outcome="lost", readback="lost"), "readback"),
            # Mismatched or the wrong kind of comment: a claimed receipt naming anything but the observed reply.
            **{f"claimed names {name}": (lambda reply=reply: claimed(reply), "readback")
               for name, reply in (("an unknown reply", 999), ("the verdict", 12), ("the root", 10))},
            "second attempt names another reply": (lambda: second(reply=16), "receipt"),
        }
        for name, (build, missing) in cases.items():
            for moved in (False, True):
                with self.subTest(name, moved=moved):
                    # Blocking, never confirmed or absent, with no reply link, current only while the head holds.
                    self.assertEqual(rows(build(), moved)[0], ("reply", *uncertain, (missing,), not moved, False))
        # Valid controls: a matching reply confirms, and a failed write without a reply ID reads absent.
        controls = {
            "confirmed": (interrupted, [("reply", "confirmed", False, (), True),
                                        ("resolution", "absent", False, (), False)]),
            "omitted reply": (lambda: (d := interrupted(), d["history"]["publications"][0].pop("reply"))[0],
                              [("reply", "confirmed", False, (), True), ("resolution", "absent", False, (), False)]),
            "genuine absence": (before, [("reply", "absent", False, (), False),
                                         ("resolution", "absent", False, (), False)]),
            "confirmed resolution": (lambda: (d := interrupted(), self.resolve(d))[0],
                                     [("reply", "confirmed", False, (), True),
                                      ("resolution", "confirmed", False, (), False)]),
            # Settled independence: a resolution receipt may record the reply it followed.
            "resolution names its reply": (lambda: (d := interrupted(), d["history"]["publications"][1]
                                                    .update(reply=15))[0],
                                           [("reply", "confirmed", False, (), True),
                                            ("resolution", "absent", False, (), False)]),
        }
        for name, (build, expected) in controls.items():
            for moved in (False, True):
                with self.subTest(name, moved=moved):
                    self.assertEqual([(kind, state, blocking, missing, link)
                                      for kind, state, blocking, missing, _, link in rows(build(), moved)], expected)

    def test_attributed_reply_tied_with_instruction_is_uncertain(self):
        document = interrupted()
        self.comments(document)[-1]["createdAt"] = document["history"]["timeline"][1]["created_at"]
        self.assertEqual(effects(document)[0], ("E10", "reply", "uncertain", ("observation",)))

        document["history"]["publications"].clear()
        self.assertEqual(effects(document)[0], ("E10", "reply", "uncertain", ("observation",)))
        del self.comments(document)[2]  # No proof to create an effect independently of the visible reply.
        self.assertEqual(classified(document), [("E10", "reconfirmation_required", "stale")])
        self.assertEqual(effects(document)[0], ("E10", "reply", "uncertain", ("observation",)))

    def test_closure_alone_never_confirms_resolution(self):
        def closed(by):
            return lambda d: d["history"]["threads"][0].update(isResolved=True, resolvedBy=by)
        self.assertEqual(self.changed(closed({"__typename": "User", "login": "maintainer"}))[1],
                         ("E10", "resolution", "uncertain", ("transition",)))
        self.assertEqual(self.changed(closed(None))[1], ("E10", "resolution", "uncertain", ("transition",)))
        self.assertEqual(self.changed(lambda d: (closed(dict(BOT))(d), d["history"]["publications"].pop()))[1],
                         ("E10", "resolution", "uncertain", ("receipt",)))

    def test_unrecognized_resolver_never_reports_uninspected_zero_readbacks(self):
        """E5036220695: without a recognized resolver the transitions are still read and counted."""
        transition = {"event": "review_thread_resolution", "source": 901, "root": 10, "thread": "PRRT_10",
                      "revision": HEAD, "run": RUN, "attempt": 1, "before": False, "after": True}
        resolvers = {"omitted": ..., "null": None, "user": {"__typename": "User", "login": "maintainer"},
                     "other bot": {"__typename": "Bot", "login": "dependabot"}, "mistyped": "github-actions"}
        for name, resolver in resolvers.items():
            for observed in (0, 1):
                with self.subTest(resolver=name, observed=observed):
                    document = interrupted()
                    state = document["history"]["threads"][0]
                    state["isResolved"] = True
                    if resolver is not ...:
                        state["resolvedBy"] = resolver
                    document["history"]["timeline"].extend([transition] * observed)
                    resolution = report.effects(report.load(document))[1]
                    self.assertEqual((resolution.state, resolution.blocking, resolution.missing),
                                     ("uncertain", True, ("transition",)))
                    # A matching transition counts once; with complete history and none recorded, zero is proven.
                    self.assertEqual(dict(resolution.observations), {"receipts": 1, "readbacks": observed})
        document = interrupted()
        document["history"]["threads"][0]["isResolved"] = True
        document["history"]["timeline"].append(transition)
        document["coverage"]["timeline"] = "missing_page"
        resolution = report.effects(report.load(document))[1]
        self.assertEqual(dict(resolution.observations), {"receipts": None, "readbacks": None})  # Unknown, not 0.

    @staticmethod
    def inline_reply(cid, source=901, at="2026-12-03T00:06:00Z"):
        url = f"https://github.com/octo/repo/pull/14#discussion_r{source}"
        return triage(cid, f"Applied in `{FIX}`.\nEvidence: passed at `{HEAD[:12]}`: "
                           f"[checks](https://github.com/octo/repo/actions/runs/7/attempts/1)\n\n"
                           + report.triage_decisions.recheck_line(10, url), at, footer=footer())

    @staticmethod
    def readings(document):
        return [(e.kind, e.state, e.blocking, e.missing, dict(e.observations), e.links.get("instruction"),
                 e.links.get("reply")) for e in report.effects(report.load(document))]

    def test_inline_and_grouped_sources_sharing_a_numeric_id_never_overwrite_each_other(self):
        """E5036220704: receipts and transitions name only the numeric ID, so at one target and revision an
        inline and a grouped source stay separate, blocking and uncredited, whichever reply comes last."""
        pr = "https://github.com/octo/repo/pull/14"
        unknown = {"receipts": None, "readbacks": None}
        expected = [(kind, "uncertain", True, ("source",), unknown, f"{pr}#{anchor}901", None)
                    for anchor in ("discussion_r", "issuecomment-") for kind in ("reply", "resolution")]
        for replies in ((15,), (16,), (15, 16), (16, 15), ()):
            for resolved in (False, True):
                with self.subTest(replies=replies, resolved=resolved):
                    document = interrupted()
                    comments = self.comments(document)
                    grouped = comments.pop()
                    comments.insert(3, person(901, "triage: apply", "2026-12-02T12:00:00Z"))
                    posted = {15: grouped, 16: self.inline_reply(16)}
                    comments.extend(posted[cid] for cid in replies)
                    # Receipts that could only fit the inline instruction's action stay unbound too.
                    document["history"]["publications"] = [
                        receipt("reply", reply=16, action="apply"),
                        receipt("resolution", action="apply", outcome="failure", readback="absent")]
                    if resolved:
                        self.resolve(document)
                    self.assertEqual(self.readings(document), expected)
                    items = [row.get("item") for row in report.render(report.load(document))["effects"]]
                    if replies:  # E5037395732: a later triage reply answers the inline decision; no current item.
                        self.assertTrue(items[0] is None is items[1] and items[2] == items[3] is not None)
                    else:
                        self.assertTrue(items[0] == items[1] != items[2] == items[3] and None not in items)

    def test_one_numeric_id_at_another_revision_keeps_each_source_reading(self):
        """E5036220704 control: an inline source at another revision never replaces the grouped source.
        E5037395732: the later triage replies answer the inline decision, so only its own receipt keeps it as a
        target, and its original source still identifies it."""
        pr = "https://github.com/octo/repo/pull/14"
        document = interrupted()
        self.comments(document).insert(3, person(901, "triage: apply", "2026-12-01T11:00:00Z"))
        grouped = self.readings(interrupted())
        self.assertEqual(grouped[0][:4] + grouped[1][:4],
                         ("reply", "confirmed", False, ()) + ("resolution", "absent", False, ()))
        self.assertEqual(self.readings(document), grouped)
        document["history"]["publications"].append(
            receipt("resolution", revision=FIX, action="apply", outcome="failure", readback="absent"))
        self.assertEqual(self.readings(document),
                         [*grouped,
                          ("reply", "absent", False, (), {"receipts": 0, "readbacks": 0}, f"{pr}#discussion_r901", None),
                          ("resolution", "uncertain", True, ("receipt",), {"receipts": 1, "readbacks": None},
                           f"{pr}#discussion_r901", None)])
        self.assertEqual([e.revision for e in report.effects(report.load(document))], [HEAD, HEAD, FIX, FIX])

    def test_confirmed_resolution_does_not_depend_on_reply_readback(self):
        for reply_id in (None, 15):
            with self.subTest(reply_id=reply_id):
                document = interrupted()
                self.resolve(document)
                self.comments(document).pop()
                if reply_id:  # Without a reply ID the receipt omits the field (E5022187053).
                    document["history"]["publications"][1]["reply"] = reply_id
                found = report.effects(report.load(document))
                self.assertEqual([(e.kind, e.state, e.blocking, e.missing) for e in found],
                                 [("reply", "uncertain", True, ("observation",)),
                                  ("resolution", "confirmed", False, ())])


class EffectReportTest(unittest.TestCase):
    NEW = "e" * 40

    def moved(self, document):
        document["head"] = self.NEW
        document["history"]["commits"].append({"sha": self.NEW, "pushed_at": "2026-12-04T00:00:00Z"})
        return report.render(report.load(document))

    def test_report_links_the_resulting_reply_to_its_item(self):
        result = report.render(report.load(interrupted()))
        self.assertEqual([(e["item"], e["kind"], e["state"], e["current"]) for e in result["effects"]],
                         [(1, "reply", "confirmed", True), (1, "resolution", "absent", True)])
        self.assertEqual(result["effects"][0]["links"], {
            "instruction": "https://github.com/octo/repo/pull/14#issuecomment-901",
            "thread": "https://github.com/octo/repo/pull/14#discussion_r10",
            "reply": "https://github.com/octo/repo/pull/14#discussion_r15"})

    def test_changed_head_keeps_history_without_current_credit(self):
        result = self.moved(interrupted())
        self.assertEqual([(i["state"], i["reason"], i["revision"], i["via"]) for i in result["items"]],
                         [("reconfirmation_required", "stale", HEAD, "grouped")])
        self.assertEqual(result["items"][0]["links"]["instruction"], "https://github.com/octo/repo/pull/14#issuecomment-901")
        self.assertEqual([(e["item"], e["kind"], e["state"], e["revision"], e["current"]) for e in result["effects"]],
                         [(1, "reply", "confirmed", HEAD, False), (1, "resolution", "absent", HEAD, False)])
        self.assertIn("reply", result["effects"][0]["links"])
        self.assertFalse(any(e["revision"] == self.NEW or e["current"] for e in result["effects"]))
        six_moved = self.moved(six())
        self.assertEqual({(e["state"], e["revision"], e["current"]) for e in six_moved["effects"]},
                         {("absent", HEAD, False)})
        self.assertEqual(len(six_moved["effects"]), 12)

    def test_known_reply_from_a_run_at_another_revision_earns_no_current_credit(self):
        """E5032781003: a known reply's recorded run must have tested the instruction's revision."""
        def reading(document):
            return [(e["kind"], e["state"], e["revision"], e["current"], e["missing"], "reply" in e["links"])
                    for e in report.render(report.load(document))["effects"]]
        self.assertEqual(reading(interrupted())[0], ("reply", "confirmed", HEAD, True, [], True))
        for receipts in (True, False):
            for moved in (False, True):
                with self.subTest(receipts=receipts, moved=moved):
                    document = interrupted()
                    recorded = document["history"]
                    recorded["runs"][-1]["head_sha"] = OLD
                    if not receipts:
                        recorded["publications"].clear()
                    if moved:
                        document["head"] = self.NEW
                        recorded["commits"].append({"sha": self.NEW, "pushed_at": "2026-12-04T00:00:00Z"})
                    found = reading(document)
                    self.assertFalse(any(state == "confirmed" or link for _, state, _, _, _, link in found))
                    replies = [row for row in found if row[0] == "reply"]
                    self.assertEqual(replies[0][:4], ("reply", "uncertain", HEAD, not moved))
                    self.assertEqual(replies[0][4], ["receipt"] if receipts else ["observation"])
                    # The reply stays visible as uncertain history at the revision its run tested.
                    self.assertEqual(replies[1], ("reply", "uncertain", OLD, False, ["source", "receipt"], False))
        dismissal = history([thread(10, person(13, "triage: reject -- already covered", "2026-12-03T00:00:00Z"),
                                    triage(15, "Not applied: already covered\n"
                                           "Decision E10: [decision](https://github.com/octo/repo/pull/14#discussion_r13)",
                                           "2026-12-03T00:05:00Z", footer=footer()))],
                            runs=[{"id": RUN, "attempt": 1, "head_sha": OLD, "ref": "refs/heads/feature",
                                   "path": TRIAGE_PATH}],
                            publications=[receipt("reply", source=13, action="reject", reason="already covered",
                                                  reply=15)])
        found = reading(dismissal)
        self.assertEqual([row[:4] for row in found if row[0] == "reply"],
                         [("reply", "uncertain", HEAD, True), ("reply", "uncertain", OLD, False)])
        dismissal["history"]["runs"][0]["head_sha"] = HEAD
        self.assertEqual(reading(dismissal)[0][:2], ("reply", "confirmed"))

    def responded_at_new(self, bound, observed=("reply", "receipts", "transition"), after=None):
        """One grouped resolve written at NEW with exact-head proof and publications there. The index was
        issued at HEAD (unbound) or, when bound, at NEW after the branch moved; `after` moves the head again."""
        document = acknowledged((10,))
        recorded = document["history"]
        target = recorded["threads"][0]
        moved_at, proved_at = (("2026-12-01T20:00:00Z", "2026-12-01T21:00:00Z") if bound
                               else ("2026-12-02T12:00:00Z", "2026-12-02T13:00:00Z"))
        target["comments"].append(verdict(13, at=proved_at, head=self.NEW, run=8))
        recorded["commits"].append({"sha": self.NEW, "pushed_at": moved_at, "parents": [HEAD]})
        recorded["runs"] += [{"id": 8, "attempt": 1, "head_sha": self.NEW, "ref": "refs/heads/feature",
                              "status": "completed", "conclusion": "success"},
                             {"id": RUN, "attempt": 1, "head_sha": self.NEW, "ref": "refs/heads/feature",
                              "path": TRIAGE_PATH, "status": "completed", "conclusion": "success"}]
        recorded["jobs"].append({"run": 8, "attempt": 1, "conclusion": "success", "checkout": "head",
                                 "tested": self.NEW})
        if bound:
            recorded["indexes"] = [record(recorded["threads"], head=self.NEW)]
            recorded["timeline"] = [index(body=recorded["indexes"][0]["rendered"]),
                                    comment(901, f"triage: resolve E10 @{recorded['indexes'][0]['code']}",
                                            "2026-12-03T00:00:00Z")]
        if "reply" in observed:
            reply = published(15, run=RUN)
            reply["body"] = reply["body"].replace(f"`{HEAD[:12]}`", f"`{self.NEW[:12]}`").replace(
                "runs/7/attempts", "runs/8/attempts")
            target["comments"].append(reply)
        if "transition" in observed:
            target.update(isResolved=True, resolvedBy=dict(BOT))
            recorded["timeline"].append({"event": "review_thread_resolution", "source": 901, "root": 10,
                                         "thread": "PRRT_10", "revision": self.NEW, "run": RUN, "attempt": 1,
                                         "before": False, "after": True})
        if "receipts" in observed:
            recorded["publications"] = [receipt("reply", revision=self.NEW, **({"reply": 15} if "reply" in observed
                                                                                  else {})),
                                        receipt("resolution", revision=self.NEW)]
        document["head"] = self.NEW
        if after:
            document["head"] = after
            recorded["commits"].append({"sha": after, "pushed_at": "2026-12-04T00:00:00Z", "parents": [self.NEW]})
        return report.render(report.load(document))

    def test_grouped_response_at_another_head_than_its_index_earns_no_credit(self):
        """E5033385172: a head change between issuance and response leaves the response unbound."""
        link = "https://github.com/octo/repo/pull/14#issuecomment-901"
        later = "f" * 40
        # Controls: bound at NEW, both kinds confirm at the head they were written at, current only there.
        for after in (None, later):
            result = self.responded_at_new(bound=True, after=after)
            self.assertEqual([(e["kind"], e["state"], e["revision"], e["current"]) for e in result["effects"]],
                             [(kind, "confirmed", self.NEW, after is None) for kind in report.KINDS])
            self.assertEqual([(i["state"], i["reason"], i["revision"], i["via"]) for i in result["items"]],
                             [("reconfirmation_required", "stale", self.NEW, "grouped")])
        variants = (("reply", "receipts", "transition"), ("receipts",), ("reply",), ("transition",))
        for observed in variants:
            for after in (None, later):
                with self.subTest(observed=observed, after=after):
                    result = self.responded_at_new(bound=False, observed=observed, after=after)
                    # E5033745228: the response's known revision is shown, but no instruction is reattached.
                    self.assertEqual([(i["entry"], i["state"], i["reason"], i["revision"], i["via"], i["links"])
                                      for i in result["items"]],
                                     [("E10", "reconfirmation_required", "stale", self.NEW, "unknown",
                                       {"instruction": link,
                                        "thread": "https://github.com/octo/repo/pull/14#discussion_r10"})])
                    self.assertTrue(result["effects"])
                    for effect in result["effects"]:
                        self.assertEqual((effect["state"], effect["blocking"], effect["revision"], effect["current"]),
                                         ("uncertain", True, self.NEW, after is None))
                        self.assertEqual(effect["links"].get("instruction"), link)
                        self.assertNotIn("reply", effect["links"])
        # No grouped instruction reaches effect confirmation, and the response's own selection carries none.
        unbound = acknowledged((10,))
        unbound["history"]["commits"].append({"sha": self.NEW, "pushed_at": "2026-12-02T12:00:00Z"})
        unbound["head"] = self.NEW
        self.assertEqual([(s.entry, s.instruction, s.state, s.reason, s.grouped_source) for s in selected(unbound)],
                         [("E10", None, "reconfirmation_required", "stale", 901)])

    def test_unbound_response_revision_is_display_only_for_its_named_targets(self):
        """E5033745228: only the response's own targets show its revision; nothing else changes."""
        document = acknowledged((10, 30))
        recorded = document["history"]
        code = recorded["indexes"][0]["code"]
        recorded["timeline"][1]["body"] = f"triage: resolve E10 @{code}"
        recorded["timeline"].insert(1, comment(899, f"triage: resolve E30 @{code}", "2026-12-02T01:00:00Z",
                                               login="reader"))
        recorded["commits"].append({"sha": self.NEW, "pushed_at": "2026-12-02T12:00:00Z"})
        document["head"] = self.NEW
        loaded = report.load(document)
        self.assertEqual([(s.entry, s.instruction, s.grouped_source, s.display_revision)
                          for s in report.select(loaded)],
                         [("E30", None, None, None), ("E10", None, 901, self.NEW)])
        self.assertEqual([(c.entry, c.state, c.reason, c.revision, c.via) for c in report.classify(loaded)],
                         [("E30", "reconfirmation_required", "stale", None, "unknown"),
                          ("E10", "reconfirmation_required", "stale", self.NEW, "unknown")])
        self.assertFalse(any(e.state == "confirmed" for e in report.effects(loaded)))

    def test_unbound_stale_target_links_its_thread_by_the_issued_node_only(self):
        """E5034162329: a response at another head binds no instruction, yet its index's node still decides."""
        pr = "https://github.com/octo/repo/pull/14"
        for node in ("PRRT_10", "PRRT_99"):
            with self.subTest(node=node):
                document = acknowledged((10, 30))
                recorded = document["history"]
                recorded["timeline"][1]["body"] = f"triage: resolve E10 @{recorded['indexes'][0]['code']}"
                recorded["commits"].append({"sha": self.NEW, "pushed_at": "2026-12-02T12:00:00Z"})
                document["head"] = self.NEW
                recorded["threads"][0]["id"] = node
                loaded = report.load(document)
                self.assertEqual([(s.entry, s.instruction, s.issued_node) for s in report.select(loaded)],
                                 [("E10", None, "PRRT_10")])
                [item] = report.render(loaded)["items"]
                self.assertEqual((item["entry"], item["state"], item["reason"], item["revision"]),
                                 ("E10", "reconfirmation_required", "stale", self.NEW))
                expected = {"instruction": f"{pr}#issuecomment-901"}
                if node == "PRRT_10":
                    expected["thread"] = f"{pr}#discussion_r10"
                self.assertEqual(item["links"], expected)

    def issued_node(self, node, receipt_node=None, moved=False, superseded=False):
        """interrupted() with both effects published and observed. E10's index was issued for node PRRT_10;
        the thread, its reply, receipts and transition are now recorded under `node`."""
        document = interrupted()
        recorded = document["history"]
        recorded["threads"][0].update(id=node, isResolved=True, resolvedBy=dict(BOT))
        recorded["runs"][-1]["conclusion"] = "success"
        recorded["publications"] = [receipt("reply", thread=receipt_node or node, reply=15),
                                    receipt("resolution", thread=receipt_node or node)]
        recorded["timeline"].append({"event": "review_thread_resolution", "source": 901, "root": 10,
                                     "thread": receipt_node or node, "revision": HEAD, "run": RUN, "attempt": 1,
                                     "before": False, "after": True})
        if superseded:
            recorded["timeline"].append(comment(902, "triage: explain why", "2026-12-03T01:00:00Z"))
        if moved:
            return self.moved(document)
        return report.render(report.load(document))

    def test_grouped_effects_keep_the_issued_thread_node(self):
        """E5033745245: a matching root on another node never confirms a grouped reply or resolution."""
        link = "https://github.com/octo/repo/pull/14#issuecomment-901"
        # Control: the issued node, current or as history after a push, confirms both kinds.
        for moved in (False, True):
            result = self.issued_node("PRRT_10", moved=moved)
            self.assertEqual([(e["kind"], e["state"], e["revision"], e["current"], e.get("thread"))
                              for e in result["effects"]],
                             [(kind, "confirmed", HEAD, not moved, 10) for kind in report.KINDS])
            self.assertIn("reply", result["effects"][0]["links"])
            # E5034162329: the issued node verifies the thread link on the item and both effect rows.
            for row in (*result["items"], *result["effects"]):
                self.assertEqual(row["links"]["thread"], "https://github.com/octo/repo/pull/14#discussion_r10")
        for receipt_node in (None, "PRRT_10"):
            for moved in (False, True):
                with self.subTest(receipt_node=receipt_node, moved=moved):
                    result = self.issued_node("PRRT_99", receipt_node=receipt_node, moved=moved)
                    self.assertEqual([(i["entry"], i["state"], i["reason"], i["revision"], i["via"])
                                      for i in result["items"]],
                                     [("E10", "reconfirmation_required", "stale", HEAD, "grouped")])
                    self.assertEqual([(e["kind"], e["state"], e["blocking"], e["revision"], e["current"])
                                      for e in result["effects"]],
                                     [(kind, "uncertain", True, HEAD, not moved) for kind in report.KINDS])
                    for effect in result["effects"]:
                        self.assertNotIn("thread", effect)  # The changed node is no verified identity.
                        self.assertNotIn("reply", effect["links"])
                        self.assertEqual(effect["links"]["instruction"], link)
                    # E5034162329: no thread link by root alone; the instruction link stays.
                    for row in (*result["items"], *result["effects"]):
                        self.assertEqual(row["links"], {"instruction": link})
        # The stale selection keeps the issued node, so proof and both readers look up that thread only.
        document = interrupted()
        document["history"]["threads"][0]["id"] = "PRRT_99"
        [chosen] = selected(document)
        self.assertEqual((chosen.state, chosen.reason, chosen.instruction.thread), ("reconfirmation_required",
                                                                                     "stale", "PRRT_10"))
        # Missing issued context: both nodes stay history without credit.
        for node in ("PRRT_10", "PRRT_99"):
            with self.subTest(node=node, superseded=True):
                result = self.issued_node(node, superseded=True)
                self.assertEqual([(e["kind"], e["state"], e["blocking"], e["missing"]) for e in result["effects"]],
                                 [(kind, "uncertain", True, ["history"]) for kind in report.KINDS])
        # Bound current selections carry their own issued node, target by target.
        self.assertEqual([(s.entry, s.instruction.thread) for s in selected(six())],
                         [(f"E{root}", f"PRRT_{root}") for root in ROOTS])

    def test_attributed_reply_survives_without_source_or_receipt(self):
        for origin in ("known", "missing", "ambiguous"):
            with self.subTest(origin=origin):
                document = interrupted()
                recorded = document["history"]
                recorded["timeline"].pop()  # The original grouped response was not recorded.
                recorded["publications"].clear()
                if origin == "missing":
                    recorded["runs"].pop()
                elif origin == "ambiguous":
                    recorded["runs"].append(dict(recorded["runs"][-1], attempt=2, head_sha=self.NEW))
                result = self.moved(document)
                [reply] = result["effects"]
                self.assertEqual((reply["thread"], reply["kind"], reply["state"], reply["blocking"], reply["current"]),
                                 (10, "reply", "uncertain", True, False))
                self.assertEqual(reply["revision"], HEAD if origin == "known" else None)
                self.assertEqual(reply["missing"], ["source", "receipt"])
                self.assertEqual(reply["links"], {"thread": "https://github.com/octo/repo/pull/14#discussion_r10"})
                self.assertNotIn("item", reply)

    def test_newer_inline_decision_does_not_replace_an_earlier_effect_source(self):
        old = person(13, "triage: reject -- already covered", "2026-12-03T00:00:00Z")
        posted = triage(15, "Not applied: already covered\n"
                        "Decision E10: [decision](https://github.com/octo/repo/pull/14#discussion_r13)",
                        "2026-12-03T00:05:00Z", footer=footer())
        new = person(17, "triage: reject -- another reason", "2026-12-05T00:00:00Z")
        document = history([thread(10, old, posted, new)], runs=[{"id": RUN, "attempt": 1, "head_sha": HEAD, "ref": "refs/heads/feature", "path": TRIAGE_PATH}],
                           publications=[receipt("reply", source=13, action="reject", reason="already covered", reply=15)])
        result = self.moved(document)
        self.assertEqual(len(result["items"]), 1)
        self.assertTrue(result["items"][0]["links"]["instruction"].endswith("#discussion_r17"))
        earlier = next(e for e in result["effects"] if e["kind"] == "reply" and e["revision"] == HEAD)
        self.assertEqual((earlier["state"], earlier["current"]), ("confirmed", False))
        self.assertNotIn("item", earlier)
        self.assertEqual(earlier["links"]["instruction"], "https://github.com/octo/repo/pull/14#discussion_r13")
        self.assertEqual(earlier["links"]["reply"], "https://github.com/octo/repo/pull/14#discussion_r15")

        document["history"]["publications"].clear()
        document["coverage"]["publications"] = "missing_page"
        result = report.render(report.load(document))
        earlier = [e for e in result["effects"] if e["revision"] == HEAD]
        self.assertEqual([(e["kind"], e["state"], e["blocking"], e["current"], e["missing"]) for e in earlier],
                         [(kind, "uncertain", True, False, ["history"]) for kind in ("reply", "resolution")])
        self.assertTrue(all(e["links"]["instruction"].endswith("#discussion_r13") for e in earlier))

    def test_edited_or_minimized_inline_source_never_confirms_its_effects(self):
        """E5021179075: current or historical, a changed inline instruction confirms nothing."""
        def document(change, newer):
            old = person(13, "triage: reject -- already covered", "2026-12-03T00:00:00Z", **change)
            posted = triage(15, "Not applied: already covered\n"
                            "Decision E10: [decision](https://github.com/octo/repo/pull/14#discussion_r13)",
                            "2026-12-03T00:05:00Z", footer=footer())
            later = (person(17, "triage: reject -- another reason", "2026-12-05T00:00:00Z"),) if newer else ()
            return history([thread(10, old, posted, *later)],
                           runs=[{"id": RUN, "attempt": 1, "head_sha": HEAD, "ref": "refs/heads/feature",
                                  "path": TRIAGE_PATH}],
                           publications=[receipt("reply", source=13, action="reject", reason="already covered",
                                                 reply=15)])
        for newer in (False, True):
            readings = report.render(report.load(document({}, newer)))["effects"]
            self.assertIn(("reply", "confirmed"), [(e["kind"], e["state"]) for e in readings])  # Unedited history.
            for change in ({"lastEditedAt": "2026-12-03T02:00:00Z"}, {"isMinimized": True}):
                with self.subTest(change=change, newer=newer):
                    readings = report.render(report.load(document(change, newer)))["effects"]
                    earlier = [e for e in readings if not any(link.endswith("#discussion_r17")
                                                              for link in e["links"].values())]
                    self.assertEqual({(e["kind"], e["state"], e["blocking"]) for e in earlier},
                                     {("reply", "uncertain", True), ("resolution", "uncertain", True)})

    def test_superseded_group_keeps_attributed_reply_without_current_selection(self):
        for with_receipts in (False, True):
            with self.subTest(with_receipts=with_receipts):
                document = interrupted()
                document["history"]["timeline"].append(comment(902, "triage: explain why", "2026-12-03T01:00:00Z"))
                if not with_receipts:
                    document["history"]["publications"].clear()
                result = self.moved(document)
                self.assertEqual(len(result["items"]), 1)
                self.assertEqual(result["items"][0]["state"], "reconfirmation_required")
                reply, resolution = result["effects"]
                for effect, kind in ((reply, "reply"), (resolution, "resolution")):
                    self.assertEqual((effect["kind"], effect["state"], effect["blocking"], effect["current"],
                                      effect["revision"], effect["missing"]),
                                     (kind, "uncertain", True, False, HEAD, ["history"]))
                    self.assertTrue(effect["links"]["instruction"].endswith("#issuecomment-901"))

    def test_superseded_instruction_keeps_transition_without_reply_or_receipt(self):
        cases = ((False, 13, "discussion_r", "PRRT_10"), (True, 901, "issuecomment-", "PRRT_10"),
                 (False, 99, None, "PRRT_10"), (False, 13, "discussion_r", "PRRT_30"),
                 # E5031481961: a missing or malformed node still identifies the candidate, never credit.
                 (False, 13, "discussion_r", "omitted"), (True, 901, "issuecomment-", "omitted"),
                 (False, 13, "discussion_r", None), (False, 13, "discussion_r", 10), (False, 13, "discussion_r", ""))
        for grouped, source, anchor, node in cases:
            with self.subTest(grouped=grouped, source=source, node=node):
                document = acknowledged((10,), grouped=grouped)
                history = document["history"]
                thread = history["threads"][0]
                thread.update(isResolved=True, resolvedBy=dict(BOT))
                thread["comments"].append(person(17, "triage: reject -- another reason", "2026-12-05T00:00:00Z"))
                if grouped:
                    history["timeline"].append(comment(902, "triage: explain why", "2026-12-05T00:00:00Z"))
                history["timeline"].append({"event": "review_thread_resolution", "source": source, "root": 10,
                                            "thread": node, "revision": HEAD, "run": RUN, "attempt": 1,
                                            "before": False, "after": True})
                if node == "omitted":
                    del history["timeline"][-1]["thread"]
                result = self.moved(document)
                [resolution] = [e for e in result["effects"] if e["kind"] == "resolution" and e["revision"] == HEAD]
                self.assertEqual((resolution["state"], resolution["blocking"], resolution["current"]),
                                 ("uncertain", True, False))
                self.assertNotIn("item", resolution)
                expected_link = f"https://github.com/octo/repo/pull/14#{anchor}{source}" if anchor else None
                self.assertEqual(resolution["links"].get("instruction"), expected_link)
                if node != "PRRT_10":
                    self.assertEqual(resolution["missing"], ["history" if grouped else "transition"])

    def test_superseded_rootless_transition_keeps_its_node_identified_thread(self):
        """E5035152189: without a root, a source, revision and a node naming one recorded thread still keep a
        blocking uncertain resolution row, the node identifying the thread for display only, never credit."""
        pr = "https://github.com/octo/repo/pull/14"

        def superseded(grouped, roots=(10,)):
            document = acknowledged(roots, grouped=grouped)
            history = document["history"]
            thread = history["threads"][0]
            thread.update(isResolved=True, resolvedBy=dict(BOT))
            thread["comments"].append(person(17, "triage: reject -- another reason", "2026-12-05T00:00:00Z"))
            for other in history["threads"][1:]:
                other["comments"].pop()  # Only E10 has an instruction.
            if grouped:
                history["timeline"].append(comment(902, "triage: explain why", "2026-12-05T00:00:00Z"))
            return document

        def earlier(document):
            """The rows for the superseded source: the current reject is at the new head."""
            return [e for e in self.moved(document)["effects"] if e["revision"] != self.NEW]

        transition = {"event": "review_thread_resolution", "thread": "PRRT_10", "revision": HEAD,
                      "run": RUN, "attempt": 1, "before": False, "after": True}
        for grouped, source, anchor in ((False, 13, "discussion_r"), (True, 901, "issuecomment-")):
            for root in ("omitted", None, True, 0, "10", "E10"):
                for revision, shown in ((HEAD, HEAD), ("omitted", None), (HEAD[:12], None)):
                    with self.subTest(grouped=grouped, root=root, revision=revision):
                        document = superseded(grouped)
                        observation = {k: v for k, v in {**transition, "source": source, "root": root,
                                                         "revision": revision}.items() if v != "omitted"}
                        document["history"]["timeline"].append(observation)
                        [row] = earlier(document)
                        self.assertEqual((row["kind"], row["state"], row["blocking"], row["current"], row["revision"],
                                          row["missing"], row["observations"], row["thread"]),
                                         ("resolution", "uncertain", True, False, shown, ["transition"],
                                          {"receipts": None, "readbacks": None}, 10))
                        self.assertEqual(row["links"], {"instruction": f"{pr}#{anchor}{source}",
                                                        "thread": f"{pr}#discussion_r10"})
                        self.assertNotIn("item", row)
        rootless = {**transition, "source": 13}
        # Controls, unrelated: a node naming another recorded thread identifies that thread, never E10.
        document = superseded(False, (10, 30))
        document["history"]["timeline"].append({**rootless, "thread": "PRRT_30"})
        [row] = earlier(document)
        self.assertEqual((row["state"], row["thread"], row["links"]),
                         ("uncertain", 30, {"thread": f"{pr}#discussion_r30"}))
        # A valid revision for which the source's instruction was not issued keeps no instruction link.
        document = superseded(False)
        document["history"]["timeline"].append({**rootless, "revision": OLD})
        [row] = earlier(document)
        self.assertEqual((row["revision"], row["state"], row["links"]), (OLD, "uncertain", {"thread": f"{pr}#discussion_r10"}))
        # Ambiguous or unidentifiable nodes name no target: no invented row (7999197213).
        for name, change in (("unrecorded node", lambda h: h["timeline"].append({**rootless, "thread": "PRRT_99"})),
                             ("no node", lambda h: h["timeline"].append(
                                 {k: v for k, v in rootless.items() if k != "thread"})),
                             ("malformed node", lambda h: h["timeline"].append({**rootless, "thread": 10})),
                             ("shared node", lambda h: (h["threads"].append(dict(copy.deepcopy(h["threads"][1]),
                                                                                 id="PRRT_10")),
                                                        h["timeline"].append(rootless))),
                             ("shared root", lambda h: (h["threads"].append(dict(copy.deepcopy(h["threads"][0]),
                                                                                 id="PRRT_11")),
                                                        h["timeline"].append(rootless)))):
            with self.subTest(control=name):
                document = superseded(False, (10, 30))
                change(document["history"])
                self.assertEqual(earlier(document), [])
        # Valid: with the root recorded, the full identity reads it as before.
        document = superseded(False)
        document["history"]["timeline"].append({**rootless, "root": 10})
        [row] = [e for e in earlier(document) if e["kind"] == "resolution"]
        self.assertEqual((row["state"], row["blocking"], row["revision"]), ("uncertain", True, HEAD))
        # With a reading for the same source, entry and revision, that reading alone keeps it uncertain.
        document = superseded(False)
        document["history"]["timeline"].extend([{**rootless, "root": 10}, rootless])
        self.assertEqual([(e["revision"], e["state"], e["missing"]) for e in earlier(document)
                          if e["kind"] == "resolution"], [(HEAD, "uncertain", ["transition"])])

    def test_case_varied_or_indented_disposition_is_a_possible_reply_never_absence(self):
        """E5037702214: an attributed disposition after whitespace or in another case is noticed, never absent
        and never confirmed, whether the selection still reads it or only the reply finds its source."""
        rows = lambda result: [(e["kind"], e["state"], e["blocking"], e["missing"], e["current"], "reply" in e["links"])
                               for e in result["effects"]]

        def current(prefix, moved):  # The grouped selection reads the reply; no receipt was recorded.
            document = interrupted()
            reply = document["history"]["threads"][0]["comments"][-1]
            reply["body"] = prefix + reply["body"][len("Applied in "):]
            document["history"]["publications"] = []
            return rows(self.moved(document) if moved else report.render(report.load(document)))

        def answered(prefix, moved):  # Only the reply finds the inline decision it answered.
            source = person(13, "triage: reject -- already covered", "2026-12-03T00:00:00Z")
            posted = triage(15, f"{prefix} already covered\n"
                            "Decision E10: [decision](https://github.com/octo/repo/pull/14#discussion_r13)",
                            "2026-12-03T00:05:00Z", footer=footer())
            document = history([thread(10, source, posted)], runs=[
                {"id": RUN, "attempt": 1, "head_sha": HEAD, "ref": "refs/heads/feature", "path": TRIAGE_PATH}])
            return rows(self.moved(document) if moved else report.render(report.load(document)))

        for moved in (False, True):
            absent = ("resolution", "absent", False, [], not moved, False)
            for prefix in ("  Applied in ", "\nApplied in ", "\tApplied in ", "applied in ", "APPLIED IN "):
                with self.subTest("current", prefix=prefix, moved=moved):
                    self.assertEqual(current(prefix, moved),
                                     [("reply", "uncertain", True, ["observation"], not moved, False), absent])
            for prefix in ("  Not applied:", "\r\nNot applied:", "not applied:", "NOT APPLIED:"):
                with self.subTest("answered", prefix=prefix, moved=moved):
                    self.assertEqual(answered(prefix, moved),
                                     [("reply", "uncertain", True, ["observation"], not moved, False), absent])
            # Canonical controls: a strict reply without a receipt misses the receipt, and the whole receipt
            # trail confirms it; with no reply at all, the reply is absent.
            with self.subTest("canonical", moved=moved):
                self.assertEqual(current("Applied in ", moved)[0],
                                 ("reply", "uncertain", True, ["receipt"], not moved, False))
                self.assertEqual(answered("Not applied:", moved)[0],
                                 ("reply", "uncertain", True, ["receipt"], not moved, False))
                document = interrupted()
                self.assertEqual(rows(self.moved(document) if moved else report.render(report.load(document)))[0],
                                 ("reply", "confirmed", False, [], not moved, True))
                document = interrupted()
                document["history"]["threads"][0]["comments"].pop()
                document["history"]["publications"] = []
                self.assertEqual(rows(self.moved(document) if moved else report.render(report.load(document))),
                                 [("reply", "absent", False, [], not moved, False), absent])

    def test_attributed_reply_without_a_disposition_is_a_possible_reply_never_absence(self):
        """E5037965524 and E5037965630: a possible triage reply that attributes the exact source but has no
        recognizable disposition is an unknown outcome, never absence and never dropped, current and after a
        head move. An escalation (a handoff) or an unattributed comment stays an ordinary comment."""
        rows = lambda result: [(e["kind"], e["state"], e["blocking"], e["missing"], e["current"]) for e in result["effects"]]
        render = lambda document, moved: rows(self.moved(document) if moved else report.render(report.load(document)))
        bodies = {"attribution only": "", "free text": "Done, see the patch.\n", "verdict prefix": "Applied:\n",
                  "handoff": "🙋 **Escalated:** blocked\n"}

        def current(body, moved, attributed=True, **changes):  # The grouped selection reads the reply, unreceipted.
            document = interrupted()
            reply = document["history"]["threads"][0]["comments"][-1]
            tail = reply["body"][reply["body"].index("Decision E10:" if attributed else "\n\n<!-- gh-aw"):]
            reply.update(body=body + tail, **changes)
            document["history"]["publications"] = []
            return render(document, moved)

        def answered(body, moved, attributed=True):  # Only the reply finds the inline decision it answered.
            source = person(13, "triage: reject -- already covered", "2026-12-03T00:00:00Z")
            line = "Decision E10: [decision](https://github.com/octo/repo/pull/14#discussion_r13)" if attributed else ""
            posted = triage(15, body + line, "2026-12-03T00:05:00Z", footer=footer())
            document = history([thread(10, source, posted)], runs=[
                {"id": RUN, "attempt": 1, "head_sha": HEAD, "ref": "refs/heads/feature", "path": TRIAGE_PATH}])
            return render(document, moved)

        for moved in (False, True):
            unknown = ("reply", "uncertain", True, ["observation"], not moved)
            absent = ("resolution", "absent", False, [], not moved)
            for name, body in bodies.items():
                if name == "handoff":
                    continue
                with self.subTest("current", body=name, moved=moved):
                    self.assertEqual(current(body, moved), [unknown, absent])
                with self.subTest("answered", body=name, moved=moved):
                    self.assertEqual(answered(body, moved), [unknown, absent])
                with self.subTest("same time", body=name, moved=moved):
                    self.assertEqual(current(body, moved, createdAt="2026-12-03T00:00:00Z"), [unknown, absent])
            # Controls: an escalation carrying the decision line (a blocked handoff) and a triage comment without
            # it publish nothing for this source; a canonical reply without a receipt misses the receipt.
            for name, body, attributed in (("handoff", bodies["handoff"], True),
                                           ("unattributed", bodies["free text"], False)):
                with self.subTest("ordinary", comment=name, moved=moved):
                    self.assertEqual(current(body, moved, attributed),
                                     [("reply", "absent", False, [], not moved), absent])
                    self.assertEqual(answered(body, moved, attributed), [])
            with self.subTest("canonical", moved=moved):
                self.assertEqual(answered("Not applied: already covered\n", moved),
                                 [("reply", "uncertain", True, ["receipt"], not moved), absent])
                self.assertEqual(render(interrupted(), moved)[0], ("reply", "confirmed", False, [], not moved))

    def test_same_run_record_without_a_valid_attempt_voids_the_receipt(self):
        """E5037965596: a record of the receipt's run whose attempt is malformed or missing could be that
        attempt, so the receipt no longer identifies its publisher, current and after a head move; a
        malformed record of another run and a valid distinct attempt of the same run stay separate."""
        def build(record, moved):
            document = interrupted()
            if record is not None:
                document["history"]["runs"].append(record)
            return [(e["kind"], e["state"], e["missing"], e["current"])
                    for e in (self.moved(document) if moved else report.render(report.load(document)))["effects"]]

        run = {"id": RUN, "head_sha": HEAD, "ref": "refs/heads/feature", "path": TRIAGE_PATH,
               "status": "completed", "conclusion": "failure"}
        for moved in (False, True):
            for value in (True, 1.0, "1", 0, -1, None, "omitted"):
                record = dict(run) if value == "omitted" else dict(run, attempt=value)
                with self.subTest(attempt=value, moved=moved):
                    self.assertEqual(build(record, moved), [("reply", "uncertain", ["receipt"], not moved),
                                                            ("resolution", "uncertain", ["receipt"], not moved)])
            absent = ("resolution", "absent", [], not moved)
            with self.subTest("controls", moved=moved):
                self.assertEqual(build(None, moved), [("reply", "confirmed", [], not moved), absent])
                self.assertEqual(build(dict(run, id=99), moved), [("reply", "confirmed", [], not moved), absent])
                # A valid second attempt keeps each receipt valid; only the run-only reply can't name its attempt.
                self.assertEqual(build(dict(run, attempt=2), moved),
                                 [("reply", "uncertain", ["attempt"], not moved), absent])

    def test_run_record_without_a_valid_run_id_voids_the_receipt(self):
        """E5038247060: a run record whose ID is missing or malformed could be the receipt's run, so the
        receipt no longer identifies its publisher, current and after a head move; a run with a valid other ID
        stays separate."""
        def build(record, moved):
            document = interrupted()
            document["history"]["runs"].append(record)
            return [(e["kind"], e["state"], e["missing"], e["current"])
                    for e in (self.moved(document) if moved else report.render(report.load(document)))["effects"]]

        run = {"attempt": 1, "head_sha": HEAD, "ref": "refs/heads/feature", "path": TRIAGE_PATH,
               "status": "completed", "conclusion": "failure"}
        for moved in (False, True):
            for value in (True, float(RUN), str(RUN), 0, -1, None, "omitted"):
                record = dict(run) if value == "omitted" else dict(run, id=value)
                with self.subTest(id=value, moved=moved):
                    self.assertEqual(build(record, moved), [("reply", "uncertain", ["receipt"], not moved),
                                                            ("resolution", "uncertain", ["receipt"], not moved)])
            with self.subTest("other run", moved=moved):
                self.assertEqual(build(dict(run, id=99), moved), [("reply", "confirmed", [], not moved),
                                                                  ("resolution", "absent", [], not moved)])

    def test_effect_without_an_identifiable_response_misses_its_source(self):
        """E5037755373: a receipt or transition whose response can't be identified names the missing source,
        never unavailable history or a bad receipt; an identifiable response still misses history."""
        def build(evidence, timeline, moved):
            document = interrupted()
            recorded = document["history"]
            recorded["threads"][0]["comments"].pop()  # No visible reply.
            # No grouped or inline response has ID 905; only its receipts or transition name it.
            recorded["publications"] = [] if evidence == "transition" else [
                receipt(kind, source=905, outcome="failure", readback="absent") for kind in report.KINDS]
            if evidence != "receipts":
                recorded["timeline"].append({"event": "review_thread_resolution", "source": 905, "root": 10,
                                             "thread": "PRRT_10", "revision": HEAD, "run": RUN, "attempt": 1,
                                             "before": False, "after": True})
            document["coverage"]["timeline"] = timeline
            result = self.moved(document) if moved else report.render(report.load(document))
            # The acknowledged response's own readings (with complete history) keep their instruction link.
            return [(e["kind"], e["state"], e["blocking"], e["missing"], e["current"], e["revision"], e["links"])
                    for e in result["effects"] if "instruction" not in e["links"]]

        thread_link = {"thread": "https://github.com/octo/repo/pull/14#discussion_r10"}
        for timeline in ("untrusted", "complete"):
            for moved in (False, True):
                for evidence in ("receipts", "transition", "both"):
                    with self.subTest(timeline=timeline, moved=moved, evidence=evidence):
                        self.assertEqual(build(evidence, timeline, moved),
                                         [(kind, "uncertain", True, ["source"], not moved, HEAD, thread_link)
                                          for kind in report.KINDS])
        # Control: the identifiable response with an untrusted timeline still misses history, with its link.
        for moved in (False, True):
            with self.subTest("identifiable", moved=moved):
                document = interrupted()
                document["history"]["threads"][0]["comments"].pop()
                document["coverage"]["timeline"] = "untrusted"
                result = self.moved(document) if moved else report.render(report.load(document))
                self.assertEqual([(e["kind"], e["state"], e["blocking"], e["missing"], e["links"].get("instruction"))
                                  for e in result["effects"]],
                                 [(kind, "uncertain", True, ["history"],
                                   "https://github.com/octo/repo/pull/14#issuecomment-901") for kind in report.KINDS])

    def test_superseded_group_keeps_receipt_only_instruction_link(self):
        """E5032509274: a receipt alone still finds its original response, never its issued context."""
        for response in ("public", "minimized", "duplicated", "missing"):
            for kind in report.KINDS:
                with self.subTest(response=response, kind=kind):
                    document = interrupted()
                    recorded = document["history"]
                    self.assertEqual(recorded["timeline"][1]["id"], 901)
                    recorded["threads"][0]["comments"].pop()  # No reply.
                    recorded["timeline"].append(comment(902, "triage: explain why", "2026-12-03T01:00:00Z"))
                    recorded["publications"] = [receipt(kind, outcome="failure", readback="absent")]
                    if response == "minimized":
                        recorded["timeline"][1]["minimized"] = True
                    elif response == "duplicated":
                        recorded["timeline"].append(dict(recorded["timeline"][1]))
                    elif response == "missing":
                        del recorded["timeline"][1]
                    result = self.moved(document)
                    self.assertEqual(len(result["effects"]), 2)
                    # A minimized response identifies no instruction; E5037755373: its source is what's missing.
                    known = response == "public"
                    for effect in result["effects"]:
                        self.assertEqual((effect["state"], effect["blocking"], effect["current"], effect["revision"],
                                          effect["missing"]),
                                         ("uncertain", True, False, HEAD, ["history" if known else "source"]))
                        self.assertNotIn("item", effect)
                        self.assertEqual(effect["links"].get("instruction"),
                                         "https://github.com/octo/repo/pull/14#issuecomment-901"
                                         if response == "public" else None)

    def test_gaps_or_untrusted_history_block_with_the_missing_observation(self):
        for source in ("threads", "publications", "runs"):
            for state in ("timeout", "untrusted"):
                with self.subTest(source=source, state=state):
                    document = interrupted()
                    document["coverage"][source] = state
                    result = report.render(report.load(document))
                    self.assertFalse(result["complete"])
                    self.assertEqual([(e["kind"], e["state"], e["blocking"], e["missing"], e["observations"])
                                      for e in result["effects"]],
                                     [(kind, "uncertain", True, ["history"], {"receipts": None, "readbacks": None})
                                      for kind in ("reply", "resolution")])

    def test_replay_is_identical_and_inert(self):
        data = (FIXTURES / "interrupted.json").read_bytes()
        outputs = []
        for _ in range(2):
            stdout, stderr = io.StringIO(), io.StringIO()
            with Boundaries() as seen:
                code = report.main(io.BytesIO(data), stdout, stderr)
            self.assertEqual((code, stderr.getvalue(), seen.total), (0, "", 0))
            outputs.append(stdout.getvalue())
        script = ROOT / "tooling" / "ci" / "triage_report.py"
        done = subprocess.run([sys.executable, "-B", str(script)], input=data, capture_output=True,
                              check=False, timeout=30)
        self.assertEqual((done.returncode, done.stderr), (0, b""))
        self.assertEqual({outputs[0], outputs[1], done.stdout.decode()}, {outputs[0]})

    def test_misshapen_receipt_exits_2_without_echo(self):
        document = interrupted()
        document["history"]["publications"][0]["root"] = SECRET
        stdout, stderr = io.StringIO(), io.StringIO()
        self.assertEqual(report.main(io.BytesIO(json.dumps(document).encode()), stdout, stderr), 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertNotIn(SECRET, stderr.getvalue())


class TimelineMetadataTest(unittest.TestCase):
    """A `commented` timeline record must record visibility and edit history (E5019016575, Q16-Q19)."""
    EDITED = "2026-12-03T02:00:00Z"
    GAP_ROW = {"kind": "history", "state": "incomplete", "reason": "history_gap", "source": "timeline",
               "coverage": "untrusted"}

    def assertTimelineGap(self, loaded, result):
        self.assertEqual(loaded.coverage["timeline"], "untrusted")
        self.assertFalse(result["complete"])
        rows = [{key: row.get(key) for key in self.GAP_ROW} for row in result["items"] if row["kind"] == "history"]
        self.assertIn(self.GAP_ROW, rows)

    def test_six_without_command_or_index_metadata_proves_nothing(self):
        for position, name in ((1, "command"), (0, "index")):
            for field in ("minimized", "last_edited_at"):
                with self.subTest(source=name, field=field):
                    document = six()
                    del document["history"]["timeline"][position][field]
                    original = copy.deepcopy(document)
                    loaded = report.load(document)
                    result = report.render(loaded)
                    self.assertTimelineGap(loaded, result)
                    self.assertFalse([row for row in result["items"]
                                      if row["state"] in ("proven_fix", "reasoned_dismissal")])
                    self.assertEqual(result["effects"], [])
                    self.assertEqual(document, original)  # No claim, index or input change.

    def test_interrupted_without_response_metadata_leaves_effects_uncertain(self):
        for field in ("minimized", "last_edited_at"):
            with self.subTest(field=field):
                document = interrupted()
                del document["history"]["timeline"][1][field]
                loaded = report.load(document)
                result = report.render(loaded)
                self.assertTimelineGap(loaded, result)
                self.assertEqual([(e["kind"], e["state"], e["blocking"], e["missing"]) for e in result["effects"]],
                                 [("reply", "uncertain", True, ["history"]),
                                  ("resolution", "uncertain", True, ["history"])])
                for reading in result["effects"]:
                    self.assertEqual(reading["links"]["thread"], "https://github.com/octo/repo/pull/14#discussion_r10")
                    # The instruction link needs a recorded `minimized: false` (Q18).
                    self.assertEqual("instruction" in reading["links"], field == "last_edited_at")

    def test_recorded_edit_or_minimization_of_the_command_earns_no_credit(self):
        for change in ({"last_edited_at": self.EDITED}, {"minimized": True}):
            with self.subTest(change=change):
                document = six()
                document["history"]["timeline"][1].update(change)
                self.assertEqual(classified(document),
                                 [(f"E{root}", "reconfirmation_required", "stale") for root in ROOTS])
                self.assertEqual(report.effects(report.load(document)), [])
                # E5037755382: complete head history shows the response's revision on its named targets, for
                # display only: no proof, no effect, and the link still needs a recorded `minimized: false`.
                items = [row for row in report.render(report.load(document))["items"] if row["kind"] == "thread"]
                self.assertEqual([(row["entry"], row["revision"], row["via"]) for row in items],
                                 [(f"E{root}", HEAD, "unknown") for root in ROOTS])
                for row in items:
                    self.assertEqual("instruction" in row["links"], "minimized" not in change)
                    self.assertNotIn("verdict", row["links"])
                for ambiguous in ("coverage", "tie"):
                    unknown = copy.deepcopy(document)
                    if ambiguous == "coverage":
                        unknown["coverage"]["commits"] = "missing_page"
                    else:
                        unknown["history"]["commits"].append({"sha": OLD, "pushed_at": "2026-12-01T12:00:00Z"})
                    rows = [row for row in report.render(report.load(unknown))["items"] if row["kind"] == "thread"]
                    self.assertEqual([(row["state"], row["reason"], row["revision"]) for row in rows],
                                     [("reconfirmation_required", "stale", None)] * len(ROOTS))
                document = interrupted()
                document["history"]["timeline"][1].update(change)
                found = report.effects(report.load(document))
                self.assertTrue(found)
                self.assertNotIn("confirmed", [e.state for e in found])
                # E5020381710: the reply that was already published stays uncertain and blocking.
                [reply] = [e for e in found if e.kind == "reply"]
                self.assertEqual((reply.state, reply.blocking), ("uncertain", True))

    def test_unreadable_comment_that_could_be_an_actions_bot_index_is_a_timeline_gap(self):
        """E5038451849: only the Actions bot posts indexes, so its unreadable comment can't be skipped as a bot's."""
        actions = {"login": "github-actions[bot]", "type": "Bot"}
        authors = {"actions bot": actions, "bot without login": {"type": "Bot"},
                   "blank login": {"login": "", "type": "Bot"}, "login not text": {"login": 5, "type": "Bot"}}
        bodies = {"missing": ..., "null": None, "number": 5, "list": ["x"], "object": {}}

        def unreadable(document, author, body, at="2026-12-02T12:00:00Z"):
            event = index(902, at)
            event.pop("body") if body is ... else event.update(body=body)
            event["user"] = author
            document["history"]["timeline"].append(event)
            return document

        for author_name, author in authors.items():
            for body_name, body in bodies.items():
                with self.subTest(author=author_name, body=body_name):
                    document = unreadable(six(), author, body)
                    original = copy.deepcopy(document)
                    loaded = report.load(document)
                    result = report.render(loaded)
                    self.assertTimelineGap(loaded, result)
                    self.assertEqual([(row["entry"], row["state"], row["reason"])
                                      for row in result["items"] if row["kind"] == "thread"],
                                     [(f"E{root}", "incomplete", "history_gap") for root in ROOTS])
                    self.assertEqual(result["effects"], [])
                    self.assertEqual(document, original)
                    code, out, err = RenderTest().run_script(json.dumps(document).encode())
                    self.assertEqual((code, err, json.loads(out)), (0, "", result))
        for body_name, body in bodies.items():
            with self.subTest(index="unreadable", body=body_name):
                # The only index unread: a missing index still reads unclear_claim beside the gap row.
                document = six()
                document["history"]["timeline"][0].pop("body") if body is ... else (
                    document["history"]["timeline"][0].update(body=body))
                loaded = report.load(document)
                result = report.render(loaded)
                self.assertTimelineGap(loaded, result)
                self.assertEqual([(row["state"], row["reason"]) for row in result["items"] if row["kind"] == "thread"],
                                 [("reconfirmation_required", "unclear_claim")] * len(ROOTS))
            with self.subTest(publication="interrupted", body=body_name):
                loaded = report.load(unreadable(interrupted(), actions, body, "2026-12-03T00:10:00Z"))
                result = report.render(loaded)
                self.assertTimelineGap(loaded, result)
                self.assertEqual([(e["kind"], e["state"], e["blocking"], e["missing"]) for e in result["effects"]],
                                 [("reply", "uncertain", True, ["history"]),
                                  ("resolution", "uncertain", True, ["history"])])
        # Controls: a readable Actions bot comment, or an unreadable one by a bot that never posts indexes, is no
        # index and leaves the six proofs complete; a known non-writer's or an older unreadable response, too.
        proven = [(f"E{root}", "proven_fix", "matching_proof") for root in ROOTS]
        for name, author, body in (("readable", actions, "Status update"), ("readable empty", actions, ""),
                                   ("other bot", {"login": "copilot-pull-request-reviewer[bot]", "type": "Bot"}, None),
                                   ("other bot number", {"login": "dependabot[bot]", "type": "Bot"}, 5),
                                   ("non-writer", {"login": "reader", "type": "User"}, None),
                                   ("older response", {"login": "maintainer", "type": "User"}, None)):
            with self.subTest(control=name):
                document = unreadable(six(), author, body)
                if name == "non-writer":
                    document["history"]["permissions"].append(
                        {"login": "reader", "permission": "read", "blocked": False})
                loaded = report.load(document)
                result = report.render(loaded)
                self.assertEqual(loaded.coverage["timeline"], "complete")
                self.assertTrue(result["complete"])
                self.assertEqual([(row["entry"], row["state"], row["reason"]) for row in result["items"]], proven)

    def test_claim_conflicts_are_reported_beside_the_timeline_gap(self):
        command = f"triage: resolve E10 @{CODE}"
        groups = GroupSelectionTest()
        missing = groups.group(command)
        del missing["history"]["timeline"][0]
        conflict = groups.group(command, comment(902, command, "2026-12-03T01:00:00Z"), claim=901)
        for name, document in (("missing index", missing), ("conflicting claim", conflict)):
            with self.subTest(name):
                del document["history"]["timeline"][-1]["minimized"]
                loaded = report.load(document)
                result = report.render(loaded)
                self.assertTimelineGap(loaded, result)
                [row] = [row for row in result["items"] if row["kind"] == "thread"]
                self.assertEqual((row["entry"], row["state"], row["reason"]),
                                 ("E10", "reconfirmation_required", "unclear_claim"))
                # Without a recorded `minimized` the response is not linked; the verified thread still is.
                self.assertEqual(row["links"], {"thread": "https://github.com/octo/repo/pull/14#discussion_r10"})

    def test_claim_conflict_counts_only_attempts_no_older_than_the_claimed_response(self):
        """E5038046704: an attempt between issuance and the claimed response never superseded the claim."""
        command = f"triage: resolve E10 @{CODE}"
        for moment, reason in (("2026-12-02T12:00:00Z", None), ("2026-12-03T00:00:00Z", "unclear_claim"),
                               ("2026-12-03T01:00:00Z", "unclear_claim")):
            for body in ("triage: reject E10 @ffffffffffff -- no", command):
                with self.subTest(moment=moment, body=body):
                    document = GroupSelectionTest().group(command, comment(902, body, moment), claim=901)
                    del document["history"]["timeline"][-1]["minimized"]
                    loaded = report.load(document)
                    result = report.render(loaded)
                    self.assertTimelineGap(loaded, result)
                    [row] = [row for row in result["items"] if row["kind"] == "thread"]
                    self.assertEqual((row["entry"], row["state"], row["reason"]),
                                     ("E10", "reconfirmation_required", reason) if reason
                                     else ("E10", "incomplete", "history_gap"))
                    self.assertEqual(result["effects"], [])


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
        self.assertEqual(json.loads(out), {"head": HEAD, "complete": False, "effects": [], "items": [
            {"ordinal": 1, "kind": "history", "source": "runs", "coverage": "timeout", "state": "incomplete",
             "reason": "history_gap", "actor": "triage", "step": "obtain_history", "revision": HEAD, "links": {}}]})

    def test_invalid_snapshot_exits_2_without_echo(self):
        for data in (b"", SECRET.encode(), json.dumps(snapshot(head=SECRET)).encode()):
            with self.subTest(data=data[:10]):
                code, out, err, seen = self.run_main(data)
                self.assertEqual((code, out, seen.total), (2, "", 0))
                self.assertNotIn(SECRET, err)
                self.assertIn(err.strip(), [f"triage_report: {d}" for d in report.DIAGNOSTICS])

    def test_excessively_nested_history_item_exits_2_without_echo(self):
        data = json.dumps(history(findings=[{"detail": SECRET}])).encode()
        for depth in (sys.getrecursionlimit() * 3 // 4, sys.getrecursionlimit() * 2):
            with self.subTest(depth=depth):
                nested = b'{"value":' * depth + json.dumps(SECRET).encode() + b'}' * depth
                code, out, err, seen = self.run_main(data.replace(json.dumps(SECRET).encode(), nested))
                self.assertEqual((code, out, err, seen.total), (2, "", f"triage_report: {report.ENVELOPE}\n", 0))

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
            self.assertNotRegex(source, re.compile(rf"^\s*(import|from)\s+{module}\b", re.MULTILINE), module)
        callers = [path for folder in ("tooling/ci", ".github/workflows", ".github/actions")
                   for path in (ROOT / folder).rglob("*")
                   if path.is_file() and path.suffix in {".py", ".sh", ".yml", ".yaml", ".md", ".json"}
                   and path.name != "triage_report.py"
                   and "triage_report" in path.read_text(encoding="utf-8", errors="ignore")]
        self.assertEqual(callers, [])


if __name__ == "__main__":
    unittest.main()
