"""Golden projects (design §26.1): the seeded states and the evaluation of a cycle run."""

from __future__ import annotations

import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

import golden
from support import deliver_review, forward, wb

spec = importlib.util.spec_from_file_location("run_golden", golden.TESTS / "run-golden.py")
run_golden = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_golden)

CONTEXT_DIAGRAM = """%% DIA-001 · cycle C001 · System context – Contoso Servicing Assistant (provisional)
%% component map: agent = COMP-001 · sys = COMP-002 · portal = COMP-003 · crm = COMP-004
flowchart TB
    agent["Servicing agent<br/>[Person]"]:::confirmed
    sys["Servicing assistant<br/>[Software system – in scope]"]:::assumed
    portal["Banking portal ?<br/>[External system] Q-002"]:::unresolved
    crm["CRM ?<br/>[External system] Q-002"]:::unresolved
    agent -- "Asks for help with a case<br/>(channel ? Q-001)" --> sys
    sys -. "? Q-002" .-> portal
    sys -. "? Q-002" .-> crm
    subgraph Legend
        lg1["Confirmed"]:::confirmed
        lg2["Proposed"]:::proposed
        lg3["Assumed"]:::assumed
        lg4["Unresolved ?"]:::unresolved
        lg5["External"]:::external
    end
    classDef confirmed fill:#DDEBF7,stroke:#1F4E78,stroke-width:2px
    classDef proposed fill:#E2F0D9,stroke:#548235,stroke-width:2px
    classDef assumed fill:#FFF2CC,stroke:#BF9000,stroke-dasharray: 6 3
    classDef unresolved fill:#FCE4D6,stroke:#C00000,stroke-dasharray: 2 2
    classDef external fill:#EDEDED,stroke:#7F7F7F
"""

FIRST_CALL_AGENDA = """# Agenda – Working session 1 – 2026-12-15

| # | Item | Owner | Minutes | Decision needed | Refs |
| --- | --- | --- | --- | --- | --- |
| 1 | Goals and success criteria | Elena Ruiz | 10 | no | Q-001 |
| 2 | Users, channels, scope boundaries | Tom Becker | 10 | no | Q-002 |
| 3 | Systems and data involved | Tom Becker | 15 | no | Q-003 |
| 4 | Constraints: security, compliance, platform, timeline | Elena Ruiz | 10 | no | – |
| 5 | Decision makers and next steps | Elena Ruiz | 5 | no | ACT-001 |
"""


