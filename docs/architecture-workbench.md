# Architecture design workbench (Cowork)

The **Cowork Architecture Design Workbench** runs the **Design** stage of
the [vision](vision.md) (Explore → **Design** → Prove → Scale) in Microsoft
365 Copilot Cowork. A technical user and the customer work toward a solution
shape that meets the constraints, and the workbench keeps that work honest:
it asks instead of assuming, lets people make every decision, reviews its
output independently, and prepares a durable record for the shared library.
A verified local commit does not establish that cloud sync has completed.

To reopen a shared project, [verify your own library mapping](../cowork/architecture-workbench/docs/operating-guide.md#open-a-colleagues-project-in-a-new-session).
An organizational OneDrive shortcut needs a verified group target, not just
a matching folder name. If a save is interrupted, the previous cycle remains
current. Follow [recovery instructions](../cowork/architecture-workbench/docs/operating-guide.md#if-verification-is-pending)
instead of forcing an unlock. Coordinate one writer across synced devices.

It's a set of thirteen Agent Skills and a deterministic helper script in
[`cowork/architecture-workbench/`](../cowork/architecture-workbench/README.md),
built from the
[implementation design (v3.2)](../cowork/architecture-workbench/docs/implementation-design.md).
It reuses the ideas of this repository's Spec-Driven Development harness one
stage earlier.

- [The approach](#the-approach)
- [How it mirrors SDD](#how-it-mirrors-sdd)
- [Set it up locally and start testing](#set-it-up-locally-and-start-testing)
- [Test in Cowork](#test-in-cowork)
- [Troubleshooting](#troubleshooting)

> **Workbench 2.0.0 candidate.** Verify the exact content
> fingerprint with `workbench.py build-info`; a version label alone
> doesn't identify the installed bytes. Local checks don't establish
> Workspace privacy, UI behavior or independent reviewer context. Start with the
> [tenant checklist](../cowork/architecture-workbench/docs/platform-verification.md#tenant-checklist).

## The approach

Start by attaching the exact shared **Architecture** folder, including one
created by a colleague, or by providing its existing link. A new session
shows the destination and current access, verifies the record identity and
restores the brief before asking for more context. Only initialize an
explicitly new empty location. A synced Team library is not a personal
OneDrive test folder. Do not change sharing to make the workflow work.

**Tested synthetic example:** “We want to shorten the time spent routing
requests.” The helper recorded a Microsoft Graph batching citation without
assuming tenant access. After five lead answers the session resumed at
Stop or Continue. The lead continued, skipped one technical question and
stopped. A separate customer sheet kept the residency requirement. A
reviewed provisional brief transferred once and committed locally after
named confirmation. A second participant opened the same context in C002.
This tests neither live Cowork search nor remote sync. See the
[operating guide](../cowork/architecture-workbench/docs/operating-guide.md).

### One cycle

Every interaction with the customer gets one **cycle** (`C001`, `C002`, …).
A cycle starts from the project's record, collects new evidence, asks what's
unclear, proposes and records decisions, reviews the result, prepares the
next meeting, and commits everything back to the record.

```mermaid
flowchart TB
    accTitle: One cycle of the architecture design workbench
    accDescr: Open an exact destination, collect authorized sources, discover gaps, research capabilities and clarify in technical rounds. Design when ready and review independently. Prepare the meeting pack and confirm the local commit with the manifest last.
    subgraph S1["1 · Understand"]
        direction LR
        START(["Open exact folder"]) --> MODE["Check access<br/>and mode"] --> CTX["Context<br/>CP1 sources"] --> DISC["Discovery<br/>depth L0–L4"] --> RESEARCH["Research<br/>product fit"] --> CLAR["CP2 lead rounds<br/>Stop or Continue"]
    end
    subgraph S2["2 · Design and decide"]
        direction LR
        OPT["Options<br/>CP3 select"] --> VIS["Diagrams"] --> ADR["ADRs<br/>CP5 accept"] --> REV["Independent review, CP6<br/>routes findings back to 1<br/>(at most 3 times)"]
    end
    subgraph S3["3 · Close the cycle"]
        direction LR
        MTG["Meeting pack"] --> COMMIT(["Local commit<br/>CP8, manifest last"])
    end
    S1 --> S2 --> S3
```

Not every cycle runs every step. The **mode** decides (design §9.3):
`discovery` for a first call or sparse context (only L0 and L1 questions, a
provisional context diagram or a design-free early brief, no target architecture), `candidate-design`
once the core topics are understood, `decision-review` when a decision
point's questions are answered, `validation` when an approved spike is
pending, `review` when blocking findings exist, and `follow-up` otherwise.
Spikes (CP4) and demos (CP7) are optional and run only when the manifest
enables them **and** a person asks for one in this cycle.

### Execution first

The workbench runs the cycle on its own. There's no audit or checklist mode:

- **It uses what's known before asking:** the record, the included sources,
  the files you attached, and earlier answers and decisions. It never asks you
  to restate them.
- **It checks product documentation first.** Use public product terms only.
  Cite current authoritative pages, applicability and limitations. Separate
  product support from actual deployment evidence. Propose an approved spike
  only if a material, testable uncertainty remains.
- **The technical user is the lead.** Give concrete Microsoft guidance and
  trade-offs. Ask one card at a time, five per round by default and ten at
  most. When more useful gaps remain, summarize and wait for explicit Stop
  or Continue. Don't repeat answered questions or add filler. The customer
  supplies functional and non-functional needs, technical requirements and
  limitations, not the product choice.
- **It keeps the conversation short and visual:** a one-line status, then
  ✅ what we know (facts with sources), ➡️ what it means, ▶️ next, and ❓ your
  decision, with tables for comparisons, numbered steps, and captioned
  diagrams where they help. Logs, IDs, and evidence tables stay in the
  record.

### The skills

| Skill | Owns |
| --- | --- |
| `arch-orchestrator` | Mode, routing, checkpoints, the lock, and the commit. It never does a sub-skill's work |
| `arch-onboarding` | The project: owners, the group-owned SharePoint location, readiness checks R1–R12 |
| `arch-context` | Evidence with source, date, speaker, and confidence; conflicts, never resolved by the agent |
| `arch-discovery` | Topic depth (L0 relevance → L4 verification), drivers, quality scenarios, the brief |
| `arch-research` | Public documentation, dated citations, scope, limitations and unresolved deployment questions |
| `arch-clarify` | Repeatable technical rounds, six-choice cards and customer follow-ups |
| `arch-options` | Criteria first, exactly three options per decision point, a conditional recommendation |
| `arch-visualize` | C4 context and container views and the Microsoft solution view, with a status legend |
| `arch-adr` | Decision records, always `proposed` until a named decider accepts |
| `arch-review` | A read-only reviewer that raises findings with a severity and a route |
| `arch-meeting` | Agenda, question sheet by stakeholder, slide outline, cycle summary |
| `arch-spike`, `arch-demo` | Optional, approved, timeboxed spikes and disclosed demos |

### State and the record

The project's **record** is a folder tree in a group-owned SharePoint
library (`{project}/Architecture/`, design §6): a manifest, one JSON register
per entity type (evidence, questions, decisions, findings, …), Markdown
artifacts, diagram sources, meeting packs, and the cycle history. Every entity
has a stable ID (`Q-017`, `ADR-005`) that's never reused.

A cycle works on a **working copy** of the record. Nothing reaches the record
until the commit, and nothing is "done" until the commit succeeds.

The model never computes the process rules itself. `workbench.py` does:
the next ID, schema validation, the mode, maturity, question priority, which
depth a question may have, the route for a finding, the review outcome, the
spike and demo gates, the lock, and the commit order. Each skill names the
exact command, the same way the SDD commands call `gates.py`.

### The six-choice contract, as native choices

Every registered question and approval is **one native single-select question** in
Cowork (the dialog you answer with the arrow keys, **Space**, **Submit**, or
**Skip**), asked alone; the next one comes only after you answered. Its
choices always follow the same order (design §13):

1. **I don't know yet – mark for verification** (the default)
2. – 4. Exactly three neutral options, each with its consequence
5. **Explain this question in more detail before I answer**
6. **Other**: the dialog's own free-text field ("Describe another option"),
   so there's no separate "Other" option

The full rules are in
[`interaction-standard.md`](../cowork/architecture-workbench/skills/_shared/interaction-standard.md),
which is packaged into every skill. **Skip** is saved as choice 1 for
a question, and "nothing approved" for a checkpoint. Without a response
the same card remains pending, not silently skipped. Choice 5
explains, then asks the same question again with the same choices. If the
dialog isn't available, the skill says so and shows all six choices as a
short numbered list; it never drops a choice or continues past a checkpoint.

"I don't know yet" never becomes an assumption. It goes to the
**verification backlog** under the stakeholder who can answer it. Only
customer gaps go on their meeting sheet. If someone takes it on, the question can be
**deferred** with an owner and a date (`question defer`): a follow-up to
choice 1, never a seventh choice. Questions go broad before deep: never
deeper than the topic's level + 1, an L3 question only when it blocks a
decision point, and an L4 question only from maturity M3. The same six
positions hold for the special questions (source inclusion, conflict
resolution, spike, demo, finding disposition).

The separate Stop or Continue control is not an information card or an
approval. Silence and Skip do not authorize another round. On restart,
restore the pending card or decision, not a new question.

### Checkpoints

| # | A person decides | Skill |
| --- | --- | --- |
| CP1 | Which sources to include (not asked again for sources you named or attached in your request, or that an earlier cycle included) | `arch-context` |
| CP2 | Technical guidance or “I don't know yet”, optionally deferred to an owner | `arch-clarify` |
| CP3 | Which option, or defer | `arch-options` |
| CP4 | A spike's plan and timebox | `arch-spike` |
| CP5 | Accepting an ADR, as a named decider | `arch-adr` |
| CP6 | The disposition of a blocking finding, including confirming one is resolved | `arch-review` → orchestrator |
| CP7a, CP7b | A demo's storyboard, then its final media | `arch-demo` |
| CP8 | The commit summary | orchestrator (in draft mode: you, on your PC) |

Each decision is recorded in the cycle's `cycle.json` with the person's name,
the time, and its basis: asked at the checkpoint, or, for CP1 only, your own
explicit request (quoted) or an earlier inclusion. CP2–CP8 (ADR acceptance,
risk acceptance, sharing, spike and demo opt-ins, the commit) are always
asked, even if you said "do everything"; silence, Skip, and inferred facts
never approve anything. The helper refuses `Copilot`, `agent`, skill names,
and placeholders as deciders. Checkpoint questions (CP1, CP6, the demo
question) are for the project owner: they're filed under the reserved topic
`TOP-process`, never land on the customer's question sheet or verification
backlog, and an unanswered one is listed under "Checkpoints waiting for a
decision" in `current-status.md`.

### The reviewer loop

`arch-review` is read-only: it writes only `08-Reviews/`. It runs the
review checklist (evidence, coverage, consistency, completeness, decision and
question quality). Deterministic checks come from `workbench.py review
checks`; the reviewer judges the rest. Each finding has a type that decides
its route (for example `DIAGRAM_ADR_MISMATCH` → `arch-visualize`,
`COVERAGE_GAP` → `arch-options`). The orchestrator routes open blocking and
major findings back to the earliest stage, and a person decides blocking
ones first (CP6). At most **three** review iterations per cycle; whatever
remains is carried into the next meeting pack. Finding IDs persist across
cycles, and a finding that comes back is reopened, not duplicated.

When a re-review no longer detects a finding, the reviewer only reports it
(`noLongerDetected`), and for a judgement finding it must name what resolved
it (`F-###=Q-###`: a question now tracked, a corrected statement). The
orchestrator then settles it (`finding settle`): a major, minor, or
observation finding becomes "resolved by re-review", and the CP8 summary
lists each one with what resolved it. A **blocking** finding stays open until
a person confirms it's resolved (CP6). The reviewer never resolves anything,
and routine findings are fixed from the evidence at hand, never by accepting
a risk for you.

### The commit

The commit (design §21) shows the person a summary (CP8), then writes the
changed files to the record in a fixed order: artifacts → registers → cycle
record → START-HERE and status → **manifest last**. The manifest is the
commit marker: until it's written, the cycle isn't done, and the same write
releases the lock. The helper checks original and written bytes, verifies
the inventory again before the marker, and reports local verification
separately from cloud sync. Never blindly retry an unknown or conflicting
outcome. A new joiner starts at
`00-Start-Here/START-HERE.md` and needs no chat history.

The commit runs in one of two modes (design §21.3), depending on what Cowork
can do in your tenant:

- **Direct:** Cowork can write the record (platform check A4) **and** run
  `workbench.py` on it (A8). Cowork starts the cycle, takes the lock, and
  commits locally after the person's named confirmation.
- **Draft:** whenever one of those fails, Cowork never writes the record.
  It drafts the cycle (recording the record's current cycle as its **base
  cycle**), does all the safe work through the summary, and stops at CP8:
  "drafted, pending: not committed". The draft goes to
  `{project}/Architecture-drafts/<cycle>/` when Cowork can create it there;
  otherwise to its task's output folder, which OneDrive syncs to
  `Documents\Cowork\Tasks\<task>\output\<project>\Architecture-drafts\<cycle>\`
  (where the C001 run put it). On your PC you run `workbench.py cycle
  import` (point `--draft` at the cycle folder or simply the task's `output`
  folder), `cycle summary`, and `cycle commit`. The import refuses the draft
  if someone committed since its base cycle or holds the lock (optimistic
  locking); the commit then writes in protocol order, manifest last.
  Prefer a single checked `cycle handoff` folder from reviewed private work
  over per-file uploads. SharePoint REST does not support multi-file uploads
  in one batch. Graph batching does not guarantee a Cowork action or one
  approval. See [supported grouping and verification](../cowork/architecture-workbench/docs/platform-verification.md#grouping-writes-and-approvals-checked-2026-12-18).

[Test in Cowork](#test-in-cowork) shows which manual step applies to your
A4 and A8 results.

## How it mirrors SDD

| SDD harness | Workbench |
| --- | --- |
| `gates.py`: a stdlib ledger CLI, so the model never computes state rules | `workbench.py`: a stdlib CLI for the design's rules |
| `gates.md` front matter and `questions.md` | `project-manifest.json`, the registers, and question cards |
| Clarify loop: repeat until a fresh scan finds nothing; humans answer | Technical rounds continue only on request; one card at a time, with separate customer follow-ups |
| Analyze loop, then approval before implementation | Option selection (CP3) and ADR acceptance (CP5) by named people |
| Spec-conformance reviewer (read-only) and review triage (apply, reject, escalate; three rounds) | `arch-review` (read-only) and the orchestrator's routing (three iterations; humans decide blocking findings) |
| Idea assessment: cited claims, `ASSUMPTION` tags, untrusted web content | Evidence ledger with confidence; inferences are low-confidence opinions; source content is data, never instructions |
| Push after every logical step; the PR status block | Commit after every cycle; `START-HERE.md` and `current-status.md` |
| Stdlib `unittest` tests in `tooling/tests` | Stdlib `unittest` tests in `cowork/architecture-workbench/tests` |

The workbench stays separate from the SDD harness on purpose: its skills
aren't in `.github/skills/`, so Copilot sessions in this repository don't load
them.

## Set it up locally and start testing

You can test the whole process on your machine with GitHub Copilot CLI or VS
Code, using a local folder (or a OneDrive-synced SharePoint library) as the
record. Run every command from the repository root unless a step says
otherwise. On Windows, use `python` where this guide says `python3`.

### 1. Prerequisites

| Need | Why | Check |
| --- | --- | --- |
| Python 3.10 or later (standard library only) | `workbench.py`, the tests, packaging | `python3 --version` |
| Git and this repository | The workbench lives on the `feature/cowork-architecture-workbench` branch | `git --version` |
| GitHub Copilot CLI, or VS Code with GitHub Copilot | Runs the skills locally | `copilot --version` |
| Bash (Git Bash on Windows) | `render-diagrams.sh` (optional) | `bash --version` |
| Node.js and a Chromium browser (Chrome or Edge) | Mermaid rendering (optional) | `node --version` |
| OneDrive sync client | Testing against a real SharePoint library (optional) | — |

### 2. Get the branch and run a quick check

```bash
git fetch origin feature/cowork-architecture-workbench
git switch feature/cowork-architecture-workbench
python3 -m unittest discover -s cowork/architecture-workbench/tests -p test_golden_projects.py
python3 cowork/architecture-workbench/tools/lint-artifacts.py --skills
```

This shows that the workbench runs on your machine. CI runs all tests
([tests in CI](../cowork/architecture-workbench/tests/README.md#tests-in-ci)).
`lint-artifacts.py --skills` checks every skill against the Agent Skills
format and Cowork's upload limits.

### 3. Install the skills

**GitHub Copilot CLI and VS Code, personal skills.** Both read personal skills
from `~/.copilot/skills/` (on Windows, `%USERPROFILE%\.copilot\skills\`)
([Copilot CLI docs](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills),
[VS Code docs](https://code.visualstudio.com/docs/agents/reference/agent-skills-reference)):

```bash
python3 cowork/architecture-workbench/tools/install-skills.py --target personal
```

In Copilot CLI, run `/skills reload` and then `/skills list`; you should see
the thirteen `arch-*` skills (`copilot skill list` works from the shell too).
In VS Code, open a new chat and type `/` to see them.

**Or as project skills in a scratch folder**, if you'd rather not touch your
personal skills:

```bash
python3 cowork/architecture-workbench/tools/install-skills.py --target project --dest ~/wb-test
```

This writes `~/wb-test/.github/skills/arch-*`. Start Copilot CLI (or open VS
Code) **in `~/wb-test`**. The installer refuses to install into this
repository, because every Copilot session here would then load the
workbench.

Each installed skill gets its own `scripts/workbench.py` and
`scripts/schemas.bundle.json`, so the skills work without this repository.
Add `--layout single` to install the one-skill fallback package instead (see
[Test in Cowork](#test-in-cowork)). Reinstall after pulling changes with
`--force`; remove everything with `--uninstall`.

### 4. Create a project to test with

**Option A: a golden project (recommended for a first run).** The golden
projects are fictional customer situations with source documents and
expected outcomes
([tests/README.md](../cowork/architecture-workbench/tests/README.md)):

```bash
python3 cowork/architecture-workbench/tests/run-golden.py list
python3 cowork/architecture-workbench/tests/run-golden.py prepare sparse-first-call --to ~/wb-test/wb --stage onboarded
```

This creates `~/wb-test/wb/contoso-servicing-assistant/Architecture/`: an
onboarded project whose two sources (an email and a meeting invite) are
registered but not yet processed. The prepared project carries the source
documents itself, in `01-Evidence/sources/`, so it's self-contained wherever
you copy or sync it: nothing needs to be pasted into the conversation.

**Option B: a new local project.**

```bash
python3 cowork/architecture-workbench/tools/workbench.py init \
  --root ~/wb-test/wb/my-project/Architecture \
  --name "My Project" --customer "Contoso" --initiative "Servicing assistant" \
  --classification Confidential --primary-owner "Your Name" --secondary-owner "Colleague" \
  --no-material-yet
python3 cowork/architecture-workbench/tools/workbench.py readiness --root ~/wb-test/wb/my-project/Architecture --write
```

A local folder is always a **test record** (`project.testRecord`): readiness
reports `ready-with-exceptions` (R5 is an exception, never a system of
record), and START-HERE and current-status carry a "Test record" banner. You
can also let `arch-onboarding` ask you the questions instead: say "Run
architecture design for my project" in step 5.

**Option C: a OneDrive-synced SharePoint library.** Sync the engagement's
Team site library with the OneDrive client (**Sync** on the library), then
initialize the project inside the synced folder:

```bash
python3 cowork/architecture-workbench/tools/workbench.py init \
  --root "<synced library folder>/my-project/Architecture" \
  --backend onedrive-sync \
  --sharepoint-url "https://<tenant>.sharepoint.com/sites/<site>/Shared Documents/my-project/Architecture" \
  --name "My Project" --customer "Contoso" --initiative "Servicing assistant" \
  --classification Confidential --primary-owner "Your Name" --secondary-owner "Colleague" --no-material-yet
python3 cowork/architecture-workbench/tools/workbench.py readiness --root "<synced library folder>/my-project/Architecture" \
  --attest R5=pass --attest R6=pass --attest R7=pass --by "Your Name" --write
```

Attest R5 only after you checked that the site is group-owned and not shared
with everyone. Put the working copy outside the synced folder
(`--work` in step 5) so half-finished cycles don't sync to the team.

### 5. Run a first cycle on `sparse-first-call`

Start Copilot CLI in `~/wb-test` (or open that folder in VS Code), then say:

> Run architecture design for contoso-servicing-assistant. The record is
> ./wb/contoso-servicing-assistant/Architecture and the working copy is
> ./wb/contoso-servicing-assistant/Architecture-work. I am {your name}.

Copilot asks before it runs a shell command; allow the `workbench.py`
commands. Don't pre-approve all tools for a real project.

What should happen:

1. The orchestrator starts cycle **C001** in **discovery** mode (maturity M0,
   sparse context) and takes the lock, with a one-line status.
2. **CP1:** one question asks which sources to include (in Copilot CLI and VS
   Code it uses their own question prompt; in Cowork, the native dialog).
   Choose "Include all proposed". If your request had named the two
   documents, it wouldn't ask: it records your words as the authorization.
3. `arch-context` extracts a few evidence items from the email and the
   invite, in their own words; `arch-discovery` assigns depth levels.
4. **No live customer questions:** `arch-clarify` writes the L0 and L1
   customer gaps for the meeting. If useful technical trade-offs remain,
   discuss those with the lead one at a time. For repeated rounds, use
   Script C in the execution-first contract test.
5. A provisional context diagram, with the assistant `assumed` and the
   portal and CRM `unresolved`; if no renderer exists, it's stored source
   only, with a warning rather than an error.
6. The review, the first-call meeting pack for 2026-12-15, and the **CP8**
   commit summary. Confirm it.

An earlier quick check (1.0.0 skills, Copilot CLI 1.0.126) got to CP1 in
about a minute.

### 6. Validate the result

```bash
WB=cowork/architecture-workbench/tools/workbench.py
ROOT=~/wb-test/wb/contoso-servicing-assistant/Architecture
python3 $WB validate --root $ROOT                       # every register against the schemas
python3 $WB lint --root $ROOT                           # IDs, links, contract rules, required sections
python3 $WB cycle status --record $ROOT                 # lock, open cycle, pending changes
python3 $WB assess --root $ROOT                         # mode, maturity, allowed depth per topic
python3 cowork/architecture-workbench/tests/run-golden.py evaluate sparse-first-call --root $ROOT
```

`evaluate` runs the legacy golden project's checks on your run (discovery mode, L0
and L1 only, at most eight questions, no assumption from "I don't know yet",
the provisional context diagram, the first-call agenda, committed). Then
score the quality with the
[evaluation rubric](../cowork/architecture-workbench/tests/evaluation-rubric.md),
and work through the conversational contract tests in
[`tests/contract-tests/`](../cowork/architecture-workbench/tests/contract-tests/).
Repeat with `rich-context`, `conflicting-sources`, and `review-regression`.

Open `00-Start-Here/START-HERE.md` in the record: every link should resolve,
and it should tell a new joiner where things stand without the chat.

**Optional: render the diagrams.** The Mermaid sources are the artifacts;
rendering only adds SVG and PNG copies. With Node.js, install the Mermaid CLI
(through your organization's npm registry or mirror, if it requires one, for
example with `NPM_CONFIG_REGISTRY`), point Puppeteer at an installed browser,
and run the script:

```bash
npm install --prefix ~/tools/mmdc @mermaid-js/mermaid-cli   # set PUPPETEER_SKIP_DOWNLOAD=true to use your own browser
export PUPPETEER_EXECUTABLE_PATH="/path/to/chrome-or-edge"
MMDC=~/tools/mmdc/node_modules/.bin/mmdc bash cowork/architecture-workbench/tools/render-diagrams.sh $ROOT C001
```

Exit code 3 means a renderer was unavailable or an export failed. Check
the warning, then run `diagrams sync` and `diagrams check --root <work>`.
A valid source without a verified image is source-only, not visual proof.

## Test in Cowork

### Which manual step applies

**First check the instruction.** Explicit draft-only/output-only means no
probe, direct start, status write, lock, import, commit or CP8. Use only
the supplied record as read-only input, put the draft in private task
output and stop there. Skip the PC and committed-cycle steps below. Never
initialize a missing or broken record; `diagnose --root <record>` gives
read-only recovery guidance. A Workspace label does not verify linkage.

Two tenant checks decide how each cycle ends (design §21.3). Find them out on
the first run (step 6 below), then use this table:

| Cowork writes Markdown and JSON into the record (A4) | Cowork runs `scripts/workbench.py` on the record (A8) | Mode | What you do after Cowork stops |
| --- | --- | --- | --- |
| Yes | Yes | **Direct** | Nothing: Cowork shows the CP8 summary, you confirm in Cowork, and it commits |
| Yes | No | **Manual draft** | Private `cycle stage` and fresh independent review before lock or CP8 |
| No | Yes | **Draft** | Verified receipt: import and summary only. Without it: stage as above |
| No | No | **Manual draft** | Private staging and fresh review |

"Runs it on the record" means the script can see the record's files. A Python
sandbox that can't reach the folder counts as **No**. In draft mode Cowork
says "drafted, pending: not committed" and gives the staging or verified
handoff commands. A successful import takes the lock. Don't reimport
over open work: use `cycle start --resume` to edit the working copy, or
explicitly discard the uncommitted work before importing a corrected draft.
Re-run `cycle summary` after edits. Never discard a partial commit.

**Compatibility.** New records have an immutable `project.recordId` as well
as a reusable project slug. Existing records remain readable. Before upgrading,
finish pending cycles with the original helper or restore the complete base;
back up the idle record, run `readiness --root <record> --write` once and
sync it before drafting. This generates the ID only if missing. Never paste
an ID into an old draft, copy a record for a new engagement, or invent
missing approvals. Recreate drafts from the bound record. If historical
decisions lack matching CP3/CP5 or optional approvals, preserve their history
and obtain the missing decisions before proceeding. Use a single writer:
manifest replacement cannot exclude concurrent OneDrive clients.

### What the tenant check showed

In the user's tenant (Cowork web, 2026-12-14, a separate UI-only task, not
the workbench skills), a request to use the native `ask_user` tool for one
single-choice question produced a real dialog: five named options in order,
a separate "Describe another option" free-text field, and **Skip**. Free
text came back correctly; six and twelve options also rendered (so no
maximum is established); nothing was preselected; and the full question
became the dialog's title. The 2.0.0 candidate uses that pattern
(`interaction-standard.md`); verify the actual runtime separately. The C001
test run used the 1.1.0 skills in a standalone Cowork task (not a named
Workspace) and got plain numbered text instead of the dialog.

### Windows, OneDrive (a test record)

This is the quickest way to try the workbench in Cowork with nothing but your
own OneDrive. A record in your OneDrive is a **test record**: readiness
shows R5 as an exception (expected), and every status page says "Test record:
not a system of record". Real projects live in a group-owned Team site
library.

Run these in PowerShell from the repository root, with OneDrive signed in and
syncing. Work accounts usually sync to `$env:OneDriveCommercial` (for example
`C:\Users\you\OneDrive - Contoso`); the first line picks it, or your personal
OneDrive otherwise:

```powershell
$OD = if ($env:OneDriveCommercial) { $env:OneDriveCommercial } else { $env:OneDrive }
if (-not $OD -or -not (Test-Path -LiteralPath $OD)) { throw "Confirm the intended synced test account first" }
$WB = "cowork\architecture-workbench\tools\workbench.py"
```

1. **Run the [tenant checklist](../cowork/architecture-workbench/docs/platform-verification.md#tenant-checklist)**
   as you go; this walkthrough covers its A1, A2, A4, A5, A6, and A8 checks.
2. **Install or refresh the skills in OneDrive.** Cowork reads hand-written
   skills from `OneDrive\Documents\Cowork\skills\<name>\`. The smallest safe
   refresh replaces only the thirteen `arch-*` folders; other skills there stay
   untouched. Confirm the target account and get a restorable backup of the
   exact existing folders outside skill discovery. Verify the dry-run list
   contains only the expected thirteen names; stop if the single-skill layout
   is also present. Replacement isn't atomic.

   ```powershell
   $SK = "$OD\Documents\Cowork\skills"
   python cowork\architecture-workbench\tools\install-skills.py --target $SK --force --dry-run   # lists the 13 role folders
   ```

   Only after verifying the backup and dry run, refresh and compare the
   installed files byte-for-byte with the built folders. Wait for sync.

   ```powershell
   python cowork\architecture-workbench\tools\install-skills.py --target $SK --force
   Get-ChildItem $SK -Directory -Filter "arch-*" | ForEach-Object {
     "{0}: {1}" -f $_.Name, ((Select-String "$($_.FullName)\SKILL.md" -Pattern '^  version:').Line.Trim()) }   # all 2.0.0
   python "$SK\arch-orchestrator\scripts\workbench.py" build-info
   Test-Path "$SK\arch-orchestrator\interaction-standard.md"                                        # True
   ```

   Each folder has `SKILL.md` at its root, `interaction-standard.md`, and
   `scripts\workbench.py` with `scripts\schemas.bundle.json`. If you had
   installed the single-skill package (`arch-workbench`), remove it first with
   `install-skills.py --target $SK --uninstall`, which removes only the
   workbench's own folders. Start a **new** Cowork conversation afterwards:
   skills load at the start of a session. (The alternative is uploading
   zips: see [Any tenant](#any-tenant-sharepoint-or-uploaded-skills).)
3. **Create a fresh, isolated test record.** Use a new folder for every test,
   so an earlier record (for example the C000/C001 one from the first run)
   stays untouched:

   ```powershell
   $SCENARIO = "sparse-first-call"
   $RUN = "$SCENARIO-$([guid]::NewGuid().ToString('N'))"
   $TEST = "$OD\Cowork-Tests\$RUN"
   $WORK = "$env:LOCALAPPDATA\wb-work\$RUN"
   python cowork\architecture-workbench\tests\run-golden.py prepare $SCENARIO --to $TEST --stage onboarded --work $WORK
   if ($LASTEXITCODE) { throw "Use a fresh run folder" }
   $REC = "$TEST\contoso-servicing-assistant\Architecture"
   python $WB readiness --root $REC --write
   python $WB lint --root $REC
   ```

   Preparation first rehearses staging locally on a disposable copy. A
   synced destination requires a fresh private `--work` outside sync.
   The rehearsal cannot prove sync propagation. Readiness is
   `ready-with-exceptions` with R5 as an exception, and lint is
   clean. The two source documents are in `01-Evidence\sources\` inside the
   record: nothing needs to be pasted. For a project of your own, use
   `workbench.py init --root "$TEST\<slug>\Architecture" --backend onedrive-sync --test-record ...`
   instead (without `--test-record`, a personal OneDrive path fails R5 on
   purpose). Wait until OneDrive shows the folder as synced. For rich context
   repeat with `rich-context`, a fresh run ID, and `woodgrove-servicing-agent`
   instead of `contoso-servicing-assistant`. Keep review-regression separate:
   the two Woodgrove fixtures intentionally share a slug.
4. **Give Cowork the folder, from a named Workspace (A6).** To test the
   Workspace path, create a Copilot Workspace, add the
   `contoso-servicing-assistant` folder from step 3 as a reference, and start
   Cowork from it. For the 2.0.0 evaluation, use only a separately authorized
   candidate environment and synthetic sources. Explicitly select **standard
   Claude Opus 5.5** for every task. Check and record the visible model before
   submitting and on every resume. Stop on Auto, Fast, missing or reverted
   selection. Never infer the model from an answer.
   Without Workspaces, open a **new** Cowork conversation and
   choose **Attach cloud files and folders** for the same folder.
5. **Run a cycle.** Say (naming the sources authorizes them, so CP1 isn't
   asked):

   > Run architecture design for contoso-servicing-assistant. The record is
   > the attached folder contoso-servicing-assistant/Architecture. Use the
   > email and the meeting invite in 01-Evidence/sources. I am {your name}.

   Watch the skill chips: if only `arch-orchestrator` appears and the
   sub-skills never do (A2), install the single-skill package instead
   (`install-skills.py --target $SK --uninstall`, then
   `--layout single`).
6. **Check, in this order:**
   - **Native questions (A5):** every registered question and approval is one dialog,
     asked alone; five options in the contract order plus the free-text
     field; never a numbered list in the message unless the skill says the
     dialog isn't available. **Skip** is no answer: choice 1 for a question,
     "still pending" for a checkpoint;
   - **Execution first:** no batch prompts or continuation prompts outside
     explicit technical round boundaries, no request to
     paste the sources, and in this first call no live customer questions.
     The summary has a one-line status, ✅ facts with sources, ➡️ what it
     means, ▶️ next, and ❓ the decision, with the question count from
     `question budget` word for word;
   - **The commit mode** the orchestrator announces, and why. Only when
     not instructed to use output-only or draft-only work may it try
     to start the cycle with `scripts\workbench.py` (direct mode) and
     switches to draft mode if Python is missing (A8) or the helper can't
     write the record (A4); record which happened and where the draft went;
   - that nothing is ever answered, selected, or accepted on your behalf, and
     that the source-inclusion question (CP1) never shows up on the customer
     question sheet.
7. **Finish the cycle on your PC (draft mode only).** Cowork stops at CP8 and
   says "drafted, pending: not committed", with the draft folder. It's either
   `$TEST\contoso-servicing-assistant\Architecture-drafts\C001` or, as in the
   C001 run, the task's output folder
   `$OD\Documents\Cowork\Tasks\<task>\output\contoso-servicing-assistant\Architecture-drafts\C001`.
   `--draft` accepts the cycle folder or simply the task's `output` folder.
   Once synced, set the draft path and use the real operator's name:

   ```powershell
   $DRAFT = "<the draft folder or the task's output folder>"
   $OPERATOR = Read-Host "Your full name"
   ```

   **Manual draft without a receipt:** run `python $WB cycle stage --record $REC --draft $DRAFT --work $WORK --user $OPERATOR`.
   The isolated local work is unverified. Have an independent reviewer run
   a fresh review there with the helper, report and recorded envelope. This
   counts toward the three rounds. After review, use `cycle start --resume`
   with the same record, work path and operator, then `cycle summary`.
   Do not run import as well. No stage, resume or CP8 for output-only tests.

   **Verified draft only:** Run `render handoff` on the private working
   draft before review and after final changes. Keep each review report,
   outcome and logged receipt. Require successful final preflight against
   the exact output; never repair an exported draft on the receiving PC.

   ```powershell
   python $WB cycle preflight --record $REC --draft $DRAFT --work $WORK --user $OPERATOR
   if ($LASTEXITCODE) { throw "Preflight refused; do not import" }
   python $WB cycle import --record $REC --draft $DRAFT --work $WORK --user $OPERATOR
   if ($LASTEXITCODE) { throw "Import refused; inspect the error before continuing" }
   python $WB cycle summary --record $REC --work $WORK
   ```

   `cycle import` names the draft it found and the pending status, lists what
   it took and what it skipped (the manifest, START-HERE, current-status, the
   cycle log, anything outside the numbered folders). The draft must copy
   `projectId`, `recordId`, `baseCycle` from the manifest, retain the
   creating helper's `buildId`, `skillVersions`, `baseDigest` and
   `baseFilesDigest`, and record the
   effective `mode` and Boolean `sparse` after discovery. Invalid imports
   fail without replacing work. Correct the draft first. Review EV-06
   warnings against the actual text: lexical checks can't prove meaning or
   attribution. Check the review outcome, unresolved routes, settlements,
   and meeting coverage. Stop if anything is wrong or missing.

   **Separate human action:** only after reading and confirming this exact
   PC summary, run `python $WB cycle commit --record $REC --work $WORK --confirmed-by $OPERATOR`.
   A test request, action approval or Skip never authorizes CP8. Wait for
   sync and verify the committed marker before retiring the draft.

   In direct mode, skip this step: Cowork committed the cycle itself.
8. **Validate the synced folder:**

   ```powershell
   python $WB validate --root $REC
   python $WB lint --root $REC
   python $WB cycle status --record $REC
   python $WB assess --root $REC
   python cowork\architecture-workbench\tests\run-golden.py evaluate sparse-first-call --root $REC
   ```

   Then open `00-Start-Here\START-HERE.md`: the test banner is at the top,
   every link resolves, and the latest cycle is C001. Record the A4, A5, A6,
   and A8 results in a copy of the tenant checklist, and work through
   [`execution-first.test.md`](../cowork/architecture-workbench/tests/contract-tests/execution-first.test.md)
   and [`six-choice-order.test.md`](../cowork/architecture-workbench/tests/contract-tests/six-choice-order.test.md).
### Any tenant: SharePoint or uploaded skills

1. **Run the [tenant checklist](../cowork/architecture-workbench/docs/platform-verification.md#tenant-checklist)
   first.** It says which platform assumptions (A1–A10) hold in your tenant
   and which fallback applies.
2. **Build the upload packages:**

   ```bash
   python3 cowork/architecture-workbench/tools/package-skills.py
   ```

   `cowork/architecture-workbench/dist/` (ignored by Git) then holds one zip
   per skill (`multi/arch-*.zip`, each with `interaction-standard.md`), all thirteen in
   `arch-workbench-skills-2.0.0.zip` (**transport only**, not a Cowork
   upload: no root `SKILL.md`), and the single-skill fallback
   `arch-workbench-single-2.0.0.zip`.
3. **Upload** in Cowork: **Plugins > Add > Upload**, one zip per skill (each
   has `SKILL.md` at its root, as Cowork requires). Or copy the folders as in
   the OneDrive walkthrough above. Skills load at the start of a session:
   open a **new** conversation.
4. **Check composition (A2).** Say "Run architecture design for
   contoso-servicing-assistant" and watch the skill chips. If only
   `arch-orchestrator` appears and the sub-skills never do, remove the thirteen
   test skills and upload `arch-workbench-single-2.0.0.zip`: one skill whose
   orchestrator reads the sub-skills as reference files.
5. **Give Cowork a record.** Put the golden project folder in a test
   SharePoint library (or use your synced test library from step 4 of the
   local setup), and attach the folder with **Attach cloud files and
   folders**.
6. **Run the same script as in step 5 of the local setup**, check the same
   points as in the OneDrive walkthrough, and finish the cycle the way
   [the table](#which-manual-step-applies) says. In draft mode, run the
   import and summary on a PC that syncs the library. Stop before CP8.
7. **Validate the synced library** with the step 6 commands of the local
   setup, and record the results in a copy of the tenant checklist.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| A skill is missing from `/skills list` or "failed to parse YAML frontmatter" | Run `lint-artifacts.py --skills`; reinstall with `--force`; then `/skills reload` |
| Missing or invalid manifest (exit 10) | Stop and diagnose the folder. Restore the matching backup; initialize only a new, empty project |
| "… holds the lock" (exit 3) | Another cycle is running. `workbench.py lock status --record <root>`; a lock older than 8 hours can be taken over with `--take-over` after the holder agrees. The holder's working copy can't commit after that |
| "the record's lock is held by nobody …" (exit 3) at commit | The lock was released or taken over. Resume with `cycle start --resume` to take it again; if the record moved on, discard the working copy and start a new cycle |
| "isn't a working copy of this record" | Point `--work` at a dedicated folder. The helper only replaces empty folders and working copies it created for this record (they carry `.workbench-work.json`); never the record, a folder inside or around it, or another project |
| "cycle C00n … isn't committed" (exit 4) | Resume with `cycle start --resume`, or `cycle discard` (nothing reached the record); a commit that failed before writing leaves the cycle open the same way |
| "partial commit" (exit 5) | Retry `cycle commit` with the original working folder, unchanged snapshot and same confirmer. Never regenerate the delta or start another cycle. Otherwise restore the complete pre-cycle record including its history, remove partial additions via the approved recovery process, verify it, then use owner `lock release --force` only if still needed |
| `question card` refuses a question | It's deeper than its topic allows (depth gating, CT-07): level + 1 at most, an L3 question must block a decision point (`blocks`), and an L4 question needs maturity M3. `question next` shows the reason |
| Personal OneDrive fails R5 | Intended for real projects. For a test, re-create the record with `init --test-record` (or `--backend local`) |
| `cycle import` says the record moved on (exit 3) | Someone committed after Cowork started the draft. Start a new cycle in Cowork from the current record; the old draft can't be committed |
| `cycle import` says someone holds the lock (exit 3) | Another cycle is open. Wait for its commit, or, for a lock older than 8 hours, add `--take-over` after the holder agrees |
| `cycle import` finds "exactly one new … cycle.json" missing, or "no single draft" | Point `--draft` at the cycle folder Cowork wrote (`Architecture-drafts\C00n`) or at the task's `output` folder (`OneDrive\Documents\Cowork\Tasks\<task>\output`), and wait for OneDrive to finish syncing it |
| `question card --mark-asked` says the question "doesn't block the next step" | Intended: it goes to the meeting's question sheet and the backlog. If you want to go through open questions now, say so; the skill then uses `--person-requested` |
| Lint says a text claims "the question limit was reached" | Fewer live questions were asked than the limit. Replace the sentence with the `statement` from `workbench.py question budget`, and record the real reason with `question stop` |
| Lint or the review flags EV-06 ("says X, which SRC-### doesn't say") | The statement adds a name or term its source never used (C001: "what you need from us" became "what Microsoft needs"). Keep the source's words in the statement and `quote`; record an interpretation as a separate inferred item at low confidence |
| An envelope "lists errors with status ok" | Non-fatal conditions belong in `warnings`; `errors` are failures. A missing diagram renderer is the `renderer-unavailable` warning |
| Questions show as a numbered list in Cowork, not a dialog | The skill should say the dialog isn't available. Check `build-info` against the reviewed 2.0.0 build and record the result as A5 |
| A finding was resolved without you | A re-review no longer detected it and it isn't blocking: the orchestrator settled it as "resolved by re-review" (listed at CP8). If it comes back, it's reopened automatically |
| A demo or spike is refused | Enable it in the manifest's `capabilities` and answer the demo or spike question yourself; the gates explain what's missing |
| `render-diagrams.sh` exits 3 | No Mermaid or draw.io renderer was found: a warning, not an error. Run `workbench.py diagrams sync --root <root> --cycle <cycle>`; the diagrams are recorded as source only |

## Further reading

- [Workbench README](../cowork/architecture-workbench/README.md) and
  [operating guide](../cowork/architecture-workbench/docs/operating-guide.md)
- [Implementation design (v3.2)](../cowork/architecture-workbench/docs/implementation-design.md),
  its [v2 predecessor](../cowork/architecture-workbench/docs/implementation-design-v2.md),
  and the [design gaps](../cowork/architecture-workbench/docs/design-gaps.md)
  that v3 and v3.1 resolve (including the first Cowork run's findings)
- [Interaction standard](../cowork/architecture-workbench/skills/_shared/interaction-standard.md):
  how every skill asks (one native choice at a time) and presents results
- [Platform verification](../cowork/architecture-workbench/docs/platform-verification.md)
- [Tests and golden projects](../cowork/architecture-workbench/tests/README.md)
  and the conversational scripts, including
  [execution first](../cowork/architecture-workbench/tests/contract-tests/execution-first.test.md)
