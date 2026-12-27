# Size analysis contract

## Read-only helper

Invoke `python3 .specify/extensions/agentic/scripts/python/size.py` from
the repository root. The installed script comes from the matching
`tooling/speckit/extensions/agentic` source. No writes, network calls,
command execution from content, or repository threshold options.

- `measure --feature-dir DIR` reads only `DIR/tasks.md`. Return JSON with
  `total`, `story_phases`, `largest`, `largest_phases` (titles and lines,
  including ties) and `exceeded` (`total`, `story_phases`, `largest` in
  that order, only for values strictly above 40, 4 and 15 respectively).
  Success includes both ordinary and oversized plans.
  With `--compare` read the verified answered dimensions as a JSON array
  on stdin and also return `added` (current minus answered). This comparison
  alone cannot establish that an answer is applicable.
- Use `##` sections and real `- [ ] Tnnn`, `- [x]` or `- [X]` task lines.
  Ignore fenced examples, comments, prose and nested headings. Mark story
  headings by explicit `User Story 1`, `User Stories 1–3` or `US1` tokens,
  not individual task labels. Shared setup, foundations, polish and
  convergence are not story phases. Count each nonempty story section once.
  Surface unclear classification for analysis rather than guessing.
- `check-proposal` reads one JSON object from stdin. `parent` holds the
  issue, pinned spec link, stable requirement IDs, criterion IDs and shared
  decision references, inventoried from the source **before** drafting.
  `slices` contains at least two rows with `id`, `title`, `scope`,
  `requirements`, `owns` (criterion → expected result), `depends_on`
  and `checks` (criterion references and observable test). Require real
  scope, acceptance and integration tests per slice. Validate references,
  reject cycles, duplicate IDs and conflicting owners, and check the union
  of ownership and check coverage against the independent inventory.
  Return ordered parallel groups of slice IDs and coverage by criterion.
- Invalid input (including missing/empty tasks, duplicate or unplaced
  task IDs, malformed structures or uncovered criteria) exits nonzero with
  actionable diagnostics, not an empty success. Never execute text or
  follow links supplied as data. Escape untrusted text for Markdown.

## One proposal and one decision

Measure after generation without asking; remeasure during each read-only
analysis pass. If oversized, include `SIZE` (MEDIUM advisory) once in the
complete scan before grouping. Keep unrelated findings separate. Show
measurements, locations and limits, then **A split / B keep one PR with
#176 checkpoints / C trim scope**, then one parent reference and the
validated table from [story 2](../spec.md#user-story-2---evaluate-a-complete-split-priority-p1).
Recommend according to actual independence, not a fixed default.

Verify semantics against the parent: rows must deliver independently
testable value after prerequisites and be safe in either order within a
group. If no safe cut exists, show the concrete obstacle and proposed
scope/dependency correction. Keep `SIZE` visible; do not recommend or
carry out an incomplete split. Correct the proposal before handoff.

Publish only through normal analysis between passes. Use the proposal's
commit permalink as the shared source for child drafts; include parent
issue, revision, requirement and decision links once. Neither this
reference nor the draft implies approval. Preserve the permalink and
original answer link in ledger history before replacing questions.

## Reconciliation and effects

- Use a dedicated canonical delivery decision and stable option text.
  Compare actual scope, dependencies, ownership, acceptance checks, shared
  decisions and options with the original human-reviewed basis. For
  count-only revisions keep the answered limit set in the premises when
  `current − answered` is empty. Otherwise show the added dimension and
  reopen. Never ratchet the baseline on an unanswered pass. Recheck
  evidence on every pass, including restarts and superseded rounds.
- In `decisions.py` distinguish a continuing checkpoint choice from
  remediation **only** for the dedicated single MEDIUM `SIZE` decision
  with the exact human keep resolution and matching options. Do not key
  this exception on ID alone. Preserve ordinary recurrence checks for
  every other obligation, including failed trim, mixed or high-severity
  findings. Missing verification, changed terms, stale replies, conflicts
  and explicit escalation must still prevent reuse.
- **Split:** record the source, stop with `awaiting=human`, analysis
  incomplete and approval pending. On resume honor the recorded stop.
  The maintainer opens each issue through normal SDD and closes the
  original draft unmerged; never close the parent as delivered.
- **Keep:** record checkpointed delivery as the resolution of the sizing
  choice and verify it on a fresh pass. This is not blanket risk acceptance.
  Independent risks and constitution conflicts retain their ordinary rules.
- **Trim:** do not infer removals. Obtain explicit scope, revise the spec,
  reopen its downstream gates, regenerate, remeasure and reanalyze. No
  choice creates, assigns or merges anything or substitutes for approval.
