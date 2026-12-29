# Readiness checklist (R1–R12)

`workbench.py readiness --root <record> --write` evaluates these checks from
the manifest (design §10.2). Checks a script can't see (group ownership,
write permission, collaborator access) need an attestation from the platform
or the person: `--attest R5=pass --attest R6=pass --attest R7=exception:"<note>" --by "<name>"`.

On the original library, verify the synced folder online, then bind R5/R6
to the canonical URL and record ID with `readiness --write --by "<name>"
--attest R5=pass --attest R6=pass --mapping-evidence <private-file> --root
<record>`. Use the current operator's private verification file described
in `workbench.py destination --help`; a write also needs a Yes to the start
question (`singleWriter: true`). Do not upload it, derive it from
the local manifest alone or use it after access, mapping or sync changes.
Never bootstrap a shortcut by attesting through the shortcut itself.

| # | Check | Required | Passes when | On failure |
| --- | --- | --- | --- | --- |
| R1 | Project name, customer, initiative, unique slug | Yes | All set; slug is lowercase and hyphenated | Ask again; `not-ready` |
| R2 | Classification (sensitivity) | Yes | `project.classification` set | Block until set |
| R3 | Primary owner | Yes | `people.primaryOwner` set | Block |
| R4 | Secondary owner | Should | `people.secondaryOwner` set | Exception, plus risk RSK "single owner" |
| R5 | Group-owned SharePoint location | Yes | Named pass for this library and record. `OneDrive - <org>` can contain a verified group shortcut; the path alone proves nothing | Block personal (`-my`, `/personal/`, consumer OneDrive), linked or ambiguous folders. A local or personal **test record** has a banner and is never a system of record |
| R6 | Write permission for the person | Yes | Attested `pass`, or a writable folder for a local backend or a test record | Block |
| R7 | Collaborators have access | Should | Attested `pass` | Exception listing who is missing |
| R8 | Workspace and project verified | Should | Named attestation with evidence for this Workspace and record ID, not just a label | Without a name nothing to check: START-HERE.md is the entry point. With a name, an exception until it's verified |
| R9 | At least one source, or explicit "no material yet" | Yes | A registered source, or `onboarding.noMaterialYet` | Block; with "no material yet" the first cycle runs discovery with empty evidence |
| R10 | Governance rules recorded | Yes | Customer data in spikes and demos recorded (default `false`) | Block |
| R11 | Optional capabilities assessed | Should | `capabilities.spike` and `capabilities.demo` recorded (default disabled) | Exception |
| R12 | Next meeting known | May | `state.nextMeeting.date` set | Ask; otherwise "TBD" |

## Result

- `not-ready`: a required check (R1, R2, R3, R5, R6, R9, R10) failed. The
  orchestrator pauses and lists what's missing.
- `ready-with-exceptions`: required checks pass, but a "should" check (R4,
  R7, R8, R11) or R5/R6 has an exception. The exceptions are listed in the
  onboarding summary and in `current-status.md`.
- `ready`: everything passes.

## Over-sharing (§22)

Before you attest R5, check the library's sharing. If it's shared with
"Everyone", "Everyone except external users", or the whole organization,
warn the person and attest R5 as `exception` with that note until they fix
it.
