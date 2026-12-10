# Implementation Plan: Paused status in the device and process docs

**Branch**: `copilot/feature-live-test-automatic-continuation` · **Date**: 2026-12-10 · **Spec**: [spec.md](spec.md) · **Issue**: #106

## Summary

Insert one sentence, "While a session is paused, the pull request's status
block shows ⏸️ **Paused** and the task count.", into two documentation pages:
as its own paragraph after the *Two kinds of cloud sessions* table in
`docs/devices.md` (FR-001, clarify Q2: A), and at the very end of the first
paragraph of section 7 in `docs/process.md` (FR-002, clarify Q1: A). No other
wording changes (FR-003, FR-004). This is a throwaway live test of automatic
continuation (#105); the pull request is closed without merging.

## Technical Context

- **Language/format**: GitHub-flavored Markdown; no code, framework, storage,
  or hosting. The issue's *Constraints* say documentation only.
- **Dependencies**: none new.
- **Testing**: no test files (the issue's *Technical direction*: "No tests are
  needed"). Each task's acceptance is checked with `grep -c` / `git diff`
  commands listed under Verification; they fail before the edit and pass
  after it. CI still runs `python3 -m unittest discover -s tooling/tests -v`
  and the other `ci.yml` jobs; this change doesn't touch what they check.
- **Target platform**: GitHub web and GitHub Mobile Markdown rendering.
- **Scale/scope**: 2 inserted lines (one paragraph, one sentence) in 2 files.

## Constitution Check

- **I. Specification before code**: spec clarified (1 round, passed) before
  this plan. ✅
- **II. Humans own decisions**: both placement choices came from @marvinbuss
  (clarify round 1). ✅
- **III. Test-first, verifiable acceptance**: every requirement has an exact,
  scriptable check (Verification below) that fails before and passes after the
  edit. No unit-test file, because there's no code; the issue rules tests out
  for this documentation-only change. ✅ (justified, not a violation)
- **IV. One issue, one feature, one branch, one PR**: only
  `specs/106-paused-status-docs/` and the two pages change. ✅
- **V. Separation of duties**: reviews by separate agents; a human decides on
  merge (here: close without merging). ✅
- **VI. Secure by default**: no code, workflows, or secrets. ✅
- **VII. Simplicity and traceability**: the simplest possible edit; rejected
  alternatives below; Conventional Commits ending `Refs #106`. ✅

Post-design re-check: unchanged, no violations.

## Design

| Task | File | Position | Change |
| --- | --- | --- | --- |
| T001 (Phase 1) | `docs/devices.md` | After the last table row (`\| Time limit \| ... \|`) of *Two kinds of cloud sessions*, before "Both kinds can run the full SDD pipeline" | New paragraph: blank line, the sentence, blank line |
| T002 (Phase 2) | `docs/process.md` | End of the first paragraph of `## 7. Implement and converge`, after "analyzed and approved again before anything else is built." | Append the sentence as a new line inside the same paragraph (no blank line before it) |

Rejected alternatives:

- Placing the `docs/process.md` sentence next to the existing pause wording
  (clarify Q1 option B): rejected by the human answer (Q1: A).
- Skipping `docs/process.md` because it already says this (Q1 option C):
  rejected by the human answer; acceptance criterion 2 stays.
- Prepending the sentence to the "Both kinds can run..." paragraph (Q2
  option B): it would alter that paragraph; rejected by Q2: A and FR-003.
- Rewrapping surrounding lines: would change existing lines and violate
  FR-003/SC-002.

## Verification

```bash
S="While a session is paused, the pull request's status block shows ⏸️ **Paused** and the task count."
grep -cF "$S" docs/devices.md docs/process.md        # 1 each (SC-001)
grep -B2 -A2 -F "$S" docs/devices.md                 # Time limit row, blank, sentence, blank, "Both kinds..."
grep -B1 -A2 -F "$S" docs/process.md                 # "...anything else is built." then sentence, blank line
git diff --stat origin/main -- . ':!specs/106-paused-status-docs'   # only the two pages (SC-003)
git diff origin/main -- docs/ | grep '^[-+][^-+]'    # only added lines, no removed lines (SC-002)
```

## Project Structure

### Documentation (this feature)

```text
specs/106-paused-status-docs/
├── spec.md
├── plan.md          # this file
├── research.md
├── tasks.md         # /speckit-tasks
├── gates.md
├── questions.md
└── checklists/requirements.md
```

No `data-model.md`, `contracts/`, or `quickstart.md`: there are no entities or
interfaces, and the Verification section above is the run guide.

### Source Code (repository root)

```text
docs/
├── devices.md       # T001
└── process.md       # T002
```

## Complexity Tracking

None.
