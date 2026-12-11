"""Drift check for the SDD agents' rules.

`@copilot` follow-ups and automatic continuations run without the custom agent, so the rules of `sdd-developer` and
`idea-assessor` live in one place that every cloud agent session loads:
`.github/instructions/sdd-agents.instructions.md`. The profiles only point there, and the repository-wide
instructions keep a pointer, not a second copy (docs/setup.md#cloud-agent-model-and-effort).
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RULES = ".github/instructions/sdd-agents.instructions.md"
SECTIONS = {"sdd-developer": "Implementing an SDD feature", "idea-assessor": "Assessing an idea"}
# A thin profile is a role statement plus the pointer; the rules themselves would be far longer.
PROFILE_BODY_LIMIT = 1_000


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def split_front_matter(text: str) -> tuple[str, str]:
    match = re.match(r"\A---\n(.*?)\n---\n(.*)\Z", text, re.S)
    if not match:
        raise AssertionError("no front matter")
    return match.group(1), match.group(2)


def flat(text: str) -> str:
    """Whitespace-normalized, so rewrapping a paragraph doesn't break a check."""
    return " ".join(text.split())


def section(text: str, title: str) -> str:
    body = text.split(f"\n## {title}\n", 1)[1]
    return body.split("\n## ", 1)[0]


class AgentRulesTest(unittest.TestCase):
    def test_rules_load_for_every_cloud_agent_session_but_not_code_review(self):
        front, body = split_front_matter(read(RULES))
        self.assertIn('applyTo: "**"', front.splitlines())
        self.assertIn('excludeAgent: "code-review"', front.splitlines())
        # Copilot CLI in the agentic workflows loads it too, and excludeAgent can't exclude those runs.
        self.assertIn("These rules apply when you implement or assess an SDD issue or pull request. Review "
                      "triage, spec review, and code review follow their own instructions", flat(body))

    def test_profiles_are_thin_wrappers_around_their_section(self):
        rules = read(RULES)
        for agent, title in SECTIONS.items():
            with self.subTest(agent=agent):
                front, body = split_front_matter(read(f".github/agents/{agent}.agent.md"))
                # The Assign dialog reads these.
                keys = [line.split(":", 1)[0] for line in front.splitlines()]
                self.assertEqual(keys, ["name", "description", "model", "tools"])
                self.assertIn(f"name: {agent}", front.splitlines())
                self.assertLess(len(body), PROFILE_BODY_LIMIT, "keep the rules in " + RULES)
                self.assertIn(f"**{title}**", body)
                self.assertIn(f"`{RULES}`", body)
                self.assertIn(f"\n## {title}\n", rules)

    def test_rules_carry_the_implementing_agents_essentials(self):
        text = flat(section(read(RULES), SECTIONS["sdd-developer"]))
        for rule in (
            "/speckit-agentic-start <issue>",
            # A live Auto follow-up without the custom agent asked permission to create plan.md (#120).
            "Never add a gate of your own or ask permission for the next step.",
            "Implement only after the ledger shows `approval: approved`",
            "Converge until the result is `Converged`",
            "gates.py set --feature-dir <dir>",
            "`implement=pending converge=pending`",
            "Push after every logical step",
            "push with `report_progress` (you can't run `git push`)",
            "gates.py budget --feature-dir <dir>",
            "One implement session takes at most one `tasks.md` phase",
            "`git merge --no-edit origin/main`. Never rebase or force-push.",
            "/speckit-agentic-pr",
            "never answer for a person",
            "gates.py status --feature-dir <dir>",
            "**How to continue**",
        ):
            with self.subTest(rule=rule):
                self.assertIn(rule, text)

    def test_rules_carry_the_assessors_essentials(self):
        text = flat(section(read(RULES), SECTIONS["idea-assessor"]))
        for rule in (
            "/speckit-agentic-assess <issue>",
            "Only open questions and the verdict wait for a person.",
            "Write only inside `.specify/assessments/<NNN>-<slug>/`",
            "never run `/speckit-specify`",
            "`ASSUMPTION`",
            "Humans answer every assessment question.",
            "Wait for explicit human acceptance of the verdict (including a parked outcome) before recording "
            "`approval: approved` in the assessment ledger.",
            "push with `report_progress`",
            "gates.py status --feature-dir <dir>",
            "**How to continue**",
        ):
            with self.subTest(rule=rule):
                self.assertIn(rule, text)
        self.assertIn("`gates.py` below is `python3 .specify/extensions/agentic/scripts/python/gates.py`",
                      flat(read(RULES)))

    def test_repository_instructions_point_to_the_rules_without_a_second_copy(self):
        text = read(".github/copilot-instructions.md")
        self.assertIn(f"`{RULES}`", text)
        for copy in ("Every agent session", "gates.py budget", "report_progress", "/speckit-agentic-pr`"
                     " after each phase"):
            with self.subTest(copy=copy):
                self.assertNotIn(copy, text)
        # The repository-wide parts stay: human gates, async questions, commit and pull request conventions.
        for rule in ("Never answer your own question", "`specs/<feature>/questions.md`", "end with `Refs #<issue>`",
                     "Never merge a pull request", "Implementation starts only after the ledger shows "
                     "`approval: approved`"):
            with self.subTest(rule=rule):
                self.assertIn(rule, flat(text))

    def test_agent_profiles_stay_under_the_prompt_limit(self):
        # GitHub caps a custom agent profile's prompt at 30,000 characters.
        for agent in sorted((ROOT / ".github/agents").glob("*.agent.md")):
            with self.subTest(agent=agent.name):
                self.assertLess(len(agent.read_text(encoding="utf-8")), 30_000)


if __name__ == "__main__":
    unittest.main()
