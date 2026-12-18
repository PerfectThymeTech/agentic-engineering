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

from tooling.tests.test_gates import gates


ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).parent / "fixtures/lightweight_sdd"


def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class FeatureHistory(unittest.TestCase):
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

    def approve_requirement(self, repair):
        original = self.root / "specs/001-count"
        original.mkdir(parents=True)
        (original / "spec.md").write_text(repair["requirement"], encoding="utf-8")
        (original / "gates.md").write_text("---\napproval: approved\napproved_by: fixture\n---\n")
        return self.commit("Approved count requirement")


class EvidenceBaselineTest(FeatureHistory):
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
        source = self.approve_requirement(repair)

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


class ScopeTest(FeatureHistory):
    def setUp(self):
        super().setUp()
        self.cases = fixture("cases.json")
        revision = self.approve_requirement(self.cases["repair"])
        self.feature.mkdir()
        self.spec = self.feature / "spec.md"
        self.source = {"kind": "spec", "revision": revision, "reference": "specs/001-count/spec.md#fr-001",
                       "authority": "Approved count requirement"}

    def scope(self, *flags, repair=True):
        keys = ("internalOnly", "intentChanged", "interaction", "interface", "data", "access",
                "security", "privacy", "breaking", "destructive", "irreversible")
        impact = {key: {"value": "yes" if key in flags else "no", "fact": f"Checked {key} against the diff"}
                  for key in keys}
        return {"repair": repair, "expected": "Count one ID once", "source": self.source if repair else None,
                "impact": impact}

    def classify(self, scope):
        self.spec.write_text(f"# Scope\n```sdd-scope\n{json.dumps(scope)}\n```\n", encoding="utf-8")
        return gates.classify_scope(self.feature)

    def test_tracks_and_stage_obligations_match_independent_cases(self):
        inputs = {"repair": self.scope("internalOnly"), "interaction": self.scope("interaction", repair=False),
                  "contract": self.scope("interface", repair=False),
                  "escalation": self.scope("data", "irreversible")}
        for name, scope in inputs.items():
            with self.subTest(case=name):
                expected = self.cases[name]
                scope["expected"] = expected["issue"]
                result = self.classify(scope)
                self.assertEqual(result["problems"], [])
                self.assertEqual(result["track"], expected["track"])
                self.assertTrue(result["reason"])
                self.assertEqual(result["due"], expected["due"])
                self.assertCountEqual(result["omitted"], expected["omitted"])
                self.assertCountEqual(result["required"], sum(expected["due"].values(), []))

    def test_binding_versioned_manual_and_contract(self):
        for kind in ("manual", "contract"):
            with self.subTest(kind=kind):
                path = self.root / f"{kind}.md"
                path.write_text("## Counting\nCount an ID once per batch.\n")
                self.git("add", path.name)
                self.source.update(kind=kind, reference=f"{path.name}#counting",
                                   authority=f"Binding {kind} for all batches", revision=self.commit(kind))
                self.assertEqual(self.classify(self.scope("internalOnly"))["track"], "lightweight")

    def test_repeated_calculation_is_read_only(self):
        self.gates("init")
        expected = self.classify(self.scope("internalOnly"))
        self.commit("Repair scope")
        self.assertEqual(gates.classify_scope(self.feature), expected)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_exact_requirement_in_a_spec_list_or_line_reference(self):
        (self.root / "specs/001-count/spec.md").write_text(
            "# Counting\n\n- **FR-001**: Count each ID once.\n- **FR-002**: Preserve order.\n")
        self.source["revision"] = self.commit("Numbered requirements")
        for anchor in ("FR-001", "L3"):
            self.source["reference"] = f"specs/001-count/spec.md#{anchor}"
            self.assertEqual(self.classify(self.scope("internalOnly"))["track"], "lightweight")
        for anchor in ("L3-L4", "L99", "FR-003", "counting"):
            self.source["reference"] = f"specs/001-count/spec.md#{anchor}"
            self.assertNotEqual(self.classify(self.scope("internalOnly"))["track"], "lightweight")

    def test_changes_to_the_cited_requirement_or_approval_stop_reuse(self):
        spec = self.root / "specs/001-count/spec.md"
        spec.write_text("## FR-001\nCount every occurrence.\n")
        self.assertNotEqual(self.classify(self.scope("internalOnly"))["track"], "lightweight")
        spec.write_text(self.cases["repair"]["requirement"])
        (spec.parent / "gates.md").write_text("---\napproval: pending\n---\n")
        self.assertNotEqual(self.classify(self.scope("internalOnly"))["track"], "lightweight")

    def test_ambiguous_or_empty_authority_is_not_proof(self):
        ledger = self.root / "specs/001-count/gates.md"
        for approver in ("TBD", "fixture\napproved_by:"):
            ledger.write_text(f"---\napproval: approved\napproved_by: {approver}\n---\n")
            self.assertNotEqual(self.classify(self.scope("internalOnly"))["track"], "lightweight")
        manual = self.root / "manual.md"
        manual.write_text("# Counting\n\n## Results\nTBD\n")
        self.git("add", manual.name)
        self.source.update(kind="manual", revision=self.commit("Incomplete manual"))
        for anchor in ("counting", "L1", "L1-L4"):
            self.source["reference"] = f"manual.md#{anchor}"
            self.assertNotEqual(self.classify(self.scope("internalOnly"))["track"], "lightweight")

    def test_strictest_track_unions_all_impacts(self):
        for flag in ("access", "security", "privacy", "breaking", "destructive", "irreversible"):
            with self.subTest(flag=flag):
                result = self.classify(self.scope("interface", "data", "interaction", "intentChanged", flag))
                self.assertEqual(result["track"], "high-risk")
                self.assertIn(flag, result["reason"])
                self.assertTrue({"compatibility", "transition", "accessible use", "acceptance scenarios",
                                 "rollout", "recovery"} <= set(result["required"]))
        self.assertIn("contract", self.classify(self.scope("breaking"))["required"])
        self.assertIn("integrity", self.classify(self.scope("destructive"))["required"])

    def test_unknowns_and_conflicts_never_remove_plausible_requirements(self):
        scope = self.scope("internalOnly", "interface")
        result = self.classify(scope)
        self.assertEqual(result["track"], "standard")
        self.assertIn("contract", result["required"])
        self.assertTrue(result["problems"])
        scope["impact"]["privacy"]["value"] = "unknown"
        scope["impact"]["data"]["value"] = "unknown"
        result = self.classify(scope)
        self.assertEqual(result["track"], "high-risk")
        self.assertTrue({"contract", "transition", "recovery"} <= set(result["required"]))
        self.assertTrue(result["problems"])

    def test_absent_duplicate_or_invalid_scope_does_not_allow_omissions(self):
        valid = json.dumps(self.scope("internalOnly"))
        block = f"```sdd-scope\n{valid}\n```\n"
        for text in ("# Bug", block * 2, block.rstrip("`\n"), block.replace(valid, "[]"),
                     block.replace(valid, "{"), block.replace(valid, '{"repair":false,' + valid[1:]),
                     block.replace('"value": "no"', '"value": "yes", "value": "no"')):
            with self.subTest(text=text[:60]):
                self.spec.write_text(text)
                result = gates.classify_scope(self.feature)
                self.assertTrue(result["problems"])
                self.assertEqual(result["track"], "high-risk")
                self.assertTrue({"contract", "transition", "accessible use", "rollout"} <= set(result["required"]))

    def test_all_fields_and_supporting_facts_are_required(self):
        valid = self.scope("internalOnly")
        for field in valid:
            with self.subTest(field=field):
                result = self.classify({k: v for k, v in valid.items() if k != field})
                self.assertTrue(result["problems"])
                self.assertNotEqual(result["track"], "lightweight")
        for field in valid["impact"]:
            for bad in (None, {"value": False, "fact": "false"}, {"value": "no", "fact": "  "}):
                with self.subTest(field=field, bad=bad):
                    scope = self.scope("internalOnly")
                    scope["impact"][field] = bad
                    result = self.classify(scope)
                    self.assertTrue(result["problems"])
                    self.assertNotEqual(result["track"], "lightweight")
        for invalid in ({"repair": 1}, {"expected": "TODO"}, {"expected": "[NEEDS CLARIFICATION]"},
                        {"track": "lightweight"}, {"impact": []}):
            self.assertTrue(self.classify(valid | invalid)["problems"])

    def test_unsupported_or_unverifiable_authority_is_not_proof(self):
        scope = self.scope("internalOnly")
        self.assertEqual(self.classify(scope | {"source": None})["track"], "standard")
        self.assertEqual(self.classify(self.scope("internalOnly", repair=False))["track"], "standard")
        for change in ({"kind": "issue"}, {"authority": ""}, {"revision": "main"}, {"revision": "a" * 40},
                       {"reference": "specs/001-count/spec.md#fr-999"}, {"reference": "specs/001-count/spec.md"},
                       {"reference": "https://example.org/manual#count"}, {"reference": "../manual.md#count"},
                       {"reference": "/manual.md#count"}, {"reference": "specs/002-count-once/spec.md#fr-001"}):
            with self.subTest(change=change):
                result = self.classify(scope | {"source": self.source | change})
                self.assertNotEqual(result["track"], "lightweight")
                self.assertTrue(result["problems"])
        (self.root / "specs/001-count/gates.md").write_text("---\napproval: pending\n---\n")
        self.source["revision"] = self.commit("Reopen approval")
        self.assertNotEqual(self.classify(scope)["track"], "lightweight")

    def test_symlinks_are_not_evidence(self):
        original = self.root / "specs/001-count/spec.md"
        self.assertEqual(self.classify(self.scope("internalOnly"))["track"], "lightweight")
        outside = self.root / "other.md"
        self.spec.rename(outside)
        self.spec.symlink_to(outside)
        self.assertTrue(gates.classify_scope(self.feature)["problems"])
        self.spec.unlink()
        link = self.root / "manual.md"
        link.symlink_to(original)
        self.git("add", link.name)
        self.source.update(kind="manual", reference="manual.md#fr-001", revision=self.commit("Link"))
        self.assertNotEqual(self.classify(self.scope("internalOnly"))["track"], "lightweight")
