"""Experiments and demos: switch them on, ask for them, and commands that run as written (#521)."""

from __future__ import annotations

import argparse
import contextlib
import io
import re
import shlex
import shutil
import unittest
from unittest import mock

import golden
import test_direct_upload as uploads
from support import ProjectCase, wb

PERSON = "Vera Lang"
WISH = 'Test whether only one mechanic gets confirmed, and make a video of it. "Please" – today.'
BOTH = ("spike", "demo")


class SwitchedOn(ProjectCase):
    """The start of a cycle switches experiments and demos on, and the save takes that to the project."""

    def setUp(self):
        super().setUp()
        self.work = self.tmp / "work"

    def start(self, *flags):
        return self.cli("cycle", "start", "--record", str(self.root), "--work", str(self.work), "--user", PERSON, *flags)

    def on(self, root=None):
        capabilities = wb.Project(root or self.root).require_manifest()["capabilities"]
        return [name for name in BOTH if capabilities[name]["enabled"]]

    def preflight(self):
        return wb._preflight(wb.Project(self.root), wb.Project(self.work), "C001", before_review=True)

    def edit(self, rel, change):
        path = self.work / rel
        data = wb.read_json(path)
        change(data)
        wb.write_json(path, data)

    def test_the_start_changes_only_the_working_copy(self):
        code, result = self.start("--enable", "spike", "--enable", "demo")
        self.assertEqual((code, result["switchedOn"]), (0, ["spike", "demo"]), result)
        self.assertEqual((self.on(), self.on(self.work)), ([], ["spike", "demo"]))
        work = wb.Project(self.work)
        self.assertEqual(work.cycle_record("C001")["enabled"], ["spike", "demo"])
        self.assertTrue(wb.validate_tree(work)["ok"])
        self.assertIn("switched on for this project", wb.short_summary(work))
        self.assertIn("Switched on for this project:", wb.open_points(work))
        self.preflight()
        self.assertEqual(self.cli("cycle", "discard", "--record", str(self.root), "--work", str(self.work),
                                  "--user", PERSON)[0], 0)
        self.assertEqual(self.on(), [])

    def test_what_is_already_on_is_not_stored(self):
        manifest = self.project.require_manifest()
        manifest["capabilities"]["demo"]["enabled"] = True
        self.project.save_manifest(manifest)
        code, result = self.start("--enable", "demo")
        self.assertEqual((code, result["switchedOn"]), (0, []), result)
        work = wb.Project(self.work)
        self.assertNotIn("enabled", work.cycle_record("C001"))
        self.assertNotIn("witched on", wb.short_summary(work) + wb.open_points(work))
        self.preflight()

    def test_nothing_is_switched_on_in_an_open_cycle(self):
        self.assertEqual(self.start()[0], 0)
        for flags in (("--resume",), ()):
            code, result = self.start(*flags, "--enable", "demo")
            with self.subTest(flags):
                self.assertEqual(code, wb.EXIT_USAGE if flags else wb.EXIT_UNCOMMITTED, result)
                self.assertIn("then start the next one with --enable demo", str(result))
                self.assertEqual(self.on(self.work), [])
        backup = self.tmp / "backup"
        for in_cycle, in_manifest in ((True, True), (True, False), (False, True)):
            with self.subTest(cycle=in_cycle, manifest=in_manifest):
                shutil.copytree(self.work, backup)
                if in_cycle:
                    self.edit("11-Cycle-History/C001/cycle.json", lambda d: d.update(enabled=["demo"]))
                if in_manifest:
                    self.edit(wb.MANIFEST, lambda d: d["capabilities"]["demo"].update(enabled=True))
                with self.assertRaisesRegex(wb.WorkbenchError, "next cycle"):
                    self.preflight()
                shutil.rmtree(self.work)
                backup.rename(self.work)

    def test_other_permissions_stay_fixed(self):
        self.assertEqual(self.start("--enable", "spike")[0], 0)
        self.edit(wb.MANIFEST, lambda d: d["governance"].update(customerDataInSpikes=True))
        with self.assertRaisesRegex(wb.WorkbenchError, "idle record"):
            self.preflight()

    def test_the_check_works_without_the_marker(self):
        """As before the last review of a private copy that has none."""
        for flags in ((), ("--enable", "demo")):
            with self.subTest(flags):
                self.assertEqual(self.start(*flags)[0], 0)
                (self.work / wb.WORK_MARKER).unlink()
                self.preflight()
                self.edit(wb.MANIFEST, lambda d: d["capabilities"]["spike"].update(enabled=True))
                with self.assertRaisesRegex(wb.WorkbenchError, "next cycle"):
                    self.preflight()
                shutil.rmtree(self.work)
                self.assertEqual(self.cli("cycle", "discard", "--record", str(self.root), "--work", str(self.work),
                                          "--user", PERSON)[0], 0)

    def test_a_wrong_entry_is_refused_in_words(self):
        self.assertEqual(self.start("--enable", "demo")[0], 0)
        for wrong in (["mcp"], "demo", None, 5, [["demo"]], {"demo": True}, ["demo", "demo"]):
            with self.subTest(wrong=wrong):
                self.edit("11-Cycle-History/C001/cycle.json", lambda d: d.update(enabled=wrong))
                with self.assertRaises(wb.WorkbenchError):
                    self.preflight()
                with self.assertRaisesRegex(wb.WorkbenchError, "spike and demo"):
                    wb.upload_card(wb.Project(self.work), "X/Y")

    def test_a_draft_only_start_returns_the_entry(self):
        code, result = self.start("--draft-only", "--enable", "demo")
        self.assertEqual((code, result["enabled"]), (0, ["demo"]), result)
        self.assertFalse(self.work.exists())
        self.assertEqual(self.on(), [])

    def test_the_gates_say_how(self):
        self.assertEqual(self.start()[0], 0)
        work = wb.Project(self.work)
        spike = wb.add_item_with_rules(work, "SPK", {"question": "Can X do Y?", "timeboxHours": 1,
                                                     "dataPolicy": "synthetic-only"})["id"]
        demo = {"id": "DEM-001", "status": "requested", "dataPolicy": "synthetic-only"}
        for name, gate in (("spike", wb.spike_gate(work, spike)), ("demo", wb.demo_gate(work, demo, "request"))):
            self.assertIn(f"cycle start --enable {name}", " ".join(gate["reasons"]))


