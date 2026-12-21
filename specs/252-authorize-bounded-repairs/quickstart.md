# Validate bounded repairs offline

After implementation, use a clean checkout, Python 3, Git and Bash.
Run from the root with temporary repositories and synthetic GitHub records;
never target a live PR, dispatch work or change repository settings.

```sh
python3 -m unittest tooling.tests.test_repair tooling.tests.test_convergence tooling.tests.test_gates tooling.tests.test_pr_state.StatusBlockTest -v
python3 -m unittest tooling.tests.test_auto_continue tooling.tests.test_ci_recovery tooling.tests.test_readiness tooling.tests.test_agent_rules -v
git diff --check
```

1. **Decision:** Follow the [baseline](research.md) first. Expect a
   failing regression before implementation. Check one stable PR question
   after the stop, including current tested inputs and a refusal option.
   Replay an earlier instruction, duplicate delivery, supersession, edited
   or forged sources and incomplete reads. Conflicting replies need a fresh
   question listing each; only a new answer to it decides. Assert no
   unauthorized writes.
2. **Bounds:** Give two defects the same task. Select none, one, then
   both in fresh fixtures. Require exactly the selected correction set.
   Demonstrate broken ordering still fails and a stale generated digest
   fails before regeneration. Refuse an unrelated generated change. Split
   the defects across tasks and require new authorization at a new head.
3. **Race:** Without proven writer identity or changed-head rejection,
   stop before any edit. Vary head, base, attempt, original approval, scope,
   writer, competing work and limits between preflight and publication.
   Move the head between the last check and publication: expect rejection,
   no consumption and no retry. Interrupt before, during and after a push.
   Confirm no replay, duplicate work, reset or grant transfer. Exercise
   both verified resume and manual stop.
4. **Completion:** Feed equal counts with different lock histories,
   unresolved findings, old success, missing results and failed queue
   checks. None may pass as current agreement. Check the separate Next
   and Blockers rows and details. Compare with legacy and clean controls.
   Only fresh full evidence can restore ordinary convergence.
5. **Revision 2 (review on #265):** Change the upstream CI result without
   changing the request or head: the defect is disproved, retired without
   a grant, and other defects stay. Reuse a question from an earlier
   episode: refused. Name another approved feature: refused. Accept only a
   one-line reply comment; refuse the same instruction inside quotes, code,
   HTML attributes, comments or reference definitions. Missing approval
   receipt, a live-only approval, an applicable open decision or an
   uncertain thread each stop; an unrelated thread only shows in Blockers.
   A D1-only grant on a file D2 also uses stops; agent-supplied extra paths,
   gate rewrites, hold clearing, symlinks and escaping paths are refused.
   A new attempt of the same run, a fresh workspace after a recorded send
   and a missing publication record each stop; nothing is pushed after an
   uncertain send. A missing default-branch helper stops before any write.
   A committed `verification-due` ledger reaches the full pass without a
   second decision. Free-form `next=eligible` text, a proof older than the
   latest entry into `verification-due` and a proof on another tree fail
   on the merge, queue and readiness paths alike; the canonical record on
   the assessed tree passes.

Use the repository's [Spec Kit sync](../../.github/workflows/speckit-sync.yml)
generation and smoke steps for the changed sources. Compare the installed
helpers, rendered skills and manifest digests against final bytes. With
the [CI prerequisites](../../.github/workflows/ci.yml) run the full harness:

```sh
python3 -m unittest discover -s tooling/tests -v
shellcheck tooling/speckit/extensions/agentic/scripts/bash/*.sh tooling/repo/*.sh
python3 tooling/ci/check_action_pins.py
gh aw compile --validate --no-check-update
```

Include CI's `Invoke-ScriptAnalyzer -Path tooling -Recurse -Severity Error,Warning`
and pinned actionlint step on non-lock workflows. Check the actual required
hosted results separately. Log observed outcomes in the ledger or PR, not
in task descriptions. These are planned checks, not evidence of passage.
