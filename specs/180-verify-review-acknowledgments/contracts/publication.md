# Contract: offline classification and publication history

## Inputs and trust

`python3 -B tooling/ci/triage_report.py` reads one UTF-8 JSON
[snapshot](../data-model.md) from stdin. No network, model, credentials,
subprocesses, persistent writes or live workflow inputs. Exit 0 with one
JSON report for a readable snapshot, even when coverage is incomplete.
Reject malformed JSON, duplicate keys or an invalid envelope with exit 2,
a fixed diagnostic on stderr and no report. Never echo input on error.

- `pr` identifies the repository, number and branch; `head` is the full
  revision. `history` contains chronological thread comments and timeline
  events, actor permissions, recorded index and claim context, prior
  reviews, commits, runs, jobs, publication observations and body findings.
  `coverage` records which collections were completely and reliably read.
  For a fix other than the tested commit itself, commit records must connect
  it to that exact revision through recorded `parents` SHA lists. Earlier
  appearance in push history does not prove ancestry. Successful jobs in
  the cited run attempt must record `checkout: "head"` and the full `tested`
  SHA matching the instruction revision. The run head alone is not proof.
- Every thread comment and every `commented` timeline record must carry
  the [comment metadata](../data-model.md#comment-metadata): visibility
  and edit history. A mistyped value exits 2. A missing field makes the
  source `untrusted` even when its coverage is `complete`, so it cannot
  prove a grouped command, an index or claim, or publication evidence.
  An untrusted timeline yields a `history_gap` row and `complete` false,
  credits no grouped member and leaves dependent effects `uncertain`.
  A grouped command recorded as minimized or edited (`last_edited_at`
  set, or `updated_at` other than `created_at`) earns no credit in
  selection or historical attribution; see the
  [value rules](../data-model.md#comment-metadata).
- All conclusions are conditional on the recorded observations. Replay
  cannot authenticate an arbitrary file against GitHub. Do not accept a
  caller-provided verdict flag, a quote or a URL as evidence. Check the
  original records against one another. Never feed results into live gates.
- Apply the [existing decision rules](../spec.md#deferred-functional-requirements)
  of FR-002 and FR-003, including unselected group context. Never consume,
  retire, rotate or re-present a claim. A valid group may have mixed proof.

## Report

Return `head`, `complete`, `items` and `effects`. Preserve stable input
order and separate current and historical revisions. Use local ordinals to
associate entries; never print raw history, identities, reasons supplied
by people or private IDs. Construct only validated public GitHub links for
the matching PR instruction, thread, review, commit, jobs and resulting
reply when available. Omit unsafe links and JSON-escape output. A grouped
instruction link needs a recorded `minimized: false` on its response;
otherwise omit only that link and keep the row, reason, effects and
independently verified thread links.

Each item includes the [classification fields](../data-model.md).
Use these fixed values for state, reason, next actor and missing step:

| State | Reason | Actor | Step |
| --- | --- | --- | --- |
| `proven_fix` | `matching_proof` | `none` | `none` |
| `reasoned_dismissal` | `explicit_reason` | `none` | `none` |
| `outstanding` | `missing_reason` | `maintainer` | `supply_reason` |
| `outstanding` | `missing_proof`, `edit` or `judgment` | `triage` | `review` |
| `reconfirmation_required` | `unclear_claim`, `stale`, `unauthorized` or `invalid_selection` | `maintainer` | `reconfirm` |
| `incomplete` | `history_gap` | `triage` | `obtain_history` |
| `awaiting_integration` | `unsupported_identity` | `integration` | `check_185` |

Report each body-only or #185-specific finding separately. A timeout,
missing page or rate limit sets `complete` false even if no items can be
enumerated. Never report an unknown total as zero. When claim state is
unclear, retain `unclear_claim` alongside any coverage gap. This includes
a missing or unbound index and a bound claim that conflicts with a newer
eligible response, even when the timeline is untrusted.

## Effect readings

Read `reply` and `resolution` separately for each instruction and thread.
Match revision, source, root, action and proof or reason to the originating
run and attempt. A reply needs a visible unedited Actions-bot observation
whose final gh-aw footer identifies `sdd-review-triage` and matches the run.
If the footer names only a run, complete run history must identify a single
attempt for it.
Resolution needs an attributable success and observed thread transition,
not merely a closed conversation. Record an independent transition in
`history.timeline` with `event: "review_thread_resolution"`, matching `source`,
`root`, `thread`, `revision`, `run` and `attempt`, and `before: false` and
`after: true` for the thread's resolved state. A publication receipt is not
this observation. Deduplicate repeated observations.

Report `confirmed` only with the matching evidence, `absent` only with
complete trustworthy evidence of absence, and `uncertain` for conflicting,
untrusted or incomplete observations, including lost confirmation without
readback. Flag uncertainty as blocking and name the missing observation.
No reading requests a retry. Never count an earlier revision as current.
