# Approval comparison contract

## Delivery boundary

**Installation (#224).** The existing no-argument SDD gate remains mandatory.
Run it from the trusted default branch for PRs, review events, dispatches
and queue entries, including changes to the harness itself. Pin once per
run. Do not select the checkout, synthetic merge, queue or a user input as
the authority. Retain the existing PR ownership, approval drift, ledger,
task, draft, assessment, exemption, thread, triage, readiness, status and
notification rules. Check the dispatched revision and actual checkout
against the live PR head before proceeding; stop on mismatch. Preserve
PR-head history and PR-owned paths for queue evaluation of the queued tree.

The existing mandatory route must work with the pre-installation trusted
harness **and** with the installed default-branch harness. It must not
require, probe for, import as a prerequisite, invoke or silently fall back
from the staged verifier. A missing or broken **existing mandatory** check
still fails. Neither an absent staged module on the pre-installation base
nor its presence after installation changes which mandatory checks run.
Preserve credential isolation and ledger integrity. Ordinary mandatory
success is not a `retained` verdict from the new verifier.

**Staged path (#224).** Ship the complete reader, comparison, reset,
reporting and explicit `--approval-stdin` evaluator contracts below.
Exercise them with the same PR and queue fixtures under CI, never as a
substitute for any required job. Do not route live events, generated
commands or notifications to the new enforcement path. No test can grant
approval, write real ledger state, trigger a cloud author or alter permissions.
Missing, malformed or ambiguous evidence always blocks staged retention;
no fallback to legacy comparison, a candidate module or Git timestamps.

**Activation (not #224).** A separate review must verify the trusted main
revision contains the complete, compatible verifier and evaluator, validate
their interface and evidence handling, and explicitly approve the wiring.
Independently establish the identity of the workflow definition actually
executed, including trigger, revision selection, credentialed collection,
evaluator invocation and reporting of the required result for the tested
head. The authority must be outside the candidate's control. A matching
job name, pinned executable or assertion by the candidate workflow itself
is insufficient. Missing or ambiguous wiring provenance blocks activation.
This PR documents this precondition; it does not enable a workflow.
No automatic cutover or opt-in switch ships here. Once activated, missing
trusted components or evidence block the new path, never downgrade it.

## Request and answer

This is the verifier's runtime contract. The [existing trusted process](../plan.md#authority-to-build-2026-12-18)
authorizes development after fresh human approval, independently of this
contract's result. Never feed build authorization in as runtime proof.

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
   same PR, feature, pass, R and D, and only if the question permits a
   short answer. Publish these links visibly in the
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

### Publication and recording

Let **C** be the first commit after R whose first parent is pending for
this same request and whose own ledger records the verified answer and
approved state. Check the parent and child explicitly, including question
identity and pass. Later commits that repeat those fields, append history,
pause or change review counters do not move C. A second transition for the
same R, a missing parent or inconsistent references require review. A new
verified request starts a separate window. Use Git only for identity,
contents and ancestry, never as a clock. Resolve two distinct boundaries:

1. Publication is the verified GitHub ref update that exposed R on this
   PR. Recording is the verified update that exposed C on the same PR.
   Require authenticated, server-generated push records from the originating
   repository, not the merge queue. Match the live PR number, repository
   ID and head ref, the PR's lifetime, event type, unique event and push
   IDs, the exact before and after SHAs, and the associated transition
   in PR history. For these separate pushes the after SHA must equal R or
   C respectively and the before SHA its parent. Verify the intervening
   chain and reject replay, ref reuse, force pushes or conflicting records.
   Paginate within the service's accessible limits to collect positive
   event records. Exhausting the pages, reaching a verified end of results
   or waiting for delayed events does not prove complete coverage of the
   decision window. Never use a partial first page or a complete page scan
   as proof of coverage.
2. Use the repository events endpoint with bounded pagination under the
   existing job deadline. Verify that the source covers the relevant
   interval and establishes the transition time and ordering; complete
   coverage must be established by an independently verifiable guarantee
   from the authenticated source, not inferred from pagination or an
   elapsed interval. The documented event cap, retention window and
   delivery latency do not provide that guarantee. Never use page order,
   a generic timestamp or the absence of a competing event as proof. If
   event semantics, visibility, complete coverage or identity cannot be
   established, report `review required` with the missing boundary.
   The same applies to delayed, expired, truncated, ambiguous or tied
   evidence. A complete scan of the currently exposed event pages, elapsed
   time, and Git commit timestamps are not proof of complete coverage.
   No fallback to Git dates, timeline `committed` entries, unchecked
   timeline times, check creation, run start or local time. Until an
   authenticated source with a verifiable complete-coverage guarantee is
   established, the existing repository events endpoint alone cannot
   produce a retained decision. Return `review required` and require a
   fresh, revision-specific human decision under the trusted SDD process;
   that decision does not itself prove coverage or permit runtime retention.
3. Before recording, verify publication, the unedited reply strictly after
   publication, all intervening decisions and an unchanged live head.
   A pending request has no C: do not invent an upper bound or claim
   retention. Publish the recording separately, then verify both boundaries
   before reporting retention and on every subsequent runtime check. Require
   publication strictly before the answer and the answer strictly before
   recording. Recheck the head and comment inventory after all reads.
   If proof is missing, stop for review; obtain a new verifiable decision
   when the original cannot be established.
4. A writer's objection in that window blocks even if C is backdated.
   Ignore a later generic Q1 answer only with affirmative evidence it
   belongs to a distinct subsequent question (its verified publication,
   identity and answer linkage, for example a verified later question
   and an unedited reply explicitly naming its presentation). Time alone
   is not linkage. Explicit withdrawals, revocations, rejections and requests for changes remain
   effective after recording. Never discard a dispute as a settlement.

### Authority, settlements and instructions

Read identities and permissions once per distinct relevant human per
evaluation. Project each lookup into the snapshot, including an explicit
unknown for unavailable evidence. A 404, denial, timeout, malformed or
incomplete response must not abort the permission loop, discard other
records or grant/deny authority. Continue to the evaluator; match user ID,
login and account type. Only verified write, maintain or admin access
counts. Ignore bots, unrelated discussion and verified non-writers.
If an approval, competing decision or possible dispute depends on unknown
authority, require review. An empty map is not proof of any user's role.

Track competing notices by their own request. For each potential notice
verify its immutable bot identity, unedited body and PR association. Bind
its repository, PR number, feature, analysis pass, full R and full D to
one actual published question in the originating PR's history. Verify
the question and its parent D, not just a syntactic SHA or a matching
writer command. A proven unrelated notice cannot compete. A malformed,
stale or unprovable association that leaves linkage ambiguous cannot be
used to settle a request or accept a short answer. Report review required
and request `@copilot approve <full R>` for the current verified question.
An explicit reply bypasses only short-answer ambiguity, never a missing
boundary, invalid request, uncertain authority or dispute.

A settlement must itself
be authenticated, unedited (`created_at == updated_at`), after that
notice and strictly before the short answer being assessed. Ignore edited
commands as settlements even when their creation time precedes that answer.
A command naming a third request cannot settle B. Apply the same complete,
unconditional standalone grammar to settlements as to the current answer.
In the [conditional-command regression](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#discussion_r4976311972),
`@copilot approve <B> only if the scope is reduced` leaves B open. An
otherwise valid standalone `@copilot approve <B>` settles only B. A SHA
substring is never consent. Require a unique linkage
for a short settlement too; unresolved competition prevents short approval.
Do not weaken direct-reply, dispute or withdrawal checks.

For a pending approval show a repository and revision-pinned link to
`<feature>/questions.md` at the verified R, with the applicable instructions
and full R available to the reviewer. Never substitute D, a mutable branch,
the latest head or a generic short approval command. If R cannot be
verified, explain what is missing and offer no guessed command or link.
Preserve all other decision-list and status behavior.

### Ledger integrity

Before any candidate execution, resolve ownership and capture the exact
ledger from the immutable candidate commit with trusted code. For a queue,
use the PR's changed paths and PR history but the queued ledger and design.
Verify the checked-out file against that snapshot without following links.
Consume the private reader input once, outside the checkout. Evaluate the
original claim and design without credentials **before** any candidate
helper runs. Keep that result independent of later mutable files and
subprocess outputs. Do not let a candidate select the trusted verifier or
supply its own evidence. Unavailable trusted inputs require review.

Keep the original decision and snapshot outside candidate control. Compare
the checked-out ledger with the committed claim before the first invocation.
After each candidate invocation and before final reporting, compare the
ledger identity, type, mode and bytes to the original and confirm the
candidate revision. A rewrite, replacement, deletion, unreadable file or
disagreement with the reported approval state requires review. A helper
returning pending cannot downgrade an original approval claim or clear
an earlier failure. Preserve normal draft, exemption, assessment, review,
readiness and CI checks. Never publish a success from a disputed snapshot.

### Intervening design revisions

Walk the originating PR's complete first-parent sequence from R through
the live head in order, including the recording commit and the resulting
tree of each merge. Do not rely on path-limited log simplification. For
every revision compare the complete inventory to **D**: spec, plan, data
model, ordered tasks and all recursive contract paths, modes and contents,
including additions, deletions and both sides of renames. Compare the
working or queued candidate separately; queue history cannot fill a gap in
the PR sequence. A prior comparison is never a baseline.

Carry forward proven material changes and their earliest required reset,
even if a later revision restores D byte for byte. Report the first
offending revision and path for each affected artifact. Keep prior valid
appends subject to the existing preservation rule. Harmless reflows,
valid ticks and bookkeeping alone do not invalidate the decision. Fail
closed on unavailable history, unreadable objects or ambiguous comparisons;
retain any independently proven resets. Only a fresh verified decision
starts a new history. Do not resurrect an old one by replaying a ledger.

If an authoritative complete inventory proves removal of a required file
present at D, apply that artifact's normal reset: clarification for spec,
tasks for plan or data model, analysis for tasks unless scope expanded.
A missing baseline, failed read or incomplete inventory alone proves no
deletion and requires review.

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

Require affirmative evidence of ordinary complete prose on both sides.
Treat a bare imperative or command-like sentence of uncertain intent as
ambiguous (`review required`), including typography-only and wrap-only
changes. A terminal period, capitalization, or absence from a verb list
does not prove prose. Explicit commands remain exact. Use declarative
sentences for positive fixtures, including “We keep records for 30 days.”
This does not change the exact syntax of approved task instructions.

Before equality, tick recognition or append handling, independently scan
D and the entire candidate using the gate's task-line recognition (including
indentation, checked and unchecked lines and nested tasks). Require unique,
unambiguous IDs across phases and a one-to-one interpretation by the
comparator. Reject duplicates even on identical inputs, a tick-only edit
or removal of a baseline duplicate. Never collapse by ID before counting.
Ambiguity blocks retention; a separately established material change still
applies the earliest reset.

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

These are the staged verifier's interfaces, not the installation workflow.

`python3 tooling/ci/approval.py --feature-dir <dir> --pr <number>` checks
the agent candidate; `--apply` also applies the [reset map](../data-model.md)
through the ledger tool. Supply verified GitHub reads from the authenticated
session or runner, not from a tracked file. An unavailable read is not a
pass. Exit zero for retained approval only; nonzero stops implementation.
Pending approval remains the normal analyze gate's responsibility.
The isolated PR and queue fixtures call the same evaluator read-only from
`sdd_gates.py --approval-stdin`. Unknown modes fail, never select a weaker gate.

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
| Backdate either Git commit, place a writer objection between reply and C, supply only timeline dates, omit either boundary, tie events, replay a push or change ref | Git dates never affect the decision; objections block and insufficient proof requires review |
| Proven distinct later Q1, ambiguous later Q1, explicit later withdrawal, prior comment edited to settle B after the short answer | Ignore only proven unrelated answers; do not settle B by edit or retain a disputed approval |
| Permission 404, unavailable or mismatched author, valid unrelated commenter, verified non-writer | Finish collection; unknown relevant authority requires review, unrelated discussion cannot decide |
| Duplicate recognized ID on either or both sides, nested or cross-phase, unchanged or tick-only | No retention; unique real ticks still pass |
| `Copy user's file.` with curly apostrophe or reflow; declarative prose with the same typography | Review ambiguous imperative; retain only proven prose |
| Helper changes approved to pending, deletes or replaces ledger, or reports inconsistent metadata | Original decision precedes execution; integrity failure blocks PR and queue |
| Material edit followed by exact reversion in each artifact, including nested contract rename, or a change in C reverted by a merge | Report the offending revision and earliest reset; unchanged final bytes never restore approval |
| Only allowed edits then reversion, missing intermediate tree, fresh verified decision after reset | Retain only proven safe history; missing proof blocks; fresh R starts a separate window |
| First transition C followed by pause, review log and later question, or a second transition for the same R | Keep original C and dispute classification; ambiguous or replayed transition requires review |
| Fresh trusted build authorization with one or both runtime events absent | Building the verifier does not depend on its verdict; runtime still requires review, never a retention or merge exception |
| Installation with the pre-installation or complete trusted main, including a candidate that supplies its own verifier | Same mandatory path and outcomes in both states; no candidate trust, staged invocation or implicit activation |
| Mandatory drift, failed ledger, unresolved reviews, mismatched manual dispatch, missing required harness | Existing check blocks in either installation state; no rerouting or skipped validation |
| Modify one competing identity at a time (repository, PR, feature, pass, R, D), pair a real R with the wrong D, or supply an unknown request and a matching command | No fabricated settlement; ignore a proven unrelated record, require full R on ambiguity. A valid direct control still requires all other proof |
| Trusted executable with candidate-controlled or unverifiable invocation | No independent enforcement claim or activation; existing mandatory installation checks remain in force |
