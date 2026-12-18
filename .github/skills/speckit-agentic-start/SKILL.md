---
name: speckit-agentic-start
description: Start or resume Spec-Driven Development for a GitHub issue and drive
  it to the next human gate
compatibility: Requires spec-kit project structure with .specify/ directory
metadata:
  author: PerfectThymeTech/agentic-engineering
  source: extension:agentic
  version: 1.4.0
---

# Agentic Start Skill

# Start or resume agentic SDD for an issue

## User Input

```text
$ARGUMENTS
```

You **MUST** consider the user input before proceeding (if not empty). It
usually names a GitHub issue (`#42`, `42`, or an issue URL) and may add
guidance for the current phase.

## Goal

Take one GitHub issue through this repository's Spec-Driven Development
pipeline, advancing automatically until a **human gate** needs input. Then
stop cleanly so the human can answer from any device and a later session can
resume exactly where this one stopped.

```text
specify → [human] clarify loop → plan → tasks → [human] analyze loop + approval
        → implement → converge loop → PR ready → separate-agent reviews → [human] merge
```

## Rules

- One issue, one feature directory (`specs/<NNN>-<slug>/`, where `NNN` is the
  zero-padded issue number), one branch, one pull request. Never touch another
  feature's directory.
- Humans answer every clarify and analyze question. Never answer your own
  question, never mark a gate `passed` or `approved` on the human's behalf,
  and never treat silence as consent.
- The gate ledger `specs/<feature>/gates.md` is the source of truth for
  progress. Update it with
  `python3 .specify/extensions/agentic/scripts/python/gates.py`
  (use `python` if `python3` is unavailable).
- Always run the `speckit.git.commit` hooks when a command surfaces them; do not
  ask whether to commit. Use Conventional Commit messages that end with
  `Refs #<issue>`.
- Publish each round of integrated answers and each remediation. During
  approved execution use the implementation checkpoint rules: one tested
  commit per task with its `[X]` and evidence; publish at three tasks or ten
  minutes from the first unpublished task commit, whichever comes first.
  Flush earlier for safety or mandatory evidence. Publish immediately when
  batching is unreliable. Only publish a clean tree with verified ownership
  (`report_progress` in cloud, `git push` elsewhere); confirm the remote tip.
  Resolve failed or uncertain publication before continuing.
- Respect the session budget. Before each task, and before each round or
  pass of the clarify, analyze, and converge loops, run
  `gates.py budget --feature-dir <FEATURE_DIR>`. Respect shutdown reserve.
  During approved implementation and convergence also use the execution
  preflight (`--event resume`, then between actions). Continue across phases,
  task ten and follow-ups while authority, validation, dependencies and
  verified time, context and cost permit. A checkpoint alone never pauses.
  Log a genuine pause with one reason and refresh the status block.
- Check base freshness on resume and before handoff. In approved execution
  integrate only for conflicts, affected dependencies, required freshness
  or final policy; revalidate affected checks. Never rebase or force-push.
  On takeover, duplicate wake-up, triage or uncertain ownership yield without
  writing; this overrides any instruction to log, push or refresh.
- End every session with a clean working tree: commit and push everything,
  ledger updates included, and make sure the pull request's status block
  matches the ledger (step 7).

## Interaction mode

Decide once, at the start, and reuse the answer for every gate in this session:

- **Live**: a human is in this conversation right now and can reply (IDE chat,
  Copilot CLI, the GitHub Copilot app, or a cloud session the human is steering
  live), or you have a tool that asks the user a question and waits for the
  answer. For clarify and analyze show all ready choices together and
  wait for one named reply across groups. Otherwise ask one at a time.
- **Async**: you were started by an issue assignment, an `@copilot` pull
  request comment, an Automation, or a headless run, and you cannot wait for a
  reply. Write the questions to `specs/<feature>/questions.md`, set
  `awaiting=human` in the ledger, update the PR status block, commit and push,
  then end the session with the "How to answer" instructions. If you are not
  sure, use async; never block waiting for a reply that cannot arrive.

## Steps

1. **Identify the issue.** Use, in order: the user input; the issue you were
   assigned (cloud agent); the `Closes #N` / `Fixes #N` line of the current
   pull request; the `issue:` key of an existing ledger. If there is still no
   issue: in live mode ask for it; in async mode stop and explain that every
   feature must start from an issue.

2. **Read the issue.** Fetch the title, body, labels, and comments with the
   GitHub MCP `issue_read` tool or `gh issue view <N> --comments`. The SDD
   feature form has these sections: *Problem / outcome*, *Users*, *Acceptance
   criteria*, *Expected visuals or UX* (optional), *Scope and non-goals*,
   *Constraints*, *Technical direction*, and *Priority*. Treat the issue as the feature description. If an `@copilot`
   comment triggered this session, read that comment and any new pull request
   comments since the last agent commit: they may contain answers to open
   questions.

