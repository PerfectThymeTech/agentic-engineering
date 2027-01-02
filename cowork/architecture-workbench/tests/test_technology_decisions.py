"""Issue #425: the Workbench asks what a solution needs and decides the technology itself."""

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import golden
from support import ProjectCase, review_and_pack, supply_views, wb
from test_review_fixes import decision

PERSON = "Test Lead"
SKILLS = golden.WORKBENCH_ROOT / "skills"
LIST = SKILLS / "_shared" / "technology-decisions.md"
BANK = SKILLS / "arch-clarify" / "question-bank"
FAMILIES = ("AI platform", "Runtime", "Data store", "Integration")
# These questions ask for a fact, so an answer may name what people already have.
FACT_QUESTIONS = {"QB-CST-03"}
# Candidates without a product name. Every other candidate must be known to the helper.
GENERIC = {"Existing system", "Ready-made connectors of the chosen runtime", "Own code for the connection"}
SHORT_NAMES = ("M365 Copilot", "Copilot Studio", "AI Foundry", "Azure AI Foundry", "Microsoft Foundry", "Foundry",
               "Foundry Agent Service", "a declarative agent", "a Logic App", "a Function App", "an Azure Function",
               "a Container App", "Microsoft Lists", "a SharePoint list", "Dataverse", "SQL Database", "Service Bus",
               "Event Grid", "APIM")


def example(name: str) -> tuple[dict[str, str], dict[str, str | None]]:
    """The facts of an example project and the technologies that they must lead to."""
    expected = golden.read(name, "expected.json")
    return expected["facts"], next(c["value"] for c in expected["afterCycle"] if c["check"] == "technology-decisions")


