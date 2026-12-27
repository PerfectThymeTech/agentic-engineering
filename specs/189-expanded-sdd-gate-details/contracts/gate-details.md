# Contract: Generated SDD status

Within the existing status markers, both new feature and bug proposals and
eligible refreshes present the following in order:

1. `### SDD status`, then the unchanged `Field | Status` table with Stage,
   Tasks, Next and Changes.
2. A blank line, `<details open>`, `<summary>Gate details</summary>`, a
   blank line, the existing ledger payload, a blank line and `</details>`.
   No supporting section intervenes. Keep the ledger's own context and
   `Gate | State | Notes` table, including all seven core rows, any extra
   review row, notes, icons and guidance. No second copy outside the toggle.
3. After a blank line, revision/check evidence, artifact links, open
   questions with reply instructions and the legacy advisory when present.
   Omit absent sections as before. Collapsing the ledger leaves these and
   the summary usable.

Do not change the proposal shape, title, marker or issue-reference rules,
attribution, checks for concurrent edits, skip behavior or assessment output.
Old eligible blocks change on normal refresh only; an identical second
refresh performs no write.
