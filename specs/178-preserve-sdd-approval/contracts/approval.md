# Approval comparison contract

## Request and answer

After a clean analyze pass, publish one open approval question naming the
repository, PR, feature, pass and full design SHA **D**. The question commit
**R** changes only question/ledger state from D. Its approval choice names
the spec, plan, tasks, data model and contracts. No self-referential SHA.

1. Resolve the current request from the originating PR's history, not the
   synthetic merge commit. Verify D, R and the approval transition in order
   on that history. Require unchanged request identity up to the answer,
   consistent ledger references and no intervening withdrawal, superseding
   request or replay. Compare to D even if the recording commit changed text.
2. Obtain complete authenticated PR comment records. Accept an unedited,
   explicit, standalone `@copilot approve` or `@copilot Q1: A` only after
   one unedited `github-actions[bot]` approval notice uniquely linking the
   same PR, feature, pass, R and D. Publish these links visibly in the
   existing waiting notice; deduplicate by request, not by current head.
   Alternatively `@copilot approve <full R>` directly identifies the exact
   published question without relying on a notice. Never infer a link by
   nearest timestamp, mutable PR description or ledger login alone.
3. Require the actual human account, not a bot or quoted command. Verify
   write access under the repository's maintainer rule, match the recorded
   author and reply ID, and reject disputed, edited, stale or conflicting
   answers. Missing pages, mismatched repository, PR, head, history or
   identities require review. Recheck the live PR head before acting.
   Agents verify before recording approval; CI independently repeats the
   checks for each claimed approval. Never synthesize an answer.

For [PR #224's first approval](../plan.md#first-approval-on-pr-224), use
only the direct form. Publish R before asking the human to name it. Verify
the request and reply before recording the transition; on later checks
also verify the recorded references against the original evidence.

## Comparison

Use one evaluator for the agent working tree (including new files), checked
out PR head and actual queued tree. A queue uses the matching PR's own
changed-file list for ownership and head for approval history, not as a
filter on the design inventory. Read regular files without following links
or silently replacing invalid bytes. Compare path sets, modes and contents.
Missing required inputs, malformed records and unsupported objects block.

| Rule | Allowed difference |
| --- | --- |
| `identical` | Same bytes, or equivalent LF/CRLF text line endings without trimming spaces or blank lines. |
| `soft-wrap` | One ASCII interword space versus one ordinary soft newline inside the same plain paragraph. Preserve paragraph boundaries, token order and all other whitespace. |
| `apostrophe` | U+0027 versus U+2019 between letters within one prose word. |
| `quote-pair` | Both U+0022 delimiters versus U+201C and U+201D around the same unchanged prose span, non-nested and balanced. |
| `task-tick` | Only the completion marker on a real task line changes between unchecked and checked (`x` or `X`). |
| `convergence` | Only the append form below, with no changes to earlier work except other permitted differences. |

Classify both sides before normalizing. Recognize only standalone plain
paragraphs separated by blank lines in Markdown prose. Preserve structure,
including hard breaks, indentation, headings, lists, links, tables, HTML,
fences and inline literals. Treat commands, identifiers, measurements,
semantic examples, structured contracts and task instructions as exact,
not prose. Do not guess when a boundary or a quote is ambiguous. Compare
every remaining token, including numbers, units, negation and punctuation.
Never strip comments, sort tasks, rewrite files or stop after a safe hunk.

### Appended work

Append one or more sequential `## Phase N: Convergence` sections at EOF,
each with at least one task using the next free increasing ID after the
maximum. For example, if the unique approved task for `FR-003` in D has
the line `Check: Inspect the retention setting; expect 30 days.`, append:

```text
## Phase 4: Convergence

- [ ] T014 Test FR-003: Keep records for 30 days. Check: Inspect the retention setting; expect 30 days.
```

Allow only `Complete`, `Correct` or `Test`, a unique `FR-###` or `SC-###`
source in the approved spec, and its complete exact obligation text after
the colon. Use the same fixed extraction for generation and comparison:
strip the requirement label, join unambiguous wrapped prose with one space,
and reject duplicate, missing, partial, structured or otherwise ambiguous
sources.

Both generator and comparator must construct the same inline clause from
`tasks.md` **at D**. Find exactly one approved task explicitly linked to
that single source ID and exactly one attached `Check:` line containing
both the check and its expected outcome. Append one ASCII space and that
entire line from `Check:` onward, verbatim. Never infer a link from similar
wording, select among multiple matches or copy from a candidate or follow-up.
Missing, incomplete or ambiguous linkage requires human review. Compare the
whole generated line exactly except for the task tick. Reject omitted,
altered or extra text, including notes, directives and continuations.

Preserve sequential sections and earlier accepted additions across passes,
allowing task ticks;
check prior appended work against PR history to detect replacement, deletion
or reordering, never as a substitute approval baseline. Free-form work
requires review. Explicit scope changes always return to clarification.

## Result and entry points

`python3 tooling/ci/approval.py --feature-dir <dir> --pr <number>` checks
the agent candidate; `--apply` also applies the [reset map](../data-model.md)
through the ledger tool. Supply verified GitHub reads from the authenticated
session or runner, not from a tracked file. An unavailable read is not a
pass. Exit zero for retained approval only; nonzero stops implementation.
Pending approval remains the normal analyze gate's responsibility.
The PR and queue call the same evaluator read-only from `sdd_gates.py`.

Lead the agent output and gate summary with **retained / reopened / review
required / not approved**, D or why unavailable, and the next action. Below,
show every affected path and line range, change (e.g. `30 → 90`) and rule
or reason. Use escaped, bounded text and revision links for longer changes;
do not emit raw comments, secrets, workflow commands or active markup.
Report current validation separately, including on retention.

## Shared fixture oracle

For each row run identical inputs through agent reset, PR and squash queue.
Compare decision, D, reasons, locations, next action and reset set; verify
agent mutations and absence of CI writes separately.

| Cases (each variation independently) | Expected |
| --- | --- |
| Authenticated request, unchanged, repeated soft wraps, `don't` → `don’t`, `"keep records"` → `“keep records”`, combined safe edits | Retain original D and attribution; name each rule |
| Reflow plus `30` → `90`, dropped `not` then reflow, changed risk, intent, limit or acceptance criterion | Block from affected artifact, even across commits |
| Code, table, command, identifier, measurement, example, hard break, indentation, changed quoted span, unmatched or nested quotes | Never retain a changed protected or ambiguous span |
| Only nested contract or model changes, added/deleted/renamed contract, mixed spec and plan edits | Reopen tasks onward or earlier for spec/scope |
| Tick, exact append with the unique approved check and outcome, repeated pass, external evidence | Retain; unfinished tasks still block completion |
| Missing or multiple linked checks, absent outcome, candidate-only check | Review; do not generate or accept a follow-up |
| Changed check or expected outcome, missing clause, extra text after the clause | Block the altered task, even if the obligation is exact |
| Duplicate, moved, removed or edited task, changed continuation, evidence in task, fake reference, extra scope or altered earlier append | Block; scope expansion reopens clarification |
| Missing/edited/conflicting reply, stale request, incomplete history, wrong head, invalid object, duplicate keys, unavailable API | Review, no inferred approval |
| Pending, withdrawn, valid fresh reapproval, queue-only material change, unrelated failed check or unresolved review | No restoration; only fresh approval advances D; no bypass |