def bank() -> dict[str, dict]:
    questions, current = {}, None
    for path in sorted(BANK.glob("*.md")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if match := re.match(r"### (QB-[A-Z]+-\d+) · (.+)", line):
                current = questions.setdefault(match[1], {"title": match[2], "answers": {}, "file": path.name})
            elif current is not None and (match := re.match(r"  - \*\*([A-C])\. (.+?)\*\*: (.+)", line)):
                current["answers"][match[1]] = match[2]
                current.setdefault("effects", {})[match[1]] = match[3]
            elif current is not None and (match := re.match(r"- \*\*([^:*]+):\*\* ?(.*)", line)):
                current[match[1]] = match[2]
    return questions


def sections() -> dict[str, str]:
    parts = re.split(r"(?m)^## ", LIST.read_text(encoding="utf-8"))
    return {part.split("\n", 1)[0].strip(): part for part in parts[1:]}


def codes(cell: str) -> set[tuple[str, str]]:
    return {(question, letter) for question, letters in re.findall(r"`(QB-[A-Z]+-\d+)` ([A-C](?:, [A-C])*)", cell)
            for letter in letters.split(", ")}


def candidates(family: str) -> list[tuple[str, set[tuple[str, str]]]]:
    rows = re.findall(r"(?m)^\| \d+ \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$", sections()[family])
    return [(name.strip(), codes(ruled_out)) for name, ruled_out, _check in rows]


class SharedList(unittest.TestCase):
    def test_every_decision_names_facts_and_candidates_that_the_bank_knows(self):
        questions = bank()
        for family in FAMILIES:
            with self.subTest(family=family):
                found = candidates(family)
                self.assertGreaterEqual(len(found), 3)
                used = set().union(*(rules for _, rules in found))
                asked = set(re.findall(r"`(QB-[A-Z]+-\d+)`", sections()[family]))
                self.assertTrue(asked)
                self.assertEqual(asked - set(questions), set())
                self.assertEqual({(q, a) for q, a in used if a not in questions[q]["answers"]}, set())

    def test_every_fact_that_rules_a_candidate_out_is_also_asked_for(self):
        for family in FAMILIES:
            facts = sections()[family].split("| # | Candidate |")[0]
            for name, rules in candidates(family):
                for question, _ in rules:
                    with self.subTest(family=family, candidate=name):
                        self.assertIn(f"`{question}`", facts)

    def test_the_list_names_what_to_look_up_and_no_limits_or_prices(self):
        text = LIST.read_text(encoding="utf-8")
        self.assertIn("arch-research", text)
        self.assertNotRegex(text, r"(?i)[€$]|\b(EUR|USD)\b|\d+\s?(%|GB|MB|users|requests|calls|items|records|minutes|per )")

    def test_the_facts_of_the_examples_lead_to_the_expected_technologies(self):
        for name in golden.TECHNOLOGY_EXAMPLES:
            facts, expected = example(name)
            for family, technology in expected.items():
                with self.subTest(example=name, family=family):
                    left = [c for c, ruled_out in candidates(family) if not ruled_out & set(facts.items())]
                    self.assertTrue(left)
                    self.assertIn(technology or "No AI", left[0])

    def test_without_a_need_for_ai_no_ai_platform_is_left(self):
        left = [c for c, ruled_out in candidates("AI platform") if ("QB-AI-01", "C") not in ruled_out]
        self.assertEqual(len(left), 1)
        self.assertTrue(left[0].startswith("No AI"))


class QuestionBank(unittest.TestCase):
    def test_no_question_offers_a_technology(self):
        questions = bank()
        self.assertEqual(len(questions), 135)
        for identifier, question in questions.items():
            with self.subTest(question=identifier):
                self.assertEqual(sorted(question["answers"]), ["A", "B", "C"])
                if identifier not in FACT_QUESTIONS:
                    for text in (question["title"], *question["answers"].values()):
                        self.assertFalse(wb.names_technology(text), text)

    def test_questions_about_deciding_facts_explain_the_effect_without_a_product(self):
        questions = bank()
        deciding = set(re.findall(r"`(QB-[A-Z]+-\d+)`", "".join(sections()[f] for f in FAMILIES)))
        for identifier in sorted(deciding):
            with self.subTest(question=identifier):
                self.assertTrue(questions[identifier]["Explain (choice 5)"].strip())
                if identifier not in FACT_QUESTIONS:
                    self.assertFalse(wb.names_technology(questions[identifier]["Explain (choice 5)"]))
                    for effect in questions[identifier]["effects"].values():
                        self.assertFalse(wb.names_technology(effect), effect)


class TechnologyQuestions(ProjectCase):
    def warnings(self, title, *labels):
        return wb.add_item_with_rules(self.project, "Q", {
            "topic": "TOP-business", "depthLevel": "L0", "title": title, "whyItMatters": "Test.",
            "forward": [{"label": label} for label in labels]})["warnings"]

    def test_a_question_that_offers_a_technology_returns_a_warning(self):
        for title, labels in (
                ("How should the finder run?", ("Power Automate cloud flows", "A small hosted service", "Both")),
                ("Where should the skills live?", ("Keep the spreadsheet", "A SharePoint list", "A small database")),
                ("Do you confirm Azure Functions as the runtime?", ("Yes", "No", "Later")),
                ("Should the finder use AI or an agent at all?", ("Rules only", "Suggestions", "An agent")),
                ("How is a backup chosen?", ("No AI: fixed rules", "A ranking", "By hand"))):
            with self.subTest(title=title):
                found = self.warnings(title, *labels)
                self.assertTrue(any("ask for the fact" in w for w in found), found)

    def test_a_question_about_a_fact_returns_no_warning(self):
        self.assertEqual(self.warnings("Who will maintain the solution?", "People who configure tools",
                                       "Developers", "A partner"), [])
        self.assertEqual(self.warnings("Where do people work when they need it?", "In Microsoft 365, such as Teams",
                                       "In a browser", "In a business application"), [])

    def test_the_helper_knows_every_candidate_and_the_common_short_names(self):
        listed = {name for family in FAMILIES for name, _ in candidates(family)}
        self.assertEqual(GENERIC - listed, set(), "a generic name is no longer in the list")
        for name in sorted(listed - GENERIC) + list(SHORT_NAMES):
            with self.subTest(name=name):
                self.assertTrue(wb.names_technology(f"Should it run on {name}?"))
        for text in ("Our foundry casts brakes", "People maintain a list", "The function of the team", "An event"):
            with self.subTest(text=text):
                self.assertFalse(wb.names_technology(text))

    def test_the_short_names_of_the_request_return_a_warning(self):
        found = self.warnings("Which platform should be used?", "AI Foundry", "M365 Copilot", "Something else")
        self.assertTrue(any("ask for the fact" in w for w in found), found)

    def test_the_skill_treats_an_undecided_technology_in_a_source_as_a_decision(self):
        text = (SKILLS / "arch-clarify" / "SKILL.md").read_text(encoding="utf-8")
        for phrase in ("`technology-decisions.md`", "A source that lists a technology as undecided names a decision"):
            self.assertTrue(phrase in " ".join(text.split()), phrase)


class SkillTexts(unittest.TestCase):
    @staticmethod
    def text(name):
        return " ".join((SKILLS / name).read_text(encoding="utf-8").split())

    def test_the_workbench_decides_and_people_keep_their_approvals(self):
        options = self.text("arch-options/SKILL.md")
        self.assertFalse("never decides" in options or "You never pick the answer" in options)
        self.assertTrue("You decide every technology" in options)
        self.assertTrue("--objection" in options and "--reason" in options)
        checkpoints = self.text("arch-orchestrator/checkpoints.md")
        for row in ("CP5 | Accept an ADR with a named decider", "CP8 | Confirm the commit summary"):
            self.assertTrue(row in checkpoints, row)

    def test_no_skill_asks_a_person_to_select_a_technology(self):
        for path in sorted(SKILLS.glob("*/**/*.md")):
            text = " ".join(path.read_text(encoding="utf-8").split())
            for phrase in ("ask for their judgment", "the person selects or defers", "design trade-offs",
                           "which integration pattern", "Microsoft product selection", "gives Microsoft guidance"):
                self.assertFalse(phrase in text, f"{path.relative_to(SKILLS)}: {phrase}")

    def test_the_decision_text_has_every_part(self):
        text = LIST.read_text(encoding="utf-8")
        for part in ("Decision: ", "Why: ", "Deciding facts:\n- ", "This would change it: ", "You can object at any time.",
                     "Provisional: ", "Missing:\n- ", "Check before acceptance:\n- "):
            self.assertTrue(part in text, part)

    def test_rules_from_the_long_live_test(self):
        for issue, name, start, end, parts in (
                ("#618", "arch-meeting/SKILL.md", "2. **Agenda**", "Prioritize",
                 ("actions and open items of the last agenda", "only if a source or an answer says")),
                ("#618", "arch-review/review-checklist.md", "| MP-02 |", "| FE-01 |", ("last agenda", "| You |")),
                ("#619", "arch-orchestrator/SKILL.md", "description:", "compatibility:",
                 ("run an experiment", "try something out", "demo", "new files or answers", "without any hint")),
                ("#619", "arch-orchestrator/SKILL.md", "1. **Open the exact folder first**", "2. **", ("ask once",)),
                ("#620", "arch-clarify/SKILL.md", "**One question asks one thing.**", "For each fact in",
                 ("only what is missing", "said that they don't know", "goes to the meeting")),
                ("#635", "_shared/technology-decisions.md", "**Corrected facts.**", "**First conversation.**",
                 ("with the same option", "stays accepted", "If a demo shows the old value")),
                ("#636", "arch-clarify/SKILL.md", "2. **Candidates.**", "For each remaining",
                 ("as `related`: read them", "ask only for the rest")),
                ("#637", "arch-meeting/SKILL.md", "**Write only**", "**Source content",
                 ("every page that the person asks for", "never an action for somebody else")),
                ("#637", "arch-review/review-checklist.md", "| MP-02 |", "| FE-01 |", ("no page that the person asked for",)),
                ("#638", "arch-meeting/SKILL.md", "2. **Agenda**", "Prioritize",
                 ("the available days until a deadline", "scope for each date as a decision")),
                ("#669, #675", "arch-meeting/SKILL.md", "2. **Agenda**", "Prioritize",
                 ("the amount and the time for each item, and whether it fits", "a notice period or a check must come first")),
                ("#674", "arch-discovery/SKILL.md", "Register risks (RSK-###)", "Cite every statement",
                 ("grows already", "`due` (before the meeting)")),
                ("#675", "arch-options/SKILL.md", "2. **Criteria first.**", "3. **", ("`arch-meeting`, step 2", "gets no points for it")),
                ("#679", "arch-orchestrator/SKILL.md", "After a new or changed must,", "Has a result",
                 ("every decision", "`arch-research`", "it holds with new facts and a new *Why*", "decided again", "`obsolete`")),
                ("#676", "arch-meeting/SKILL.md", "2. **Agenda**", "Prioritize", ("Compare each item, old or new, with all answers",)),
                ("#681", "arch-meeting/SKILL.md", "2. **Agenda**", "Prioritize", ("name the person, the date and the reason",)),
                ("#684", "arch-review/SKILL.md", "3. **Read what still counts.**", "4. **", ("--results -`", "every entry in `read`")),
                ("#687", "arch-review/SKILL.md", "3. **Read what still counts.**", "4. **", ("open the files it names", "a wish and a binding rule that covers it", "allowed\" and the rule")),
                ("#703", "arch-review/SKILL.md", "3. **Read what still counts.**", "4. **",
                 ("each promise on a page for", "every open risk, question and contradiction, also the old", "with its condition")),
                ("#624", "arch-adr/SKILL.md", "which ones `openChecks` returned.", "Show the complete",
                 ("Add each one as a question for the person who can settle it", "unless an equal one exists")),
                ("#625", "arch-clarify/SKILL.md", "**Money, success and failure.**", "Before you choose the next card",
                 ("what decides how a must works", "whether a source may be used", "The round offers it")),
                ("#626", "arch-options/SKILL.md", "4. **Compare.**", "5. **", ("calculation and source", "In the chat, name only")),
                ("#626", "arch-review/review-checklist.md", "| EV-07 |", "| You |", ("with calculation and source",)),
                ("#621", "arch-adr/SKILL.md", "3. **CP5: acceptance.**", "| Choice |",
                 ("If a source says who accepted it, choice 2 names that person and the source",
                  "the user's own name only if nobody else accepted it")),
                ("#630", "arch-demo/SKILL.md", "3. **Storyboard.**", "4. **CP7a.**",
                 ("Search the web for each invented name", "replace it if it exists", "Without web search")),
                ("#631", "arch-demo/SKILL.md", "- **It's true to the design.**", "- **One notice",
                 ("Leave out what is still undecided", "that it's open, without a second notice")),
                ("#632", "arch-demo/SKILL.md", "5. **Prototype first**", "6. **Video",
                 ("at phone width", "browser of `diagrams draw`", "`/opt/docgen-browsers/chromium_headless_shell-*`")),
                ("#632", "arch-demo/SKILL.md", "8. **CP7b.**", "## Fallbacks", ("only what you checked",)),
                ("#633", "arch-adr/SKILL.md", "3. **CP5: acceptance.**", "| Choice |",
                 ("**A yes that comes too early:**", "don't ask again", "run it for each one", "a statement or question of its own",
                  "names something that the current page doesn't have, change the page first or ask")),
                ("#634", "arch-clarify/question-contract.md", "**When two statements are no contradiction.**", "## ",
                 ("without a conflict or a card", "a wish or an opinion against a rule in force",
                  "until somebody who may change it does so", "tells the person why not")),
                ("#634", "arch-context/SKILL.md", "**Contradiction**", "add both items", ("`question-contract.md`",))):
            text = self.text(name)
            self.assertEqual(text.count(start), 1, issue)
            rule = text.partition(start)[2].partition(end)[0]
            for part in parts:
                with self.subTest(issue=issue, part=part):
                    self.assertIn(part, rule)

    def test_a_decision_says_why_it_departs_from_its_own_condition(self):
        text = self.text("_shared/technology-decisions.md").partition("**Decide again.**")[2].partition(" **")[0]
        for part in ("the earlier routes", "has come true", "`ruledOutBy`", "under *Why*", "outweighs it"):
            self.assertIn(part, text)
        row = next(line for line in self.text("arch-review/review-checklist.md").split("| DQ-")[1:] if line.startswith("06 "))
        self.assertIn("earlier condition", row)

    def test_a_rule_in_force_does_not_become_doubtful_by_its_age(self):
        rule = self.text("arch-context/confidence-rubric.md").partition("**Age lowers confidence.**")[2].partition(" - **")[0]
        before, exception, after = rule.partition("This doesn't apply to rules in")
        self.assertIn("Older than 90 days: `freshness: possibly-stale` and at most `low`", before)
        self.assertTrue(exception)
        for part in ("policy, contract, manual or standard that is in force", "end or review date has passed",
                     "another source contradicts"):
            self.assertIn(part, after)
        step = self.text("arch-context/SKILL.md").partition("**Freshness.**")[2].partition(" 9. ")[0]
        self.assertIn("older than 90 days", step)
        self.assertIn("rules in force", step)

    def test_question_contract_allows_products_only_to_ask_for_facts(self):
        contract = self.text("arch-clarify/question-contract.md")
        self.assertIn("existing licences, tools in use or prescribed technologies", contract)
        self.assertIn("Never ask anyone to choose, confirm or rank a technology", contract)


class HandOver(ProjectCase):
    golden_name = "rich-context"

    def setUp(self):
        super().setUp()
        self.work = self.start_cycle(PERSON)
        self.assertEqual(self.cli("assess", "--root", str(self.work.root), "--handoff")[0], 0)
        self.dp = decision(self.work)

    def lead(self, title="Who will maintain it?", **extra):
        return wb.add_item_with_rules(self.work, "Q", {
            "topic": "TOP-business", "depthLevel": "L0", "title": title, "whyItMatters": "Test.",
            "audience": "technical-lead", "blocks": [self.dp],
            "forward": [{"label": label} for label in ("Office staff", "Developers", "A partner")], **extra})["id"]

    def customer(self, title="Who will maintain it?"):
        return self.lead(title, audience="customer", blocks=[],
                         verifyWith={"stakeholderRole": "Operations lead", "targetMeeting": "TBD"})

    def assert_replaced(self, old, new):
        work = self.work
        self.assertNotIn(old, [q["id"] for q in wb._open_information(work)])
        self.assertNotIn(old, wb.render_backlog(work))
        batch = wb.next_batch(work)
        self.assertNotIn(old, [e["id"] for e in batch["ask"] + batch["forMeeting"]] + batch["blockers"])
        self.assertEqual(wb.unresolved(work, work.item(self.dp)), [new])
        self.assertIn(old, wb.prerequisites(work, work.item(self.dp), historical=True))
        self.assertEqual(work.item(old)["supersededBy"], new)
        with self.assertRaises(wb.WorkbenchError):
            wb.mark_asked(work, old)

    def test_a_question_that_was_never_asked_is_replaced(self):
        old, new = self.lead("How should it run?"), self.customer()
        wb.link_follow_up(self.work, old, new)
        self.assertEqual(self.work.item(old)["status"], "open")
        self.assert_replaced(old, new)

    def test_a_skipped_question_goes_to_the_customer_and_keeps_its_round(self):
        work = self.work
        old = self.lead()
        wb.technical_round(work, "start", PERSON, None)
        wb.mark_asked(work, old)
        wb.apply_answer(work, old, None, None, PERSON)
        before = {k: work.item(old).get(k) for k in ("status", "answer", "answerEvents", "technicalRound", "audience")}
        asked = wb.question_budget(work)["asked"]
        new = self.customer()
        wb.link_follow_up(work, old, new)
        self.assertEqual({k: work.item(old).get(k) for k in before}, before)
        self.assertEqual(wb.question_budget(work)["asked"], asked)
        self.assert_replaced(old, new)
        self.assertIn(new, wb.render_backlog(work))
        self.assertEqual([p for p in wb.lint_tree(work)["problems"] if old in p or "round" in p], [])
        wb.apply_answer(work, new, 2, None, PERSON, from_request=True)
        self.assertEqual(wb.unresolved(work, work.item(self.dp)), [])

    def test_a_question_of_an_earlier_cycle_is_replaced_by_an_answered_fact(self):
        old, new = self.lead("Where should the data live?"), self.customer("Who looks after the data?")
        self.work.item(old)["createdCycle"] = "C000"
        wb.apply_answer(self.work, new, 2, None, PERSON, from_request=True)
        wb.link_follow_up(self.work, old, new)
        self.assertEqual(wb.unresolved(self.work, self.work.item(self.dp)), [])
        self.assertTrue(any("replaced by" in h["change"] for h in self.work.item(old)["history"]))

    def test_answers_approvals_and_circles_are_refused(self):
        work = self.work
        old, new = self.lead("How should it run?"), self.customer()
        wb.apply_answer(work, new, 2, None, PERSON, from_request=True)
        gate = wb.add_item_with_rules(work, "Q", {"variant": "source-inclusion", "title": "Include it?",
                                                  "whyItMatters": "Test.", "ref": work.items("SRC")[0]["id"]})["id"]
        for parent, child in ((new, old), (gate, old), (old, gate), (old, old), (old, "Q-999")):
            with self.subTest(parent=parent, child=child), self.assertRaises(wb.WorkbenchError):
                wb.link_follow_up(work, parent, child)
            self.assertNotIn("supersededBy", work.item(parent))
        third = self.customer("Who else could maintain it?")
        wb.link_follow_up(work, old, third)
        with self.assertRaises(wb.WorkbenchError):
            wb.link_follow_up(work, third, old)
        self.assertNotIn("supersededBy", work.item(third))


REASON = "Why: few fixed steps, and office staff can maintain it.\n\nThis would change it: own calculations."
SUCCESSOR_REASON = "Why: the team can run it.\n\nThis would change it: no such team, then a simpler tool."


class DecisionCase(ProjectCase):
    """A project with enough facts for a design and one technology decision."""

    golden_name = "rich-context"
    names = ("Power Automate", "Azure Logic Apps", "Azure Functions")

    def setUp(self):
        super().setUp()
        self.work = self.start_cycle(PERSON)
        self.assertEqual(self.cli("assess", "--root", str(self.work.root), "--handoff")[0], 0)

    def point(self, names=None, scores=((3, 2), (2, 2), (1, 3)), rec=0, conditional=False, ruled_out=(), **extra):
        work = self.work
        number = len(work.items("DP")) + 1
        dp = f"DP-{number:03d}"
        options = [wb.add_item_with_rules(work, "OPT", {
            "decisionPoint": dp, "name": name, "reversibility": "easy", "status": "candidate",
            "scores": {"Simple to run": simple, "Load": load},
            **({"ruledOutBy": list(ruled_out[i])} if i < len(ruled_out) and ruled_out[i] else {})})["id"]
            for i, (name, (simple, load)) in enumerate(zip(names or self.names, scores))]
        return wb.add_item_with_rules(work, "DP", {
            "id": dp, "title": "Runtime", "options": options, "blockedBy": [], "status": "proposed",
            "facts": [work.items("EVD")[0]["id"]],
            "criteria": [{"name": "Simple to run", "ref": None, "weight": 3}, {"name": "Load", "ref": None, "weight": 1}],
            "recommendation": self.advice(options, rec, conditional), "earliest": None, **extra})["id"]

    @staticmethod
    def advice(options, rec=0, conditional=False, conditions=("Who maintains it (Operations lead can know it)",)):
        if not conditional:
            return {"option": options[rec], "conditional": False, "conditions": []}
        order = [options[rec], *(o for o in options if o != options[rec])]
        return {"option": options[rec], "conditional": True, "conditions": list(conditions),
                "routes": [{"when": f"case {i} of {', '.join(conditions)}", "option": o} for i, o in enumerate(order)]}

    def decide(self, dp, option=0, reason=REASON, *flags):
        result = self.cli("option", "select", "--root", str(self.work.root), "--dp", dp, "--option",
                          self.work.item(dp)["options"][option], "--reason", reason, *flags)
        self.fresh()
        return result

    def fresh(self):
        self.work = wb.Project(self.work.root)
        return self.work

    def fact(self, dp, title="Who maintains it?"):
        return wb.add_item_with_rules(self.work, "Q", {
            "topic": "TOP-business", "depthLevel": "L0", "title": title, "whyItMatters": "Test.", "blocks": [dp],
            "verifyWith": {"stakeholderRole": "Operations lead", "targetMeeting": "TBD"},
            "forward": [{"label": label} for label in ("Office staff", "Developers", "A partner")]})["id"]

    def messages(self, kind="problems"):
        return " ".join(m for m in wb.lint_tree(self.work)[kind] if "DP-001" in m)

    def save(self):
        if wb.question_budget(self.work)["deciding"]:
            wb.stop_clarification(self.work, "person-stopped", PERSON)
        review_and_pack(self.work)
        wb.commit_cycle(self.project, self.work, PERSON)
        self.project = wb.Project(self.root)
        self.work = wb.Project(self.tmp / f"work-{len(self.project.cycle_dirs())}")

    def advise(self, dp, **changes):
        point = self.work.item(dp)
        point["recommendation"] = self.advice(point["options"], **changes)
        wb._recommendation_section(self.work, point, True)
        wb.touch(point, self.work.open_cycle())
        self.work.save_register(wb.PREFIX_REGISTER["DP"])

    def adr(self, dp, option=0, supersedes=None):
        path = f"05-Decisions/ADR-{len(self.work.items('ADR')) + 1:03d}-runtime.md"
        fields = {"title": "Runtime", "file": path, "decisionPoint": dp,
                  "chosenOption": self.work.item(dp)["options"][option]}
        if supersedes or self.work.item(dp).get("adr"):
            fields["supersedes"] = supersedes or self.work.item(dp)["adr"]
        adr = wb.add_item_with_rules(self.work, "ADR", fields)["id"]
        wb.write_text(self.work.path(path), "# Runtime\n- **Status:** proposed\n" + "\n".join(wb.ADR_SECTIONS))
        return adr


class WorkbenchDecides(DecisionCase):
    def refused(self, dp, text, *args):
        before = self.work.path(wb.PREFIX_REGISTER["DP"]).read_bytes()
        code, result = self.decide(dp, *args)
        self.assertNotEqual(code, 0)
        self.assertIn(text, str(result))
        self.assertEqual(self.work.path(wb.PREFIX_REGISTER["DP"]).read_bytes(), before)

    def test_the_decision_is_the_workbenchs_own_and_no_approval(self):
        dp = self.point()
        code, result = self.decide(dp)
        self.assertEqual(code, 0, result)
        point = self.fresh().item(dp)
        self.assertEqual(point["kind"], "technology")
        self.assertEqual((point["selection"]["by"], point["selection"]["reason"]), ("workbench", REASON))
        self.assertNotIn("question", point["selection"])
        self.assertEqual(point["status"], "proposed")
        self.assertEqual([self.work.item(o)["status"] for o in point["options"]], ["selected", "rejected", "rejected"])
        self.assertEqual(wb.approvals_for(self.work, "CP3", dp), [])
        self.assertEqual(point["history"][-1]["by"], "workbench")
        self.assertEqual([m for m in wb.lint_tree(self.work)["problems"] if dp in m], [])

    def test_selection_schema_distinguishes_workbench_from_legacy_choices(self):
        point = self.work.item(self.point())
        choice = {"option": point["options"][0], "by": "workbench", "at": "2026-01-01T00:00:00Z"}
        for field in ("selection", "pendingSelection"):
            for value, valid in ((None, True), (choice, False), ({**choice, "reason": " "}, False),
                                 ({**choice, "reason": REASON}, True),
                                 ({**choice, "reason": REASON, "question": "Q-001"}, False),
                                 ({**choice, "by": PERSON, "question": "Q-001"}, True)):
                with self.subTest(field=field, value=value):
                    errors = wb.schemas().validate({**point, field: value}, "option", "decisionPoint")
                    self.assertEqual(not errors, valid, errors)

    def test_the_name_workbench_is_never_a_person(self):
        for name in ("workbench", "Workbench", "the Workbench"):
            self.assertFalse(wb.is_named_person(name))

    def test_a_decision_needs_a_reason_and_the_recommended_option(self):
        dp = self.point()
        self.refused(dp, "reason", 0, " ")
        self.refused(dp, "recommended", 1)
        self.refused(dp, "--by", 0, REASON, "--by", PERSON)

    def test_an_open_fact_needs_a_conditional_recommendation(self):
        dp = self.point()
        fact = self.fact(dp)
        self.refused(dp, fact)
        point = self.work.item(dp)
        point["recommendation"] = self.advice(point["options"], conditional=True, conditions=[fact])
        self.work.save_register(wb.PREFIX_REGISTER["DP"])
        self.assertEqual(self.decide(dp)[0], 0)
        self.assertTrue(wb.is_provisional(self.fresh(), self.work.item(dp)))

    def test_only_a_technology_decision(self):
        dp = self.point(("Every change is approved", "Only large changes", "Checked afterwards"))
        self.assertNotIn("kind", self.work.item(dp))
        self.refused(dp, "CP3")
        other = self.point(("PostgreSQL", "MariaDB", "Files"), kind="technology")
        self.assertEqual(self.decide(other)[0], 0)

    def test_a_ruled_out_option_cannot_win_with_the_highest_total(self):
        fact = self.fact("DP-001", "Which rules apply?")
        wb.apply_answer(self.work, fact, 2, None, PERSON, from_request=True)
        dp = self.point(ruled_out=((fact,),), rec=1)
        self.assertEqual(self.decide(dp, 1)[0], 0)
        loser = self.point(ruled_out=((fact,),), rec=0)
        self.refused(loser, "ruled out")

    def test_a_prescribed_technology_wins_with_a_lower_total(self):
        rule = wb.add_item_with_rules(self.work, "DRV", {
            "type": "constraint", "statement": "Azure Functions is prescribed.", "priority": "must",
            "topics": ["TOP-delivery"], "sourceRefs": [self.work.items("EVD")[0]["id"]]})["id"]
        dp = self.point(ruled_out=((rule,), (rule,)), rec=2)
        self.assertEqual(self.decide(dp, 2)[0], 0)

    def test_unknown_references_do_not_rule_an_option_out(self):
        with self.assertRaisesRegex(wb.WorkbenchError, "Q-999"):
            self.point(ruled_out=(("Q-999",),), rec=1)

    def test_on_a_tie_the_recommended_leader_is_accepted(self):
        dp = self.point(scores=((3, 2), (3, 2), (1, 3)))
        self.assertEqual(self.decide(dp)[0], 0)
        rule = self.point(("Approve all", "Approve some", "Approve none"), scores=((3, 2), (3, 2), (1, 3)))
        with self.assertRaisesRegex(wb.WorkbenchError, "tie"):
            wb.recommendation_text(self.work, self.work.item(rule))

    def test_no_card_asks_a_person_for_a_technology_and_a_rule_still_has_one(self):
        card = {"purpose": "CP3", "title": "Which option?", "whyItMatters": "Test.", "topic": "TOP-business",
                "depthLevel": "L0"}
        with self.assertRaisesRegex(wb.WorkbenchError, "option select"):
            wb.add_item_with_rules(self.work, "Q", {**card, "ref": self.point()})
        rule = self.point(("Every change is approved", "Only large changes", "Checked afterwards"))
        gate = wb.add_item_with_rules(self.work, "Q", {**card, "ref": rule, "blocks": [rule]})["id"]
        wb.mark_asked(self.work, gate)
        wb.apply_answer(self.work, gate, 2, None, PERSON)
        wb.select_option(self.work, rule, self.work.item(rule)["options"][0], PERSON)
        self.assertTrue(wb._bound_selection(self.work, self.work.item(rule)))
        self.assertEqual(len(wb.approvals_for(self.work, "CP3", rule)), 1)

    def test_a_forged_decision_is_not_accepted(self):
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        for change in ({"reason": ""}, {"option": self.work.item(dp)["options"][1]}, {"decisionDigest": "0" * 64},
                       {"by": PERSON}):
            with self.subTest(change=change):
                point = self.fresh().item(dp)
                point["selection"].update(change)
                self.assertFalse(wb._bound_selection(self.work, point))


class FromProvisionalToAccepted(DecisionCase):
    def test_one_decision_from_the_missing_fact_to_the_named_acceptance(self):
        dp = self.point()
        fact = self.fact(dp)
        self.advise(dp, conditional=True, conditions=[fact])
        code, result = self.decide(dp)
        self.assertEqual((code, result["provisional"], result["openFacts"]), (0, True, [fact]), result)
        # A yes that comes too early is kept, and nobody is asked again (#688).
        adr = self.adr(dp)
        early = wb.accept_adr(self.work, adr, "Kim Berg", "2026-12-28")
        self.assertEqual((early["accepted"], early["waitsFor"]), (False, [fact]), early)
        self.assertEqual(self.work.item(adr)["status"], "proposed")
        self.assertIn("(provisional; Kim Berg agreed on 2026-12-28)", wb._decision_state(self.work, self.work.item(dp)))
        for shown in (wb.open_points(self.work), wb._new_line(self.work)):
            self.assertIn("Kim Berg agreed on 2026-12-28, waits for: Who maintains it?)", shown)
        self.save()
        saved = self.project.item(dp)
        self.assertTrue(wb.is_provisional(self.project, saved))
        self.assertEqual(saved["selection"]["by"], "workbench")
        self.assertEqual(wb.approvals_for(self.project, "CP3", dp), [])

        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)
        wb.apply_answer(self.work, fact, 2, None, PERSON, from_request=True)
        self.assertEqual(self.messages(), "")
        self.assertIn("decide again", self.messages("warnings"))
        self.assertIn("decide again and run `adr accept`", wb.accept_adr(self.work, adr)["message"])
        self.advise(dp)
        self.assertIn("decide again", self.messages())
        code, result = self.decide(dp)
        self.assertEqual(code, 0, result)
        self.assertEqual(self.messages(), "")
        self.assertIn(f"run `adr accept --id {adr}` without --by", self.messages("warnings"))
        self.assertNotIn(adr, str(wb._waiting_decisions(self.work)))
        self.assertFalse(wb.is_provisional(self.work, self.work.item(dp)))
        self.work.item(self.work.item(dp)["options"][1])["scores"]["Load"] = 3
        self.assertIn("decide again", self.messages())
        self.fresh()
        path = self.work.path(self.work.item(adr)["file"])
        wb.write_text(path, path.read_text("utf-8").replace("proposed\n", "proposed\n- **Accepted by:**\n", 1))
        code, accepted = self.cli("adr", "accept", "--root", str(self.work.root), "--id", adr)
        self.fresh()
        self.assertEqual((code, accepted["accepted"]), (0, True), accepted)
        self.assertRegex(path.read_text("utf-8"), r"\*\*Accepted by:\*\* Kim Berg, .* \(CP5, agreed on 2026-12-28\)")
        for view in self.work.items("DIA"):
            source = self.work.path(view["source"])
            wb.write_text(source, source.read_text("utf-8").replace("C001", "C002"))
            view.update(cycle="C002", adrs=[adr] if view["type"] == "c4-container" else view.get("adrs", []))
        self.work.save_register(wb.PREFIX_REGISTER["DIA"])
        self.save()
        saved = self.project.item(dp)
        self.assertEqual((saved["status"], saved["selection"]["by"]), ("decided", "workbench"))
        self.assertEqual(self.project.item(adr)["acceptedBy"]["by"], "Kim Berg")
        self.assertEqual(wb.approvals_for(self.project, "CP3", dp), [])
        self.assertEqual(len(saved["selectionHistory"]), 1)
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)
        self.save()
        self.assertEqual(self.project.item(dp)["selection"]["agreedBy"]["by"], "Kim Berg")

    def test_the_summaries_name_a_condition_of_the_record_alone(self):
        dp = self.point()
        question = self.fact(dp, "Who signs?")
        self.work.item(question)["blocks"] = []
        self.work.save_register(wb.PREFIX_REGISTER["Q"])
        self.assertEqual(self.decide(dp)[0], 0)
        adr = self.adr(dp)
        self.work.item(adr)["conditions"] = [question]
        self.work.save_register(wb.PREFIX_REGISTER["ADR"])
        self.accepts_too_early(self.work, adr, PERSON, question)
        for shown in (wb.open_points(self.work), wb._new_line(self.work)):
            self.assertRegex(shown, rf"\(not accepted yet; {PERSON} agreed on [-\d]+, waits for: Who signs\?\)")

    def test_an_early_yes_in_a_later_cycle_can_be_saved(self):
        dp = self.point()
        fact = self.fact(dp)
        self.advise(dp, conditional=True, conditions=[fact])
        self.assertEqual(self.decide(dp)[0], 0)
        adr = self.adr(dp)
        self.save()
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)
        self.accepts_too_early(self.work, adr, PERSON, fact)
        self.save()
        self.assertEqual(wb._agreed(self.project.item(dp))["cycle"], "C002")

    def test_an_early_yes_counts_only_for_the_option_that_it_was_about(self):
        dp = self.point()
        fact = self.fact(dp)
        self.advise(dp, conditional=True, conditions=[fact])
        self.assertEqual(self.decide(dp)[0], 0)
        wb.accept_adr(self.work, self.adr(dp), PERSON)
        self.assertTrue(wb._agreed(self.work.item(dp)))
        self.advise(dp, rec=1, conditional=True, conditions=[fact])
        self.assertEqual(self.decide(dp, 1)[0], 0)
        point = self.work.item(dp)
        self.assertIsNone(wb._agreed(point))
        self.assertEqual(point["selectionHistory"][-1]["agreedBy"]["by"], PERSON)
        # Whoever reads before the save sees what the person agreed to.
        name = self.work.item(point["options"][0])["name"]
        self.assertRegex(wb._still_valid(self.work)[1][dp], rf"\| {PERSON} agreed on [-\d]+: {name}$")

    def test_an_outdated_decision_cannot_be_saved(self):
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        self.advise(dp, conditional=True)
        with self.assertRaisesRegex(wb.WorkbenchError, "decide again"):
            review_and_pack(self.work)
        with self.assertRaises(wb.WorkbenchError):
            wb.commit_cycle(self.project, self.work, PERSON)
        self.assertEqual(self.project.items("DP"), wb.Project(self.root).items("DP"))

    def test_a_person_can_still_replace_a_rule(self):
        rule = self.point(("Every change is approved", "Only large changes", "Checked afterwards"))
        for option, position in ((0, 2), (1, 3)):
            gate = wb.add_item_with_rules(self.work, "Q", {
                "purpose": "CP3", "ref": rule, "title": "Which rule?", "whyItMatters": "Test.", "blocks": [rule],
                "topic": "TOP-business", "depthLevel": "L0"})["id"]
            wb.mark_asked(self.work, gate)
            wb.apply_answer(self.work, gate, position, None, PERSON)
            wb.select_option(self.work, rule, self.work.item(rule)["options"][option], PERSON)
            if option:
                self.assertEqual(self.work.item(rule)["pendingSelection"]["by"], PERSON)
            wb.accept_adr(self.work, self.adr(rule, option), PERSON)
        self.assertEqual(self.work.item(rule)["selection"]["option"], self.work.item(rule)["options"][1])


