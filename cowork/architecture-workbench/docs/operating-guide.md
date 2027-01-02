# Cowork Architecture Design Workbench 2.0.0: operating guide

## Start here

**Choose one layout for an authorized evaluation.** Use the 13
individual `arch-*.zip` files: extract the **role packages** collection once.
The outer collection is not a skill. Only if Cowork doesn't support separate
skills, use `arch-workbench-single-2.0.0.zip` with all 13 roles in one skill.
It makes no pictures of the diagrams, also not for the slides. Do not load both
layouts or replace an active cycle's build. Package selection does not grant
file access, enable web search or connect an account.

For a separately authorized installation, use Cowork's **Plugins > Add >
Upload** if available in your environment. Select the single ZIP or the
individual role ZIPs, not a transport archive. Start a new conversation.
This guide uses `tools/workbench.py` for the repository helper. For PC
commands from an extracted skill, use `python scripts/workbench.py` instead.
Keep its schema bundle and companion files together. Run `build-info` to
check the candidate version, 13 roles and content ID against the reviewed
export. Never run an unknown helper from a project folder.

**Example prompt for an existing project** (attach its exact folder first):

> Continue architecture discovery from this shared Architecture folder.
> Use the existing answers. Ask me what the solution needs and decide the
> technology yourself. Check published product limits before recommending a
> spike. Ask me up to five questions at a time, one card at a time, and wait for Stop or Continue. Keep customer
> requirements on the meeting sheet. Prepare the reviewed brief for my
> separate save confirmation.

