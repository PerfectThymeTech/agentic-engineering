# Cowork save options

Public sources checked 2026-12-18. No tenant, connector, live upload or
sync client was exercised. Product support is not evidence of access in
an individual session.

| Evidence | Implication for the workbench |
| --- | --- |
| Microsoft Learn, [Make batch requests with the REST APIs](https://learn.microsoft.com/en-us/sharepoint/dev/sp-add-ins/make-batch-requests-with-the-rest-apis), final caution and change sets | SharePoint REST explicitly does not support uploading multiple files in one batch. Multiple operations do not roll back together. Do not send the record as a change set. |
| Microsoft Learn, [Graph JSON batching](https://learn.microsoft.com/en-us/graph/json-batching) and [Upload small files](https://learn.microsoft.com/en-us/graph/api/driveitem-put-content?view=graph-rest-1.0) | Graph can combine up to 20 requests and can represent binary bodies. The content operation addresses one item. Neither establishes a Cowork batch action, one approval, or an atomic multi-file save. The package has no authenticated Graph transport. |
| Microsoft Learn, [Use Copilot Cowork](https://learn.microsoft.com/en-us/copilot/cowork/use-cowork#approve-actions) | Attach cloud files and folders can identify a destination. Attachment alone is not write access. Approve All is available when multiple actions are pending. Only suggest it if actually shown and all pending actions are intended; never manufacture parallel work, include the completion marker, or replace named commit approval. |
| Microsoft Support, [Sync SharePoint and Teams files with your computer](https://support.microsoft.com/en-us/sharepoint/sync/sync-sharepoint-and-teams-files-with-your-computer) | A library or folder can be exposed locally through a shortcut or device sync. A local write can happen offline. The shared folder reference and record identity, not the local mapping, are what the next participant needs. |

## Recommended route

Keep the existing direct writer when it can reach the authorized record.
Otherwise transfer one private reviewed handoff to the authorized operator,
check its contents against the current base, show one summary and require
a separate named confirmation for the exact changes. Check each item and
write the completion marker last. Report a verified local commit separately
from remote sync. Do not infer remote ordering, exclusivity or completion
from local checks. Keep one writer until synchronization is reconciled.

If the user requested output only, stop at private output. If they explicitly
requested an unsupported mediated save, report it as unsupported rather than
silently switching to the handoff. The existing `mediated check` has no
trusted live binding. A transport archive alone is never the project record.

## Baseline decisions

- **Discovery**: `check_diagrams` requires a context source even at M0.
  `tests/support.py` normally supplies one, masking the one-sentence case.
  Exercise a real empty design without that fixture; retain review and
  prepare the meeting handoff even when its date is unknown.
- **Rounds**: `question_budget` currently caps sparse cycles at eight and
  `arch-clarify` prohibits asking to continue. Add explicit technical rounds
  rather than silently lifting limits on all customer or checkpoint cards.
- **Evidence**: `schemas/evidence.schema.json` already supports `web-public`.
  Extend that path rather than introducing another source register. Keep
  authorization and fresh evidence separate from product inference.
- **Packaging**: `build_single` embeds role references and copies orchestrator
  companions. Use the existing companion files, not another large entry;
  verify actual archive sizes and the fallback reference count.

## Review revision: evidence and limits (2026-12-18)

[Maintainer direction](https://github.com/PerfectThymeTech/agentic-engineering/pull/240#issuecomment-7844427168)
selects A for all three findings. The following is an inspection of
`cabfb6a`, not a claim that the revised behavior is implemented.

| Finding | Evidence at the review head | Decision and alternative rejected |
| --- | --- | --- |
| [E4978965034](https://github.com/PerfectThymeTech/agentic-engineering/pull/240#discussion_r4978965034) | `_write_commit` accumulates verified paths in memory and persists them in an exception handler. Abrupt process exit can skip that handler. Matching the original bytes cannot tell an untouched item from a written item that someone restored. | Checkpoint intent and verified progress under the shared lock. An unobserved outcome must not be retried from byte equality with the base. A caught-exception test alone cannot demonstrate crash safety. |
| [E4978965095](https://github.com/PerfectThymeTech/agentic-engineering/pull/240#discussion_r4978965095) | `commit_cycle` stages an unlocked manifest. `_write_commit` checks the complete inventory after writing it. `_published` can use the private `expectedPublication` marker; the next participant does not have it. | Publish a locked pending state and verify while it is authoritative. Finalize only after proof. Do not depend on a subsequent repair write, a private warning or the writer staying alive. |
| [E4978965222](https://github.com/PerfectThymeTech/agentic-engineering/pull/240#discussion_r4978965222) | `evaluate_readiness` rejects a stored OneDrive path, while `cmd_destination` also rejects a current OneDrive parent. [Microsoft Support](https://support.microsoft.com/en-us/sharepoint/sync/sync-sharepoint-and-teams-files-with-your-computer) documents both group-library shortcuts and device-specific sync. | Check the independently resolved group target and current operator evidence consistently. Folder naming is neither a grant nor an unconditional veto for organizational mappings. Personal, ambiguous and unverifiable locations remain ineligible. |

Local durability uses the existing standard-library approach, with
[`os.fsync`](https://docs.python.org/3/library/os.html#os.fsync) and
[`os.replace`](https://docs.python.org/3/library/os.html#os.replace) for
checkpoints. Their scope is local. Do not claim transactional behavior
across files, sync order across devices or verified cloud publication.
Tests must stop a child process without unwinding Python handlers and
reopen from disk in a different process. No real library is required.