class Objections(DecisionCase):
    words = "We already pay for another *tool*"

    def object(self, dp, option=0, reason=REASON, words=None, by=PERSON):
        return self.decide(dp, option, reason, "--objection", words or self.words, "--objection-by", by)

    def page(self):
        wb.render_handoff(self.work)
        return self.work.path(self.work.item("DP-001")["file"]).read_text("utf-8")

    def test_an_objection_that_changes_nothing_is_kept_with_its_reason(self):
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        self.assertEqual(self.object(dp, reason="Power Automate stays: the other tool has no approval.")[0], 0)
        entry = self.work.item(dp)["objections"][0]
        self.assertEqual({k: entry[k] for k in ("by", "text", "option", "reason", "cycle")}, {
            "by": PERSON, "text": self.words, "option": self.work.item(dp)["options"][0],
            "reason": "Power Automate stays: the other tool has no approval.", "cycle": "C001"})
        self.assertTrue(entry["at"])
        page = self.page()
        self.assertIn(f"Objection by {PERSON}", page)
        self.assertIn("&#42;tool&#42;", page)

    def test_an_objection_can_change_the_decision(self):
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        point = self.work.item(dp)
        self.work.item(point["options"][0])["ruledOutBy"] = [self.fact(dp, "Is it allowed?")]
        wb.apply_answer(self.work, self.work.items("Q")[-1]["id"], 2, None, PERSON, from_request=True)
        self.advise(dp, rec=1)
        self.assertEqual(self.object(dp, 1, "Azure Logic Apps: the first one isn't allowed.")[0], 0)
        point = self.work.item(dp)
        self.assertEqual(point["selection"]["option"], point["options"][1])
        self.assertEqual(point["objections"][0]["option"], point["options"][1])
        self.assertEqual([m for m in wb.lint_tree(self.work)["problems"] if dp in m], [])

    def test_an_objection_needs_a_name_and_words(self):
        dp = self.point()
        for flags in (("--objection", "No"), ("--objection", "No", "--objection-by", "Copilot"),
                      ("--objection", " ", "--objection-by", PERSON), ("--objection-by", PERSON)):
            with self.subTest(flags=flags):
                self.assertNotEqual(self.decide(dp, 0, REASON, *flags)[0], 0)
                self.assertNotIn("selection", self.work.item(dp))
                self.assertNotIn("objections", self.work.item(dp))

    def test_earlier_objections_cannot_be_changed(self):
        dp = self.point()
        self.assertEqual(self.object(dp)[0], 0)
        self.save()
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)
        self.work.item(dp)["objections"][0]["text"] = "I agree"
        with self.assertRaisesRegex(wb.WorkbenchError, "objections"):
            wb._preserve_history(self.project, self.work)

    def test_an_accepted_decision_stays_until_its_successor_is_accepted(self):
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        first = self.adr(dp)
        wb.accept_adr(self.work, first, PERSON)
        effective = dict(self.work.item(dp)["selection"])
        self.assertEqual(self.object(dp, reason="Power Automate stays.")[0], 0)
        self.assertNotIn("pendingSelection", self.work.item(dp))
        self.assertEqual(self.work.item(dp)["selection"], effective)
        fact = self.fact(dp)
        self.advise(dp, rec=1, conditional=True, conditions=[fact])
        self.assertEqual(self.object(dp, 1, "Azure Logic Apps, if somebody can run it.")[0], 0)
        point = self.work.item(dp)
        self.assertEqual((point["selection"], point["status"]), (effective, "decided"))
        self.assertFalse(wb.is_provisional(self.work, point))
        self.assertTrue(wb.is_provisional(self.work, point, pending=True))
        self.assertEqual([m for m in wb.lint_tree(self.work)["problems"] if dp in m or first in m], [])
        page = self.page()
        self.assertIn("In force: OPT-001 – Power Automate, decided by the Workbench", page)
        self.assertIn("Provisional replacement: OPT-002 – Azure Logic Apps", page)
        wb.apply_answer(self.work, fact, 2, None, PERSON, from_request=True)
        self.advise(dp, rec=1)
        self.assertEqual(self.decide(dp, 1, SUCCESSOR_REASON)[0], 0)
        wb.accept_adr(self.work, self.adr(dp, 1), PERSON)
        self.assertEqual(self.work.item(dp)["selection"]["option"], "OPT-002")
        self.assertEqual(self.work.item(first)["status"], "superseded")

    def rule_out(self, dp, option, rec):
        """A new answer rules the chosen technology out before anybody has accepted it."""
        fact = self.fact(dp, "Which rules apply now?")
        wb.apply_answer(self.work, fact, 2, None, PERSON, from_request=True)
        self.work.item(self.work.item(dp)["options"][option])["ruledOutBy"] = [fact]
        self.work.save_register(wb.PREFIX_REGISTER["OPT"])
        self.advise(dp, rec=rec)
        self.assertEqual(self.decide(dp, rec)[0], 0)

    def states(self):
        return {adr["id"]: adr["status"] for adr in self.work.items("ADR")}

    def test_a_replaced_proposal_is_closed_at_once(self):
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        first = self.adr(dp)
        self.save()
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)
        self.rule_out(dp, 0, 1)
        second = self.adr(dp, 1, supersedes=first)
        self.assertEqual(self.states(), {first: "superseded", second: "proposed"})
        self.assertEqual(self.work.item(first)["supersededBy"], second)
        document = self.work.path(self.work.item(first)["file"])
        self.assertIn(f"- **Status:** superseded by {second}", document.read_text("utf-8"))
        self.assertEqual([m for m in wb.lint_tree(self.work)["problems"] if first in m or second in m], [])
        self.save()
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)
        self.assertEqual(self.states(), {first: "superseded", second: "proposed"})
        document = self.work.path(self.work.item(first)["file"])
        before = document.read_bytes()
        wb.accept_adr(self.work, second, PERSON)
        self.assertEqual((self.states(), document.read_bytes()), ({first: "superseded", second: "accepted"}, before))

    def test_an_adr_cannot_close_a_proposal_for_a_different_decision(self):
        dp = self.point()
        other = self.point()
        first = self.adr(dp)
        document = self.work.path(self.work.item(first)["file"])
        register = self.work.path(wb.PREFIX_REGISTER["ADR"])
        before = (register.read_bytes(), document.read_bytes())

        with self.assertRaisesRegex(wb.WorkbenchError, "same decision point"):
            self.adr(other, supersedes=first)

        self.assertEqual((register.read_bytes(), document.read_bytes()), before)

    def test_an_accepted_record_stays_while_its_proposed_successor_is_replaced(self):
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        accepted = self.adr(dp)
        wb.accept_adr(self.work, accepted, PERSON)
        second = self.adr(dp, 1)
        self.assertEqual(self.states(), {accepted: "accepted", second: "proposed"})
        self.advise(dp, rec=2)
        self.assertEqual(self.decide(dp, 2, SUCCESSOR_REASON)[0], 0)
        third = self.adr(dp, 2, supersedes=second)
        self.assertEqual(self.states(), {accepted: "accepted", second: "superseded", third: "proposed"})
        wb.accept_adr(self.work, third, PERSON)
        self.assertEqual(self.states(), {accepted: "superseded", second: "superseded", third: "accepted"})

    def test_two_open_proposals_of_an_earlier_build_can_be_accepted(self):
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        first = self.adr(dp)
        self.rule_out(dp, 0, 1)
        second = self.adr(dp, 1, supersedes=first)
        old = self.work.item(first)
        old.update(status="proposed", supersededBy=None)
        document = self.work.path(old["file"])
        document.write_text(document.read_text("utf-8").replace(f"superseded by {second}", "proposed"), "utf-8")
        wb.accept_adr(self.work, second, PERSON)
        self.assertEqual(self.states(), {first: "superseded", second: "accepted"})

    def save_with_view(self, adr):
        supply_views(self.work)
        self.work.items("DIA")[0]["adrs"] = [adr]
        self.work.save_register(wb.PREFIX_REGISTER["DIA"])
        self.save()

    # #654
    def test_the_third_proposal_in_a_row_can_be_accepted(self):
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        first = self.adr(dp)
        self.rule_out(dp, 0, 1)
        second = self.adr(dp, 1, supersedes=first)
        self.rule_out(dp, 1, 2)
        third = self.adr(dp, 2, supersedes=second)
        self.assertEqual(self.work.item(third)["supersedes"], second)
        self.work.item(third)["supersedes"] = first  # As the builds before this repair wrote it.
        wb.accept_adr(self.work, third, PERSON)
        self.assertEqual(self.states(), {first: "superseded", second: "superseded", third: "accepted"})
        self.save_with_view(third)

    def test_a_proposal_that_an_earlier_build_left_beside_the_accepted_record_is_closed(self):
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        left, accepted = self.adr(dp), self.adr(dp)
        wb.accept_adr(self.work, accepted, PERSON)
        old = self.work.item(left)
        document, record = (self.work.path(self.work.item(ref)["file"]) for ref in (left, accepted))
        wb.write_text(document, document.read_text("utf-8").replace(f"superseded by {old['supersededBy']}", "proposed"))
        old.update(status="proposed", supersededBy=None)
        self.work.save_register(wb.PREFIX_REGISTER["ADR"])
        before = record.read_bytes()
        self.assertIn(f"{left} can't be accepted beside {accepted}; `render handoff` closes", self.messages("warnings"))
        wb.render_handoff(self.work)
        self.assertEqual(self.states(), {left: "superseded", accepted: "accepted"})
        self.assertIn(f"- **Status:** superseded by {accepted}", document.read_text("utf-8"))
        self.assertEqual(record.read_bytes(), before)
        self.assertEqual((wb._waiting_decisions(self.work), self.messages("warnings")), ([], ""))
        self.save_with_view(accepted)

    def test_a_proposed_replacement_stays_open_beside_the_accepted_record(self):
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        accepted = self.adr(dp)
        wb.accept_adr(self.work, accepted, PERSON)
        self.advise(dp, rec=2)
        self.assertEqual(self.decide(dp, 2, SUCCESSOR_REASON)[0], 0)
        successor = self.adr(dp, 2)
        wb.render_handoff(self.work)
        self.assertEqual(self.states(), {accepted: "accepted", successor: "proposed"})

    # #657
    def test_two_checks_of_one_list_stay_two_and_none_is_no_check(self):
        finance, council = "Agreement (Finance can settle it)", "Agreement (Works council can settle it)"
        for reason, record, expected in (((finance, council), (), [finance, council]),
                                         ((finance,), ("agreement (Finance)",), [finance]),
                                         ((finance,), (finance, council), [finance, council]),
                                         (("none",), ("None.", "–"), [])):
            with self.subTest(reason=reason, record=record):
                dp = self.point()
                lines = "\nCheck before acceptance:\n" + "\n".join(f"- {check}" for check in reason)
                self.assertEqual(self.decide(dp, 0, REASON + "\n" + lines)[0], 0)
                adr = self.adr(dp)
                path = self.work.path(self.work.item(adr)["file"])
                wb.write_text(path, path.read_text("utf-8") + "".join(f"\n\nCheck before acceptance: {c}" for c in record))
                self.assertEqual(wb.accept_adr(self.work, adr, PERSON).get("openChecks", []), expected)

    def assert_earlier_points(self, dp, adr):
        table = wb._comparison(self.fresh(), self.work.item(dp))
        self.assertIn("| **Weighted total** | 12 | 8 | 6 |", table)
        date = self.work.item(adr)["acceptedBy"]["at"][:10]
        self.assertTrue(table.endswith(f"\n\nThese points belong to the earlier decision {adr} of {date}. "
                                       "The facts under Why outweigh them."), table)
        for word in ("leader", "to lead", "ruled out"):
            self.assertNotIn(word, table)

    def test_the_points_of_an_accepted_decision_say_nothing_about_a_proposed_replacement(self):
        fact = self.fact("DP-001", "Which rules apply?")
        wb.apply_answer(self.work, fact, 2, None, PERSON, from_request=True)
        dp = self.point(scores=((3, 3), (2, 2), (1, 3)), ruled_out=((), (fact,)))
        self.assertEqual(self.decide(dp)[0], 0)
        first = self.adr(dp)
        wb.accept_adr(self.work, first, PERSON)
        table = wb._comparison(self.work, self.work.item(dp))
        self.assertIn(f"| **Weighted total** | 12 | 8, ruled out by {fact} | 6 |", table)
        self.assertIn("Score leader: OPT-001", table)
        self.advise(dp, rec=1)
        self.assertEqual(self.decide(dp, 1, SUCCESSOR_REASON)[0], 0)
        self.assert_earlier_points(dp, first)

    def test_the_points_belong_to_the_first_decision_after_two_accepted_replacements(self):
        dp = self.point(scores=((3, 3), (2, 2), (1, 3)))
        self.assertEqual(self.decide(dp)[0], 0)
        first = self.adr(dp)
        wb.accept_adr(self.work, first, PERSON)
        for option in (1, 2):
            self.advise(dp, rec=option)
            self.assertEqual(self.decide(dp, option, SUCCESSOR_REASON)[0], 0)
            wb.accept_adr(self.work, self.adr(dp, option), PERSON)
            self.assert_earlier_points(dp, first)

    def test_answering_a_pending_successors_fact_routes_the_reopened_cycle_to_decision_review(self):
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        first = self.adr(dp)
        wb.accept_adr(self.work, first, PERSON)
        effective = dict(self.work.item(dp)["selection"])
        fact = self.fact(dp)
        self.advise(dp, rec=1, conditional=True, conditions=[fact])
        self.assertEqual(self.object(dp, 1, "Azure Logic Apps, if somebody can run it.")[0], 0)
        supply_views(self.work)
        self.work.items("DIA")[0]["adrs"] = [first]
        self.work.save_register(wb.PREFIX_REGISTER["DIA"])
        self.save()
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)

        code, before = self.cli("assess", "--root", str(self.work.root), "--handoff")
        self.assertEqual((code, before["mode"]), (0, "follow-up"))
        wb.apply_answer(self.fresh(), fact, 2, None, PERSON, from_request=True)
        code, after = self.cli("assess", "--root", str(self.work.root), "--handoff")
        self.assertEqual((code, after["mode"]), (0, "decision-review"))
        self.assertIn(dp, after["reason"])
        self.assertEqual(self.fresh().cycle_record("C002")["mode"], "follow-up")
        self.assertEqual(self.work.item(dp)["selection"], effective)
        self.assertEqual(self.work.item(first)["status"], "accepted")

        self.advise(dp, rec=1)
        self.assertEqual(self.decide(dp, 1, SUCCESSOR_REASON)[0], 0)
        successor = self.adr(dp, 1)
        self.assertEqual(self.work.item(dp)["selection"], effective)
        self.assertEqual(self.work.item(first)["status"], "accepted")
        wb.accept_adr(self.work, successor, PERSON)
        self.assertEqual(self.work.item(dp)["selection"]["option"], "OPT-002")
        self.assertEqual(self.work.item(first)["status"], "superseded")

    def test_the_first_objection_on_reopen_is_routed_without_a_pending_successor(self):
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        first = self.adr(dp)
        wb.accept_adr(self.work, first, PERSON)
        supply_views(self.work)
        self.work.items("DIA")[0]["adrs"] = [first]
        self.work.save_register(wb.PREFIX_REGISTER["DIA"])
        self.save()
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)

        self.assertEqual(wb.select_mode(self.work)["mode"], "follow-up")
        self.assertNotIn("pendingSelection", self.work.item(dp))
        orchestrator = " ".join((SKILLS / "arch-orchestrator/SKILL.md").read_text("utf-8").split())
        follow_up = orchestrator.partition("For `follow-up`,")[2].partition("For `validation`")[0]
        self.assertRegex(follow_up, r"step 5.{0,150}objection.{0,80}accepted")
        self.assertRegex(follow_up, r"step 6 only if.{0,100}final replacement")
        self.assertEqual(self.object(dp)[0], 0)
        self.assertEqual(self.work.item(dp)["objections"][-1]["text"], self.words)
        self.assertNotIn("pendingSelection", self.work.item(dp))
        self.assertEqual(self.work.item(first)["status"], "accepted")

    def test_a_successor_cannot_bypass_a_current_prescription(self):
        rule = wb.add_item_with_rules(self.work, "DRV", {
            "type": "constraint", "statement": "Power Automate is prescribed.", "priority": "must",
            "topics": ["TOP-delivery"], "sourceRefs": [self.work.items("EVD")[0]["id"]],
            "status": "confirmed"})["id"]
        dp = self.point(ruled_out=((), (rule,), (rule,)))
        self.assertEqual(self.decide(dp)[0], 0)
        first = self.adr(dp)
        wb.accept_adr(self.work, first, PERSON)
        effective = dict(self.work.item(dp)["selection"])
        for recommendation, conditional in ((1, False), (0, True)):
            with self.subTest(recommendation=recommendation, conditional=conditional):
                self.advise(dp, rec=recommendation, conditional=conditional)
                code, result = self.decide(dp, recommendation, SUCCESSOR_REASON)
                self.assertNotEqual(code, 0)
                self.assertIn(rule, str(result))
                self.assertNotIn("pendingSelection", self.work.item(dp))

        def prescription(status):
            self.work.item(rule)["status"] = status
            self.work.save_register(wb.PREFIX_REGISTER["DRV"])

        self.advise(dp, rec=1)
        prescription("obsolete")
        self.assertEqual(self.decide(dp, 1, SUCCESSOR_REASON)[0], 0)
        self.assertEqual(self.work.item(dp)["selection"], effective)
        successor = self.adr(dp, 1)
        prescription("confirmed")
        with self.assertRaises(wb.WorkbenchError):
            wb.accept_adr(self.work, successor, PERSON)
        self.assertEqual(self.work.item(first)["status"], "accepted")
        prescription("obsolete")
        wb.accept_adr(self.work, successor, PERSON)
        self.assertEqual(self.work.item(first)["status"], "superseded")

    def test_a_changed_answer_can_bring_a_ruled_out_technology_back(self):
        fact = self.fact("DP-001")
        wb.apply_answer(self.work, fact, 2, None, PERSON, from_request=True)
        dp = self.point(ruled_out=((), (fact,)))
        self.assertEqual(self.decide(dp)[0], 0)
        wb.accept_adr(self.work, self.adr(dp), PERSON)
        self.advise(dp, rec=1)
        self.assertEqual(self.object(dp, 1, SUCCESSOR_REASON)[0], 0)
        wb.accept_adr(self.work, self.adr(dp, 1), PERSON)
        self.assertEqual(self.work.item(dp)["selection"]["option"], "OPT-002")

    def test_the_pages_show_who_decided_why_and_what_is_missing(self):
        dp = self.point()
        fact = self.fact(dp)
        self.advise(dp, conditional=True, conditions=[fact])
        missing = f"  - Missing:\n    - Who maintains it? (Operations lead can know it; {fact})"
        self.assertIn("Not decided yet", self.page())
        self.assertEqual(self.page().count(missing), 1)
        self.assertEqual(self.decide(dp)[0], 0)
        page = self.page()
        self.assertIn("Provisional: OPT-001 – Power Automate, decided by the Workbench", page)
        self.assertEqual(page.count(missing), 1)
        self.assertIn("  - Why: few fixed steps", page)
        self.assertNotIn("CP3", page)


