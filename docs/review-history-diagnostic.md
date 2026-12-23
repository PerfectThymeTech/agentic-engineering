# Review history diagnostic

The review history diagnostic is a read-only workflow that a maintainer
starts by hand,
[`.github/workflows/review-history-diagnostic.yml`](../.github/workflows/review-history-diagnostic.yml).
It checks whether the hosted review-history readers agree today with
independently reviewed aggregate digests of one incident.

The design is in
[`specs/254-review-history-diagnostic/`](../specs/254-review-history-diagnostic/spec.md).
This page covers only what a reviewer and an operator need: the
preconditions, the procedure, the stop conditions, the evidence and what
a result does not claim.

## What it covers

The diagnostic covers two levels, which follow the contract merged in
[#241](../specs/241-hosted-lock-history/spec.md):

- **Level 1: read-only diagnostics.** It covers the `gates`, `sweep` and
  `precheck` stages. Each stage runs its own pinned default-branch reader
  behind a read-only transport. It reports one fixed outcome for that
  stage after proving the stage's scope, revision, reader, identity and
  effective access.
- **Level 2: controlled integration verification.** It covers the
  `snapshot` and `publication` stages, which belong to #258. The
  diagnostic always reports them as `unverified`. It never simulates a
  lock or reports another reader as proof for them.

## Before any hosted run

Every item below is required, and a missing item is a blocker. The
diagnostic was never run on GitHub while it was being developed.

| Precondition | Checked by |
| --- | --- |
| This feature has been merged after its human gates, and its spec is reconciled with #241's contract. | Operator |
| An independent reviewer, not the implementing agent, has reviewed the isolation design. That review covers this page, the workflow file and the offline tests (quickstart §1), and it is recorded. | Operator |
| The reference version was accepted under #241's offline reference acceptance. Its digest file is on the default branch, added by its own reviewed pull request. That review, not the run, verifies the digest set's incident. | Operator. The run checks the file's repository, PR, version and format (`reference rejected`). |
| A separate written approval exists for this one run, in the [approval format](../specs/254-review-history-diagnostic/contracts/dispatch-and-approval.md#approval-comment). It names the repository, PR, live head, reference, workflow and next run number, and it has never been edited. | The run, before any history read: authorization checks 1–7 |
| The person who dispatches the run and the approval's author are both maintainers, and neither is listed in `BLOCKED_USERS`. | The run: authorization checks 2–3 |
| The run uses default-branch code, read scopes only and no secret. | The workflow (`if:` on the default branch, `permissions`) and `WorkflowInspectionTest` |

The isolation review must treat the pre-check's execution context as
detection, not containment. The review-triage pre-check script runs in a
restricted `node:vm` context on Node 24. That context detects unexpected
use by the reviewed, digest-pinned script: a global, method or
environment read, or a code-generation attempt, that the design doesn't
list. Node documents `node:vm` as not a security mechanism. The context
isn't a security boundary for untrusted code, and it doesn't contain an
exploit of a V8 or Node defect, stack-trace hooks that reach host frames,
or memory and CPU exhaustion (only the run deadline bounds the last). The
token and state-changing requests stay out of reach because of three
other controls: the Node child gets an empty environment and no token,
every client call goes through the Python parent's read-only transport,
and the digest pin admits only the reviewed bytes
([research.md R3](../specs/254-review-history-diagnostic/research.md),
quickstart §2 item 2).

The approval rules and the reasons a run is refused are in
[contracts/dispatch-and-approval.md](../specs/254-review-history-diagnostic/contracts/dispatch-and-approval.md).

## Operator procedure

Follow [quickstart.md §2–3](../specs/254-review-history-diagnostic/quickstart.md#2-before-any-hosted-run-all-required-any-missing-one-is-a-blocker).
In short:

1. Check that the PR's head still equals the approval's `head` and that
   the workflow's next run number equals `run-number`. If either has
   changed, stop and get a new approval.
2. Dispatch *Review history diagnostic* once, on the default branch, with
   `pr`, `approval` and `reference`. Never rerun it: attempt 2 is refused.
3. To stop the diagnostic, cancel the run. A cancelled or refused run uses
   up its approval.
4. Approve and dispatch one diagnostic at a time. Never approve or
   dispatch one while another diagnostic run is queued or running. The
   rate-limit reserve is checked per run, with no global enforcement, so
   this is a precaution, not a guarantee.
5. If the run is refused because the workflow's run list didn't yet show
   it (`approval reused`), that approval is used up. Wait until the run
   appears in the run list, then request a new approval.
6. Read the five `stage=` lines and the `run=` line in the log. Keep any
   record of them private, and don't post log lines as proof of
   identities.

## Stop conditions

The run stops, or a stage reports something other than `agree`, in each
of these cases:

- **The run is refused before any history read.** This happens for any
  failed authorization check, a rejected reference or digest file, an
  unreadable rate limit, or headroom already below the reserve. Before
  any API call, the runner's own `GITHUB_SERVER_URL`, `GITHUB_API_URL`
  and `GITHUB_GRAPHQL_URL` must form one `https://<host>`,
  `https://api.<host>`, `https://api.<host>/graphql` set, where
  `<host>` is `github.com` or one `<subdomain>.ghe.com`. Every request
  goes to that API host. A missing or inconsistent value, any other
  host (even one whose names match), or a platform whose GraphQL
  endpoint lies elsewhere, such as GitHub Enterprise Server, refuses the
  run with `bad input`.
- **A stage or the run stops on a cap.** The caps are 20 pages per view,
  60 requests per stage, 200 per run, 3 minutes per stage and 10 minutes
  per run, with 2 minutes kept for a clean exit. The run never sends a
  request that would take REST or GraphQL rate-limit headroom below half
  of the hourly limit, which keeps that reserve for normal automation.
- **A stage stops on a refused request.** Each request is checked
  before it's sent. A GraphQL read must be one of the readers' own
  queries, with exactly the same fields, arguments and fragments. It
  must name this repository and pull request through the readers'
  `$owner`, `$name` and `$pr` variables,
  and a node lookup or actor query may use only IDs that the same stage
  has already read. Anything else stops the stage with
  `refused request`, and nothing is sent.
- **The run stops on uncertainty.** This covers uncertain visibility,
  missing inputs and its own errors.
- **A stage can't prove equivalence.** It reports
  `equivalence not established` with a fixed reason, never `agree`.

The outcomes, the reasons and how they show in the log are listed in
[contracts/outcome-log.md](../specs/254-review-history-diagnostic/contracts/outcome-log.md).
The run succeeds when every stage reported an outcome, including a
disagreement. It fails only when the run was refused or stopped.

## Evidence and disclosed effects

- **Output.** The log prints only fixed, sanitized lines. It never
  contains raw history, private references, IDs, logins, digests or
  credentials.
- **Read-only.** The transport refuses every request that could change
  state. Negative tests prove this, and `WorkflowInspectionTest` inspects
  the workflow file.
- **No side outputs.** The run creates no artifacts, caches, step outputs,
  workflow dispatches, locks or PR changes.
- **Run metadata.** Some effects can't be avoided, and GitHub records
  them as ordinary metadata:
  - the workflow run and its name, which includes the PR number and the
    approval comment ID;
  - the run's log;
  - the actor;
  - the run's times and run number;
  - its rate-limit use.

  Nothing else is claimed absent beyond what those tests and the
  inspection show.
- **Required checks unchanged.** Existing mandatory checks are unchanged,
  and no other workflow triggers the diagnostic or reads its results.

## What a result does not claim

- `agree` means the readers agree at the time of observation. It is not a
  reconstruction of the incident.
- An `agree` is one stage's read-only diagnostic evidence under #241.
  Three diagnostic matches are not five verified readers, and a match is
  evidence, not permission to resume.
- A passing diagnostic does not unblock #185, #237 or #224.
- A result grants no repair, review, readiness, publication, activation
  or merge authority.