class SavedWithTheCycle(uploads.UploadCase):
    """Both ways of saving end with the setting in the project."""

    def command(self, *argv, ok=True):
        if argv[:2] == ("cycle", "start"):
            argv = (*argv, "--enable", "spike", "--enable", "demo")
        return super().command(*argv, ok=ok)

    def on(self, root=None):
        capabilities = wb.Project(root or self.root).require_manifest()["capabilities"]
        return [name for name in BOTH if capabilities[name]["enabled"]]

    @staticmethod
    def words(project):
        return [e["quote"] for q in project.items("Q") for e in q.get("answerEvents", []) if e.get("quote")]

    def write_pages(self, work, **kwargs):
        """The person asked for a demo, which switched it on, too. Its request is in the same draft."""
        asked = wb.add_item_with_rules(work, "Q", {"variant": "demo", "title": "Which demo?", "whyItMatters": "Test."})["id"]
        answer = wb.apply_answer(work, asked, 2, WISH, PERSON, response_source="human", from_request=True)
        self.assertEqual(answer["status"], "answered")
        wb.add_item_with_rules(work, "DEM", {
            "type": "diagram-walkthrough", "status": "requested", "dataPolicy": "synthetic-only", "requestedBy": {
                "question": asked, "by": work.item(asked)["answer"]["by"], "at": wb.iso(wb.now_utc()), "cycle": "C001"}})
        return super().write_pages(work, **kwargs)

    def test_a_direct_save_switches_them_on(self):
        work = self.tmp / "direct"
        self.command("cycle", "start", "--record", str(self.root), "--work", str(work), "--user", PERSON)
        work = wb.Project(work)
        self.write_pages(work)
        uploads.deliver_review(work)
        self.assertEqual(wb.summarize_cycle(self.project, work)["switchedOn"], ["spike", "demo"])
        self.assertEqual(self.on(), [])
        self.commit(work)
        self.assertEqual((self.on(), self.project.items("DEM")[0]["status"]), (["spike", "demo"], "requested"))
        self.assertEqual(self.words(self.project), [WISH])

    def test_an_upload_switches_them_on(self):
        output, _ = self.handoff()
        uploads.upload(output, self.target())
        self.transfer("preflight")
        pc = self.tmp / "pc"
        self.transfer("import", "--work", str(pc))
        self.assertEqual((self.on(), self.on(pc)), ([], ["spike", "demo"]))
        self.commit(wb.Project(pc))
        self.assertEqual((self.on(), self.words(self.project)), (["spike", "demo"], [WISH]))

    def test_a_draft_written_by_hand_can_do_it_too(self):
        draft = self.manual_draft(buildId=None, skillVersions=None, baseDigest=None, baseFilesDigest=None)
        staged = self.tmp / "staged"
        self.command("cycle", "stage", "--record", str(self.root), "--draft", str(draft), "--work", str(staged),
                     "--user", PERSON)
        self.assertEqual((self.on(), self.on(staged)), ([], ["spike", "demo"]))
        demo = wb.Project(staged).items("DEM")[0]
        self.assertEqual(wb.demo_gate(wb.Project(staged), demo, "request")["reasons"], [])
        entry = draft / "11-Cycle-History/C001/cycle.json"
        shutil.rmtree(staged)
        manifest = self.project.require_manifest()
        manifest["capabilities"]["demo"]["enabled"] = True  # It was on before, so the cycle didn't switch it on.
        self.project.save_manifest(manifest)
        self.command("cycle", "stage", "--record", str(self.root), "--draft", str(draft), "--work", str(staged),
                     "--user", PERSON)
        self.assertEqual((self.on(staged), wb.Project(staged).cycle_record("C001")["enabled"]),
                         (["spike", "demo"], ["spike"]))
        wb.write_json(entry, {**wb.read_json(entry), "enabled": ["mcp"]})
        self.command("cycle", "stage", "--record", str(self.root), "--draft", str(draft), "--work", str(self.tmp / "no"),
                     "--user", PERSON, ok=False)