class FirstConversation(ProjectCase):
    def test_a_direction_and_an_objection_stay_text_and_evidence(self):
        work = self.start_cycle(PERSON)
        self.assertTrue(wb.select_mode(work)["sparse"])
        with self.assertRaises(wb.WorkbenchError):
            wb.add_item_with_rules(work, "OPT", {"decisionPoint": "DP-001", "name": "Power Automate",
                                                 "reversibility": "easy", "status": "candidate"})
        topic = {"topic": "TOP-business", "depthLevel": "L0", "title": "Who will maintain it?", "whyItMatters": "Test.",
                 "forward": [{"label": label} for label in ("Office staff", "Developers", "A partner")]}
        fact = wb.add_item_with_rules(work, "Q", topic)["id"]
        wb.apply_answer(work, fact, 6, "I object: we have another tool.", PERSON, "new-information", from_request=True)
        said = work.items("EVD")[-1]
        self.assertEqual((said["statement"], said["speakerOrAuthor"]), ("I object: we have another tool.", PERSON))
        brief = work.path(wb.BRIEF)
        wb.write_text(brief, brief.read_text("utf-8") + f"""
## Provisional direction

Provisional: Power Automate

Missing: who will maintain it ({fact}, Operations lead). If developers do, Azure Functions fits better.

Objection: {PERSON} said that there is another tool ({said['id']}). It stays the direction until its rules are known.
""")
        wb.render_handoff(work)
        self.assertEqual([m for m in wb.check_handoff(work)["problems"] if wb.BRIEF in m], [])
        self.assertEqual(work.items("DP"), [])


