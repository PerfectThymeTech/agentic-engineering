# Contract: same-revision review publication

## Inputs and trust

Keep [existing commands](../../../docs/process.md#L579-L617) and inline
fallback. For one original grouped response, require the current single-use
code, one action, 1–30 distinct named eligible IDs, and a shared nonblank
reason only for `reject`. Keep newest eligible inline intent, explanation
and handoff rules. Reject ambiguous ordering, edits, hidden sources,
duplicate indexes, unconfirmed permissions and incomplete history. Unknown
access is not a denial permitting fallback to an older author.

Before every deterministic mutation reread the open non-draft same-repo PR,
branch/head, current writer ownership and competing work, original human
and permission, decision text and reason, thread state, full group context,
prior proof and observed effects. Require the verified opening gate run.
Do not trust a PR-supplied script, index prose or a dispatch actor in place
of the original author. Treat all text as data: escape markup, mentions,
commands and footer lookalikes, and construct links only to verified targets.

## Inline revision binding

For a new eligible inline acknowledgment, the sweep uses its existing
writer checks to save the [binding](../data-model.md) in the single
Actions-bot **Review decisions** index. Confirm the index ID, source ID,
thread node and root, and full head by fresh readback. Preserve pending
bindings across refreshes without replacing a grouped claim or rotating
its code. A binding is neither consent nor a thread outcome.

Absence from the index alone does not identify new work. Check the original
comment against authenticated PR and run history. If a prior attempt or
intervening head change cannot be ruled out, require reconfirmation rather
than creating a binding for the current head.

Before any inline thread write, including on native-event dispatch and
manual retry, the locked publisher must match that record to the original
human comment and current PR and repeat the live checks above. If interrupted
before the first reply, resume only with the same confirmed binding and
proven absence of the reply. An uncertain save or incomplete read blocks
publication. A missing or conflicting retry binding, changed head or changed
instruction requires fresh confirmation, never rebinding to the latest head.

## Locked batch

| Case | Result |
| --- | --- |
| Invalid selection, including one changed unselected entry | No member published. Explain the stale or uncertain context. |
| Proven `resolve` or `apply` requiring no edit | Confirm one attributed reply with a link to the original decision, landed fix, review and current passing jobs, then resolve if required. |
| Authorized `reject` with a clear reason | Credit the author, link the decision, preserve the reason and publish without a model. Never claim a fix. |
| Valid mixed group | Reserve all IDs. Publish proven members first. Send only outstanding judgment or edit work to normal triage, never another push for `resolve`. |
| Interrupted publication | On the next eligible check or manual retry, skip confirmed effects and perform only proven missing ones after fresh checks. Unknown effects block instead of blind retry. |

Carry the existing `Decision E…` source association, reply conventions and
trusted final workflow footer. Bind deterministic receipts to the full head,
source ID, root, action and producing workflow run/attempt. Require the
Actions bot, correct last footer, original unmodified reply and matching
trusted run. Confirm via live readback; do not treat a mutation request as
success. For a resolution, require a successful response for that thread
and observed resolved state, or equivalent authenticated history on retry.
If that cannot be shown after interruption, surface uncertainty.

Neither route can spend the other's reserved slots. Enforce at most 30
replies and 30 resolutions across the round, preserving grouped reservation
and overflow order. No automatic overflow round. No agent, detection or
push request when no normal work remains. Always release the owned lock
and refresh gates. Keep pending instructions blocking independently of
the conversation's open flag.

## Index, counters and Git

Refresh the one **Review decisions** comment. Show counts and revision
first, retain the current code and example when selectable, then human
actions before triage actions. Each stable ID shows [state](../data-model.md),
next step and available thread, human response, proof and reply links.
Preserve prior effects as history, not selectable open work. Respect the
existing index size bound; never offer partial selection on incomplete data.

Report attempted and confirmed writes by kind, actual model requests,
branch pushes, verified fixes and dismissals separately. Record unavailable
measurements as unknown. Count one logical round across mixed paths and
recovery, not per effect; preserve existing explanation and autonomous
limits. Do not use the legacy ledger counter to authorize work.

Never propose counter, acknowledgment or summary commits. Check the actual
outgoing commit series before any safe-output push. Reject standalone
ledger commits even inside a material series, uninspectable pushes, or
approval/history changes outside the authorized design. A necessary
ledger change travels in the same commit as its substantive change.
