# Waiting comment contract

Preserve the existing mention line, other reasons, escalation count and
hidden marker. Only the escalation guidance changes. Example mixed case
(illustrative links and names):

> 2 escalated review threads. Open [Review decisions](https://github.com/octo/repo/pull/14#issuecomment-301).
> Post one new top-level PR comment with `triage:`, one action, 1–30
> distinct eligible IDs you choose and the current single-use code from
> the index. `apply` requests a fix; `resolve` verifies a landed fix;
> `reject` requires ` -- reason` after the code, shared by those IDs.
>
> - [E11](https://github.com/octo/repo/pull/14#discussion_r11) · reviewer · undecided · **Grouped or inline**
> - [E22](https://github.com/octo/repo/pull/14#discussion_r22) · another-reviewer · blocked fix · **Inline only** — reply `triage: apply` after the fix lands.
>
> In a thread, reply `triage: apply`, `triage: reject <reason>` or
> `triage: <instructions>`. Ask `triage: explain <question>` for detail
> without deciding. Use separate replies for different rejection reasons.

- **Current:** Keep one list even if every item is eligible. Never suggest
  a blanket command, paste a live code or reproduce review text.
- **Fallback:** Omit the link and grouped paragraph when no notified
  choice is usable. Show known links, names, statuses, “Inline only” and
  inline help. For count-only input direct readers to the PR's escalated
  conversations. For an already submitted decision, indicate its status
  rather than asking for a repeat.
- **Safety:** Build links from the configured GitHub server, repository,
  PR number and validated numeric IDs. Render original logins without
  `@` or active markup. Never interpolate comment-supplied URLs or bodies.
  If the enriched comment would exceed the posting limit, preserve the
  existing notice, count, marker and inline help rather than losing delivery.