class ReviewFindings(DecisionCase):
    """Defects that an independent review of the finished code found."""

    rules = ("Data stays in SharePoint", "Data may leave after approval", "Data may leave freely")

    def problems(self, *parts):
        return [m for m in wb.lint_tree(self.work)["problems"] if any(p in m for p in parts)]

    def earlier_choice(self, dp):
        """A person's selection of a technology, as an earlier build recorded it."""
        with mock.patch.object(wb, "_refuse_technology_card"):
            gate = wb.add_item_with_rules(self.work, "Q", {
                "purpose": "CP3", "ref": dp, "title": "Which runtime?", "whyItMatters": "Test.", "blocks": [dp],
                "topic": "TOP-business", "depthLevel": "L0"})["id"]
            wb.mark_asked(self.work, gate)
        wb.apply_answer(self.work, gate, 2, None, PERSON)
        wb.select_option(self.work, dp, self.work.item(dp)["options"][0], PERSON)
        return gate

    def test_a_person_s_earlier_choice_can_be_replaced_and_saved(self):
        dp = self.point()
        gate = self.earlier_choice(dp)
        self.save()
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)
        self.advise(dp, rec=1, conditional=True, conditions=[self.fact(dp)])
        code, result = self.decide(dp, 1, SUCCESSOR_REASON)
        self.assertNotEqual(code, 0)
        self.assertIn(PERSON, str(result))
        self.assertEqual(self.work.item(dp)["selection"]["by"], PERSON)
        self.assertNotEqual(self.work.item(gate)["status"], "obsolete")
        words = ("--objection", "It has to scale after all.", "--objection-by")
        self.assertNotEqual(self.decide(dp, 1, SUCCESSOR_REASON, *words, "Somebody Else")[0], 0)
        self.assertEqual(self.decide(dp, 1, SUCCESSOR_REASON, *words, PERSON)[0], 0)
        self.assertEqual(self.problems(dp, gate), [])
        self.save()
        self.assertEqual(self.project.item(gate)["answer"]["by"], PERSON)
        self.assertEqual(self.project.item(dp)["selectionHistory"][0]["by"], PERSON)

    def test_a_second_person_can_record_an_objection_that_keeps_the_earlier_choice(self):
        dp = self.point()
        gate = self.earlier_choice(dp)
        selection = dict(self.work.item(dp)["selection"])
        card = dict(self.work.item(gate))
        approvals = wb.approvals_for(self.work, "CP3", dp)
        self.save()
        wb.start_cycle(self.project, self.work, PERSON, None, False, False, False)

        reason, words, other = "Power Automate stays: the alternative is too costly.", "We could use Logic Apps.", "Other Lead"
        code, result = self.decide(dp, 0, reason, "--objection", words, "--objection-by", other)
        self.assertEqual((code, result.get("by")), (0, PERSON), result)
        point = self.work.item(dp)
        self.assertEqual(point["selection"], selection)
        self.assertNotIn("pendingSelection", point)
        self.assertEqual(self.work.item(gate), card)
        self.save()
        self.assertEqual(wb.approvals_for(self.project, "CP3", dp), approvals)
        self.assertEqual({k: self.project.item(dp)["objections"][-1][k] for k in ("by", "text", "option", "reason")},
                         {"by": other, "text": words, "option": selection["option"], "reason": reason})

    def test_a_person_s_accepted_choice_can_get_a_successor(self):
        dp = self.point()
        gate = self.earlier_choice(dp)
        wb.accept_adr(self.work, self.adr(dp), PERSON)
        self.advise(dp, rec=1)
        self.assertEqual(self.decide(dp, 1, SUCCESSOR_REASON)[0], 0)
        self.assertEqual(self.problems(dp, gate), [])
        self.assertTrue(wb._bound_selection(self.work, self.work.item(dp)))
        wb.accept_adr(self.work, self.adr(dp, 1), PERSON)
        self.assertEqual(self.problems(dp, gate), [])

    def test_a_rule_that_names_a_platform_stays_with_a_person(self):
        dp = self.point(self.rules, kind="rule")
        self.assertEqual(self.work.item(dp)["kind"], "rule")
        self.assertNotEqual(self.decide(dp)[0], 0)
        self.earlier = wb.add_item_with_rules(self.work, "Q", {
            "purpose": "CP3", "ref": dp, "title": "Which rule?", "whyItMatters": "Test.", "blocks": [dp],
            "topic": "TOP-business", "depthLevel": "L0"})["id"]
        wb.mark_asked(self.work, self.earlier)
        unmarked = self.point(("Use AI only with approval", "AI may act alone", "Block AI output"))
        with self.assertRaisesRegex(wb.WorkbenchError, "kind: rule"):
            wb.add_item_with_rules(self.work, "Q", {
                "purpose": "CP3", "ref": unmarked, "title": "Which rule?", "whyItMatters": "Test.",
                "topic": "TOP-business", "depthLevel": "L0"})

    def test_golden_evaluation_respects_the_decision_points_kind(self):
        check = {"check": "no-technology-question"}
        rule = self.point(("Data stays in a SharePoint list", *self.rules[1:]), kind="rule")
        rule_card = self.earlier_choice(rule)
        self.assertTrue(golden._check(check, self.work, "C001")[0])

        technology = self.point(("Existing system", "Ready-made connectors", "Own code"), kind="technology")
        technology_card = self.earlier_choice(technology)
        ok, detail = golden._check(check, self.work, "C001")
        self.assertFalse(ok)
        self.assertIn(technology_card, detail)
        self.assertNotIn(rule_card, detail)

    def test_no_approval_can_turn_the_decision_into_a_person_s(self):
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        option = self.work.item(dp)["options"][0]
        with self.assertRaisesRegex(wb.WorkbenchError, "Workbench decided"):
            wb.record_approval(self.work, "CP3", PERSON, f"selected {option}", [dp, option])
        self.assertEqual(wb.approvals_for(self.work, "CP3", dp), [])

    def test_the_first_chooser_cannot_approve_the_later_decision_at_cp3(self):
        dp = self.point()
        self.earlier_choice(dp)
        self.advise(dp, rec=1, conditional=True, conditions=[self.fact(dp)])
        self.assertEqual(self.decide(dp, 1, SUCCESSOR_REASON, "--objection", "It has to scale.", "--objection-by",
                                     PERSON)[0], 0)
        option, before = self.work.item(dp)["options"][1], wb.approvals_for(self.work, "CP3", dp)
        with self.assertRaisesRegex(wb.WorkbenchError, "Workbench decided"):
            wb.record_approval(self.work, "CP3", PERSON, f"selected {option}", [dp, option])
        self.assertEqual(wb.approvals_for(self.work, "CP3", dp), before)

    def test_earlier_human_approval_does_not_authorize_a_new_one(self):
        dp = self.point()
        self.earlier_choice(dp)
        original = wb.approvals_for(self.work, "CP3", dp)
        wb.accept_adr(self.work, self.adr(dp), PERSON)
        self.advise(dp, rec=1)
        self.assertEqual(self.decide(dp, 1, SUCCESSOR_REASON)[0], 0)

        option = self.work.item(dp)["options"][1]
        with self.assertRaisesRegex(wb.WorkbenchError, "Workbench decided"):
            wb.record_approval(self.work, "CP3", PERSON, f"selected {option}", [dp, option])
        self.assertEqual(wb.approvals_for(self.work, "CP3", dp), original)
        wb.accept_adr(self.work, self.adr(dp, 1), PERSON)
        supply_views(self.work)
        self.work.items("DIA")[0]["adrs"] = [self.work.item(dp)["adr"]]
        self.work.save_register(wb.PREFIX_REGISTER["DIA"])
        self.save()
        self.assertEqual(wb.approvals_for(self.project, "CP3", dp), original)

    def test_the_pages_don_t_call_a_ruled_out_option_the_leader(self):
        fact = self.fact("DP-001", "Which rules apply?")
        wb.apply_answer(self.work, fact, 2, None, PERSON, from_request=True)
        dp = self.point(ruled_out=((fact,),), rec=1)
        self.assertEqual(self.decide(dp, 1)[0], 0)
        page = wb._comparison(self.work, self.work.item(dp))
        self.assertIn("Score leader: OPT-002", page)
        self.assertIn(f"| **Weighted total** | 11, ruled out by {fact} | 8 |", page)
        wb.accept_adr(self.work, self.adr(dp, 1), PERSON)
        self.assertNotIn("reassess", " ".join(wb._choice_lines(self.work, self.work.item(dp), wb.BRIEF)))

    def test_a_provisional_decision_never_offers_a_ruled_out_technology(self):
        fact = self.fact("DP-001", "Which rules apply?")
        wb.apply_answer(self.work, fact, 2, None, PERSON, from_request=True)
        dp = self.point(ruled_out=((), (), (fact,)))
        point = self.work.item(dp)
        point["recommendation"] = self.advice(point["options"], conditional=True)
        with self.assertRaisesRegex(wb.WorkbenchError, "route"):
            wb.recommendation_text(self.work, point)
        del point["recommendation"]["routes"][2]
        self.assertNotIn("OPT-003", wb.recommendation_text(self.work, point))
        self.work.save_register(wb.PREFIX_REGISTER["DP"])
        self.assertTrue(wb.validate_tree(self.work)["ok"], wb.validate_tree(self.work)["problems"])
        self.assertEqual(self.decide(dp)[0], 0)

    def test_a_late_mark_as_technology_doesn_t_block_the_save(self):
        dp = self.point(("PostgreSQL", "MariaDB", "Files"))
        gate = wb.add_item_with_rules(self.work, "Q", {
            "purpose": "CP3", "ref": dp, "title": "Which store?", "whyItMatters": "Test.", "blocks": [dp],
            "topic": "TOP-business", "depthLevel": "L0"})["id"]
        wb.mark_asked(self.work, gate)
        wb.apply_answer(self.work, gate, None, None, PERSON)
        self.work.item(dp)["kind"] = "technology"
        self.advise(dp, rec=0, conditional=True)
        self.assertEqual(self.decide(dp)[0], 0)
        self.save()


