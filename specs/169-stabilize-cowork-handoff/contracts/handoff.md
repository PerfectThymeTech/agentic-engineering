# Handoff contract

1. `cycle preflight --record BASE --draft OUTPUT --user OPERATOR` checks the
   exact overlay without acquiring the base lock or publishing a working
   copy. Success means verified pending import, not commit or independence.
   A pre-review check against the base distinguishes outstanding review from
   blocking defects; it cannot grant transfer. Missing proof fails closed.
2. `cycle import` repeats verification before returning a locked pending copy.
   `cycle stage` is private, unverified, unlocked, with a fresh-review
   requirement and no fourth pass. Invalid status, build or history cannot be
   laundered through either route. Require separate CP8 for publication.
3. `question card --format native --mark-asked` emits the full title,
   context, exactly five named options and one freeform field. Map native
   Skip explicitly, save and verify state before proceeding. Explain repeats
   the same card. Never infer a response from silence.
4. Selection, acceptance and disposition commands and import must enforce
   the same dependency and actor checks. Scripted routing stays nonbinding.
5. Refresh dependent content before review; verify final output without
   rewriting it. Pending summary order: status, blockers and owners, choices
   (effective vs proposed), linked views. Leave committed pages unchanged.
6. Return nonzero with actionable diagnostics on invalid input; keep the
   base and draft unchanged on refusal. Never report unobserved UI, reviewer
   independence, image quality or distributed exclusion as verified.
