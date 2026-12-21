# Contract: offline fixture catalog

Expected outcomes for offline tests of the binding and refusal rules. This
feature specifies the catalog only; the verification-round feature
implements and runs it (Assumptions, SC-002). Fixtures use synthetic
placeholders (`E-own`, `A-bot`, `A-other`, `T0`), never real IDs, logins or
text (FR-016, SC-005).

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
| F13 | New comment, review or other label on #185 in the window | `unexpected write` |
| F14 | Head moves in the window | `unexpected write` |
| F15 | Authorization edited, missing, by a non-maintainer, or run number differs | refused before any write |
| F16 | Attempt 2 | refused |
| F17 | Lock label present, or last lock event `labeled` | refused |
| F18 | Triage, sweep or SDD gates run for #185 queued or running | refused |
| F19 | Unauthorized post-cut-off event | refused |
| F20 | Rate-limit headroom below the V0 pre-funding rule | refused (`rate limit reserve`) |
| F21 | Reader skips a source | stage not `agree` |

## Caps (Cap accounting)

| ID | Fixture | Expected |
| --- | --- | --- |
| F22 | S1 uses 60; S2 needs 34 | S2 `run request cap` at request 34; V4 still has 6 |
| F23 | Any stage hits 20 pages in one view | `page cap` |
| F24 | S1 starts after minute 6 of the lock job | `stage time cap` by minute 8 |
| F25 | Rate limit falls below 50 % mid-stage | `rate limit reserve`; release runs |

Every expected output is sanitized: outcome, reason and counts only.
