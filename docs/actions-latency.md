# Measure Actions and SDD handoff latency

Use this report to find where time passed: before a job existed, waiting
for a runner, running on it, or between an SDD request and its result.
Run the commands from the repository root with Python 3.10 or later.
The CLI prints Markdown to standard output. It never dispatches or retries
workflows, changes SDD state or downloads job logs.

## Try the offline comparison

This [synthetic snapshot](../tooling/tests/fixtures/actions_latency/comparison.json)
needs neither GitHub access nor credentials. Its links illustrate the format,
not real runs. Repeat the command for identical Markdown.

```sh
python3 tooling/repo/actions_latency.py --repo example/project \
  --window 2026-12-16T10:00:00Z 2026-12-16T11:00:00Z \
  --compare 2026-12-16T11:00:00Z 2026-12-16T12:00:00Z \
  --replay tooling/tests/fixtures/actions_latency/comparison.json
```

| Metric | Baseline | Comparison |
| --- | ---: | ---: |
| Started jobs | 12 | 6 |
| Pushes | 4 | 2 |
| Started jobs per push | 3 | 3 |
| Runner-seconds | 116 | 58 |
| Runner-seconds per push | 29 | 29 |

Job starts halved, but so did pushes. Neither rate improved. The second
attempt of run 10 started after 11:00 and still belongs to the baseline.
The groups differ, and the retry lacks a creation origin. Inspect the
grouped rows before interpreting the lower pickup p95.

## Read live history

