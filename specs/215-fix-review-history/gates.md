---
feature: 215-fix-review-history
issue: 215
awaiting: agent
clarify: passed
clarify_rounds: 1
plan: done
tasks: done
analyze: passed
analyze_passes: 1
accepted_risks: 0
approval: approved
approved_by: marvinbuss
implement: done
converge: converged
converge_passes: 2
converge_gap_passes: 1
review_rounds: 0
updated: 2026-12-17
---

# Gate ledger: 215-fix-review-history

This file records the human-gated loops for this feature. Agents update the
front matter with `.specify/extensions/agentic/scripts/python/gates.py`, and
the `SDD gates` CI check reads it before merge. Don't mark a gate as passed
on the human's behalf.

| Key | Meaning |
| --- | --- |
| `awaiting` | Who must act next: `human` (open questions), `agent`, or `none` |
| `clarify` | `passed` only when a fresh clarify scan finds **no** remaining questions |
| `analyze` | `passed` only when a fresh analyze pass reports **no** unresolved findings |
| `accepted_risks` | LOW/MEDIUM analyze findings that the human explicitly accepted (listed below) |
| `approval` | The human approved the plan and tasks for implementation |
| `converge` | `/speckit-converge` reported `Converged` |
| `converge_gap_passes` | Nonconverging passes since the last explicit answer to the converge gate, across sessions |
| `review_rounds` | Rounds of automated review triage on the pull request (decisions are in the PR's triage summary comments) |

## Accepted risks

<!-- One bullet per accepted finding: `- <ID> (<SEVERITY>) <summary> — accepted by @user on YYYY-MM-DD: <reason>` -->

## History

- 2026-12-17 — clarify round 1: 1 question(s) posted
- 2026-12-17 — clarify round 1: 1 answered, 0 deferred; Q1 A at eb872ff3, PR #223 comment 7805948959; not implementation approval
- 2026-12-17 — clarify passed after 1 round(s); fresh scan found no remaining questions; requirements checklist 16/16
- 2026-12-17 — plan created or updated: compare independent coverage only at decisive resolved-thread boundaries
- 2026-12-17 — tasks created or updated: T001 reproduces the false count; T002 restores green
- 2026-12-17 — analyze passed after 1 pass(es); waiting for approval. All 5 requirements and 4 success criteria covered by 6 tasks; 16/16 checklist items complete; no findings or accepted risks.
- 2026-12-17 — approved for implementation by @marvinbuss: T001–T006 at fe02cdb96a6f6c81d630759b9a355845b0b70cc0 (PR #223 comment 7806317049); 16/16 checklist items complete
- 2026-12-17 — implement session: T001 (Phase 1: Setup — reproduce the discrepancy)
- 2026-12-17 — T001: compared #185 at fbd3756 (separate finding context untouched). Offline, both readers matched pending IDs on 35 resolved threads: 600/700/741 events, 24/26/28 locks, 5/2/0 pending, no escalations. Lock 615 first changes the count. One later instruction blocks once. Targeted tests: 93/93 before; 94/95 after. Only the new conflicting-history assertion fails: with 600 REST events and 28 independent label starts available, gates exits 0 and publishes five while the full pre-check sees none. Hosted coverage remains unknown.
- 2026-12-17 — paused after T001: Phase 1 done
- 2026-12-17 — resumed: T002
- 2026-12-17 — implement session: T002 (Phase 2: Foundation — validate before counting)
- 2026-12-17 — T002: rechecked #185 at 9d55560; verified inputs precede counting, leaving separate finding checks and permissions alone. CI 50056748095 and local T001 reproduced five false blockers. After the fix 103/103 targeted tests passed. Manual CLI replay: confirmed 600 events gave 5, 600 versus full evidence stopped before counts, restored 741 gave 0. One label traversal shared across 35 sensitive threads; none for invariant outcomes. Independent code review addressed full-width IDs, superseded writers and terminal cursor repeats.
- 2026-12-17 — Full local harness: 682/683 passed with the pinned dependency-review fixture. Only the unrelated PowerShell fixture lacked PSScriptAnalyzer 1.24.0 (1.25.0 installed; gallery unavailable); hosted CI installs the pin.
- 2026-12-17 — paused after T002: Phase 2 done
- 2026-12-17 — resumed: T003
- 2026-12-17 — implement session: T003–T004 (Phase 3: User Story 1 — agree on pending work)
- 2026-12-17 — T003: rechecked #185 at 619a3aa; separate finding checks and permissions unchanged. Four initial parity failures; now 109/109 focused tests pass. Both workflow readers agree with gates at 5/2/0 and retain one in-round instruction across 100/101 labels. Human-only work skips the agent. Independent review led to regressions for overlapping comment pages and a handoff followed by a later update. gh-aw compiled 5/5 workflows with metadata and schedule warnings; only the triage lock changed.
- 2026-12-17 — T004: replayed sweep, preparation and publication before/after verified reads. A full 741-event dry run skipped; 600 events against full labels and a changed live head stopped before planning. An unconfirmed earlier escalation blocked grouped preparation and both grouped and inline publication before reading outputs. 163/163 focused tests passed, including the updated auto-continuation wiring mock. Full harness: 690/691 passed with the pinned dependency-review fixture; only the existing PSScriptAnalyzer 1.24.0 fixture was unavailable locally (1.25.0 installed).
- 2026-12-17 — T004 independent review: reproduced a batch abort on a single incomplete observation. The affected PR now blocks without dispatch; the next valid PR still proceeds and the batch returns failure. Final checks: 164/164 focused, 691/692 full (same missing PowerShell pin).
- 2026-12-17 — paused after T004: Phase 3 done
- 2026-12-17 — resumed: T005
- 2026-12-17 — implement session: T005 (Phase 4: User Story 2 — recover from incomplete evidence)
- 2026-12-17 — T005: gates, pre-check and snapshot all reported incomplete for 6 REST pages (600 events, 24 locks) against 1 label page (28 events, 28 locks); 8 REST pages (741 events, 28 locks) restored complete coverage. A corroborated 600-event end was valid. These are offline counts, not evidence of hosted truncation. Independent review led to checks for missing lock IDs, partial comments and open-thread permission failures. Cleanup preserved; no permissions or merge requirements changed.
- 2026-12-17 — T005 verification: 169/169 focused, 698/699 full with pinned dependency-review fixture. Only the PSScriptAnalyzer 1.24.0 fixture failed (1.25.0 installed; PSGallery unavailable). Action pins, actionlint, ShellCheck and diff checks passed. gh-aw compiled 5/5 twice with identical triage lock and release metadata/schedule warnings.
- 2026-12-17 — paused after T005: Phase 4 done
- 2026-12-17 — resumed: T006
- 2026-12-17 — implement session: T006 (Phase 5: Cross-cutting validation)
- 2026-12-17 — T006: verified the troubleshooting links and Actions step names. Offline gates, pre-check and snapshot at the same synthetic revision and head (13:36:22–23 UTC) agreed on 5/2/0 pending at 600/700/741 events (6/7/8 pages, 24/26/28 locks). First change: lock 615 reduces five to three. The short reads against 28 label locks blocked with round starts disagree; the restored read skipped the agent. A later instruction blocked once. Hosted reads were at different times; their actual event and lock counts remain unknown, not proof of truncation.
- 2026-12-17 — T006 checks: 118/118 quickstart and 699/699 full tests passed using the official PSScriptAnalyzer 1.24.0 release isolated in temporary storage and CI dependency-review fixture. Pinned actionlint, ShellCheck and action pins passed; PowerShell lint had one warning, no errors. gh-aw v1.4.8 validated 5/5 workflows without drift (release metadata and scheduling warnings).
- 2026-12-17 — implementation complete
- 2026-12-17 — Convergence pass 1: checked 5 FRs, 4 SCs, 8 acceptance scenarios, 4 plan decisions, 6 tasks and 7 principles. Five HIGH partial gaps reproduced offline. Independent code review found missing grouped and escalation authors, open-thread permission drift and redundant grouped-completion verification. The pre-check also accepted an invalid calendar date rejected by both Python readers. Appended T007–T011 under existing approval; no change to design or merge policy.
- 2026-12-17 — paused in converge after pass 1: Phase 5 done; T007–T011 await a fresh implementation session
- 2026-12-17 — resumed: T007
- 2026-12-17 — implement session: T007–T011 (Phase 6: Convergence); rechecked #185 at 619a3aa
- 2026-12-17 — T007: reproduced all 15 incomplete competitor cases across selection, preparation and publication before the guard. All 50 grouped tests now pass, including valid claim and non-writer controls.
- 2026-12-17 — T008: before the fix a missing escalation author yielded zero blockers. All three readers now block unknown attribution, count a trusted escalation as human work and ignore known impersonators. 169 focused tests passed; five workflows compiled and validated.
- 2026-12-17 — T009: reproduced the pre-check accepting February 30 as March 2. All readers reject invalid calendar, rollover and fractional timestamps and agree for an equivalent -05:00 offset. 170 focused tests and five workflow compilations passed.
- 2026-12-17 — T010: reproduced pre-check no-work despite unavailable permission between rounds 24 and 48. Unknown permission now blocks all three paths; write/read controls preserve 0/1 human blockers and no independent traversal or repeated work. 171 focused tests and five workflow compilations passed.
- 2026-12-17 — T011: reproduced a superseded lock requirement, then verified original commands and audited completions without a second timeline. Six invalid controls still require evidence. Independent review exposed a UTC offset mismatch; normalized the verified source and retested. 705/705 tests passed with CI fixtures, five locks reproduced without drift, pins, actionlint and ShellCheck passed; one unrelated PowerShell warning, no errors.
- 2026-12-17 — Independent review (T007): reproduced a confirmed non-writer blocking publication with a missing timestamp. Now omit confirmed denials on invalid time evidence, retaining errors for eligible or unknown authors. 106 sweep and grouped tests passed.
- 2026-12-17 — Independent review (T008): reproduced an unrelated issue comment with a quoted footer aborting the snapshot. Check the round heading first; all 69 workflow tests and five compilations passed.
- 2026-12-17 — implementation complete
- 2026-12-17 — converged after 2 pass(es); tests green. Checked 5 FRs, 4 SCs, 8 scenarios, 4 plan decisions, 11 tasks and 7 principles. No gaps. Independent review verified all three follow-up fixes at b9df7ad. 707/707 offline tests, 5/5 workflow compilations without drift, action pins, actionlint and ShellCheck passed; PowerShell had one unrelated warning, no errors. CodeQL: zero alerts.
