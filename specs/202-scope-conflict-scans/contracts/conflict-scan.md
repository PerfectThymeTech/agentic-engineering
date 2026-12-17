# Workflow and notifier contract

## Admission

| Event | Conflict scope | Freshness |
| --- | --- | --- |
| Manual, any selected ref | Full | Independent full check |
| Push to exact payload default | Full | Independent full check |
| Other branch push | Exact current head **or** base | No freshness reads or notices |
| Deleted branch or Dependabot actor | No job | No job |
| Queue ref or tag push | No workflow | No workflow |

- `sdd-conflicts-push.yml` handles only `[a-z0-9]+` via a local call to
  `./.github/workflows/sdd-conflicts.yml`. No extra runner or inherited secrets.
  The called workflow excludes that same pattern and `gh-readonly-queue/**`
  on direct pushes. Keep `workflow_dispatch` there. Both routes use at most
  contents read, PR and issue write; no repository settings change.
- Only eligible simple pushes with complete routing metadata share a replaceable
  outer group keyed by ref and default/branch role. Isolate skipped or uncertain
  events by run ID. Never replace across roles or refs. No outer replacement
  on direct runs. Never cancel an active run or job.
- Both paths enter `sdd-conflicts` with `queue: max` for the entire conflict
  job. Keep `sdd-harness-freshness` separate, also non-replacing so a case
  variant cannot evict a real default push. The existing job condition is
  only a coarse filter: before calling either helper compare the full push
  ref and payload default case-sensitively. `Main` may allocate a freshness
  runner on `main` but must not execute the freshness check. Missing push
  metadata fails visibly, never selects full by omission.

## Command

- Preserve `python3 tooling/ci/notify.py conflict` (full) and `conflict
  --number N` (one PR). Add mutually exclusive `--branch=REF` for an exact,
  nonempty short name. Pass event values through environment variables and
  quoted arguments, not script interpolation. No ref-derived shell code,
  workflow commands or raw diagnostics.
- For a branch, request open pulls separately by URL-encoded `head=owner:REF`
  and `base=REF`, 100 per page. No unfiltered fallback. Validate paginated
  lists including comments: `[[]]` from `--slurp` is empty; absent, malformed,
  partial or failed reads are not. Continue with known independent candidates.
- Retain initial push settling and bounded mergeability polling (six reads,
  five seconds apart). Bound transient discovery retries and changed-state
  restarts to two attempts each. Do not infer a conflict from a blocked
  check alone. Contradictory evidence stays incomplete.
- Follow the [state model](../data-model.md). Preserve the marker format,
  closing issue author fallback to PR author, unique human maintainers,
  missing-check explanation and actual-base guidance for Copilot and human
  branches. An empty recipient set is not successful notification.
- Exit zero only for complete scans. On incomplete work, finish independent
  matches, return nonzero and identify the failed stage and safe PR number
  where known. Direct maintainers to **Actions → SDD conflicts → Run workflow**
  on the default branch. Never blindly retry a post.
