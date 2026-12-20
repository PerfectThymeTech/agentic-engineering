# Workbench interaction and helper contracts

- **Open**: accept an existing folder attachment, canonical link or mapped
  shared folder before asking about a new record. Resolve links using the
  host, not Python. `destination --root PATH` is read-only; support expected
  record ID and folder checks. Show identity, current cycle, access constraints
  and next step, never a claim of remote access from a local path. Do not
  create a missing record on resume. Never persist a signed sharing link.
- **Research**: `arch-research` takes a technical gap and safe product terms,
  returns the normal result envelope and cited product evidence or a named
  gap. Check web availability and policy, review the actual source, apply CP1
  before inclusion. A scoped spike needs separate opt-in and approval.
- **Rounds**: `question` supports starting technical rounds and explicitly
  continuing at a boundary. `budget`, `next`, `card`, `answer` and `stop`
  agree on counts, eligibility and history. The destination line precedes
  findings and open gaps. Stop or Continue is a process decision, not an
  information answer or a publication prompt. No selection means no advance.
- **Provisional**: `cycle provisional` prepares the early brief in private
  work only; make unknowns visible. Review the exact inputs and refresh the
  handoff. Existing review, gate and meeting checks apply. Never use this
  path to waive missing views for an actual design.
- **Transfer**: `cycle handoff` produces one verified private draft folder
  from reviewed work for the existing preflight/import flow. Reject stale or
  unverified content. Never transfer locks, private working metadata or CP8.
  Use a new folder outside the record and work tree. Do not overwrite.
- **Commit**: show `cycle summary` before a separate `cycle commit` with
  named confirmation. Abort on drift, check exact local results and keep
  manifest last. Return local verification separately from cloud status.
  Reconcile partial outcomes before any further publication.

Commands use existing JSON output, usage and error conventions. Changes
are distributed in every packaged helper. No upload endpoint is added.

## Review revision

