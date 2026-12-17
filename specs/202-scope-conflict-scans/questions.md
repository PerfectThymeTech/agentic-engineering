---
feature: 202-scope-conflict-scans
gate: analyze
round: 4
status: answered
---

# Answered questions: analyze round 4

[@marvinbuss chose A/A](https://github.com/PerfectThymeTech/agentic-engineering/pull/211#issuecomment-7803725313):
retain the provisional boundary and plan a reversible pre-merge trial.
Neither implementation nor activation was authorized.

## Q1: Proposed replacement boundary

**Question:** Should the proposed subset—lowercase simple refs and
single-segment lowercase `copilot/<slug>` refs, excluding exact and
case-fold-equal defaults—remain the candidate even though repeated `main`
pushes stay ineligible and case-sensitive branch-filter admission is
unproven? (FR-008, FR-009, SC-005)

Why it matters: The candidate may leave `main` without savings and may have
no eligible refs if GitHub's filter admits case variants; implementation
must not claim the goal is met without evidence.

**Recommended:** Option A: retain this conservative candidate, report the
`main` regression, and treat all candidate refs as ineligible until live
records prove exact admission.

| Option | Description |
| --- | --- |
| A | Keep this boundary as the candidate; preserve all-ref scanning and report `main` separately as ineligible. |
| B | Require a different GitHub-native boundary that can safely include exact-default `main` pushes; provide a concrete design. |
| C | Provide another bounded set with provably safe exact identity and role, including how its case-sensitive admission is established. |
| Short | Provide another resolution (five words or fewer). |

## Q2: Pre-merge live evidence path

**Question:** What safe pre-merge path can validate the candidate's actual
GitHub admission and started-job behavior for T014 without bypassing the
implementation, convergence, review, or human-merge gates? (FR-008, SC-005)

Why it matters: The PR branch cannot supply candidate scheduler records
unless GitHub executes the candidate workflow; T014 currently requires
maintainer-authorized activation but does not establish a gate-compatible
way to obtain those records.

**Recommended:** Option A: identify a reversible, maintainer-authorized
pre-merge validation method and its exact workload and rollback procedure.
If no such method exists, stop for a new design rather than treating
post-merge results as completed pre-merge evidence.

| Option | Description |
| --- | --- |
| A | Provide a safe pre-merge activation/validation path and the actual `main` and `copilot/*` workloads to compare. |
| B | Provide another GitHub-native method that proves the live scheduler behavior without activating the unapproved production route. |
| C | Confirm no gate-compatible live evidence path exists and propose a design or scope change for review; do not implement or merge this candidate. |
| Short | Provide another resolution (five words or fewer). |