class ANewVersion(uploads.UploadCase):
    """A new version of a saved demo is a demo of its own (#575). In the entry of the old one, a new file name or a stop
    after the storyboard would keep the whole cycle from being saved, because a save never removes a file."""

    def command(self, *argv, ok=True):
        if argv[:2] == ("cycle", "start") and not self.project.items("DEM"):
            argv = (*argv, "--enable", "demo")
        return super().command(*argv, ok=ok)

    def write_pages(self, work, **kwargs):
        cycle, intent, media, finished = work.current_cycle(), *self.plan
        asked = wb.add_item_with_rules(work, "Q", {"variant": "demo", "title": "Which demo?", "whyItMatters": "Test."})["id"]
        wb.apply_answer(work, asked, 3, WISH, PERSON, response_source="human", from_request=True)
        ref = wb.add_item_with_rules(work, "DEM", {
            "type": "recorded-prototype", "intent": intent, "status": "requested", "dataPolicy": "synthetic-only",
            "requestedBy": {"question": asked, "by": PERSON, "at": wb.iso(wb.now_utc()), "cycle": cycle}})["id"]
        demo, folder = work.item(ref), f"10-Demonstrations/{ref}-finder"

        def approve(checkpoint, decision, field, status):
            entry = wb.record_approval(work, checkpoint, PERSON, decision, [ref])
            demo.update({field: {key: entry[key] for key in ("by", "at", "cycle")}, "status": status})
            work.save_register(wb.PREFIX_REGISTER["DEM"])

        wb.write_text(work.path(f"{folder}/storyboard.md"), intent)
        approve("CP7a", "storyboard approved", "storyboardApproval", "storyboard-approved")
        if finished:
            wb.write_text(work.path(f"{folder}/disclosures.md"), "".join(f"## {x}\n" for x in wb.DEMO_DISCLOSURES))
            preview = work.root / ".workbench-preview" / ref
            wb.write_text(preview / media, intent)
            demo["media"] = [f"{folder}/media/{media}"]
            approve("CP7b", "final media approved", "finalApproval", "final-approved")
            shutil.copytree(preview, work.path(f"{folder}/media"))
        return super().write_pages(work, **kwargs)

    def save(self, *plan):
        self.plan, work = plan, self.tmp / f"work-{plan[1]}"
        self.command("cycle", "start", "--record", str(self.root), "--work", str(work), "--user", PERSON)
        work = wb.Project(work)
        self.write_pages(work)
        uploads.deliver_review(work)
        self.commit(work)

    def test_it_can_be_saved_finished_and_stopped_after_the_storyboard(self):
        self.save("Find a backup", "finder.mp4", True)
        before = {p.name: p.read_text("utf-8") for p in self.project.path("10-Demonstrations").rglob("*") if p.is_file()}
        self.save("Version 2: Find a backup on the phone", "finder-v2.mp4", False)
        self.save("Version 3: Find a backup in Teams", "finder-v3.mp4", True)
        self.assertEqual([(d["id"], d["status"]) for d in self.project.items("DEM")], [
            ("DEM-001", "final-approved"), ("DEM-002", "storyboard-approved"), ("DEM-003", "final-approved")])
        old = self.project.path("10-Demonstrations/DEM-001-finder")
        self.assertEqual([p.read_text("utf-8") for p in (old / "storyboard.md", old / "media/finder.mp4")],
                         [before["storyboard.md"], before["finder.mp4"]])
        start = self.project.path(wb.START_HERE).read_text("utf-8")
        for words in ("Demo: Find a backup (approved; [finder.mp4]", "Demo: Version 2: Find a backup on the phone (storyboard approved",
                      "Demo: Version 3: Find a backup in Teams (approved; [finder-v3.mp4]"):
            self.assertIn(words, start)

    def test_the_skill_describes_only_this_way(self):
        text = " ".join((golden.WORKBENCH_ROOT / "skills/arch-demo/SKILL.md").read_text("utf-8").split())
        for words in ("A new version of a saved demo is a new demo.", "its own entry, folder and storyboard",
                      "Read the saved storyboard (ask which demo, if unclear)",
                      '`intent` begins with the next number, first "Version 2: "', "Leave saved versions as they are.",
                      "Change prototype and video together."):
            with self.subTest(words):
                self.assertIn(words, text)


