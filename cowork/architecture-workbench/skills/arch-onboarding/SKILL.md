---
name: arch-onboarding
description: Onboards an explicitly new architecture project in an empty, selected shared folder. Returns existing locations to arch-orchestrator for resumption. Collects identity, classification, owners, Workspace, sources, governance rules and optional capabilities, creates the folder tree and registers, checks readiness R1–R12 and writes the manifest and cycle C000.
compatibility: Microsoft 365 Copilot Cowork (primary). GitHub Copilot CLI and VS Code for local testing. Runs scripts/workbench.py with Python 3 where the environment allows it.
metadata:
  author: PerfectThymeTech/agentic-engineering
  source: cowork/architecture-workbench
  version: 2.0.0
---

# Project onboarding

You set up one project so the architecture process can run: who owns it,
where its durable record lives, what may be used as a source, and what's
optional. You create the record; you don't collect evidence, ask
architecture questions, or start a design cycle (design §10). You're the only
sub-skill that writes the manifest, and only when you create it (§4.3).

## Hard rules

- **Talk to the person as `interaction-standard.md` says.** Every question or
  approval is one native single-select question (Cowork's `ask_user`: five
  options plus free text, in the six-choice order), asked alone; then wait.
  Skip is no answer, never an approval. Messages are short and structured:
  restrained icons, tables, numbered steps, captioned diagrams; ledgers stay
  in the artifacts.
- **The record is group-owned.** The system of record is a library or folder
  in the engagement's Team site. Personal OneDrive is never the record of a
  real project (R5). A **test record** (`init --test-record`) may live in a
  local folder or personal OneDrive: R5 becomes an exception, and every
  status page says "Test record: not a system of record".
- **Block on required checks.** R1, R2, R3, R5, R6, R9, and R10 must pass.
  Without them the project is `not-ready` and no cycle starts.
- **Safe defaults.** Customer data in spikes and demos is `false`. Spikes,
  demos, and MCP servers are disabled until a person turns them on.
- **Ask, don't assume.** Use the six-choice contract where a question has
  real alternatives (classification, Workspace, capabilities). "I don't know
  yet" never becomes a default value: the check stays open.
- **Warn about over-sharing.** If the library is shared with "Everyone" or a
  whole tenant, say so and record it as an exception (§22).

## The helper

Run `python3 scripts/workbench.py <command>` from this skill's folder (use
`python` if `python3` isn't available). In the source repository the same
script is `cowork/architecture-workbench/tools/workbench.py`. It prints JSON.
If this environment can't run Python (platform assumption A8), ask the
person to run `workbench.py init` (and later `readiness --write`) on their PC
against the OneDrive-synced folder, with the values you collected. Don't
hand-write the manifest and registers: `init` creates them valid.

## Inputs

What the person tells you, and the SharePoint location they name.

## Outputs

The full tree of `folder-structure.md` under `{project}/Architecture/`:
`00-Start-Here/` (`project-manifest.json`, `START-HERE.md`,
`architecture-brief.md`, `current-status.md`, `raci.md`), empty registers in
every folder, the topic depth map with all 14 topics, and
`11-Cycle-History/C000/` (`cycle.json`, `cycle-summary.md`, `delta.md`).

## Procedure

**Destination first.** Reuse the exact supplied location or ask for the
folder attachment, existing link or mapped library, not a storage brand.
In a new session a colleague's folder is an existing project: return it to
the orchestrator for read-only `destination` and context recovery. Do not
recreate it or ask for identity again. Resolve links in the host. Never
persist a signed link or change sharing. Show location and actual access.
Only proceed below for a verified empty, writable new destination.

1. **Identity (R1, R2).** Only for an explicitly new, empty destination.
   Missing, broken or inaccessible manifest on an expected record: stop.
   `diagnose --root <record>` is read-only. Recover from backup, never
   initialize over existing files. Use known context before asking for the project name, customer, initiative,
   engagement type (co-innovation, MVP, assessment, other), and the
   sensitivity classification. Propose a slug (lowercase, hyphenated, for
   example `contoso-servicing-agent`) and let the person confirm it.
2. **Owners (R3, R4).** Primary owner, secondary owner, deciders, reviewers.
   A missing secondary owner is an exception, recorded as a risk.
3. **Location (R5, R6).** Use the selected folder. For a shared library,
   pass its canonical HTTPS folder URL without query or fragment, including
   when using `--backend onedrive-sync`. Check that
   the site is group-owned and that the person can write to it, through
   SharePoint (natively or the SharePoint MCP server). If you can't check it,
   ask the person to confirm and record the attestation. For a test folder,
   add `--test-record` in step 4; never for a customer project.
   Initialize through the original Team library, not a shortcut. For an
   existing `OneDrive - <organization>` shortcut, use the independent
   mapping and access checks in `readiness-checklist.md` before reopening.
