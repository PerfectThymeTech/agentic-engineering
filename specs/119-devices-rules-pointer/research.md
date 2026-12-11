# Research: Point to the agents' rules in the devices guide

## Decision 1: Link destination

**Decision**: Link to the SDD agents' rules heading in `.github/copilot-instructions.md`.

**Rationale**: Clarification round 2 selected this destination after the original `.github/instructions/sdd-agents.instructions.md` file was removed on the stacked base branch. The heading exists in the current repository.

**Alternatives considered**:

- Restore or retain a link to `.github/instructions/sdd-agents.instructions.md` — rejected because the file does not exist on the current branch.
- Link to a general repository page — rejected because it would not land directly on the rules section chosen by the human.

## Decision 2: Link form and validation

**Decision**: Use a relative Markdown link from `docs/devices.md` to `../.github/copilot-instructions.md#sdd-agents-rules`. Verify the target path, fragment, and exactly-one occurrence with a targeted check.

**Rationale**: The specification requires a relative link. The fragment points directly to the SDD rules heading; checking its target in the branch avoids a URL that silently resolves against another branch. Existing CI does not configure a Markdown linter or documentation-link checker.

**Alternatives considered**:

- Absolute GitHub URL — rejected because the clarified requirement is a relative link and branch-local target validation is desired.
- Link without a fragment — rejected because it opens the beginning of a long instructions file rather than the intended rules section.

## Repository evidence

- `docs/devices.md` places the introduction before “What each client can do”.
- `.github/copilot-instructions.md` contains the `## SDD agents' rules` heading.
- `.github/workflows/ci.yml` runs repository checks but has no Markdown or documentation-link checker.
