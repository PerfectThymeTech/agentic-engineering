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
