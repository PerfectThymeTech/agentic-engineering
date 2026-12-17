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
internal to `gh`. Compare the new path with the same fixture, excluding
the pre-lock evidence scan and completion wait from discovery.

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
