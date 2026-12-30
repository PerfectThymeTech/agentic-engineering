# Feature Specification: Azure workflows, switched off

**Feature Branch**: `marvinbuss-azure-workflows-design`

**Issue**: #483

**Created**: 2026-12-30

**Status**: Approved

**Input**: [Issue #483](https://github.com/PerfectThymeTech/agentic-engineering/issues/483):
workflows for preview places, deployment and promotion. The user's goal, in his words:
"Azure deployments across various stages (int, dev, tst, prd)" and "give the agent some
environment to test with".

**Observed today**: The template has a guide and Terraform for Azure (#476), but nothing
deploys it. An agent can only test in its own session.

**Expected**: With one switch, a pull request is tested in a preview place, and `int`
follows `main`. Without the switch, nothing changes.

```sdd-scope
{
  "repair": false,
  "expected": "One switched-off workflow that tests a pull request in a preview place, reports there, and deploys main to int, plus a read-only check of a stage. A repository without Azure gets no check and no required setting.",
  "source": null,
  "impact": {
    "internalOnly": {"value": "no", "fact": "Projects created from the template turn the workflow on and prepare GitHub and Azure for it."},
    "intentChanged": {"value": "yes", "fact": "Deployments are new; issue #483 asks for them."},
    "interaction": {"value": "no", "fact": "No user interface changes. A pull request gets one comment with the result."},
    "interface": {"value": "yes", "fact": "The variable AZURE, the GitHub environments and the comment in the pull request are new contracts with projects and agents."},
    "data": {"value": "yes", "fact": "A round creates the storage of a preview and deletes it again. It holds only made-up data."},
    "access": {"value": "yes", "fact": "GitHub gets a sign-in to int and to the preview place."},
    "security": {"value": "yes", "fact": "Unread code from pull requests runs with the identity of a preview place."},
    "privacy": {"value": "no", "fact": "No personal data is handled; int and previews hold made-up data."},
    "breaking": {"value": "no", "fact": "Nobody has deployed the baseline of #476 yet, and everything is off by default."},
    "destructive": {"value": "yes", "fact": "Each round deletes everything in the resource group of the preview place, which holds nothing else."},
    "irreversible": {"value": "no", "fact": "Turning the variable off stops everything; each round builds the place again."}
  }
}
```

## Smaller than the issue

Nothing here can be tried in Azure yet. So this feature has only what the first test in
Azure needs. The rest is #493, for the time when the basics work (Q1). The
[plan](plan.md#what-the-first-test-needs) goes through each part of the issue.

## Clarifications

### Session 2026-12-30

Answers in [P483a](https://github.com/PerfectThymeTech/agentic-engineering/pull/492#issuecomment-8212125213)
(design `15ee6e89`). None of them approves the implementation.

- Q1: Does this feature have only what the first test in Azure needs? → A: A. Yes. The rest
  is #493.
- Q2: Does `int` continue if a merge deletes something, and only list it? → A: A. Yes
  (FR-007).
- Q3: Does the agent wait in its session, and nothing wakes it later? → A: A. Yes. The guide
  says that waiting is for projects that want the result before the pull request is ready
  (FR-011).
- Q4: Does the state of a preview stay on GitHub's machine? → A: A. Yes (FR-013).
- Q5: Does the Terraform of a pull request run without a filter of our own? → A: A. Yes, with
  one addition: it runs only inside a container, which gets its files and a short-lived proof
  for the sign-in of its place. Otherwise, a program could request a proof from GitHub that
  names `azure.yml` on `main` (FR-010).

Answers during the implementation:

- [Q9](https://github.com/PerfectThymeTech/agentic-engineering/pull/492#issuecomment-8212504300):
  May the check of a stage leave out what Azure reports clearly itself, and the comment the
  remark about the shared part? → A: Yes. It doesn't compare address ranges and says so. For
  given subnets, it still checks the delegation, because only the platform team can change it.

## User Scenarios & Testing *(mandatory)*

Acceptance scenarios: Each user story below has numbered ones, ten in total.

### User Story 1 - An agent tests its change in Azure (Priority: P1)

The agent pushes. After a green CI, a workflow deploys the change to a preview place, tests
it, and writes the result into the pull request. The agent never signs in to Azure.

**Why this priority**: It is what the user asked for, and the only way to find mistakes that
exist only in Azure before the merge.

**Independent Test**: Tests of the scripts with stand-ins for `az` and `terraform`; the round
itself in the first test in Azure.

**Acceptance Scenarios**:

1. **Given** a pull request that changes the app, **When** its CI is green, **Then** the
   place is emptied, the change is deployed and checked, the comment says passed or failed
   for this commit, and the place is emptied again.
2. **Given** a place in use, **When** two more pull requests are ready, **Then** both wait
   and run one after the other.
3. **Given** a waiting or running round, **When** the same pull request gets a newer green
   commit, **Then** the old round stops, and only the newest commit is reported.
4. **Given** a pull request that changes only the shared part of `int`, **When** its CI is
   green, **Then** the comment says that it can't be tested here, and nothing is deployed.

---

### User Story 2 - `int` always runs the newest `main` (Priority: P1)

**Why this priority**: Without `int` there is no shared part, and so no preview place.

**Independent Test**: Same as above.

**Acceptance Scenarios**:

1. **Given** a merge, **When** CI on `main` is green, **Then** the shared part and the app
   are deployed to `int` and checked, and GitHub's deployment list shows this commit.
2. **Given** two merges shortly after each other, **When** both are ready, **Then** `int`
   ends with the newer one.

---

### User Story 3 - A person sees what is missing in Azure (Priority: P1)

**Why this priority**: The first run needs many things from other people. Without a list,
they appear one at a time as errors of Terraform.

**Independent Test**: The check runs against recorded answers of `az`.

**Acceptance Scenarios**:

1. **Given** a settings file and a person who is signed in, **When** they run the check,
   **Then** it names each missing thing in one sentence with the exact Azure term, and
   changes nothing.
2. **Given** a complete stage, **When** the check runs, **Then** it says so and names what
   it can't see.

---

### User Story 4 - A repository without Azure notices nothing (Priority: P1)

**Why this priority**: The template must stay simple for everybody else.

**Independent Test**: Look at the runs and checks after the merge of this feature.

**Acceptance Scenarios**:

1. **Given** no variable `AZURE`, **When** CI ends, **Then** GitHub lists one grey, skipped
   run. No machine starts, and the pull request has no additional check.
2. **Given** such a repository, **When** it deletes the files that the guide names, **Then**
   everything else still works.

### Edge Cases

- An earlier round was cancelled and left something in the place.
- The place can't be emptied, or the sign-in fails. That is no work for the agent.
- Terraform from a pull request starts a program, or removes something from its state.
- A GitHub environment accepts other branches than `main`.
- The pull request was closed while it waited. Its round ends without a report.
- A pull request from a fork.
- `int` is deployed for the first time, before there was a merge and before `preview-1` exists
  in GitHub.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Everything MUST depend on one repository variable, `AZURE`. Without it, a
  repository MUST NOT get a check in its pull requests, a required setting or a running
  machine. One skipped entry per CI run is accepted.
- **FR-002**: Deployments MUST start only after a green CI or by hand, from a workflow file
  on `main`. Pull requests from forks MUST NOT start one.
- **FR-003**: A preview place MUST belong to one pull request at a time. The others MUST
  wait and not be dropped. A newer green commit of the same pull request replaces its older
  round.
- **FR-004**: A round MUST empty the place, deploy the app and its Terraform from the pull
  request, run the check of the app, and empty the place again. Emptying MUST look at what
  is in Azure, not at Terraform's state.
- **FR-005**: The pull request MUST have one comment with the newest result: passed, failed,
  not testable here, or not run. It names the commit and links to the log. Only *failed* is
  work for the agent. No result may block the merge.
- **FR-006**: After each merge with a green CI, `int` MUST follow the newest `main`: shared
  part, app, check. A person MUST also be able to start this by hand.
- **FR-007**: Before a change to `int`, the summary of the run MUST list what is created,
  changed, replaced and deleted. It doesn't stop for deletions (Q2).
- **FR-008**: An image MUST be built once per run and used by its digest. No password may be
  stored for it.
- **FR-009**: A read-only command MUST compare the settings of a stage with Azure and say in
  plain words what is missing. It runs with the sign-in of the person who starts it.
- **FR-010**: Code of a pull request MUST NOT get a secret, a right to write to GitHub, or a
  sign-in other than that of its place. On GitHub's machines, it MUST run only inside
  containers that get nothing but its files and a short-lived proof for this sign-in. A run MUST stop if a GitHub environment for Azure
  accepts another branch than `main`.
- **FR-011**: The guide MUST explain how to turn this on step by step, in the order of the
  first test, how an agent reads the result, and what isn't tested yet.
- **FR-012**: CI MUST test the scripts without Azure, in the existing check for `infra/`.
- **FR-013**: A preview place MUST NOT store Terraform's state in Azure, so the baseline no
  longer creates a container and a permission for it (Q4).

### Key Entities

- **Round**: one test of one commit in a preview place.
- **Result**: passed, failed, not testable here, not run.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Turning it on needs one variable and one GitHub environment per place or stage,
  with three values each and no secret.
- **SC-002**: After a green CI, nobody has to click for a preview or for `int`.
- **SC-003**: With `AZURE` off, a pull request has the same checks as before.
- **SC-004**: Workflow and scripts together have at most 480 lines without their tests.
- **SC-005**: Each part that nobody has tested in Azure is named in the guide, in the order
  in which the first test goes through it.

## Visuals

Visual decision: the flowchart in the guide stays; the text above it says which part exists
now. The steps of a round are a numbered list.

Diagram decision: required

## Assumptions

- `int` holds only made-up data, as the guide says.
- One preview place, as in the settings of the baseline.
- The app has the shape of the example: one image, with a check that runs as a job.
- Out of scope: any sign-in or deployment to Azure during this feature; `dev`, `tst` and
  `prd`; other shapes of apps.
