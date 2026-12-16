"""Shared helpers for the workbench tests (stdlib only)."""

from __future__ import annotations

import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import golden

wb = golden.wb
TOOLS = golden.WORKBENCH_ROOT / "tools"


def load_tool(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, TOOLS / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def forward(*labels: str) -> list[dict]:
    return [{"label": label, "pros": ["pro"], "cons": ["con"], "consequence": "consequence"} for label in labels]


def deliver_review(work, scope="full", resolved=None, rechecked=None):
    wb.render_handoff(work)
    wb.record_checks(work, wb.deterministic_checks(work))
    result = wb.write_review(work, scope, None, wb.VERSION, resolved, rechecked=rechecked)
    cycle = work.current_cycle()
    root = f"08-Reviews/{cycle}"
    report = f"# {cycle} review {result['iteration']}/3\n{result['outcome']}\n"
    report += "\n".join(result["findings"] + result["noLongerDetected"] + result.get("rechecked", []))
    wb.write_text(work.path(f"{root}/review-report.md"), report)
    envelope = {"skill": "arch-review", "version": wb.VERSION, "cycle": cycle, "status": "ok",
                "summary": result["outcome"], "routes": result["routes"], "userPrompts": [], "errors": [],
                "stateChanges": [], "writes": [{"path": f"{root}/{name}", "op": "update"}
                                             for name in ("review.json", "review-report.md")]}
    wb.record_envelope(work, envelope, wb.check_envelope(work, envelope))
    wb.render_handoff(work)
    return result


def review_and_pack(work):
    """Supply the normal preconditions for the low-level commit tests."""
    pack = wb.meeting_pack(work)
    wb.write_text(pack / "agenda.md", "# Agenda\nReview scope\n")
    wb.write_text(pack / "question-sheet.md", "\n".join(q["id"] for q in work.items("Q")))
    wb.write_text(pack / "slide-outline.md", "# Design\n")
    deliver_review(work)
    if work.exists(wb.WORK_MARKER):
        wb.summarize_cycle(wb.Project(wb.read_json(work.root / wb.WORK_MARKER)["record"]), work)


def disposition_card(work, fid, by, choice, *, source="human", text=None):
    """Simulate a prompted CP6 response in a disposable test record."""
    qid = wb.add_item_with_rules(work, "Q", {"variant": "finding-disposition", "ref": fid,
                                 "title": f"How should we handle {fid}?", "whyItMatters": "Resolve the blocker."})["id"]
    wb.mark_asked(work, qid)
    wb.apply_answer(work, qid, choice, text, by, "direct" if text else None, response_source=source)
    return work.item(qid)


class ProjectCase(unittest.TestCase):
    """A fresh copy of a golden project in a temporary folder for each test."""

    golden_name = "sparse-first-call"
    stage = "seeded"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.root = golden.build(self.golden_name, self.tmp, self.stage)
        self.project = wb.Project(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def reload(self):
        self.project = wb.Project(self.root)
        return self.project

    def add_question(self, topic="TOP-business", level="L0", labels=("A", "B", "C"), **extra) -> str:
        item = {"topic": topic, "depthLevel": level, "title": f"{topic} {level} question?", "whyItMatters": "Test.",
                "forward": forward(*labels), "verifyWith": {"stakeholderRole": "Business owner", "targetMeeting": "TBD"}}
        item.update(extra)
        return wb.add_item_with_rules(self.project, "Q", item)["id"]

    def cli(self, *argv: str) -> tuple[int, object]:
        from contextlib import redirect_stderr, redirect_stdout
        from io import StringIO
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = wb.main(list(argv))
        text = out.getvalue() or err.getvalue()
        try:
            return code, json.loads(text)
        except json.JSONDecodeError:
            return code, text

    def start_cycle(self, user="Marvin Buss") -> wb.Project:
        work = wb.Project(self.tmp / "work")
        wb.start_cycle(self.project, work, user, "test", False, False, False)
        return wb.Project(self.tmp / "work")

    def copy_tree(self, name: str) -> Path:
        target = self.tmp / name
        shutil.copytree(self.root, target)
        return target
