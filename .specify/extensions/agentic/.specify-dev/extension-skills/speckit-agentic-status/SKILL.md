---
name: speckit-agentic-status
description: Show the active feature, its gate ledger, open questions, and the next
  step
compatibility: Requires spec-kit project structure with .specify/ directory
metadata:
  author: marvinbuss/agentic-engineering
  source: extension:agentic
  version: 1.1.0
---

# Agentic Status Skill

# SDD status

## User Input

```text
$ARGUMENTS
```

If the user input names an issue (`#42`, `42`, or an issue URL), set
`ISSUE_NUMBER=<N>` before running the script.

This command is **read-only**. Apart from the `.specify/feature.json` pointer
that the script refreshes, do not modify files, commit, or push.

## Steps

1. Run `.specify/extensions/agentic/scripts/bash/resolve-feature.sh --json` from the repository root and parse `FEATURE_DIR`,
   `FEATURE_ID`, `ISSUE`, and `BRANCH`.
   - If no feature is found, list the feature directories under `specs/` and
     their phases (`gates.py phase --feature-dir <dir>`), then explain how to
     start one: `/speckit-agentic-start <issue-number>`. Stop.
2. Print the ledger summary:
   `python3 .specify/extensions/agentic/scripts/python/gates.py status --feature-dir <FEATURE_DIR>`
   (use `python` if `python3` is unavailable).
3. If `<FEATURE_DIR>/questions.md` has `status: open`, list each open question
   in one line (`Q<n>: <question>`, with the recommended option) and repeat the
   "How to answer" instructions from that file.
4. If a pull request exists for the branch (GitHub MCP `list_pull_requests`
   or `gh pr view --json url,isDraft,reviewDecision,statusCheckRollup`), show
   its URL, draft state, review state, and failing checks.
5. Recommend exactly one next step, based on the phase:

   | Phase | Next step |
   | --- | --- |
   | `specify` | `/speckit-agentic-start <issue>` |
   | `clarify` | Answer the open questions, or run `/speckit-clarify` |
   | `plan` | `/speckit-agentic-start` (runs plan and tasks) |
   | `analyze` / `approval` | Answer the analyze questions, or run `/speckit-analyze` |
   | `implement` | `/speckit-agentic-start` (runs implement and converge) |
   | `review` | Review the pull request, address reviewer comments, and merge |

6. Finish with the device-independent ways to continue: reply on the pull
   request with `@copilot ...` (GitHub web or Mobile); open the agent session
   from the Agents tab, the Copilot app, or `copilot --resume`; or run
   `/speckit-agentic-start <issue>` in any IDE or CLI checkout.
