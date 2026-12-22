# Research: bounded CI repairs

Baseline: `7f46fc722dd4aeb4199533fc6b0cf2b5adefdf8f`. The
[three decisions](spec.md#session-2026-12-21) are design inputs, not live
repair authority. No branch involved in the example was changed.

## Why repair and completion need different answers

- [Pass 4](https://github.com/PerfectThymeTech/agentic-engineering/blob/9e58383e2753f7a6fa630483892aa7775adf1209/specs/173-lightweight-sdd/gates.md)
  records `investigate`, `eligible=false` and a prohibition on repairs.
  The [question file](https://github.com/PerfectThymeTech/agentic-engineering/blob/9e58383e2753f7a6fa630483892aa7775adf1209/specs/173-lightweight-sdd/questions.md)
  contains answered analysis, not an open convergence question. The
  [later direction](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7896949334)
  explicitly stops if mandatory gates prevent the fixes.
- Offline on the baseline, start with `final_assessment()` from
  [the convergence fixtures](../../tooling/tests/test_convergence.py).
  Remove intermediate history, set the assessment and result ordinals to 4
  and fail `lint`. `assess` returned `investigate`, not eligible. Fail the
  two test checks too and map their distinct in-scope outcomes to T001 and
  T002. It returned `repair` with both IDs to reopen, still not eligible.
  The helper routes gaps; it cannot grant authority.
- Separately, two checked tasks, approved design, implementation done,
  convergence in progress at pass 4, three unsuccessful passes, human wait
  and answered analysis reproduced the stop. `waiting_reason` reported a
  human wait, `approved_feature` rejected recovery and `feature_summary`
  said "see the open decision" with none open. An agent-wait control still
  needed convergence. These observations are not tests of the proposed fix.

## Design choices

1. **An obligation, not another kind of approval.** Keep the existing
   [convergence](../183-focused-convergence/spec.md) and
   [automatic recovery](../165-automatic-ci-recovery/spec.md) contracts.
   A missing question is a reason to ask, not to infer permission. A
   separate repair record can coexist with the normal question file.
   Replacing the file could destroy an open decision.
2. **Bind the question after recording the stop.** A commit containing its
   own future head is impossible. Record the obligation, observe the actual
   head and checks again, then ask on the PR without another branch commit.
   Verify the original question and human comment on each use. Editable
   status, a label and cached approval fields are not sources of authority.
3. **Reuse observations, not automatic dispatch.** The
   [attribution helper](../../tooling/ci/ci_recovery.py) checks dynamic run
   identity, branch, PR links and pending requests; the
   [readiness reader](../../tooling/ci/readiness_github.py) also checks
   timeline and triage activity. Neither a finished run nor lack of recent
   activity proves that the caller owns the active session. Require positive
   current identity and fresh complete reads. If the existing environment
   cannot supply them, report a manual stop, not a new permission request.
4. **Separate unrelated review uncertainty from missing authority.** The
   [review history policy](../../docs/process.md#comparing-review-history)
   requires agreement on relevant locks. Do not change those readers or
   infer agreement from counts. Only an independent defect with complete
   authority can proceed while an unrelated review remains blocked.

## Analysis decisions

Direct live reply from @marvinbuss at 2026-12-21 09:53:02 +01:00:
`Pcf96016d Q4: A, Q5: A`. It answers analysis round 1 (scan pass 1,
findings U1 and I1) on design revision
`9de69a25cf1982c653600fbcf8fa5acb12cd1762`, as presented in `questions.md`
at `343e7fd30fa346e01e5488728b9a70d6989596ad`. It directs two fixes and
does not approve implementation.

- Q4 (U1): Add an early capability check. Before any edit, require evidence
  of native writer identity and that the publication route rejects a
  changed head, including an offline race test. Stop if either is missing.
- Q5 (I1): A conflict requires a fresh question that names every
  conflicting reply and states that answering replaces them. Only a new
  named answer to that question decides.

### Round 2

Direct live reply from @marvinbuss at 2026-12-21 10:31:05 +01:00:
`Pc2755219 Q6: A, Q7: A, Q8: A, Q9: A`. It answers analysis round 2 (scan
pass 2, findings C1, G1, U2 and I2) on design revision
`79ba530dbe74c5b9b0e2c5ec8578ff978276787e`, as presented in `questions.md`
at `44fe0ebdfa7147f6449beee32e6c4e5bcf7fa301`. It directs four task fixes,
accepts no risk and does not approve implementation.

- Q6 (C1): Add hostile-input checks to T004 (forged or impersonated
  questions, crafted evidence, run and job names) and T009 (rendered repair
  fields cannot add mentions, links, HTML, commands or table cells).
- Q7 (G1): T011 adds a `CHANGELOG.md` Unreleased entry naming the new
  maintainer repair decision as a changed human step under the versioning
  policy.
- Q8 (U2): T008 names `gates.py` with its generated copies; `convergence.py`
  stays unchanged and its tests pin the behavior.
- Q9 (I2): The task header distinguishes T002-T010 (failing regressions
  first), T001 (passing characterization tests) and T011 (documentation
  and validation).

## Convergence pass 1

Full initial comparison at `269465d41b2916d2691859dd58c392c1d6442e9c`
(base `8e65ebe`, approval `b388885`): 51 obligations checked, none
omitted. FR-001 to FR-008, US1 to US3 (9 scenarios), SC-001 to SC-004,
the four plan items, T001 to T011 and principles I to VII show no unmet
outcome. Result `next=collect_evidence`, not eligible.

| Check | Local outcome | Evidence |
| --- | --- | --- |
| Harness modules | success | 23 modules on Windows (per-module processes) and `unittest discover` under WSL Python 3.12: 1,337 of 1,344 pass |
| Checkpoint replay | unavailable | 7 cases fail identically on `origin/main` 8e65ebe: WSL git 2.34 lacks `merge-tree --write-tree`; on Windows the module times out and its status fixture is unavailable |
| Action pins, diff check, Spec Kit sync | success | 18 workflow files pinned; no whitespace errors; installed copies, rendered skills and manifest digests match |
| ShellCheck, PSScriptAnalyzer, actionlint, gh-aw compile | unavailable | Not installed locally; this feature changes no shell, PowerShell or workflow file |

Hosted CI on the pushed branch can supply the missing evidence. This
session may not push, so convergence waits for a human decision.

Residual risks for live validation, all failing closed:

- A Copilot cloud agent session may be unable to post a PR comment as
  `Copilot` or `copilot-swe-agent[bot]`. Then `question` never returns
  `reuse` and the repair stops before any edit.
- The command line needs `BLOCKED_USERS` and the run's `GITHUB_RUN_ID`
  and `GITHUB_RUN_ATTEMPT`. Without them it stops.
- The cited run, attempt and job IDs in a question come from the agent's
  reproduction; the maintainer checks them through the linked runs.
## Review reconciliation (revision 2)

Source: review triage rounds 1-11 on #265 (last at `67ebe55`), the
spec-conformance reviews at `e92cd82` and earlier, and five Copilot code
reviews. Approval `b388885` and convergence pass 2 predate these findings
and no longer apply. Each finding below changes a requirement or waits on a
human decision; none is dismissed here.

| Finding (thread) | Revised requirement | Waits on |
| --- | --- | --- |
| Failed CI comes from the request, not GitHub (E5005760535, E5005770682) | FR-001 hosted read at every step | none |
| Disproved defect only stops (E5006099657) | FR-002 retire without a grant; edge case | none |
| Approval is a ledger transition (E5005760559, E5005771147) | FR-004 | Q12 |
| Applicable versus unrelated open decisions (E5006099680) | FR-004, FR-008 | Q16 |
| Implement handoff clears the human hold (E5006040953) | FR-004 never clear a hold | none |
| Grant allows question-wide paths; results are self-reported (E5005760515, E5007012348) | FR-005 | Q14 |
| Run ID without attempt; local-only send marker (E5005760599, E5007012262) | FR-006 | Q13 |
| Dirty resume after an authorized edit (E5005771624) | FR-006 validated resume | Q13 |
| `verification-due` has no resume path (E5006099667) | FR-007 | none |
| Text-only completion proof (E5005760575) | FR-007 bound proof | none |
| Pass 2 predates triage changes (E5006099687) | FR-007; a fresh full pass after re-implementation | none |
| Stop hidden behind a current grant (E5005760591) | FR-008 | none |
| Verifier runs from the PR checkout (E5005760549, E5007012435) | FR-009 | Q11 |
| Push after a rejected or uncertain send (E5006379233) | FR-010 | none |
| Hidden instructions in HTML attributes and references (E5006778069, E5006778137) | FR-003 | Q15 |
| Symlinks followed when reading changes (E5006778190) | FR-011 | none |
| Partial grant switches to `verification-due` (E5005771944) | FR-002, FR-005 keep `repair-required` | none |
| Generated copies drift from sources (several fixes) | FR-012 | none |
| A question from an earlier repair episode is reused (E5008815751, round 6) | FR-002 episode-bound questions | none |
| Omitted review counts default to agreement (E5008815824, round 6) | FR-008 | none |
| Repair commit can rewrite gates or clear a hold (E5008955711, round 7) | FR-005 ledger delta | none |
| Repair can name another approved feature (E5008955775, round 7) | FR-004 PR feature binding | none |
| Agent-supplied scope becomes authority (E5008955828, round 7) | FR-005 scope from approved tasks and hosted failure | Q14 (shared paths) |
| `verification-due` entered without a repair (E5008955865, round 7) | FR-002 transition evidence | none |
| Proof survives the return to `none`; readiness copies the weak rule (E5009133120, E5009133181, round 8) | FR-007 one shared parser and ordering rule | none |
| Any `next=eligible` text counts as a pass (E5009133251, round 8) | FR-007 canonical validated pass record | none |
| Repair chain read from outside `## History` (E5009387445, round 9) | FR-002, FR-007; data model and T013 | none |
| Status ignores a moved tested revision (E5009387511, round 9) | FR-008; contract and T019 | none |
| Review-thread holds not read in preflight (E5009559324, round 10) | FR-004 (Q16); T016 | none |
| Generated digests come from the request (E5009559377, round 10) | FR-005; contract and T017 derive bytes from committed sources | none |
| Local-only publication marker (E5009559417, round 10) | FR-006 (Q13); T018 | none |
| Verifier imported from the PR checkout (E5009559469, round 10) | FR-009 (Q11); T020 | none |
| Question posted without a writer check (E5009718078, round 11) | FR-004; contract and T016 | none |
| No hosted proof before publishing (E5009717971, round 11) | By design under Q14: hosted proof comes during verification; T017 keeps local results unverified | Q14 (decided) |

Clarify round 2 (`Pea6a5d4d`) was answered directly by @marvinbuss on
2026-12-22 with A for Q11-Q16 ([record](spec.md#session-2026-12-22)); every
"Waits on" entry above is now decided. Review threads on #244 and the
withheld security threads are not part of this mapping.

Withheld and not assessed: E5005987299, E5005987335, E5006420606,
E5006420646 and the CodeQL disposition, for the maintainer.

Trust sources already in this repository, reused rather than invented: the
GitHub Actions runs and jobs API (`ci_recovery_github`), PR comments by
people with write access (`auto_continue` trust rule and triage blocklist),
and default-branch tooling extraction (`sdd-gates.yml`, "Pick the gate
scripts"). The approval receipt, the durable publication record and the
trusted helper's source each need a human choice (Q11-Q13); without one the
repair path stops.