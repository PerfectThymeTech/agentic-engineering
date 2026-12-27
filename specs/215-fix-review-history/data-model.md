# Decision model

All records are local to a single observation; there is no migration.

- **Observation**: repository, PR, live head, selected harness revision,
  read interval, source, page coverage (`Observation.coverage`: complete,
  incomplete or not required), event counts and lock times. Keep
  all timeline events distinct from label additions. A missing measurement
  is unknown, not zero.
- **Thread**: stable ID, resolution state, complete ordered comments
  (`Thread.comments`) and eligible authors. Trust only replies from the Actions bot whose final
  workflow marker identifies review triage. Retain comment order on ties,
  grouped completions and verified handoff links.
- **Boundary**: for a trusted reply at time R, the latest round start L (`Boundary.L`)
  at or before R. For escalation accounting use the latest escalation's
  own boundary, which may differ from the last reply's. An eligible
  decision after L may still need action even if it preceded R.

## Evaluation

1. Validate pages, order, identity and authority. Distinguish blocked
   or known non-writers from an unavailable deciding permission.
2. Determine sensitivity **before** discarding decisions using the visible
   locks. For resolved threads consider whether including versus excluding
   eligible instructions at or before a relevant reply could change pending
   work or an outstanding escalation under the existing rules. Preserve the
   newest eligible decision, answered questions, resolved rejections and
   exact receipts. No trusted reply, an unambiguously later instruction,
   or no eligible candidate needs no independent lock check for that rule.
3. For sensitive boundaries require both complete views to identify the
   same applicable start. No usable start, a conflict or a broken read is
   **incomplete**, not permission to use reply time. Ignore later unrelated
   events. Never apply this extra condition to open threads.
4. Otherwise classify as **waiting on human**, **pending triage** or
   **handled**. Gates counts a thread once. An unresolved conversation
   can block independently of having a pending instruction.
