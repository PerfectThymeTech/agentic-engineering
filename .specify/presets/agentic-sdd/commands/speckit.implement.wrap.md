## Agentic SDD: implementation gate

In this section, `gates.py <subcommand>` means
`python3 .specify/extensions/agentic/scripts/python/gates.py <subcommand> --feature-dir <FEATURE_DIR>`
(use `python` if `python3` is unavailable). Resolve `FEATURE_DIR` with
`.specify/extensions/agentic/scripts/bash/resolve-feature.sh --json`
(PowerShell: `.specify/extensions/agentic/scripts/powershell/resolve-feature.ps1 -Json`).

**Before the core procedure:**

0. **Ingest pending answers.** If `<FEATURE_DIR>/questions.md` has
   `gate: implement` and `status: open`, read the human's answer from the user
   input or the triggering pull request comment (`proceed`, `stop`, or
   specific direction). Apply it, set `status: answered` in `questions.md`,
   and log it with `gates.py log`. If the answer is `stop` or there is no
   answer yet, stop.
1. The ledger must show `analyze=passed` and `approval=approved`. Otherwise,
   **stop**: implementation needs a clean analyze loop and human approval.
   Point to `__SPECKIT_COMMAND_ANALYZE__`. The only exception is a converge
   loop that sends you here to implement appended Convergence tasks; that
   exception requires approval too.
2. Run `gates.py set implement=in-progress awaiting=agent`.
3. **Checklist gate (core step 2).** The human's approval in the analyze loop
   listed any unchecked checklist items, so `approval: approved` is the answer
   to the core question "Do you want to proceed with implementation anyway?".
   Proceed without asking again. If a checklist gained unchecked items after
   the approval (compare with the approval entry in the ledger history), ask
   the human instead: live, ask directly; async, post the question to
   `questions.md` with `gate: implement`, set `awaiting=human`, push, and stop.
4. **Resume from the last confirmed remote checkpoint.** Verify approval,
   ownership and the live branch before writing. Yield without writing on a
   duplicate wake-up, takeover, competing writer or triage lock. Check base
   freshness on resume and before handoff. Integrate only for conflicts,
   affected dependencies, required freshness or final policy; stop on
   unknown impact. After integration or dependency changes revalidate affected checks.
   Read `gates.py progress --format json` after every action. Its `scope`
   lists ordered candidates, not permission to skip prerequisites. Continue
   across phases, task ten and approved convergence follow-ups.
5. **Check between actions.** Run `gates.py budget` before each task. Use
   the trusted execution preflight described in `__SPECKIT_COMMAND_AGENTIC_BUDGET__`
   with `--event resume` on entry, `--event before --duration-seconds N`
   before work (omit duration if unknown), and `--event commit` immediately
   after each tested commit. Repeat `--pending SHA` oldest first. Require
   `publish=none`, `next=work` and exit 0 before starting work. Resolve a
   due checkpoint first, then reassess. Stop on changed scope, hold, open
   questions, blocked dependencies, failed validation or insufficient or
   unverified time, context and cost. Never treat an absent timer as capacity.
6. **One tested commit per task.** Work test-first. Run the task's check;
   on unexpected failure leave it open. Append one result to `research.md`
   in the same commit: `| T014 | check | expected | observed | pass |`.
   Use stable, single-line fields without pipes, raw logs or secrets. For
   a verified gap closure retain its source as the sixth field. Tick only
   that task `[X]` in `tasks.md` and commit locally with the changes and
   check, e.g. `feat(albums): add upload form (T014) Refs #42`. Never squash
   tasks. Use the actual issue number; the subject ends with `Refs #<issue>`.

   Never put implementation evidence in `tasks.md`, even if an approved task
   asks for notes beside or under it. Do the work and record observed results,
   allocations and other evidence in ledger history (`gates.py log`), the
   feature's `research.md` or the pull request. Tick only the checkbox;
   leave the approved wording and indented lines unchanged.
7. **Bounded checkpoints.** Publish at the first of three completed tasks
   or ten minutes from the first unpublished task commit. Flush before an
   action might reach the deadline, including unknown durations. Choose
   immediate publication per tested task if reliable timing, recovery or
   batching is unavailable. Coalesce early triggers: phase end, required
   evidence, human decision, risk transition, handoff, shutdown reserve and
   completion. Flush before changing shared state, not merely for reversible
   local dependency changes. Never push an empty batch.
   - Require a clean working tree, unchanged remote and verified owner.
     Isolate unfinished work or stop. Publish accumulated commits by
     `report_progress` in cloud (never `git push` there) or fast-forward
     `git push` elsewhere. Verify remote inclusion before `--event confirmed`.
   - On rejection or lost acknowledgement freeze batching and reconcile:
     reread the remote; never replay an included tip. Retry identical commits
     only if unchanged and still owned. Replay lost work from confirmed
     tasks only. Never force-push or reset another writer's branch.
   - A flush is not a pause. Recheck step 5 and keep working when eligible.
8. **Pause cleanly** only for a real blocker or exhausted budget. Respect
   human gates and the five-pass convergence stop first. For a safe handoff:
   - Keep `implement=in-progress awaiting=agent` (also `converge=in-progress`
     when the converge loop sent you here), and log the pause:
     `gates.py log "paused after <last published task>: <reason>"`.
     Report unfinished work separately. Never count ledger edits as progress.
   - Commit and push the ledger, run `__SPECKIT_COMMAND_AGENTIC_PR__` so the
     status block shows the progress and the pause, and end the session.
   - Under **How to continue**, say that the next session resumes from the
     confirmed checkpoint. At most 16 automatic restarts per approval are
     allowed, each requiring fresh capacity and verified progress since
     both session start and the previous request. When enabled and eligible (the
     status block shows 🔁 **Continues automatically**), it starts by itself.
     Otherwise, comment `@copilot continue` on the pull request, or run
     `__SPECKIT_COMMAND_AGENTIC_START__` in a live session.

**After the core procedure:**

9. When every task in `tasks.md` is checked, run `gates.py set implement=done`
   and `gates.py log "implementation complete"`. Publish completion and
   confirm it. If tasks remain open, return to step 4 unless blocked.
10. Unless the converge loop invoked you, or the human asked you to stop after
    implementation, continue with `__SPECKIT_COMMAND_CONVERGE__`. When the
    converge loop invoked you, return to that loop instead.

---

## Core implement procedure

{CORE_TEMPLATE}
