# Research: Controlled verification of the two locked review stages on #185

Design research only. Every observation below comes from reading
configuration and code on `main` at `8e65ebe` and #257 at `1bd0d58`.
Nothing was run, locked, dispatched or collected. Statements tagged
**ASSUMPTION** are unmeasured and are checked by the independent review
(criterion R6) and measured by the verification-round feature. Headings
D1–D13 name design decisions; R1–R9 always mean the review criteria of
[contracts/review.md](contracts/review.md) (Q17).

## D1. Deliverable form

- **Decision**: The feature delivers documents only, all inside
  `specs/258-locked-stage-verification/`: the procedure and its contracts,
  the offline fixture catalog, the review criteria, and later the
  independent review report and its approval record. It adds no code, no
  workflow and no test harness.
- **Rationale**: The maintainer asked for design only with no workflow
  implementation; Q1 puts the production change (verification mode) in a
  separate feature. Executable fixtures need the binding code that only
  that feature writes.
- **Alternatives considered**: An offline reference implementation of the
  binding rules with tests under `tooling/` (rejected: shared asset and
  implementation, both excluded here); a page under `docs/` (rejected: the
  procedure is specific to one incident and its review is bound to this
  feature's revision).

## D2. Request accounting (Q6)

- **Decision**: Three request kinds (verification, step, manual cleanup)
  and a run cap of 120 verification requests. Fixed phases reserve 40
  (V0 3, V1 9, V2 7, V3 10, V4 11); the two stages share at most 80 and each
  keeps #257's 60 requests and 20 pages per view. Before each send:
  sent + 1 + unspent later fixed allowances ≤ 120.
- **Derivation of the fixed phases** (one request each unless noted):
  - V0: `GET /rate_limit` (#257 Q43: first, counted in caps), run record,
    job record.
  - V1: authorization comment (body and edit state in one read), its
    author's permission, PR record (state, draft, head, repository), and
    five repository-wide lists of runs not completed, one per status
    (`requested`, `pending`, `waiting`, `queued`, `in_progress`, in that
    order; Q22). The competing triage, sweep and SDD gates runs for #185
    and the FR-009a candidates are taken from these lists locally. One
    spare, which never reads a second list page (a second page makes
    V1's coverage uncertain, which refuses the run, Q24). The reviewed digest file comes from the
    default-branch checkout. Total 8 + 1 spare = 9.
  - V2: REST timeline tail and GraphQL label-timeline tail (up to 3 pages
    each) for events after the cut-off, and the latest description edit
    as the FR-009a baseline (Q19). Total 7.
  - V3: rate limit, job record, PR head, REST tail, GraphQL tail, a second
    tail page in each view; for FR-009a: description edit history, the
    lock step's gates run job record, runs created since V1 started (Q22).
    Total 10.
  - V4: rate limit, job record, PR head and labels (one read), REST tail,
    GraphQL tail, a second tail page in each view, one spare; for FR-009a
    the same three reads as V3, covering the time since V3. Total 11.
  - The Q22 change replaced V3's and V4's three run listings by one each;
    the two freed reads per phase became the second tail pages, so the
    fixed phases stay at the 40 the maintainer chose.
- **Rationale**: Fixed reserves make the release confirmation impossible
  to starve, which Q6's "releases first" and FR-007 need.
- **Alternatives considered**: A fixed split of 46/47 between the stages
  (rejected: changes #257's per-stage cap that Q6 kept); counting step
  requests in the 120 (rejected: the unchanged steps can't route through
  the recording transport, FR-010); #257's 200 per run (Q6 C, not chosen).

## D3. Step-request estimate

- **Decision**: Pre-fund 250 step requests. **ASSUMPTION**, unmeasured.
- **Derivation from step code**:
  - Lock step `opening`: one dispatch, two run reads, two head checks,
    and `gh run watch` with its default 3-second interval for at most
    240 s, that is 80 refreshes; at two requests per refresh
    (**ASSUMPTION**: run and jobs) about 160. Subtotal about 170.
  - Release step in verification mode: one label removal (`gh pr edit`
    may issue a few lookups, **ASSUMPTION** at most 5), one PR read, at
    most 36 run listings (6 minutes at 10 seconds), at most 3 head
    checks, one rerun or dispatch. Subtotal about 46.
  - Total about 216; 250 keeps a margin.
  - Not included: the two FR-009 gates runs' own requests (PR and files
    reads, thread counts, label sync, status block, notify reads), which
    share the repository's token budget. Called G; not yet estimated
    (Q19). Until G is measured the pre-funding rule can't be applied and
    the run refuses (FR-017 blocker, Q16).
- **Rationale**: The 50 % headroom rule can only cover unchanged steps by
  funding them in advance.
- **Alternatives considered**: Ignoring step requests (rejected: the run
  could push the repository under its reserve with no check); routing the
  steps through the transport (rejected: changes the qualifying lock step,
  FR-001).

## D4. Rate-limit pre-funding

- **Decision**: Refuse at V0 unless REST remaining − (370 + G) ≥ 50 % of
  the REST limit and GraphQL remaining − 120 ≥ 50 % of the GraphQL limit.
  During the run, #257's per-send rule applies to verification requests.
- **Consequence**: At a 1,000-request hourly limit the run needs at least
  870 remaining even with G = 0, so it fits only a quiet hour for the
  repository's automation. Whether such an hour exists is the Q16 blocker,
  owned by the verification-round feature; a refusal never lowers the
  reserve.
- **Alternatives considered**: Per-send check only (rejected: it can't
  see the step requests).

## D5. Deadlines

- **Decision**: Each job reads its own start (`started_at`) from its job
  record and applies #257's rule per job: each request ends by the earliest
  of its stage deadline, its phase deadline and the job deadline minus the
  2-minute exit reserve.
- **Rationale**: #257 has one job and uses the run's `created_at`; this run
  has three sequential jobs (10 + 8 + 12 minutes), so a run-wide 10-minute
  deadline would cut the release job.
- **Consequence**: With the longest opening wait (V0–V2 by minute 2, then
  up to 4.5 minutes), S1 may get under 2 minutes before minute 8 and stop
  on `stage time cap`. That is a stop with release, never a retry.
- **Alternatives considered**: A run-wide deadline (rejected above);
  raising the lock job timeout (rejected: Q6 A keeps 10 minutes).

## D6. Publication reader under verification mode

- **Observation**: The publication guard (`Verify live decisions and
  handoffs before publication`) runs only when a decision ID or inline
  guards exist and reads the agent's detected output. A verification round
  has no agent, so the reader runs with inputs it never sees in a real
  round.
- **Decision**: The verification-round feature must show how the
  unchanged reader is invoked without an agent output. The independent
  review (R4 criterion) decides equivalence; if the reader can't run
  unchanged, or the review rejects it, publication stays unverified
  (FR-002).
- **Alternatives considered**: A synthetic agent output (rejected:
  substituted evidence, FR-001, FR-015).

## D7. Independent review (Q7, Q9)

- **Decision**: After #257 is approved and merged, the maintainer starts an
  agent from a model family different from the author's, plus the
  repository's spec-conformance reviewer. The author of this design is an
  Anthropic Claude model, so the review agent must come from another family
  (for example OpenAI GPT or Google Gemini); the report records both
  families. The report lives at `review/report.md` in this directory, is
  bound to the reviewed commit, and is approved by a maintainer comment
  naming that file and commit.
- **Reused #257 parts checked against the merged revision**: reviewed
  digest file and its version, recording transport, derivation, outcome
  set and reasons, caps mechanics, run authorization.
- **Alternatives considered**: Q7 B and C, Q9 B (not chosen).

## D8. Ordering against Level 1 (Q3)

- **Decision**: Every planned Level 1 run of #257 completes first, or the
  maintainer records that it won't run first. Afterwards Level 1 reports
  `observation changed` until a new reviewed digest version accounts for
  the own events.
- **Alternatives considered**: Q3 B (not chosen).

## D9. Gates-run effects and their attribution (Q19)

- **Observations** (configuration only, `.github/workflows/sdd-gates.yml`
  and `tooling/ci/notify.py` on `main` at `8e65ebe`):
  - The *Sync phase and needs-input labels* step removes every other phase
    label, adds the current one and adds or removes `sdd:needs-input` on
    the pull request and, in the same step, on the issue the ledger names.
    It writes with `github.token`, the same bot identity as the lock step.
  - The *Refresh the status block* step rewrites the description's
    `sdd-status` block when its generated content changed; a new gates run
    on the head changes the linked check evidence, so an edit is likely.
  - The *Notify* step runs `notify.py waiting` (a comment when something
    new waits on people) and `notify.py ready`, which, for an open,
    non-draft pull request such as #185, requests reviews from maintainers
    who have not yet been requested or reviewed since it became ready, and
    for a `copilot/` head may post a ready notice.
  - Label events and description edits carry the bot actor but no run ID.
- **Decision**: Permit only the label sync and the status-block refresh
  (Q19 A), counted separately. Attribute a bot change to an FR-009 gates
  run only by FR-009a: allowed kind of change, inside that run's recorded
  job interval, no other bot-writing run overlapping that interval, at
  most one change per label and one status-block edit per gates run. Description edits are read from the GraphQL edit history of
  the pull request body (**ASSUMPTION**: it exposes editor, time and the
  previous body for each edit within the cap). Comments, review requests
  and every unattributable change are `unexpected write`. The linked
  issue's routine label sync is part of the same permitted sync (Q23);
  it and every change after V4 are classified by the maintainer's
  post-run check (D11), never merely reported as not observed.
- **Overlap candidates (Q22)**: V1 lists every run that isn't completed,
  repository-wide, one list per status, so runs created before the window
  are included; V3, V4 and the post-run check list runs created since V1
  started. A bot-writing run from V1's lists counts as overlapping,
  because no later read bounds it. The lists are separate reads, not an
  atomic snapshot: a run can change status between them. At V1, a second
  page, a run in two lists or conflicting statuses make coverage
  uncertain, and the run refuses before any write (D13). A run that
  moves between statuses can also miss every list (statuses aren't
  monotonic: a run can go from `in_progress` to `waiting` and back), and
  nothing in the lists detects that. Until the independent review accepts
  a method that rules it out, V1's coverage counts as uncertain, so every
  run refuses at V1. After V1, a V3 or V4 list of runs created since V1
  that needs a second page makes every change that needs attribution an
  `unexpected write`.
- **Feasibility (open blocker, FR-017)**: unknown. Bot-writing workflows
  (triage, sweep, SDD gates, notify and others with write permission) run
  for other pull requests; any overlap with the gates run's interval stops
  the run, and so does any run already active at V1. Whether a complete
  overlap method exists (for example a per-workflow listing whose window
  covers the longest possible run) is part of this blocker; until the
  review accepts one, coverage counts as uncertain and every run refuses
  at V1 (FR-004, D13). Whether #185's gates run would request reviews or post a notice
  depends on live state the design doesn't read. The verification-round
  feature measures both, and if attribution is infeasible every gates-run
  write stops the run; FR-009a is never relaxed to make a run finish.
- **Alternatives considered**: Q19 B, permitting notices (not chosen);
  Q19 C, stopping on every gates-run write (not chosen, and the fallback
  if attribution is infeasible); attribution by bot identity alone
  (rejected: the shared identity doesn't prove which run wrote).

## D10. Authorization location and run binding (Q11)

- **Decision**: The authorization comment lives on a tracking issue of
  this repository named in the dispatch input, never on #185 or any pull
  request. #258 closes when this design merges, so the tracking issue is
  chosen with the verification-round feature (for example its own issue).
  The comment names the trusted triage workflow's next `run_number`; the
  run refuses before any write unless its own `run_number` matches with
  attempt 1.
- **Observation**: the triage workflow also starts on pull request reviews
  and label events of other pull requests, and runs whose jobs are skipped
  still take a run number. Predicting the next number is therefore
  fragile; a mismatch fails closed, consumes the authorization and needs a
  new one. That availability is an open blocker (FR-017).
- **Alternatives considered**: Binding by run ID (rejected: a run ID
  exists only after dispatch, so the comment would have to be written
  during the run); a comment on #185 (rejected: it is itself a write on
  the held pull request).

## D11. Post-run check (Q20, Q23)

- **Observation**: two gates runs can act after V4, when the run reads
  nothing: the release step's SDD gates rerun or dispatch, and the lock
  step's gates run if it was still running when the opening step stopped
  waiting after 240 s. Their *Notify* step can comment or request reviews.
  The linked issue's label sync happens in the same step.
- **Decision**: After every run, once the release job and every related
  gates run (the FR-009 gates runs and any FR-012 rerun) have finished,
  the authorizing maintainer makes one read-only check of at most five
  single-page reads: runs created since V1 started; #185's timeline, its
  description edit history and its record; the linked issue's timeline.
  Bot changes after V4 and on the linked issue are attributed under
  FR-009a with run intervals (run start to last update, a superset of the
  job interval). Anything else is `unexpected write (after window)` or
  `unexpected write (linked issue)`. The check is `complete` only when
  every read fits one page, every related run has finished and #185's
  window matches V3 and V4; an `incomplete` check or any unexpected
  effect blocks approval of the run report. The check is never repeated.
- **Rationale**: keeps the unchanged release step, adds no write and makes
  every effect on #185 and the linked issue observed.
- **Alternatives considered**: Q20 B, skipping the release's gates run
  (not chosen; the lock step's late gates run would still need a check);
  reporting post-window effects as `not observed` (rejected: the
  bounded-effects claim couldn't be checked); Q23 B, refusing unless the
  linked issue's labels already match (not chosen).

## D12. Unverified opening (Q21)

- **Observation**: the unchanged snapshot step runs only when the opening
  step verified its gates run's completion within 240 s. Otherwise the
  unchanged workflow also skips the agent and so publication.
- **Decision**: both stages `stopped` (`opening unverified`); S1 and S2
  don't run; V3, the release, V4 and attribution still run; the post-run
  check covers the lock step's gates run if it finishes after V4.
- **Alternatives considered**: Q21 B, running S2 anyway (not chosen: S2
  wouldn't observe the real publication stage, R4).

## D13. Uncertain V1 coverage (Q24)

- **Observation**: Q22 A made uncertain coverage an `unexpected write`,
  while FR-004 refuses at V1 unless coverage is certain; and coverage is
  uncertain until the independent review accepts a method. The lock-step
  gates run normally changes a phase label or the status block, so a run
  that locked with uncertain coverage would almost always stop.
- **Decision**: uncertain V1 coverage refuses at V1, before any write,
  with `overlap coverage uncertain`; no lock and no stage result. Only
  uncertainty found after V1 (a V3 or V4 run list that needs a second
  page) makes changes `unexpected write`, and in the post-run check it
  makes the check `incomplete`. Until a method is accepted every run
  refuses, and the feasibility blocker stays open (FR-017).
- **Alternatives considered**: Q24 B, taking the lock and treating every
  attributable change as `unexpected write` (not chosen: it spends the
  single-use lock and authorization on a run that can't attribute).
