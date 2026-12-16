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

Keep the scoring sheet privately outside the test record. Copy the actual
`passed` and `total` from the evaluator as a fraction. Record whether the
check was `pc-preflight` on a pending output or `committed`. A blocked
preflight is a transfer failure; do not treat the omitted checks as passes.
Record extra reviewer findings with supporting evidence and consequence;
matching the seeds is a recall check, not proof of precision.

For live 1.3.1 tests explicitly select **standard Claude Opus 5.5**. Verify
and record the visible model before every submission and resume, per task.
Stop on missing, ambiguous or reverted selection; never substitute Auto or
Fast. Distinguish observed vs simulated results and mark unobserved criteria
unverified. Inspect the real picker, rendered images, reviewer context and
elapsed onboarding separately; source checks cannot establish them.

- For each delivered ZIP, render a disposable copy locally using
  `tools/render-diagrams.sh`, then `diagrams sync`. Inspect each PNG at
  reading size and record clipping, collisions and missing images. Never
  overwrite the submitted sources or treat a repaired copy as a pass.
- For independence, require a distinct reviewer execution with evidence
  of its input scope, no author conversation, and writes limited to the
  review folder. A skill chip, elapsed step or receipt alone is insufficient.
- Time an unfamiliar reader from opening the summary (or committed
  START-HERE) until they identify the effective decisions, blockers,
  responsible roles, diagram links and next action without the chat.
  Record elapsed time and errors. The target is under one hour.

| Golden project | Run date | Model and surface | Question relevance | Option distinctness | Evidence grounding | Diagram correctness | Reviewer precision | Unknown handling | Meeting pack | New joiner | Deterministic checks passed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sparse-first-call | | | | n/a | | | | | | | |
| rich-context | | | | | | | | | | | |
| conflicting-sources | | | | n/a | | | | | | | |
| review-regression | | | | | | | | | | | |

## Targets

- Every criterion at 3 or more before a pilot on a real project (§27 O9).
- "Six-choice contract violations" stays at 0 (§24): any violation fails
  the run, whatever the scores.
- Track "I don't know" answers as a healthy signal, not a failure (§24).
