---
feature: 483-azure-workflows
gate: clarify
round: 1
status: answered
presentation_id: P483a
---

# Open questions: clarify round 1

These decisions need a person. The design assumes the recommended answers. Answer
with one pull request comment and the ID of this list, for example
`P483a Q1: yes, Q2: yes, Q3: B`. `yes` accepts the recommendation. Items that you
leave out stay open.

The approval to implement comes afterwards, as a separate question.

## Ready

## Q1: What is built now

**Question:** Does this feature have only what the first test in Azure needs? (scope)

Why it matters: Every line is a guess until then. What is built too early is built twice.

**Recommended:** Option A: the later part uses the same script and more jobs, so nothing is
thrown away.

| Option | Description |
| --- | --- |
| A | Yes. Now: check of a stage, `int` after each merge, one preview place with its report. Later, in one issue after the first test: `dev`, `tst`, `prd` with stored plan and approval, signed images, several places, an issue if `int` fails |
| B | Also `dev` now, right after `int`. About 25 lines more |
| C | Everything from the issue now. About twice the size |

Depends on: none. Covers: [plan](plan.md#what-the-first-test-needs).

## Q2: Deletions in `int`

**Question:** Does `int` continue if a merge deletes or replaces something, and only list it? (FR-007)

Why it matters: The issue says that the run stops and a person starts it again.

**Recommended:** Option A: `int` has only made-up data, and the change was reviewed. The stop
comes with `tst` and `prd`, where it protects something.

| Option | Description |
| --- | --- |
| A | Yes. The summary of the run lists what is deleted or replaced |
| B | No, it stops until a person allows it |

Depends on: none. Covers: [FR-007](spec.md#functional-requirements).

## Q3: How an agent learns the result

**Question:** Does the agent wait for the comment in its session, and nothing wakes it later? (FR-005, FR-011)

Why it matters: A round takes minutes. If the session has ended, nobody repairs a failure by
itself.

**Recommended:** Option A: it needs one line in the project's working rules and no code. How
long a round takes, and so whether waking pays off, shows in the first test.

| Option | Description |
| --- | --- |
| A | Yes. It waits up to 20 minutes and repairs *failed*. Otherwise the comment stays for the next session or a person |
| B | A failed round also starts a new session of the agent |

Depends on: none. Covers: [FR-005](spec.md#functional-requirements), [FR-011](spec.md#functional-requirements).

## Q4: Terraform's state of a preview

**Question:** Does the state of a preview stay on GitHub's machine, and the baseline loses the container and the permission for it? (FR-013)

Why it matters: It changes the Terraform that was merged with #482.

**Recommended:** Option A: the place is emptied by looking at Azure anyway. It is one permission
and one uncertain network connection less.

| Option | Description |
| --- | --- |
| A | Yes |
| B | No, keep it in Azure and delete it after each round |

Depends on: none. Covers: [FR-013](spec.md#functional-requirements).

## Q5: Terraform of a pull request

**Question:** Does it run without a filter of our own, protected only by the borders of the place and of GitHub's token? (FR-010)

Why it matters: Terraform can start programs on GitHub's machine. The outline of #476 refused
them.

**Recommended:** Option A: such a program finds only the sign-in of the place and a token that
can read. GitHub no longer lets it write into the caches of `main`. A filter is easy to trick
and would suggest a safety that it doesn't give.

| Option | Description |
| --- | --- |
| A | Yes. The guide names what such a program could reach |
| B | No, a program from `main` reads the plan and refuses them. About 60 lines more |

Depends on: none. Covers: [FR-010](spec.md#functional-requirements).

## Blocked

None.

## Settled

- Q1 to Q4: A. Q5: A, and code of a pull request runs only inside containers.
  [Answer by @marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/492#issuecomment-8212125213)
  on design `15ee6e897d6e5a58f02dccaacbad9025e7319ec3`. Details are in the
  [clarifications](spec.md#clarifications).
