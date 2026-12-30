---
feature: 476-azure-baseline
issue: 476
awaiting: agent
clarify: passed
clarify_rounds: 1
plan: done
tasks: done
analyze: passed
analyze_passes: 4
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: pending
converge_passes: 0
converge_gap_passes: 0
updated: 2026-12-30
---

# Gate ledger: 476-azure-baseline

This file records the human-gated loops for this feature. Agents update the
front matter with `.specify/extensions/agentic/scripts/python/gates.py`, and
the `SDD gates` CI check reads it before merge. Mark a gate as passed only
after its requirements are met. *Who decided* in `REVIEW.md` says what counts
as a person's answer or approval.

| Key | Meaning |
| --- | --- |
| `awaiting` | Who must act next: `human` (open questions), `agent`, or `none` |
| `clarify` | `passed` only when a fresh clarify scan finds **no** remaining questions |
| `analyze` | `passed` only when a fresh analyze pass reports **no** unresolved findings |
| `accepted_risks` | LOW/MEDIUM analyze findings that the human explicitly accepted (listed below) |
| `approval` | The human approved the plan and tasks for implementation |
| `converge` | `/speckit-converge` reported `Converged` |
| `converge_gap_passes` | Nonconverging passes since the last explicit answer to the converge gate, across sessions |

## Accepted risks

<!-- One bullet per accepted finding: `- <ID> (<SEVERITY>) <summary> — accepted by @user on YYYY-MM-DD: <reason>` -->

## History

- 2026-12-30 — clarify round 1 posted (P476a, Q1-Q5); plan.md and tasks.md are drafts on the recommended answers
- 2026-12-30 — clarify round 1: 5 answered, 0 deferred, P476a by @marvinbuss: https://github.com/PerfectThymeTech/agentic-engineering/pull/482#issuecomment-8204889381
- 2026-12-30 — agent decision Q6: a stage works with only the container subnet, except prd — the issue describes this case, and one or two subnets must work
- 2026-12-30 — agent decision Q7: one narrow own network role for preview places — the ready-made role allows other network services
- 2026-12-30 — agent decision Q8: the check also runs for an upgrade that changes infra/ — a path filter can't tell the difference, and it needs no setting
- 2026-12-30 — agent decision (visual): one flowchart at the top of the guide, left to right — it is the order in which a change travels
- 2026-12-30 — clarify passed after 1 round(s); fresh scan found no remaining questions
- 2026-12-30 — analyze pass 1 at 63df01c25b1ab30cbccd0381ed2109016d3af825: 8 findings, 0 CRITICAL, 0 HIGH. F1 MEDIUM places share one environment; F2 MEDIUM T009 check can't be observed in this pull request; F3 MEDIUM no update path for the pinned versions; F4 MEDIUM removing Azure leaves links; F5 LOW size rule can't be checked for IDs; F6 LOW app has one identity, not two; F7 LOW impact and scenario count incomplete; F8 LOW wording of the DNS rule
- 2026-12-30 — agent decision Q9 (F1, MEDIUM): each preview place gets its own container environment and subnet — unread code of two pull requests must not reach each other; no change with one place
- 2026-12-30 — agent decision Q10 (F2, MEDIUM): the proof that other pull requests start no run is the first one after the merge — GitHub compares all files of a pull request
- 2026-12-30 — agent decision Q11 (F3, MEDIUM): the guide has the Dependabot entries, the template doesn't switch them on — FR-011 forbids updates for repositories without Azure
- 2026-12-30 — agent decision Q12 (F4-F8): corrected the texts in place — each had one clear fix
- 2026-12-30 — spec changed by Q9: clarify, plan, tasks and analyze reopened and scanned again; no new question
- 2026-12-30 — analyze pass 2 at d28fe285a1b111d54e5dd23bb2cb634103d63ae6: 1 finding. F9 LOW T002 doesn't check the private DNS zones of create
- 2026-12-30 — agent decision Q13 (F9, LOW): added to the check of T002 — acceptance scenario 3 of user story 2 asks for it
- 2026-12-30 — analyze pass 3 at d735a690cd2d2cc209a4bdb19db0117543d16cad: 1 finding. F10 LOW the contract doesn't explain location and tags
- 2026-12-30 — agent decision Q14 (F10, LOW): added both rows — the settings were in the example already
- 2026-12-30 — analyze passed after 4 pass(es) at 1e7bb0acb9e99d6155aec0c45e734168b0f119ee; waiting for approval
- 2026-12-30 — approved for implementation by @marvinbuss: design 1e7bb0acb9e99d6155aec0c45e734168b0f119ee, https://github.com/PerfectThymeTech/agentic-engineering/pull/482#issuecomment-8205132799; decided by the coordinating agent under the user's standing approval of 2026-12-26
- 2026-12-30 — scope compared before T001: issue #476, approved design and diff agree; no change
- 2026-12-30 — T001 done: 26 tests pass for each of the four settings files; all 25 wrong settings get the sentence that names them; actionlint passes
- 2026-12-30 — T002 done: 31 tests pass for each stage; a missing security group, a missing route table and a second network each make a test fail; the real azapi provider accepts the request
- 2026-12-30 — T003 done: 37 tests pass for each stage; an open Premium registry and an open environment each make a test fail
- 2026-12-30 — T004 done: 8 tests pass for each stage; open storage and storage with a key each make a test fail; the layer creates no identity and no permission
- 2026-12-30 — T005 done: 3 tests pass on Python 3.10 and 3.13, also 15 times under load; the check fails for a lost value and for missing permission; the image is built in CI only, because Docker does not run on this PC
- 2026-12-30 — T006 done: 43 tests pass for each stage; an allowed company network, a missing range and a public place each make a test fail. Added one rule to data-model.md: 100.100.0.0/16, which Container Apps uses inside an environment (Microsoft: rules of the subnet also apply to such traffic)
- 2026-12-30 — T007 done: 46 and 10 tests pass for each stage; a broader role, an additional permission and a sign-in without the environment each make a test fail
- 2026-12-30 — T008 done: the guide explains every setting; its links and the diagram are valid; no sentence is longer than 26 words. First CI run of the check: 48 seconds, 52652168115
- 2026-12-30 — found during T009: an upgrade copies .github and docs but not infra/. The check now does nothing without the baseline, and its commands are in infra/check.sh, one file more than in the plan's structure
- 2026-12-30 — T009 done: without infra/, docs/azure.md and azure-check.yml, 631 harness tests run; the only failures are symlink tests that need a special right on Windows (WinError 1314)
- 2026-12-30 — merged main (#484, #486); both changelog entries kept; upgrade note added
