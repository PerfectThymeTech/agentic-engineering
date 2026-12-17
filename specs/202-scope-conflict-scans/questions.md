---
feature: 202-scope-conflict-scans
gate: analyze
round: 3
status: answered
---

# Resolved analysis question

The Option 1 redesign keeps SC-005 and FR-008 unchanged. GitHub documents
workflow-level pending replacement, but also documents that concurrency
group names are case-insensitive. A raw-ref group may therefore replace a
different case-sensitive branch's only pending signal; job-level `queue:
max` preserves those signals but does not coalesce them. The current plan
has no proven GitHub-native design that both reduces starts for repeated
`main` and `copilot/*` pushes and preserves exact-ref, full-reconciliation
and freshness coverage. No candidate totals are claimed.

## Q1: Resolve the queue-design constraint

**Question:** Which constraint may change if no GitHub-native design can
coalesce both workloads without losing case-distinct branch coverage?

Why it matters: Implementation approval cannot safely proceed with a
case-folded group that can discard a distinct ref, and a synthetic replay
cannot establish that it is safe.

**Recommended:** Provide another concrete design that retains all current
requirements, or identify which project constraint should be reopened. Do
not implement until the resulting plan passes fresh analysis.

| Option | Description |
| --- | --- |
| A | Allow a durable, case-sensitive event queue/coordinator; reopen the GitHub Actions-only and no-new-service/credential constraints for explicit approval. |
| B | Keep GitHub-native-only coordination but revise the affected requirements or constrain the eligible ref namespace; reopen spec/clarify and analyze before implementation. |
| C | Provide a different GitHub-native design that proves both start savings and exact notification/full/freshness coverage. |
| Short | Your own resolution (10 words or fewer). |

**Answer from @marvinbuss** (PR #211 comment 7802943391): B, with the
bounded-ref eligibility rule and safeguards recorded in `spec.md`.