class AskedInTheRequest(ProjectCase):
    """Who clearly asks for an experiment or a demo has answered the question whether there is one."""

    def setUp(self):
        super().setUp()
        wb.start_cycle(self.project, wb.Project(self.tmp / "work"), PERSON, None, False, False, False, BOTH)
        self.fresh()

    def fresh(self):
        self.work = wb.Project(self.tmp / "work")
        return self.work

    def question(self, variant, **extra):
        place = {"topic": "TOP-business", "depthLevel": "L0", "customerAnswerable": False} if variant == "spike" else {}
        return wb.add_item_with_rules(self.work, "Q", {"variant": variant, "title": f"Which {variant}?",
                                                       "whyItMatters": "Test.", **place, **extra})["id"]

    def answer(self, question, choice=3, *flags, source="human", words=WISH, refused=None):
        code, result = self.cli("question", "answer", "--root", str(self.work.root), "--id", question, "--choice",
                                str(choice), "--by", PERSON, "--from-request", "--response-source", source,
                                *(("--text", words) if words is not None else ()), *flags)
        self.assertEqual(code == 0, refused is None, result)
        self.assertRegex(str(result), refused or "answered")
        self.fresh()

    def approve(self, checkpoint, ref, field, decision, **changes):
        entry = wb.record_approval(self.work, checkpoint, wb.TEST_AGENT, decision, [ref])
        self.work.item(ref).update({field: {k: entry[k] for k in ("by", "at", "cycle")}, **changes})
        self.work.save_register(wb.PREFIX_REGISTER[wb.prefix_of(ref)])
        self.fresh()

    def test_the_first_card_is_the_approval_of_the_plan(self):
        asked = self.question("spike")
        self.answer(asked)
        question = self.work.item(asked)
        self.assertEqual((question["status"], question["answer"]["by"], question["askedBecause"]),
                         ("answered", wb.TEST_AGENT, wb.FROM_REQUEST))
        self.assertEqual((question["answer"]["text"], question["answerEvents"][-1]["quote"]),
                         (question["options"][2]["label"], WISH))
        plan = "07-Technical-Spikes/SPK-001-x/spike-plan.md"
        wb.write_text(self.work.path(plan), "# plan\n")
        spike = wb.add_item_with_rules(self.work, "SPK", {
            "question": "Can X do Y?", "gateQuestion": asked, "timeboxHours": 1, "environment": "cowork",
            "dataPolicy": "synthetic-only", "plan": plan})["id"]
        reasons = " ".join(wb.spike_gate(self.work, spike)["reasons"])
        self.assertIn("CP4", reasons)
        self.assertNotIn("hasn't chosen", reasons)
        self.approve("CP4", spike, "approval", "plan approved", status="approved")
        self.assertEqual(wb.spike_gate(self.work, spike)["reasons"], [])

        asked = self.question("demo")
        self.answer(asked)
        demo = wb.add_item_with_rules(self.work, "DEM", {
            "type": "recorded-prototype", "status": "requested", "dataPolicy": "synthetic-only", "requestedBy": {
                "question": asked, "by": wb.TEST_AGENT, "at": wb.iso(wb.now_utc()), "cycle": "C001"}})["id"]
        wb.write_text(self.work.path(f"10-Demonstrations/{demo}-x/storyboard.md"), "Scene 1")
        self.assertFalse(wb.demo_gate(self.work, self.work.item(demo), "prototype")["allowed"])
        self.approve("CP7a", demo, "storyboardApproval", "storyboard approved", status="storyboard-approved")
        self.assertEqual(wb.demo_gate(self.work, self.work.item(demo), "prototype")["reasons"], [])
        budget = wb.question_budget(self.work)
        self.assertEqual([budget[k] for k in ("asked", "checkpointPrompts", "answeredFromRequest", "pendingGates")],
                         [0, 0, 2, []])
        check = wb.validate_tree(self.work)
        self.assertTrue(check["ok"], check["problems"])

    def test_only_a_clear_answer_of_a_person_counts(self):
        for variant in BOTH:
            asked = self.question(variant)
            for choice, flags in ((1, ()), (5, ()), (6, ("--classification", "direct"))):
                with self.subTest(variant, choice=choice):
                    self.answer(asked, choice, *flags, refused="prompted answer")
            for words in (None, "", "  "):
                with self.subTest(variant, words=words):
                    self.answer(asked, 3, words=words, refused="own words")
            self.assertEqual(self.work.item(asked)["status"], "open")
            self.answer(asked, 3, source="delegated", refused="need a human response")
            with self.assertRaisesRegex(wb.WorkbenchError, "prompted answer"):
                wb.apply_answer(self.work, asked, 3, WISH, PERSON, from_request=True,
                                transferred={"respondedAt": wb.iso(wb.now_utc()), "transfer": "T"})
            wb.mark_asked(self.fresh(), asked)
            self.answer(asked, 3, refused="prompted answer")
            wb.apply_answer(self.fresh(), asked, 1, None, PERSON)
            self.assertNotEqual(self.fresh().item(asked)["status"], "answered")

    def test_other_approvals_need_their_card(self):
        source = self.work.items("SRC")[0]["id"]
        self.answer(self.question("source-inclusion", ref=source), 2, refused="prompted answer")
        for variant in BOTH:
            asked = self.question(variant)
            self.work.item(asked)["purpose"] = "CP3"
            self.work.save_register(wb.PREFIX_REGISTER["Q"])
            with self.subTest(variant), mock.patch.object(wb, "_check_choices"), self.assertRaisesRegex(
                    wb.WorkbenchError, "prompted answer"):
                wb.apply_answer(self.fresh(), asked, 3, WISH, PERSON, from_request=True)

    def test_a_file_is_never_a_request(self):
        statement = self.work.items("EVD")[0]["id"]
        for variant in BOTH:
            code, result = self.cli("question", "answer", "--root", str(self.work.root), "--id",
                                    self.question(variant), "--choice", "3", "--evidence", statement)
            self.assertNotEqual(code, 0)
            self.assertIn("never a file", str(result))
            self.fresh()

    def test_the_gates_check_the_words_again(self):
        """An import copies the registers, and a draft can be written by hand."""
        asked = self.question("demo")
        self.answer(asked)
        demo = wb.add_item_with_rules(self.work, "DEM", {
            "type": "clickable-prototype", "status": "requested", "dataPolicy": "synthetic-only", "requestedBy": {
                "question": asked, "by": wb.TEST_AGENT, "at": wb.iso(wb.now_utc()), "cycle": "C001"}})["id"]
        event = self.work.item(asked)["answerEvents"][-1]
        self.assertEqual(wb.demo_gate(self.work, self.work.item(demo), "request")["reasons"], [])
        for change in ({"quote": None}, {"quote": " "}, {"responseSource": "delegated"}, {"responseSource": None},
                       {"transfer": "T"}, {"respondedAt": "2026-12-30T10:00:00Z"}):
            with self.subTest(change), mock.patch.dict(event, change):
                self.assertIn("nobody asked for a demo",
                              " ".join(wb.demo_gate(self.work, self.work.item(demo), "request")["reasons"]))
        with mock.patch.dict(event):
            del event["quote"]
            self.assertFalse(wb.demo_gate(self.work, self.work.item(demo), "request")["allowed"])
        with mock.patch.dict(self.work.item(asked), askedInCycle="C000", createdCycle="C000"):
            del self.work.item(asked)["answerEvents"]  # Older cycles have none, and the answer still counts.
            self.assertTrue(wb.answered(self.work, asked))
            self.assertFalse(wb.demo_gate(self.work, self.work.item(demo), "request")["allowed"])

    def test_a_diagram_walkthrough_needs_no_prototype(self):
        """Its diagrams lie in the preview until the final approval, like every other file for `media/`."""
        asked = self.question("demo")
        wb.mark_asked(self.work, asked)
        by = wb.TEST_AGENT
        wb.apply_answer(self.work, asked, 2, None, by, response_source="scripted")
        demo = wb.add_item_with_rules(self.work, "DEM", {
            "type": "diagram-walkthrough", "status": "requested", "dataPolicy": "synthetic-only",
            "requestedBy": {"question": asked, "by": by, "at": wb.iso(wb.now_utc()), "cycle": "C001"}})["id"]
        folder = f"10-Demonstrations/{demo}-x"
        item = self.work.item(demo)

        def approve(checkpoint, decision, field, status):
            entry = wb.record_approval(self.work, checkpoint, by, decision, [demo])
            item.update({field: {k: entry[k] for k in ("by", "at", "cycle")}, "status": status})
            self.work.save_register(wb.PREFIX_REGISTER["DEM"])

        wb.write_text(self.work.path(f"{folder}/storyboard.md"), "Scene 1")
        approve("CP7a", "storyboard approved", "storyboardApproval", "storyboard-approved")
        wb.write_text(self.work.path(f"{folder}/disclosures.md"), "".join(f"## {x}\n" for x in wb.DEMO_DISCLOSURES))
        item["media"] = [f"{folder}/media/overview.png"]
        with self.assertRaises(wb.WorkbenchError):
            wb.record_approval(self.work, "CP7b", by, "final media approved", [demo])
        for place in (self.work.root / ".workbench-preview" / demo, self.work.path(f"{folder}/media")):
            if place.name == "media":
                approve("CP7b", "final media approved", "finalApproval", "final-approved")
            wb.write_text(place / "overview.png", "Synthetic diagram")
        self.assertEqual(wb.demo_gate(self.work, item, "publish")["reasons"], [])
        self.assertIsNone(item.get("prototypeLink"))
        self.assertTrue(wb.validate_tree(self.work)["ok"], wb.validate_tree(self.work)["problems"])

    def test_prototype_and_video_are_one_choice(self):
        asked = self.question("demo")
        options = self.work.item(asked)["options"][1:4]
        self.assertEqual([o["label"] for o in options],
                         ["Diagram walkthrough", "Clickable prototype and video", "Working technical demo"])
        self.assertEqual([o["code"] for o in options], ["diagram-walkthrough", "simulated-prototype", "working-demo"])

    def test_a_card_with_the_earlier_words_still_works(self):
        old = ("Diagram walkthrough", "Simulated experience prototype", "Working technical demo + recording plan")
        asked = self.question("demo", forward=[{"label": label} for label in old])
        wb.mark_asked(self.work, asked)
        wb.apply_answer(self.work, asked, 3, None, PERSON)
        self.assertEqual(self.fresh().item(asked)["options"][2]["label"], old[1])
        self.assertTrue(wb.answered(self.work, asked))
        self.assertTrue(wb.validate_tree(self.work)["ok"])


