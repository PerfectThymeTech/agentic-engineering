# Verify the SDLC report after implementation

Run from a trusted checkout with Python 3.10+ and the GitHub CLI already
authenticated for the intended repository. No setup writes are required.

## Offline acceptance

```sh
python3 -m unittest tooling.tests.test_sdlc_duration -v
git diff --check
```

The tests use synthetic source responses. Verify the [contract](contracts/report.md)
against the [scenarios](spec.md#user-scenarios--testing-mandatory):

1. Opening 09:00 → merge 12:00 is 3 hours. Find 12 minutes to specification,
   two waits of 4 and 7 minutes, separate approval, 50 minutes implementation,
   two review/triage cycles and 25 minutes from sustained readiness to merge.
2. Find an 8-minute queue, 2-minute execution, distinct retry, concurrent
   job and 7-minute session. Overlap indicators change, delivery does not.
3. Remove the last reply, deny session access, supply conflicting event IDs
   and leave a job unfinished. Verify the different gap reasons, preserved
   known endpoints and observed zero only for equal instants.
4. Inspect captured calls and both output streams: only reads, no private
   sample text or diagnostics from GitHub, and unchanged local artifacts.

## Read-only spot check

With access to this repository, compare the working tree before and after:

```sh
git status --short
python3 -m tooling.repo.sdlc_duration --repo PerfectThymeTech/agentic-engineering --issue 192 --pr 195
git status --short
```

Follow the references to check the first [clarification](research.md#stage-evidence).
If an earlier publication is evidenced, verify that start rather than the
later notification. While unmerged, expect an incomplete delivery interval.
Missing historical, Actions or agent access should explain the affected rows,
not change other measurements or prompt for more privileges.
