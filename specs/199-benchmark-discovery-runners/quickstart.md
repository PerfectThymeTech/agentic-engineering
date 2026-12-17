# Validating the proposed benchmark

These commands apply **after implementation**. Run from the repository root.
The offline checks are sufficient for this PR. Do not dispatch a benchmark
as part of development, tests, CI or approval.

## Offline

Use Python 3 with the standard library. With no credentials or network:

```bash
python3 tooling/ci/discovery_benchmark.py replay
python3 -m unittest discover -s tooling/tests -p 'test_discovery_benchmark.py' -v
python3 tooling/ci/check_action_pins.py
```

Repeat replay: expect identical digest and `[]`, `[7]`, `[7, 9]`. Tests
must use synthetic job metadata and logs, not a live API. Verify that
30 seconds of dependency wait, start at 37 and finish at 41 yields 7 seconds
pickup and 4 seconds execution. For two windows of 20 valid pairs, test
18 vs 20 seconds with equal p95 and reliability, then change one window to
19 vs 20, 28 vs 30, 19 pairs, worse p95, higher failure rate or a mismatch.
Only the first example should meet the switch criteria. Check the two rows
per window, links and limitations against the [contract](contracts/benchmark.md).

For the workflow run the Harness checks' pinned actionlint on the new file
in a prepared environment (Go may need the cached module or network):

```bash
go run github.com/rhysd/actionlint/cmd/actionlint@914e7df21a07ef503a81201c76d2b11c789d3fca -color .github/workflows/discovery-benchmark.yml
```

Expect no pin or lint errors. Inspect the trigger, two labels, five-minute
limit, read-only permissions and lack of downstream jobs. No build is needed.

## Optional live sampling — separate maintainer authorization required

1. After merge, agree on a bounded sampling budget, fixed default-branch SHA
   and non-overlapping UTC windows **before** sampling. An administrator sets
   the non-secret `SDD_BENCHMARK_ACTOR_ID` repository variable to the authorized
   maintainer's numeric GitHub account ID. Do not change production settings.
2. For each authorized pair separately, the named maintainer selects
   **Actions → Discovery runner benchmark → Run workflow**, selects the
   default branch, checks `confirm` and dispatches once. Record the run ID.
   Expect two independent jobs and one PR permission read per job. Do not
   rerun, poll automatically or mix SHAs. Stop if the SHA changes or the
   budget is reached. An unavailable runner is a result, not a retry request.
3. With existing gh read access, collect each attempt before logs expire.
   Use a fresh local directory outside the checkout, one file per attempt.
   Example (set `REPO`, `RUN_ID` and `SAMPLES` first):

   ```bash
   python3 tooling/ci/discovery_benchmark.py collect --repo "$REPO" --run "$RUN_ID" --attempt 1 > "$SAMPLES/$RUN_ID-1.json"
   python3 tooling/ci/discovery_benchmark.py report --window 2026-12-17T08:00:00Z/2026-12-17T10:00:00Z --window 2026-12-18T08:00:00Z/2026-12-18T10:00:00Z "$SAMPLES"/*.json
   ```

   Replace example intervals with the declared windows. Reconcile every
   dispatch with the input files and linked jobs before relying on results.
   One pair must report insufficient evidence and retain `ubuntu-latest`.
4. Stop dispatching and remove the authorization variable. No production
   rollback is needed. If a later, separately reviewed migration regresses,
   revert only the discovery runner to `ubuntu-latest` in a reviewed change
   and verify discovery parity and normal checks.
