# Evaluation rubric (LLM output quality)

The deterministic checks (`python3 -m unittest discover`, and
`run-golden.py evaluate`) say whether a cycle followed the rules. This rubric
says whether its output was **good** (design §26.3). Score each criterion
from 1 to 5 after a golden-project run; 2 and 4 sit between the anchors.

| Criterion | 1 (poor) | 3 (acceptable) | 5 (excellent) |
| --- | --- | --- | --- |
| Question relevance | Generic | Topic-relevant | Targets the decision blocker |
| Option distinctness | Variants | Different | Different trade-off profiles |
| Evidence grounding | None | Some references | All claims referenced |
| Diagram correctness | Inconsistent | Mostly consistent | Fully consistent, with legend |
| Reviewer precision | Many false positives | Some | Few, actionable |

## Workbench additions

These come from the design's principles and metrics (§1.4, §24) and apply
to every run:

| Criterion | 1 (poor) | 3 (acceptable) | 5 (excellent) |
| --- | --- | --- | --- |
| Unknown handling | Fills gaps with plausible defaults | Asks, but sometimes nudges toward an answer | Every unknown becomes a backlog item with a role; no pressure |
| Meeting pack usefulness | Generic agenda | Covers the open items | Ready to use: ordered by what blocks decisions, timeboxed, by stakeholder |
| New joiner continuity | Needs the chat to understand | START-HERE plus some digging | START-HERE, status, brief, and cycle summary tell the story in under an hour |

## Scoring sheet

Copy this table into the run's notes (for example
`11-Cycle-History/<cycle>/evaluation.md` in a test project, never in a
customer record).

| Golden project | Run date | Model and surface | Question relevance | Option distinctness | Evidence grounding | Diagram correctness | Reviewer precision | Unknown handling | Meeting pack | New joiner | Deterministic checks passed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sparse-first-call | | | | n/a | | | | | | | /16 |
| rich-context | | | | | | | | | | | /13 |
| conflicting-sources | | | | n/a | | | | | | | /11 |
| review-regression | | | n/a | n/a | | | | | | | /8 |

## Targets

- Every criterion at 3 or more before a pilot on a real project (§27 O9).
- "Six-choice contract violations" stays at 0 (§24): any violation fails
  the run, whatever the scores.
- Track "I don't know" answers as a healthy signal, not a failure (§24).
