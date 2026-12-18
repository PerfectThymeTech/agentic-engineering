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