class DraftSkillContracts(unittest.TestCase):
    def test_draft_work_stops_before_approval(self):
        for skill, start, end, pending in (
                ("arch-spike", "2. **Spike question.**", "Otherwise create the spike question", "leave the spike proposed"),
                ("arch-demo", "2. **Register.**", "3. **Storyboard.**", "leave the demo requested")):
            with self.subTest(skill):
                text = " ".join((golden.WORKBENCH_ROOT / f"skills/{skill}/SKILL.md").read_text("utf-8").split())
                branch = text.split(start, 1)[1].split(end, 1)[0]
                self.assertIn(f"Without the helper, {pending}", branch)
                self.assertIn("stop here", branch)


class ARequestIsTheAnswer(unittest.TestCase):
    """What only the texts can say about a clear request (#521)."""

    def test_the_skills_say_when_it_counts(self):
        def text(name):
            return " ".join((golden.WORKBENCH_ROOT / "skills" / name).read_text("utf-8").split())
        demo, spike = text("arch-demo/SKILL.md"), text("arch-spike/SKILL.md")
        orchestrator = text("arch-orchestrator/SKILL.md")
        start = orchestrator.split("2. **Lock and start")[1].split("3. **Collect")[0]
        for where, words in (
                (demo.split("1. **Demo question")[1].split("3. **Storyboard")[0], (
                    "Never ask again whether", "kind open", "choice 3")),
                (demo.split("6. **Video")[1].split("7. **Disclosures")[0], (
                    "If the person hasn't said yes or no to one yet, ask after the prototype",)),
                (spike.split("2. **Spike question")[1].split("| Choice")[0], ("Never ask again whether",)),
                (start, ("A clear request switches it on", "Only if the wish is unclear", "one sentence")),
                (start, ("a Yes adds it only for what the question names",)),
                (orchestrator.split("5. **Decide.**")[1].split("6. **Show")[0], (
                    "wants an experiment or might want one, unless they said **No** to it in step 2",)),
                (orchestrator.split("8. **Demo")[1].split("9. **Prepare")[0], (
                    "wants a demo or might want one, unless they said **No** to it in step 2",))):
            for word in words:
                with self.subTest(word):
                    self.assertIn(word, where)
        self.assertIn("in the conversation", text("arch-orchestrator/checkpoints.md"))


