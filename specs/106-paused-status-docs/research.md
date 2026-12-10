# Research: Paused status in the device and process docs

## Insertion point in `docs/devices.md`

- **Decision**: A new paragraph between the *Two kinds of cloud sessions*
  table (last row *Time limit*) and the paragraph "Both kinds can run the full
  SDD pipeline…".
- **Rationale**: It's the only table on the page with a time-limit row, and a
  separate paragraph leaves all existing lines unchanged (clarify Q2: A).
- **Alternatives considered**: prepending to the next paragraph (changes an
  existing line; rejected by Q2: A).

## Insertion point in `docs/process.md`

- **Decision**: Append the sentence on a new line at the very end of the first
  paragraph of section 7, after "…analyzed and approved again before anything
  else is built."
- **Rationale**: Matches acceptance criterion 2 literally (clarify Q1: A); a
  new line in the same paragraph renders as part of the paragraph and changes
  no existing line.
- **Alternatives considered**: next to the existing pause sentence (Q1 B), or
  no change because the paragraph already mentions ⏸️ **Paused** (Q1 C); both
  rejected by Q1: A.

## Tests

- **Decision**: No test files; scripted `grep`/`git diff` checks in the plan.
- **Rationale**: Documentation only; the issue says no tests are needed.
- **Alternatives considered**: a unit test under `tooling/tests` asserting the
  sentence (adds code to a shared asset for a throwaway change; rejected).