Use your existing GitHub CLI (`gh`) access to GitHub.com. Choose recent
UTC bounds for a repository you can read. For example, to inspect the
[original sample window](https://github.com/PerfectThymeTech/agentic-engineering/issues/201):

```sh
python3 tooling/repo/actions_latency.py --repo PerfectThymeTech/agentic-engineering \
  --window 2026-12-16T22:17:20Z 2026-12-17T00:17:20Z
```

Add `--compare START END` for a second window. Use timestamps ending in
`Z`; each window includes its start and excludes its end. Both windows use
one observation time. Jobs and retries follow the original run creation;
handoffs follow their trigger. Linked evidence at or after the window end
but through observation is **spillover**, not new work in the next window.
Push, review and task counts use the events' own times.

Live reads use bounded, paginated GET requests. History can expire, the
events feed can lag, and access or rate limits can leave gaps. Exit `0`
means a report was produced, including empty or partial results. Exit `1`
means no usable primary Actions history; `2` means invalid arguments or
input. Check coverage even on success. Share reports only with readers
allowed to see the repository, job names and linked records.

## Interpret the measurements

Each interval shows valid/eligible samples, median and nearest-rank p95
in seconds. A measured zero is valid. Missing endpoints are incomplete,
absent sources unavailable, and reversed or conflicting evidence ambiguous.
Follow the slowest-job links to compare timestamps for the same attempt.

| Measurement | From → to |
| --- | --- |
| Job creation delay | Run creation (explicit attempt creation for a retry) → job creation |
| Pickup | Job creation → actual job start, not workflow start |
| Execution | Actual start → finish, including measured waiting |
| Evidenced wait | Time inside the sweep's executed review-wait step, including polling; overlapping spans count once |

Runner-seconds sum measured execution, not wall time or engineering effort.
Two overlapping ten-second jobs consume 20 runner-seconds. Don't add wait
to execution. Queued, skipped, held and cancelled-before-start jobs supply
no runner time. A started cancellation counts as both started and cancelled.
A cancellation counts as before start only with an explicit zero runner ID
and no steps; missing runner metadata leaves it `cancelled unknown`.
A running job can have pickup evidence without a finish. A run's final
state can postdate the observation: a run whose retained jobs were queued
or running then counts as outstanding, and one whose job evidence is
partial or inconclusive counts as unknown, never as a later completion.
A run last updated by the observation whose complete job list is empty (for
example, cancelled while pending) keeps its final state; replay needs `jobs`
coverage for that, and a future-dated job leaves it unknown. A held review
trigger with no jobs is distinct from a later [sweep dispatch](setup.md#copilot-code-reviews-and-the-triage-sweep).

Read each handoff interval from its **trigger**, not from the previous
stage:

- **Review submission → dispatch / published outcome.** The example shows
  180 s and 480 s. Live publication requires a reply on the original review
  thread from the Actions bot whose final workflow footer identifies SDD
  review triage. Eligible reviews are Copilot's, and spec-conformance reviews
  that the Actions bot submitted with a final `sdd-spec-review` footer.
  Dispatch uses the referenced dispatched run's creation.
- **Eligible pause → continuation request / next session start.** The
  example shows 60 s and 300 s. The live collector checks the unedited
  relay, its author's write access and the named session job's finish.
  It considers all attempts completed by the relay; multiple matches or
  incomplete attempt evidence leave a gap. A retry is skipped only when it
  was provably created after the relay or its only jobs postdate the
  observation. A later run on the same branch does not prove the next
  session started.

Repeated delivery of the same record is not a duplicate action. Separate
threads can each need a reply. An extra distinct action for the same
obligation counts as a duplicate. A later triage reply in a thread after a
person's reply may answer a new request, so the live collector reports it
as an `ambiguous follow-up` gap, neither duplicate nor actionable. A later
triage run that replies only in other threads of the same review may be an
overflow batch, so it is an `ambiguous batch` gap rather than a duplicate
dispatch. A run that replies again in a thread an earlier run answered is a
duplicate.
Success alone proves neither an actionable
result nor a no-op. A miss requires an explicit final record of nonfulfillment;
otherwise unresolved work is outstanding or unknown. A miss together with a
published outcome, no-op or verified session start for the same obligation is
ambiguous, while the request's continuation or dispatch timing stays valid.

## Supply missing evidence

Use `--evidence FILE` alongside live reads **instead of** `--replay FILE`.
Both accept local JSON for the exact `repo` with optional `events`, `actions`
and `coverage` arrays. Only replay includes `observed_at`, `runs` and `jobs`.
See the [record contract](../specs/201-measure-actions-latency/contracts/report.md)
and the snapshot above. Supply only source-linked facts, not logs, tokens
or comment bodies. The CLI labels supplied observations; it doesn't fetch
the cited links to verify your claims.

- Count distinct push IDs, submitted reviews (not just eligible handoffs)
  and first task completions. For a task, use a feature-qualified ID such as
  `201:T001`, the time it changed from unchecked to checked and the commit
  URL. A checked box today doesn't establish when it changed.
- Live reads don't link the next session start, so *Pause → next session
  start* stays incomplete or unavailable without evidence. To measure it,
  supply a source-linked `start` action with `trigger_kind` `pause` and
  `trigger_id` set to the paused session's run ID.
- Supply `coverage` for each denominator (`push`, `review`, `task`) only
  when the sources cover the whole window. Replay also needs coverage for
  `runs` and `jobs` to support the corresponding rates. Live event discovery
  alone can't prove completeness. Zero or incomplete denominators and
  partial numerators suppress affected rates, not independent measurements.
  A capped events feed withholds push rates; review rates also require
  complete PR, review and relevant comment discovery and review coverage.
  For example, remove `coverage` from a local copy of the snapshot: the
  pushes remain visible but jobs per push becomes unavailable.

## Retain or revert an optimization

1. Pick the target metric and required handoffs before making the change.
   Compare equal-length windows with similar workloads. Match workflow,
   event, wait path, job and attempt; check coverage, sample sizes, outstanding
   work and spillover on both sides.
2. Retain the change only if comparable observations support the intended
   benefit without losing required outcomes. Investigate outliers, missing
   sources or changed workloads and repeat an inconclusive comparison.
   The report does not establish causation or guarantee savings.
3. For a confirmed regression, revert the optimization in a separate
   reviewed change. After it lands, repeat the comparison against the
   baseline and check both the target metric and the handoffs again.