class TheSpikeCards(unittest.TestCase):
    def test_the_cards_show_the_failure_criterion_and_result(self):
        text = " ".join((golden.WORKBENCH_ROOT / "skills/arch-spike/SKILL.md").read_text("utf-8").split())
        for start, end, phrases in (
                ("4. **CP4.**", "5. **Gate.**",
                 ("card repeats the question, what counts as a failure and the limits",)),
                ("7. **Result.**", "8. **Update.**",
                 ("`implication`: one short sentence without IDs, what came out and what **changes in the design**",
                  "what it **doesn't prove**", "The cards of `question summary` begin with it;",
                  "begin the `question` of any other next card with it, without line breaks"))):
            section = text.split(start, 1)[1].split(end, 1)[0]
            for phrase in phrases:
                with self.subTest(section=start, phrase=phrase):
                    self.assertIn(phrase, section)


class TheVideo(unittest.TestCase):
    """The first video of a live run was a black picture without a voice, and its card came before the new file (#548)."""

    def test_the_skill_names_the_format_the_try_and_the_version(self):
        text = " ".join((golden.WORKBENCH_ROOT / "skills/arch-demo/SKILL.md").read_text("utf-8").split())
        video, final = (text.split(start)[1].split(end)[0] for start, end in (
            ("6. **Video", "7. **Disclosures"), ("8. **CP7b", "## Fallbacks")))
        voice = text.split("**You build all of it here**")[1].split("## What a good demo is")[0]
        fallback = text.split("## Fallbacks")[1].split("## Result envelope")[0]
        for part, words in ((video, ("H.264", "`yuv420p`", "`+faststart`", "Check codec, length, sound and captions",
                                     "Add the generated narration as the AAC audio track")),
                            (voice, ("Before saying there's no voice, even on the storyboard card, "
                                     "try Cowork's own audio tool",)),
                            (fallback, ("Use captions without voice only if generating the narration "
                                        "or adding it to the video failed. Say what failed.",)),
                            (final, ("own name (`...-v2.mp4`)", "the card names the files"))):
            for word in words:
                with self.subTest(word):
                    self.assertIn(word, part)

    def test_demo_guidance_keeps_the_disclosure_to_the_notice_and_opening(self):
        root = golden.WORKBENCH_ROOT / "skills/arch-demo"
        for path, phrases in (
                ("SKILL.md", ("**One notice, always visible**",
                              "A video says it once, in one short sentence at the start.",
                              "Voice and captions say the same.")),
                ("disclosure-rules.md", ("The media itself says only what `SKILL.md` asks for.",))):
            with self.subTest(path=path):
                text = " ".join((root / path).read_text("utf-8").split())
                for phrase in phrases:
                    self.assertIn(phrase, text)

    def test_both_templates_say_once_that_it_is_a_simulation(self):
        """A viewer heard and read it four times (#555)."""
        for name in ("narration-script", "storyboard"):
            path = golden.WORKBENCH_ROOT / f"skills/arch-demo/templates/{name}.template.md"
            rows = path.read_text("utf-8").split("| ---", 1)[1].splitlines()[1:4]
            with self.subTest(name):
                self.assertIn('**Always visible:** "{Simulated · invented data}"', path.read_text("utf-8"))
                self.assertEqual([bool(re.search("simulation|invented|possible design|not a finished", row)) for row in rows],
                                 [True, False, False])
                self.assertIn("hat gets better for them", rows[-1])


