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