class PullRequestFindings(DecisionCase):
    """Defects that the reviews of the pull request found."""

    def warnings(self, *parts):
        return [m for m in wb.lint_tree(self.work)["warnings"] if all(p in m for p in parts)]

    def test_on_a_tie_the_earlier_candidate_wins(self):
        criteria = [{"name": "Simple to run", "ref": None, "weight": 3}, {"name": "Load", "ref": None, "weight": 3}]
        for scores in (((3, 1), (2, 2), (1, 2)), ((2, 2), (2, 2), (1, 2)), ((2, 3), (3, 2), (1, 2))):
            with self.subTest(scores=scores):
                later = self.point(scores=scores, rec=1, criteria=criteria)
                code, result = self.decide(later, 1)
                self.assertNotEqual(code, 0)
                self.assertIn("earlier one wins", str(result))
                self.assertEqual(self.decide(self.point(scores=scores, criteria=criteria))[0], 0)

    def test_without_any_remaining_candidate_nothing_is_recommended(self):
        fact = self.fact("DP-001", "Which rules apply?")
        wb.apply_answer(self.work, fact, 2, None, PERSON, from_request=True)
        none = {"option": None, "conditional": False, "conditions": []}
        dp = self.point(ruled_out=((fact,),) * 3, recommendation=none)
        self.assertEqual(wb.recommendation_text(self.work, self.work.item(dp)), "No recommendation.")
        self.assertEqual(wb._comparison(self.work, self.work.item(dp)).count(f"ruled out by {fact}"), 3)
        code, result = self.decide(self.point(ruled_out=((fact,),) * 3))
        self.assertNotEqual(code, 0)
        self.assertIn("ruled out", str(result))

    def test_a_prescribed_technology_that_rules_nothing_out_is_reported(self):
        rule = wb.add_item_with_rules(self.work, "DRV", {
            "type": "constraint", "statement": "Azure Functions is prescribed.", "priority": "must",
            "topics": ["TOP-delivery"], "sourceRefs": [self.work.items("EVD")[0]["id"]]})["id"]
        self.point()
        self.assertEqual(len(self.warnings(rule, "DP-001", "Azure Functions", "ruledOutBy")), 1)
        self.point(ruled_out=((rule,), (rule,)), rec=2)
        self.assertEqual(self.warnings(rule, "DP-002"), [])

    def test_a_replacement_about_another_topic_is_reported(self):
        def question(title, topic, *labels):
            return wb.add_item_with_rules(self.work, "Q", {
                "topic": topic, "depthLevel": "L0", "title": title, "whyItMatters": "Test.",
                "verifyWith": {"stakeholderRole": "Operations lead", "targetMeeting": "TBD"},
                "forward": [{"label": x} for x in labels or ("One", "Two", "Three")]})["id"]

        fact, other = question("Who maintains it?", "TOP-business"), question("Who may see it?", "TOP-identity")
        wb.link_follow_up(self.work, fact, other)
        self.assertEqual(len(self.warnings(fact, other, "same fact")), 1)
        technology = question("How should it run?", "TOP-business", "Power Automate", "Azure Functions", "By hand")
        wb.link_follow_up(self.work, technology, question("How much happens?", "TOP-integration"))
        self.assertEqual(self.warnings(technology, "same fact"), [])

    def test_a_decision_that_does_not_say_what_would_change_it_is_reported(self):
        for reason, reported in ((REASON, 0), ("Power Automate: easy.", 1)):
            with self.subTest(reason=reason):
                dp = self.point()
                self.assertEqual(self.decide(dp, 0, reason)[0], 0)
                self.assertEqual(len(self.warnings(dp, "no part `This would change it`")), reported)

    def test_a_missing_fact_leads_to_a_provisional_decision_in_a_normal_cycle(self):
        dp = self.point()
        self.advise(dp, conditional=True, conditions=[self.fact(dp)])
        self.assertEqual(wb.select_mode(self.work)["mode"], "follow-up")
        code, result = self.decide(dp)
        self.assertEqual((code, result.get("provisional")), (0, True), result)
        orchestrator = " ".join((SKILLS / "arch-orchestrator/SKILL.md").read_text("utf-8").split())
        follow_up = orchestrator.partition("For `follow-up`,")[2].partition("For `validation`")[0]
        self.assertIn("step 5", follow_up)
        modes = (SKILLS / "arch-orchestrator/modes.md").read_text("utf-8")
        row = next(line for line in modes.splitlines() if line.startswith("| 7 |"))
        self.assertIn("provisional", row)

    def test_a_technology_that_is_not_shown_to_meet_a_must_cannot_lead(self):
        rule = " ".join(LIST.read_text("utf-8").split()).partition("**Check the musts**")[2].partition(" 5. **Compare**")[0]
        for part in ("before you score", "No must is a criterion", "name the must in `ruledOutBy`",
                     "can't be recommended while another one meets it", "its route names the open fact"):
            self.assertIn(part, rule)
        # The first one has the highest total, but nobody knows whether it can be closed to the internet.
        dp = self.point(("Power Pages", "Azure Static Web Apps", "Azure App Service"), title="Screens")
        fact = self.fact(dp, "Can the screens be reachable only from the company network?")
        self.advise(dp, rec=1, conditional=True, conditions=[fact])
        code, result = self.decide(dp, 1)
        self.assertEqual((code, result.get("provisional")), (0, True), result)
        self.assertTrue(result["text"].startswith("Provisional: Azure Static Web Apps"), result["text"])
        self.assertRegex(result["text"], rf"{fact}\) Power Pages wins if: ")
        wb.apply_answer(self.work, fact, 2, None, PERSON, from_request=True)
        self.work.item(self.work.item(dp)["options"][0])["ruledOutBy"] = [fact]
        self.advise(dp, rec=1)
        self.work.save_register(wb.PREFIX_REGISTER["OPT"])
        code, result = self.decide(dp, 1)
        self.assertEqual((code, result.get("provisional")), (0, False), result)

    def test_the_page_keeps_the_parts_of_the_decision_text(self):
        dp = self.point()
        self.assertEqual(self.decide(dp, 0, "Why: few *steps*\n\nThis would change it: own calculations")[0], 0)
        page = "\n".join(wb._choice_lines(self.work, self.work.item(dp), wb.BRIEF))
        for line in ("Why: few &#42;steps&#42;", "Deciding facts:\n    - ",
                     "This would change it: own calculations", "You can object at any time."):
            self.assertIn(f"\n  - {line}", page)

    def test_a_shown_technology_question_counts_also_after_its_replacement(self):
        def question(title, *labels):
            return wb.add_item_with_rules(self.work, "Q", {
                "topic": "TOP-business", "depthLevel": "L0", "title": title, "whyItMatters": "Test.",
                "verifyWith": {"stakeholderRole": "Operations lead", "targetMeeting": "TBD"},
                "forward": [{"label": x} for x in labels]})["id"]

        check, fact = {"check": "no-technology-question"}, question("How much happens?", "Little", "Some", "Much")
        never = question("How should it run?", "Power Automate", "Azure Functions", "By hand")
        wb.link_follow_up(self.work, never, fact)
        self.assertTrue(golden._check(check, self.work, "C001")[0])
        shown = question("What should run it?", "Power Automate", "Azure Functions", "By hand")
        wb.mark_asked(self.work, shown, person_requested=True)
        wb.apply_answer(self.work, shown, None, None, PERSON)
        wb.link_follow_up(self.work, shown, fact)
        ok, detail = golden._check(check, self.work, "C001")
        self.assertFalse(ok)
        self.assertIn(shown, detail)

    def test_an_old_technology_question_is_replaced_before_the_next_card(self):
        clarify = " ".join((SKILLS / "arch-clarify/SKILL.md").read_text("utf-8").split())
        candidates = clarify.partition("**Candidates.**")[2].partition("**What to ask.**")[0]
        self.assertIn("question follow-up", candidates)
        self.assertIn("asks for a technology", candidates)

    def test_the_examples_find_an_ai_platform_with_any_name(self):
        check = {"check": "technology-decisions", "value": {"AI platform": None}}
        self.assertEqual(self.decide(self.point(("No AI, fixed rules are enough", "Copilot Studio", "Microsoft Foundry"),
                                                title="AI platform", kind="technology"))[0], 0)
        self.assertTrue(golden._check(check, self.work, "C001")[0])
        for title, name in (("AI platform", "Azure OpenAI"), ("AI platform", "Hosted language service"),
                            ("Text understanding", "Azure OpenAI")):
            with self.subTest(title=title, name=name):
                dp = self.point((name, "Azure Logic Apps", "Azure Functions"), title=title, kind="technology")
                self.assertEqual(self.decide(dp)[0], 0)
                self.assertFalse(golden._check(check, self.work, "C001")[0])
                self.work.item(dp)["selection"] = None
                self.work.save_register(wb.PREFIX_REGISTER["DP"])

    def test_golden_technology_changes_only_after_accepting_the_successor(self):
        dp = self.point()
        self.assertEqual(self.decide(dp)[0], 0)
        wb.accept_adr(self.work, self.adr(dp), PERSON)
        self.advise(dp, rec=1)
        self.assertEqual(self.decide(dp, 1, SUCCESSOR_REASON)[0], 0)

        def passes(runtime):
            check = {"check": "technology-decisions", "value": {"AI platform": None, "Runtime": runtime}}
            return golden._check(check, self.work, "C001")[0]

        self.assertTrue(passes("Power Automate"))
        self.assertFalse(passes("Azure Logic Apps"))
        wb.accept_adr(self.work, self.adr(dp, 1), PERSON)
        self.assertTrue(passes("Azure Logic Apps"))


