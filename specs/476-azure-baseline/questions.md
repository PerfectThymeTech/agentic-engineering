---
feature: 476-azure-baseline
gate: clarify
round: 1
status: answered
presentation_id: P476a
---

# Open questions: clarify round 1

**Answered** by [@marvinbuss on #482](https://github.com/PerfectThymeTech/agentic-engineering/pull/482#issuecomment-8204889381): yes to all five, with two additions
for Q1 and Q3. They are in the [clarifications](spec.md#clarifications).

These decisions need a person. The design assumes the recommended answers. Answer
with one pull request comment and the ID of this list, for example
`P476a Q1: yes, Q2: yes, Q3: B`. `yes` accepts the recommendation. Items that you
leave out stay open.

The approval to implement comes afterwards, as a separate question.

## Ready

## Q1: Border around preview places

**Question:** Do preview places get their own container environment and subnet in `int`? (FR-007)

Why it matters: Code that nobody has read runs there. In a network from a platform
team, the company network is usually reachable.

**Recommended:** Option A: agents can test without waiting for a person, and the
border is a network rule instead of attention.

| Option | Description |
| --- | --- |
| A | Yes. About 22 USD a month more and one more `/27` subnet. No click per preview |
| B | No, shared with `int`. A person releases each preview with a click |

Depends on: none. Covers: [FR-007](spec.md#functional-requirements), [FR-008](spec.md#functional-requirements).

## Q2: What happens to a place after the test

**Question:** Is a preview place emptied after each round? (step 2)

Why it matters: Going back to `main`, as the issue says, can leave things behind.

**Recommended:** Option A: it is the only way that always cleans up, and an empty
place costs nothing.

| Option | Description |
| --- | --- |
| A | Yes, before and after each round. Nobody can open the app afterwards; the report in the pull request stays |
| B | Only before the next round. People can look at the app until then, but unread code keeps running |

Depends on: none. Covers: [step 2](research.md#one-round-in-a-preview-place).

## Q3: Where the images come from

**Question:** Does each stage get its own Azure registry, into which Azure copies the image? (FR-005)

Why it matters: It decides whether private repositories work without a stored
password.

**Recommended:** Option A: one way for public and private repositories, and a
customer's stage doesn't depend on GitHub while it runs.

| Option | Description |
| --- | --- |
| A | Yes. About 5 USD a month per stage |
| B | No, images come directly from GitHub. Free, but only for public images |

Depends on: none. Covers: [FR-005](spec.md#functional-requirements).

## Q4: One or two features

**Question:** Do the workflows get their own issue and pull request after this one? (scope)

Why it matters: The repository's rule is one issue, one pull request.

**Recommended:** Option A: this part can be read and merged without the workflows,
and what we learn here goes into the second one.

| Option | Description |
| --- | --- |
| A | Yes. #476 ends with guide, Terraform and check; a new issue takes over the workflows |
| B | No, everything in one pull request |

Depends on: none. Covers: [Two steps](spec.md#two-steps).

## Q5: What switched off looks like

**Question:** Is a grey, skipped entry in the list of runs acceptable while Azure is off? (step 2)

Why it matters: GitHub can't hide it, because a workflow that starts after CI is
always listed. It costs nothing and doesn't show in pull requests. In this step,
there is no such entry.

**Recommended:** Option A: one variable turns everything on, as you asked.

| Option | Description |
| --- | --- |
| A | Yes. One entry for each CI run |
| B | No. The workflow files are in `infra/` and are copied to `.github/workflows/` to turn Azure on. No entry, but two copies at each upgrade |

Depends on: none. Covers: [FR-011](spec.md#functional-requirements), [step 2](research.md#start).

## Blocked

None.

## Settled

None. The three answers that the user gave in the issue are in the
[assumptions](spec.md#assumptions).

## Record of this list

```json
{"gate": "clarify", "revision": "commit:5bfd4eb92cbfae41c11392423774fa471a7e44d8", "presentation_id": "P476a", "ready_ids": ["Q1", "Q2", "Q3", "Q4", "Q5"], "prior_ids": []}
```
