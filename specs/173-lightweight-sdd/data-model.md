# Scope, obligations and evidence

Integrity: Bind each grant to its approved revision, scope facts and retained evidence. A queue member's proof cannot certify a different revision or the combined tree.

Transition: A reset ends authorization, not the evidence floor. Until a recordless grant is verified, carry every plausible obligation forward, including across later approvals.

## Records in existing documents

- **Scope**: one `sdd-scope` fenced JSON object in the new feature's
  `spec.md`. The specifying agent derives it from the issue, cited behavior
  and affected code; never ask the author to pick a track. Record `repair`
  (boolean), `expected` (observable result), `source` (null or kind,
  revision, anchored reference and basis for authority), and `impact`.
  A source identifies one approved requirement or one binding versioned
  contract/manual statement. Check its original text, revision and approval
  or binding status; a quotation alone is insufficient. Per Q11 A, only an
  approved `spec` source can select lightweight. A verified `manual` or
  `contract` source satisfies the requirement link but selects at least
  standard, because its self-asserted `authority` is not binding proof.
  Read the current spec through the safe regular-file boundary; reject a
  symlink or a resolved path outside the repository before trusting scope.
- **Impact**: for each of `internalOnly`, `intentChanged`, `interaction`,
  `interface`, `data`, `access`, `security`, `privacy`, `breaking`,
  `destructive`, `irreversible`, record yes/no/unknown and the supporting
  fact. A new interface counts, even if backward compatible. Unknown is
  not “no”. Contradictions such as internal-only plus a changed contract
  retain the stricter impact and require resolution.
- **Diagram decision** (Q12 A): for possible interaction impact, the
  clarified visual decision in `spec.md` carries exactly one
  `Diagram decision: required` or `Diagram decision: not required` line,
  written only from the human answer. Only `not required` omits `diagram`.
  Any other state (missing, duplicate, unknown or unreadable) keeps
  `diagram` and `diagram index` required. Plan evidence names them in
  `Diagram:` and `Diagram index:` lines.
- **Approved obligations**: the plan records the resulting track, reason
  and required evidence names. Preserve this minimum and the scope from
  the approval revision when comparing current work. A pre-existing
  approval without a track retains its full obligations. The approval ledger
  must be read through the same regular-file boundary. Incomplete or invalid
  metadata remains a conservative obligation floor; only a complete reset
  followed by a fresh valid approval can replace it. Don't rewrite closed
  work or synthesize a new approval.
- **Observations**: for repairs use `gates.py log` in the repair ledger.
  Each `reproduction` or `regression` entry identifies the requirement,
  stable test ID, checked revision, expected and actual result, and
  `fail` or `pass`. Require failure for the expected reason before the
  matching pass; unrelated failures, stale results and test changes that
  invalidate comparison do not qualify. Pin the whole reproducer file:
  changing it after the failure requires a stable isolated file or a fresh
  failing run. Keep logs short and free of secrets.

## Decision and transitions

1. The high-risk flags are access, security, privacy, breaking, destructive
   and irreversible. Any such impact requires high risk. Add together
   all applicable designs, even when another impact sets a higher track.
2. Only a proven single repair, internal only, all other impacts negative,
   can be lightweight. Otherwise use standard at minimum. Unknown impact
   keeps the strictest plausible track and all plausible evidence due;
   unresolved intent goes through clarification, never an automatic waiver.
3. Re-read the issue, linked authority, current artifacts and actual diff
   (including uncommitted changes) at resume, before work on added tasks
   and before declaring convergence. Record what changed in ledger history.
   Missing history or conflicting evidence stops advancement for verification.
   Repeating a check on unchanged facts does not reset gates.
4. A changed requirement or scope in the spec resets clarify and every
   later gate; changed plan resets tasks onward; removed/reworded tasks
   reset analyze onward. Clear `approved_by` and invalidate implementation
   and convergence if started. Recheck prior decisions for applicability,
   keeping independent ones. Ticking or adding a genuinely in-scope task
   alone does not reset approval. Do not proceed under stale approval.
   Compare the other nonblank lines in the approved task list too, using
   the same normalization and membership comparison as CI. Removing or
   replacing a list-wide constraint resets **tasks onward**; approval-only
   and analysis-only resets are insufficient. Preserve unchanged lines,
   indented checks and all historical decisions.
   Evaluate **every** transition between grants and from the last grant to
   the working design. Carry the earliest affected gate still outstanding:
   clarification before tasks before analysis. A weaker pending reset must
   not hide a later stronger one, and a weaker later change must not replace
   a stronger pending reset. Only a reset after the relevant change that
   clears that gate and all successors together, including `approved_by`,
   satisfies it. Require fresh approval before resuming implementation.
5. Compare the stricter of current and previously approved obligations
   **including individual evidence items**, not just a track rank. Retain
   that floor across resets and reapproval. Do not infer a downgrade from
   fewer changed files, deletion of the scope record or a smaller final diff.
   Incomplete `Evidence:` metadata is never treated as an empty obligation
   set. A complete reset and fresh valid approval are required before
   corrected metadata can be used; the earlier plausible obligations still
   survive unless their original history is verified.

## Approvals that predate scope records

At each reassessment, verify the original approval and inspect the spec and
plan at that revision in PR history (the PR head, not a queue squash).
Only use this procedure if the approved design had no scope record and
history confirms none was removed. Absence in today's checkout is not proof.

Derive the same scope facts from the approved design, issue and actual diff.
Log the approval revision, compared changes, facts and supporting reasons
with `gates.py log`. Recheck them against current work rather than trusting
an old entry. If scope is provably unchanged, retain approval without editing
the approved spec or plan. Apply the same evaluator with at least the full
standard evidence set, all prior obligations and any higher-risk requirements.
If scope changed or cannot be verified (including missing history, conflicting
facts or a removed record), stop and reopen the affected gates as in step 4.

Replay inactive grants too. An empty or unverifiable set of scope facts
is not evidence that a repair, interface or high-risk impact was absent.
Retain the union of plausible obligations and report the unresolved history;
do not allow reapproval to clear it. Only verified facts from the original
grant can resolve uncertainty. Keep its full minimum and all established
impacts even then.
