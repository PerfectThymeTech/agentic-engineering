# Quickstart: validate grouped claim recovery

Everything runs offline from the repository root with synthetic fixtures.
Do not dispatch workflows, edit PR comments or use live decisions.

## Prerequisites

- Python 3 (`python3`, or `python` on Windows)
- No packages or tokens. Tests patch every GitHub read and write.

## Commands

```bash
# Focused suites while working
python3 -m unittest discover -s tooling/tests -p test_triage_decisions.py
python3 -m unittest discover -s tooling/tests -p test_sweep_replay.py

# What CI runs
python3 -m unittest discover -s tooling/tests -v
```

## Scenarios and expected outcomes

| # | Scenario | Expected |
| --- | --- | --- |
| 1 | One-entry and 30-entry claims; both histories show one acquisition since the claim | Preparation and publication accept; routine checks unchanged |
| 2 | REST hides the post-claim acquisition (incident shape, 24/53 totals) | `Grouped decision preparation: lock_disagrees…` |
| 3 | REST hides only older acquisitions; post-claim lists agree | Accepted |
| 4 | REST hides a second post-claim acquisition | `lock_disagrees` (today it is accepted) |
| 5 | Two acquisitions in both, released lock, none since claim | `lock_multiple`, `lock_released`, `lock_missing` |
| 6 | Each other check failed alone (selection, claim, response, original, checkout, threads, outputs, authority) | Its own code; later checks not reported |
| 7 | Selection: latest lock events differ | No claim, response stays selectable, one status line |
| 8 | Recovery inside three hours after a failed round | `waiting`, no write |
| 9 | Recovery after expiry: one grouped failed run, publisher never started in any attempt, acquire/release, no citing reply | One refresh, new code, notice; the old response is no longer selectable |
| 10 | Same as 9 with a new head, an edited response or lost access | Recovers (Q3) |
| 11 | Active run, held lock, missing or ambiguous grouped run, incomplete jobs, a grouped run that succeeded without publishing, publisher started, citing reply | Matching blocked or waiting code and next actor, no write |
| 12 | Grouped round published successfully | Rotates as today |
| 13 | Recovery repeated, delayed or after a lost confirmation; index changed before write | No second write |
| 14 | Index deleted by a maintainer | Preparation and publication refuse; next sweep posts a fresh index |
| 15 | Hostile history: repeated IDs, same-second events, missing identities, page cap | `lock_incomplete` |

No status line or log contains a login, comment body, code or token.
Contracts: [status](contracts/grouped-status.md), [lock sequence](contracts/lock-sequence.md),
[recovery](contracts/recovery-rules.md).
