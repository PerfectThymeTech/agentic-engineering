# Data model: Decide review findings from direct GitHub replies

Every entity is a view over existing GitHub objects. Nothing new is
stored (FR-001).

## Finding occurrence

| Field | Source | Notes |
| --- | --- | --- |
| `pr` | PR number and URL (`{server}/{repo}/pull/{n}`) | Every link must start with this URL (wrong-PR case). |
| `thread` | GraphQL review thread `id`, `isResolved` | The thread's current resolution is read, but it's never consent. |
| `root` | First thread comment `databaseId` | Shown as `E<root>`. |
| `escalation` | Latest trusted reply that starts with `🙋 **Escalated` | Optional. A newer escalation starts a new occurrence. |
| `root_edited`, `escalation_edited` | `lastEditedAt` | If either is later than the decision, the decision is stale (FR-001). |

## Decision

| Field | Source | Validation |
| --- | --- | --- |
| `kind` | `inline` or `grouped` | — |
| `url` | Inline: `…#discussion_r<id>`. Grouped: `…#issuecomment-<id>`. | Inline must be a comment in this thread. Grouped must be a verified command naming `E<root>`. |
| `action` | Inline: `apply`, `reject`, `explain`, `instructions` (`_kind`). Grouped: `apply`, `resolve`, `reject`. | The current syntax applies (`DECISION`, `triage_decisions.COMMAND`). |
| `login` | Author | `__typename == "User"`, `decides(login)` (write access, not blocked). Grouped commands also need `original_response` and must not be posted via an app. |
| `created`, `edited` | `createdAt`, `lastEditedAt` | Not minimized. The newest valid decision wins; ties go to the later comment. |

A marker, a label, an index entry or a thread resolution is never a
decision (FR-002).

## Outcome receipt

| Field | Source | Validation |
| --- | --- | --- |
| `trusted` | `is_triage_reply`, `lastEditedAt`, `isMinimized` | True only when `is_triage_reply` is true, the reply is unedited and it isn't minimized. Any other reply is never a receipt. |
| `links` | Its link lines (see the [contract](contracts/decision-rule.md#link-lines)) | The set of decisions named, per the format table below. Every link must name this PR (`Finding occurrence.pr`). |
| `outcome` | Reply body | One of the outcomes below, valid only for the listed actions. |

| Format | `links` |
| --- | --- |
| New: one or more link lines that all name the same decision | `{decision}`, or `∅` for `Decision E<root>: none` |
| Conflicting link lines | Invalid. The finding is *needs a human* (`conflict`). |
| Legacy: no link line | No links. Any earlier unlinked decision is ambiguous (FR-008). |

| `outcome` | Body evidence | Valid for action |
| --- | --- | --- |
| Fix | `Applied in …` and `Evidence: passed at `<sha12>`: …`, or `on matching patch: …` | `apply`, `instructions` |
| Rejection | `Not applied: <reason>` | `reject`, `instructions` |
| Existing fix | `Applied in …` and `Evidence: passed at `<head12>`: …` | `resolve` (grouped) |
| Answer | `💬 **Explained** ([question](<url>)):` | `explain` |
| Handoff | Escalation with a `Handoff E<root>:` receipt | `apply`, `instructions`, grouped `apply`/`resolve` |

## Finding state

Fields: `state` (`human`, `follow` or `handled`), `reason` (only for
`human`), `decision` (only for `follow`) and `receipt` (only for
`handled`). Only the field for the state is set; `decision` and
`receipt` may be none, as below.

| `state` | Field | Meaning |
| --- | --- | --- |
| `human` | `reason` ∈ {`escalated`, `handoff`, `legacy`, `edited`, `stale`, `conflict`, `unproven`} (`unproven` only for `reject`, `resolve`, `instructions` and `explain`; an unproven `apply` stays `follow`) | A person must decide. The finding is linked, with one action: post a fresh `triage:` reply in the thread, or name `E<root>` in the grouped index. |
| `follow` | `decision` (or none, for an untriaged open thread) | Triage must carry out the decision, or triage the new finding. A linked `apply` reply without a verified fix keeps the same decision here. A grouped decision acts only through its own claim; outside it, the finding is linked for a fresh grouped or inline decision and never replayed (P283c Q13). |
| `handled` | `receipt` (or none) | Nothing is pending. An open thread still counts as unresolved in gates until it's resolved. |

### Transitions

```text
(new open thread, no trusted reply) ── follow(None)
follow(None) ── triage escalates ──────────────────────────────▶ human(escalated)
follow(None) ── triage fixes/answers, no decision ──────────────▶ handled
human(*)     ── authorized decision D ──────────────────────────▶ follow(D)
follow(D)    ── trusted reply links D + valid evidence ─────────▶ handled
follow(D)    ── trusted reply links apply D, no verified fix ───▶ follow(D)        (US1 scenario 4)
follow(D)    ── trusted reply links D as a handoff/escalation ──▶ human(handoff | escalated)
follow(D)    ── answer to explain D ────────────────────────────▶ human(escalated) if escalated, else handled
follow(D)    ── new-format reply links other/none ──────────────▶ follow(D)        (Q4)
follow(D)    ── newer decision D' ──────────────────────────────▶ follow(D')
any linked D ── D edited after its linking reply ───────────────▶ human(edited)    (Q3)
legacy D     ── later legacy reply(ies), no link ───────────────▶ human(legacy)    (Q2)
handled      ── newer escalation (new occurrence) ──────────────▶ human(escalated)
D            ── root/escalation edited after D ─────────────────▶ human(stale)
D linked     ── evidence missing or wrong, D isn't `apply` ─────▶ human(unproven)
```

## Read result (all readers)

| Field | Notes |
| --- | --- |
| `head` | PR head. The read is rechecked at the end and stops with "PR head changed". |
| `threads` | Every page, deduplicated and ordered. On any gap, `HistoryIncomplete` stops the reader before any count, dispatch or write (FR-009). |
| `timeline` | Issue comments only (grouped commands and the index). Label events are ignored for attribution. |
| `report` | `Review history: {"reader", "revision", "head", "coverage", "reason", "labels": "removed"}` |
