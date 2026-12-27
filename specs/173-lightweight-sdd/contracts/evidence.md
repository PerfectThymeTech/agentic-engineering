# Evidence contract

Use the [scope record](../data-model.md) in the feature directory. No
track argument or override. `gates.py status --format json` for SDD adds
`evidence` with `track` (`lightweight`, `standard`, `high-risk`), `reason`,
`required`, `omitted`, `missing` and `links`. Required and omitted are
disjoint lists of evidence names; missing is the subset of required items
due now but absent or invalid. Links identify existing supporting artifacts.
No change to assessment output.

Compatibility: Keep ordinary PR and local status inputs and existing fields. Queue validation additionally requires verified attribution; never infer a single member from a branch name or silently fall back to local mode.

| Due by | Evidence checked |
| --- | --- |
| Specify / clarify | Spec, scope, expected outcome and ledger. A lightweight repair links the exact prior behavior. Ask only material questions, keeping the existing checklist and decision record rules. Visible work needs the human visual decision before clarification passes, including its `Diagram decision:` (`required` or `not required`). A manual or contract source is a valid link but selects at least standard. |
| Plan done | Every track: plan, rationale, checks and approved-scope inputs. Lightweight omits research, contracts, data model, quickstart and diagrams. For other work keep normal research, model and quickstart, contracts for interfaces and applicable visuals, never a blanket diagram. |
| Plan done, cumulative | Interaction: flow, layout, reading order and accessible use in design, plus `diagram` and `diagram index` unless the human decision is `not required`; a missing or unknown decision keeps both due. Interface: populated contract and compatibility. Data: integrity and transition in model. Changed intent: new acceptance scenarios. High risk: impact, rollout, success/failure checks and rollback or recovery in plan. Respect project-required index companions. |
| Tasks done / analysis | Tasks and their supported checks; for repairs, first failing test task linked to the fix. Preserve #156 grouping. Verify required design substance before approval. |
| First repair task checked | Matching failed reproduction in the ledger. The expected failing test is not permission to ignore other failing checks. |
| Implementation ready (`--through implementation`, `implement=done`) | All applicable implementation evidence, including current scope and, for repairs, the retained failed reproduction and matching passing regression. Do not require a result from a convergence pass that has not yet run. |
| Final convergence / merge (`--through completion`, `converge=converged`, `--require merge`) | All implementation checks plus fresh snapshot-bound final proof for every track. Neither implementation readiness nor a focused pass certifies completion. |

Generation consults the result **before** writing, validates the prospective
stage before marking it done, and never creates placeholders for omissions.
`check --require any` enforces evidence for claimed stages, not future stages;
`--require merge` checks all due evidence in addition to existing requirements.
Missing evidence must not prevent recording pending state or viewing status.
By `clarify=passed`, a missing required scope fails `check --require any`.
Only a [verified approval predating scope records](../data-model.md#approvals-that-predate-scope-records)
can supply those facts through a current ledger reassessment instead of
the spec. Check the approval revision and compared changes before using
the entry. Report missing or stale evidence until rechecked. This changes
the source of facts, not the checks: retain the full minimum, never select
lightweight, and reopen affected gates for changed or unverifiable scope.
A deleted record cannot be replaced by a ledger entry.

Check structure and substantive content, not just filenames. Reject duplicate
or malformed scope, empty structural labels, header-only tables,
placeholder-only sections, clarification placeholders before formatting is
stripped, unsafe paths, symlink escapes and unsupported link schemes. Validate
every required document, including each contract independently; a mixed valid
and invalid set fails. Read the current specification and approval ledger
through the safe regular-file boundary and reject paths outside the
repository. Treat prose and links as data; never fetch or
execute them in deterministic validation. Agents and reviewers independently
verify authority, actual impact and test meaning against sources. Unknown
or disputed evidence cannot clear a check.

## Completion proof

Check implementation readiness **before** recording `implement=done`.
That transition allows the first convergence pass to start. With
`converge=pending` or `in-progress`, `check --require any` enforces the
claimed stages without demanding future proof. A narrower prospective
check must never reduce the checks due for an already claimed stage.

On an eligible full pass, recheck the final inputs, record the final
reassessment, then run `check --through completion` **before** recording
`converge=converged`. A failed check leaves convergence open. Recheck
the proof on a converged ledger and at merge even if no pass was requested.
Keep the `current scope` evidence item: at implementation it verifies scope
and approval history; at completion it also requires this final proof.

For every track, require a final reassessment entry in the existing ledger
recorded for final convergence after the implementation changes being checked.
Bind it to the checked code snapshot, not an initial scope record or an old
approval. Local and CI completion checks must reject missing, stale or
unverifiable proof and accept refreshed proof only after reassessment.
The snapshot excludes the feature's own evidence directory to avoid a
self-referential ledger commit; validate the actual feature documents and
cited authority independently. Unstaged or untracked code cannot be omitted.
In a queue, verify each member's proof against its own snapshot and validate
the combined tree independently as below. Unrelated entries do not require a
new ledger proof for the synthetic combined snapshot.

For repairs, whole-file pinning is part of that proof. A changed reproducer
module invalidates the earlier failure unless the test was already isolated
in a stable file or a fresh failure reproduces the original behavior.

Approval replay must not abort recovery on an earlier malformed or incomplete
`Evidence:` record. Preserve its conservative obligation floor while continuing
replay. Only a later complete reset and fresh valid approval may establish
corrected metadata; no missing proof is interpreted as a downgrade.

## Queue evidence

Use the merge event's base and combined revision plus independently verified
membership identifying each PR and exact head. Confirm the checked tree,
member set, head-to-PR mapping and base agree; missing, stale, conflicting
or ambiguous attribution blocks the queue check. Do not trust claims in
feature text or replace a member head with the squash commit.

For each member, verify its approval history, regression and reassessment
against that PR's actual head. Compare changes from the verified base to
identify overlap with other entries, including both sides of renames and
deletions. An unrelated code change preserves valid member proof. Overlap
requires fresh evidence for the affected result; do not reuse member proof
alone. Independently validate the combined tree, including the actual
feature documents and cited authority. Require both member and combined
checks; neither can substitute for the other.

## Status and review

In existing local and PR summaries keep **Next** visible and use a single
text row such as **Evidence**: `standard — shared result format; missing:
contract` or `lightweight — restores count-once; none due`. Put supporting
links in gate details, using the checked revision and repository-relative
artifact paths. Escape markup, pipes, mentions and newlines. Never label
omissions missing or link absent files. Preserve author text and decision IDs.
Reviewers compare the stated omissions and due items with the actual diff,
not just the summary. A missing applicable design is a finding.
