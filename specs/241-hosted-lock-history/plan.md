# Implementation Plan: Missing hosted triage lock events

**Branch**: `copilot/bug-reconcile-hosted-triage-lock-events` | **Date**: 2026-12-18 | **Spec**: [#241](spec.md)

**Tracking only.** This plan describes future verification, not permission
to implement, run hosted jobs, change policy, publish, merge or resume #185.

## Summary

Reproduce the omission offline, locate the first demonstrable difference
and prefer restoring the existing two reads. Do not prescribe a runtime
patch before establishing which input is wrong. If restoration is not
possible, stop with a documented limitation, not a third-source fallback.

## Technical Context

- Reuse the Python 3 standard-library `unittest` harness and its Node
  adapters for the JavaScript pre-check and embedded Python snapshot.
  They exercise the existing GitHub-hosted Linux readers without dispatch.
- Use sanitized fixture data and in-memory comparisons, no new storage,
  dependencies, permissions or infrastructure. No extra routine traversal.
  Limit incident checks to the approved observation and bounded reads.
- [Validation](quickstart.md) covers the CI test commands, ShellCheck,
  actionlint and gh-aw validation. No workflow regeneration in this PR.

## Constitution Check

Before and after design: I–III, [three human decisions](spec.md#clarifications)
and failing regression first, no implementation approval. IV–V, only #241
artifacts here; independent reviews, existing blockers and human authority
remain mandatory. VI–VII, least privilege, sanitized comparisons, no new
trusted source. No exceptions.

## Project Structure

### Documentation (this feature)

[Findings](research.md) · [Evidence model](data-model.md) ·
[Verification contract](contracts/incident-reference.md) · [Validation](quickstart.md)

### Before T001

Keep the [Q7 stop](questions.md#q7-verified-incident-reference--stop).
The [private comparison](contracts/incident-reference.md#offline-reference-acceptance)
is an external prerequisite, not a task to repeat here. It checks authenticated
original events and replies against the reconstruction and archived replay
separately for each observation. An independent agent reviews the sources
and reconstruction, then reports the automated 19-start and seven-boundary
checks without private traces, identities or raw data.

Require fresh design approval, explicit maintainer approval of that exact
passing report and matching sanitized input before creating fixtures.
Recheck version, digest, incident head and observations before use. Missing,
conflicting, ambiguous or changed evidence blocks work; changes require
renewed comparison, independent review and sign-off.

### Source Code (repository root)

1. After separate authorization, use `tooling/tests/test_gates.py` to
   compare a verified reference against both omitted and complete histories.
   Before replaying replies, validate the incident head and every expected
   start and boundary against the approved sanitized reference. Never fetch
   private sources from the harness. Stop if validation fails.
2. Exercise gates, sweep and publication in `tooling/ci/triage_sweep.py`
   and the pre-check and locked snapshot in `.github/workflows/sdd-review-triage.md`.
   Compare REST continuations and GraphQL cursors independently, including
   the reversed primary/confirmation order in triage. Preserve grouped
   preparation, safe-output validation, and lock cleanup.
3. Compare effective revisions, actual visible events and page exhaustion
   on an unchanged head. Isolate any correctable reader or configuration
   difference with a failing test. Bring a specific fix back for review
   in a dedicated change. A missing observation or unknown cause alone
   cannot establish that restoration is impossible.
4. Only with separate authorization, perform the [incident check](contracts/incident-reference.md#hosted-identity-proof)
   inside each actual hosted reader, without side effects. Request stable
   actor IDs alongside event IDs in the incident-only GraphQL selection
   and retain the corresponding REST identities in memory before reducing
   events to times. Leave routine queries and permissions unchanged.
   Only a maintainer can lift the hold.

## Alternatives

- Reject counts, wider windows and last-page success: none identifies a
  silently missing start. Reject retries and inference from current labels
  or run times: they cannot recover original events.
- Reject local replay as hosted proof and reconstruction as runtime input:
  neither establishes hosted visibility. Reject raw logging for privacy.
- Existing reports cannot prove actor identity. Check it at the reader,
  not downstream. Keep reference validation in T002 so the first passing
  replay already rejects incomplete inputs.
- Reject unions, majority votes and automatic corroboration: contradictions
  must block. An unbounded repository scan or elevated token violates the
  existing resource and permission limits.