These requirements refine the Open and Commit contracts. They apply to
direct local publication and to verified imported work, not to a new
connector. See [state fields](../data-model.md#publication-state).

### Authorization and shortcut classification

1. Use the host's authorized folder resolution or a named operator's
   independent check of the actual mapping (for example, open its online
   location through the sync client). Check the exact site, library, folder
   and original shared record ID against the selected local record. Do not
   derive the expected values solely from the local copy. Retain only
   non-secret verification evidence. If verification is unavailable, report
   that limitation; never invent a binding.
2. Normalize a resolved HTTPS group folder consistently. Reject personal
   hosts (`-my` including supported sovereign domains), `/personal/`,
   consumer OneDrive, opaque or signed links, unsafe aliases, ambiguous
   roots and mismatched identities. A normal library shortcut is not
   permission to follow symlinks, junctions or linked content.
3. For `OneDrive - <organization>` mappings, require the canonical URL and
   record ID to match fresh independent evidence, a real shared backend,
   named passing R5/R6 evidence bound to that group record and current
   read access. The same checks apply if an earlier operator's stored path
   has a different layout. A string match or `--access write` alone is not
   verification. The host/operator supplies current evidence; the offline
   helper checks consistency, not tenant permissions.
4. `destination` stays read-only. Report `read-only` for a verified reader;
   offer `local-write-candidate` only with current write authorization,
   filesystem writability, up-to-date sync, no recovery block and no
   competing writer. Revalidate at each mutation; never require running
   the picker first to enforce the checks. A copied folder, old attestation
   or changed mapping cannot inherit the first operator's access. Invalid
   mappings give a corrective action, not a new record. Personal test mode
   remains clearly labeled and cannot be promoted through a shortcut.

### Confirm once and checkpoint each item

1. Keep draft-only input read-only and require the draft-time `baseDigest`
   and `baseFilesDigest` for verified import. Show `cycle summary`, then
   accept a separate named CP8 for that exact destination, build, base and
   snapshot. Validate the immutable publication before any shared change.
2. Under the existing exclusive local writer guard, persist and read back
   the bound `partial-commit` lock before payload publication. Store progress
   in that same shared lock, not solely in private work or an exception
   handler. Use same-directory temporary writes, file flush and durable
   synchronization, atomic replacement and read-back; sync the containing
   directory where supported. If required process-crash safety cannot be
   established, stop before the next write. This does not claim power-loss
   or remote durability.
3. For each ordered changed file, compare the current lock, frozen input
   and original destination, including absence. Persist and verify intent
   before dispatch, then recheck preconditions. Write once, read back and
   compare exact bytes, persist and verify progress before the next item.
   Do not automatically retry a write that might have reached storage.
   A failed progress update, lost reply or process death must leave either
   the previous valid guard or its successor, never an unlocked save.
4. On restart validate the binding, original confirmer and operator, lock,
   full inventory and recorded progress **before any further mutation**.
   Verified and in-flight items must match the intended bytes; acknowledge
   an exact in-flight match without rewriting it. Original bytes, absence,
   a different value or an unreadable attempted item are not evidence of
   non-delivery. Block for reconciliation. An unattempted item must still
   match its original state; no blind acceptance of a matching new value.
   Reject changed or missing recovery evidence, wrong owner, altered work,
   foreign lock, unknown paths and inconsistent history. Never reconstruct
   intent from the current diff. Do not repeat the original approval.

### Shared verification and recovery

1. Verify the payload before transitioning to `verification-pending`.
   Persist this guarded manifest with the prior cycle still authoritative.
   Re-read the pending manifest and every file against the frozen plan,
   including unchanged files, expected additions and unexpected paths.
   A mismatch or abrupt exit leaves all writers blocked. A pending record
   is neither a published cycle nor a source for new design work.
2. Only after successful verification and rechecking ownership, replace
   the pending manifest atomically with the final manifest. This is the last
   shared write for the save; it advances the cycle, clears the publication
   lock and embeds a `lastPublication` receipt bound to the exact final
   manifest, full payload inventory, history, named confirmer, CP8 and work.
   Compute the manifest fingerprint with the receipt field omitted to avoid
   recursive hashing. Read back and validate the receipt before reporting
   `localVerified: true`; `cloudVerified` remains false.
3. A lost terminal reply or a failed durability/read-back check does not
   itself prove success. Before any participant may rely on the committed
   state or mutate the record, every destination/read/write entry validates
   the receipt against the current manifest, cycle history, confirmation,
   exact expected manifest fingerprint and full inventory, including
   unchanged files and absence of unexpected paths. Hold the existing local
   writer guard across this validation and the first subsequent mutation.
   An exact match proves this same confirmed save and must not trigger a
   replay or another CP8. A missing, malformed, mismatched or unreadable
   receipt or inventory remains verification-pending and blocks every
   writer until verified owner reconciliation or a complete trusted-base
   restoration. Never infer completion from the advanced cycle, a cleared
   lock, private work or a partial file comparison alone.
4. Read shared recovery state and resolve any terminal receipt before
   interpreting cycle files or a private marker. `destination`, `diagnose`,
   `cycle status`, lock status and read-only `render current-status` expose
   the blocking phase and safe next action without writing. Neither pending
   publication nor unresolved terminal verification is writable by ordinary
   commands. Enforce this at every shared write entry point, including
   start/resume, import, acquire, takeover, forced release, discard, readiness
   updates and commands pointed directly at the record. Do not allow a private
   path, lock age, legacy build or missing local marker to bypass the block.
   Read-only inspection must not write, claim completion or offer a new cycle.
5. Only the exact confirmed recovery may advance progress. When that is
   impossible, an authorized owner must isolate writers, reconcile the
   shared location, preserve the evidence and restore the complete known
   base from trusted backup, including removal of partial additions. Verify
   identity, original inventory and prior committed cycle before restoring
   the idle manifest last and resuming normal work. Record the owner,
   action and outcome; no generic unlock, automatic deletion, rollback or
   permission changes. A new save after restoration needs a fresh summary
   and CP8. If the base or final outcome cannot be proved, stay blocked.

Use existing refusal conventions (`EXIT_ONBOARDING` for an ineligible
location, `EXIT_LOCKED` for blocked writers, `EXIT_PARTIAL` for uncertain
publication). Keep diagnostic messages free of signed URLs, credentials,
private paths and customer material. Shared controls are effective only
against the same current record, not an offline or lagging replica.
