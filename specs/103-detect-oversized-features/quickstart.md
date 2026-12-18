# Validate size analysis after implementation

Use Python 3 and a disposable checkout with the synced agentic extension.
Run from the repository root. No GitHub writes or credentials are needed.

1. Run `python3 -m unittest tooling.tests.test_feature_size tooling.tests.test_sdd_decisions tooling.tests.test_validator_tasks`.
   Expect the [six plans](spec.md#user-story-1---see-review-risk-before-approval-priority-p1)
   to yield 0, 0, 1, 1, 1, 1 size findings. Check that a setup phase of
   16 triggers, completed tasks count, empty phases and examples do not,
   and invalid inputs fail without writes.
2. Run `python3 .specify/extensions/agentic/scripts/python/size.py measure --feature-dir specs/103-detect-oversized-features`.
   Compare with the task list, including checked tasks. Expect no exceeded
   limits for the original plan and no additional analysis question.
3. Replay the report exports example in a disposable feature: use four
   story phases of 15, 10, 9 and 7 tasks. Inspect the analysis report for
   one `SIZE`, counts first, all three choices and one table. A and B can
   merge in either order; C waits for both. Remove AC4's check without
   changing the parent: expect a named coverage error. Try a cycle and
   conflicting ownership; neither proposal should pass.
4. Replay a sourced keep decision in the tests, including a restart. Add
   one task to the last phase: 42/4/15 keeps the prior answer. Move one
   task to the first: 42/4/16 asks once. Separately change B to depend on
   A, or remove original evidence; neither can reuse an unchanged answer.
5. Inspect split, keep and trim handoffs against the [contract](contracts/size.md).
   Check no issue mutations, no original draft merge and no implicit approval.
   Verify the committed generated skills and manifest digests per
   `tooling/speckit/presets/agentic-sdd/README.md` after sync.
