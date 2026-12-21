# Triage and notification contract

## Admission and proof

- Read complete trusted history on a stable PR head, including relevant
  lock starts. Preserve the Actions bot and **last** gh-aw footer check
  for agent replies. For workflow bookkeeping require the exact versioned
  record, bot identity and matching run, target and history; do not parse
  embedded markers in reviewer prose. Reject duplicate keys, mismatched
  scopes, out-of-range counts, missing pages and unverifiable ordering.
- The locked snapshot carries reporting-only `completed_rounds`, remaining
  PR allowance, overflow and for each thread: root ID, finding reference,
  assessment reference if admitted, prior corrections and proof, permitted
  action, stop reason, and any independently authorized instruction.
  An ambiguous match carries no permission to repair. No round-limit flag.
- At most one distinct automatic correction per admitted finding per
  evaluation. A fresh correction after failure needs another admission.
  Require a structured, visible outcome in the existing thread audit:
  finding and assessment references, correction reference or none, target
  revision, result and evidence link. Keep existing decision and handoff
  lines intact. An escalation includes attempts, evidence or the exact
  missing proof and **one** specific maintainer action.
- A pre-push failure needs an **existing independent CI job**. Treat a
  supplied job link only as a locator. The sweep verifies the repository,
  PR and trusted CI workflow on the run, then matches the failed job in
  `actions/runs/{run_id}/attempts/{attempt}/jobs`.
  Check the actual checkout in the job log, not just `head_sha`. Match the
  tested base and complete change to the correction recorded for this
  evaluation, and the relevant failed test and assertion to the finding.
  Bind the result to the original evaluation in verified bot history for
  readers without Actions access. Keep only the job permalink and verified
  references, never raw logs.
- The initial head's checks cannot prove a later edit. A local-only change
  with no independent record, a different patch or attempt, an unrelated
  failure or unavailable evidence means **unknown**: name the gap, keep
  the evaluation spent and stop repair without adding a failure. Treat a
  proposed failure as unverified until reconciled; the publication guard
  must not infer proof from agent text. Do not dispatch checks, execute
  submitted code or expand permissions to obtain proof.
- Reject unaccounted writes, cross-thread consent, missing outcomes,
  contradictory replies or changes outside the admitted work. Recheck
  current head, writers, decisions and evidence before publication. On
  interruption compare landed patch, replies and resolutions independently;
  never repeat a confirmed push or reply. Leave ambiguous effects visibly
  pending with a recovery action, including existing manual resolution
  guidance. A later event cannot overwrite a newer decision.

## Reminder and index

The full body of a fresh, unedited reply in a review thread, after trimming
outer whitespace, must be exactly `sdd:remind`. Only a currently authorized,
unblocked human writer can request it, after the corresponding request was
announced and while that same decision still awaits a person. Reject quotes,
extra lines, ID lists, top-level comments, stale requests and unknown
authority. This is **not** a `triage:` command. It neither supersedes a
decision nor consumes a grouping code. Exclude reminder-only activity from
selection inputs without ignoring actual competing replies.

Keep one **Review decisions** comment. Above the current rows, show the
short delta since the last confirmed notice. Each row retains its stable
thread link, reason, evidence, disposition, next actor and grouped or inline
guidance. Never expose a grouped action on an incomplete or oversized view;
retain the inline fallback. Never echo untrusted mentions or commands.

## Notice publication

1. Derive a decision version from the thread, pending episode, substantive
   reason, relevant proof, next actor and requested action. A real change
   and later reversal are distinct transitions. Ignore presentation, round,
   head-only churn, label churn and selection codes. Match older notices to
   contemporaneous verified escalations where possible.
2. Compare with trusted waiting-notice markers across label cycles. Include
   only new or materially changed requests and at most one explicit reminder
   per unchanged version. Never resend a settled request or let a stale
   reminder carry forward. Keep non-review waiting reasons independent.
3. In the existing per-PR gate writer, reread live decisions, prior markers,
   reminder authority and head immediately before posting. Defer during
   active triage, changed input or incomplete history. Recompute rather
   than publish stale text. The existing sweep can request a fresh gate
   run for still-due work; a pending notice alone never starts triage.
4. Before posting, the gate writer records a compact, non-mentioning
   **send intent** in bot PR history for the bounded batch. Key each item
   by PR, thread, decision version and action (initial notice or reminder),
   not the run. Bind the intent to the sending run and attempt. Only that
   attempt may send, once, after reading back its unique intent and
   rechecking step 3. A missing or conflicting read-back forbids sending.
5. Include the intent ID and exact item keys in the same bot notice as
   the delta. Only a matching verified receipt advances the notice
   baseline or consumes the reminder. On cancellation, timeout or replay,
   reconcile before selecting work. An unmatched intent reserves those
   keys: show the delivery uncertainty and link the intent for a maintainer
   to check. Never resend on absence alone. A late receipt settles the
   reservation without another mention. Keep unrelated keys eligible and
   never treat an intent as a decision, gate result or new waiting reason.
