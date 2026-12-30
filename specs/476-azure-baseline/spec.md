# Feature Specification: Azure baseline, guide and Terraform, switched off

**Feature Branch**: `marvinbuss-azure-baseline-design`

**Issue**: #476

**Created**: 2026-12-30

**Status**: Draft, waiting for the approval

**Input**: [Issue #476](https://github.com/PerfectThymeTech/agentic-engineering/issues/476):
Azure deployments across stages with preview places for agents.

**Observed today**: The template has nothing for Azure. Each project would build
its own network, stages and permissions.

**Expected**: A project that uses Azure starts from a small, checked example and
a guide that an architect understands. A project that doesn't use Azure notices
nothing.

```sdd-scope
{
  "repair": false,
  "expected": "A guide and a Terraform baseline for four stages, checked in CI with mocked services. Nothing is deployed, and a repository without Azure sees no difference.",
  "source": null,
  "impact": {
    "internalOnly": {"value": "no", "fact": "Projects created from the template read the guide and use the Terraform."},
    "intentChanged": {"value": "yes", "fact": "Support for Azure is new; issue #476 asks for it."},
    "interaction": {"value": "no", "fact": "No user interface changes. The guide has one overview diagram."},
    "interface": {"value": "yes", "fact": "The settings file of a stage is a new contract between a project, the Terraform and the later workflows."},
    "data": {"value": "no", "fact": "No existing data is read or changed; this step deploys nothing."},
    "access": {"value": "yes", "fact": "The baseline defines what each identity may do in Azure."},
    "security": {"value": "yes", "fact": "Later, unread code from pull requests runs in the preview places that this baseline separates from the rest."},
    "privacy": {"value": "no", "fact": "The stages for testing hold only made-up data; no personal data is handled."},
    "breaking": {"value": "no", "fact": "Only new files and new sections; no existing setting or check changes."},
    "destructive": {"value": "no", "fact": "Nothing is deployed or deleted in this step."},
    "irreversible": {"value": "no", "fact": "Removing the new files undoes the change."}
  }
}
```

## Two steps

| Step | Content | Where |
| --- | --- | --- |
| **1. This feature** | Guide, Terraform baseline, its check in CI, review rules | #476 |
| **2. Next feature** | Workflows for preview places, deployment and promotion, and their helpers | #483 |

The design of both steps is here, because step 1 only makes sense if step 2 fits
on it. The requirements below cover step 1. What is planned for step 2 is in
[research.md](research.md#step-2-the-workflows).

## Clarifications

### Session 2026-12-30

Answers from [@marvinbuss on P476a](https://github.com/PerfectThymeTech/agentic-engineering/pull/482#issuecomment-8204889381)
(design `5bfd4eb9`). None of them approves the implementation.

- Q1: Do preview places get their own container environment and subnet in `int`? → A:
  A. Yes. If the platform team gives no third subnet, there are no preview places and
  everything else works (FR-007, FR-013).
- Q2: Is a preview place emptied after each round? → A: A. Yes, before and after (#483).
- Q3: Does each stage get its own Azure registry? → A: A. Yes. `Basic` by default;
  one optional setting for `Premium`, with a private endpoint in the existing subnet
  and without public access (FR-005, FR-014).
- Q4: Do the workflows get their own issue? → A: A. Yes, #483.
- Q5: Is a grey, skipped entry acceptable while Azure is off? → A: A. Yes. It comes
  only with #483 (FR-011).
- Q6: What if the platform team gives only one subnet? → A: The containers use it, and
  the storage of the example is reachable from outside with a sign-in, as the issue
  describes. Not possible for `prd`, for previews or with a `Premium` registry
  (FR-013) (agent decision Q6).
- Q7: Which network rights does the identity of a place get? → A: One narrow role that
  the project defines: create private endpoints, join a subnet, join a DNS zone. The
  ready-made network role could also create public addresses or gateways (FR-008)
  (agent decision Q7).
- Q8: Does the check run when an upgrade of the template changes `infra/`? → A: Yes, in
  that pull request only (FR-011) (agent decision Q8).
- Q9: Do several preview places share one container environment? → A: No, each has its
  own environment and subnet. Otherwise unread code of two pull requests could call
  each other. With one place, the default, nothing changes (FR-007) (agent decision
  Q9).

Answers from [@marvinbuss on the first review](https://github.com/PerfectThymeTech/agentic-engineering/pull/482#issuecomment-8208905377)
(Q16) and [on the two sentences here](https://github.com/PerfectThymeTech/agentic-engineering/pull/482#issuecomment-8208992958)
(Q17):

- Q16: How are the six open findings settled? → A: The identity of a stage may grant
  only the roles in the data model, to technical accounts. The addresses inside an
  environment stay allowed, but only the four reserved ranges (FR-007). A public `int`
  and previews exclude each other. No subnet is used twice. The base layer checks what
  the role for private endpoints allows (FR-008). The check doesn't start because of its
  own file (FR-010, FR-011).
- Q17: May FR-007 and FR-010 say so? → A: Yes, as proposed.

## User Scenarios & Testing *(mandatory)*

Acceptance scenarios: Each user story below has numbered ones, ten in total.

### User Story 1 - An architect prepares Azure for a project (Priority: P1)

An architect without deep DevOps knowledge reads one guide. Afterwards, they know
which stages exist, what the platform team has to provide, what the project does
itself, and what nobody has tested yet.

**Why this priority**: Without the right network and permissions, nothing else
works, and other teams have to provide them.

**Independent Test**: Read `docs/azure.md` alone and write the request to a
platform team from it.

**Acceptance Scenarios**:

1. **Given** a company whose platform team provides networks, **When** the
   architect reads the guide, **Then** one table shows at a glance which subnets of
   which size each stage needs, and a second one lists everything else with the exact
   Azure terms and permissions.
2. **Given** the guide, **When** the architect looks for what is untested,
   **Then** one section names every such part.

---

### User Story 2 - A project describes its stages (Priority: P1)

A project fills in one settings file per stage. The Terraform fits all three kinds
of networks without a change in its code.

**Why this priority**: This is the baseline that everything else uses.

**Independent Test**: Run the Terraform tests with mocked services for each
settings file and each kind of network.

**Acceptance Scenarios**:

1. **Given** a network from the platform team, **When** the project enters its ID
   and free address ranges, **Then** the plan creates the subnets in it and no
   network. Without previews in the settings, it has no preview places.
2. **Given** subnets from the platform team, **When** the project enters their
   IDs, **Then** the plan creates neither network nor subnets.
3. **Given** a project without a platform team, **When** it chooses `create`,
   **Then** the plan creates the network, its subnets and the private DNS zone.
4. **Given** settings that don't fit together, **When** the plan runs, **Then** it
   stops with a sentence that names the setting to correct.

---

### User Story 3 - A pull request can later be tested safely (Priority: P2)

The baseline prepares preview places in `int`. Unread code can change everything
in its place, and nothing outside it.

**Why this priority**: The previews themselves come with step 2, but their borders
are part of the base layer and hard to change afterwards.

**Independent Test**: The Terraform tests check the network rules and the complete
list of permissions of a place.

**Acceptance Scenarios**:

1. **Given** a preview place, **When** its container calls an address in the
   company network or an app of `int`, **Then** a network rule blocks it.
2. **Given** the identity of a place, **When** Terraform from a pull request tries
   to change `int`, the network or a permission, **Then** Azure refuses it.

These two behaviors can only be proven in Azure. In this step, the tests check the
rules and permissions themselves.

---

### User Story 4 - A repository without Azure notices nothing (Priority: P1)

**Why this priority**: The template must stay simple for everybody else.

**Independent Test**: Look at the runs and checks of a pull request that doesn't
touch `infra/`.

**Acceptance Scenarios**:

1. **Given** a repository that doesn't use Azure, **When** a pull request changes
   nothing in `infra/`, **Then** no Azure run starts and no check is added.
2. **Given** such a repository, **When** it deletes `infra/`, `docs/azure.md` and
   the check, **Then** everything else still works.

### Edge Cases

- The platform team requires a security group on every subnet from the first
  second. A subnet that gets it in a second step is refused.
- The company network has its own DNS server. The rules for preview places must
  still allow it.
- The platform team registers private addresses in DNS by itself. The project then
  must not do it again.
- Two copies in one stage would get the same resource group or address range.
- A stage other than `int` asks for preview places.
- The platform team gives only one or two subnets per stage.
- A company forbids registries that are reachable from the internet.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: One guide MUST explain the stages, the three kinds of networks, what
  the platform team provides, how agents test, how a project turns Azure on, and
  what isn't tested yet. It MUST say which parts come with step 2.
- **FR-002**: Everything that differs between stages MUST be in one settings file
  per stage, without secrets. Both layers MUST use the same file.
- **FR-003**: The network MUST come in three variants: `existing-vnet` (default),
  `existing-subnets` and `create`. Settings that don't fit together MUST stop the
  plan with a sentence that names the setting.
- **FR-004**: New subnets MUST be created together with their security group and
  route table in one request.
- **FR-005**: The base layer MUST exist once per stage and hold everything that is
  shared: subnets, container environment, registry, monitoring, identities and all
  permissions.
- **FR-006**: The app layer MUST be able to exist several times on one base. It
  MUST NOT create an identity or a permission.
- **FR-007**: Each preview place MUST have its own container environment in its own
  subnet. From there, private addresses MUST be blocked, except the own subnet, the
  addresses that Container Apps reserves for the inside of an environment, the private
  endpoints of the stage and the named DNS servers.
- **FR-008**: The identity of a preview place MUST only be able to create the
  service types of the baseline in the resource group of its place, use its own
  Terraform state and use the shared parts it needs. It MUST NOT be able to change
  `int`, the network, a permission or the directory.
- **FR-009**: A very small example app MUST show the whole path: a container that
  stores a value through its identity and a private endpoint, and a check that runs
  as a job in the same container environment.
- **FR-010**: CI MUST check format, validity and behavior of both layers for all
  four settings files and all three kinds of networks, with mocked services and
  without a sign-in to Azure. It MUST run only when `infra/` changes.
- **FR-011**: A repository that doesn't use Azure MUST NOT get a run, a check, a
  required setting or a dependency update because of this feature. The only
  exception is a pull request that changes `infra/` itself, such as an upgrade of the
  template.
- **FR-012**: `REVIEW.md` MUST have a short list for infrastructure: too many
  permissions, open network access, deleted data, cost.
- **FR-013**: A stage MUST work without a subnet for previews. Except for `prd`, it
  MUST also work with only the subnet for the containers. The guide MUST name the
  consequences: without previews, agents test in their session, and Azure is tested
  only in `int` after the merge; without private endpoints, storage is reachable from
  outside with a sign-in, which is only acceptable for made-up data.
- **FR-014**: The registry MUST be `Basic` by default. One optional setting MUST make
  it `Premium`, with a private endpoint and without public access.

### Key Entities

- **Stage**: `int`, `dev`, `tst` or `prd`, with one settings file.
- **Base layer**: the shared part of a stage.
- **Copy**: one instance of the app layer: `app`, or a preview place such as
  `preview-1` in `int`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The check finishes in less than five minutes and needs no secret.
- **SC-002**: To move a stage to another kind of network, only its settings file
  changes.
- **SC-003**: A pull request that doesn't touch `infra/` has the same checks as
  before this feature.
- **SC-004**: Each part that nobody has tested in Azure is named in one section of
  the guide.
- **SC-005**: The request to the platform team is two tables: the subnets per stage,
  and at most ten rows for everything else.

## Visuals

Visual decision: one flowchart at the top of the guide, read from left to right:
pull request, preview place, `main`, `int`, `dev`, `tst`, `prd`.

Diagram decision: required

## Assumptions

- Confirmed by the user on 30 December 2026: `int` is internal, `dev`, `tst` and
  `prd` are the targets, possibly in a customer's subscription; the platform team
  provides the network by default and the project defines its subnets; first only
  the guide and a switched-off baseline.
- Terraform and not Bicep, and one preview place by default, as the issue says.
- Resource groups always exist already. The Terraform never needs rights on a
  whole subscription.
- Out of scope: any deployment, workflows for deployment, custom domains, several
  regions, other clouds, Kubernetes.
