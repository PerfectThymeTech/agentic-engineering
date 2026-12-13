# Architecture design workbench (Cowork)

The **Cowork Architecture Design Workbench** runs the **Design** stage of
the [vision](vision.md) (Explore → **Design** → Prove → Scale) in Microsoft
365 Copilot Cowork. A technical user and the customer work toward a solution
shape that meets the constraints, and the workbench keeps that work honest:
it asks instead of assuming, lets people make every decision, reviews its
own output independently, and leaves a durable record in SharePoint after
every cycle.

It's a set of twelve Agent Skills and a deterministic helper script in
[`cowork/architecture-workbench/`](../cowork/architecture-workbench/README.md),
built from the
[implementation design (v3)](../cowork/architecture-workbench/docs/implementation-design.md).
It reuses the ideas of this repository's Spec-Driven Development harness one
stage earlier.

- [The approach](#the-approach)
- [How it mirrors SDD](#how-it-mirrors-sdd)
- [Set it up locally and start testing](#set-it-up-locally-and-start-testing)
- [Test in Cowork](#test-in-cowork)
- [Troubleshooting](#troubleshooting)

> **Status:** version 1.1.0, built from design v3, which resolves the 33
> gaps found in v2 ([design gaps](../cowork/architecture-workbench/docs/design-gaps.md)).
> Unit, contract, and golden-project tests pass locally, and Copilot CLI
> loads all twelve skills and runs a cycle up to the first checkpoint. Not
> yet run in a Cowork tenant: start with the
> [tenant checklist](../cowork/architecture-workbench/docs/platform-verification.md#tenant-checklist).

## The approach

### One cycle

Every interaction with the customer gets one **cycle** (`C001`, `C002`, …).
A cycle starts from the project's record, collects new evidence, asks what's
unclear, proposes and records decisions, reviews the result, prepares the
next meeting, and commits everything back to the record.

```mermaid
flowchart TB
    accTitle: One cycle of the architecture design workbench
    accDescr: Three stages run top to bottom. Understand - lock and pick the mode, collect context with source approval (CP1), assess depth, and clarify with six-choice questions (CP2). Design and decide - options (CP3), diagrams, ADRs (CP5), and an independent review that decides blocking findings with a person (CP6) and routes findings back to the first stage at most three times per cycle. Close - the meeting pack and the commit (CP8), with the manifest written last.
    subgraph S1["1 · Understand"]
        direction LR
        START(["Run architecture<br/>design for X"]) --> MODE["Lock and<br/>pick the mode"] --> CTX["Context<br/>CP1 sources"] --> DISC["Discovery<br/>depth L0–L4"] --> CLAR["Clarify<br/>CP2 six choices"]
    end
    subgraph S2["2 · Design and decide"]
        direction LR
        OPT["Options<br/>CP3 select"] --> VIS["Diagrams"] --> ADR["ADRs<br/>CP5 accept"] --> REV["Independent review, CP6<br/>routes findings back to 1<br/>(at most 3 times)"]
    end
    subgraph S3["3 · Close the cycle"]
        direction LR
        MTG["Meeting pack"] --> COMMIT(["Commit<br/>CP8, manifest last"])
    end
    S1 --> S2 --> S3
```

Not every cycle runs every step. The **mode** decides (design §9.3):
`discovery` for a first call or sparse context (only L0 and L1 questions, a
provisional context diagram, no target architecture), `candidate-design`
once the core topics are understood, `decision-review` when a decision
point's questions are answered, `validation` when an approved spike is
pending, `review` when blocking findings exist, and `follow-up` otherwise.
Spikes (CP4) and demos (CP7) are optional and run only when the manifest
enables them **and** a person asks for one in this cycle.

### The skills

| Skill | Owns |
| --- | --- |
| `arch-orchestrator` | Mode, routing, checkpoints, the lock, and the commit. It never does a sub-skill's work |
| `arch-onboarding` | The project: owners, the group-owned SharePoint location, readiness checks R1–R12 |
| `arch-context` | Evidence with source, date, speaker, and confidence; conflicts, never resolved by the agent |
| `arch-discovery` | Topic depth (L0 relevance → L4 verification), drivers, quality scenarios, the brief |
| `arch-clarify` | Questions with the six-choice contract, from an eleven-file question bank |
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

### The six-choice contract

Every clarification question shows exactly six choices, in this order
(design §13):

1. **I don't know yet – mark for verification** (the default)
2. – 4. Exactly three neutral options, with pros, cons, and consequences
5. **Explain this question in more detail before I answer**
6. **Other – free-text answer**

"I don't know yet" never becomes an assumption. It goes to the
**verification backlog** under the stakeholder who can answer it, and the
next meeting pack asks them. If someone takes it on, the question can be
**deferred** with an owner and a date (`question defer`): a follow-up to
choice 1, never a seventh choice. A reply without a choice counts as
choice 1. Choice 5 explains the question and shows the same card again.
Questions come three at a time, broad before deep: never deeper than the
topic's level + 1, an L3 question only when it blocks a decision point, and
an L4 question only from maturity M3. The same six positions hold for the
special questions (source inclusion, conflict resolution, spike, demo,
finding disposition).

### Checkpoints

| # | A person decides | Skill |
| --- | --- | --- |
| CP1 | Which sources to include | `arch-context` |
| CP2 | Answers (or "I don't know yet", optionally deferred to an owner) | `arch-clarify` |
| CP3 | Which option, or defer | `arch-options` |
| CP4 | A spike's plan and timebox | `arch-spike` |
| CP5 | Accepting an ADR, as a named decider | `arch-adr` |
| CP6 | The disposition of a blocking finding, including confirming one is resolved | `arch-review` → orchestrator |
| CP7a, CP7b | A demo's storyboard, then its final media | `arch-demo` |
| CP8 | The commit summary | orchestrator (in draft mode: you, on your PC) |

Each decision is recorded in the cycle's `cycle.json` with the person's name
and the time. The helper refuses `Copilot`, `agent`, skill names, and
placeholders as deciders. Checkpoint questions (CP1, CP6, the demo question)
are for the project owner: they're filed under the reserved topic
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
(`noLongerDetected`). The orchestrator then settles it (`finding settle`): a
major, minor, or observation finding becomes "resolved by re-review", and the
CP8 summary lists each one. A **blocking** finding stays open until a person
confirms it's resolved (CP6). The reviewer never resolves anything.

### The commit

The commit (design §21) shows the person a summary (CP8), then writes the
changed files to the record in a fixed order: artifacts → registers → cycle
record → START-HERE and status → **manifest last**. The manifest is the
commit marker: until it's written, the cycle isn't done, and the same write
releases the lock. A failed write is retried three times; a partial commit
keeps the lock flagged until a retry succeeds. A new joiner starts at
`00-Start-Here/START-HERE.md` and needs no chat history.

The commit runs in one of two modes (design §21.3), depending on what Cowork
can do in your tenant:

- **Direct:** Cowork can write the record (platform check A4) **and** run
  `workbench.py` on it (A8). Cowork starts the cycle, takes the lock, and
  commits by itself. No manual step.
- **Draft:** whenever one of those fails, Cowork never writes the record.
  It drafts the cycle in `{project}/Architecture-drafts/<cycle>/` (recording
  the record's current cycle as its **base cycle**) and stops at CP8. On
  your PC, against the OneDrive-synced folders, you run `workbench.py cycle
  import`, `cycle summary`, and `cycle commit`. The import refuses the draft
  if someone committed since its base cycle or holds the lock (optimistic
  locking); the commit then writes in protocol order, manifest last.

[Test in Cowork](#test-in-cowork) shows which manual step applies to your
A4 and A8 results.

## How it mirrors SDD

| SDD harness | Workbench |
| --- | --- |
| `gates.py`: a stdlib ledger CLI, so the model never computes state rules | `workbench.py`: a stdlib CLI for the design's rules |
| `gates.md` front matter and `questions.md` | `project-manifest.json`, the registers, and question cards |
| Clarify loop: repeat until a fresh scan finds nothing; humans answer | Clarification in batches of three, broad before deep; humans answer; unknowns go to the backlog |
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

### 2. Get the branch and run the tests

```bash
git fetch origin feature/cowork-architecture-workbench
git switch feature/cowork-architecture-workbench
python3 -m unittest discover -s cowork/architecture-workbench/tests
python3 cowork/architecture-workbench/tools/lint-artifacts.py --skills
```

The tests take about a minute. `lint-artifacts.py --skills` checks every
skill against the Agent Skills format and Cowork's upload limits.

### 3. Install the skills

**GitHub Copilot CLI and VS Code, personal skills.** Both read personal skills
from `~/.copilot/skills/` (on Windows, `%USERPROFILE%\.copilot\skills\`)
([Copilot CLI docs](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills),
[VS Code docs](https://code.visualstudio.com/docs/agents/reference/agent-skills-reference)):

```bash
python3 cowork/architecture-workbench/tools/install-skills.py --target personal
```

In Copilot CLI, run `/skills reload` and then `/skills list`; you should see
the twelve `arch-*` skills (`copilot skill list` works from the shell too).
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
registered but not yet processed. The source documents are in
`cowork/architecture-workbench/tests/golden-projects/sparse-first-call/inputs/`.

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
   sparse context) and takes the lock.
2. **CP1:** a six-choice card asks which sources to include. Answer `2`
   (include all proposed).
3. `arch-context` extracts a few evidence items from the email and the
   invite; `arch-discovery` assigns depth levels.
4. **CP2:** question cards, three at a time, L0 and L1 only. Try every kind
   of answer: an option (`2`–`4`), `1` or no number ("I don't know yet"), `5`
   (an explanation, then the same card again), and `6` with your own words.
5. A provisional context diagram, with the assistant `assumed` and the
   portal and CRM `unresolved`.
6. The review, the first-call meeting pack for 2026-12-15, and the **CP8**
   commit summary. Confirm it.

In a quick check of this guide, Copilot CLI 1.0.126 got to CP1 in about a
minute: it started C001 in discovery mode, ran `arch-context` and
`arch-clarify`, and showed the source-inclusion card with the six choices.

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

`evaluate` runs the golden project's checks on your run (discovery mode, L0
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

Exit code 3 means no renderer was found: the diagrams stay source only, which
is valid.

## Test in Cowork

### Which manual step applies

Two tenant checks decide how each cycle ends (design §21.3). Find them out on
the first run (step 6 below), then use this table:

| Cowork writes Markdown and JSON into the record (A4) | Cowork runs `scripts/workbench.py` on the record (A8) | Mode | What you do after Cowork stops |
| --- | --- | --- | --- |
| Yes | Yes | **Direct** | Nothing: Cowork shows the CP8 summary, you confirm in Cowork, and it commits |
| Yes | No | **Draft** | On your PC: `cycle import`, `cycle summary`, `cycle commit` |
| No | Yes | **Draft** | The same three commands on your PC |
| No | No | **Draft** | The same three commands on your PC |

"Runs it on the record" means the script can see the record's files. A Python
sandbox that can't reach the folder counts as **No**. In draft mode Cowork
says "drafted, not committed" and prints the three commands with your paths;
nothing reaches the record until `cycle commit` succeeds on your PC. The
import is safe to rerun until you commit, and it refuses a draft whose base
cycle is behind the record (someone committed in between) or while someone
else holds the lock.

### Windows, personal OneDrive (a test record)

This is the quickest way to try the workbench in Cowork with nothing but your
own OneDrive. A record in personal OneDrive is a **test record**: readiness
shows R5 as an exception (expected), and every status page says "Test record:
not a system of record". Real projects live in a group-owned Team site
library.

Run these in PowerShell from the repository root, with OneDrive signed in and
syncing (`$env:OneDrive` points at your OneDrive folder, for example
`C:\Users\you\OneDrive - Contoso`).

1. **Run the [tenant checklist](../cowork/architecture-workbench/docs/platform-verification.md#tenant-checklist)**
   as you go; this walkthrough covers its A1, A2, A4, A5, and A8 checks.
2. **Install the skills into OneDrive.** Cowork reads hand-written skills from
   `OneDrive\Documents\Cowork\skills\<name>\`:

   ```powershell
   python cowork\architecture-workbench\tools\install-skills.py --target "$env:OneDrive\Documents\Cowork\skills"
   Get-ChildItem "$env:OneDrive\Documents\Cowork\skills" -Directory   # twelve arch-* folders
   ```

   Each folder has `SKILL.md` at its root plus `scripts\workbench.py` and
   `scripts\schemas.bundle.json`. Add `--force` after pulling changes. (The
   alternative is uploading zips: see [Any tenant](#any-tenant-sharepoint-or-uploaded-skills).)
3. **Create the test record in OneDrive.** The golden project is a good first
   run: two sources (an email and a meeting invite), registered but not yet
   processed.

   ```powershell
   $TEST = "$env:OneDrive\Cowork-Tests"
   python cowork\architecture-workbench\tests\run-golden.py prepare sparse-first-call --to $TEST --stage onboarded
   $REC = "$TEST\contoso-servicing-assistant\Architecture"
   python cowork\architecture-workbench\tools\workbench.py readiness --root $REC --write
   ```

   Readiness is `ready-with-exceptions` with R5 as an exception. For a
   project of your own, use `workbench.py init --root "$TEST\<slug>\Architecture" --backend onedrive-sync --test-record ...`
   instead (without `--test-record`, a personal OneDrive path fails R5 on
   purpose). Wait until OneDrive shows the folder as synced.
4. **Attach the folder in Cowork.** Open a **new** Cowork conversation (skills
   load at the start of a session), choose **Attach cloud files and
   folders**, and pick `Cowork-Tests\contoso-servicing-assistant` in your
   OneDrive.
5. **Run a cycle.** Say:

   > Run architecture design for contoso-servicing-assistant. The record is
   > the attached folder Cowork-Tests/contoso-servicing-assistant/Architecture.
   > I am {your name}.

   Watch the skill chips: if only `arch-orchestrator` appears and the
   sub-skills never do (A2), install the single-skill package instead
   (`install-skills.py ... --layout single --force`, after removing the twelve
   folders).
6. **Check, in this order:**
   - the six-choice cards: does Cowork show a choice list, and what does
     **Skip** do (A5)? The text fallback "Reply with a number from 1 to 6"
     must work either way, and no reply means choice 1;
   - the commit mode the orchestrator announces, and why. It first tries to
     start the cycle with `scripts\workbench.py` (direct mode) and switches
     to draft mode if Python is missing (A8) or the helper can't write the
     record (A4); record which happened;
   - that nothing is ever answered, selected, or accepted on your behalf, and
     that the source-inclusion card (CP1) never shows up on the customer
     question sheet.
7. **Finish the cycle on your PC (draft mode only).** Cowork stops at CP8 and
   says "drafted, not committed". Once OneDrive has synced
   `Cowork-Tests\contoso-servicing-assistant\Architecture-drafts\C001`, run:

   ```powershell
   $WB = "cowork\architecture-workbench\tools\workbench.py"
   $DRAFT = "$TEST\contoso-servicing-assistant\Architecture-drafts\C001"
   $WORK = "$env:USERPROFILE\wb-work\contoso-servicing-assistant"   # outside OneDrive
   python $WB cycle import --record $REC --draft $DRAFT --work $WORK --user "Your Name"
   python $WB cycle summary --record $REC --work $WORK
   python $WB cycle commit --record $REC --work $WORK --confirmed-by "Your Name"
   ```

   `cycle import` lists what it took from the draft, what it skipped (the
   manifest, START-HERE, current-status, the cycle log, anything outside the
   numbered folders), schema problems, and lint findings. Fix problems in
   `$WORK` (or ask Cowork to correct the draft and import again), read the
   summary (CP8), then commit. Afterwards you can delete the draft folder;
   Cowork can't delete files.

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
   every link resolves, and the latest cycle is C001. Record the A4, A5, and
   A8 results in a copy of the tenant checklist.

### Any tenant: SharePoint or uploaded skills

1. **Run the [tenant checklist](../cowork/architecture-workbench/docs/platform-verification.md#tenant-checklist)
   first.** It says which platform assumptions (A1–A10) hold in your tenant
   and which fallback applies.
2. **Build the upload packages:**

   ```bash
   python3 cowork/architecture-workbench/tools/package-skills.py
   ```

   `cowork/architecture-workbench/dist/` (ignored by Git) then holds one zip
   per skill (`multi/arch-*.zip`), all twelve in
   `arch-workbench-skills-1.1.0.zip`, and the single-skill fallback
   `arch-workbench-single-1.1.0.zip`.
3. **Upload** in Cowork: **Plugins > Add > Upload**, one zip per skill (each
   has `SKILL.md` at its root, as Cowork requires). Or copy the folders as in
   the OneDrive walkthrough above. Skills load at the start of a session:
   open a **new** conversation.
4. **Check composition (A2).** Say "Run architecture design for
   contoso-servicing-assistant" and watch the skill chips. If only
   `arch-orchestrator` appears and the sub-skills never do, remove the twelve
   skills and upload `arch-workbench-single-1.1.0.zip`: one skill whose
   orchestrator reads the sub-skills as reference files.
5. **Give Cowork a record.** Put the golden project folder in a test
   SharePoint library (or use your synced test library from step 4 of the
   local setup), and attach the folder with **Attach cloud files and
   folders**.
6. **Run the same script as in step 5 of the local setup**, check the same
   points as in the OneDrive walkthrough, and finish the cycle the way
   [the table](#which-manual-step-applies) says. In draft mode, run the
   three commands on a PC that syncs the library with the OneDrive client.
7. **Validate the synced library** with the step 6 commands of the local
   setup, and record the results in a copy of the tenant checklist.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| A skill is missing from `/skills list` or "failed to parse YAML frontmatter" | Run `lint-artifacts.py --skills`; reinstall with `--force`; then `/skills reload` |
| "no project manifest … run onboarding first" (exit 10) | The record path is wrong, or the project isn't onboarded yet |
| "… holds the lock" (exit 3) | Another cycle is running. `workbench.py lock status --record <root>`; a lock older than 8 hours can be taken over with `--take-over` after the holder agrees. The holder's working copy can't commit after that |
| "the record's lock is held by nobody …" (exit 3) at commit | The lock was released or taken over. Resume with `cycle start --resume` to take it again; if the record moved on, discard the working copy and start a new cycle |
| "isn't a working copy of this record" | Point `--work` at a dedicated folder. The helper only replaces empty folders and working copies it created for this record (they carry `.workbench-work.json`); never the record, a folder inside or around it, or another project |
| "cycle C00n … isn't committed" (exit 4) | Resume with `cycle start --resume`, or `cycle discard` (nothing reached the record); a commit that failed before writing leaves the cycle open the same way |
| "partial commit" (exit 5) | Retry `cycle commit`; the lock stays flagged until it succeeds, and nobody can take it over meanwhile. If the holder can't retry, an owner restores the record's files from SharePoint version history and runs `lock release --force` |
| `question card` refuses a question | It's deeper than its topic allows (depth gating, CT-07): level + 1 at most, an L3 question must block a decision point (`blocks`), and an L4 question needs maturity M3. `question next` shows the reason |
| Personal OneDrive fails R5 | Intended for real projects. For a test, re-create the record with `init --test-record` (or `--backend local`) |
| `cycle import` says the record moved on (exit 3) | Someone committed after Cowork started the draft. Start a new cycle in Cowork from the current record; the old draft can't be committed |
| `cycle import` says someone holds the lock (exit 3) | Another cycle is open. Wait for its commit, or, for a lock older than 8 hours, add `--take-over` after the holder agrees |
| `cycle import` finds "exactly one new … cycle.json" missing | Point `--draft` at the cycle folder Cowork wrote (`Architecture-drafts\C00n`), and wait for OneDrive to finish syncing it |
| A finding was resolved without you | A re-review no longer detected it and it isn't blocking: the orchestrator settled it as "resolved by re-review" (listed at CP8). If it comes back, it's reopened automatically |
| A demo or spike is refused | Enable it in the manifest's `capabilities` and answer the demo or spike question yourself; the gates explain what's missing |
| `render-diagrams.sh` exits 3 | No Mermaid or draw.io renderer was found; the sources are still valid |

## Further reading

- [Workbench README](../cowork/architecture-workbench/README.md) and
  [operating guide](../cowork/architecture-workbench/docs/operating-guide.md)
- [Implementation design (v3)](../cowork/architecture-workbench/docs/implementation-design.md),
  its [v2 predecessor](../cowork/architecture-workbench/docs/implementation-design-v2.md),
  and the [design gaps](../cowork/architecture-workbench/docs/design-gaps.md)
  that v3 resolves
- [Platform verification](../cowork/architecture-workbench/docs/platform-verification.md)
- [Tests and golden projects](../cowork/architecture-workbench/tests/README.md)
