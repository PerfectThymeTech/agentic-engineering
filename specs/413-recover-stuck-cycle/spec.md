# Feature Specification: Recover a cycle that got stuck

**Issue**: #413

**Feature Branch**: `marvinbuss-fix-stuck-cycle`

**Created**: 2026-12-28

**Status**: Draft

**Input**: Issue #413, "A Workbench cycle can get stuck for good after a failed step or a lost empty folder"

Restores FR-003 of `specs/233-cowork-research-shared-saves`: permit a
provisional commit after the ordinary checks and named confirmation.

## Observed and expected

**Observed** in the live retest of 2026-12-28 in Cowork. The first three are
also reproduced offline with synthetic data:

| What happened | Result |
| --- | --- |
| A step failed, its result was saved, and the retry succeeded | The check still refuses the old failure. No command recovers from that. |
| A failed review was saved | In rounds 2 and 3, and in the check before the last review, the retry itself is refused |
| An empty standard folder got lost in a transfer | The meeting pack crashes, and the handoff is refused until someone creates the folder by hand |
| An item was added with a creation time a few minutes ahead | Accepted when it was added, refused only at the last review |
| The handoff wrote its new folder to Cowork's drive | Refused by the drive. The steps don't name the folder that works. |

**Expected**: What counts is the latest result of a step, a lost empty folder
doesn't matter, creation times are always right, and the handoff steps work in
Cowork as written.

```sdd-scope
{
  "repair": true,
  "expected": "A cycle can be reviewed, handed off and committed after a failed step was retried successfully, an empty standard folder was lost or an item was added with a wrong creation time.",
  "source": {
    "kind": "spec",
    "revision": "0d0b11cd06c7ba2a88ca8d612ff568eee878cfbd",
    "reference": "specs/233-cowork-research-shared-saves/spec.md#FR-003",
    "authority": "The ledger of specs/233-cowork-research-shared-saves records approval: approved by marvinbuss, and the specification is merged on the base branch."
  },
  "impact": {
    "internalOnly": {"value": "yes", "fact": "Only the Workbench tool's own checks, its tests and the existing instructions for retries and the Cowork handoff change."},
    "intentChanged": {"value": "no", "fact": "FR-003 of issue 233 already permits the commit after the ordinary checks; every check of the current results, the review and the confirmation stays."},
    "interaction": {"value": "no", "fact": "Questions, cards, approvals and their order stay the same."},
    "interface": {"value": "no", "fact": "No command, option, output field or exit code is added, removed or renamed; one check message is worded more precisely."},
    "data": {"value": "no", "fact": "No schema changes and no stored file is rewritten; new items get the creation time and cycle that the instructions already ask for."},
    "access": {"value": "no", "fact": "Lock, mapping evidence and operator checks are not touched."},
    "security": {"value": "no", "fact": "No trust boundary, credential or external call is involved."},
    "privacy": {"value": "no", "fact": "No data is read, stored or shared that wasn't before, and tests use synthetic data."},
    "breaking": {"value": "no", "fact": "Every cycle that passes the checks today still passes them."},
    "destructive": {"value": "no", "fact": "Nothing is deleted or replaced; failed results stay in the history."},
    "irreversible": {"value": "no", "fact": "The change is limited to one tool file and its instructions, and reverting the commit restores the earlier behavior."}
  }
}
```

## Acceptance criteria

- **AC-001**: Given a saved failure of a step, when a later result of the same
  step is successful, then the check passes, the cycle can be committed, and
  the failed result is still in the history. The check names that result in a
  warning that blocks nothing.
- **AC-002**: Given a step whose latest result is `failed` or `blocked`, then
  the check fails, names the step and says what to do, also if other steps
  succeeded afterwards.
- **AC-003**: Given a saved failure of the review as its latest result, then
  the review can be retried in each of its three rounds, and a draft with such
  a failure can be checked and staged for the retry. A final check, a commit
  or a failure of any other step is still refused.
- **AC-004**: Given that any of the four standard folders that a new project
  leaves empty is missing, then the cycle can be checked, given a meeting
  pack, reviewed and committed. Any other missing standard folder and any
  missing file is refused as today.
- **AC-005**: Given an item that is added with a creation time or creation
  cycle of its own, then the tool stores the current time and the open cycle
  instead.
- **AC-006**: The handoff steps for Cowork name a new folder under `/tmp` and
  the copy of its zip back into the workspace.

## Scope and non-goals

- A step is recognized by its skill, because that is all a result says about
  it. See Decisions for the limit.
- Drafts written by hand, without the tool, keep their own times. The check at
  the review stays for them.
- `research` still refuses terms with a dot, as the issue asks.
- No new command, option, field or file.
- No new package version, build or installation in this change.

## Decisions

- **Same step = same skill.** If a skill fails for one purpose and then
  succeeds for another, the failure counts as settled. The instructions
  therefore ask to retry the failed step before the same skill is used for
  something else, and the warning keeps the failure visible. A more exact rule
  would need a new field in every result.
- **The tool sets the time** instead of refusing a wrong one. That needs no
  allowance for clock differences and no second attempt.
- **The creation cycle is set in the same way**, although the issue names only
  the time: a wrong one is accepted today by the same line of code.
