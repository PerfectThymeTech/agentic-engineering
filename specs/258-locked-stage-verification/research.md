# Research: Controlled verification of the two locked review stages on #185

Design research only. Every observation below comes from reading
configuration and code on `main` at `8e65ebe` and #257 at `1bd0d58`.
Nothing was run, locked, dispatched or collected. Statements tagged
**ASSUMPTION** are unmeasured and are checked by the independent review
(R6) and measured by the verification-round feature.

## R1. Deliverable form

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

## R2. Request accounting (Q6)

- **Decision**: Three request kinds (verification, step, manual cleanup)
  and a run cap of 120 verification requests. Fixed phases reserve 27
  (V0 3, V1 7, V2 6, V3 5, V4 6); the two stages share at most 93 and each
  keeps #257's 60 requests and 20 pages per view. Before each send:
  sent + 1 + unspent later fixed allowances ≤ 120.
- **Derivation of the fixed phases** (one request each unless noted):
  - V0: `GET /rate_limit` (#257 Q43: first, counted in caps), run record,
    job record.
  - V1: authorization comment (body and edit state in one read), its
    author's permission, PR record (state, draft, head, repository), three
    run listings (triage, sweep, SDD gates for #185). The reviewed digest
    file comes from the default-branch checkout. Total 7.
  - V2: REST timeline tail and GraphQL label-timeline tail (up to 3 pages
    each) for events after the cut-off. Total 6.
  - V3: rate limit, job record, PR head, REST tail, GraphQL tail. Total 5.
  - V4: rate limit, job record, PR head and labels (one read), REST tail,
    GraphQL tail, and one spare for a second tail page. Total 6.
- **Rationale**: Fixed reserves make the release confirmation impossible
  to starve, which Q6's "releases first" and FR-007 need.
- **Alternatives considered**: A fixed split of 46/47 between the stages
  (rejected: changes #257's per-stage cap that Q6 kept); counting step
  requests in the 120 (rejected: the unchanged steps can't route through
  the recording transport, FR-010); #257's 200 per run (Q6 C, not chosen).

## R3. Step-request estimate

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
- **Rationale**: The 50 % headroom rule can only cover unchanged steps by
  funding them in advance.
- **Alternatives considered**: Ignoring step requests (rejected: the run
  could push the repository under its reserve with no check); routing the
  steps through the transport (rejected: changes the qualifying lock step,
  FR-001).

## R4. Rate-limit pre-funding

- **Decision**: Refuse at V0 unless REST remaining − 370 ≥ 50 % of the
  REST limit and GraphQL remaining − 120 ≥ 50 % of the GraphQL limit.
  During the run, #257's per-send rule applies to verification requests.
- **Consequence**: At a 1,000-request hourly limit the run needs at least
  870 remaining, so it fits only a quiet hour for the repository's
  automation.
- **Alternatives considered**: Per-send check only (rejected: it can't
  see the step requests).

## R5. Deadlines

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

## R6. Publication reader under verification mode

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

## R7. Independent review (Q7, Q9)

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

## R8. Ordering against Level 1 (Q3)

- **Decision**: Every planned Level 1 run of #257 completes first, or the
  maintainer records that it won't run first. Afterwards Level 1 reports
  `observation changed` until a new reviewed digest version accounts for
  the own events.
- **Alternatives considered**: Q3 B (not chosen).