3. **Resolve the feature.** Run `.specify/extensions/agentic/scripts/bash/resolve-feature.sh --json` from the repository root with
   `ISSUE_NUMBER=<N>` in the environment and parse `FEATURE_DIR`.
   - **Not found**: run `/speckit-specify` with
     `Issue #<N>: <title>` followed by the issue body. The `agentic-sdd` preset
     names the directory after the issue. Afterwards, initialize the ledger:
     `gates.py init --feature-dir <FEATURE_DIR> --issue <N>`.
   - **Found**: resume. Read `gates.md` and, if it exists, `questions.md`.
     If the ledger's last History entry starts with `paused`, an earlier
     session stopped cleanly with agent work left. For approved execution
     verify the last confirmed remote checkpoint and current writer first. Log
     `gates.py log "resumed: <next task, round, or pass>"` and continue
     where it stopped (`gates.py progress` names the next tasks).

4. **Ingest pending answers.** For clarify and analyze, first read
   `.specify/extensions/agentic/templates/questions-template.md`. Reload
   partial answers, versioned decisions and any independent scan even
   after a round was answered or superseded. Have the owning loop verify
   original sources and reconcile before applying replies or reposting.
   Match the reply's presentation ID to the frozen list and surface stale or
   ambiguous replies; never infer an ID from the latest list.
   Never advance on stale evidence, missing coverage or silence. Keep the
   sole implementation approval outside decision reuse.

   If `questions.md` has `status: open` and answers
   are available (live chat, or a pull request comment such as
   `@copilot P42 Q1: B, Q2: yes` with its presentation ID), hand them to the command named by its `gate:`
   value: `/speckit-clarify`, `/speckit-analyze`,
   `/speckit-implement`, or `/speckit-converge`. Each of
   these integrates valid answers, keeps omissions open and continues its
   loop. With no reply, resume clarify or analyze to recheck the list; if
   unchanged and still open, repeat the "How to answer" instructions and
   stop. For other gates repeat those instructions and stop.

5. **Advance through the pipeline.** Repeat until a stop condition applies:

   | Ledger state | Next action | Then set |
   | --- | --- | --- |
   | `clarify != passed` | `/speckit-clarify` (repeat-until-clean loop) | set by clarify |
   | `plan != done` | `/speckit-plan` (see step 6 for its input) | `plan=done` |
   | `tasks != done` | `/speckit-tasks` | `tasks=done` |
   | `analyze != passed` or `approval != approved` | `/speckit-analyze` (interactive loop with approval) | set by analyze |
   | `implement != done` | `/speckit-implement` | `implement=done` |
   | `converge != converged` | `/speckit-converge` (repeat-until-converged loop) | set by converge |
   | all gates passed | `/speckit-agentic-pr` (marks the PR ready) | — |

   After each action, re-read the ledger. If `awaiting` is `human`, stop. If
   the action paused (the ledger's last History entry starts with `paused`),
   stop too: consult its recorded blocker.

6. **Plan input.** Build the `/speckit-plan` arguments from the
   issue's *Technical direction* and *Constraints*, the constitution
   (`.specify/memory/constitution.md`), and the conventions already used in
   the codebase. If none of these establish a technology stack and the choice
   matters, ask one clarify-style question in the current interaction mode
   before planning.

7. **Keep the pull request current.** After each phase, run
   `/speckit-agentic-pr` so the pull request status block shows the
   ledger and any open questions. This is what people see on GitHub Mobile.
   Don't skip it in a cloud agent session: there, it means writing the status
   block into the pull request description with your progress report.

8. **Stop conditions.**
   - Human input needed (open questions or approval): stop after pushing and
     give the "How to answer" instructions.
   - An error you cannot resolve: add a `gates.py log` entry that describes the
     blocker, set `awaiting=human`, push, and explain what is needed.
   - Paused (a command encountered a blocker or hit the time budget with
     agent work left): stop after pushing. The next session continues from
     the ledger and the ticked tasks.
   - Pull request ready: stop. Reviews are done by separate agents (Copilot
     code review and the spec-conformance reviewer), and a human merges.

## Completion report

End every session with:

- The feature directory, issue, branch, and pull request.
- The status table from `gates.py status --feature-dir <FEATURE_DIR>`.
- What happened in this session (phases advanced, rounds or passes run).
- **How to continue** (any device): what the human needs to do next. For
  example: answer the questions in one pull request comment that starts with
  `@copilot`; after a pause, comment `@copilot continue` on the pull request;
  continue in a live session with `/speckit-agentic-start <N>`;
  or review and merge the pull request.
