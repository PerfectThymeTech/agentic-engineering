# Validate task evidence placement

From the repository root with Git and Python 3, run the focused subset of
the CI harness:

```sh
python3 -m unittest tooling.tests.test_validator_tasks tooling.tests.test_agent_rules tooling.tests.test_reapproval
```

After the reproducer, only new assertions about missing guidance should
fail. After the fix, all tests must pass. In particular the profile pointer
test must pass unchanged, and the real approval comparison must flag an
added indented result but not a tick with external evidence or a valid
appended follow-up. The convergence guidance assertion must fail on the
unfixed wrapper even if the tasks wrapper already contains the rule.

## Walk the generated instructions

After the preset push, verify **Spec Kit sync** succeeds. On its resulting
branch revision, inspect the `SKILL.md` files under
`.github/skills/speckit-{tasks,analyze,converge,implement}/`. Do not edit generated
files. Walk the [contract](contracts/evidence.md) with synthetic examples:

1. Request a baseline check and ID allocations. Before core generation,
   the rules must require a safe destination for both observations and still
   allow an indented expected outcome.
2. Substitute each row into a sample T001. On every analysis pass, before
   approval, expect three placement findings across the seven separate
   examples, with task, impact and proposed correction. No automatic rewrite.
   Separately check the convergence path below, without invoking either
   initial generation or analysis.
3. Treat the first row as already approved. Compare an initial session with
   a follow-up using only the shared instructions. Both must preserve the
   wording, tick T001 and put the synthetic result and ID ranges somewhere
   reviewers can find them outside the task list. Use the fixture, not a
   real approved list. Report the verification on the PR.

These are instruction checks, not a guarantee of model output.

## Independent convergence check (SC-004)

Start with the [sample follow-up](contracts/evidence.md#convergence-follow-up)
as the expected addition to a synthetic approved list. Walk the rendered
converge instructions with a missing check, a failed check and in-scope
human guidance, each requiring a result and ID allocations. For each:

- Require the rule before the append. Keep the check and expected outcome;
  use `gates.py log`, `research.md` or the PR for the observations. Reject
  a missing destination and all three task-list variants.
- Compare the original list with the result: the only addition is the next
  numbered phase with fresh IDs. Prior phases, including any previous
  convergence phase, stay byte-for-byte intact. Approval remains valid.
- After the work is complete, a clean pass must leave the list unchanged.
  A scope-changing answer must instead reopen the design gates.
