# Platform verification (A1–A10)

The design depends on ten platform assumptions (design §0.2) and asks for
them to be verified in Sprint 0 (§25.2, §27 O1–O8). This file records what is
**publicly documented** as of 2026-12-11, the status of each assumption, the
fallback every skill implements, and the checks to run in your tenant.

| Status | Meaning |
| --- | --- |
| **documented** | Microsoft documentation confirms it |
| **verify in tenant** | Documented in part, in preview, or dependent on licensing or admin settings; run the tenant check before relying on it |
| **fallback** | Not documented (or documented as unsupported); the skills use the fallback by default |

Research was done with public sources only and is not a substitute for the
tenant checks. Several features named below are previews or rolling out;
re-run the checklist after Message Center notices.

## Summary

| # | Assumption | Status | What the workbench does |
| --- | --- | --- | --- |
| A1 | Cowork loads custom skills (`SKILL.md` + supporting files) | **documented** | Thirteen skills; `package-skills.py` checks Cowork's limits and builds upload zips |
| A2 | A skill can hand off to another skill | **verify in tenant** | The orchestrator names each sub-skill; the single-skill package (sub-skills as `references/`) is the fallback |
| A3 | Cowork reads Microsoft 365 content | **documented** (mail, calendar, files, Teams, meetings); **verify in tenant** (transcripts); **fallback** (recordings) | `arch-context` asks the person to attach what it can't read |
| A4 | Cowork creates and updates files in SharePoint | **verify in tenant** (Office files and folders documented; Markdown and JSON in a named library not documented) | Without writes, draft mode (design §21.3) only if the helper can start the cycle on a private copy. The PC saves the reviewed handoff to the OneDrive-synced record |
| A5 | Structured user choices | **documented** (choice lists, Submit and Skip); **observed in one tenant** (2026-12-14: `ask_user` single-select dialog, free-text field, 5/6/12 options, no preselection); verify each candidate independently | Every question is one native single-select request (`interaction-standard.md`, `question card --format native`); the short numbered text card is an explicit fallback that keeps all six choices |
| A6 | Shared Workspaces | **verify in tenant** (the C001 run was a standalone Cowork task, not a named Workspace) | `START-HERE.md` in SharePoint is always the entry point |
| A7 | MCP servers for Cowork | **documented** (remote MCP connectors in plugins); **verify in tenant** (each server) | MCP is optional acceleration; every skill works with attached content |
| A8 | Copilot Code for spikes and prototypes, and a script runtime for `workbench.py` | **verify in tenant** (Frontier preview; Cowork's script runtime not documented) | Spikes run through an interface: Cowork's own sandbox, Copilot Code, a repository with GitHub Copilot, or a developer. The helper is required to start any Cowork cycle |
| A9 | A diagram renderer in the execution environment | **works in a live check** | Mermaid and draw.io sources are canonical; `diagrams draw` uses the browser in the workspace; without one, the sources are saved alone |
| A10 | Microsoft architecture icons approved for customer material | **documented** (terms); not approved here | No icons are committed; text-labelled shapes with full product names |
| CLI | Agent Skills in GitHub Copilot CLI and VS Code | **documented** | `install-skills.py --target personal` writes `~/.copilot/skills/` |

## A1: custom skills — documented

- Cowork accepts custom skills three ways: **Plugins > Add > New skill**,
  **Plugins > Add > Upload**, or a hand-written `SKILL.md` in OneDrive under
  `/Documents/Cowork/skills/<name>/SKILL.md`; it "discovers your custom skills
  automatically at the start of each session"
  ([Use Cowork](https://learn.microsoft.com/en-us/copilot/cowork/use-cowork), updated 2026-12-09).
- Upload accepts "a `.md` file containing a single `SKILL.md`" or "a `.zip` or
  `.skill` archive that has a `SKILL.md` at its root, plus any companion
  files"; up to 1 MB for `.md`, 10 MB compressed and 100 files for an
  archive; `name` and `description` are required
  ([Customize Copilot Cowork](https://learn.microsoft.com/en-us/copilot/cowork/cowork-customize), updated 2026-11-26).
- Plugin packages register skill folders in `agentSkills[]` and can be
  deployed by an admin; companion files are limited to 20 per skill, 5 MB each,
  10 MB total; names are kebab-case and match the folder; no hidden files
  ([Build plugins for Cowork](https://learn.microsoft.com/en-us/copilot/cowork/cowork-plugin-development), updated 2026-11-17).
- Sharing: **Share > Only you / Specific users in your organization**.
  Access to Cowork needs a Microsoft 365 Copilot license and a usage-based
  billing policy that includes Cowork
  ([Cowork admin governance](https://learn.microsoft.com/en-us/copilot/cowork/cowork-admin-governance)).
- The sources disagree on some limits; `package-skills.py` checks the
  strictest: `SKILL.md` ≤ 20,000 characters, ≤ 20 companion files, ≤ 5 MB per
  file, ≤ 10 MB per skill, safe file names, no dot-files, and no name that
  collides with a built-in skill (for example `meetings` or `email`).

**Tenant check:** upload `dist/multi/arch-orchestrator.zip`, start a **new**
conversation, ask "Run architecture design for a test project", and confirm
the skill chip appears and the skill reads `routing-table.md`.

## A2: skill composition — verify in tenant

- Documented: Cowork "selects the appropriate plugin skill based on your
  conversation context", several skills can be active and "coordinate with
  other active skills", and the skill evaluator suggests adding "an explicit
  handoff" when two skills compete
  ([Use plugins with Cowork](https://learn.microsoft.com/en-us/copilot/cowork/cowork-plugins), [Use Cowork](https://learn.microsoft.com/en-us/copilot/cowork/use-cowork)).
- Not documented: a skill invoking another skill by name. Claude-plugin
  `agents/` (sub-agents) are "not yet supported" in the conversion
  ([Build plugins for Cowork](https://learn.microsoft.com/en-us/copilot/cowork/cowork-plugin-development)).
- Reading a skill's own supporting files is documented (`references/` "loaded
  on demand").

**Fallback (built in):** `package-skills.py --layout single` builds one skill,
`arch-workbench`, whose `SKILL.md` is the orchestrator and whose
`references/` hold one file per sub-skill. The orchestrator's "Sub-skill
composition" section tells the model to read `references/<sub-skill>.md` when
the sub-skill isn't available.

**Tenant check:** upload each of the thirteen individual skill zips, run a cycle, and watch whether
the `arch-context`, `arch-research` and `arch-clarify` chips appear when the orchestrator
names them. If they don't, remove the thirteen test skills and upload
`arch-workbench-single-<version>.zip` instead.

## A3: Microsoft 365 content — documented, with gaps

- Documented: attachments via **Add work context** ("files, people, emails,
  and Teams chats, channels, and meetings") and **Attach cloud files and
  folders** (OneDrive, SharePoint, Teams)
  ([Use Cowork](https://learn.microsoft.com/en-us/copilot/cowork/use-cowork)); grounding on
  "your mail, calendar, files in OneDrive and SharePoint, and Teams messages"
  with the user's permissions
  ([Cowork Responsible AI FAQ](https://learn.microsoft.com/en-us/copilot/cowork/responsible-ai/cowork-responsible-ai-faq)).
- Transcripts: a Microsoft lab shows a recap skill that "reads the meeting
  transcript", which needs transcription turned on for the meeting
  ([Cowork Manager Workshop](https://microsoftlearning.github.io/Cowork-Manager-Workshop/weekly-update/));
  not documented as a guarantee.
- Recordings: no documentation that Cowork reads recordings.

**Fallback (built in):** `arch-context` asks the person to attach the
transcript (`.docx` or `.vtt`) or paste the text, records the gap in the
context summary, and never processes a source the person didn't include
(CP1).

**Tenant check:** ask Cowork to quote a line from a named meeting's
transcript, read a channel thread, a mail thread, and a SharePoint file.

## A4: SharePoint writes — verify in tenant

**Local checks only.** The helper checks a named operator's or authorized
host's current [mapping evidence](operating-guide.md#open-a-colleagues-project-in-a-new-session).
It cannot authenticate that assertion, follow a picker link, discover a
revocation or guarantee the sync client is current. For a separately
authorized tenant evaluation, verify the original group folder and a
different participant's shortcut online. Check read-only behavior, a
revoked mapping and visibility of a pending save from the second device
before allowing another writer. Offline replicas are not a distributed
lock. Never create a new record or change permissions to pass a check.

- Documented: Cowork "creates documents: Word, Excel, PowerPoint, PDF", can
  create folders, and edits existing Office files with version history; files
  it creates go to "your OneDrive and SharePoint workspace"; it "can't delete
  files or folders"
  ([Cowork overview](https://learn.microsoft.com/en-us/copilot/cowork/), [Cowork FAQ](https://learn.microsoft.com/en-us/copilot/cowork/cowork-faq)).
- Not documented: writing `.md` and `.json` files into a specific SharePoint
  library. Markdown and JSON are documented as attach-and-preview types.
- MCP route: the Work IQ MCP server has create and update operations, but
  tenant policy "blocks mutation operations by default"; the older SharePoint
  MCP server is marked backward-compatible only
  ([Work IQ MCP overview](https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/work-iq/mcp/overview), [SharePoint MCP tools](https://learn.microsoft.com/en-us/microsoft-copilot-studio/mcp-sharepoint-tools)).

**Fallback for unavailable writes: draft mode (design §21.3).** Cowork never
writes the shared record in this mode. Continue only after the helper's `cycle
start` succeeds on a private copy; use `cycle handoff` to export the reviewed
work. If the helper cannot run or refuses, ask the person or stop. There is no
hand-written draft. On the person's PC, with the library synced through
OneDrive, `cycle import` checks the base cycle and lock and builds a working
copy. After separate CP8 confirmation, `cycle commit` writes it in protocol
order, manifest last. These checks do not provide distributed locking. When
Cowork can write the record and the helper can start the cycle, it can commit
locally after the named person's separate confirmation.

### Grouping writes and approvals (checked 2026-12-18)

| Documented support | What it means here |
| --- | --- |
| [SharePoint REST batching](https://learn.microsoft.com/en-us/sharepoint/dev/sp-add-ins/make-batch-requests-with-the-rest-apis) explicitly excludes multi-file upload and change sets do not guarantee rollback. | Do not use SharePoint `$batch` for the record. |
| [Microsoft Graph JSON batching](https://learn.microsoft.com/en-us/graph/json-batching) groups up to 20 subrequests with individual outcomes. [Upload content](https://learn.microsoft.com/en-us/graph/api/driveitem-put-content?view=graph-rest-1.0) addresses one item. | This is not evidence of an authenticated Cowork batch-upload action, one permission prompt, or atomic publication. No such binding exists here. |
| [Cowork Approve All](https://learn.microsoft.com/en-us/copilot/cowork/use-cowork#approve-actions) groups already pending approvals. | Use only when shown and every pending action is intended and independent. Never bypass prompts or combine the completion marker with payload writes. CP8 is separate. |
| [Sync SharePoint files with OneDrive](https://support.microsoft.com/en-us/sharepoint/sync/sync-sharepoint-and-teams-files-with-your-computer) supports local edits even offline. | Prefer one reviewed folder transfer and one local commit to the authorized mapping. Local byte verification cannot prove remote contents, ordering or sync. |

Actual grouping, identity, write access, synchronization and current cloud
revision require separate tenant checks. No cloud save is inferred from a
successful local command.

### Observed in one pilot (reported 2026-12-22) and live runs (2026-12-29)

The pilot and the live runs used synthetic files outside any real record.
These are observations of one tenant, not documented behavior. Check them
again in each session.

| Observed | What it does not show |
| --- | --- |
| The task had no mounted folder, yet the connector created a new Markdown file in the confirmed destination. | An empty task folder doesn't mean the connector can't transfer files, and a picked reference isn't a mounted folder. |
| In the pilot, every create needed its own native approval. The card identified the destination without its name. | One confirmation of a summary doesn't replace the platform's approvals. |
| In the live run, a request to save three small files gave one prompt: "Approve 3 actions: Upload file content", "3 of 3 items selected" and "Select all", with the buttons "Cancel", "Upload" and "More options". Under "More options": "Allow in this session / Covers: new uploads / Cowork will still ask before anything high-risk." | They are three uploads behind one prompt, not an all-or-nothing save. |
| Direct, parallel calls of the upload tool, one per file, gave one prompt for 32 files in 14 folders (after 69 s) and one for 56 files in 17 folders (after 108 s). Writing took about 2 s, and every file matched by hash. The upload created the missing folders without asking. | Two runs of one tenant. Not tested: binary files, more than 700 KB and replacing existing files. |
| In a later live run, 62 files in one step worked with one prompt. With 82 files in one step, 76 arrived. Then the page looked busy for minutes, and the prompt for the last 6 appeared only after a reload. | The exact limit isn't known. The helper uploads at most 50 files per step. |
| The same upload from a script asked once per target folder: 7 prompts for 12 files. | The skill's wording rules the script out; it can't enforce that. |
| Empty folders weren't created. Creating them needed a second prompt, "Approve 4 actions: Create folder". | The record doesn't need empty folders, so none are created. |
| The prompt can be answered in part: with 3 of 56 files unchecked, 53 were written and the prompt stayed open as "Approve 3 actions". After "Cancel", Cowork couldn't tell a decline from an error. | Only a comparison of the target folder with the list of files shows what is missing, not why. |
| The prompt shows file names, not the folder. The text of a question card directly before it stays visible; text written right before a tool call is folded away. | Cowork miscounted its own prompts and files, so its numbers aren't evidence. |
| Two content files and then a manifest were created separately. Each matched on its first download and in the synced PC copy. A fresh task read all three again. | Matching files are uploads, not one save of several files or a committed cycle. |
| A create that must not replace was refused when the name existed (HTTP 409). The original was unchanged. | An uncertain upload still needs a check at the destination, never another name. |
| A second download in the same conversation could return the old copy. The item's details offered a version tag and a different hash, not SHA-256. | A repeated download isn't fresh proof, and metadata isn't bound to downloaded bytes. |
| An update kept the item and added a version. One update based on an old version was refused (HTTP 412), and the newer edit from the PC was kept. | One refused single-file update isn't an exclusive lock or protection for a whole cycle. |
| On the PC, the helper committed a disposable scripted record locally, manifest last. Later, all its files matched the cloud copy by size and hash. | The helper itself verified only the local save; the comparison was separate. |

**Still unverified:** exclusive ownership through the connector, recovery of
an interrupted connector save, independent confirmation of one, and an
all-or-nothing save of several files. Only Yes and No on a two-option card also needs a live
check. `mediated check` therefore stays `unsupported`, and the synced
desktop handoff stays the recommended route.

**Tenant check:** ask Cowork to create `test.md` and `test.json` in a scratch
folder of the test library, **not** in a project record (Cowork can't delete
them afterwards); check where they land and whether approvals appear. Check
the task folder and the connector separately.

## A5: structured choices — documented, observed in one tenant

- Documented: Cowork "presents a set of choices"; you select with the arrow
  keys and **Space**, then **Submit** or **Skip** ("Cowork continues with the
  information it already has"); action approvals with **Approve All** and
  "don't ask again"
  ([Use Cowork](https://learn.microsoft.com/en-us/copilot/cowork/use-cowork#answer-questions-from-cowork)).
  No maximum number of choices is documented.
- Example of a Cowork skill requesting choices: the Microsoft Learning
  Cowork course skill calls `ask_user` one question at a time with `header`,
  `question`, `message`, `options`, and `allowFreeformInput: true`
  ([Cowork-Manager-Workshop SKILL.md](https://github.com/MicrosoftLearning/Cowork-Manager-Workshop/blob/main/docs/public/SKILL.md)).
  It's an example, not a documented public tool API.
- **Observed in one tenant** (the user's Microsoft 365 Cowork web tenant,
  2026-12-14, a separate UI-only task on Auto, not with the workbench
  skills): a prompt to "use the native Cowork ask_user interaction tool to
  ask exactly one single-choice question" produced a real dialog with a
  listbox. Five short named options rendered in order, plus a separate
  "Describe another option" free-text field and **Skip**. Free text came back
  correctly. Six and twelve named options also rendered, and the last option
  came back correctly, so the limit is at least 12, not an established
  maximum. Asking for free text off still showed the field. No option was
  preselected. The full question in `question` became the dialog's visible
  title.
- **Observed in a live test** (2026-12-27, Workbench 2.0.0 candidate,
  synthetic data): the dialog showed `question` and the options, but not
  `message`. Text that the agent was told to post before the dialog was
  sometimes missing. Cowork's own prompts for a folder or an upload didn't
  show the full path or the file names. A maximum length of `question` isn't
  documented; check a card with an explanation and several sources live.
- The 1.3.1 candidate needs its own runtime verification. For that
  evaluation select standard Claude Opus 5.5 and verify the displayed
  model per task before submitting and on each resume. Stop if uncertain,
  unavailable, switched to Auto or switched to Fast.

**What the workbench does:** every question and approval is one native
single-select request (`skills/_shared/interaction-standard.md`, packaged
into every skill; `workbench.py question card --format native` builds it):
the full question with its explanation, reason, known facts and public
sources as `question`, five options in contract order, and free
text as choice 6, with no duplicate "Other". Skip is recorded with
`question answer --skip` (choice 1 for a question; nothing approved for a
gate). Silence leaves the card pending. **Fallback, explicit:** if the
dialog isn't available the skill says so and shows `question card --format
text` with all six numbered choices. Do not count this as native UI proof.

**Tenant check:** run `contract-tests/six-choice-order.test.md` and
`default-unknown.test.md` with the verified 1.3.1 skills: one dialog per question,
five options plus the free-text field, the same dialog with the explanation
after "Explain", Skip
recorded as choice 1 (questions) or pending (gates).

## A6: Workspaces — verify in tenant

- Documented: "Copilot Notebooks is now Copilot Workspaces… a shared place
  where you and your team can keep project information and files", with
  invitations, instructions, and references to SharePoint sites and folders
  ([Copilot Workspaces](https://support.microsoft.com/en-au/microsoft-365-copilot/copilot-notebooks-to-copilot-workspaces), rolling out from late October 2026).
  Cowork **Projects** hold instructions and context but "are private to the
  individual creator" ([Cowork projects](https://learn.microsoft.com/en-us/copilot/cowork/cowork-projects)).
- Not documented: Cowork reading or pinning a Workspace's content.

**Fallback (built in):** readiness R8 becomes an exception and
`START-HERE.md` in SharePoint is the entry point; every file it links lives in
the library (CT-13). A personal Cowork Project with the instruction "Use the
Architecture Design Workbench. Canonical record: {URL}" is a good per-person
substitute.

**Tenant check:** create a Workspace with the project library as a reference,
invite a colleague, and try referencing it from Cowork with `/`.

## A7: MCP servers — documented, per server verify

- Documented: plugins declare remote MCP connectors (Streamable HTTP over
  HTTPS, `tools/list` and `tools/call`, OAuth or dynamic client
  registration; API keys not yet available in Cowork); admins govern MCP under
  **Agents > Tools**
  ([Build plugins for Cowork](https://learn.microsoft.com/en-us/copilot/cowork/cowork-plugin-development), [Manage plugins for Cowork](https://learn.microsoft.com/en-us/copilot/cowork/cowork-manage-plugins)).
- Servers that exist but aren't documented for Cowork: GitHub's hosted MCP
  server, the Azure DevOps remote MCP server (preview), the draw.io MCP server.

**Fallback (built in):** `capabilities.mcp` is empty by default; every skill
works with attached or pasted content and lists MCP only as an
acceleration.

**Tenant check:** an admin reviews **Agents > Tools**; register one test
connector in a plugin shared with **Only you** and run one tool call.

## A8: Copilot Code — verify in tenant

- Documented: Copilot Code builds "apps, dashboards, internal tools, static
  websites, data transforms, and scripts" in a local or cloud sandbox,
  connects to GitHub, and is rolling out as a Frontier preview with its own
  **Code** tab; its conversations "don't appear in the Chat or Cowork tabs"
  ([Copilot Code](https://learn.microsoft.com/en-us/copilot/code/), [requirements](https://learn.microsoft.com/en-us/copilot/code/code-requirements)).
- Not documented: Cowork's own script runtime (packages, network access).
  The sandbox inventory documented for Chat and declarative-agent skills (no
  network, no package installs, Python with common libraries) isn't stated
  for Cowork ([declarative agent skills](https://learn.microsoft.com/en-us/plugins/declarative-agent-skills)).
- Observed in a live test (2026-12-30): Cowork ran a small Python experiment
  and made an HTML prototype and a video with voice and captions itself. In a
  second test on the same day, its first video had the codec `mpeg4`, which the
  browser didn't play, and no voice. When asked again, it made both.

**Fallback (built in):** `arch-spike` depends only on the coding capability
interface (`coding-capability-interface.md`): Cowork's own sandbox, Copilot Code, a repository with
GitHub Copilot (CLI, VS Code, or the cloud agent), or a developer
(`environment: manual`). Copilot Code conversations don't appear in Cowork,
so the person copies the spike's evidence and link back into the spike
folder. Without the helper in Cowork, there is no cycle: the skills ask the
person or stop.

**Tenant check:** confirm the **Code** tab; in Cowork, ask it to run
`python -c "import sys; print(sys.version)"` and report whether
`scripts/workbench.py validate --root <record>` can run and sees the record's
files. These checks establish runtime and file access, not that `cycle start`
succeeds for the chosen mode. Verify the start separately, including the
OneDrive confirmation. Without the helper, neither direct nor draft mode runs.

## A9: diagram renderer — works in a live check

- No Microsoft documentation describes Mermaid or draw.io rendering inside
  Cowork. Cowork previews SVG, HTML, Markdown, and Office files
  ([Use Cowork](https://learn.microsoft.com/en-us/copilot/cowork/use-cowork)).
- **Live check, 2026-12-31:** the workspace has Chromium 145 without internet
  access. Its headless shell drew two Mermaid templates and the draw.io
  template in about one second each. The full browser never returned. `mmdc`,
  `dot` and `drawio` aren't there. The check ran the scripts from a folder,
  not yet from the installed skill.

**Fallback (built in):** without a browser, the sources are saved alone
(`renderStatus: source-only`), with one warning. That never blocks a cycle.
GitHub renders Mermaid in Markdown.

## A10: Microsoft architecture icons — documented terms, not approved

- Terms on each download page: "Microsoft permits the use of these icons in
  architectural diagrams, training materials, or documentation. You can copy,
  distribute, and display the icons only for the permitted use unless granted
  explicit permission by Microsoft." Do's and don'ts: name the product near
  the icon; use the icons as they appear in the product; don't crop, flip,
  rotate, distort, or recolor them; don't use the
  icons to represent your own product
  ([Azure icons](https://learn.microsoft.com/en-us/azure/architecture/icons/), [Microsoft 365 icons](https://learn.microsoft.com/en-us/microsoft-365/solutions/architecture-icons-templates), [Power Platform icons](https://learn.microsoft.com/en-us/power-platform/guidance/icons)).
- Committing icon files to a repository or skill package is redistribution;
  the icon count also exceeds Cowork's 20 companion files per skill.

**Fallback (built in):** no icon files are committed (`assets/icons/VERSION.txt`
says `none`); `icon-catalog.json` maps products to labels with `icon: null`.

**Adopting a package later (§27 O7):** the workbench owner downloads it after
accepting the terms, gets brand and legal guidance on storing it, and stores it
in the engagement's library, not in this repository. Then they set the manifest's
`capabilities.iconPackageVersion` (the single source of truth) and fill
`approved`, `version`, `source` and the `icon` paths in `icon-catalog.json`.
Each diagram records the version it used (`iconPackageVersion` in
`diagrams.json`), so history stays per diagram. `assets/icons/VERSION.txt` and
`04-Diagrams/icons/VERSION.txt` are informational copies; the commit refreshes
the project's copy from the manifest.

## CLI and VS Code — documented

- GitHub Copilot CLI: "For **personal skills**, shared across projects, create
  a `~/.copilot/skills` or `~/.agents/skills` directory"; project skills live
  in `.github/skills`, `.claude/skills`, or `.agents/skills`; `name` and
  `description` are required; "Copilot automatically discovers all of the
  files in the skill's directory"
  ([Adding agent skills for GitHub Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills)).
  Use `/skills reload`, `/skills list`, and `/skills get <name>`.
- VS Code: project skills in `.github/skills/`, personal skills in
  `~/.copilot/skills/`; `name` must match the folder or the skill "silently
  fail[s] to load"; invoke with `/` in chat
  ([Agent Skills reference](https://code.visualstudio.com/docs/agents/reference/agent-skills-reference), [Use Agent Skills in VS Code](https://code.visualstudio.com/docs/agent-customization/agent-skills)).

## Tenant checklist

Check `build-info` against the independently reviewed build before any
authorized test. An explicit output-only test overrides every write,
installation, sharing, capability probe and PC handoff below. Verify actual
privacy and the intended folder, not just the label. Leave unavailable
checks unverified and do not infer a separate reviewer from a role name.

Run these before trusting the workbench in a tenant. Record the results in a
copy of this table.

| # | Check | Assumption | Result |
| --- | --- | --- | --- |
| 1 | Cowork opens for you; you have a Microsoft 365 Copilot license and the Cowork spending policy | A1 | |
| 2 | Upload `arch-orchestrator.zip`; in a new conversation the skill chip appears and it reads `routing-table.md` | A1 | |
| 3 | Upload all thirteen individual zips; no validation errors. The combined archive is transport only, with no root `SKILL.md` | A1 | |
| 4 | The orchestrator's hand-off makes the `arch-context` chip appear; otherwise switch to the single-skill package | A2 | |
| 5 | Cowork reads a channel thread, a mail thread, a SharePoint file, and a meeting transcript | A3 | |
| 6 | Cowork writes `test.md` and `test.json` into a scratch folder of the test library (not a record: Cowork can't delete files). Record the task folder and the connector separately | A4 | |
| 7 | A workbench question renders as one native single-select dialog (five options in order, "Describe another option", **Skip**), one at a time; Skip comes back as no answer | A5 | |
| 8 | A Workspace with the library as a reference can be shared and referenced from Cowork | A6 | |
| 9 | An admin confirms which MCP servers are allowed; one test connector call works | A7 | |
| 10 | The **Code** tab is available; Cowork can or can't run `scripts/workbench.py validate --root <record>` on the record's files | A8 | |
| 11 | Cowork can or can't render Mermaid to PNG | A9 | |
| 12 | The workbench owner decides on an icon package with brand and legal guidance | A10 | |
| 13 | Copilot CLI: `install-skills.py --target personal`, `/skills reload`, `/skills list` shows thirteen `arch-*` skills | CLI | |
| 14 | Keep Git as the source of truth for the skills and back up the OneDrive skills folder | A1 | |
| 15 | Output-only: input remains unchanged and the summary stays pending. Otherwise verify the declared mode, actual review report and handoff. For a normal PC handoff check import and summary only; a distinct human decision is required for CP8 | A4, A8 | |
| 16 | A question with two options shows only Yes and No (plus free text and **Skip**); a source's title and address appear right before its card | A5 | |
