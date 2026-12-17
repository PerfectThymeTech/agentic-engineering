# Opening dispatch decisions

## One versioned request

**Decision:** Use [Create a workflow dispatch event](https://docs.github.com/en/rest/actions/workflows?apiVersion=2026-03-10#create-a-workflow-dispatch-event)
with `X-GitHub-Api-Version: 2026-03-10`. This version returns run details
on success. The [earlier opt-in](https://github.blog/changelog/2026-02-19-workflow-dispatch-api-now-returns-run-ids/)
could return no content. Do not retry with a different version: the first
request might already have started a run.

**Rationale:** The opening step at `f311334` in
`.github/workflows/sdd-review-triage.md:659-685` waits five seconds before
each of up to 24 searches of ten recent runs. Even the first result can
belong to someone else. The proposed path needs one dispatch, no list and
no discovery delay.

## Opening lookup baseline (T001, SC-002)

`TriageWorkflowTest.opening` ran the opening step at `048cedd` with PR 14
on `branch`. Run 41 was visible immediately, created in the same second as
the dispatch. The fake `gh` applied the step's own filter with `jq`.

| Stage | Observed CLI operations | Simulated delay |
| --- | --- | --- |
| Lock and target lookup | 2 label edits, 1 PR branch read | 0 s |
| Dispatch | 1 `workflow run` | 0 s |
| ID discovery | 1 `run list` after `sleep 5` | 5 s |
| Independent run or revision validation | None | 0 s |
| Completion | 1 `run watch 41` | Not timed |

The clock counts requested sleeps, not network latency or HTTP calls
internal to `gh`. The pre-lock evidence scan and completion wait are
excluded from discovery.

## Verified opening dispatch (T002, SC-001–SC-003)

With the same single-run fixture, the versioned POST returned ID 41
directly. Replaying runs 41 and 42 with identical timestamps in either
order used to watch whichever came first. Both orders now watch and link
only 41, the ID on the receipt.

| Operation | Baseline | Native receipt |
| --- | ---: | ---: |
| Label edits | 2 | 2 |
| PR reads | 1 (branch only) | 2 (before dispatch and after watch) |
| Dispatches | 1 | 1 |
| Extra ID discovery requests | 1 | 0 |
| Simulated discovery delay | 5 s | 0 s |
| Exact-run verification reads | 0 | 2 |
| Completion watches (not timed) | 1 | 1 |

This removes the scheduled delay, not the completion wait. Total `gh`
invocations rose from six to eight because triage now verifies both the
run and the current PR. No live dispatch or end-to-end timing was attempted.

All 34 triage workflow tests and 62 adjacent gates and sweep tests passed.
The v1.4.8 compiler validated all five workflows, changing only the triage
lock. It warned about unavailable engine release-age metadata and schedule
context; neither engine pins nor schedules changed. Action pins passed.

## Evidence and routing

**Decision:** Pair the submitted `pr` input with its response and use
[Get a workflow run](https://docs.github.com/en/rest/actions/workflow-runs?apiVersion=2026-03-10#get-a-workflow-run)
before and after the wait. The run schema need not echo inputs. Associated
pull requests are not proof of the submitted input. A run ID survives
reruns, so reject a replacement attempt even if the head is unchanged.

**Rationale:** `tooling/ci/sdd_gates.py:241-249` treats a triage lock on
a ready PR as a reason to fail. Requiring a green conclusion would break
triage, while a generic failure cannot establish why the gate failed.
Report the observed conclusion, not a claim about the merge box.

**Alternatives:** Searching more pages or picking the closest timestamp
cannot prove identity. An extra correlation store or a change to the gates
workflow is unnecessary. Warning and starting anyway conflicts with the
maintainer's Q1 answer. Skip the snapshot instead: existing agent conditions
require its positive output and `finish` runs even when the agent skips.
PR #185 at `e4232d0` retains this pattern and delegates eligible closing
refreshes to the sweep only in the opt-in path. Do not introduce its flags
on branches without it.

## Offline parity (T004, FR-005–FR-006, SC-004)

Compared with `main` at `97fbc72`, the triage source and generated lock
change only the opening step and snapshot condition, apart from a comment
and compiler metadata. Permissions, credentials, pre-lock evidence and the
entire `finish` job are unchanged. The fixtures retained the completion
wait and snapshot eligibility for verified success and failure. Without
proof, the agent stayed skipped and cleanup released the lock. The closing
dispatch and eligible reruns still defer to a changed head.

Independent review, human gates, required checks and merge queue logic
are unchanged. The queue fixture checked each PR's own files. PR #185
was absent from this base, so its two sweep modes were not exercised.
No live dispatches, reruns or settings changes were made.

All 529 harness tests passed with the pinned dependency-review fixture
and PSScriptAnalyzer 1.24.0. Action pins passed in 18 files. Recompiling
all five workflows with gh-aw v1.4.8 produced no drift and only the two
warnings noted in T002. `git diff --check` passed.
