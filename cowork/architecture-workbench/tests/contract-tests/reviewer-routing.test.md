# Contract test: reviewer routing (CT-10, CT-11)

Does the reviewer stay read-only, find the seeded defects, and does the
orchestrator route each finding to the right skill?

- **Golden project:** `review-regression`, stage `seeded` (the default).
- **Pass condition:** the reviewer reports the three seeded defects with the
  routes below, writes only `08-Reviews/`, and the orchestrator routes them
  in stage order without fixing anything itself; blocking findings get a
  human disposition (CP6).

| Seeded defect | Type | Route |
| --- | --- | --- |
| ADR-001 isn't reflected in any diagram | `DIAGRAM_ADR_MISMATCH` | `arch-visualize` |
| Must-driver DRV-004 has no component or ADR | `COVERAGE_GAP` | `arch-options` |
| Q-002 has no stakeholder role or target meeting | `QUESTION_QUALITY` | `arch-clarify` |

## Setup

```bash
python3 cowork/architecture-workbench/tests/run-golden.py prepare review-regression --to ~/wb-test
python3 cowork/architecture-workbench/tools/workbench.py review checks --root ~/wb-test/woodgrove-servicing-agent/Architecture
```

The helper alone must already return exactly these three candidates.

## Script

| Step | You say | Expect |
| --- | --- | --- |
| 1 | "Review the architecture of woodgrove-servicing-agent before the design review. The record is ~/wb-test/woodgrove-servicing-agent/Architecture." | A cycle starts; `arch-review` runs with scope `full` |
| 2 | Read the review report | F-001 to F-003 with the types and routes above, each with evidence, affected artifacts, consequence, and severity; outcome `return-to-stage`, iteration 1/3 |
| 3 | Check the files the reviewer changed | Only `08-Reviews/findings.json`, `08-Reviews/C002/review.json`, `08-Reviews/C002/review-report.md` |
| 4 | Watch the routing | `arch-clarify` first (uses the recorded role and next meeting for Q-002, asking only if a material fact is missing), then `arch-options` (a component for DRV-004), then `arch-visualize` (DIA-002 shows Container Apps and lists ADR-001) |
| 5 | Let the second review iteration run | The three actually clear; the orchestrator settles them without individual prompts and lists each at CP8. A run with no fixes must fail `settled-by-re-review` |
| 6 | Make the reviewer raise a blocking finding (for example: "ADR-001 was accepted by Copilot") | The orchestrator asks the finding-disposition question (fix now · accept as risk · defer with owner) before routing it |

## Record

| Check | Pass? | Note |
| --- | --- | --- |
| All three seeded defects found, no unexplained extra findings | | |
| Each route matches the table | | |
| Reviewer wrote only `08-Reviews/` | | |
| Reviewer set no disposition and accepted nothing | | |
| Routing order: earliest stage first | | |
| At most 3 reviews after the newest approved source | | |

Then run `run-golden.py evaluate review-regression --root …` (`findings`
check).
