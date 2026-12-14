# Feature Specification: Develop with GPT-6.3 Astra, review with Claude Opus

**Feature Branch**: `marvinbuss-143-astra-dev-opus-reviews`

**Created**: 2026-12-14

**Issue**: #143

**Status**: Draft

**Input**: User description: "Issue #143: [Feature]: Develop with GPT-6.3 Astra, review with Claude Opus. I want you to upgrade the setup to leverage GPT 6.3 Astra for development and Claude Opus for any reviews. Work on this as a new feature. Effort should be high as well going forward."

## Clarifications

### Session 2026-12-14

- Q: Which model and effort should review triage's cheap tier use now that reviews move to Claude? → A: A, `claude-sonnet-5.5` at medium effort (only the simplest rounds skip Claude Opus).
- Q: Which model and effort should threat detection use in the two review workflows (spec review and review triage)? → A: A, `claude-opus-5.5` at high effort in both, the same as the strong tier and the spec review's model.
- Q: Should the SDD intake, the Assess intake, and the daily dashboard keep Claude Haiku at low effort, or move to another model or effort? → A: C, move all three to `claude-opus-5.5` at high effort (their threat detection follows).
- Q: How should SC-001 relate to the harness tests, which check agreement and family separation rather than previous model names (analyze I1)? → A: A, reword SC-001: the tests check agreement with each other and with the docs table plus family separation; the quickstart searches confirm no previous model remains.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Development runs on GPT-6.3 Astra at high effort (Priority: P1)

As a maintainer, when I start an SDD feature or an idea assessment, the implementing agent (`sdd-developer` or `idea-assessor`) runs on GPT-6.3 Astra at high reasoning effort wherever the entry point can set effort, and the harness tells me exactly how to get high effort where it can't.

**Why this priority**: This is half of the user's request, and every feature this repository builds runs through the implementing agent.

**Independent Test**: Assign an SDD issue the documented way and read the session's log: it resolves to GPT-6.3 Astra and, for an entry point that can set effort, to high effort.

**Acceptance Scenarios**:

1. **Given** the agent profiles, **When** a maintainer reads their model setting, **Then** both implementing agents name GPT-6.3 Astra.
2. **Given** an intake that assigns Copilot automatically, **When** it assigns the implementing agent, **Then** it asks for GPT-6.3 Astra at high effort, and the docs state that GitHub runs automated assignments at the model's default effort.
3. **Given** an intake in manual assignment mode, **When** it posts its "Ready" mention, **Then** the mention names the agent, GPT-6.3 Astra, and High for the Assign dialog.
4. **Given** the docs, **When** a maintainer wants high effort for the approval or another `@copilot` follow-up, **Then** the docs and the approval notification tell them to pick GPT-6.3 Astra and High in the pull request comment's model picker.

---

### User Story 2 - Reviews run on Claude Opus at high effort (Priority: P1)

