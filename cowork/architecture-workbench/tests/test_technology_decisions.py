"""Issue #425: the Workbench asks what a solution needs and decides the technology itself."""

from __future__ import annotations

import re
import unittest

import golden

SKILLS = golden.WORKBENCH_ROOT / "skills"
LIST = SKILLS / "_shared" / "technology-decisions.md"
BANK = SKILLS / "arch-clarify" / "question-bank"
FAMILIES = ("AI platform", "Runtime", "Data store", "Integration")
# These questions ask for a fact, so an answer may name what people already have.
FACT_QUESTIONS = {"QB-CST-03"}
PRODUCTS = re.compile(r"Copilot Studio|Microsoft 365 Copilot|Foundry|Power Automate|Logic Apps|Azure Functions|"
                      r"Container Apps|SharePoint list|Dataverse|Azure SQL|Service Bus|Event Grid|API Management|"
                      r"\bno AI\b|\buse(?:s|d)? (?:generative )?AI\b", re.I)
EXAMPLES = {
    "handbook-helper": ({"QB-AI-01": "A", "QB-USR-01": "A", "QB-USR-03": "A", "QB-AI-12": "A", "QB-AI-04": "A",
                         "QB-CST-03": "A", "QB-DLV-06": "A"}, {"AI platform": "Agent in Microsoft 365 Copilot"}),
    "service-desk": ({"QB-AI-01": "B", "QB-USR-01": "A", "QB-USR-03": "A", "QB-AI-12": "B", "QB-AI-04": "A",
                      "QB-CST-03": "B", "QB-DLV-06": "A"}, {"AI platform": "Copilot Studio"}),
    "claims-check": ({"QB-AI-01": "B", "QB-USR-01": "B", "QB-USR-03": "C", "QB-AI-12": "C", "QB-AI-04": "B",
                      "QB-CST-03": "C", "QB-DLV-06": "B"}, {"AI platform": "Microsoft Foundry"}),
    "bike-library": ({"QB-AI-01": "C", "QB-USR-01": "A", "QB-USR-03": "A", "QB-INT-11": "A", "QB-DAT-01": "B",
                      "QB-DAT-11": "A", "QB-DLV-06": "A", "QB-DLV-10": "C"},
                     {"AI platform": "No AI", "Runtime": "Power Automate", "Data store": "SharePoint list"}),
}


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

    def test_the_list_names_what_to_look_up_and_no_limits_or_prices(self):
        text = LIST.read_text(encoding="utf-8")
        self.assertIn("arch-research", text)
        self.assertNotRegex(text, r"(?i)[€$]|\b(EUR|USD)\b|\d+\s?(%|GB|MB|users|requests|calls|items|records|minutes|per )")

    def test_the_facts_of_the_examples_lead_to_the_expected_technologies(self):
        for name, (facts, expected) in EXAMPLES.items():
            for family, technology in expected.items():
                with self.subTest(example=name, family=family):
                    left = [c for c, ruled_out in candidates(family) if not ruled_out & set(facts.items())]
                    self.assertTrue(left)
                    self.assertTrue(left[0].startswith(technology), left)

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
                        self.assertNotRegex(text, PRODUCTS)

    def test_questions_about_deciding_facts_explain_the_effect_without_a_product(self):
        questions = bank()
        deciding = set(re.findall(r"`(QB-[A-Z]+-\d+)`", "".join(sections()[f] for f in FAMILIES)))
        for identifier in sorted(deciding):
            with self.subTest(question=identifier):
                self.assertTrue(questions[identifier]["Explain (choice 5)"].strip())
                if identifier not in FACT_QUESTIONS:
                    self.assertNotRegex(questions[identifier]["Explain (choice 5)"], PRODUCTS)
                    for effect in questions[identifier]["effects"].values():
                        self.assertNotRegex(effect, PRODUCTS)


if __name__ == "__main__":
    unittest.main()
