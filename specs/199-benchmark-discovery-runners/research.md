# Design decisions for #199

These are design inputs, not measurements. No runner is known to be faster.

## Replay discovery, not the whole sweep

- **Decision:** In a scoped, clean environment run `triage_sweep.main()` with
  `--resolve`, a fixed repository and full synthetic `HEAD_SHA`. Substitute
  fixed pages only at `gh_pages`, capture the real `prs=` output and disallow
  subprocesses in replay. Leave `PR`, `HANDOFF` and `GITHUB_OUTPUT` unset.
- **Rationale:** [Selection and filtering](../../tooling/ci/triage_sweep.py#L539-L560)
  and [sorting and deduplication](../../tooling/ci/triage_sweep.py#L1062-L1068)
  stay under test. `tooling/tests/test_continuation_wait.py` already isolates
  the entry point. The live permission check is distinct and timed.
- **Rejected:** Supplying a PR number bypasses filtering. Querying changing
  PR lists for matching destroys parity. A full sweep can dispatch work.

## Two independent jobs, no infrastructure

- **Decision:** Follow [the resolver's checkout, permissions and timeout](../../.github/workflows/sdd-triage-sweep.yml#L184-L224)
  but pin checkout to the dispatch SHA, with identical steps for both labels.
  Keep authorization at job level before allocation. Use a dedicated manual
  workflow outside [the sweep's completion filters](../../.github/workflows/sdd-triage-sweep.yml#L71-L85).
- **Rationale:** [GitHub-hosted runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners#single-cpu-runners)
  describes slim as a single-CPU container with a 15-minute limit. The
  five-minute job needs no privileged facilities. Verify available tools
  and versions on each run rather than assuming the images match.
- **Rejected:** Installing missing tools hides incompatibility. Scheduled
  sampling, a setup job or a third reporting job violates the agreed cap.
  Serial jobs confound pickup with waiting for another job.

## Read back evidence locally

- **Decision:** Use the maintainer's existing read access to the
  [workflow run](https://docs.github.com/en/rest/actions/workflow-runs)
  and [attempt-specific jobs and job logs](https://docs.github.com/en/rest/actions/workflow-jobs).
  Read only allowlisted probe fields from logs, not raw logs or temporary
  download URLs. Use the numeric job ID, not the workflow job key.
- **Rationale:** Neither measured job can observe its own final completion
  timestamp. Job creation to start approximates pickup for independent jobs;
  it can include scheduling overhead and is not pure provisioning time.
  An output marker and local JSON avoid artifact uploads and extra grants.
- **Rejected:** Run-level elapsed time mixes scheduling, dependencies and
  execution. Latest-only job lookup can mix attempts. A separate reporting
  service adds an unnecessary dependency.

## Compare like with like

- **Decision:** Predeclare UTC windows, retain both successes and failures,
  and compare paired timings within each window using the median and
  nearest-rank p95. Apply [the maintainer's thresholds](spec.md#clarifications)
  without rounding. Treat runner scarcity and incomplete evidence as limits.
- **Rationale:** A single slower tail, reliability loss or weak window matters
  even if the pooled median improves. Twenty pairs is an evidence floor,
  not a confidence guarantee.
- **Rejected:** Pooling periods hides time-of-day effects. Treating missing
  jobs as instant successes or dropping failed attempts biases the decision.
