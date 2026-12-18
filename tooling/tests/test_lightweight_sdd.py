"""Replay synthetic SDD histories without needing the baseline commit in shallow CI."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).parent / "fixtures/lightweight_sdd"


def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class EvidenceBaselineTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.feature = self.root / "specs/002-count-once"
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "SPECIFY_"))}
        self.env.update(SPECIFY_INIT_DIR=str(self.root), SPECIFY_FEATURE_DIRECTORY=str(self.feature),
                        SPECIFY_FEATURE_NO_PERSIST="1")
        self.git("init", "-q")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.com")
        self.git("config", "commit.gpgsign", "false")

    def command(self, *args):
        result = subprocess.run(args, cwd=self.root, env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        return result.stdout.strip()

    def git(self, *args):
        return self.command("git", *args)

    def setup_script(self, script, *args):
        return json.loads(self.command("bash", ROOT / ".specify/scripts/bash" / script, "--json", *args))

    def gates(self, command, *args):
        self.command(sys.executable, ROOT / ".specify/extensions/agentic/scripts/python/gates.py",
                     command, "--feature-dir", self.feature, *args)

    def commit(self, message):
        self.git("add", "specs")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def inventory(self):
        files = sorted(p.relative_to(self.feature).as_posix()
                       for p in self.feature.rglob("*") if p.is_file())
        questions = self.feature.relative_to(self.root) / "questions.md"
        ids = set()
        for revision in self.git("log", "--format=%H", "--", questions).splitlines():
            text = self.git("show", f"{revision}:{questions.as_posix()}")
            if "gate: clarify" in text.split("---", 2)[1].splitlines():
                ids.update(re.findall(r"^## (Q\d+):", text, re.MULTILINE))
        return files, sorted(ids)

    def record_round(self, event):
        status = "answered" if "answer" in event else "open"
        text = (f"---\ngate: {event['gate']}\nround: {event['round']}\nstatus: {status}\n---\n"
                f"## {event['id']}: {event['question']}\n")
        if status == "answered":
            text += f"\nAnswer: {event['answer']}\n"
        (self.feature / "questions.md").write_text(text, encoding="utf-8")
        self.commit(f"{event['gate']} round {event['round']}: {event['id']} {status}")

    def test_full_repair_inventory(self):
        baseline = fixture("full-flow.json")
        self.assertEqual(baseline["revision"], "da212878636310652b7ab2d8a4748d9dae540526")
        repair = fixture("cases.json")["repair"]
        original = self.root / "specs/001-count"
        original.mkdir(parents=True)
        (original / "spec.md").write_text(repair["requirement"], encoding="utf-8")
        (original / "gates.md").write_text("---\napproval: approved\napproved_by: fixture\n---\n")
        source = self.commit("Approved count requirement")

        shutil.copytree(ROOT / ".specify/templates", self.root / ".specify/templates")
        created = self.setup_script("create-new-feature.sh", "--number", "2", "--short-name", "count-once",
                                    repair["issue"])
        self.assertEqual(Path(created["SPEC_FILE"]), self.feature / "spec.md")
        self.gates("init")
        spec = f"{repair['issue']}\nRestores specs/001-count/spec.md#fr-001 at {source}.\n"
        (self.feature / "spec.md").write_text(spec, encoding="utf-8")
        for event in baseline["clarify_rounds"]:
            self.record_round(event)
            if "answer" in event:
                spec += f"{event['id']}: {event['answer']}\n"
        (self.feature / "spec.md").write_text(spec, encoding="utf-8")

        self.assertEqual(Path(self.setup_script("setup-plan.sh")["IMPL_PLAN"]), self.feature / "plan.md")
        for name, content in baseline["documents"].items():
            path = self.feature / name
            self.assertTrue(path.resolve().is_relative_to(self.feature))
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        self.assertCountEqual(self.setup_script("setup-tasks.sh")["AVAILABLE_DOCS"],
                              ["research.md", "data-model.md", "quickstart.md"])
        (self.feature / "tasks.md").write_text(baseline["tasks"], encoding="utf-8")
        self.setup_script("check-prerequisites.sh", "--require-spec", "--require-tasks")
        self.gates("set", "clarify=passed", "plan=done", "tasks=done", "analyze=passed")
        self.assertEqual(baseline["approval"]["answer"], "approve")
        self.gates("set", "approval=approved", "approved_by=fixture")
        self.record_round(baseline["approval"])
        tasks = self.feature / "tasks.md"
        tasks.write_text(baseline["tasks"].replace("[ ]", "[X]"), encoding="utf-8")
        self.gates("set", "implement=done", "converge=converged", "awaiting=none")
        self.commit("Full-flow repair")
        self.assertEqual(self.inventory(), (baseline["files"], baseline["clarifications"]))
        self.assertEqual(self.git("diff", source, "--", "specs/001-count"), "")
        self.assertEqual(self.git("status", "--porcelain", "--", "specs"), "")

    def test_four_independent_evidence_expectations(self):
        cases = fixture("cases.json")
        self.assertEqual(set(cases), {"repair", "interaction", "contract", "escalation"})
        for name, case in cases.items():
            with self.subTest(case=name):
                required = set().union(*case["due"].values())
                self.assertTrue(required.isdisjoint(case["omitted"]))
                self.assertTrue({"spec", "plan", "tasks", "ledger"} <= required)
        self.assertEqual(cases["repair"]["track"], "lightweight")
        self.assertIn("failed reproduction", cases["repair"]["due"]["first task"])
        self.assertIn("passing regression", cases["repair"]["due"]["completion"])
        self.assertIn("visual decision", cases["interaction"]["due"]["clarify"])
        self.assertIn("compatibility", cases["contract"]["due"]["plan"])
        self.assertEqual(cases["escalation"]["track"], "high-risk")
        self.assertTrue({"data model", "rollout", "recovery"} <= set(cases["escalation"]["due"]["plan"]))