**Example for a first meeting:** “We want to shorten the time spent routing
requests.” Start with a new empty shared folder, provide the necessary
ownership and sensitivity details, and save a provisional brief. In the
synthetic walkthrough, the lead checked the [Microsoft Graph batch
limit](https://learn.microsoft.com/en-us/graph/json-batching). The published
20-request limit did **not** establish tenant access. After five answers the
lead resumed at the round decision, chose Continue, skipped one technical
question and stopped. How soon the other system must know stayed open;
the customer received the data-residency question. One reviewed folder
went through preflight and import, followed by a separate named local
commit. A second operator reopened the same record and continued at C002
without a transcript, target design or dummy diagram.

That walkthrough used local test folders, simulated human responses and
review receipts. It did not exercise live search, UI controls, remote
reviewer independence, permissions, installation or sync.

## Roles

| Role | Does |
| --- | --- |
| Primary owner (architect) | Runs cycles, answers or routes questions, confirms commits (CP8) |
| Secondary owner | Takes over the lock when the primary owner is away |
| Deciders | Select options for rules and risks (CP3), accept ADRs (CP5), decide blocking findings (CP6) |
| Reviewers | Read the review reports; never edit artifacts |
| Project lead in Cowork (technical lead) | Answers questions about needs, or says who knows; can object to a technology decision |
| Customer stakeholders | Supply functional and non-functional requirements, technical requirements, limitations and constraints |
| New joiners | Read `00-Start-Here/START-HERE.md`; no chat history needed |

## Open a colleague's project in a new session

Use **Attach cloud files and folders** to select the existing Architecture
folder, or provide its link: "Continue from this shared Architecture folder.
Read the latest brief and open items first." No previous chat is required.
The first line should identify the exact destination, access and current
cycle. Never create a new project to replace an unreadable one.

With a synced Team library, use the sync client's **View online** or an
authorized host resolution. Compare the actual site, library, folder,
record ID and committed cycle online. Confirm current sync and your own
access. Do not copy these facts from the local record alone. An existing
shortcut under `OneDrive - <organization>` is eligible only with the
same independent checks and named R5/R6 passes bound to that group folder
and record. Never use a personal site, a filesystem link or a copied tree.

Before you save, let the helper ask you in PowerShell and write the
verification file. The block from Cowork does this for you:

```text
python tools/workbench.py confirm-access --root "<local Architecture>" --by "Example Operator" --out "<private-file>"
```

It asks whether OneDrive is up to date and nobody else is editing. For a shared
project it also shows the project's address and asks whether you opened it in
the browser and may change files there. Only Yes to all writes the file, valid
for 55 minutes. It needs a person at a terminal: an agent can't answer. You can
still write the file by hand, for example for reading only.

Keep the following verification JSON privately outside sync, the record,
work and transfer folders. Replace **all** example values with verified
facts; times are UTC and the window is at most one hour. Set `syncCurrent`
and `singleWriter` only after the person answered Yes to: "Is OneDrive up to
date, and is nobody else editing this project right now?" Use `read` or
`write`, and `open-online` or `host-resolution`. Never put a token or
sharing link here. This is an operator attestation, not a permission grant.

```json
{
  "operator": "Example Operator", "method": "open-online", "access": "read",
  "observedAt": "2026-01-01T09:00:00Z", "validUntil": "2026-01-01T09:30:00Z",
  "localRoot": "C:\\Example\\Team library\\Architecture", "syncCurrent": true, "singleWriter": true,
  "sharepointRoot": "https://example.sharepoint.com/sites/design/Documents/Example/Architecture",
  "recordId": "0123456789abcdef0123456789abcdef", "currentCycle": "C000"
}
```

Append `--mapping-evidence "<private-file>"` to the shared-record examples
in this guide, including readiness, lock, cycle, import and recovery commands.
The same person can reuse the file for its hour until a save completes.
Recheck and replace it after that, for another participant, and after any
change to access or sync. Discard stale evidence immediately.

Taking or releasing a lock, starting, importing, discarding and saving a
cycle all need that Yes. Reading does not. A test record in a synced folder
needs it too, without `method`, `access` and `sharepointRoot`; a test record
elsewhere needs no file. A folder counts as synced when it is under a
`OneDrive` folder, is registered with the sync client on this Windows PC or
is in macOS cloud storage, or when the test record's own location says so. After a No, check the sync status, ask the other
participants and answer again. Yes does not lock the folder on other devices
and never overrides another owner, a pending verification or recovery.

Run this read-only check first:

```text
python tools/workbench.py destination --root "<local Architecture>" --sharepoint-url "https://example.sharepoint.com/sites/design/Documents/Example/Architecture" --record-id "<known record ID>" --mapping-evidence "<private-file>"
```

If you cannot independently verify the ID, stop and contact the owner.
Resolve picker links in the host first;
don't store sharing tokens. The result lists the pages to read. Open the
brief and backlog before asking for missing information. A personal or
local test record is not a shared project. If the helper cannot see the
folder, use the host to read the manifest and work privately instead.

A test record accepts only its own recorded web address and reports
`location: test`. If it was created without a web address, open its local
folder and leave out `--sharepoint-url`. A different record or folder is
refused with the `expected` and `actual` values. A real record in personal
storage is always refused: open the original group library folder with its
owner.

Only add `--access write` after checking your own write rights, group
ownership and the current mapping. The helper reports a local candidate,
not remote permission or sync success. Answer the start question before
starting. A lock, mismatch or incomplete folder needs the
owner's attention, not a new initialization or permission change.

## Carry work out of a read-only chat

A chat that can only read the Architecture folder can still research and ask
questions. Say "Prepare this work for transfer". Cowork writes one items file
with the record ID and cycle it read. Keep it outside the record and synced
storage. A question the record already holds is named by its ID; a new one
gets a key and its full text:

```json
{
  "recordId": "0123456789abcdef0123456789abcdef", "baseCycle": "C001",
  "sources": [{
    "key": "batching", "type": "web-public", "title": "Combine requests with JSON batching",
    "location": "https://learn.microsoft.com/en-us/graph/json-batching",
    "publisher": "Microsoft", "consulted": "2026-01-15"
  }],
  "evidence": [{
    "key": "batch-limit", "source": "batching", "statement": "One batch supports 20 requests.",
    "statementType": "fact", "topics": ["TOP-integration"], "sourceDate": "2025-02-26",
    "confidence": "medium", "freshness": "current",
    "research": {
      "publisher": "Microsoft", "consulted": "2026-01-15", "scope": "Graph v1.0",
      "conclusion": "supported", "limitations": "Tenant limits unverified."
    }
  }],
  "questions": [{
    "key": "peak-calls", "topic": "TOP-integration", "depthLevel": "L0",
    "title": "How many calls arrive per second?", "whyItMatters": "It sets the call pattern.",
    "audience": "customer",
    "verifyWith": {"stakeholderRole": "Platform owner", "targetMeeting": "Next workshop"},
    "forward": [{"label": "Under 20"}, {"label": "20 to 100"}, {"label": "Over 100"}]
  }],
  "answers": [{
    "question": "peak-calls", "choice": 6, "text": "About 40 at month end.", "classification": "direct",
    "by": "Example Operator", "at": "2026-01-15T09:30:00Z", "responseSource": "human"
  }],
  "open": []
}
```

Pack the items against the record and read the summary. If the chat has no
Python, do both on the PC:

```text
python tools/workbench.py transfer pack --root RECORD --file items.json --out transfer.json --mapping-evidence "<private-file>"
python tools/workbench.py transfer show --file transfer.json
```

Compare every source, finding, answer and open item with what was said, then
answer the one **Yes** or **No** question. Yes includes the listed sources.
It approves no decision, review or save, and it is separate from any approval
prompt Cowork itself shows. Then start a cycle and apply the set to its
private working copy, with the digest from the summary:

```text
python tools/workbench.py cycle start --record RECORD --work WORK --user "Example Operator" --trigger "Continue the read-only discovery" --mapping-evidence "<private-file>"
python tools/workbench.py transfer apply --root WORK --file transfer.json --digest DIGEST --confirmed-by "Example Operator" --mapping-evidence "<private-file>"
```

If `cycle start` says that it could not rename a folder, repeat it with
`--work` set to a new folder in the location it names. A temporary folder may
not outlast the session, so save or hand off the cycle before the session ends.

A command can also warn that a temporary folder could not be deleted. This
doesn't change its result, so don't repeat it. Delete the folder that the
warning names, because it can hold a private copy of the design.

The whole set is added or nothing is. An altered, repeated or outdated set,
or one for another record, is refused with the reason. Answers keep their
respondent, time and response type. Delegated responses stay proposals. Review and save the cycle as usual.

The digest detects a file that changed after `pack`. It does not show who
wrote the items or whether the chat recorded them correctly.

## Know how you can save

| Access in this session | What it allows | What it can't do | Next step |
| --- | --- | --- | --- |
| **Attached writable task folder** | Hold private output; hold a record only if the helper can read and write it there | Prove your rights, sync or a cloud copy | Check the exact folder, then follow [Run a cycle](#run-a-cycle) |
| **Link or cloud reference without a folder** | Identify a destination | Give the helper files to read or write | Synced desktop handoff |
| **Read-only copy** | Read, research and gather answers; run a cycle in draft mode | Save the cycle | Draft mode, then the synced desktop handoff; only if the chat can't start a cycle, the [transfer set](#carry-work-out-of-a-read-only-chat) |
| **Cowork's own file tools** (connector) | Create new files one at a time and refuse an existing name, once seen in this session | Replace a file safely, keep other writers out, save a cycle or verify it | A separately authorized synthetic sample only ([Agent-mediated saves](#agent-mediated-saves)); otherwise the synced desktop handoff |

Cowork judges each row on its own evidence in this session and says what was
verified and what wasn't. An empty or missing task folder says nothing
about the connector, and a working connector says nothing about the folder.
A link or a picked reference isn't a mounted folder. It offers a direct save
only when its support is verified; otherwise it recommends one reviewed handoff
to the synced desktop route.

Uploading files is never a save, even when each one matches and the manifest
went last. It isn't an atomic replacement, an exclusive lock or one save of
several files, and a single refused stale update doesn't make it one.

A local save and a cloud copy are reported separately. After a save, wait for
sync and check the shared version online or in a fresh session.

## Save from Cowork

When Cowork can't write the project folder directly, it uploads the files of a
new project, a draft or a finished cycle. The last question before the upload
names the target folder with its short name; the message above it has the full
address. For a new project, the question itself has the full address. Cowork
looks up the full target first. If it doesn't exist yet, Cowork adds the
missing part to the nearest existing folder's path. If it finds no
folder, or only the drive, it asks before uploading. The upload uses one prompt
that shows only file names, not the folder. With more than 50 files there is
one prompt for each 50, one after the other, and that question names the number.
Files that you left out also need another prompt.

If nothing happens for two minutes after you approved, press **Stop** and write
"upload the missing files". Cowork then compares the folder and uploads only
what is missing.

An upload is a transfer, never a save. After it, Cowork compares the names,
names missing files and gives you one block for PowerShell. The upload holds a
list of its files, `transfer-files.json`, so the PC can check them. It doesn't
compare the content of Office files and PDFs, because Microsoft 365 may change
them, for example with a sensitivity label; the block names them. If the block
says that files are missing, wait until OneDrive has finished and run it again.

If the helper can't use the saved path, Cowork asks for the full path of the
project folder on your PC. The block stops at the first problem. For a synced folder it
asks the questions of `confirm-access`. At the end it prints one line. Copy it
into Cowork, for example `C001 saved, 54 files, check 7f3a9c`. After a problem
the line names the reason and the next step, but it proves nothing: Cowork
always checks the project itself.

You can run the same block again at any time. It picks up an interrupted run,
finishes a partly written save if that is still safe, and saves nothing twice.
Details of the last run are in the file that the block names. If the helper
isn't where the block expects it, the block names that path; tell Cowork where
the helper is.

- **New project:** the files go straight to the project folder. The block
  checks that they are complete, registers the sources, runs `lint` and records
  the final readiness. The project is saved only after that succeeds.
- **Draft or finished cycle:** a new Cowork cycle must start with the helper
  and export its reviewed work with `cycle handoff`. If the helper cannot run
  or refuses, ask the person or stop. Do not create or upload a draft by hand.
  The files from a verified handoff go to `Architecture-drafts\<cycle>` next to
  `Architecture`. The block imports the cycle, shows what it brings and every
  open point, and asks you to confirm the save. Only your Yes saves it. The single
  commands are under [One reviewed transfer](#one-reviewed-transfer-one-local-commit).
  After No, nothing is saved. If the working copy holds changes of your own,
  it stays, and the block prints the command that discards it.

Everybody with access to the project can read the uploaded files, and Cowork
can't delete them. After the save the block names what you can delete:
`Architecture-drafts\<cycle>`, or `transfer-files.json` and `sources.json` of a new
project.

**The next cycle needs a new conversation.** The old one keeps the copies of the files
that it read before the save. The block and Cowork give you the sentence for it.

## Start a project

Initialize a shared project through the original group library, not a
shortcut. Once C000 is synced, verify it online. Use the named verifier's
write evidence on the original library with `readiness --root RECORD
--attest R5=pass --attest R6=pass --by "Operator Name" --write
--mapping-evidence FILE`. Repeat there for older unbound attestations.
An offline helper can check consistency, not authenticate an attestation.

Use only an empty new folder. For an existing record use `diagnose --root
<record>` and `cycle status --record <record>` without writing. If files are
missing, stop and restore from the correct backup. A Workspace name is an
intention, not proof: check actual access and private association before
attesting R8 with the verifier's name and evidence.

1. In Cowork, say: "Run architecture design for {customer} {initiative}."
2. Select the exact group-owned SharePoint folder first. `arch-onboarding`
   asks for the project's identity, owners, a Workspace, initial sources, the
   governance rules, and optional capabilities (off by default).
3. If Cowork can't write that folder directly, it uploads the new project after
   the last question: see [Save from Cowork](#save-from-cowork).
4. Fix every blocking readiness check (R1, R2, R3, R5, R6, R9, R10). The
   project is ready, or ready with exceptions, when the summary says so.

## Save a one-sentence brief before a meeting

For example, "We want to shorten the time spent routing requests." Keep
the actual statement in an authorized project evidence item. No architecture
or confirmed meeting date is needed. In a normal private working cycle
after clarification and a repeated `assess --handoff`, if discovery is still
sparse and no design exists:

```text
python tools/workbench.py cycle provisional --record "<record>" --work "<private work>" --evidence EVD-001
```

Use the actual evidence ID. This prepares a **pending** brief and meeting
pages. Follow the usual independent review, refresh `render handoff --root
"<private work>"`, check `cycle summary` and separately confirm the local
commit. A colleague opens the original shared folder after sync, reads the
provisional brief and checks pending items before continuing. Saving the
brief does not accept a design or prove remote sync.

If later answers supply enough evidence, run `assess --root "<private work>"
--handoff` again before review. The cycle then continues as an ordinary one
with all its answers. After the cycle's first decision point the handoff is
fixed.

## Check product fit before an experiment

For a technical gap, ask `arch-research` to check current Microsoft Learn
or the responsible publisher's documentation. Use a public product name
and capability, never a pasted request, private link or customer name.
`research --root WORK --product "Microsoft Graph" --capability "JSON batching limits"`
checks the proposed terms offline. It does **not** search or certify the
text as safe. The host must support approved public search in isolation.
Source inclusion still requires CP1. One approval covers the official
Microsoft documentation for the whole project, on the card or in your own words
(`approve --checkpoint CP1 --official-docs --decision include --by "<name>"`);
`exclude` withdraws it. Its question forum and every other site are asked
separately. The brief lists each page that was used. If unavailable, use an already
authorized reference or keep a named gap rather than inventing a citation.
If two sources disagree, cite both, link the evidence to the open conflict
and keep both claims **unresolved**. Do not present either as verified.

Expect the claim, source title and URL, publisher, consultation date,
scope, trade-off and remaining uncertainty. The Workbench uses it to rule
technologies out or in. It asks people about needs, for example whether
messages must stay in order, not which service to use. Only a
material unanswered behavior warrants proposing an approved experiment.

## Agent-mediated saves

Ask explicitly for an agent-mediated save only for a private synthetic test
record. Cowork would call an approved connector; the helper would validate
the intended files and the results. This is separate from native direct
mode and never falls back to a draft. Do not combine it with output-only
or draft-only instructions. Ordinary direct and draft behavior is unchanged.

From `cowork/architecture-workbench`, run `python tools/workbench.py mediated check`.
This build reports `unsupported` (exit 1) before any record write. The list
names guarantees the helper cannot establish, **not** a live inspection of
tenant settings. A visible folder and a successful upload are insufficient.
Stop rather than starting a cycle, changing permissions or seeking confirmation.

For an explicitly authorized sample only, keep the new file outside both
the record and working copy. Use create-if-absent, never replace an existing
item, and check the destination before retrying an uncertain operation.
Cowork names the destination first; check the approval card's details
against it, because the card may show only an identifier. Each file can need
its own approval. If the name already exists, stop and don't use another
name. The sample can remain until the owner removes it. Compare the
generated file with a separate original download, not a preview:

```text
python tools/workbench.py mediated compare --source original.md --download downloaded.md
```

`bytes-match` (exit 0) reports byte count and SHA-256 with `cloudVerified`
false. Different contents fail (exit 1); invalid or aliased inputs fail
(exit 2). A controlled sample matched byte for byte, but a repeat download
reused a cached copy. Only the first download in a conversation, or a
separate read of the synced copy, counts as a fresh comparison. The version
was available separately, not bound to the downloaded bytes. A matching metadata pair is not a version-pinned read.

The local onboarding rehearsal inventories a ready C000 test tree against
an explicitly empty simulated target, with the manifest last. It does not
authorize any upload. A real cycle additionally needs authenticated item
and version evidence, conditional changes, exclusive ownership, durable
restart state, independent review and the person's separate confirmation
of the exact summary. Never infer those from task scratch or pasted text.

### Recovering an interrupted mediated rehearsal

Only the controlled test driver can exercise this protocol. It saves the
original request, exact generated candidate and a separate checkpoint. The
checkpoint binds the original operator and confirmation to the request,
the entries already verified in order, and any write awaiting proof.
Save it before dispatch, after acknowledgment and after checking the bytes.
If saving fails, stop. Never rebuild the candidate from a later summary.

1. Reopen the same request and candidate as the original operator. Check
   the private target, base revision and exclusive ownership against a fresh
   complete listing. A missing checkpoint, changed owner, competing edit or
   conflicting identity means **interrupted**, not permission to start over.
2. Match an uncertain write to its original operation receipt. Only explicit
   proof of non-delivery and an unchanged destination allow another attempt.
   Otherwise verify the saved identity and revision, or stop for recovery.
   Never infer non-delivery from a timeout or missing file alone.
3. Recheck the original bytes of the verified entries and any recovered
   write. Continue only with the remaining changes. Keep the check before
   publishing the manifest. After the final listing, read every file at
   its saved version, including unchanged files and earlier cycles. A
   complete match, including the final manifest, released lock and exact
   published work, returns `alreadyCompleted` on resume without another
   write or CP8 decision.

`checked` counts distinct items verified during this run, not read attempts.
An acknowledgment or checkpoint alone never counts. Reading an item again
does not increase the count, even when resuming.

On interruption, `details.stage` and `details.checked` preserve the verified
boundary. `details.reason` distinguishes missing or unbound connector
evidence (`missing-evidence`) from an absent separate original download
(`missing-download`). Other failures use `verification-failed`. These codes
never include the original error text or private file details.

Keep the original evidence on any failure. A checkpoint checksum detects
accidental changes, not the identity of its author. The result remains
`rehearsed` with `cloudVerified: false`; no live recovery path is enabled.

## Run a cycle

**Output-only means no probe, lock, import, CP8 or record write.** Say this
before the task starts. Use only the named inputs, save private output and
report it as pending. For verified drafts hand over only the block; the person
confirms on the PC. If review independence cannot be observed say so; manual output without verifiable review evidence needs
a fresh independent review before committing.

**Check the exact output first.** When read-only checking is permitted, use
`cycle preflight --record BASE --draft OUTPUT --user "Operator Name"` with
the same helper build. Optionally add `--work PRIVATE_PATH` to check a fresh
local destination. For a draft folder, add `--before-review` before the final
review to catch existing defects; this cannot verify handoff. In a private
working copy you don't need it: the last review runs the same check itself.
Run again without that flag
after the final review, envelope logging and pack. Only a successful final
check indicates a verified pending draft. Match its `draftDigest`,
`baseDigest` and `buildId` at import. Receipt integrity does not establish
independence. A failed check is not permission to edit history or approvals.

For a helper-created draft, retain `baseFilesDigest` from `cycle start
--draft-only` alongside `baseDigest`, `buildId` and the role versions.
This binds files such as the brief to the moment drafting began. If any
base file changed, start again from the current record. A missing original
digest requires unverified private staging and a fresh review; never fill
it in at import time. Private `.workbench-work.json` markers are excluded
at every folder depth.

### One reviewed transfer, one local commit

When direct work is unavailable but the helper can read an idle base and
the reviewed private cycle, generate a single transfer outside sync. Use
an exact private mirror for the producing cycle, not a lock on the shared
record. From the Workbench directory:

```text
python tools/workbench.py cycle handoff --record BASE --work REVIEWED_WORK --draft NEW_FOLDER --user "Operator Name"
```

In Cowork, NEW_FOLDER is a new folder under `/tmp`. Cowork uploads it and gives
you one block that does the steps below: see
[Save from Cowork](#save-from-cowork). On the PC, NEW_FOLDER is then
`Architecture-drafts\<cycle>` next to the record.

Send the files once. This is **pending**, not a save or an approval. Compare the
cycle, build, base and draft digests with the sender's result on the receiving
PC. Use a fully synced, authorized library as RECORD and fresh private work
outside sync as WORK:

```text
python tools/workbench.py cycle preflight --record RECORD --draft NEW_FOLDER --user "Operator Name"
python tools/workbench.py cycle import --record RECORD --draft NEW_FOLDER --work WORK --user "Operator Name"
python tools/workbench.py cycle summary --record RECORD --work WORK
```

Stop if any result differs. Show the exact summary. **Only after a separate
named confirmation**, run `cycle commit --record RECORD --work WORK
--confirmed-by "Confirmer Name"`. This is one commit, not a prompt per file.
Cowork's optional **Approve All** only covers intended, independent pending
actions; never treat it as CP8. [SharePoint REST](https://learn.microsoft.com/en-us/sharepoint/dev/sp-add-ins/make-batch-requests-with-the-rest-apis)
rules out multi-file uploads in one batch. [Graph batching](https://learn.microsoft.com/en-us/graph/json-batching)
does not guarantee [Cowork approval grouping](https://learn.microsoft.com/en-us/copilot/cowork/use-cowork#approve-actions).

The helper checks each item's original state, reads back written bytes,
rechecks the local inventory before advancing the manifest and verifies the
final result. `localVerified: true` is **not** cloud confirmation:
`cloudVerified` remains false. Wait for sync and confirm the shared revision
independently. This is not an atomic or distributed transaction.

On a partial result, keep the original work and its `wb-publish-*` sibling.
Check `cycle status`, the affected files and the shared location. Before
each payload write the helper durably records intent in the shared lock;
after read-back it records verified progress. Resume only the original
operation with the same confirmer. Attempted files must still match the
intended bytes. Even a file restored to its original contents is ambiguous
after intent. Never rewrite it, replay the save, or infer progress from
the private error log. A missing checkpoint or conflict requires owner
reconciliation. An exact completed item is not sent a second time.

### If verification is pending

`destination`, `diagnose`, `cycle status` and `lock status` read the
shared recovery phase even on a different device with no private work.
`partial-commit` means an interrupted publication; `verification-pending`
means the payload awaits full verification. Neither is a completed cycle.
Do not use takeover, forced release or a new work folder. Only the original
confirmed publication can resume. The final manifest advances the cycle
and releases the writer together after the pending inventory matches.

Refresh current mapping evidence for the **prior** cycle while blocked.
As the original operator, use the original private work and build with
`cycle commit --record RECORD --work WORK --confirmed-by "Original Confirmer"
--mapping-evidence FILE`. This identifies the existing confirmation, not a
new decision. An attempted file must still match its expected bytes. Even
its original bytes are ambiguous after dispatch. Stop on a mismatch. If the
last reply was lost, verify the completed cycle online before continuing;
an `alreadyCommitted` result does not repeat publication or prove sync.

When recovery is ambiguous, preserve the work and backup and isolate all
writers. A named project owner must first restore and verify the entire
original payload from trusted backup, including removing partial additions
under the approved recovery procedure, leaving the guarded manifest in place.
Only then use `cycle reconcile --record RECORD --backup IDLE_BACKUP --user
"Owner Name"`. It checks the backup, restored inventory, record, ownership
and lock, records the action and writes the idle manifest last. It does
not copy or delete payloads or count restoration as a successful commit.
Missing, inconsistent or legacy recovery evidence requires manual owner
recovery with the original build. A new save requires a new confirmation.
This protects operators viewing the same current record, not offline replicas.

### Preparing the reviewed work

**Refresh the working draft, not the base.** Use `render handoff --root WORK`
before review and after any answer, route, settlement or meeting change.
The helper writes the cycle summary, the question sheet, the context summary
and the backlog completely, and delimited sections of the brief, option pages,
proposed decisions, agenda and slides. States, counts and dates appear only
there. If your own text in the brief, the agenda or the slides names a finding
(`F-###`), the check reports the line, because a later review can close it.
The context summary lists every current technical answer under **Answers from this
project**, by topic: the question, the answer, who gave it and when,
whether it was asked, volunteered, transferred or taken from a file, and whether a person
answered. A partial answer also stays in **Open information** of the brief. A delegated
response appears separately under **Proposals awaiting a
person's confirmation** and never counts as an answer. Skipped, deferred,
replaced and out-of-scope questions are not listed as answers.
As soon as there is a decision point, the helper also writes sections 4
(decisions) and 9 (records); earlier text there stays below **Written
earlier**.
Keep notes outside `<!-- workbench:state -->`, `<!-- workbench:decisions -->`
and their closing markers.
Scores, recommendation and decision stand only in the generated part of an
assessment. Use `option recommendation --write` where an earlier page still has
its own recommendation section. Only the current meeting is refreshed;
earlier records and accepted decisions stay frozen. Start a new reader at
the pending cycle summary, not the committed entry pages. Resolve reported
contradictions in the draft and re-review changed design inputs. Final
preflight compares against the registers without repairing the submission.
Automated wording checks cover common contradictions; verify attribution,
scope of retention, permission, ownership and route feasibility with the
reviewer. A score or a generated link is not evidence.

**Review before repair.** On follow-up, read `baselineChecks` at cycle
start. If present and nonempty, review the untouched working copy before
discovery or fixes. Log that first review and its receipt. It counts like
every other review. Never add a finding retrospectively to the first report.

**Review corrections across revisions.** The orchestrator records each
review envelope before settlement. Keep every archived outcome and readable
report under `11-Cycle-History/<cycle>/reviews/<iteration>/`. Run `review
changes --root WORK` after edits. For each `recheckRequired` ID, the
reviewer must check whether the original correction still holds and explain
why in the next report. Only then use `review outcome --write --scope
affected --root WORK --rechecked F-001 F-002` with the actual IDs. A changed
meeting date need not undo a wording fix. Restoring the faulty wording is
not a fix. For a glossary correction, cite the brief's exact relative path
in the finding and as the resolving reference. For a correction only to
the current agenda, do the same with its full relative
`09-Meeting-Packs/<instance>/agenda.md` path. A wrong question on the sheet
is corrected in the question itself. Generated changes alone are not a
correction. No extra review slot is
granted by changing the input or staging the draft.

**Check views before review.** `diagrams check --root WORK` reads the
editable sources and reports required views, mismatches and image warnings.
At M2 and above, compare context and container maps, one sequence per key
flow, and separate Microsoft solution and security/data-flow draw.io files.
Their arrows carry only step numbers; the sequences carry the texts.
Show known deployment at M3 and always at M4. Missing sources block handoff.
`diagrams draw --root WORK --cycle C001` (use the active cycle) makes the
picture of each new or changed diagram, and says so when it can't. Inspect
legibility separately.

**Technology decisions.** The Workbench asks for facts and decides whether AI
is needed, the AI platform, the runtime, the data store and the integration. It
shows the decision, why, the deciding facts and what would change it.

- **Final** as soon as its own facts are there, also when other topics are still
  open. It doesn't matter whether you said a fact, answered a card or gave a file.
- **Provisional** means that a fact is missing that can lead to another
  technology. The text names it, who can know it and which technology would win
  otherwise. You are asked for it, too, before the cycle ends; "I don't know yet"
  leaves it with that role. If little is known in a first conversation, it is only a direction in
  the brief. The other pages name it as a direction, not as "nothing decided". When the last fact arrives, the Workbench decides again.
- **Not decided yet** names each fact that is still missing and who can know it. You
  see it in the brief, in the list of open points and before the save, also after a
  Stop. The cards name only the technology.
- **Check before acceptance** lists what doesn't change the decision but should
  be clear before you accept its record. The record can't be accepted while a
  question there is open. A check on a line of its own goes away once its
  questions are answered, or once a linked question about the same evidence is
  answered or open there. `Check before acceptance: ...` in the text of the record
  is listed, too, wherever it stands. `adr accept` returns the open checks as
  `openChecks` and keeps them at the top of the accepted record. It refuses a
  record that still says that it isn't accepted.
- **Before each save**, the reviewer reads every text that still counts against
  what the cycle brought (`new` and `read` of `review checks`): is each one still
  right, changed, or closed? The review can't be written while an entry has no
  result or an outdated text (`correct`) isn't corrected. `reading.json` in the
  cycle's review folder keeps the results, each with the source of the change.
- **You disagree:** say so and why. Your words, your name and the outcome are
  recorded, also when the decision stays.
- **A technology is prescribed:** say so. It counts as your requirement and
  rules out the others.
- **You don't have to confirm it.** A named person still accepts the decision
  record (CP5) and confirms the save (CP8).

```text
python tools/workbench.py option select --root WORK --dp DP-001 --option OPT-001 --fact Q-002 --fact EVD-025 --reason "Why: ... This would change it: ..."
python tools/workbench.py option text --root WORK
```

The helper adds the first line, the deciding facts and what is missing. It
refuses a condition that leads to no other option, and an open linked question
that is neither a condition nor named after `Check before acceptance:`.
`option text` prints the stored text, the same as in the conversation and on
the decision's page. The other pages have one line for each decision and each
contradiction, with a link to the full text.

**Experiments, demos and risks.** The start page, the status page and the cycle
summary name each experiment and each demo with its state and links to its files.
The card before the save names them in one line. Once an experiment is closed or
a demo is approved, the brief shows it under "What we tried and what we showed".
Sections 2 (constraints), 5 (building blocks), 6 (flows), 10 (quality scenarios),
11 (risks) and 12 (assumptions) of the brief come from the registers. Change an
entry there, not in the brief. Section 11 shows open and accepted risks with a
high impact or an immediate action to stop them from growing. If none meet either
condition, it shows all open and accepted risks. The backlog always shows all
open and accepted risks. Your own text in these sections stays below. Only the
first `render handoff` of a project from an earlier build removes the rows and
list items that copy a registered entry.

Add `--objection "<words>" --objection-by "<name>"` for an objection. An open
question of an earlier cycle that asks for a technology is replaced with
`question follow-up --id Q-007 --follow-up Q-012`; its history stays.

**Decision boundaries.** Link questions that prevent selection to a DP
(`blockedBy` or the question's `blocks`). For acceptance-only conditions,
put the question ID in the proposed ADR's `conditions` and the ADR ID in
`blocks`. Either link blocks CP5, including after Skip or a partial answer.
Revised advice never selects an option. A replacement takes effect only at
CP5; preserve the earlier decision and its history.

For blocking findings (CP6) record the actual respondent, prompted choice,
finding and review together. `question answer --response-source human`
records a named person's response; `finding dispose` checks it before
acting. A fresh review requires a fresh response. Once a review no longer raises
the finding, its card offers yes, no and later, and a plain yes closes it. A recorded name and matching hashes do
not authenticate someone's identity.

**PC recovery for an existing legacy draft only:** `cycle stage` is not a way
to start a new Cowork draft or to bypass a refused helper start. To recover an
older draft without a helper receipt, use it with the same draft, record and
named operator arguments as import, plus an explicit fresh `--work` folder
outside sync. This isolates the draft without writing the base. Obtain a new
independent review on that folder including the actual report and `envelope
check --record`. Only after that succeeds use `cycle start --resume` to acquire
the lock and `cycle summary` for CP8. Do not reset review history. If the last
permitted review was already used, keep a separate backup and restart from the
original record.

**One writer at a time.** The helper rejects overlapping local changes to
the same record directory, even before a new holder appears in the manifest.
If a command is interrupted, check `cycle status` before retrying: the local
guard ends with the process, but a saved holder or partial commit remains.
This is **not** a distributed lock. Coordinate one operator and device,
wait for sync to finish and check for conflicts before changing devices.
Never use takeover to bypass an active writer or partial publication.

Say "Continue architecture design for {slug}" (or "Run…" the first time).
Name or attach the sources you want used: the skills read them, the record,
and earlier decisions first. Answer what you know about users, data, rules,
skills and budget. What others know goes to the meeting's question sheet.
Each question is one native choice
dialog, asked alone; each message starts with a one-line status, then what's
known (with sources), what it means, what happens next, and the decision
you're asked for, if any. IDs and logs stay in the record.

You can type a question or a wish into the card for Stop or Continue and into the
card before an upload. You get the answer as a message of its own; write "go on"
for the card.

Technical rounds start with `question start --root WORK --decision "AI platform"
--known QB-USR-01=EVD-004` (five questions by default, `--round-size` 5–10):
once `--decision` per technology that the round is about, or `none`, and once
`--known` per deciding fact that the record already has or makes pointless; during
the round `question next --known` takes them, too. The facts that decide
are asked first, then the other useful gaps, one card each. You can
stop early between cards. With further eligible questions, `question summary
--root WORK` shows destination, current access, each finding with its
respondent, date, response type and status, proposals still to confirm and
remaining gaps, then Stop or Continue. The card says how many questions wait and
what comes next. Pass `--access` from the current destination
check or leave it unverified. Only a named `question continue --root WORK
--by "Lead Name"` starts the next round. `question stop --root WORK --reason
person-stopped --by "Lead Name"` ends the interview, not the project. Resume
the same pending card or decision after an interruption; no filler when
there are no remaining gaps. Saving still needs separate confirmation.

If **Other** supplies a new fact rather than an answer, the lead's original
card stays pending. The new fact appears alongside prior context and remains
attributed after the lead answers, skips or asks for an explanation. Resume
that card without spending another slot or starting a new round.

| Step | What you see | What you decide |
| --- | --- | --- |
| Lock and mode | "Cycle C004 started in candidate-design mode" | Resume or discard an unfinished cycle |
| Sources (CP1) | New transcripts, mails, files; once the official documentation | Include all, selected, or none; the documentation for the whole project |
| Questions (CP2) | One question about your needs at a time, five named choices plus free text | Answer, ask for an explanation or Skip; stop or explicitly continue between rounds |
| Technology | The decision, why, the deciding facts and what would change it; "Provisional" while a fact of its own is missing | Nothing; object if you disagree |
| Rules and risks (CP3) | Three options per decision point, criteria first, a conditional recommendation | Select one, or leave it open |
| Spike (CP4) | If you ask for an experiment, or feasibility stays uncertain | Approve the plan and timebox, or not |
| Diagrams | Context, container, Microsoft solution view, with a status legend | Nothing; say if something looks wrong |
| ADRs (CP5) | ADRs as `proposed` | A decider accepts, keeps proposed, or rejects |
| Review (CP6) | Findings with severity and route; non-blocking findings a re-review no longer detects are "resolved by re-review" | Fix now, accept as a risk, or defer blocking findings; answer yes if a blocking one is resolved |
| Demo (CP7) | Only if you ask for one | Approve the storyboard, try the prototype, then approve the final media |
| Meeting pack | Agenda, question sheet, slide outline and the PowerPoint file made from it | Reorder if needed |
| Upload | What this cycle brings, what is open in one line and the target folder. "Not now" shows every open point with who can settle it; the PC shows the same list before the save | Upload, or not now |
| Commit (CP8) | Changed artifacts, new IDs, findings resolved by re-review, maturity before → after | Confirm in Cowork (direct mode), or in PowerShell on your PC, where the block from Cowork asks you (draft mode) |

The slides have a simple design. For your company's look, apply its template in
PowerPoint: titles are placeholders, and all colors come from the theme.

**Experiments and demos.** Say what you want, for example "Test whether only one
person gets confirmed, and make a video of it." A clear request is enough: Cowork
doesn't ask again whether you want it, stores your words, and next you approve the
plan or the storyboard. If they are off in this project, the request switches them
on, and Cowork says so. That works only at the start of a
cycle (`cycle start --enable spike --enable demo`), and the save stores it in the
project. In an open cycle nothing changes: save or discard it, then ask again.
Ask for a new version of a demo in the same way. You approve its storyboard first,
and it's saved next to the old versions with the next number for that demo,
starting at "Version 2: …".
To switch them off, set `capabilities.spike.enabled` or `capabilities.demo.enabled`
to `false` in `00-Start-Here/project-manifest.json` while no cycle is open.

"I don't know yet" never becomes an assumption. The verification backlog
keeps the owner. Only customer questions go on the meeting sheet. If
someone takes a question on, defer it to them with a date.

**Who answered.** Every content answer is recorded with
`--response-source human` or `delegated`. If you say "you
choose", the choice is `delegated`: a proposal under your name. It leaves the
question open and creates nothing until a person confirms it with
`question answer --from-request --response-source human`. A fact from a file is
recorded with `question answer --id Q-002 --choice 2 --evidence EVD-026`; it
counts until the statement is outdated or contradicted, and then you can be
asked.

**Test projects.** In a test record the helper writes "Test agent" wherever
somebody starts, answers, approves, confirms or types a statement, and for
owners and deciders, whatever name it gets. People in the notes keep their
names. Every page says once that it is a test. Pages whose exact text was
approved earlier stay unchanged. A real project refuses a test agent's answers
and, before each save, its name.

**Names on pages.** Before a review and before a save, the helper compares who
asked, chose or approved on the pages with the record, in every project. If the
record names somebody else, a person whom the project knows stops the step: from
the manifest, the answers or the approvals, or whoever is signed in. The message
names the file and the line. Any other name is only a warning, because it can be
a product, such as "accepted by Queue Storage".

Answers from older versions have no type; they
still count and show "response source unknown".

Checkpoint questions (which sources to include, a blocking finding's
disposition, a demo) are for you, not the customer: they never appear on the
question sheet, and an unanswered one waits in `current-status.md`. There, one
table lists what is open, who can settle it and what it means. If a decision
exists but no part of the solution is designed, one line says how many
mandatory requirements wait for that.

Use `question card --mark-asked --format native` for every registered
variant. Only the five `options` are named; free text is the built-in sixth
path. `question answer --skip` saves an explicit Skip against that pending
ID. A card that comes back from you without a choice is Skip, whichever
button you used; a typed `Skip` counts as well (also accepted as
`question answer --text Skip` on the pending ID). A question you skipped by
accident isn't lost: it stays in the list of open questions. After an error,
a reported cancellation, an interruption or while the card is still open,
there is no answer and the same card stays pending. Read back the event,
counts and role backlog before advancing. A skipped gate approves nothing and
requires `question reopen` before a new answer. Explain needs the explanation
(`--choice 5 --text "<explanation>"`) and returns the same native `card`
with it; resume returns `nativeCard`. Repeats and gates never spend information slots.

Use a direct local commit only with a verified writable mapping and helper
access. Otherwise save a successfully started cycle through the
[reviewed transfer](#one-reviewed-transfer-one-local-commit). If the helper
cannot start the cycle, don't draft by hand. Output-only and explicitly
mediated requests retain their own stricter rules.

## After the meeting

Follow the producing cycle's `nextMeetingPack` pointer and fill its
`meeting-outcome.md` (answers by
question ID, decisions, new topics, actions), or attach the meeting
transcript. The next cycle reads it as a source. Never reuse the page for
a follow-up. `meeting --root <work>` creates a fresh instance for each
cycle. Set a new date, title, time or place in the open cycle with
`meeting --root <work> --date 2027-02-10 --title "Design review" --details "10:00 to 11:30, room 4"`, until
its save begins: the pack keeps its pages, and its folder gets the new name.
The date is in the project record only after the save. Then run `render handoff` and `cycle summary` again. Check the date and
title, not directory order.

## Upgrading and resuming

**2.0.0 candidate:** verify `build-info` from the packaged helper and
compare all thirteen role versions and the build ID with the reviewed export.
After an update, Cowork can use the old build for another 10 to 15 minutes:
check `build-info` in a new conversation before you continue.
Do not install or replace active skills as part of local verification.
An authorized live test needs a separate, verified candidate environment,
fresh private synthetic tasks and no access to real project sources.
Visibly select standard **Claude Opus 5.5** for each live test. Record
the displayed selection before submitting and again on every resume.
Stop if absent, unclear, reverted, Auto or Fast. A model's answer is not
evidence of its identity.

Finish pending work with its original build or recover the complete base,
then back up the idle record and skills. Compare `build-info` in both
locations. A historical decision stays on record, but before a new acceptance
the Workbench decides a technology again, and a person reselects a rule or a
risk on a fresh CP3 card. Don't go back to an older package once a project has
a decision of the Workbench. Keep retired IDs and use explicit statuses.
An unchanged 1.2.0 proposal or old `otherwise` recommendation can stay in
the record during unrelated work. Before deciding again, capture actual
routes and regenerate the assessment section; never infer the missing
branches. A pending replacement is not the effective decision until CP5.
After the last review, named CP6 actions appear separately from the
reviewer's outcome. Restore reviewed inputs if they changed, or preserve
the edits and explicitly restart; never add a review by hand. A new source,
for example a note, that you approve after the last review allows up to three
more in the same cycle. Its answers and approvals stay.
Don't backfill an approval or review fingerprint. For a partial write keep
both the work folder and its private `wb-publish-*` sibling. Retry with
the original confirmer only. Before publication a failure leaves the saved
mode and pending card intact: follow `cycle start --resume`'s `next` field.
After publication, a local refresh failure is reported separately. If the
manifest and the cycle's `publishedWorkId` confirm this work, the cycle is
committed: don't repeat CP8. Keep the stale copy and use a fresh folder.
Accepted ADRs are immutable. Use a new proposal and named acceptance to
supersede them; even a new review cannot authorize rewriting an old decision.

## Cadence

One cycle per customer touchpoint is typical: before a meeting (prepare the
pack) or after it (absorb the answers). A cycle takes 20–60 minutes,
depending on how many questions you answer live.

## When something goes wrong

| Situation | What to do |
| --- | --- |
| "Someone holds the lock" | Ask them, or wait; after 8 hours you can take it over after confirming |
| "Uncommitted cycle" | Resume it, or discard it (nothing was written to the record). `cycle discard` names what it removed, releases your own lock and says so if there was nothing to discard. In Cowork, delete the working files it lists by hand: Cowork can't delete files |
| "Partial commit" | Retry only the same snapshot, working folder and confirmer. The same block from Cowork does this and says if it can't. Otherwise the owner must restore the complete base. Never start another cycle over partial work |
| A diagram isn't rendered | Fine: the source is the artifact; run `diagrams draw` later on a PC with Edge or Chrome |
| The skills can't write SharePoint | Draft mode: Cowork exports the reviewed cycle, and one block on your PC saves it after your Yes |
| The skills can't run the helper | There is no cycle. Solve what Cowork names as missing; don't draft by hand |
| `cycle import` says the record moved on | Someone committed after the draft started; start a new cycle from the current record |
| Import refused or work already exists | Correct an invalid draft before importing. After an interruption run the same block again. Resume accepted work instead of reimporting; discard only by explicit choice. Run `cycle summary` again after changes. CP8 is a separate named human confirmation |
| Legacy record or draft lacks a record ID | Finish or recover open work first, back up the idle record, run `readiness --write` once, sync and redraft. Never patch an ID into an existing draft |
| The answers look wrong | Run `workbench.py validate` and `lint` on the synced library and share the output |

## Quality signals (design §24)

| Metric | Target | Where to look |
| --- | --- | --- |
| Unknowns resolved by the next cycle | ≥ 60% | Verification backlog over time |
| Blocking findings per cycle | Decreasing | `08-Reviews/<cycle>/review.json` |
| Findings reopened | < 10% | `findings.json` history |
| Time to the next-meeting pack | < 30 min after the cycle | Cycle start and commit times |
| Commit success | ≥ 98% | `cycle-log.json` |
| New joiner time to context | < 1 hour | Ask them |
| Six-choice contract violations | 0 | `workbench.py lint`, contract tests |