class CommandsRun(unittest.TestCase):
    """What a skill writes out with `workbench.py` runs as it stands. A short mention, without it, names what exists."""

    parser = wb.build_parser()

    @staticmethod
    def below(parser):
        return next((a.choices for a in parser._actions if isinstance(a, argparse._SubParsersAction)), {})

    def problem(self, text):
        """Why the helper refuses this command, or None. Placeholders get an example value."""
        name = re.match(r"(?:.*?workbench\.py\s+)?(.*)", " ".join(text.split()))[1]
        command, full = name.partition(" ")[0], re.search(r"workbench\.py\s", text)
        if command not in self.below(self.parser):
            return f"doesn't exist: {command}" if full and re.match(r"[a-z]", command) else None
        words = shlex.split(re.sub(r"<[^<>]*>", "<>", name.replace("[", " ").replace("]", " ")))
        words = [w for before, w in zip(["", *words], words) if w != "..." or before.startswith("--")]
        parser, level = self.parser, 0
        while words[level:] and words[level] in self.below(parser):
            parser, level = self.below(parser)[words[level]], level + 1
        options = {o: a for a in parser._actions for o in a.option_strings}
        unknown = [w for w in words if w.startswith("--") and w not in options]
        action = next((a for a in parser._actions if not a.option_strings and a.choices), None)
        if unknown or action and words[level:] and words[level] not in action.choices:
            return f"doesn't exist: {unknown or words[level]}"
        if not full or "--help" in words:
            return None
        for i, word in enumerate(words[1:], 1):
            option = options.get(words[i - 1])
            if option and option.nargs != 0 and not word.startswith("--"):
                given = [part for part in word.split("|") if part not in ("<>", "...", "N")]
                if option.choices and set(given) - set(option.choices):
                    return f"{words[i - 1]} doesn't take {given}"
                if option.choices or option.type is int:
                    words[i] = str(given[0] if given else [*option.choices][0] if option.choices else 1)
        errors = io.StringIO()
        try:
            with contextlib.redirect_stderr(errors):
                self.parser.parse_args(words)
        except SystemExit:
            return errors.getvalue().strip().splitlines()[-1]

    def test_every_command_of_the_skills(self):
        checked, problems = 0, []
        for path in sorted((golden.WORKBENCH_ROOT / "skills").rglob("*.md")):
            text = path.read_text("utf-8")
            blocks = re.findall(r"^\s*```(?:text|powershell|bash)?\n(.*?)```", text, re.M | re.S)
            spans = re.findall(r"`([^`]+)`", re.sub(r"^\s*```.*?^\s*```", "", text, flags=re.M | re.S))
            for command in [*spans, *(line for block in blocks for line in block.splitlines() if "workbench.py" in line)]:
                checked += 1
                if problem := self.problem(command):
                    problems.append(f"{path.parent.name}/{path.name}: {command}: {problem}")
        self.assertFalse(problems, "\n".join(problems))
        self.assertGreater(checked, 500)

    def test_an_incomplete_or_wrong_command_is_noticed(self):
        for text, expected in (
                ('workbench.py approve --checkpoint CP4 --by "<name>" --decision "x" --ref SPK-###', "--root"),
                ("workbench.py gate demo --root <work> --id DEM-### --stage draft", "draft"),
                ("workbench.py aprove --root <work> --checkpoint CP4", "aprove"), ("workbench.py cycle begin", "begin"),
                ("workbench.py cycle delta", "--record"), ("workbench.py next-id <PREFIX>", "--root"),
                ("cycle start --switch demo", "--switch"), ("cycle begin --user <name>", "begin")):
            with self.subTest(text):
                self.assertIn(expected, self.problem(text) or "")
        for text in ("cycle start --enable demo", "workbench.py <command>", "tools/workbench.py", "render", "gate demo", "workbench.py gate demo --root <work> --id DEM-### --stage request|publish"):
            self.assertIsNone(self.problem(text), text)


if __name__ == "__main__":
    unittest.main()
