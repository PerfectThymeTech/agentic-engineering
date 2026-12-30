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
        self.assertIn("Switched on for this project", wb.short_summary(work))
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
        self.assertNotIn("Switched on", wb.short_summary(work))
        self.preflight()

    def test_nothing_is_switched_on_in_an_open_cycle(self):
        self.assertEqual(self.start()[0], 0)
        code, result = self.start("--resume", "--enable", "demo")
        self.assertNotEqual(code, 0)
        self.assertIn("--enable demo", str(result))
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

    def test_a_direct_save_switches_them_on(self):
        work = self.tmp / "direct"
        self.command("cycle", "start", "--record", str(self.root), "--work", str(work), "--user", PERSON)
        work = wb.Project(work)
        self.write_pages(work)
        uploads.deliver_review(work)
        self.assertEqual(wb.summarize_cycle(self.project, work)["switchedOn"], ["spike", "demo"])
        self.assertEqual(self.on(), [])
        self.commit(work)
        self.assertEqual(self.on(), ["spike", "demo"])

    def test_an_upload_switches_them_on(self):
        output, _ = self.handoff()
        uploads.upload(output, self.target())
        self.transfer("preflight")
        pc = self.tmp / "pc"
        self.transfer("import", "--work", str(pc))
        self.assertEqual((self.on(), self.on(pc)), ([], ["spike", "demo"]))
        self.commit(wb.Project(pc))
        self.assertEqual(self.on(), ["spike", "demo"])

    def test_a_draft_written_by_hand_can_do_it_too(self):
        draft = self.manual_draft(buildId=None, skillVersions=None, baseDigest=None, baseFilesDigest=None)
        staged = self.tmp / "staged"
        self.command("cycle", "stage", "--record", str(self.root), "--draft", str(draft), "--work", str(staged),
                     "--user", PERSON)
        self.assertEqual((self.on(), self.on(staged)), ([], ["spike", "demo"]))
        entry = draft / "11-Cycle-History/C001/cycle.json"
        wb.write_json(entry, {**wb.read_json(entry), "enabled": ["mcp"]})
        self.command("cycle", "stage", "--record", str(self.root), "--draft", str(draft), "--work", str(self.tmp / "no"),
                     "--user", PERSON, ok=False)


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

    def answer(self, question, choice=3, *flags, source="human", refused=None):
        code, result = self.cli("question", "answer", "--root", str(self.work.root), "--id", question, "--choice",
                                str(choice), "--by", PERSON, "--from-request", "--response-source", source, *flags)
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
            for choice, words in ((1, ()), (5, ("--text", "Why")), (6, ("--text", "Maybe", "--classification", "direct"))):
                with self.subTest(variant, choice=choice):
                    self.answer(asked, choice, *words, refused="prompted answer")
            self.answer(asked, 3, source="delegated", refused="need a human response")
            with self.assertRaisesRegex(wb.WorkbenchError, "prompted answer"):
                wb.apply_answer(self.work, asked, 3, None, PERSON, from_request=True,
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
                wb.apply_answer(self.fresh(), asked, 3, None, PERSON, from_request=True)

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


class CommandsRun(unittest.TestCase):
    """What a skill writes out with `workbench.py` and options runs as it stands. A short mention names what exists."""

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
        if not full or "--help" in words or not any(w.startswith("--") for w in words):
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
                ("cycle start --switch demo", "--switch"), ("cycle begin --user <name>", "begin")):
            with self.subTest(text):
                self.assertIn(expected, self.problem(text) or "")
        for text in ("cycle start --enable demo", "workbench.py <command>", "tools/workbench.py", "render", "workbench.py gate demo", "workbench.py gate demo --root <work> --id DEM-### --stage request|publish"):
            self.assertIsNone(self.problem(text), text)


if __name__ == "__main__":
    unittest.main()
