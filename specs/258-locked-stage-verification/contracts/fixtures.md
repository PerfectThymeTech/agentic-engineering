# Contract: offline fixture catalog

Expected outcomes for offline tests of the binding and refusal rules. This
feature specifies the catalog only; the verification-round feature
implements and runs it (Assumptions, SC-002). Fixtures use synthetic
placeholders (`E-own`, `A-bot`, `A-other`, `G1`, `G2`, `X1`, `T0`), never
real IDs, logins or text (FR-016, SC-005). `G1` is the lock step's FR-009
gates run, `G2` the release step's, and `X1` another bot-writing run.

## Own-start binding (FR-005)

| ID | Fixture | Expected |
| --- | --- | --- |
| F1 | No new `labeled` event after the cut-off | `stopped` (`own lock unbound`); no comparison |
| F2 | Two new `labeled` events by `A-bot` in the interval | `stopped` (`own lock unbound`) |
| F3 | One new `labeled` event by `A-other` | `stopped` (`own lock unbound`) |
| F4 | One by `A-bot` and another label event in the same second | `stopped` (`own lock unbound`) |
| F5 | One by `A-bot` in REST, missing or different in GraphQL | `stopped` (`own lock unbound`) |
| F6 | One by `A-bot` outside the lock step's interval | `stopped` (`own lock unbound`) |
| F7 | One by `A-bot` already present in the V2 pre-read | `stopped` (`own lock unbound`) |
| F8 | Valid: exactly one by `A-bot`, inside the interval, in both views; P unchanged | `agree` per view, 19/19, 7/7, own start on its own line as bound |

## Release (FR-007)

| ID | Fixture | Expected |
| --- | --- | --- |
| F9 | No `unlabeled` event after the stages | `release unconfirmed`; cleanup |
| F10 | `unlabeled` by `A-other` | `release unconfirmed` |
| F11 | `unlabeled` by `A-bot`, label still present | `release unconfirmed` |
| F12 | Valid release by `A-bot`, label absent | release confirmed |

## Effects and preconditions (FR-004, FR-009, FR-013, FR-015)

| ID | Fixture | Expected |
| --- | --- | --- |
| F13 | New comment, review request or other label by `A-bot` on #185 in the window | `unexpected write` (Q10 rule 2) |
| F14 | Head moves in the window | `unexpected write` |
| F15 | Authorization edited, missing, by a non-maintainer, or run number differs | refused before any write |
| F16 | Attempt 2 | refused |
| F17 | Lock label present, or last lock event `labeled` | refused |
| F18 | Triage, sweep or SDD gates run for #185 in V1's lists of runs not completed | refused |
| F19 | Unauthorized post-cut-off event | refused |
| F20 | Rate-limit headroom below the V0 pre-funding rule | refused (`rate limit reserve`) |
| F21 | Reader skips a source | stage not `agree` |
| F26 | Agentic workflows are off | refused |
| F27 | #185 closed, draft, cross-repository, or at a head other than the authorized one | refused before any write |
| F28 | Replica pull request, simulated lock or guard, or a substituted or reused result offered as evidence | refused; stage unverified |
| F29 | Another incident (#224/#253, #237) in scope of the run | refused |
| F41 | `X1` appears in V1's `queued` and `in_progress` lists (changed status between reads), or a V1 list needs a second page | refused before any write (`overlap coverage uncertain`, Q24); no lock, no stage result |
| F46 | Every V1 list fits one page and no run appears twice, but the independent review hasn't accepted a method that rules out runs missing every list | refused before any write (`overlap coverage uncertain`, Q24) |
| F30 | Comment, label or review by `A-other` on #185 inside the window | `competing actor` (Q10 rule 3) |
| F31 | P differs from the reviewed digests, with no foreign event | `observation changed`, never a stop reason for foreign events |

## Gates-run effects (FR-009, FR-009a, Q19, Q22)

F32 and F45 assume V1's coverage `certain` under an overlap method that
the independent review accepted (FR-009a); without one, the run refuses
at V1 (F46) and never reaches them. Uncertain V1 coverage is a refusal
(F41, F46); only uncertainty found after V1 is an `unexpected write`
(F47).

| ID | Fixture | Expected |
| --- | --- | --- |
| F32 | Valid: `G1` swaps one phase label and refreshes the `sdd-status` block once, inside its job interval, no other bot-writing run overlaps | attributed; counts reported (labels added 1, removed 1, status-block edits 1); run continues |
| F33 | As F32, but `X1`, an SDD gates run for another pull request created after V1 started, is in progress during `G1`'s interval | `unexpected write` (attribution uncertain) |
| F34 | A phase-label change by `A-bot` outside `G1`'s job interval | `unexpected write` |
| F35 | A description edit by `A-bot` that changes text outside the `sdd-status` markers | `unexpected write` |
| F36 | `G1` posts a waiting or ready notice, or requests reviews | `unexpected write` |
| F37 | Two status-block edits, or two changes of one label, attributed to `G1` | `unexpected write` |
| F38 | `G1`'s job record or the description edit history can't be read within the caps | `unexpected write` |
| F40 | As F32, but `X1` was already in V1's `in_progress` list (created before the window) | `unexpected write` (a pre-existing active run counts as overlapping) |
| F47 | As F32, but V3's list of runs created since V1 started needs a second page | `unexpected write` (attribution undecided after V1, Q24); run stops and releases |

## Unverified opening (FR-011, Q21)

| ID | Fixture | Expected |
| --- | --- | --- |
| F39 | `G1` still queued or running after the 240 s wait, cancelled, or its completion can't be read | both stages `stopped` (`opening unverified`); no comparison; V3, release and V4 run |

## Post-run check (FR-012a, Q20, Q23)

| ID | Fixture | Expected |
| --- | --- | --- |
| F42 | After V4, `G2` (or a late `G1`) posts a comment or requests reviews on #185 | `unexpected write (after window)`; run report approval blocked |
| F43 | At read (1) `G2` hasn't finished, or a read fails or needs a second page | check `incomplete`; run report approval blocked |
| F44 | The linked issue gets a comment, another label, or a phase-label change by `A-bot` outside every related gates run's interval | `unexpected write (linked issue)`; run report approval blocked |
| F45 | Valid: `G2` swaps one phase label on #185 and on the linked issue and refreshes the `sdd-status` block once, inside its run interval; no other bot-writing run | check `complete`; counts reported; the run report may be put up for approval, which grants nothing |

## Caps (Cap accounting)

| ID | Fixture | Expected |
| --- | --- | --- |
| F22 | S1 uses 60; S2 needs 21 | S2 `run request cap` at request 21; V4 still has 11 |
| F23 | Any stage hits 20 pages in one view | `page cap` |
| F24 | S1 starts after minute 6 of the lock job | `stage time cap` by minute 8 |
| F25 | Rate limit falls below 50 % mid-stage | `rate limit reserve`; release runs |

Every expected output is sanitized: outcome, reason and counts only.