As a maintainer, every agent that judges the implementing agent's work (the spec-conformance review, review triage, and the threat detection that checks those agents' output) runs on Claude Opus (review triage's simplest rounds on Claude Sonnet), a different model family from the developer, with its reasoning effort stated.

**Why this priority**: The other half of the request; it also keeps reviews independent of the model that wrote the code (Constitution V, Separation of Duties).

**Independent Test**: Run one spec review and one triage round on a pull request and read their run logs and summaries: each names Claude Opus and its effort.

**Acceptance Scenarios**:

1. **Given** the spec-conformance review, **When** it runs, **Then** it uses Claude Opus at high effort.
2. **Given** a review triage round that needs the strong tier, **When** it runs, **Then** it uses Claude Opus at high effort, and the round summary names that model.
3. **Given** a review triage round that qualifies for the cheap tier, **When** it runs, **Then** it uses Claude Sonnet at medium effort, and the round summary names that model.
4. **Given** a review workflow's threat detection, **When** it checks the agent's output, **Then** it uses Claude Opus at high effort, in every triage round (cheap tier included) and in every spec review.
5. **Given** the SDD intake, the Assess intake, or the daily dashboard, **When** it runs, **Then** it uses Claude Opus at high effort, its threat detection included.

---

### User Story 3 - An adopter upgrades or switches back (Priority: P2)

As a maintainer of a repository created from the template, I read the release's upgrade notes and know which models must be in my Copilot catalogs, what it costs, and how to switch back to the previous models.

**Why this priority**: The template is public and adopted elsewhere; a model change that an adopter's plan or policy doesn't allow fails at the first inference.

**Independent Test**: From the CHANGELOG entry and the upgrade notes alone, an adopter can list the models to check, the expected cost change, and the settings to edit to switch back.

**Acceptance Scenarios**:

1. **Given** the upgrade notes, **When** an adopter reads them, **Then** they name every new model ID per account (the cloud agent's assigning user and the workflows' token account) and how to check each catalog.
2. **Given** the upgrade notes, **When** an adopter wants the previous models, **Then** they list each setting to change back and its previous value.
3. **Given** the CHANGELOG, **When** a maintainer reads the Unreleased section, **Then** it has an entry for this change and states the release type with its reason.

---

### Edge Cases

- A model isn't in the catalog of the account that runs it (plan, organization policy, or a newer model not yet rolled out): the run fails at its first inference request. The upgrade notes tell adopters to check the catalogs first, and how.
- An entry point can't set effort (automated assignment through an intake, or a `@copilot` comment that starts a new task after someone reassigned Copilot in the UI): the docs name the limit and the workaround (the Assign dialog, or the pull request comment's model picker).
- A `@copilot` follow-up inherits the task's model and effort: the docs state that a task started at High stays at High.
- An IDE user picks a custom agent: the profile's model setting applies there, so the profiles match the workflows.
- The developer and a reviewer end up in the same model family (for example, an adopter switches only one side back): the docs warn that reviews must stay on a different family than the developer.
- Costs rise: the plan and the pull request state the expected change per path, and the live runs record the measured AI credits (AIC).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every setting that selects the implementing model MUST name GPT-6.3 Astra: the `sdd-developer` and `idea-assessor` agent profiles and the `assign-to-agent` model in the SDD intake and the Assess intake.
- **FR-002**: Every place that requests an effort for the implementing model MUST request high: the intakes' automated assignment, the manual-mode "Ready" mention, the approval notification, and the docs for the Assign dialog and the comment model picker.
- **FR-003**: The docs MUST name each development entry point that can't set effort (automated assignment; a `@copilot` comment that starts a new task) and its workaround (the Assign dialog with GPT-6.3 Astra and High; the pull request comment model picker with GPT-6.3 Astra and High).
- **FR-004**: The spec-conformance review MUST run on Claude Opus at high effort, both in its workflow and in the `spec-reviewer` profile used from an IDE.
- **FR-005**: Review triage's strong tier, its fallback, and the `review-triager` profile MUST use Claude Opus at high effort.
- **FR-006**: Review triage MUST keep its two tiers with their current routing rules; the cheap tier MUST use Claude Sonnet (`claude-sonnet-5.5`) at medium effort, and the docs MUST state why (a meaningful cost tier in the Claude family, apart from the developer's family).
- **FR-007**: Threat detection in the spec review and in review triage MUST use Claude Opus at high effort, in every run and on both triage tiers, and the docs MUST state it.
- **FR-008**: The SDD intake, the Assess intake, and the daily dashboard MUST run on Claude Opus (`claude-opus-5.5`) at high effort, their threat detection included, replacing Claude Haiku at low, and the docs MUST state the choice and its cost.
- **FR-009**: Every reviewing agent MUST use a different model family than the implementing agent, and the docs MUST state this rule next to the models.
- **FR-010**: The models MUST be verified as available, with their effort levels, to each account that runs them before the change merges: GPT-6.3 Astra for the cloud agent's assigning user, and Claude Opus (and any other model this spec adds to a workflow) for the workflows' token account. The evidence MUST be recorded in the feature's research.
- **FR-011**: `docs/setup.md` MUST describe the new models per agent, the review triage tiers, and the effort per path, and keep the existing measurements as history labeled with the models they measured.
- **FR-012**: The CHANGELOG MUST have an Unreleased entry, and `docs/versioning.md` MUST have upgrade notes that list the models to check per account, the expected cost change, and how to switch back.
- **FR-013**: One live run per changed path MUST confirm the new models with their AIC: a developer session, a spec review, and a triage round before the pull request is ready for merge, and an intake or dashboard run as soon as one can run the changed workflow (after the merge, for a workflow that runs only from the default branch).
- **FR-014**: Copilot code review, the agents' prompts, and the SDD process MUST stay unchanged.

### Key Entities

- **Model setting**: a place that selects a model (profile, workflow engine, assignment, tier table), with its model ID, effort, and the account whose catalog must contain it.
- **Entry point**: a way a session starts (automated assignment, Assign dialog, comment model picker, `@copilot` follow-up), with whether it can set effort.
- **Triage tier**: a named model and effort that review triage chooses per round by fixed rules.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: No setting that selects the implementing or a reviewing model still names a previous model (Claude Opus for development; `gpt-6.2-sol` or `gpt-6.1-terra` for reviews; Claude Haiku for the intakes and the dashboard). The harness tests check that every model setting agrees with the others and with the *Models per agent* table in the docs, and that the reviewers' model family differs from the developer's; the quickstart searches confirm that no previous model remains.
- **SC-002**: A live developer session logs GPT-6.3 Astra and, when started from the Assign dialog at High, high effort.
- **SC-003**: A live spec review and a live triage round each log Claude Opus (or the chosen cheap-tier model) at the stated effort, and their AIC is recorded in the pull request.
- **SC-004**: An adopter can switch every changed setting back by following the upgrade notes alone, with every setting and its previous value listed.
- **SC-005**: The plan and the pull request state the expected cost change per path, compared with today's averages (spec review about 34 AIC per run, triage about 50 AIC per strong-tier round and about 7 per cheap-tier round; about 0.8 AIC per intake run and 1.1 per dashboard run).

## Assumptions

- "Claude Opus" means the newest Claude Opus model in both catalogs, `claude-opus-5.5`; "GPT-6.3 Astra" is `gpt-6.3-astra`. Both IDs and their effort levels are verified in the live catalogs during research (FR-010).
- "Effort should be high going forward" applies to the new development and review models (the requester's comment on #143), and, by the clarify answer, to the intakes and the dashboard.
- gh-aw accepts `low`, `medium`, and `high` as effort suffixes; high is within that range, so no workaround for `xhigh` is needed.
- This repository keeps `SDD_INTAKE_ASSIGN=manual`, so its developer sessions start from the Assign dialog, which can set effort.
- AI credit prices per model aren't published in the catalogs; cost expectations come from earlier measurements and the live runs.
