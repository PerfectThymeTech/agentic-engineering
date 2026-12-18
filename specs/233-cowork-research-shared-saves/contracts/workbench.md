# Workbench interaction and helper contracts

- **Open**: accept an existing folder attachment, canonical link or mapped
  shared folder before asking about a new record. Resolve links using the
  host, not Python. `destination --root PATH` is read-only; support expected
  record ID and folder checks. Show identity, current cycle, access constraints
  and next step, never a claim of remote access from a local path. Do not
  create a missing record on resume. Never persist a signed sharing link.
- **Research**: `arch-research` takes a technical gap and safe product terms,
  returns the normal result envelope and cited product evidence or a named
  gap. Check web availability and policy, review the actual source, apply CP1
  before inclusion. A scoped spike needs separate opt-in and approval.
- **Rounds**: `question` supports starting technical rounds and explicitly
  continuing at a boundary. `budget`, `next`, `card`, `answer` and `stop`
  agree on counts, eligibility and history. The destination line precedes
  findings and open gaps. Stop or Continue is a process decision, not an
  information answer or a publication prompt. No selection means no advance.
- **Provisional**: `cycle provisional` prepares the early brief in private
  work only; make unknowns visible. Review the exact inputs and refresh the
  handoff. Existing review, gate and meeting checks apply. Never use this
  path to waive missing views for an actual design.
- **Transfer**: `cycle handoff` produces one verified private draft folder
  from reviewed work for the existing preflight/import flow. Reject stale or
  unverified content. Never transfer locks, private working metadata or CP8.
  Use a new folder outside the record and work tree. Do not overwrite.
- **Commit**: show `cycle summary` before a separate `cycle commit` with
  named confirmation. Abort on drift, check exact local results and keep
  manifest last. Return local verification separately from cloud status.
  Reconcile partial outcomes before any further publication.

Commands use existing JSON output, usage and error conventions. Changes
are distributed in every packaged helper. No upload endpoint is added.