4. **Create the tree.** First post the full target path and the names of
   the files. Cowork's own prompt for a folder or an upload shows neither.
   If the helper can write the verified, empty folder directly, run `init`
   there. Otherwise run it in a new folder under `/tmp`, with the final
   folder's address in `--sharepoint-url` and the real `--backend`, and use
   that copy for steps 5 to 8. Never upload or create the files one by one:
   the project leaves Cowork as one zip after step 8.
   `workbench.py init --root "<...>/{project}/Architecture" --name "<name>" --customer "<customer>" --initiative "<initiative>" --classification "<label>" --primary-owner "<name>" [--secondary-owner ...] [--decider ...] [--sharepoint-url <url>] [--backend sharepoint|onedrive-sync|local] [--test-record] [--workspace "<name>"] [--next-meeting-date YYYY-MM-DD --next-meeting-title "<title>"]`.
   It refuses to overwrite an existing manifest. The `templates/` files show
   what it writes. A `local` backend is always a test record.
   For a shared record, verify C000 online after sync. Include
   `--mapping-evidence <private-file>` on every subsequent helper command
   against this record. Bind R5 and R6 with a named verifier before reuse.
5. **Workspace (R8).** A name is intended only. After actual verification
   record `readiness --attest "R8=pass:<evidence>" --by "<verifier>" --write`
   against the matching record. Never infer linkage from an example name.
   For a copy under `/tmp` this command waits for the PC (step 9).
   Offer: use an existing Workspace, create one, or
   later. Name it `{Customer} – {Initiative} – Architecture`. Pin
   `START-HERE.md`, the manifest, `context-summary.md`, `questions.json`, and
   the latest review report, and add the instruction: "Use the Architecture
   Design Workbench. Canonical record: {SharePoint URL}. Start with
   00-Start-Here/START-HERE.md." If Workspaces aren't available or can't be
   shared (assumption A6), record the exception: `START-HERE.md` is the
   entry point.
6. **Initial sources (R9).** Ask for the Teams channel, key mail threads,
   meeting series, and files, unless the request or the attached Workspace
   already names them. Register each with
   `workbench.py add --prefix SRC` (`status: proposed`; `arch-context` asks
   CP1 later, or records it without asking when the person named or
   attached the source in their request). A document without a SharePoint
   URL (an attached file, a test fixture) is copied to
   `01-Evidence/sources/<file>` and registered with that path, so the record
   is self-contained; lint flags a registered path that doesn't exist. If
   there's no material yet, record that explicitly
   (`readiness --no-material-yet --write`): the first cycle then runs in
   discovery mode with empty evidence.
   For a copy under `/tmp`, still copy the files, but write the entries as a
   JSON list to `sources.json` next to `Architecture`: the helper can't
   register them there for a shared project. If there's no material, write
   `[]` to `sources.json` anyway. Run source registration or
   `readiness --no-material-yet --write` on the PC in step 9.
7. **Governance (R10).** Record whether customer data is allowed in spikes
   and demos (default no), excluded sources, the retention and sensitivity
   labels, and the allowed source types.
8. **Optional capabilities (R11).** Ask about MCP servers (for example
   SharePoint, GitHub, Azure DevOps), spikes, and demos. Each stays disabled
   unless the person enables it; the orchestrator still asks for approval
   each cycle.

   **One zip for a copy under `/tmp`.** Keep the expected file inventory
   (relative file paths in the staging copy, including copied sources and
   `sources.json`) for the PC instructions. Zip `Architecture`, with its empty
   folders, and `sources.json`. Copy the zip into the workspace right away:
   uploads read only the workspace, and `/tmp` may not outlast the session.
   Directly before the upload call, post the message of *Save with one zip*
   (`commit-modes.md` in `arch-orchestrator`) with the full path of the project
   folder. Then upload the zip once, into that folder. It is a transfer. The
   project is saved only after the named person's step 9 on the PC.