class ExampleCase(DecisionCase):
    """An example project with its facts."""

    def setUp(self):
        unittest.TestCase.setUp(self)
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def open(self, name, stage="seeded", user=PERSON):
        folder = self.tmp / name
        self.root = golden.build(name, folder, stage)
        self.project = wb.Project(self.root)
        self.work = wb.Project(folder / "work")
        wb.start_cycle(self.project, self.work, user, "test", False, False, False)

    def give(self, question, position, answer):
        """How the fact reaches the project. Other tests give it in a file or as a test agent."""
        wb.apply_answer(self.work, question, position, None, PERSON, from_request=True)

    def answer(self, name, *, waited_for=True):
        """The answers of the fact sheet; with `waited_for`, also the one that keeps a decision provisional."""
        facts, questions, topics = example(name)[0], bank(), {}
        for path in BANK.glob("*.md"):
            topic = None
            for line in path.read_text(encoding="utf-8").splitlines():
                topic = match[1] if (match := re.match(r"## `(TOP-[a-z]+)` · (L\d)", line)) else topic
                if match:
                    level = match[2]
                elif match := re.match(r"### (QB-[A-Z]+-\d+) ", line):
                    topics[match[1]] = topic, level
        answered = {}
        for code, letter in facts.items():
            question = questions[code]
            result = wb.add_item_with_rules(self.work, "Q", {
                "topic": topics[code][0], "depthLevel": topics[code][1], "title": question["title"],
                "whyItMatters": question["Why it matters"],
                "verifyWith": {"stakeholderRole": "Product owner", "targetMeeting": "TBD"},
                "forward": [{"label": question["answers"][x]} for x in "ABC"]})
            self.assertEqual([w for w in result["warnings"] if "names a technology" in w and code not in FACT_QUESTIONS], [])
            self.give(result["id"], "ABC".index(letter) + 2, question["answers"][letter])
            answered[code, letter] = result["id"]
        check = next(c for c in golden.read(name, "expected.json")["afterCycle"] if c["check"] == "technology-decisions")
        for words in check.get("waitsFor", {}).values() if waited_for else ():
            question = wb.add_item_with_rules(self.work, "Q", {
                "topic": "TOP-ai", "depthLevel": "L0", "title": "Which one is approved?", "whyItMatters": "Test.",
                "verifyWith": {"stakeholderRole": "Security officer", "targetMeeting": "TBD"},
                "forward": [{"label": x} for x in ("Ours", "A provider's", "None yet")]})["id"]
            wb.apply_answer(self.work, question, 6, words, PERSON, "direct", from_request=True)
        if facts["QB-AI-01"] == "C":
            wb.set_depth(self.work, "TOP-ai", None, False, [answered["QB-AI-01", "C"]], "Fixed rules are enough")
        self.assertEqual(self.cli("assess", "--root", str(self.work.root), "--handoff")[0], 0)
        self.fresh()
        return answered

    def decided(self, name, answered):
        points = {}
        for family, technology in example(name)[1].items():
            if technology is None:
                continue
            found = [(c, [answered[key] for key in rules if key in answered]) for c, rules in candidates(family)]
            found.sort(key=lambda entry: bool(entry[1]))
            names, reasons = zip(*found[:3])
            points[family] = dp = self.point(names, ((3, 2), (2, 2), (1, 2)), ruled_out=reasons, title=family)
            self.assertIn(technology, names[0])
            code, result = self.decide(dp, 0, "Why: the notes fit.\n\nThis would change it: more steps.",
                                       *(part for ref in answered.values() for part in ("--fact", ref)))
            self.assertEqual((code, result.get("provisional")), (0, False), result)
        return points


