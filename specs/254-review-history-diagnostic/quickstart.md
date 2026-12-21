# Quickstart: Validate the diagnostic offline, then (only with approval) run it

No step here runs the hosted diagnostic during development (FR-015).

## 1. Offline validation (developers and reviewers)

Prerequisites: Python 3.12, Node.js (preinstalled on GitHub-hosted Ubuntu
runners and Copilot cloud agent sessions). No network or token.

```bash
python3 -m unittest discover -s tooling/tests -p 'test_review_history_diagnostic.py' -v
python3 -m unittest discover -s tooling/tests -v    # full harness, must stay green (SC-007)
python3 tooling/ci/check_action_pins.py             # SHA pins
```

Expected results:

| Scenario | Expected |
| --- | --- |
| Synthetic 19-start/7-boundary control, every Level 1 stage (gates, sweep, precheck) | `agree`, 19/19 starts, 7/7 boundaries in both views (SC-001) |
| Omission in REST only | `rest-incomplete` |
| Substitution at an equal UTC second (GraphQL) | `graphql-inconsistent`, counts equal |
| Duplicate event | non-agreeing (`rest-incomplete` or `graphql-inconsistent` by view) |
| Two starts at one UTC second, order unfixable | non-agreeing (`ambiguous order`) |
| Label event after the cut-off | `observation-changed` (`drift`) |
| Reader skips GraphQL (no decisive boundary) | `source-skipped` |
| Partial page / repeated cursor / empty middle page | non-agreeing (`partial page`) |
| Head changes between reads | `observation-changed` (`head changed`) |
| Live head other than the incident head, one boundary's eligibility flipped | `equivalence-not-established` (`eligibility at later head`), never `agree` |
| Approval's repository, PR or head differs from the live scope at authorization | run `refused` (`approval mismatch`), no stage reads history |
| Live head moves after authorization, before a stage binds | that stage `equivalence-not-established` (`scope mismatch`), no history read |
| Pre-check reads GraphQL but not REST | precheck `source-skipped` (`not read`) |
| GraphQL actor can't be established for a returned event | `graphql-inconsistent` (`invalid record`) |
| 403/404, hidden or `ghost` actor, `null` node on a reader endpoint | `equivalence-not-established` (`access differs`) |
| Every state-changing request type (`PUT`, `PATCH`, `DELETE`, REST `POST`, GraphQL mutation, other host) | refused before sending (SC-002) |
| Each cap and the rate-limit reserve | `stopped` with its fixed reason, within the cap (SC-005) |
| Concurrent dispatches, rerun (attempt 2), lagging listing, wrong run number or workflow, run created before approval, approval edited after run, missing run values | refused before any history read (SC-008) |
| PR that changes `tooling/ci` | gates `equivalence-not-established` (`gates ran PR code`) |
| Altered pre-check script bytes | precheck `equivalence-not-established` |
| Any run | `snapshot` and `publication` `unverified`, owner #258 (SC-004) |
| All captured stdout across tests | no IDs, logins, bodies, digests or tokens (SC-003) |
| Workflow inspection | `workflow_dispatch` only, read scopes only, no artifacts, caches, outputs, concurrency, dispatches (SC-002) |

Contracts: [dispatch-and-approval](contracts/dispatch-and-approval.md),
[reviewed-digests](contracts/reviewed-digests.md),
[outcome-log](contracts/outcome-log.md), [transport](contracts/transport.md).

## 2. Before any hosted run (all required; any missing one is a blocker)

1. This feature is merged after analyze, approval, converge and human
   review; #247's two-level contract is merged and reconciled (FR-014).
2. An independent reviewer (not the implementing agent) has reviewed the
   isolation design from the docs, the workflow file and the offline tests
   and recorded the review (FR-012, SC-006).
3. The reference version is accepted under #241's offline reference
   acceptance, and the reviewed digest file computed from it is on the
   default branch through its own reviewed PR (Q9, FR-004).
4. A separate written approval for this one run exists, in the
   [approval format](contracts/dispatch-and-approval.md), naming the next
   run number of the workflow.

## 3. Operator procedure (only after section 2)

1. Confirm the PR's head equals the approval's `head` and the workflow's
   next run number equals `run-number`. If either changed, stop and get a
   new approval.
2. Actions → *Review history diagnostic* → *Run workflow* on the default
   branch with `pr`, `approval`, `reference`. Dispatch once; never rerun.
3. To stop: cancel the run. A cancelled or refused run consumes the
   approval; a new run needs a new approval.
4. Read the five `review-history-diagnostic stage=` lines and the run line
   in the log. `agree` means present agreement at the observation time,
   not historical reconstruction.
5. Record the outcome privately if needed; don't paste log lines into
   issues as proof of identities.

A passing diagnostic does not unblock #185, #237 or #224, and grants no
repair, review, readiness, publication, activation or merge authority.