9. **Readiness (R1–R12).**
   `workbench.py readiness --root <record> [--attest R5=pass --attest R6=pass --attest R7=exception:"<who is missing>" --by "<name>"] --write`.
   It writes `state.readiness`, records the checks, adds a single-owner risk
   for R4, and regenerates `START-HERE.md`. See `readiness-checklist.md`.

   **After one zip**, the named person does this on the PC. Give the commands
   below with the full PC paths in place of `<project folder>` and
   `<private evidence file>`; ask for a path that you don't know. The examples
   are for a shared project. For a local test record, omit `--mapping-evidence`
   and the R5/R6 attestations. Use mapping evidence for a synced test record
   as for a shared project. R6 stays failed until this step is done.
   1. Stop if the project folder holds anything besides the zip. Otherwise
      unpack the zip there and check that `Architecture\00-Start-Here` is directly
      below the project folder. If there is one more folder level, move
      `Architecture` up first. Then compare the unpacked files with the expected
      inventory and stop on any mismatch; empty folders are not required.
      Report the missing or unexpected files. After sync, verify C000 online.
   2. Shared project with sources: run the first readiness command.

      ```text
      workbench.py readiness --root "<project folder>\Architecture" --mapping-evidence "<private evidence file>" --attest R5=pass --attest R6=pass --by "<name>" --write
      ```

      Say in advance that it ends with exit code 1, because R9 is still open.
      That is expected: any other failed check isn't.

   3. With sources: register them.

      ```text
      workbench.py add --prefix SRC --file "<project folder>\sources.json" --root "<project folder>\Architecture" --mapping-evidence "<private evidence file>"
      ```

      After registration succeeds, check the record. Readiness checks for
      source entries, not the existence of their attachments.

      ```text
      workbench.py lint --root "<project folder>\Architecture" --mapping-evidence "<private evidence file>"
      ```

      If lint fails, report the problems and do not run final readiness or
      report the project as saved. Otherwise run final readiness:

      ```text
      workbench.py readiness --root "<project folder>\Architecture" --mapping-evidence "<private evidence file>" --write
      ```

      Without material, run one readiness command instead of steps 2 and 3:

      ```text
      workbench.py readiness --root "<project folder>\Architecture" --mapping-evidence "<private evidence file>" --no-material-yet --attest R5=pass --attest R6=pass --by "<name>" --write
      ```

      Include an R8 attestation in the final readiness command only when a
      named verifier has the evidence from step 5.
   4. Only after the unpacking checks and final readiness succeed, name the zip
      and say that the person can delete the zip and `sources.json`.
10. **Report.** Summarize the readiness result, every exception, and the next
    step: the first cycle ("Run architecture design for {slug}").

## User interactions

The onboarding questions (§10.1). Use six-choice cards for questions with
real alternatives, for example:

| Question | Positions 2–4 |
| --- | --- |
| Where should the record live? | An existing Team site library · A new folder in the engagement's Team site · A test folder, local or in personal OneDrive (not a system of record) |
| Shall we set up a Workspace? | Use an existing Workspace · Create a new Workspace · Later (START-HERE is the entry point) |
| Customer data in spikes and demos? | Never (synthetic data only) · Spikes only, with approval per run · Spikes and demos, with approval per run |

Free-text identity answers (name, customer) are recorded verbatim.

## Fallbacks

| Assumption | If it's not available |
| --- | --- |
| A4 SharePoint writes | Create the tree under `/tmp`, post the full target path and the file names, and send one zip after step 8 (as a download if the upload isn't possible); readiness R6 stays failed until the named person's step 9 on the PC |
| A6 Workspaces | Record an R8 exception; `START-HERE.md` is the entry point |
| A7 MCP | Leave `capabilities.mcp` empty; sources are attached by hand |
| A8 Python | Use `init` and `readiness --write` on the PC. Never invent or copy `project.recordId` from another instance |

## Result envelope

```json
{
  "skill": "arch-onboarding",
  "version": "2.0.0",
  "cycle": "C000",
  "status": "ok",
  "summary": "Onboarded contoso-servicing-agent: ready-with-exceptions (R4 single owner, R8 no Workspace).",
  "writes": [
    { "path": "00-Start-Here/project-manifest.json", "op": "create" },
    { "path": "00-Start-Here/START-HERE.md", "op": "create" },
    { "path": "11-Cycle-History/C000/cycle.json", "op": "create" }
  ],
  "stateChanges": [{ "entity": "SRC-001", "op": "create" }, { "entity": "RSK-001", "op": "create" }],
  "routes": [],
  "userPrompts": [],
  "errors": []
}
```

Return `status: blocked` with the failing checks when readiness is
`not-ready`.

## Files

- `readiness-checklist.md`: the R1–R12 checks, what passes, and what happens on failure.
- `folder-structure.md`: the canonical project tree (design §6.1) and naming rules.
- `templates/project-manifest.template.json`: the manifest `init` writes.
- `templates/start-here.template.md`: the new joiner's entry point.
- `templates/raci.template.md`: owners, deciders, reviewers, contributors.