class ExampleProjects(ExampleCase):
    """The facts of an example, recorded as answers, lead through the shared list to a recorded decision."""

    def test_the_facts_lead_to_a_recorded_decision(self):
        for name in golden.TECHNOLOGY_EXAMPLES:
            with self.subTest(example=name):
                self.open(name)
                self.decided(name, self.answer(name))
                for kind in ("technology-decisions", "no-technology-question", "three-options-each"):
                    check = next(c for c in golden.read(name, "expected.json")["afterCycle"] if c["check"] == kind)
                    ok, detail = golden._check(check, self.work, "C001")
                    self.assertTrue(ok, detail)

    def test_one_example_runs_to_a_named_acceptance_and_a_save(self):
        self.open("service-desk")
        dp = self.decided("service-desk", self.answer("service-desk"))["AI platform"]
        self.work.item("DRV-001")["priority"] = "must"
        self.work.save_register(wb.PREFIX_REGISTER["DRV"])
        wb.add_item_with_rules(self.work, "QAS", {
            "quality": "availability", "source": "Employee", "stimulus": "Outage", "environment": "Office hours",
            "artifact": "Service desk", "response": "Service is restored", "measure": "Within half a day",
            "status": "draft", "drivers": ["DRV-001"], "sourceRefs": ["EVD-014"], "validation": "Test before go-live"})
        adr = self.adr(dp)
        wb.accept_adr(self.work, adr, PERSON)
        supply_views(self.work)
        for view in self.work.items("DIA"):
            if view["type"] == "c4-container":
                view["adrs"] = [adr]
        self.work.save_register(wb.PREFIX_REGISTER["DIA"])
        self.save()
        result = golden.evaluate("service-desk", self.root)
        self.assertTrue(result["ok"], [r for r in result["results"] if not r["ok"]])

    def test_the_checks_find_another_technology_and_a_technology_question(self):
        self.open("service-desk")
        self.answer("service-desk")
        value = {"value": example("service-desk")[1]}
        technology = {"check": "technology-decisions", **value}
        self.assertFalse(golden._check(technology, self.work, "C001")[0], "nothing decided")
        dp = self.point(("Microsoft Foundry", "Copilot Studio", "Agent in Microsoft 365 Copilot"))
        self.assertEqual(self.decide(dp)[0], 0)
        self.assertFalse(golden._check(technology, self.work, "C001")[0], "another platform")
        self.assertFalse(golden._check({**technology, "value": {"AI platform": None}}, self.work, "C001")[0])
        asked = {"check": "no-technology-question"}
        self.assertTrue(golden._check(asked, self.work, "C001")[0])
        wb.add_item_with_rules(self.work, "Q", {
            "topic": "TOP-business", "depthLevel": "L0", "title": "How should it run?", "whyItMatters": "Test.",
            "forward": [{"label": x} for x in ("Power Automate", "Azure Functions", "By hand")]})
        self.assertFalse(golden._check(asked, self.work, "C001")[0])

    def test_a_direction_counts_only_while_there_are_few_facts(self):
        self.open("sparse-first-call")
        check = {"check": "technology-decisions", "value": {"AI platform": "Copilot Studio"}}
        entry = self.work.cycle_record("C001")
        brief = self.work.path(wb.BRIEF)
        wb.write_text(brief, brief.read_text("utf-8") + "\n**Provisional: Copilot Studio**\n")
        for sparse in (True, False):
            entry["sparse"] = sparse
            self.work.save_cycle_record(entry)
            self.assertEqual(golden._check(check, self.work, "C001")[0], sparse)

    def test_neither_project_nor_notes_name_the_answer(self):
        for name in golden.TECHNOLOGY_EXAMPLES:
            root = golden.build(name, self.tmp / "neutral" / name, "onboarded")
            texts = {str(p): p.read_text("utf-8") for p in root.rglob("*") if p.suffix in (".md", ".json")}
            texts["facts"] = (golden.golden_dir(name) / "facts.md").read_text("utf-8")
            for where, text in texts.items():
                with self.subTest(example=name, file=where):
                    text = re.sub(r"Microsoft 365 Copilot licences?", "", text)
                    self.assertFalse(wb.names_technology(text), wb.TECHNOLOGY_RE.search(text))
        notes = (golden.golden_dir("bike-library") / "inputs" / "project-notes.md").read_text("utf-8")
        for part in ("where skills and availability live", "how the finder runs"):
            self.assertIn(f"Not decided yet by the technical lead: {part}", notes)


class EarlierSelections(ProjectCase):
    def test_a_selection_by_a_person_stays_valid(self):
        record = wb.Project(golden.build("review-regression", self.tmp / "decided"))
        point = record.item("DP-001")
        self.assertTrue(wb.is_technology_decision(record, point))
        self.assertTrue(wb._bound_selection(record, point))
        self.assertFalse(wb.is_provisional(record, point))


if __name__ == "__main__":
    unittest.main()
