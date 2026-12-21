# Contract: offline fixture catalog

Expected outcomes for offline tests of the binding and refusal rules. This
feature specifies the catalog only; the verification-round feature
implements and runs it (Assumptions, SC-002). Fixtures use synthetic
placeholders (`E-own`, `A-bot`, `A-other`, `G1`, `T0`), never real IDs,
logins or text (FR-016, SC-005). `G1` is the lock step's FR-009 gates run.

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
| F18 | Triage, sweep or SDD gates run for #185 queued or running | refused |
| F19 | Unauthorized post-cut-off event | refused |
| F20 | Rate-limit headroom below the V0 pre-funding rule | refused (`rate limit reserve`) |
| F21 | Reader skips a source | stage not `agree` |
| F26 | Agentic workflows are off | refused |
| F27 | #185 closed, draft, cross-repository, or at a head other than the authorized one | refused before any write |
| F28 | Replica pull request, simulated lock or guard, or a substituted or reused result offered as evidence | refused; stage unverified |
| F29 | Another incident (#224/#253, #237) in scope of the run | refused |
| F30 | Comment, label or review by `A-other` on #185 inside the window | `competing actor` (Q10 rule 3) |
| F31 | P differs from the reviewed digests, with no foreign event | `observation changed`, never a stop reason for foreign events |

## Gates-run effects (FR-009, FR-009a, Q19)

| ID | Fixture | Expected |
| --- | --- | --- |
| F32 | Valid: `G1` swaps one phase label and refreshes the `sdd-status` block once, inside its job interval, no other bot-writing run overlaps | attributed; counts reported (labels added 1, removed 1, status-block edits 1); run continues |
| F33 | As F32, but an SDD gates run for another pull request is in progress during `G1`'s interval | `unexpected write` (attribution uncertain) |
| F34 | A phase-label change by `A-bot` outside `G1`'s job interval | `unexpected write` |
| F35 | A description edit by `A-bot` that changes text outside the `sdd-status` markers | `unexpected write` |
| F36 | `G1` posts a waiting or ready notice, or requests reviews | `unexpected write` |
| F37 | Two status-block edits, or two changes of one label, attributed to `G1` | `unexpected write` |
| F38 | `G1`'s job record or the description edit history can't be read within the caps | `unexpected write` |

## Caps (Cap accounting)

| ID | Fixture | Expected |
| --- | --- | --- |
| F22 | S1 uses 60; S2 needs 23 | S2 `run request cap` at request 23; V4 still has 11 |
| F23 | Any stage hits 20 pages in one view | `page cap` |
| F24 | S1 starts after minute 6 of the lock job | `stage time cap` by minute 8 |
| F25 | Rate limit falls below 50 % mid-stage | `rate limit reserve`; release runs |

Every expected output is sanitized: outcome, reason and counts only.
