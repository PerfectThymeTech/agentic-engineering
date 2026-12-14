# Commit modes: direct or draft (design §21.3)

You, the orchestrator, decide the commit mode once per cycle, before you
start the cycle (`SKILL.md`, step 2), and tell the person which one applies.

| Cowork can write the record (A4) | Cowork can run `workbench.py` on it (A8) | Mode | The person's manual step |
| --- | --- | --- | --- |
| Yes | Yes | **Direct** | None: you start, check, and commit the cycle yourself |
| Yes | No | **Draft** | On their PC: `cycle import`, `cycle summary`, `cycle commit` |
| No | Yes | **Draft** | The same |
| No | No | **Draft** | The same |

"Can run it on the record" means the helper sees the record's files: a
Python sandbox that can't reach the library doesn't count. When in doubt,
use draft mode; it's always safe.

**How to tell, without side effects:** try step 2's `workbench.py cycle
start` (direct mode). If Python isn't available, or the helper can't read or
write the record (a path or permission error, not exit 3, 4, or 10), switch
to draft mode and tell the person which check failed (A8: no Python or no
access to the files; A4: no write access). Don't write test files into the
record: Cowork can't delete them. The person may also ask for draft mode.

**Draft mode.** Whenever a deterministic check can't run here, you never
write the record:

1. Read the record's `00-Start-Here/project-manifest.json` and note
   `state.currentCycle` (the **base cycle**) and the lock. If someone else
   holds the lock, tell the person and stop unless they confirm the lock is
   stale; the PC import checks it again.
2. The next cycle is the highest `11-Cycle-History/C###` folder in the record
   plus one. Write the draft to `{project}/Architecture-drafts/<cycle>/` next
   to the record if you can create files there. Otherwise write it to your
   task's output folder as `<project-slug>/Architecture-drafts/<cycle>/`. In
   a Cowork task that synced folder is
   `OneDrive\Documents\Cowork\Tasks\<task>\output\<project-slug>\Architecture-drafts\<cycle>\`
   (the C001 test run's layout). Tell the person the exact folder. The draft
   has the record's layout; write only the files you create or change, each
   in full, at its record path.
3. Write `11-Cycle-History/<cycle>/cycle.json` in the draft first:
   `{"id": "<cycle>", "baseCycle": "<base>", "startedAt": "<now>",
   "startedBy": "<name>", "mode": "<mode>", "skillsRun": [], "approvals": [],
   "reviewIterations": 0, "commit": {"status": "pending", "writtenFiles": 0,
   "errors": []}}`. Add each sub-skill run, each checkpoint approval (with its
   `basis`), and the clarification stop (`clarification.stopReason`) as you
   go. Count only questions you asked live (`checkpoints.md`).
4. Never write `project-manifest.json`, `START-HERE.md`,
   `current-status.md`, or `cycle-log.json`: the PC commit regenerates them.
   The import skips them if they're in the draft.
5. Run the whole cycle, including routing and re-review, and **stop at
   CP8**: show the cycle summary you drafted
   (`11-Cycle-History/<cycle>/cycle-summary.md`) and the three commands the
   person runs on the PC once OneDrive has synced the draft. `--draft` takes
   the cycle folder, its `Architecture-drafts` folder, or the task's
   `output` folder:

   ```text
   python workbench.py cycle import  --record "<record>" --draft "<draft or task output folder>" --user "<name>"
   python workbench.py cycle summary --record "<record>"
   python workbench.py cycle commit  --record "<record>" --confirmed-by "<name>"
   ```

   The import refuses the draft if someone committed since the base cycle or
   holds the lock (exit 3); then start a new draft from the current record.
   It lists validation problems and lint findings; the person fixes those in
   the working copy (or asks you to correct the draft) before the commit.
6. The cycle is committed only when `cycle commit` succeeded on the PC. Until
   then, say "drafted, pending: not committed" in every summary.
