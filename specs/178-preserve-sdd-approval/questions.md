---
feature: 178-preserve-sdd-approval
gate: clarify
round: 1
status: open
---

# Open questions: clarify round 1

Reply in one comment on [PR #224](https://github.com/PerfectThymeTech/agentic-engineering/pull/224)
starting with `@copilot`. Give each question a letter, `recommended`, or a
different answer in five words or fewer. These answers clarify the design;
they do not approve implementation.

## Q1: Evidence of approval

**Question:** How should we verify which revision the person approved? (FR-001)

Why it matters: The design can change between the request for approval and the commit recording the answer.

**Recommended:** Option A - Verify the reply against a single request naming the revision. This keeps “approve” usable without trusting a name in an editable ledger.

| Option | Description |
| --- | --- |
| A | Verify the person's explicit answer to a single approval request that identifies the exact revision. Require review if the link is uncertain. |
| B | Require the person's authenticated answer itself to name the exact revision, even when the request already identifies it. |

## Q2: Added work

**Question:** What should let a new task close a gap without asking for approval again? (FR-004)

Why it matters: A task can cite the right requirement but add an unrelated obligation.

**Recommended:** Option A - Allow only a fixed instruction to complete, correct or test an exact approved obligation. This rules out extra instructions under a familiar reference.

| Option | Description |
| --- | --- |
| A | Only append a fixed instruction to complete, correct or test an exact approved obligation, with its source and no extra scope. Send other wording for review. |
| B | Also accept free-form follow-ups when a verified human decision confirms the exact added text is within the original scope. |

## Q3: Separate contracts

**Question:** Which separate design documents should approval protect in addition to the specification, plan and tasks? (FR-001, FR-003)

Why it matters: A contract can change without a single word changing in the plan that refers to it.

**Recommended:** Option A - Include the feature's contracts directory. This covers contract changes without treating routine research notes as changes to the design.

| Option | Description |
| --- | --- |
| A | Include all files in the feature's contracts directory. |
| B | Include those contracts and the feature's data model. |
| C | Include only separate documents explicitly designated as binding by the approved design. |

## Q4: Reading the result

**Question:** What should a maintainer see first in the approval comparison report? (FR-007)

Why it matters: A retained approval must not look like a fresh validation result.

**Recommended:** Option A - Put the decision and next action first so readers can tell at a glance whether they need to intervene.

| Option | Description |
| --- | --- |
| A | Lead with decision, approved revision and next action. Below, show each affected document, location, change and rule. Show validation separately. |
| B | Lead with one row per document showing change, location, rule and decision. Follow with the approved revision, overall next action and separate validation status. |

## Q5: Safe typography

**Question:** Which punctuation changes should count as presentation alone in unambiguous ordinary prose? (FR-002)

Why it matters: A character that styles a word can have a different meaning in a command, identifier or measurement.

**Recommended:** Option A - Allow only straight and curly apostrophes between letters in a word. This avoids having to match quotation boundaries.

| Option | Description |
| --- | --- |
| A | Only straight and curly apostrophes between letters within a word, such as `don't` and `don’t`. |
| B | Also allow straight and matching curly double quotes around unchanged prose. |
| C | Allow only the paired double-quote change, not apostrophes. |

Neither prose wrapping nor typography rules apply to protected content or
uncertain cases. No option allows dropping a word, changing a number or
adding a new obligation without approval.