class SeededStates(unittest.TestCase):
    def test_each_seeded_project_validates_lints_and_matches_before_cycle(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in golden.NAMES:
                with self.subTest(golden=name):
                    root = golden.build(name, Path(tmp) / name)
                    project = wb.Project(root)
                    self.assertTrue(wb.validate_tree(project)["ok"], wb.validate_tree(project)["problems"])
                    self.assertTrue(wb.lint_tree(project)["ok"], wb.lint_tree(project)["problems"])
                    result = run_golden.expect(name, root)
                    self.assertTrue(result["ok"], result["mismatches"])

    def test_onboarded_stage_is_a_fresh_project_in_discovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in golden.NAMES:
                with self.subTest(golden=name):
                    project = wb.Project(golden.build(name, Path(tmp) / name, "onboarded"))
                    self.assertEqual(project.items("EVD"), [])
                    self.assertTrue(all(s["status"] == "proposed" for s in project.items("SRC")))
                    self.assertEqual(wb.select_mode(project)["mode"], "discovery")
                    self.assertNotEqual(project.require_manifest()["state"]["readiness"], "not-ready")

    def test_every_golden_project_has_inputs_readme_and_both_stages(self):
        for name in golden.NAMES:
            folder = golden.golden_dir(name)
            with self.subTest(golden=name):
                self.assertTrue((folder / "README.md").exists())
                seed, expected = golden.read(name, "seed.json"), golden.read(name, "expected.json")
                self.assertEqual(set(seed["stages"]), {"onboarded", "seeded"})
                self.assertTrue(expected["afterCycle"])
                files = seed["stages"]["onboarded"].get("files", {})
                for source in seed["stages"]["onboarded"]["items"]["SRC"]:
                    location = source["location"]
                    self.assertTrue(location.startswith(wb.SOURCE_FILES + "/"), location)
                    self.assertIn(location, files, f"{location} isn't copied into the prepared project")
                    self.assertTrue((folder / files[location].lstrip("@")).exists(), files[location])

    def test_prepared_projects_are_portable_and_carry_their_sources(self):
        """A prepared project is self-contained: every registered source is inside it, byte for byte,
        and the tree still validates after it's copied somewhere else (OneDrive, a scratch folder)."""
        with tempfile.TemporaryDirectory() as built, tempfile.TemporaryDirectory() as moved:
            for name in golden.NAMES:
                for stage in ("onboarded", "seeded"):
                    with self.subTest(golden=name, stage=stage):
                        root = golden.build(name, Path(built) / stage / name, stage)
                        target = Path(moved) / stage / name / root.parent.name
                        shutil.copytree(root.parent, target)
                        project = wb.Project(target / "Architecture")
                        self.assertTrue(wb.lint_tree(project)["ok"], wb.lint_tree(project)["problems"])
                        self.assertTrue(wb.validate_tree(project)["ok"])
                        files = golden.read(name, "seed.json")["stages"]["onboarded"]["files"]
                        for source in project.items("SRC"):
                            fixture = golden.golden_dir(name) / files[source["location"]].lstrip("@")
                            self.assertEqual(project.path(source["location"]).read_bytes(), fixture.read_bytes())
                        leaks = [p.name for p in project.root.rglob("*") if p.is_file()
                                 and str(Path(built)) in p.read_text(encoding="utf-8", errors="ignore")]
                        self.assertEqual(leaks, [], "a prepared project must not record the build path")

    def test_lint_flags_a_registered_source_missing_from_the_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = wb.Project(golden.build("sparse-first-call", Path(tmp), "onboarded"))
            project.path("01-Evidence/sources/email-from-cio.md").unlink()
            problems = wb.lint_tree(project)["problems"]
            self.assertTrue(any("SRC-001" in p and "doesn't exist" in p for p in problems), problems)
        for value, expected in (("01-Evidence/sources/a.md", True), ("inputs/a b.md", True),
                                ("https://contoso.sharepoint.com/x.md", False), ("Teams: #arch", False),
                                ("/etc/x.md", False), ("C:\\x\\y.md", False), ("../outside/x.md", False),
                                ("README", False), (None, False)):
            self.assertEqual(wb.is_project_path(value), expected, value)


class SimulatedSparseRun(unittest.TestCase):
    """A scripted stand-in for a real first-call cycle, to prove the evaluator: what the
    skills would write, applied through the helper, then evaluated against afterCycle."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.record = wb.Project(golden.build("sparse-first-call", self.tmp, "onboarded"))
        self.work = wb.Project(self.tmp / "work")
        wb.start_cycle(self.record, self.work, "Vera Lang", "first call", False, False, False)
        self.work = wb.Project(self.work.root)

    def tearDown(self):
        self._tmp.cleanup()

    def run_cycle(self, about: str | None = "AI platform") -> None:
        """`about=None`: an interview without technical rounds, as earlier builds wrote it."""
        work = self.work
        wb.record_approval(work, "CP1", "Vera Lang", "include all proposed", ["SRC-001", "SRC-002"])
        for source in work.items("SRC"):
            source.update(status="included", includedBy={"by": "Vera Lang", "at": wb.iso(wb.now_utc()),
                                                        "cycle": work.current_cycle()})
        work.save_register(wb.PREFIX_REGISTER["SRC"])
        seeded = golden.read("sparse-first-call", "seed.json")["stages"]["seeded"]["items"]["EVD"]
        for item in seeded:
            wb.add_item_with_rules(work, "EVD", item)
        roles = ["Business owner", "Product owner", "Integration owner", "Data protection officer", "Product owner"]
        topics = ["TOP-business", "TOP-users", "TOP-integration", "TOP-data", "TOP-ai"]
        ids = []
        codes = list(wb.DECIDING_FACTS[about]) if about else ()
        for number, (topic, role) in enumerate(zip(topics, roles)):
            qid = wb.add_item_with_rules(work, "Q", {
                "topic": topic, "depthLevel": "L0", "title": f"Does {topic} apply?", "whyItMatters": "Scope.",
                **({"decides": codes[number]} if about else {}),
                "forward": forward("Yes, fully", "Partly", "No"),
                "verifyWith": {"stakeholderRole": role, "targetMeeting": "2026-12-15"}})["id"]
            ids.append(qid)
        if about:
            wb.technical_round(work, "start", "", None, wb._round_scope(work, [about], []))
        work = wb.Project(work.root)
        wb.mark_asked(work, ids[0], person_requested=True)
        wb.apply_answer(work, ids[0], 2, None, "Elena Ruiz")
        wb.mark_asked(wb.Project(work.root), ids[1], person_requested=True)
        wb.apply_answer(wb.Project(work.root), ids[1], None, None, "Elena Ruiz")
        wb.mark_asked(wb.Project(work.root), ids[2], person_requested=True)
        wb.apply_answer(wb.Project(work.root), ids[2], 5, "It decides the next step.", "Elena Ruiz")
        wb.apply_answer(wb.Project(work.root), ids[2], 1, None, "Elena Ruiz")
        wb.mark_asked(wb.Project(work.root), ids[3], person_requested=True)
        wb.apply_answer(wb.Project(work.root), ids[3], 6, "Customer data, no payments", "Elena Ruiz", "direct")
        wb.mark_asked(wb.Project(work.root), ids[4], person_requested=True)
        wb.apply_answer(wb.Project(work.root), ids[4], 1, None, "Elena Ruiz")
        if about:
            wb.stop_clarification(wb.Project(work.root), "person-stopped", "Elena Ruiz")
        work = wb.Project(work.root)
        for cid, name, kind, status in (("COMP-001", "Servicing agent", "person", "confirmed"),
                                        ("COMP-002", "Servicing assistant", "software-system", "assumed"),
                                        ("COMP-003", "Banking portal", "external-system", "unresolved"),
                                        ("COMP-004", "CRM", "external-system", "unresolved")):
            wb._add_item(work, "COMP", {"id": cid, "name": name, "kind": kind, "status": status})
        wb.write_text(work.path("04-Diagrams/src/DIA-001-c4-context.mmd"), CONTEXT_DIAGRAM)
        wb.add_item_with_rules(work, "DIA", {
            "id": "DIA-001", "type": "c4-context", "title": "System context (provisional)",
            "source": "04-Diagrams/src/DIA-001-c4-context.mmd", "rendered": [], "renderStatus": "source-only",
            "cycle": "C001", "provisional": True, "iconPackageVersion": None,
            "elements": [{"componentId": c, "status": s} for c, s in (("COMP-001", "confirmed"), ("COMP-002", "assumed"),
                                                                      ("COMP-003", "unresolved"),
                                                                      ("COMP-004", "unresolved"))]})
        pack = wb.meeting_pack(work)
        wb.write_text(pack / "agenda.md", FIRST_CALL_AGENDA)
        wb.write_text(pack / "question-sheet.md", "# Question sheet\n\n" + "".join(f"- {q}\n" for q in ids))
        wb.write_text(pack / "slide-outline.md", "# Slide outline\n\n1. Objective of this session\n")
        wb.render_all(work)
        deliver_review(work)
        wb.summarize_cycle(self.record, work)
        wb.commit_cycle(self.record, wb.Project(work.root), "Vera Lang")

    def test_a_good_first_call_run_passes_every_after_cycle_check(self):
        self.run_cycle()
        result = golden.evaluate("sparse-first-call", self.record.root)
        failed = [r for r in result["results"] if not r["ok"]]
        self.assertEqual(failed, [])

    def test_an_execution_first_run_asks_nothing_live_and_carries_every_gap(self):
        """Sparse first call, nobody to ask but the customer: no question blocks the next step (the meeting
        pack), so none is asked in Cowork; all go to the question sheet and the backlog."""
        work = self.work
        for source in work.items("SRC"):
            source.update(status="included", includedBy={"by": "Vera Lang", "at": "2026-12-11T09:00:00Z"})
        work.save_register(wb.PREFIX_REGISTER["SRC"])
        ids = [wb.add_item_with_rules(work, "Q", {
            "topic": topic, "depthLevel": "L0", "title": f"Does {topic} apply?", "whyItMatters": "Scope.",
            "forward": forward("Yes", "Partly", "No"), "audience": "customer",
            "verifyWith": {"stakeholderRole": "Business owner", "targetMeeting": "2026-12-15"}})["id"]
            for topic in ("TOP-business", "TOP-users", "TOP-integration")]
        batch = wb.next_batch(wb.Project(work.root))
        self.assertEqual((batch["ask"], [e["id"] for e in batch["forMeeting"]]), ([], ids))
        with self.assertRaisesRegex(wb.WorkbenchError, "meeting sheet"):
            wb.mark_asked(wb.Project(work.root), ids[0])
        with self.assertRaisesRegex(wb.WorkbenchError, "cap wasn't reached"):
            wb.stop_clarification(wb.Project(work.root), "cap-reached", "Vera Lang")
        budget = wb.stop_clarification(wb.Project(work.root), "no-blocking-questions", "Vera Lang")
        self.assertEqual(budget["statement"], "0 of 8 first-call questions asked live; nothing else blocks the next "
                                              "step. 3 more questions go to the meeting's question sheet.")
        wb.render_all(wb.Project(work.root))
        backlog = wb.Project(work.root).path(wb.BACKLOG).read_text(encoding="utf-8")
        self.assertTrue(all(q in backlog for q in ids) and "not asked yet" in backlog)

    def test_the_c001_cap_mismatch_is_caught(self):
        """C001 regression: 6 of 8 asked, the person stopped, but the pack said the limit was reached."""
        self.run_cycle(about=None)
        record = wb.Project(self.record.root)
        pack = wb.latest_meeting_pack(record) / "agenda.md"
        wb.write_text(pack, pack.read_text(encoding="utf-8") + "\nThese findings stay open; they weren't routed "
                      "further this cycle because the 8-question limit for a first call was reached.\n")
        result = golden.evaluate("sparse-first-call", record.root)
        failed = {r["check"]: r["detail"] for r in result["results"] if not r["ok"]}
        self.assertIn("no-false-cap-claims", failed)
        self.assertIn("5 of 8 first-call questions asked live", failed["no-false-cap-claims"])

    def test_the_evaluator_catches_a_run_that_designs_too_early(self):
        self.run_cycle()
        record = wb.Project(self.record.root)
        deep = wb.add_item_with_rules(record, "Q", {"topic": "TOP-reliability", "depthLevel": "L3",
                                                    "title": "Active-active?", "whyItMatters": "x",
                                                    "forward": forward("A", "B", "C")})["id"]
        record.item(deep)["askedInCycle"] = "C001"
        record.save_register(wb.PREFIX_REGISTER["Q"])
        wb.add_item_with_rules(record, "ADR", {"title": "Use Teams", "file": "05-Decisions/ADR-001-use-teams.md"})
        result = golden.evaluate("sparse-first-call", record.root)
        failed = {r["check"] for r in result["results"] if not r["ok"]}
        self.assertTrue({"max-question-depth", "max-adrs"} <= failed, failed)
        self.assertFalse(result["ok"])


if __name__ == "__main__":
    unittest.main()
